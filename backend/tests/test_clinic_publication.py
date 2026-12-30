from clinic_support import clinic, database
from test_clinic_records import start, record, ITEM
from test_clinic_scheduling import body as booking

def finalized(clinic):
    visit=start(clinic); row=record(clinic,visit)
    assert clinic.request("doctor","POST",f"/records/{row['id']}/finalize",{"version":1}).status_code==200
    return visit,row

def test_follow_up_retry_conflict_reschedule_cancel(clinic):
    visit,row=finalized(clinic);clinic.shift()
    data={**booking(clinic,{"id":visit["patient_id"]}),"instructions":"Synthetic follow-up"}
    first=clinic.request("doctor","POST",f"/records/{row['id']}/follow-up",data)
    assert first.status_code==201
    assert clinic.request("doctor","POST",f"/records/{row['id']}/follow-up",data).json()["id"]==first.json()["id"]
    assert clinic.request("doctor","POST",f"/records/{row['id']}/follow-up",{**data,"instructions":"Different"}).status_code==409
    moved=clinic.request("doctor","PUT",f"/records/{row['id']}/follow-up",{**data,"version":1,"time_slot":"10:00","end_time":"11:00"})
    assert moved.status_code==200 and moved.json()["appointment"]["version"]==2
    assert clinic.request("doctor","POST",f"/records/{row['id']}/follow-up/cancel",{"version":2}).status_code==200
    assert clinic.request("doctor2","GET",f"/records/{row['id']}/follow-up").status_code==404

def test_follow_up_conflict_rolls_back_and_patient_is_derived(clinic):
    from sqlalchemy.orm import Session
    from sqlalchemy import select,func
    from app.modules.clinic.models import FollowUp
    visit,row=finalized(clinic);clinic.shift()
    data=booking(clinic,{"id":visit["patient_id"]})
    assert clinic.request("receptionist","POST","/appointments",data).status_code==201
    assert clinic.request("doctor","POST",f"/records/{row['id']}/follow-up",{**data,"instructions":"Synthetic"}).status_code==409
    other=clinic.patient("Another synthetic child")
    assert clinic.request("doctor","POST",f"/records/{row['id']}/follow-up",{**booking(clinic,other,"11:00","12:00"),"instructions":"Synthetic"}).status_code==422
    with Session(clinic.engine) as db:
        assert db.scalar(select(func.count()).select_from(FollowUp))==0

def test_reminder_lifecycle_and_closed_visit_rules(clinic):
    visit=start(clinic); row=record(clinic,visit)
    data={"title":"Synthetic reminder","content":"Clinician instructions","due_date":"2027-01-04"}
    response=clinic.request("doctor","POST",f"/records/{row['id']}/reminders",data)
    assert response.status_code==201
    identifier=response.json()["id"]
    assert clinic.request("doctor","PUT",f"/reminders/{identifier}",{**data,"version":1,"content":"Updated"}).status_code==200
    assert clinic.request("doctor","POST",f"/records/{row['id']}/finalize",{"version":1}).status_code==200
    assert clinic.request("doctor","POST",f"/visits/{visit['id']}/transition",{"version":2,"status":"completed"}).status_code==200
    assert clinic.request("doctor","POST",f"/records/{row['id']}/reminders",data).status_code==409
    assert clinic.request("doctor","POST",f"/reminders/{identifier}/publish",{"version":2}).status_code==200
    assert clinic.request("doctor","PUT",f"/reminders/{identifier}",{**data,"version":3}).status_code==409
    assert clinic.request("doctor","POST",f"/reminders/{identifier}/cancel",{"version":3}).status_code==200
    detail=clinic.request("doctor","GET",f"/records/{row['id']}/reminders").json()["items"][0]
    assert detail["status"]=="canceled" and detail["content"]=="Updated" and detail["published_at"]

def test_publication_snapshot_redaction_and_explicit_amendment(clinic):
    visit=start(clinic);row=record(clinic,visit)
    rx=clinic.request("doctor","POST",f"/records/{row['id']}/prescriptions",{"items":[ITEM],"notes":"INTERNAL"}).json()
    request={"expected_version":0,"record_version":1,"prescription_ids":[rx["id"]]}
    assert clinic.request("doctor","POST",f"/records/{row['id']}/publications",request).status_code==409
    assert clinic.request("doctor","POST",f"/records/{row['id']}/finalize",{"version":1}).status_code==200
    request["record_version"]=2
    first=clinic.request("doctor","POST",f"/records/{row['id']}/publications",request)
    assert first.status_code==201
    snapshot=first.json()["snapshot"]
    assert "symptoms" not in snapshot and "findings" not in snapshot
    assert "notes" not in snapshot["prescriptions"][0]
    amendment=clinic.request("doctor","POST",f"/records/{row['id']}/amendments",{
        "expected_version":0,"reason":"Corrected","diagnosis_note":"Corrected diagnosis",
        "prescriptions":[{"prescription_id":rx["id"],"items":[{**ITEM,"instructions":"Corrected instructions"}]}]}).json()
    second={**request,"expected_version":1,"reason":"Publish correction"}
    assert clinic.request("doctor","POST",f"/records/{row['id']}/publications",second).status_code==409
    second["amendment_id"]=amendment["id"]
    published=clinic.request("doctor","POST",f"/records/{row['id']}/publications",second)
    assert published.status_code==201 and published.json()["version"]==2
    assert published.json()["snapshot"]["diagnosis_note"]=="Corrected diagnosis"
    assert published.json()["snapshot"]["prescriptions"][0]["items"][0]["instructions"]=="Corrected instructions"
    history=clinic.request("doctor","GET",f"/records/{row['id']}/publications").json()["items"]
    assert history[0]["snapshot"]==snapshot
    assert clinic.request("doctor","POST",f"/records/{row['id']}/publications",second).status_code==409
    for role in ("customer","admin","nurse","receptionist"):
        assert clinic.request(role,"GET",f"/records/{row['id']}/publications").status_code==403
    assert clinic.request("doctor2","POST",f"/records/{row['id']}/publications",second).status_code==404

