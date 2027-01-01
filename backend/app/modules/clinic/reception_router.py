from datetime import date,datetime,time,timedelta
from uuid import UUID
from fastapi import APIRouter,Depends,Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from .models import Visit,VitalMeasurement
from .policy import clinic_permission,visit_scope,patient_scope,staff_for,assigned_condition,OPEN_VISITS
from .schemas import ReceptionBody,AssignmentBody,VisitTransition,MeasurementBody,CLINIC_TZ
from .patients import page
from .reception import visit_data,receive_patient,assign_visit,transition_visit,measurement_data,record_measurement

router=APIRouter()
@router.post("/receptions",status_code=201)
def receive(body:ReceptionBody,current=Depends(clinic_permission("clinic.reception.manage")),db:Session=Depends(get_db)):
    return visit_data(receive_patient(db,body,current))

@router.get("/visits")
def queue(day:date|None=None,status:str|None=None,limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0),
          current=Depends(clinic_permission("clinic.visits.read")),db:Session=Depends(get_db)):
    query=select(Visit)
    if "clinic.visits.assign" not in current.permissions:query=query.where(assigned_condition(current,staff_for(db,current)),Visit.status.in_(OPEN_VISITS))
    if day:
        start=datetime.combine(day,time(),CLINIC_TZ);query=query.where(Visit.arrival_time>=start,Visit.arrival_time<start+timedelta(days=1))
    if status:query=query.where(Visit.status==status)
    return page(db,query.order_by(Visit.arrival_time,Visit.id),visit_data,limit,offset)

@router.get("/visits/{identifier}")
def detail(identifier:UUID,current=Depends(clinic_permission("clinic.visits.read")),db:Session=Depends(get_db)):
    return visit_data(visit_scope(db,current,identifier))

@router.put("/visits/{identifier}/assignment")
def assignment(identifier:UUID,body:AssignmentBody,current=Depends(clinic_permission("clinic.visits.assign")),db:Session=Depends(get_db)):
    return visit_data(assign_visit(db,identifier,body,current))

@router.post("/visits/{identifier}/transition")
def transition(identifier:UUID,body:VisitTransition,current=Depends(clinic_permission("clinic.visits.read")),db:Session=Depends(get_db)):
    return visit_data(transition_visit(db,identifier,body,current))

@router.post("/visits/{identifier}/measurements",status_code=201)
def measure(identifier:UUID,body:MeasurementBody,current=Depends(clinic_permission("clinic.measurements.create")),db:Session=Depends(get_db)):
    return measurement_data(record_measurement(db,identifier,body,current))

@router.get("/visits/{identifier}/measurements")
def measurements(identifier:UUID,current=Depends(clinic_permission("clinic.measurements.read")),db:Session=Depends(get_db)):
    visit_scope(db,current,identifier,clinical=True)
    return {"items":[measurement_data(r) for r in db.scalars(select(VitalMeasurement).where(VitalMeasurement.visit_id==identifier).order_by(VitalMeasurement.recorded_at,VitalMeasurement.id))]}

@router.get("/patients/{identifier}/measurements")
def history(identifier:UUID,limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0),
            current=Depends(clinic_permission("clinic.measurements.read")),db:Session=Depends(get_db)):
    patient_scope(db,current,identifier,clinical=True)
    return page(db,select(VitalMeasurement).where(VitalMeasurement.patient_id==identifier).order_by(VitalMeasurement.recorded_at.desc(),VitalMeasurement.id),measurement_data,limit,offset)

from .schemas import LegacyVisitReconcile
from .reception import reconcile_visit
@router.post("/visits/{identifier}/reconcile")
def reconcile(identifier:UUID,body:LegacyVisitReconcile,current=Depends(clinic_permission("clinic.reception.manage")),db:Session=Depends(get_db)):
    return visit_data(reconcile_visit(db,identifier,body,current))
