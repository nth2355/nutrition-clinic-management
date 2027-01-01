from clinic_support import clinic,database
from test_clinic_reception import reception_body

CONTENT={"symptoms":"Synthetic symptoms","findings":"Synthetic findings","diagnosis_note":"Clinician entered","care_note":"Clinician instructions"}
ITEM={"medicine_name":"Synthetic medicine","dosage":"Clinician entered","frequency":"Clinician entered","duration":"Clinician entered","instructions":"Synthetic instructions"}

def start(clinic):
    patient=clinic.patient()
    visit=clinic.request("receptionist","POST","/receptions",reception_body(clinic,patient)).json()
    assert clinic.request("doctor","POST",f"/visits/{visit['id']}/transition",{"version":1,"status":"in_progress"}).status_code==200
    return visit

def record(clinic,visit):
    response=clinic.request("doctor","PUT",f"/visits/{visit['id']}/record",{**CONTENT,"version":0})
    assert response.status_code==200
    return response.json()

def test_record_prescription_finalize_complete_and_amend(clinic):
    visit=start(clinic);row=record(clinic,visit)
    rx=clinic.request("doctor","POST",f"/records/{row['id']}/prescriptions",{"items":[ITEM],"notes":"Synthetic"} )
    assert rx.status_code==201
    assert clinic.request("doctor","PUT",f"/visits/{visit['id']}/record",{**CONTENT,"version":0}).status_code==409
    assert clinic.request("doctor","POST",f"/records/{row['id']}/finalize",{"version":1}).status_code==200
    assert clinic.request("doctor","PUT",f"/visits/{visit['id']}/record",{**CONTENT,"version":2}).status_code==409
    assert clinic.request("doctor","PUT",f"/prescriptions/{rx.json()['id']}",{"version":1,"items":[ITEM]}).status_code==409
    assert clinic.request("doctor","POST",f"/visits/{visit['id']}/transition",{"version":2,"status":"completed"}).status_code==200
    amendment={"expected_version":0,"reason":"Synthetic correction","diagnosis_note":"Corrected clinician input",
               "prescriptions":[{"prescription_id":rx.json()["id"],"items":[{**ITEM,"instructions":"Corrected"}]}]}
    assert clinic.request("doctor","POST",f"/records/{row['id']}/amendments",amendment).status_code==201
    assert clinic.request("doctor","POST",f"/records/{row['id']}/amendments",amendment).status_code==409
    fetched=clinic.request("doctor","GET",f"/records/{row['id']}").json()
    assert fetched["diagnosis_note"]==CONTENT["diagnosis_note"] and len(fetched["amendments"])==1

def test_clinical_denials_and_transfer_provenance(clinic):
    visit=start(clinic);row=record(clinic,visit)
    assert clinic.request("doctor2","GET",f"/records/{row['id']}").status_code==404
    for role in ("admin","receptionist","nurse","customer"):
        assert clinic.request(role,"GET",f"/records/{row['id']}").status_code==403
    transfer={"version":2,"provider_id":str(clinic.accounts["doctor2"]["staff_id"]),"nurse_id":None}
    assert clinic.request("manager","PUT",f"/visits/{visit['id']}/assignment",transfer).status_code==200
    assert clinic.request("doctor","PUT",f"/visits/{visit['id']}/record",{**CONTENT,"version":2}).status_code==404
    assert clinic.request("doctor2","POST",f"/records/{row['id']}/finalize",{"version":2}).status_code==200
    fetched=clinic.request("doctor2","GET",f"/records/{row['id']}").json()
    assert fetched["created_by_id"]==str(clinic.accounts["doctor"]["id"])
    assert fetched["finalized_by_id"]==str(clinic.accounts["doctor2"]["id"])

def test_draft_validation_and_cross_record_correction(clinic):
    visit=start(clinic)
    draft=clinic.request("doctor","PUT",f"/visits/{visit['id']}/record",{"version":0}).json()
    assert clinic.request("doctor","POST",f"/records/{draft['id']}/finalize",{"version":1}).status_code==422
    assert clinic.request("doctor","POST",f"/records/{draft['id']}/prescriptions",{"items":[]}).status_code==422
    updated=clinic.request("doctor","PUT",f"/visits/{visit['id']}/record",{**CONTENT,"version":1})
    assert updated.status_code==200
    assert clinic.request("doctor","POST",f"/records/{draft['id']}/finalize",{"version":2}).status_code==200
    from uuid import uuid4
    assert clinic.request("doctor","POST",f"/records/{draft['id']}/amendments",
        {"expected_version":0,"reason":"Synthetic","prescriptions":[{"prescription_id":str(uuid4()),"items":[ITEM]}]}).status_code==404

