"""Clinician-authored records. Finalized originals are never updated."""
from fastapi import HTTPException
from sqlalchemy import select, delete, func
from app.modules.auth.audit import audit
from app.modules.auth.security import utcnow
from .models import Visit, MedicalRecord, Prescription, PrescriptionItem, MedicalAmendment, MedicalReminder
from .policy import staff_for, assigned_doctor_for_patient, check_version

CONTENT = ("symptoms", "findings", "diagnosis_note", "care_note")

def fields(row, names):
    return {name: getattr(row, name) for name in names}

def doctor_visit(db, current, visit_id):
    visit = db.scalar(select(Visit).where(Visit.id == visit_id).with_for_update())
    staff = staff_for(db, current)
    if not visit or not staff or "doctor" not in current.roles or visit.provider_id != staff.id:
        raise HTTPException(404, "Visit not found")
    if visit.status != "in_progress" or visit.legacy_incomplete:
        raise HTTPException(409, "An active examination is required")
    return visit

def scoped_record(db, current, identifier, write=False, amend=False):
    row = db.get(MedicalRecord, identifier)
    if not row:
        raise HTTPException(404, "Medical record not found")
    visit = db.get(Visit, row.visit_id)
    staff = staff_for(db, current)
    own = row.status == "finalized" and row.finalized_by_id == current.user.id
    assigned = staff and visit.provider_id == staff.id and visit.status in {"registered", "waiting", "in_progress"}
    history = row.status == "finalized" and assigned_doctor_for_patient(db, current, visit.patient_id)
    if "doctor" not in current.roles or not staff or not (own or assigned or history):
        raise HTTPException(404, "Medical record not found")
    if amend:
        if not own:
            raise HTTPException(403, "Only the finalizing clinician may amend this record")
    elif write:
        doctor_visit(db, current, visit.id)
    if write or amend:
        row = db.scalar(select(MedicalRecord).where(MedicalRecord.id == identifier).with_for_update().execution_options(populate_existing=True))
    if write and row.status != "draft":
        raise HTTPException(409, "Finalized medical record is immutable")
    return row

def prescription_data(db, row):
    result = fields(row, ("id", "medical_record_id", "status", "notes", "created_by_id", "finalized_at", "version"))
    result["items"] = [fields(item, ("id", "medicine_name", "dosage", "frequency", "duration", "instructions"))
                       for item in db.scalars(select(PrescriptionItem).where(PrescriptionItem.prescription_id == row.id).order_by(PrescriptionItem.created_at, PrescriptionItem.id))]
    return result

def record_data(db, row):
    result = fields(row, ("id", "visit_id", "provider_id", "status", *CONTENT, "created_by_id", "finalized_by_id", "finalized_at", "version", "legacy_incomplete"))
    result["prescriptions"] = [prescription_data(db, rx) for rx in db.scalars(select(Prescription).where(Prescription.medical_record_id == row.id).order_by(Prescription.created_at, Prescription.id))]
    result["amendments"] = [amendment_data(a) for a in db.scalars(select(MedicalAmendment).where(MedicalAmendment.medical_record_id == row.id).order_by(MedicalAmendment.version))]
    return result

def amendment_data(row):
    return fields(row, ("id", "medical_record_id", "version", "author_id", "reason", "changes", "created_at"))

def save_record(db, current, visit_id, body):
    visit = doctor_visit(db, current, visit_id)
    row = db.scalar(select(MedicalRecord).where(MedicalRecord.visit_id == visit.id).with_for_update())
    if row:
        if row.status != "draft": raise HTTPException(409, "Finalized medical record is immutable")
        check_version(row, body.version)
        row.version += 1
    else:
        if body.version != 0: raise HTTPException(409, "Record version mismatch")
        row = MedicalRecord(visit_id=visit.id, provider_id=visit.provider_id, created_by_id=current.user.id, legacy_incomplete=False)
        db.add(row)
    for key in CONTENT: setattr(row, key, getattr(body, key).strip())
    db.flush()
    audit(db, "clinic.record.save", "medical_record", row.id, current.user.id)
    db.commit()
    return row

def save_prescription(db, current, record_id, body, identifier=None):
    record = scoped_record(db, current, record_id, write=True)
    if identifier:
        row = db.scalar(select(Prescription).where(Prescription.id == identifier, Prescription.medical_record_id == record.id).with_for_update())
        if not row: raise HTTPException(404, "Prescription not found")
        if row.status != "draft": raise HTTPException(409, "Finalized prescription is immutable")
        check_version(row, body.version)
        db.execute(delete(PrescriptionItem).where(PrescriptionItem.prescription_id == row.id))
        row.version += 1
    else:
        row = Prescription(medical_record_id=record.id, created_by_id=current.user.id)
        db.add(row)
        db.flush()
    row.notes = body.notes
    for item in body.items:
        db.add(PrescriptionItem(prescription_id=row.id, **item.model_dump()))
    db.flush()
    audit(db, "clinic.prescription.save", "prescription", row.id, current.user.id)
    db.commit()
    return row

def finalize_record(db, current, identifier, body):
    row = scoped_record(db, current, identifier, write=True)
    check_version(row, body.version)
    if row.legacy_incomplete or any(not (getattr(row, key) or "").strip() for key in CONTENT):
        raise HTTPException(422, "Complete examination content before finalizing")
    now = utcnow()
    for rx in db.scalars(select(Prescription).where(Prescription.medical_record_id == row.id).with_for_update()):
        if not db.scalar(select(PrescriptionItem.id).where(PrescriptionItem.prescription_id == rx.id).limit(1)):
            raise HTTPException(422, "Prescription items are required")
        rx.status, rx.finalized_at, rx.version = "finalized", now, rx.version + 1
    db.flush()
    row.status, row.finalized_at, row.finalized_by_id = "finalized", now, current.user.id
    row.version += 1
    audit(db, "clinic.record.finalize", "medical_record", row.id, current.user.id)
    db.commit()
    return row

def amend_record(db, current, identifier, body):
    record = scoped_record(db, current, identifier, amend=True)
    version = db.scalar(select(func.coalesce(func.max(MedicalAmendment.version), 0)).where(MedicalAmendment.medical_record_id == record.id))
    if version != body.expected_version: raise HTTPException(409, "Amendments changed; reload before retrying")
    for correction in body.prescriptions:
        rx = db.get(Prescription, correction.prescription_id)
        if not rx or rx.medical_record_id != record.id or rx.status != "finalized":
            raise HTTPException(404, "Finalized prescription not found")
    for correction in body.reminders:
        reminder = db.get(MedicalReminder, correction.reminder_id)
        if not reminder or reminder.medical_record_id != record.id or reminder.visit_id != record.visit_id or reminder.status != "published":
            raise HTTPException(404, "Published reminder not found")
    row = MedicalAmendment(medical_record_id=record.id, version=version + 1, author_id=current.user.id,
        reason=body.reason, changes=body.model_dump(mode="json", exclude={"expected_version", "reason"}, exclude_none=True))
    db.add(row)
    db.flush()
    audit(db, "clinic.record.amend", "medical_amendment", row.id, current.user.id)
    db.commit()
    return row
