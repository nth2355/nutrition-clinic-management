from uuid import UUID
from fastapi import APIRouter,Depends,Query
from sqlalchemy import select,or_
from sqlalchemy.orm import Session,aliased
from app.db.session import get_db
from app.modules.administration.models import Staff,Service
from .models import Visit,MedicalRecord,Patient
from .policy import clinic_permission,staff_for,OPEN_VISITS
from .patients import page

router=APIRouter()

@router.get("/options")
def options(current=Depends(clinic_permission("clinic.visits.read")),db:Session=Depends(get_db)):
    staff=[]
    for row in db.scalars(select(Staff).where(Staff.active.is_(True)).order_by(Staff.display_name)):
        if not row.user or not row.user.active or row.user.must_change_password: continue
        codes={role.code for role in row.user.roles}
        if "customer" in codes: continue
        for code in ("doctor","nurse"):
            if code in codes: staff.append({"id":row.id,"name":row.display_name,"role":code})
    services=[{"id":s.id,"name":s.name} for s in db.scalars(select(Service).where(Service.active.is_(True),Service.category.in_(("general","pediatrics","combined"))).order_by(Service.name))]
    return {"staff":staff,"services":services,"current_staff_id":staff_for(db,current).id if staff_for(db,current) else None}

@router.get("/records")
def records(patient_id:UUID|None=None,limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0),
            current=Depends(clinic_permission("clinic.records.read")),db:Session=Depends(get_db)):
    staff=staff_for(db,current)
    care=aliased(Visit)
    patients=select(care.patient_id).where(care.provider_id==staff.id if staff else False,care.status.in_(OPEN_VISITS))
    query=select(MedicalRecord).join(Visit,Visit.id==MedicalRecord.visit_id).where(or_(
        (Visit.provider_id==staff.id if staff else False)&Visit.status.in_(OPEN_VISITS),
        (MedicalRecord.status=="finalized")&or_(MedicalRecord.finalized_by_id==current.user.id,Visit.patient_id.in_(patients))))
    if not staff or "doctor" not in current.roles: query=query.where(False)
    if patient_id: query=query.where(Visit.patient_id==patient_id)
    def data(row):
        visit=db.get(Visit,row.visit_id)
        return {"id":row.id,"visit_id":row.visit_id,"patient_id":visit.patient_id,"patient_name":db.get(Patient,visit.patient_id).full_name,
                "status":row.status,"version":row.version,"finalized_at":row.finalized_at}
    return page(db,query.order_by(MedicalRecord.created_at.desc(),MedicalRecord.id),data,limit,offset)

@router.get("/guardians")
def guardian_search(q:str=Query(min_length=2,max_length=100),limit:int=Query(25,ge=1,le=100),offset:int=Query(0,ge=0),
                    current=Depends(clinic_permission("clinic.patients.manage")),db:Session=Depends(get_db)):
    from .models import Guardian
    query=select(Guardian).where(or_(Guardian.full_name.ilike("%"+q+"%"),Guardian.phone.ilike("%"+q+"%"))).order_by(Guardian.full_name,Guardian.id)
    return page(db,query,lambda g:{"id":g.id,"full_name":g.full_name,"phone":g.phone,"id_document_masked":g.id_document_masked},limit,offset)
