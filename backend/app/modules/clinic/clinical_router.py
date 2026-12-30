from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from .policy import clinic_permission
from .models import MedicalRecord, Prescription
from .clinical_schemas import RecordBody, VersionBody, PrescriptionBody, PrescriptionUpdate, AmendmentBody
from .clinical import scoped_record, save_record, record_data, save_prescription, prescription_data, finalize_record, amend_record, amendment_data

router = APIRouter()

@router.put("/visits/{visit_id}/record")
def record_save(visit_id: UUID, body: RecordBody, current=Depends(clinic_permission("clinic.records.write")), db: Session=Depends(get_db)):
    return record_data(db, save_record(db, current, visit_id, body))

@router.get("/visits/{visit_id}/record")
def visit_record(visit_id: UUID, current=Depends(clinic_permission("clinic.records.read")), db: Session=Depends(get_db)):
    identifier = db.scalar(select(MedicalRecord.id).where(MedicalRecord.visit_id == visit_id))
    if not identifier: raise HTTPException(404, "Medical record not found")
    return record_data(db, scoped_record(db, current, identifier))

@router.get("/records/{record_id}")
def record_detail(record_id: UUID, current=Depends(clinic_permission("clinic.records.read")), db: Session=Depends(get_db)):
    return record_data(db, scoped_record(db, current, record_id))

@router.post("/records/{record_id}/finalize")
def record_finalize(record_id: UUID, body: VersionBody, current=Depends(clinic_permission("clinic.records.finalize")), db: Session=Depends(get_db)):
    return record_data(db, finalize_record(db, current, record_id, body))

@router.post("/records/{record_id}/prescriptions", status_code=201)
def prescription_create(record_id: UUID, body: PrescriptionBody, current=Depends(clinic_permission("clinic.prescriptions.write")), db: Session=Depends(get_db)):
    return prescription_data(db, save_prescription(db, current, record_id, body))

@router.get("/prescriptions/{prescription_id}")
def prescription_detail(prescription_id: UUID, current=Depends(clinic_permission("clinic.records.read")), db: Session=Depends(get_db)):
    row = db.get(Prescription, prescription_id)
    if not row: raise HTTPException(404, "Prescription not found")
    scoped_record(db, current, row.medical_record_id)
    return prescription_data(db, row)

@router.put("/prescriptions/{prescription_id}")
def prescription_update(prescription_id: UUID, body: PrescriptionUpdate, current=Depends(clinic_permission("clinic.prescriptions.write")), db: Session=Depends(get_db)):
    row = db.get(Prescription, prescription_id)
    if not row: raise HTTPException(404, "Prescription not found")
    return prescription_data(db, save_prescription(db, current, row.medical_record_id, body, row.id))

@router.post("/records/{record_id}/amendments", status_code=201)
def record_amend(record_id: UUID, body: AmendmentBody, current=Depends(clinic_permission("clinic.records.amend")), db: Session=Depends(get_db)):
    return amendment_data(amend_record(db, current, record_id, body))
