from uuid import uuid4
from fastapi import HTTPException
from sqlalchemy import select, func
from app.modules.auth.audit import audit
from app.modules.auth.security import utcnow
from .models import Patient, Guardian, PatientGuardian, Visit
from .policy import patient_scope, check_version, OPEN_VISITS

def patient_data(patient, clinical=False, nurse=False):
    result = {key: getattr(patient, key) for key in ("id", "public_code", "full_name", "birth_date", "gender", "archived", "version")}
    result["legacy_incomplete"] = patient.birth_date is None or patient.gender not in {"male","female","other","unknown"}
    if clinical:
        result["allergy_note"] = patient.allergy_note
        if not nurse: result["medical_history_note"] = patient.medical_history_note
    return result

def page(db, query, serializer, limit, offset):
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    return {"items": [serializer(row) for row in db.scalars(query.limit(limit).offset(offset))],
            "total": total, "limit": limit, "offset": offset}

def create_patient(db, body, current):
    patient = Patient(public_code="NC" + uuid4().hex[:18].upper(), **body.model_dump(), archived=False)
    db.add(patient); db.flush()
    audit(db, "clinic.patient.create", "patient", patient.id, current.user.id)
    db.commit()
    return patient

def update_patient(db, patient_id, body, current):
    patient = patient_scope(db, current, patient_id, lock=True)
    check_version(patient, body.version)
    if body.archived and db.scalar(select(Visit.id).where(Visit.patient_id == patient.id, Visit.status.in_(OPEN_VISITS)).limit(1)):
        raise HTTPException(409, "Complete or cancel active visits before archiving")
    for key, value in body.model_dump(exclude={"version"}).items(): setattr(patient, key, value)
    patient.version += 1
    audit(db, "clinic.patient.update", "patient", patient.id, current.user.id)
    db.commit()
    return patient

def guardian_data(link):
    return {"guardian_id": link.guardian_id, "full_name": link.guardian.full_name,
            "phone": link.guardian.phone, "id_document_masked": link.guardian.id_document_masked,
            "relationship_type": link.relationship_type, "is_primary": link.is_primary,
            "verified": link.verified, "verified_by_id": link.verified_by_id, "verified_at": link.verified_at}

def save_guardian(db, patient_id, body, current, guardian_id=None):
    patient = patient_scope(db, current, patient_id, lock=True)
    existing = db.get(PatientGuardian, (patient_id, guardian_id)) if guardian_id else None
    if guardian_id and not existing: raise HTTPException(404, "Guardian relationship not found")
    if body.is_primary and db.scalar(select(PatientGuardian.guardian_id).where(
        PatientGuardian.patient_id == patient_id, PatientGuardian.is_primary.is_(True),
        PatientGuardian.guardian_id != guardian_id if guardian_id else True)):
        raise HTTPException(409, "A primary guardian already exists")
    if existing:
        link = existing
        if body.guardian_id and body.guardian_id != guardian_id: raise HTTPException(422, "Guardian identity cannot change")
        if body.full_name:
            # Do not silently overwrite a shared guardian from this patient form.
            others = db.scalar(select(func.count()).select_from(PatientGuardian).where(PatientGuardian.guardian_id == guardian_id))
            if others > 1: raise HTTPException(409, "Shared guardian identity requires a separate verified update")
            existing.guardian.full_name, existing.guardian.phone = body.full_name, body.phone
            existing.guardian.id_document_masked = body.id_document_masked
    else:
        guardian = db.get(Guardian, body.guardian_id) if body.guardian_id else Guardian(
            full_name=body.full_name, phone=body.phone, id_document_masked=body.id_document_masked)
        if not guardian: raise HTTPException(404, "Guardian not found")
        db.add(guardian); db.flush()
        if db.get(PatientGuardian, (patient_id, guardian.id)):
            raise HTTPException(409, "Guardian already linked")
        link = PatientGuardian(patient_id=patient_id, guardian_id=guardian.id)
        db.add(link)
    link.relationship_type, link.is_primary, link.verified = body.relationship_type, body.is_primary, body.verified
    link.verified_by_id = current.user.id if body.verified else None
    link.verified_at = utcnow() if body.verified else None
    db.flush()
    audit(db, "clinic.guardian.update" if existing else "clinic.guardian.link", "patient", patient.id, current.user.id)
    db.commit()
    return link
