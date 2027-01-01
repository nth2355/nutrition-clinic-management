from datetime import date
from uuid import UUID
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func, or_
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.modules.auth.audit import audit
from .models import Patient, PatientGuardian
from .schemas import PatientCreate, PatientUpdate, GuardianBody, ClinicalProfileBody
from .policy import clinic_permission, patient_query, patient_scope, check_version, assigned_doctor_for_patient
from .patients import patient_data, page, create_patient, update_patient, guardian_data, save_guardian

router = APIRouter(prefix="/clinic", tags=["clinic"])

@router.get("/patients")
def patients(q: str = Query("", max_length=100), archived: bool | None = False,
             gender: str | None = None, limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
             current=Depends(clinic_permission("clinic.patients.read")), db: Session = Depends(get_db)):
    query = patient_query(db, current)
    if q: query = query.where(or_(Patient.full_name.ilike("%"+q+"%"), Patient.public_code.ilike("%"+q+"%")))
    if archived is not None: query = query.where(Patient.archived == archived)
    if gender: query = query.where(Patient.gender == gender)
    return page(db, query.order_by(Patient.full_name, Patient.id), patient_data, limit, offset)

@router.get("/patients/duplicates")
def duplicates(full_name: str = Query(min_length=1, max_length=150), birth_date: date = Query(),
               current=Depends(clinic_permission("clinic.patients.manage")), db: Session = Depends(get_db)):
    query = select(Patient).where(func.lower(func.trim(Patient.full_name)) == full_name.strip().lower(), Patient.birth_date == birth_date)
    return page(db, query.order_by(Patient.id), patient_data, 25, 0)

@router.post("/patients", status_code=201)
def patient_create(body: PatientCreate, current=Depends(clinic_permission("clinic.patients.manage")), db: Session = Depends(get_db)):
    return patient_data(create_patient(db, body, current))

@router.get("/patients/{patient_id}")
def patient_detail(patient_id: UUID, current=Depends(clinic_permission("clinic.patients.read")), db: Session = Depends(get_db)):
    return patient_data(patient_scope(db, current, patient_id))

@router.put("/patients/{patient_id}")
def patient_update(patient_id: UUID, body: PatientUpdate, current=Depends(clinic_permission("clinic.patients.manage")), db: Session = Depends(get_db)):
    return patient_data(update_patient(db, patient_id, body, current))

@router.get("/patients/{patient_id}/guardians")
def guardians(patient_id: UUID, current=Depends(clinic_permission("clinic.patients.read")), db: Session = Depends(get_db)):
    patient_scope(db, current, patient_id)
    return {"items": [guardian_data(link) for link in db.scalars(select(PatientGuardian).where(PatientGuardian.patient_id == patient_id))]}

@router.post("/patients/{patient_id}/guardians", status_code=201)
def guardian_create(patient_id: UUID, body: GuardianBody, current=Depends(clinic_permission("clinic.patients.manage")), db: Session = Depends(get_db)):
    return guardian_data(save_guardian(db, patient_id, body, current))

@router.put("/patients/{patient_id}/guardians/{guardian_id}")
def guardian_update(patient_id: UUID, guardian_id: UUID, body: GuardianBody,
                    current=Depends(clinic_permission("clinic.patients.manage")), db: Session = Depends(get_db)):
    return guardian_data(save_guardian(db, patient_id, body, current, guardian_id))

@router.get("/patients/{patient_id}/clinical-profile")
def clinical_profile(patient_id: UUID, current=Depends(clinic_permission("clinic.profile.read")), db: Session = Depends(get_db)):
    patient = patient_scope(db, current, patient_id, clinical=True)
    return patient_data(patient, clinical=True, nurse=not assigned_doctor_for_patient(db, current, patient_id))

@router.put("/patients/{patient_id}/clinical-profile")
def clinical_profile_update(patient_id: UUID, body: ClinicalProfileBody,
                            current=Depends(clinic_permission("clinic.profile.update")), db: Session = Depends(get_db)):
    patient = patient_scope(db, current, patient_id, clinical=True, lock=True)
    if not assigned_doctor_for_patient(db, current, patient_id):
        raise HTTPException(404, "Patient not found")
    check_version(patient, body.version)
    patient.allergy_note, patient.medical_history_note = body.allergy_note, body.medical_history_note
    patient.version += 1
    audit(db, "clinic.profile.update", "patient", patient.id, current.user.id)
    db.commit()
    return patient_data(patient, clinical=True)

from .appointment_router import router as appointment_router
router.include_router(appointment_router)

from .reception_router import router as reception_router
router.include_router(reception_router)

from .clinical_router import router as clinical_router
router.include_router(clinical_router)

from .publication_router import router as publication_router
router.include_router(publication_router)

from .frontend_router import router as frontend_router
router.include_router(frontend_router)
