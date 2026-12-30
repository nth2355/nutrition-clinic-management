"""Current permissions plus patient scope; operational access is distinct from clinical access."""
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select, or_
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.shared.models import User
from app.modules.administration.models import Staff
from app.modules.auth.security import Identity, require_permission, find_session
from app.modules.auth.policy import effective_permissions, security_lock
from .models import Patient, Visit, MedicalRecord

OPEN_VISITS = ("registered", "waiting", "in_progress")

def clinic_permission(code):
    def dependency(request: Request, current: Identity = Depends(require_permission(code)),
                   db: Session = Depends(get_db)):
        if request.method not in {"GET", "HEAD", "OPTIONS"}:
            # Same transaction gate as administration's role/account mutations.
            security_lock(db)
            user = db.scalar(select(User).where(User.id == current.user.id).with_for_update()
                             .execution_options(populate_existing=True))
            session = find_session(request, db, lock=True)
            staff = db.scalar(select(Staff).where(Staff.user_id == current.user.id)
                              .execution_options(populate_existing=True))
            if not user or not user.active or not session or (staff and not staff.active):
                raise HTTPException(401, "Authentication required")
            db.expire(user, ["roles"])
            roles = {r.code for r in user.roles if r.code}
            permissions = effective_permissions(user)
            if user.must_change_password or "customer" in roles or code not in permissions:
                raise HTTPException(403, "Permission denied")
            return Identity(user, session, roles, permissions)
        return current
    return dependency

def staff_for(db, current):
    return db.scalar(select(Staff).where(Staff.user_id == current.user.id, Staff.active.is_(True)))

def assigned_condition(current, staff):
    if not staff: return False
    clauses = []
    if "doctor" in current.roles: clauses.append(Visit.provider_id == staff.id)
    if "nurse" in current.roles: clauses.append(Visit.nurse_id == staff.id)
    return or_(*clauses) if clauses else False

def patient_query(db, current):
    query = select(Patient)
    if "clinic.patients.manage" in current.permissions:
        return query
    staff = staff_for(db, current)
    assigned = select(Visit.patient_id).where(Visit.status.in_(OPEN_VISITS), assigned_condition(current, staff))
    if "doctor" in current.roles and "clinic.records.read" in current.permissions:
        authored = select(Visit.patient_id).join(MedicalRecord, MedicalRecord.visit_id == Visit.id).where(
            MedicalRecord.status == "finalized", MedicalRecord.finalized_by_id == current.user.id)
        return query.where(or_(Patient.id.in_(assigned), Patient.id.in_(authored)))
    return query.where(Patient.id.in_(assigned))

def patient_scope(db, current, patient_id, clinical=False, lock=False):
    query = patient_query(db, current).where(Patient.id == patient_id)
    if lock: query = query.with_for_update().execution_options(populate_existing=True)
    patient = db.scalar(query)
    if not patient: raise HTTPException(404, "Patient not found")
    if clinical:
        staff = staff_for(db, current)
        visit = db.scalar(select(Visit.id).where(Visit.patient_id == patient_id,
                          Visit.status.in_(OPEN_VISITS), assigned_condition(current, staff)).limit(1))
        if not visit: raise HTTPException(404, "Patient not found")
    return patient

def visit_scope(db, current, visit_id, write=False, clinical=False):
    query = select(Visit).where(Visit.id == visit_id)
    if write: query = query.with_for_update().execution_options(populate_existing=True)
    visit = db.scalar(query)
    if not visit: raise HTTPException(404, "Visit not found")
    if not clinical and "clinic.visits.assign" in current.permissions:
        return visit
    staff = staff_for(db, current)
    assigned = staff and (("doctor" in current.roles and visit.provider_id == staff.id)
                         or ("nurse" in current.roles and visit.nurse_id == staff.id))
    if assigned and visit.status in OPEN_VISITS: return visit
    if not write and "doctor" in current.roles and "clinic.records.read" in current.permissions:
        record = db.scalar(select(MedicalRecord.id).where(MedicalRecord.visit_id == visit.id,
                          MedicalRecord.status == "finalized", MedicalRecord.finalized_by_id == current.user.id))
        if record: return visit
    raise HTTPException(404, "Visit not found")

def check_version(row, version):
    if row.version != version: raise HTTPException(409, "Record changed; reload before retrying")


def assigned_doctor_for_patient(db, current, patient_id):
    staff = staff_for(db, current)
    if not staff or "doctor" not in current.roles:
        return False
    return db.scalar(select(Visit.id).where(Visit.patient_id == patient_id,
                     Visit.provider_id == staff.id, Visit.status.in_(OPEN_VISITS)).limit(1)) is not None
