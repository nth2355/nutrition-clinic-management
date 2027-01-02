import hashlib
from decimal import Decimal
from fastapi import HTTPException
from sqlalchemy import select,or_
from app.modules.administration.models import Staff
from app.modules.auth.audit import audit
from app.modules.auth.security import utcnow
from .models import Visit,VisitService,Appointment,PatientGuardian,MedicalRecord,VitalMeasurement
from .policy import patient_scope,visit_scope,staff_for,check_version,OPEN_VISITS
from .scheduling import eligible
from .schemas import CLINIC_TZ

def visit_data(row):
    return {k:getattr(row,k) for k in ("id","patient_id","appointment_id","provider_id","nurse_id","guardian_id","status","arrival_time","verified_at","verified_by_id","version","legacy_incomplete")}

def validate_nurse(db,nurse_id):
    if nurse_id:
        nurse=db.scalar(select(Staff).where(Staff.id==nurse_id).with_for_update())
        if not nurse or not nurse.active or not nurse.user or not nurse.user.active or not any(r.code=="nurse" for r in nurse.user.roles):
            raise HTTPException(409,"Nurse is unavailable")

def receive_patient(db,body,current):
    fingerprint=hashlib.sha256(body.model_dump_json(exclude={"idempotency_key"}).encode()).hexdigest()
    existing=db.scalar(select(Visit).where(Visit.idempotency_key==body.idempotency_key))
    if existing:
        if existing.request_fingerprint!=fingerprint:raise HTTPException(409,"Idempotency key payload differs")
        return existing
    patient=patient_scope(db,current,body.patient_id,lock=True)
    if patient.archived:raise HTTPException(409,"Patient is archived")
    appointment=None
    if body.appointment_id:
        appointment=db.scalar(select(Appointment).where(Appointment.id==body.appointment_id).with_for_update())
        if not appointment or appointment.patient_id!=patient.id:raise HTTPException(409,"Appointment patient mismatch")
        prior=db.scalar(select(Visit).where(Visit.appointment_id==appointment.id))
        if prior:
            if prior.request_fingerprint!=fingerprint:raise HTTPException(409,"Reception payload differs")
            return prior
        if appointment.status not in {"pending","confirmed"} or appointment.legacy_incomplete:raise HTTPException(409,"Appointment cannot be received")
        if appointment.provider_id!=body.provider_id or appointment.service_id not in body.service_ids:
            raise HTTPException(409,"Reception must match booked provider and service")
    guardian=db.get(PatientGuardian,(patient.id,body.guardian_id))
    if not guardian or not guardian.verified:raise HTTPException(409,"Verified guardian relationship required")
    for service_id in body.service_ids:eligible(db,body.provider_id,service_id,True)
    validate_nurse(db,body.nurse_id)
    if db.scalar(select(VisitService.visit_id).where(VisitService.patient_id==patient.id,VisitService.service_id.in_(body.service_ids),VisitService.active.is_(True)).limit(1)):
        raise HTTPException(409,"Patient already has an open visit for this service")
    now=utcnow()
    visit=Visit(patient_id=patient.id,appointment_id=body.appointment_id,provider_id=body.provider_id,nurse_id=body.nurse_id,
        guardian_id=body.guardian_id,verified_by_id=current.user.id,verified_at=now,arrival_time=now,
        arrived_at=now.isoformat(timespec="seconds"),status="waiting",legacy_incomplete=False,idempotency_key=body.idempotency_key,request_fingerprint=fingerprint)
    db.add(visit);db.flush()
    for service_id in body.service_ids:db.add(VisitService(visit_id=visit.id,patient_id=patient.id,service_id=service_id,active=True))
    if appointment:appointment.status="checked_in";appointment.version+=1
    audit(db,"clinic.reception.create","visit",visit.id,current.user.id);db.commit()
    return visit

def assign_visit(db,identifier,body,current):
    visit=visit_scope(db,current,identifier,write=True);check_version(visit,body.version)
    if visit.status not in OPEN_VISITS:raise HTTPException(409,"Visit is closed")
    if visit.status=="in_progress" and "clinic.visits.reassign" not in current.permissions:raise HTTPException(403,"Reassignment permission required")
    services=list(db.scalars(select(VisitService.service_id).where(VisitService.visit_id==visit.id)))
    if not services:raise HTTPException(409,"Legacy visit requires service reconciliation")
    for service_id in services:eligible(db,body.provider_id,service_id,True)
    validate_nurse(db,body.nurse_id)
    record=db.scalar(select(MedicalRecord).where(MedicalRecord.visit_id==visit.id).with_for_update())
    if record and record.status=="finalized":raise HTTPException(409,"Finalized record assignment is immutable")
    if record:record.provider_id=body.provider_id;record.version+=1
    visit.provider_id,visit.nurse_id=body.provider_id,body.nurse_id;visit.version+=1
    audit(db,"clinic.visit.assign","visit",visit.id,current.user.id);db.commit()
    return visit

