from clinic_support import clinic,database
from test_clinic_records import start,record
from test_clinic_reception import reception_body
from test_clinic_scheduling import body as booking
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import select
from app.modules.clinic.models import Visit,MedicalReminder

def test_transferred_reminder_follows_responsible_doctor(clinic):
    visit=start(clinic);r=record(clinic,visit)
    reminder=clinic.request("doctor","POST",f"/records/{r['id']}/reminders",{"title":"Synthetic","content":"Original"}).json()
    assert clinic.request("manager","PUT",f"/visits/{visit['id']}/assignment",{"version":2,"provider_id":str(clinic.accounts["doctor2"]["staff_id"]),"nurse_id":None}).status_code==200
    changed=clinic.request("doctor2","PUT",f"/reminders/{reminder['id']}",{"version":1,"title":"Transferred","content":"Updated"})
    assert changed.status_code==200
    assert changed.json()["created_by_id"]==str(clinic.accounts["doctor"]["id"])
    assert clinic.request("doctor","PUT",f"/reminders/{reminder['id']}",{"version":2,"title":"Denied","content":"Denied"}).status_code==404
    assert clinic.request("doctor2","POST",f"/records/{r['id']}/finalize",{"version":2}).status_code==200
    assert clinic.request("doctor2","POST",f"/reminders/{reminder['id']}/publish",{"version":2}).status_code==200
    assert clinic.request("doctor2","POST",f"/reminders/{reminder['id']}/cancel",{"version":3}).status_code==200

def test_historical_reminders_exclude_drafts(clinic):
    visit=start(clinic);r=record(clinic,visit)
    clinic.request("doctor","POST",f"/records/{r['id']}/reminders",{"title":"Private draft","content":"Unapproved"})
    assert clinic.request("doctor","POST",f"/records/{r['id']}/finalize",{"version":1}).status_code==200
    assert clinic.request("doctor","POST",f"/visits/{visit['id']}/transition",{"version":2,"status":"completed"}).status_code==200
    clinic.assigned_visit(visit["patient_id"],doctor="doctor2")
    assert clinic.request("doctor2","GET",f"/records/{r['id']}/reminders").json()["items"]==[]
    assert len(clinic.request("doctor","GET",f"/records/{r['id']}/reminders").json()["items"])==1

def test_reception_followup_links_without_clinical_content(clinic):
    visit=start(clinic);r=record(clinic,visit);clinic.shift()
    assert clinic.request("doctor","POST",f"/records/{r['id']}/finalize",{"version":1}).status_code==200
    b=booking(clinic,{"id":visit["patient_id"]})
    response=clinic.request("receptionist","POST",f"/visits/{visit['id']}/follow-up",b)
    assert response.status_code==201
    assert set(response.json())=={"id","visit_id","appointment"}
    assert clinic.request("receptionist","POST",f"/visits/{visit['id']}/follow-up",b).json()["id"]==response.json()["id"]
    assert clinic.request("receptionist","POST",f"/visits/{visit['id']}/follow-up",{**b,"instructions":"Forbidden"}).status_code==422
    assert clinic.request("customer","POST",f"/visits/{visit['id']}/follow-up",b).status_code==403

def test_legacy_visit_explicit_reconciliation_and_cancel(clinic):
    from datetime import datetime,timezone
    p=clinic.patient();data=reception_body(clinic,p)
    with Session(clinic.engine) as db:
        row=Visit(patient_id=UUID(p["id"]),status="registered",arrived_at="unknown legacy value",legacy_incomplete=True)
        canceled=Visit(patient_id=UUID(p["id"]),status="registered",legacy_incomplete=True)
        db.add_all([row,canceled]);db.flush();identifier=str(row.id);cancel_id=str(canceled.id);db.commit()
    body={k:data[k] for k in ("provider_id","nurse_id","guardian_id","service_ids","identity_verified")}
    body.update(version=1,arrival_time=datetime.now(timezone.utc).isoformat())
    response=clinic.request("receptionist","POST",f"/visits/{identifier}/reconcile",body)
    assert response.status_code==200 and not response.json()["legacy_incomplete"]
    assert clinic.request("doctor","POST",f"/visits/{identifier}/transition",{"version":2,"status":"in_progress"}).status_code==200
    assert clinic.request("receptionist","POST",f"/visits/{cancel_id}/transition",{"version":1,"status":"canceled"}).status_code==200
    with Session(clinic.engine) as db:
        assert db.get(Visit,UUID(identifier)).arrived_at=="unknown legacy value"

def test_guardian_search_is_operational_and_minimal(clinic):
    p=clinic.patient();data=reception_body(clinic,p)
    response=clinic.request("receptionist","GET","/guardians?q=Synthetic")
    assert response.status_code==200
    assert set(response.json()["items"][0])=={"id","full_name","phone","id_document_masked"}
    assert clinic.request("doctor","GET","/guardians?q=Synthetic").status_code==403

def test_publication_list_returns_authoritative_latest_version(clinic):
    visit=start(clinic);r=record(clinic,visit)
    assert clinic.request("doctor","POST",f"/records/{r['id']}/finalize",{"version":1}).status_code==200
    for i in range(2):
        assert clinic.request("doctor","POST",f"/records/{r['id']}/publications",{"record_version":2,"expected_version":i,"reason":"Synthetic"}).status_code==201
    history=clinic.request("doctor","GET",f"/records/{r['id']}/publications?limit=1").json()
    assert history["latest_version"]==2 and len(history["items"])==1

import pytest
@pytest.mark.parametrize("canceled",[False,True])
def test_legacy_reconcile_respects_appointment_lifecycle(clinic,canceled):
    from datetime import datetime,timezone
    p=clinic.patient();data=reception_body(clinic,p);clinic.shift()
    b=booking(clinic,p)
    appt=clinic.request("receptionist","POST","/appointments",b).json()
    if canceled:
        assert clinic.request("receptionist","POST",f"/appointments/{appt['id']}/transition",{"version":1,"status":"canceled"}).status_code==200
    with Session(clinic.engine) as db:
        row=Visit(patient_id=UUID(p["id"]),appointment_id=UUID(appt["id"]),status="registered",legacy_incomplete=True)
        db.add(row);db.flush();identifier=str(row.id);db.commit()
    body={k:data[k] for k in ("provider_id","nurse_id","guardian_id","service_ids","identity_verified")}
    body.update(version=1,arrival_time=datetime.now(timezone.utc).isoformat())
    response=clinic.request("receptionist","POST",f"/visits/{identifier}/reconcile",body)
    assert response.status_code==(409 if canceled else 200)
    if not canceled:
        appointment=clinic.request("receptionist","GET",f"/appointments/{appt['id']}").json()
        assert appointment["status"]=="checked_in" and appointment["version"]==2
        assert clinic.request("receptionist","PUT",f"/appointments/{appt['id']}",{**b,"version":2}).status_code==409
        assert clinic.request("receptionist","POST",f"/appointments/{appt['id']}/transition",{"version":2,"status":"canceled"}).status_code==409