def test_prescription_draft_update_and_cross_patient_scope(clinic):
    visit=start(clinic); row=record(clinic,visit)
    rx=clinic.request("doctor","POST",f"/records/{row['id']}/prescriptions",{"items":[ITEM]}).json()
    updated=clinic.request("doctor","PUT",f"/prescriptions/{rx['id']}",{"version":1,"items":[{**ITEM,"instructions":"Updated"}]})
    assert updated.status_code==200 and updated.json()["version"]==2
    assert len(updated.json()["items"])==1
    assert clinic.request("doctor","PUT",f"/prescriptions/{rx['id']}",{"version":1,"items":[ITEM]}).status_code==409
    assert clinic.request("doctor","POST",f"/records/{row['id']}/prescriptions",{"items":[{**ITEM,"dosage":" "}]}).status_code==422
    assert clinic.request("doctor2","GET",f"/prescriptions/{rx['id']}").status_code==404
    assert clinic.request("doctor2","POST",f"/records/{row['id']}/prescriptions",{"items":[ITEM]}).status_code==404
    assert clinic.request("doctor","GET",f"/prescriptions/{rx['id']}").json()["items"][0]["instructions"]=="Updated"

def test_dual_role_nurse_cannot_read_or_write_doctor_content(clinic):
    from sqlalchemy.orm import Session
    from sqlalchemy import select
    from app.shared.models import User,Role
    visit=start(clinic); row=record(clinic,visit)
    with Session(clinic.engine) as db:
        nurse=db.get(User,clinic.accounts["nurse"]["id"])
        nurse.roles.append(db.scalar(select(Role).where(Role.code=="doctor")))
        db.commit()
    assert clinic.request("nurse","GET",f"/records/{row['id']}").status_code==404
    assert clinic.request("nurse","PUT",f"/visits/{visit['id']}/record",{**CONTENT,"version":1}).status_code==404

def test_closed_finalizer_rights_and_structured_reminder_correction(clinic):
    from sqlalchemy.orm import Session
    from sqlalchemy import select
    from uuid import UUID
    from app.modules.clinic.models import MedicalReminder,MedicalRecord
    visit=start(clinic); row=record(clinic,visit)
    assert clinic.request("doctor","POST",f"/records/{row['id']}/finalize",{"version":1}).status_code==200
    assert clinic.request("doctor","POST",f"/visits/{visit['id']}/transition",{"version":2,"status":"completed"}).status_code==200
    with Session(clinic.engine) as db:
        reminder=MedicalReminder(patient_id=UUID(visit["patient_id"]),visit_id=UUID(visit["id"]),
            medical_record_id=UUID(row["id"]),title="Synthetic",content="Original",status="published",approved=True,published=True)
        db.add(reminder);db.flush(); reminder_id=str(reminder.id);db.commit()
    body={"expected_version":0,"reason":"Correction","reminders":[{"reminder_id":reminder_id,"title":"Corrected","content":"New instructions"}]}
    assert clinic.request("doctor2","POST",f"/records/{row['id']}/amendments",body).status_code==404
    assert clinic.request("doctor","POST",f"/records/{row['id']}/amendments",body).status_code==201
    assert clinic.request("doctor","GET",f"/records/{row['id']}").status_code==200
    with Session(clinic.engine) as db:
        assert db.get(MedicalReminder,UUID(reminder_id)).content=="Original"
        assert db.get(MedicalRecord,UUID(row["id"])).diagnosis_note==CONTENT["diagnosis_note"]

def test_concurrent_record_updates_have_one_winner(clinic):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from fastapi.testclient import TestClient
    from clinic_support import ORIGIN
    from app.main import app
    visit=start(clinic);row=record(clinic,visit)
    clients=[]
    for _ in range(2):
        client=clinic.stack.enter_context(TestClient(app,headers={"Origin":ORIGIN}))
        csrf=client.get("/api/v1/auth/csrf").json()["csrf_token"]
        account=clinic.accounts["doctor"]
        assert client.post("/api/v1/auth/login",headers={"X-CSRF-Token":csrf},
            json={"login_name":account["name"],"password":account["password"]}).status_code==200
        clients.append((client,client.get("/api/v1/auth/csrf").json()["csrf_token"]))
    barrier=Barrier(2)
    def update(entry):
        client,csrf=entry
        barrier.wait(timeout=10)
        return client.put(f"/api/v1/clinic/visits/{visit['id']}/record",
            headers={"X-CSRF-Token":csrf},json={**CONTENT,"version":1}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(update,clients))==[200,409]
    assert clinic.request("doctor","GET",f"/records/{row['id']}").json()["version"]==2
