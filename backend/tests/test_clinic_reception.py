from uuid import uuid4
from datetime import datetime, timezone
from clinic_support import clinic, database

def reception_body(clinic,patient):
    guardian=clinic.request("receptionist","POST",f"/patients/{patient['id']}/guardians",
        {"full_name":"Synthetic guardian","relationship_type":"parent","verified":True}).json()
    return {"patient_id":patient["id"],"guardian_id":guardian["guardian_id"],
            "provider_id":str(clinic.accounts["doctor"]["staff_id"]),
            "nurse_id":str(clinic.accounts["nurse"]["staff_id"]),"service_ids":[clinic.service_id],
            "identity_verified":True,"idempotency_key":str(uuid4())}

def test_walkin_idempotency_and_measurement_corrections(clinic):
    patient=clinic.patient();body=reception_body(clinic,patient)
    first=clinic.request("receptionist","POST","/receptions",body)
    assert first.status_code==201
    visit=first.json()
    assert visit["appointment_id"] is None and visit["status"]=="waiting"
    retry=clinic.request("receptionist","POST","/receptions",body)
    assert retry.json()["id"]==visit["id"]
    assert clinic.request("receptionist","POST","/receptions",{**body,"idempotency_key":str(uuid4())}).status_code==409
    measured={"height_cm":"100","weight_kg":"15","recorded_at":datetime.now(timezone.utc).isoformat()}
    path=f"/visits/{visit['id']}/measurements"
    first=clinic.request("nurse","POST",path,measured)
    assert first.status_code==201 and float(first.json()["bmi"])==15
    correction=clinic.request("nurse","POST",path,{**measured,"weight_kg":"16","supersedes_id":first.json()["id"],"correction_reason":"Synthetic correction"})
    assert correction.status_code==201
    assert len(clinic.request("doctor","GET",path).json()["items"])==2
    assert clinic.request("nurse2","POST",path,measured).status_code==404
    assert clinic.request("receptionist","GET",path).status_code==403

def test_scheduled_reception_and_wrong_patient(clinic):
    from test_clinic_scheduling import body as booking_body
    patient=clinic.patient();clinic.shift()
    appointment=clinic.request("receptionist","POST","/appointments",booking_body(clinic,patient)).json()
    body=reception_body(clinic,patient)
    response=clinic.request("receptionist","POST","/receptions",{**body,"appointment_id":appointment["id"]})
    assert response.status_code==201
    assert clinic.request("receptionist","GET",f"/appointments/{appointment['id']}").json()["status"]=="checked_in"
    other=clinic.patient("Other synthetic")
    bad=reception_body(clinic,other)
    assert clinic.request("receptionist","POST","/receptions",{**bad,"appointment_id":appointment["id"]}).status_code==409

def test_queue_assignment_and_transitions(clinic):
    patient=clinic.patient();body=reception_body(clinic,patient)
    visit=clinic.request("receptionist","POST","/receptions",body).json()
    assert clinic.request("doctor2","GET","/visits").json()["items"]==[]
    path=f"/visits/{visit['id']}/transition"
    assert clinic.request("doctor2","POST",path,{"version":1,"status":"in_progress"}).status_code==404
    started=clinic.request("doctor","POST",path,{"version":1,"status":"in_progress"})
    assert started.status_code==200
    assert clinic.request("doctor","POST",path,{"version":2,"status":"completed"}).status_code==409
    assignment={"version":2,"provider_id":str(clinic.accounts["doctor2"]["staff_id"]),"nurse_id":str(clinic.accounts["nurse"]["staff_id"])}
    assert clinic.request("receptionist","PUT",f"/visits/{visit['id']}/assignment",assignment).status_code==403
    assert clinic.request("manager","PUT",f"/visits/{visit['id']}/assignment",assignment).status_code==200

def test_reception_requires_verification_and_valid_measurement(clinic):
    patient=clinic.patient();body=reception_body(clinic,patient)
    assert clinic.request("receptionist","POST","/receptions",{**body,"identity_verified":False}).status_code==422
    visit=clinic.request("receptionist","POST","/receptions",body).json()
    assert clinic.request("nurse","POST",f"/visits/{visit['id']}/measurements",
        {"height_cm":0,"weight_kg":15,"recorded_at":"2100-01-01T00:00:00Z"}).status_code==422


def test_concurrent_reception_returns_one_visit(clinic):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from sqlalchemy import select,func
    from sqlalchemy.orm import Session
    from app.modules.clinic.models import Visit
    patient=clinic.patient();body=reception_body(clinic,patient)
    pairs=[]
    for role in ("admin","receptionist"):
        client=clinic.client(role);token=client.get("/api/v1/auth/csrf").json()["csrf_token"]
        pairs.append((client,token))
    barrier=Barrier(2)
    def send(pair):
        client,token=pair;barrier.wait(timeout=5)
        response=client.post("/api/v1/clinic/receptions",json=body,headers={"X-CSRF-Token":token})
        assert response.status_code==201
        return response.json()["id"]
    with ThreadPoolExecutor(max_workers=2) as pool:assert len(set(pool.map(send,pairs)))==1
    with Session(clinic.engine) as db:assert db.scalar(select(func.count()).select_from(Visit))==1
    assert clinic.request("receptionist","POST","/receptions",{**body,"nurse_id":str(clinic.accounts["nurse2"]["staff_id"])}).status_code==409

def test_cross_visit_correction_and_closed_scope_denied(clinic):
    p1=clinic.patient("First child");p2=clinic.patient("Second child")
    v1=clinic.request("receptionist","POST","/receptions",reception_body(clinic,p1)).json()
    v2=clinic.request("receptionist","POST","/receptions",reception_body(clinic,p2)).json()
    measurement={"height_cm":100,"weight_kg":15,"recorded_at":datetime.now(timezone.utc).isoformat()}
    original=clinic.request("nurse","POST",f"/visits/{v1['id']}/measurements",measurement).json()
    assert clinic.request("nurse","POST",f"/visits/{v2['id']}/measurements",
        {**measurement,"supersedes_id":original["id"],"correction_reason":"Synthetic"}).status_code==404
    assert clinic.request("receptionist","POST",f"/visits/{v1['id']}/transition",{"version":1,"status":"canceled"}).status_code==200
    assert clinic.request("nurse","GET",f"/visits/{v1['id']}/measurements").status_code==404
    assert clinic.request("nurse","POST",f"/visits/{v1['id']}/measurements",measurement).status_code==404
