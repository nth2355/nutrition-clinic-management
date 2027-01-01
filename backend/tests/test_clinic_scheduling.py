from clinic_support import clinic, database
from datetime import date
import pytest

def body(clinic, patient, start="09:00", end="10:00"):
    return {"patient_id":patient["id"],"provider_id":str(clinic.accounts["doctor"]["staff_id"]),
            "service_id":clinic.service_id,"appointment_date":"2027-01-04","time_slot":start,"end_time":end,"reason":"Synthetic appointment"}

def test_booking_overlap_states_and_reschedule(clinic):
    patient=clinic.patient();clinic.shift()
    data=body(clinic,patient)
    first=clinic.request("receptionist","POST","/appointments",data)
    assert first.status_code==201
    item=first.json()
    assert clinic.request("receptionist","POST","/appointments",data).status_code==409
    confirmed=clinic.request("receptionist","POST",f"/appointments/{item['id']}/transition",{"version":1,"status":"confirmed"})
    assert confirmed.status_code==200
    moved=clinic.request("receptionist","PUT",f"/appointments/{item['id']}",{**body(clinic,patient,"10:00","11:00"),"version":2})
    assert moved.status_code==200 and moved.json()["status"]=="pending"
    canceled=clinic.request("receptionist","POST",f"/appointments/{item['id']}/transition",{"version":3,"status":"canceled"})
    assert canceled.status_code==200
    assert clinic.request("receptionist","PUT",f"/appointments/{item['id']}",{**data,"version":4}).status_code==409

def test_availability_and_shift_protection(clinic):
    patient=clinic.patient();shift=clinic.shift()
    assert clinic.request("receptionist","POST","/appointments",body(clinic,patient)).status_code==201
    slots=clinic.request("receptionist","GET",f"/availability?provider_id={clinic.accounts['doctor']['staff_id']}&service_id={clinic.service_id}&day=2027-01-04&duration_minutes=60")
    assert slots.status_code==200
    assert "09:00" not in [s["start_time"] for s in slots.json()["items"]]
    client=clinic.client("admin")
    token=client.get("/api/v1/auth/csrf").json()["csrf_token"]
    assert client.post(f"/api/v1/admin/schedules/{shift}/cancel",headers={"X-CSRF-Token":token}).status_code==409

def test_booking_requires_shift_and_permission(clinic):
    patient=clinic.patient()
    assert clinic.request("receptionist","POST","/appointments",body(clinic,patient)).status_code==409
    assert clinic.request("customer","GET","/appointments").status_code==403
    clinic.shift()
    assert clinic.request("receptionist","POST","/appointments",body(clinic,patient,"07:00","08:00")).status_code==422


def test_concurrent_booking_only_one_succeeds(clinic):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier
    from sqlalchemy.orm import Session
    from sqlalchemy import select,func
    from app.modules.clinic.models import Appointment
    patient=clinic.patient();clinic.shift();data=body(clinic,patient)
    requests=[]
    for role in ("admin","receptionist"):
        client=clinic.client(role)
        token=client.get("/api/v1/auth/csrf").json()["csrf_token"]
        requests.append((client,token))
    barrier=Barrier(2)
    def send(pair):
        client,token=pair;barrier.wait(timeout=5)
        return client.post("/api/v1/clinic/appointments",headers={"X-CSRF-Token":token},json=data).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(send,requests))==[201,409]
    with Session(clinic.engine) as db:
        assert db.scalar(select(func.count()).select_from(Appointment))==1

def test_provider_scope_and_invalid_provider_service(clinic):
    from sqlalchemy.orm import Session
    from app.modules.administration.models import Service
    patient=clinic.patient();clinic.shift();data=body(clinic,patient)
    created=clinic.request("receptionist","POST","/appointments",data).json()
    assert clinic.request("doctor","GET",f"/appointments/{created['id']}").status_code==200
    assert clinic.request("doctor2","GET",f"/appointments/{created['id']}").status_code==404
    assert clinic.request("doctor2","GET","/appointments").json()["items"]==[]
    assert clinic.request("doctor","POST","/appointments",data).status_code==403
    assert clinic.request("receptionist","POST","/appointments",{**data,"provider_id":str(clinic.accounts["nurse"]["staff_id"])}).status_code==409
    with Session(clinic.engine) as db:
        db.get(Service,clinic.service_id).active=False;db.commit()
    assert clinic.request("receptionist","POST","/appointments",body(clinic,patient,"10:00","11:00")).status_code==409

def test_shift_edit_cannot_strand_booking(clinic):
    patient=clinic.patient();shift=clinic.shift()
    assert clinic.request("receptionist","POST","/appointments",body(clinic,patient)).status_code==201
    client=clinic.client("admin")
    token=client.get("/api/v1/auth/csrf").json()["csrf_token"]
    response=client.put(f"/api/v1/admin/schedules/{shift}",headers={"X-CSRF-Token":token},
        json={"staff_id":str(clinic.accounts["doctor"]["staff_id"]),"work_date":"2027-01-04","start_time":"10:00","end_time":"17:00"})
    assert response.status_code==409