def test_follow_up_upcoming_list_and_operational_reschedule(clinic):
    visit,row=finalized(clinic);clinic.shift()
    data={**booking(clinic,{"id":visit["patient_id"]}),"instructions":"Private care instructions"}
    created=clinic.request("doctor","POST",f"/records/{row['id']}/follow-up",data).json()
    listed=clinic.request("doctor","GET","/follow-ups?start=2027-01-04&end=2027-01-04")
    assert listed.status_code==200 and listed.json()["items"][0]["id"]==created["id"]
    assert clinic.request("doctor2","GET","/follow-ups").json()["items"]==[]
    assert clinic.request("receptionist","GET","/follow-ups").status_code==403
    moved=clinic.request("receptionist","PUT",f"/appointments/{created['appointment_id']}",
        {**booking(clinic,{"id":visit["patient_id"]},"11:00","12:00"),"version":1})
    assert moved.status_code==200
    assert "instructions" not in moved.json()
    assert clinic.request("doctor","GET",f"/records/{row['id']}/follow-up").json()["appointment"]["time_slot"]=="11:00:00"

def test_publication_selected_artifacts_and_reminder_corrections(clinic):
    from uuid import uuid4
    from datetime import datetime,timezone
    visit=start(clinic);row=record(clinic,visit)
    reminder=clinic.request("doctor","POST",f"/records/{row['id']}/reminders",
        {"title":"Synthetic","content":"Original"}).json()
    measure=clinic.request("doctor","POST",f"/visits/{visit['id']}/measurements",
        {"height_cm":"100","weight_kg":"15","recorded_at":datetime.now(timezone.utc).isoformat(),"note":"PRIVATE"}).json()
    assert clinic.request("doctor","POST",f"/records/{row['id']}/finalize",{"version":1}).status_code==200
    payload={"expected_version":0,"record_version":2,"reminder_ids":[reminder["id"]],"measurement_ids":[measure["id"]]}
    assert clinic.request("doctor","POST",f"/records/{row['id']}/publications",payload).status_code==404
    assert clinic.request("doctor","POST",f"/reminders/{reminder['id']}/publish",{"version":1}).status_code==200
    assert clinic.request("doctor","POST",f"/records/{row['id']}/publications",{**payload,"measurement_ids":[str(uuid4())]}).status_code==404
    correction=clinic.request("doctor","POST",f"/records/{row['id']}/amendments",{
        "expected_version":0,"reason":"Correction","reminders":[{"reminder_id":reminder["id"],"title":"Corrected","content":"Revised"}]}).json()
    published=clinic.request("doctor","POST",f"/records/{row['id']}/publications",{**payload,"amendment_id":correction["id"]})
    assert published.status_code==201
    snapshot=published.json()["snapshot"]
    assert snapshot["reminders"][0]["content"]=="Revised"
    assert "note" not in snapshot["measurements"][0] and "recorded_by_id" not in snapshot["measurements"][0]
    assert clinic.request("doctor","POST",f"/reminders/{reminder['id']}/cancel",{"version":2}).status_code==200
    assert clinic.request("doctor","POST",f"/records/{row['id']}/publications",
        {**payload,"expected_version":1,"reason":"New","amendment_id":correction["id"]}).status_code==404

def test_follow_up_link_failure_rolls_back_booking_and_audit(clinic,monkeypatch):
    from sqlalchemy.orm import Session
    from sqlalchemy import select,func
    from app.modules.clinic.models import Appointment,FollowUp
    import app.modules.clinic.publication as service
    visit,row=finalized(clinic);clinic.shift()
    original=service.audit
    def fail(db,action,*args,**kwargs):
        if action=="clinic.follow_up.save": raise RuntimeError("Synthetic transaction failure")
        return original(db,action,*args,**kwargs)
    monkeypatch.setattr(service,"audit",fail)
    import pytest
    with pytest.raises(RuntimeError,match="Synthetic transaction failure"):
        clinic.request("doctor","POST",f"/records/{row['id']}/follow-up",
            {**booking(clinic,{"id":visit["patient_id"]}),"instructions":"Synthetic"})
    with Session(clinic.engine) as db:
        assert db.scalar(select(func.count()).select_from(Appointment))==0
        assert db.scalar(select(func.count()).select_from(FollowUp))==0

def test_simultaneous_publication_uses_unique_version(clinic):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from fastapi.testclient import TestClient
    from clinic_support import ORIGIN
    from app.main import app
    visit,row=finalized(clinic)
    clients=[]
    for _ in range(2):
        client=clinic.stack.enter_context(TestClient(app,headers={"Origin":ORIGIN}))
        token=client.get("/api/v1/auth/csrf").json()["csrf_token"]
        account=clinic.accounts["doctor"]
        assert client.post("/api/v1/auth/login",headers={"X-CSRF-Token":token},
            json={"login_name":account["name"],"password":account["password"]}).status_code==200
        clients.append((client,client.get("/api/v1/auth/csrf").json()["csrf_token"]))
    barrier=Barrier(2)
    def publish(entry):
        client,csrf=entry
        barrier.wait(timeout=10)
        return client.post(f"/api/v1/clinic/records/{row['id']}/publications",headers={"X-CSRF-Token":csrf},
            json={"expected_version":0,"record_version":2}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(publish,clients))==[201,409]
    assert len(clinic.request("doctor","GET",f"/records/{row['id']}/publications").json()["items"])==1