def transition_visit(db,identifier,body,current):
    clinical=body.status in {"in_progress","completed"}
    visit=visit_scope(db,current,identifier,write=True,clinical=clinical);check_version(visit,body.version)
    if clinical:
        staff=staff_for(db,current)
        if "clinic.records.write" not in current.permissions or "doctor" not in current.roles or not staff or visit.provider_id!=staff.id:raise HTTPException(404,"Visit not found")
    elif "clinic.reception.manage" not in current.permissions:raise HTTPException(403,"Permission denied")
    allowed={"registered":{"waiting","canceled"},"waiting":{"in_progress","canceled"},"in_progress":{"completed"}}
    if body.status not in allowed.get(visit.status,set()):raise HTTPException(409,"Invalid visit transition")
    if visit.legacy_incomplete and body.status!="canceled":raise HTTPException(409,"Legacy visit requires reconciliation")
    if body.status=="completed":
        record=db.scalar(select(MedicalRecord).where(MedicalRecord.visit_id==visit.id))
        if not record or record.status!="finalized":raise HTTPException(409,"Finalize medical record before completion")
    visit.status=body.status;visit.version+=1
    audit(db,"clinic.visit."+body.status,"visit",visit.id,current.user.id);db.commit()
    return visit

def measurement_data(row):
    result={k:getattr(row,k) for k in ("id","patient_id","visit_id","height_cm","weight_kg","recorded_at","recorded_by_id","measured_at","note","supersedes_id","correction_reason")}
    result["bmi"]=(Decimal(row.weight_kg)/(Decimal(row.height_cm)/100)**2).quantize(Decimal("0.01"))
    return result

def record_measurement(db,visit_id,body,current):
    visit=visit_scope(db,current,visit_id,write=True,clinical=True)
    if visit.status not in OPEN_VISITS:raise HTTPException(409,"Visit is closed")
    if body.supersedes_id:
        original=db.get(VitalMeasurement,body.supersedes_id)
        if not original or original.visit_id!=visit.id:raise HTTPException(404,"Measurement not found")
        if db.scalar(select(VitalMeasurement.id).where(VitalMeasurement.supersedes_id==original.id)):
            raise HTTPException(409,"Measurement already superseded")
    row=VitalMeasurement(patient_id=visit.patient_id,visit_id=visit.id,recorded_by_id=current.user.id,
        measured_at=body.recorded_at.astimezone(CLINIC_TZ).date(),**body.model_dump())
    db.add(row);db.flush()
    audit(db,"clinic.measurement.record","measurement",row.id,current.user.id);db.commit()
    return row

def reconcile_visit(db,identifier,body,current):
    visit=visit_scope(db,current,identifier,write=True)
    check_version(visit,body.version)
    if not visit.legacy_incomplete or visit.status not in {"registered","waiting"}:
        raise HTTPException(409,"Only incomplete unstarted visits can be reconciled")
    if db.scalar(select(MedicalRecord.id).where(MedicalRecord.visit_id==visit.id)):
        raise HTTPException(409,"Preserve legacy clinical record; cancel stale attendance and create a new care visit")
    patient=patient_scope(db,current,visit.patient_id,lock=True)
    if patient.archived: raise HTTPException(409,"Patient is archived")
    guardian=db.get(PatientGuardian,(visit.patient_id,body.guardian_id))
    if not guardian or not guardian.verified: raise HTTPException(409,"Verified guardian required")
    appt=None
    if visit.appointment_id:
        appt=db.scalar(select(Appointment).where(Appointment.id==visit.appointment_id).with_for_update())
        if appt.status not in {"pending","confirmed","checked_in"}: raise HTTPException(409,"Appointment cannot be received")
        if appt.legacy_incomplete or appt.provider_id!=body.provider_id or appt.service_id not in body.service_ids:
            raise HTTPException(409,"Reconcile appointment before attendance")
    if db.scalar(select(VisitService.visit_id).where(VisitService.patient_id==visit.patient_id,VisitService.service_id.in_(body.service_ids),VisitService.active.is_(True),VisitService.visit_id!=visit.id)):
        raise HTTPException(409,"Patient already has an open visit for this service")
    for service_id in body.service_ids: eligible(db,body.provider_id,service_id,True)
    validate_nurse(db,body.nurse_id)
    for service_id in body.service_ids:
        if not db.get(VisitService,(visit.id,service_id)):
            db.add(VisitService(visit_id=visit.id,patient_id=visit.patient_id,service_id=service_id,active=True))
    if appt and appt.status!="checked_in":
        appt.status="checked_in";appt.version+=1
        audit(db,"clinic.appointment.checked_in","appointment",appt.id,current.user.id)
    visit.provider_id,visit.nurse_id,visit.guardian_id=body.provider_id,body.nurse_id,body.guardian_id
    visit.arrival_time=body.arrival_time
    visit.verified_at,visit.verified_by_id=utcnow(),current.user.id
    visit.legacy_incomplete=False;visit.status="waiting";visit.version+=1
    audit(db,"clinic.visit.reconcile","visit",visit.id,current.user.id);db.commit()
    return visit
