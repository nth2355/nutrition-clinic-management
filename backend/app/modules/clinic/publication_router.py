from datetime import date
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.db.session import get_db
from .policy import clinic_permission
from .clinical import scoped_record
from .clinical_schemas import VersionBody
from .models import FollowUp, MedicalReminder, MedicalPublication
from .publication_schemas import FollowUpBody, FollowUpUpdate, ReminderBody, ReminderUpdate, PublicationBody
from .publication import (save_follow_up, cancel_follow_up, follow_data, save_reminder, reminder_for,
                          reminder_data, transition_reminder, publish_record, publication_data)

router = APIRouter()

@router.post("/records/{record_id}/follow-up", status_code=201)
def follow_create(record_id: UUID, body: FollowUpBody, current=Depends(clinic_permission("clinic.followups.manage")), db: Session=Depends(get_db)):
    return follow_data(db, save_follow_up(db, current, record_id, body))

@router.get("/records/{record_id}/follow-up")
def follow_detail(record_id: UUID, current=Depends(clinic_permission("clinic.followups.manage")), db: Session=Depends(get_db)):
    record = scoped_record(db, current, record_id)
    row = db.scalar(select(FollowUp).where(FollowUp.visit_id == record.visit_id))
    if not row or not row.appointment_id: raise HTTPException(404, "Follow-up not found")
    return follow_data(db, row)

@router.put("/records/{record_id}/follow-up")
def follow_update(record_id: UUID, body: FollowUpUpdate, current=Depends(clinic_permission("clinic.followups.manage")), db: Session=Depends(get_db)):
    return follow_data(db, save_follow_up(db, current, record_id, body, update=True))

@router.post("/records/{record_id}/follow-up/cancel")
def follow_cancel(record_id: UUID, body: VersionBody, current=Depends(clinic_permission("clinic.followups.manage")), db: Session=Depends(get_db)):
    return follow_data(db, cancel_follow_up(db, current, record_id, body))

@router.post("/records/{record_id}/reminders", status_code=201)
def reminder_create(record_id: UUID, body: ReminderBody, current=Depends(clinic_permission("clinic.reminders.write")), db: Session=Depends(get_db)):
    return reminder_data(save_reminder(db, current, record_id, body))

@router.get("/records/{record_id}/reminders")
def reminders(record_id: UUID, limit: int=Query(25,ge=1,le=100), offset: int=Query(0,ge=0),
              current=Depends(clinic_permission("clinic.records.read")), db: Session=Depends(get_db)):
    record = scoped_record(db, current, record_id)
    query=select(MedicalReminder).where(MedicalReminder.medical_record_id==record_id)
    if record.status=="finalized" and record.finalized_by_id!=current.user.id:
        query=query.where(MedicalReminder.published_at.is_not(None))
    rows = db.scalars(query.order_by(MedicalReminder.created_at, MedicalReminder.id).limit(limit).offset(offset))
    return {"items": [reminder_data(row) for row in rows]}

@router.put("/reminders/{identifier}")
def reminder_update(identifier: UUID, body: ReminderUpdate, current=Depends(clinic_permission("clinic.reminders.write")), db: Session=Depends(get_db)):
    row = reminder_for(db, current, identifier)
    return reminder_data(save_reminder(db, current, row.medical_record_id, body, identifier))

@router.post("/reminders/{identifier}/publish")
def reminder_publish(identifier: UUID, body: VersionBody, current=Depends(clinic_permission("clinic.reminders.publish")), db: Session=Depends(get_db)):
    return reminder_data(transition_reminder(db, current, identifier, body, publish=True))

@router.post("/reminders/{identifier}/cancel")
def reminder_cancel(identifier: UUID, body: VersionBody, current=Depends(clinic_permission("clinic.reminders.publish")), db: Session=Depends(get_db)):
    return reminder_data(transition_reminder(db, current, identifier, body, publish=False))

@router.post("/records/{record_id}/publications", status_code=201)
def publication_create(record_id: UUID, body: PublicationBody, current=Depends(clinic_permission("clinic.publications.publish")), db: Session=Depends(get_db)):
    return publication_data(publish_record(db, current, record_id, body))

@router.get("/records/{record_id}/publications")
def publications(record_id: UUID, limit: int=Query(25,ge=1,le=100), offset: int=Query(0,ge=0),
                 current=Depends(clinic_permission("clinic.publications.read")), db: Session=Depends(get_db)):
    scoped_record(db, current, record_id)
    rows = db.scalars(select(MedicalPublication).where(MedicalPublication.medical_record_id == record_id)
                      .order_by(MedicalPublication.version).limit(limit).offset(offset))
    return {"items": [publication_data(row) for row in rows],
            "latest_version":db.scalar(select(func.coalesce(func.max(MedicalPublication.version),0)).where(MedicalPublication.medical_record_id==record_id)),
            "total":db.scalar(select(func.count()).select_from(MedicalPublication).where(MedicalPublication.medical_record_id==record_id))}

@router.get("/follow-ups")
def follow_list(start: date | None=None, end: date | None=None, limit: int=Query(25,ge=1,le=100),
                offset: int=Query(0,ge=0), current=Depends(clinic_permission("clinic.followups.manage")),
                db: Session=Depends(get_db)):
    from sqlalchemy import or_
    from sqlalchemy.orm import aliased
    from .models import Visit, MedicalRecord, Appointment
    from .policy import staff_for, OPEN_VISITS
    from .schemas import clinic_today
    from .patients import page
    first = start or clinic_today()
    if end and end < first: raise HTTPException(422, "Invalid date range")
    staff = staff_for(db, current)
    care_visit = aliased(Visit)
    assigned_patients = select(care_visit.patient_id).where(care_visit.provider_id == staff.id if staff else False,
                                                          care_visit.status.in_(OPEN_VISITS))
    query = (select(FollowUp).join(Visit, FollowUp.visit_id == Visit.id)
             .join(MedicalRecord, MedicalRecord.visit_id == Visit.id)
             .join(Appointment, FollowUp.appointment_id == Appointment.id)
             .where(MedicalRecord.status == "finalized",
                    or_(MedicalRecord.finalized_by_id == current.user.id, Visit.patient_id.in_(assigned_patients)),
                    Appointment.appointment_date >= first, Appointment.status.in_(("pending","confirmed"))))
    if not staff or "doctor" not in current.roles: query = query.where(False)
    if end: query = query.where(Appointment.appointment_date <= end)
    return page(db, query.order_by(Appointment.appointment_date, Appointment.time_slot, FollowUp.id),
                lambda row: follow_data(db, row), limit, offset)


from .schemas import AppointmentBody
@router.post("/visits/{visit_id}/follow-up",status_code=201)
def operational_followup(visit_id:UUID,body:AppointmentBody,current=Depends(clinic_permission("clinic.appointments.manage")),db:Session=Depends(get_db)):
    from .models import MedicalRecord
    from .policy import visit_scope
    visit_scope(db,current,visit_id,write=True)
    record=db.scalar(select(MedicalRecord).where(MedicalRecord.visit_id==visit_id))
    if not record: raise HTTPException(409,"Source visit has no finalized record")
    row=save_follow_up(db,current,record.id,body,operational=True)
    return {"id":row.id,"visit_id":row.visit_id,"appointment":follow_data(db,row)["appointment"]}
