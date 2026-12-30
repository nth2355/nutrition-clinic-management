from datetime import datetime, time, timedelta
from fastapi import HTTPException
from sqlalchemy import select
from app.modules.administration.models import Staff, StaffSchedule, Service
from app.modules.auth.audit import audit
from .models import Appointment, FollowUp
from .policy import patient_scope, staff_for, check_version
from .schemas import clinic_today

def appointment_data(row):
    return {k:getattr(row,k) for k in ("id","patient_id","provider_id","service_id","appointment_date","time_slot","end_time","status","version","legacy_incomplete")}

def appointment_query(db,current):
    query=select(Appointment)
    if "clinic.appointments.manage" not in current.permissions:
        staff=staff_for(db,current)
        query=query.where(Appointment.provider_id==staff.id if staff and "doctor" in current.roles else False)
    return query

def eligible(db,provider_id,service_id,lock=False):
    query=select(Staff).where(Staff.id==provider_id)
    if lock: query=query.with_for_update().execution_options(populate_existing=True)
    staff=db.scalar(query)
    if not staff or not staff.active or not staff.user or not staff.user.active or staff.user.must_change_password or not any(r.code=="doctor" for r in staff.user.roles):
        raise HTTPException(409,"Provider is not an active doctor")
    service=db.scalar(select(Service).where(Service.id==service_id).with_for_update() if lock else select(Service).where(Service.id==service_id))
    if not service or not service.active or service.category not in {"general","pediatrics","combined"}:
        raise HTTPException(409,"Medical service is unavailable")
    return staff

def validate_slot(db,body,exclude=None):
    shifts=list(db.scalars(select(StaffSchedule).where(StaffSchedule.staff_id==body.provider_id,StaffSchedule.work_date==body.appointment_date,StaffSchedule.canceled.is_(False))))
    if not any(time.fromisoformat(s.start_time)<=body.time_slot and body.end_time<=time.fromisoformat(s.end_time) for s in shifts):
        raise HTTPException(409,"Appointment must fit an active shift")
    query=select(Appointment.id).where(Appointment.provider_id==body.provider_id,Appointment.appointment_date==body.appointment_date,Appointment.status!="canceled",Appointment.time_slot<body.end_time,Appointment.end_time>body.time_slot)
    if exclude:query=query.where(Appointment.id!=exclude)
    if db.scalar(query.limit(1)):raise HTTPException(409,"Appointment overlaps an existing booking")

def book_appointment(db,body,current,*,commit=True):
    patient=patient_scope(db,current,body.patient_id,lock=True)
    if patient.archived:raise HTTPException(409,"Patient is archived")
    eligible(db,body.provider_id,body.service_id,True)
    validate_slot(db,body)
    row=Appointment(**body.model_dump(),status="pending",walk_in=False,legacy_incomplete=False)
    db.add(row);db.flush()
    audit(db,"clinic.appointment.create","appointment",row.id,current.user.id)
    if commit: db.commit()
    return row

def reschedule_appointment(db,identifier,body,current,*,authorized_row=None,commit=True):
    row=authorized_row if authorized_row is not None else db.scalar(appointment_query(db,current).where(Appointment.id==identifier))
    if not row:raise HTTPException(404,"Appointment not found")
    for staff_id in sorted({row.provider_id,body.provider_id}-{None},key=str):
        db.scalar(select(Staff).where(Staff.id==staff_id).with_for_update())
    db.refresh(row,with_for_update=True)
    check_version(row,body.version)
    if row.status not in {"pending","confirmed"}:raise HTTPException(409,"Appointment is terminal")
    if row.patient_id!=body.patient_id:raise HTTPException(422,"Appointment patient cannot change")
    patient=patient_scope(db,current,body.patient_id,lock=True)
    if patient.archived:raise HTTPException(409,"Patient is archived")
    eligible(db,body.provider_id,body.service_id,True);validate_slot(db,body,row.id)
    for key,value in body.model_dump(exclude={"version"}).items():setattr(row,key,value)
    row.status="pending";row.version+=1;row.legacy_incomplete=False
    follow=db.scalar(select(FollowUp).where(FollowUp.appointment_id==row.id))
    if follow: follow.follow_up_date=row.appointment_date
    audit(db,"clinic.appointment.reschedule","appointment",row.id,current.user.id)
    if commit: db.commit()
    return row

def protect_shift(db,shift,replacement=None):
    bookings=list(db.scalars(select(Appointment).where(Appointment.provider_id==shift.staff_id,Appointment.appointment_date==shift.work_date,Appointment.appointment_date>=clinic_today(),Appointment.status!="canceled")))
    others=list(db.scalars(select(StaffSchedule).where(StaffSchedule.staff_id==shift.staff_id,StaffSchedule.work_date==shift.work_date,StaffSchedule.id!=shift.id,StaffSchedule.canceled.is_(False))))
    if replacement and replacement.work_date==shift.work_date:others.append(replacement)
    for booking in bookings:
        if booking.end_time is None or not any(time.fromisoformat(s.start_time)<=booking.time_slot and booking.end_time<=time.fromisoformat(s.end_time) for s in others):
            raise HTTPException(409,"Shift change would strand an appointment")

def available_slots(db,provider_id,service_id,day,duration_minutes):
    eligible(db,provider_id,service_id)
    shifts=list(db.scalars(select(StaffSchedule).where(StaffSchedule.staff_id==provider_id,StaffSchedule.work_date==day,StaffSchedule.canceled.is_(False))))
    bookings=list(db.scalars(select(Appointment).where(Appointment.provider_id==provider_id,Appointment.appointment_date==day,Appointment.status!="canceled")))
    slots=set()
    for shift in shifts:
        start=datetime.combine(day,max(time(8),time.fromisoformat(shift.start_time)))
        finish=datetime.combine(day,min(time(17),time.fromisoformat(shift.end_time)))
        while start+timedelta(minutes=duration_minutes)<=finish:
            end=start+timedelta(minutes=duration_minutes)
            if not any(b.end_time and b.time_slot<end.time() and b.end_time>start.time() for b in bookings):
                slots.add((start.strftime("%H:%M"),end.strftime("%H:%M")))
            start+=timedelta(minutes=15)
    return [{"start_time":a,"end_time":b} for a,b in sorted(slots)]

def transition_appointment(db,row,body,current,*,commit=True):
    if row.provider_id: db.scalar(select(Staff).where(Staff.id==row.provider_id).with_for_update())
    db.refresh(row,with_for_update=True)
    check_version(row,body.version)
    if row.legacy_incomplete: raise HTTPException(409,"Reconcile legacy appointment before transition")
    if row.status not in {"pending","confirmed"} or row.status==body.status:
        raise HTTPException(409,"Invalid appointment transition")
    row.status=body.status
    row.version+=1
    audit(db,"clinic.appointment."+body.status,"appointment",row.id,current.user.id)
    if commit: db.commit()
    return row
