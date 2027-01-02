"""Internal follow-up, reminder and allowlisted publication workflows."""
from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select
from .models import Appointment, Visit, FollowUp, MedicalReminder, MedicalPublication, MedicalAmendment, Prescription, VitalMeasurement
from .clinical import scoped_record, fields, prescription_data
from .policy import check_version
from .schemas import AppointmentBody, AppointmentUpdate, AppointmentTransition
from .scheduling import book_appointment, reschedule_appointment, transition_appointment, appointment_data
from app.modules.auth.audit import audit
from app.modules.auth.security import utcnow

def authored_record(db, current, identifier):
    row = scoped_record(db, current, identifier)
    if row.status != "finalized": raise HTTPException(409, "Finalize the medical record first")
    return scoped_record(db, current, identifier, amend=True)

def follow_data(db, row):
    result = fields(row, ("id", "visit_id", "appointment_id", "follow_up_date", "reason", "instructions", "created_by_id"))
    result["appointment"] = appointment_data(db.get(Appointment, row.appointment_id))
    return result

def follow_for(db, record):
    return db.scalar(select(FollowUp).where(FollowUp.visit_id == record.visit_id).with_for_update())

def save_follow_up(db, current, record_id, body, update=False, operational=False):
    if operational:
        from .models import MedicalRecord
        from .policy import visit_scope
        if "clinic.appointments.manage" not in current.permissions: raise HTTPException(403,"Permission denied")
        record=db.get(MedicalRecord,record_id)
        if not record: raise HTTPException(404,"Source visit not found")
        visit_scope(db,current,record.visit_id,write=True)
        if record.status!="finalized": raise HTTPException(409,"Finalize source visit first")
    else:
        record = authored_record(db, current, record_id)
    instructions = None if operational else body.instructions
    visit = db.get(Visit, record.visit_id)
    if body.patient_id != visit.patient_id: raise HTTPException(422, "Follow-up patient must match source visit")
    row = follow_for(db, record)
    appointment_body = AppointmentBody(**body.model_dump(exclude={"instructions", "version"}))
    if update:
        if not row or not row.appointment_id: raise HTTPException(404, "Follow-up not found")
        appointment = db.get(Appointment, row.appointment_id)
        reschedule_appointment(db, appointment.id, AppointmentUpdate(**appointment_body.model_dump(), version=body.version),
                               current, authorized_row=appointment, commit=False)
        row.instructions, row.reason = instructions, body.reason
    elif row:
        if not row.appointment_id: raise HTTPException(409, "Legacy follow-up requires reconciliation")
        appointment = db.get(Appointment, row.appointment_id)
        same = all(getattr(appointment, key) == value for key, value in appointment_body.model_dump().items())
        if not same or (not operational and row.instructions != instructions) or appointment.status not in {"pending", "confirmed"}:
            raise HTTPException(409, "Follow-up already exists with different content or state")
        return row
    else:
        appointment = book_appointment(db, appointment_body, current, commit=False)
        row = FollowUp(visit_id=visit.id, appointment_id=appointment.id, follow_up_date=appointment.appointment_date,
                       reason=body.reason, instructions=instructions, created_by_id=current.user.id)
        db.add(row)
    db.flush()
    audit(db, "clinic.follow_up.save", "follow_up", row.id, current.user.id)
    db.commit()
    return row

def cancel_follow_up(db, current, record_id, body):
    record = authored_record(db, current, record_id)
    row = follow_for(db, record)
    if not row or not row.appointment_id: raise HTTPException(404, "Follow-up not found")
    appointment = db.get(Appointment, row.appointment_id)
    transition_appointment(db, appointment, AppointmentTransition(version=body.version, status="canceled"), current, commit=False)
    audit(db, "clinic.follow_up.cancel", "follow_up", row.id, current.user.id)
    db.commit()
    return row

def reminder_data(row):
    return fields(row, ("id", "patient_id", "visit_id", "medical_record_id", "title", "content", "due_date", "status",
                        "version", "created_by_id", "published_by_id", "published_at"))

def reminder_for(db, current, identifier):
    row = db.get(MedicalReminder, identifier)
    if not row or not row.medical_record_id: raise HTTPException(404, "Reminder not found")
    scoped_record(db, current, row.medical_record_id)
    return row

def save_reminder(db, current, record_id, body, identifier=None):
    record = scoped_record(db, current, record_id, write=True)
    visit = db.get(Visit, record.visit_id)
    if identifier:
        row = db.scalar(select(MedicalReminder).where(MedicalReminder.id == identifier).with_for_update())
        if not row or row.medical_record_id != record.id: raise HTTPException(404, "Reminder not found")
        if row.status != "draft": raise HTTPException(409, "Only draft reminders can be edited")
        check_version(row, body.version)
        row.version += 1
    else:
        row = MedicalReminder(patient_id=visit.patient_id, visit_id=visit.id, medical_record_id=record.id,
                              created_by_id=current.user.id, status="draft")
        db.add(row)
    for key, value in body.model_dump(exclude={"version"}).items(): setattr(row, key, value)
    db.flush()
    audit(db, "clinic.reminder.save", "medical_reminder", row.id, current.user.id)
    db.commit()
    return row

