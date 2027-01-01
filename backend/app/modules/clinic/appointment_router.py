from datetime import date
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.modules.auth.audit import audit
from app.modules.administration.models import Staff
from .models import Appointment
from .schemas import AppointmentBody,AppointmentUpdate,AppointmentTransition,clinic_today
from .policy import clinic_permission,check_version
from .patients import page
from .scheduling import appointment_query,appointment_data,book_appointment,reschedule_appointment,available_slots

router=APIRouter()

@router.get("/appointments")
def appointments(start:date|None=None,end:date|None=None,patient_id:UUID|None=None,provider_id:UUID|None=None,
                 status:str|None=None,limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0),
                 current=Depends(clinic_permission("clinic.appointments.read")),db:Session=Depends(get_db)):
    if start and end and (end<start or (end-start).days>366):raise HTTPException(422,"Invalid date range")
    query=appointment_query(db,current)
    if start:query=query.where(Appointment.appointment_date>=start)
    if end:query=query.where(Appointment.appointment_date<=end)
    if patient_id:query=query.where(Appointment.patient_id==patient_id)
    if provider_id:query=query.where(Appointment.provider_id==provider_id)
    if status:query=query.where(Appointment.status==status)
    return page(db,query.order_by(Appointment.appointment_date,Appointment.time_slot,Appointment.id),appointment_data,limit,offset)

@router.get("/availability")
def availability(provider_id:UUID,service_id:UUID,day:date,duration_minutes:int=Query(30,ge=15,le=240),
                 current=Depends(clinic_permission("clinic.appointments.read")),db:Session=Depends(get_db)):
    if day<clinic_today():raise HTTPException(422,"Past appointment date")
    return {"items":available_slots(db,provider_id,service_id,day,duration_minutes)}

@router.get("/appointments/{identifier}")
def detail(identifier:UUID,current=Depends(clinic_permission("clinic.appointments.read")),db:Session=Depends(get_db)):
    row=db.scalar(appointment_query(db,current).where(Appointment.id==identifier))
    if not row:raise HTTPException(404,"Appointment not found")
    return appointment_data(row)

@router.post("/appointments",status_code=201)
def create(body:AppointmentBody,current=Depends(clinic_permission("clinic.appointments.manage")),db:Session=Depends(get_db)):
    return appointment_data(book_appointment(db,body,current))

@router.put("/appointments/{identifier}")
def update(identifier:UUID,body:AppointmentUpdate,current=Depends(clinic_permission("clinic.appointments.manage")),db:Session=Depends(get_db)):
    return appointment_data(reschedule_appointment(db,identifier,body,current))

@router.post("/appointments/{identifier}/transition")
def transition(identifier:UUID,body:AppointmentTransition,current=Depends(clinic_permission("clinic.appointments.manage")),db:Session=Depends(get_db)):
    row=db.scalar(appointment_query(db,current).where(Appointment.id==identifier))
    if not row:raise HTTPException(404,"Appointment not found")
    from .scheduling import transition_appointment
    return appointment_data(transition_appointment(db,row,body,current))
