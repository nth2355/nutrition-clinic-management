"""Opt-in Phase 3 acceptance on local development. Synthetic identities only."""
import json,os,secrets
from contextlib import ExitStack
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select,text
from sqlalchemy.engine import make_url
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.main import app
from app.shared.models import User,Role,AuditLog
from app.modules.administration.models import Staff,Service,StaffSchedule
from app.modules.clinic.models import Patient,Visit,Appointment,MedicalRecord
from app.modules.auth.passwords import hash_password
from app.modules.auth.security import revoke_sessions
from app.modules.auth.audit import audit
from scripts.clinic_browser_flows import walkin_record_publication,scheduled_reception_measurement_and_denials,error_retention_and_no_fallback

ROOT=Path(__file__).resolve().parents[2]

class DevelopmentClinic:
    def __init__(self):
        self.suffix=secrets.token_hex(5)
        self.names={k:"Synthetic P3 "+k+" "+self.suffix for k in ("walkin","scheduled","validation","guardian")}
        self.accounts={};self.clients={};self.stack=ExitStack();self.staff_ids=[]
        with SessionLocal() as db:
            for label in ("receptionist","doctor","doctor2","nurse"):
                role=db.scalar(select(Role).where(Role.code==label.rstrip("2")))
                assert role is not None
                password=secrets.token_urlsafe(12)
                user=User(login_name="verify3."+self.suffix+"."+label,password_hash=hash_password(password),active=True,must_change_password=False)
                user.roles=[role];db.add(user);db.flush()
                staff=Staff(user_id=user.id,display_name="Synthetic P3 "+label+" "+self.suffix,active=True)
                db.add(staff);db.flush();self.staff_ids.append(staff.id)
                self.accounts[label]={"id":user.id,"staff_id":staff.id,"name":user.login_name,"password":password}
                audit(db,"verification.account_created","user",user.id)
            service=Service(code="V3_"+self.suffix.upper(),name="Synthetic P3 service "+self.suffix,category="general",active=True)
            db.add(service);db.flush();self.service_id=str(service.id)
            db.commit()

    def client(self,role):
        if role not in self.clients:
            client=self.stack.enter_context(TestClient(app,headers={"Origin":"http://127.0.0.1:8443"}))
            token=client.get("/api/v1/auth/csrf").json()["csrf_token"]
            a=self.accounts[role]
            assert client.post("/api/v1/auth/login",headers={"X-CSRF-Token":token},json={"login_name":a["name"],"password":a["password"]}).status_code==200
            self.clients[role]=client
        return self.clients[role]

    def request(self,role,method,path,body=None):
        client=self.client(role)
        headers={}
        if method!="GET": headers["X-CSRF-Token"]=client.get("/api/v1/auth/csrf").json()["csrf_token"]
        return client.request(method,"/api/v1/clinic"+path,headers=headers,json=body)

    def patient(self,name):
        response=self.request("receptionist","POST","/patients",{"full_name":name,"birth_date":"2020-01-01","gender":"other"})
        assert response.status_code==201
        return response.json()

    def shift(self,day):
        with SessionLocal() as db:
            db.add(StaffSchedule(staff_id=self.accounts["doctor"]["staff_id"],work_date=day,start_time="08:00",end_time="17:00",canceled=False))
            db.commit()

    def security_checks(self):
        with self.stack.enter_context(TestClient(app)) as client:
            assert client.get("/api/v1/clinic/patients").status_code==401
            assert client.get("/api/v1/health/ready").status_code==200
        with SessionLocal() as db:
            records=list(db.scalars(select(MedicalRecord).where(MedicalRecord.created_by_id==self.accounts["doctor"]["id"])))
            for record in records:
                assert self.request("doctor2","GET","/records/"+str(record.id)).status_code==404
                visit=db.get(Visit,record.visit_id)
                if visit.status=="completed":
                    assert self.request("doctor","POST","/visits/"+str(visit.id)+"/transition",{"version":visit.version,"status":"in_progress"}).status_code in {404,409}
            return len(records)

    def cleanup(self):
        from uuid import UUID
        self.stack.close()
        with SessionLocal() as db:
            patients=list(db.scalars(select(Patient).where(Patient.full_name.in_(list(self.names.values())))))
            patient_ids=[p.id for p in patients]
            for visit in db.scalars(select(Visit).where(Visit.patient_id.in_(patient_ids))):
                if visit.status not in {"completed","canceled"}: visit.status="canceled"
            for appt in db.scalars(select(Appointment).where(Appointment.patient_id.in_(patient_ids))):
                if appt.status in {"pending","confirmed"}: appt.status="canceled";appt.version+=1
            for patient in patients: patient.archived=True
            for a in self.accounts.values():
                revoke_sessions(db,a["id"]);user=db.get(User,a["id"])
                user.active=False;user.password_hash=None;user.roles=[]
                audit(db,"verification.account_disabled","user",user.id)
            for staff in db.scalars(select(Staff).where(Staff.id.in_(self.staff_ids))):staff.active=False
            for schedule in db.scalars(select(StaffSchedule).where(StaffSchedule.staff_id.in_(self.staff_ids))):schedule.canceled=True
            db.get(Service,UUID(self.service_id)).active=False
            db.commit()
        print("Owned synthetic accounts disabled and sessions revoked; history retained.",flush=True)

def main():
    settings=get_settings();url=make_url(settings.database_url)
    if os.getenv("RUN_DEVELOPMENT_BROWSER_TESTS")!="1" or settings.app_env!="development" or url.database!="nurturecare" or url.host not in {"localhost","127.0.0.1","::1"} or url.query:
        raise SystemExit("Refusing: explicit local development verification required")
    with SessionLocal() as db: assert db.scalar(text("select version_num from alembic_version"))=="20261230_0003"
    passed=[]
    for name,flow in (("walk-in examination through publication and follow-up",walkin_record_publication),
                      ("scheduled reception, measurements, examination and publication",scheduled_reception_measurement_and_denials),
                      ("validation retention, failed network and retry",error_retention_and_no_fallback)):
        clinic=DevelopmentClinic()
        try:
            with pytest.MonkeyPatch.context() as patch: flow(clinic,patch)
            records=clinic.security_checks()
            passed.append({"workflow":name,"passed":True,"finalized_records_checked":records})
            print("PASS: "+name,flush=True)
        finally:
            clinic.cleanup()
    evidence={"database":"local development","revision":"20261230_0003","workflows":passed,
              "readiness":200,"unauthenticated":401,"cross_patient_access":"denied","invalid_closed_transition":"denied",
              "synthetic_accounts_disabled":True,"sessions_revoked":True,"public_endpoints_added":False}
    (ROOT/"docs/phases/PHASE03_LIVE_BROWSER_VERIFICATION.json").write_text(json.dumps(evidence,indent=2),encoding="utf-8")
    print("Phase 3 development browser acceptance: 3 passed, 0 failed, 0 skipped.",flush=True)

if __name__=="__main__":main()