def transition_reminder(db, current, identifier, body, publish):
    row = reminder_for(db, current, identifier)
    record = scoped_record(db, current, row.medical_record_id)
    if publish or record.status == "finalized":
        authored_record(db, current, record.id)
    else:
        scoped_record(db, current, record.id, write=True)
    db.refresh(row, with_for_update=True)
    check_version(row, body.version)
    if row.status == "canceled" or (publish and row.status != "draft"):
        raise HTTPException(409, "Invalid reminder transition")
    if publish:
        row.status, row.approved, row.published = "published", True, True
        row.published_by_id, row.published_at = current.user.id, utcnow()
    else:
        row.status, row.published = "canceled", False
    row.version += 1
    audit(db, "clinic.reminder.publish" if publish else "clinic.reminder.cancel", "medical_reminder", row.id, current.user.id)
    db.commit()
    return row

def publication_data(row):
    return fields(row, ("id", "medical_record_id", "version", "prior_version_id", "published_by_id", "created_at",
                        "amendment_id", "source_record_version", "reason", "snapshot"))

def publish_record(db, current, record_id, body):
    record = authored_record(db, current, record_id)
    check_version(record, body.record_version)
    prior = db.scalar(select(MedicalPublication).where(MedicalPublication.medical_record_id == record.id)
                      .order_by(MedicalPublication.version.desc()).limit(1))
    version = prior.version if prior else 0
    if body.expected_version != version: raise HTTPException(409, "Publication changed; reload before retrying")
    amendments = list(db.scalars(select(MedicalAmendment).where(MedicalAmendment.medical_record_id == record.id)
                                .order_by(MedicalAmendment.version)))
    latest = amendments[-1] if amendments else None
    if body.amendment_id != (latest.id if latest else None):
        raise HTTPException(409, "Explicitly select the latest amendment before publishing")
    visit = db.get(Visit, record.visit_id)
    snapshot = {"diagnosis_note": record.diagnosis_note, "care_note": record.care_note,
                "prescriptions": [], "reminders": [], "measurements": []}
    rx_changes, reminder_changes = {}, {}
    for amendment in amendments:
        for key in ("diagnosis_note", "care_note"):
            if key in amendment.changes: snapshot[key] = amendment.changes[key]
        rx_changes.update({entry["prescription_id"]: entry["items"] for entry in amendment.changes.get("prescriptions", [])})
        reminder_changes.update({entry["reminder_id"]: entry for entry in amendment.changes.get("reminders", [])})
    for identifier in body.prescription_ids:
        row = db.get(Prescription, identifier)
        if not row or row.medical_record_id != record.id or row.status != "finalized":
            raise HTTPException(404, "Finalized prescription not found")
        items = rx_changes.get(str(row.id), prescription_data(db, row)["items"])
        snapshot["prescriptions"].append({"id": str(row.id), "version": row.version,
            "items": [{key: item[key] for key in ("medicine_name", "dosage", "frequency", "duration", "instructions")} for item in items]})
    for identifier in body.reminder_ids:
        row = db.get(MedicalReminder, identifier)
        if not row or row.medical_record_id != record.id or row.visit_id != visit.id or row.patient_id != visit.patient_id or row.status != "published":
            raise HTTPException(404, "Published reminder not found")
        correction = reminder_changes.get(str(row.id), {})
        snapshot["reminders"].append({"id": str(row.id), "version": row.version, "title": correction.get("title", row.title),
            "content": correction.get("content", row.content), "due_date": row.due_date})
    for identifier in body.measurement_ids:
        row = db.get(VitalMeasurement, identifier)
        if not row or row.visit_id != visit.id or row.patient_id != visit.patient_id:
            raise HTTPException(404, "Measurement not found")
        if db.scalar(select(VitalMeasurement.id).where(VitalMeasurement.supersedes_id == row.id)):
            raise HTTPException(409, "Select the corrected measurement")
        snapshot["measurements"].append(fields(row, ("id", "height_cm", "weight_kg", "recorded_at")))
    row = MedicalPublication(medical_record_id=record.id, version=version + 1, prior_version_id=prior.id if prior else None,
        published_by_id=current.user.id, amendment_id=body.amendment_id, source_record_version=record.version,
        reason=body.reason, snapshot=jsonable_encoder(snapshot))
    db.add(row)
    db.flush()
    audit(db, "clinic.record.publish", "medical_publication", row.id, current.user.id)
    db.commit()
    return row
