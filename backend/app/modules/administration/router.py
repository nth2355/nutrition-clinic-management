from datetime import date
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.shared.models import User, Role, Permission
from app.modules.customer_portal.models import CustomerAccount
from app.modules.auth.security import require_permission, revoke_sessions
from app.modules.auth.passwords import hash_password
from app.modules.auth.policy import security_lock, ROLE_CEILINGS, PERMISSIONS
from app.modules.auth.audit import audit
from .models import Staff, StaffSchedule, Service
from .schemas import (UserCreate, UserUpdate, StatusBody, ResetPassword, RoleAssignment,
                      RolePermissions, StaffBody, ScheduleBody, ServiceBody)

router = APIRouter(prefix="/admin", tags=["administration"])


def user_data(user):
    return {"id": str(user.id), "login_name": user.login_name, "active": user.active,
            "must_change_password": user.must_change_password,
            "role_codes": sorted(r.code for r in user.roles if r.code)}


def role_data(role):
    return {"id": str(role.id), "code": role.code, "name": role.name,
            "permission_codes": sorted(p.code for p in role.permissions),
            "allowed_permission_codes": sorted(ROLE_CEILINGS.get(role.code, set())),
            "protected": role.code in {"admin", "customer"}}


def staff_data(staff):
    return {"id": str(staff.id), "display_name": staff.display_name,
            "job_title": staff.job_title, "active": staff.active,
            "user_id": str(staff.user_id) if staff.user_id else None,
            "login_name": staff.user.login_name if staff.user else None,
            "role_codes": sorted(r.code for r in staff.user.roles if r.code) if staff.user else []}


def schedule_data(schedule):
    return {"id": str(schedule.id), "staff_id": str(schedule.staff_id),
            "staff_name": schedule.staff.display_name, "work_date": schedule.work_date,
            "start_time": schedule.start_time, "end_time": schedule.end_time,
            "canceled": schedule.canceled}


def service_data(service):
    return {"id": str(service.id), "code": service.code, "name": service.name,
            "category": service.category, "active": service.active}


def page(db, query, serializer, limit, offset):
    total = db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
    return {"items": [serializer(row) for row in db.scalars(query.limit(limit).offset(offset))],
            "total": total, "limit": limit, "offset": offset}


def employee(db, user_id, lock=False):
    query = select(User).where(User.id == user_id)
    user = db.scalar(query.with_for_update() if lock else query)
    if not user:
        raise HTTPException(404, "Account not found")
    if any(r.code == "customer" for r in user.roles) or db.scalar(
            select(CustomerAccount.id).where(CustomerAccount.user_id == user.id)):
        raise HTTPException(403, "Customer account lifecycle is outside this module")
    return user


def role_selection(db, codes):
    codes = set(codes)
    if "customer" in codes or not codes or not codes <= (ROLE_CEILINGS.keys() - {"customer"}):
        raise HTTPException(422, "Invalid staff roles")
    roles = list(db.scalars(select(Role).where(Role.code.in_(codes))))
    if len(roles) != len(codes):
        raise HTTPException(422, "Role catalog is not initialized")
    return roles


def protect_last_admin(db, user):
    if not any(r.code == "admin" for r in user.roles) or not user.active:
        return
    others = list(db.scalars(select(User).where(User.id != user.id, User.active.is_(True),
                    User.password_hash.is_not(None), User.roles.any(Role.code == "admin"))))
    if not any(u.staff is None or u.staff.active for u in others):
        raise HTTPException(409, "The last active administrator must be retained")


@router.get("/users")
def users(q: str = Query("", max_length=100), active: bool | None = None,
          role: str | None = None, limit: int = Query(25, ge=1, le=100),
          offset: int = Query(0, ge=0), current=Depends(require_permission("users.read")),
          db: Session = Depends(get_db)):
    query = select(User).where(~User.roles.any(Role.code == "customer"),
                              ~User.id.in_(select(CustomerAccount.user_id)))
    if q: query = query.where(User.login_name.ilike(f"%{q}%"))
    if active is not None: query = query.where(User.active == active)
    if role: query = query.where(User.roles.any(Role.code == role))
    return page(db, query.order_by(User.login_name), user_data, limit, offset)


@router.post("/users", status_code=201)
def create_user(body: UserCreate, current=Depends(require_permission("users.create")),
                db: Session = Depends(get_db)):
    security_lock(db)
    roles = role_selection(db, body.role_codes)
    user = User(login_name=body.login_name.lower(), password_hash=hash_password(
        body.temporary_password.get_secret_value()), active=True, must_change_password=True)
    user.roles = roles
    db.add(user); db.flush()
    audit(db, "users.create", "user", user.id, current.user.id)
    db.commit()
    return user_data(user)


@router.patch("/users/{user_id}")
def update_user(user_id: UUID, body: UserUpdate, current=Depends(require_permission("users.update")),
                db: Session = Depends(get_db)):
    security_lock(db)
    user = employee(db, user_id, True)
    user.login_name = body.login_name.lower()
    audit(db, "users.update", "user", user.id, current.user.id)
    db.commit()
    return user_data(user)


@router.patch("/users/{user_id}/status")
def user_status(user_id: UUID, body: StatusBody, current=Depends(require_permission("users.disable")),
                db: Session = Depends(get_db)):
    security_lock(db)
    user = employee(db, user_id, True)
    if not body.active:
        protect_last_admin(db, user)
        revoke_sessions(db, user.id)
    user.active = body.active
    audit(db, "users.status", "user", user.id, current.user.id)
    db.commit()
    return user_data(user)


@router.post("/users/{user_id}/reset-password")
def reset_password(user_id: UUID, body: ResetPassword,
                   current=Depends(require_permission("users.reset_password")),
                   db: Session = Depends(get_db)):
    security_lock(db)
    user = employee(db, user_id, True)
    if user.id == current.user.id:
        raise HTTPException(403, "Use the change-password flow for your account")
    user.password_hash = hash_password(body.temporary_password.get_secret_value())
    user.must_change_password = True
    revoke_sessions(db, user.id)
    audit(db, "users.reset_password", "user", user.id, current.user.id)
    db.commit()
    return {"status": "password_reset"}


@router.post("/users/{user_id}/revoke-sessions")
def revoke(user_id: UUID, current=Depends(require_permission("users.revoke_sessions")),
           db: Session = Depends(get_db)):
    security_lock(db)
    user = employee(db, user_id, True)
    revoke_sessions(db, user.id)
    audit(db, "users.revoke_sessions", "user", user.id, current.user.id)
    db.commit()
    return {"status": "sessions_revoked"}


@router.put("/users/{user_id}/roles")
def assign_roles(user_id: UUID, body: RoleAssignment,
                 current=Depends(require_permission("roles.assign")), db: Session = Depends(get_db)):
    security_lock(db)
    user = employee(db, user_id, True)
    if user.id == current.user.id:
        raise HTTPException(403, "Self role changes are forbidden")
    roles = role_selection(db, body.role_codes)
    if not any(r.code == "admin" for r in roles):
        protect_last_admin(db, user)
    user.roles = roles
    audit(db, "roles.assign", "user", user.id, current.user.id)
    db.commit()
    return user_data(user)


@router.get("/roles")
def roles(current=Depends(require_permission("roles.read")), db: Session = Depends(get_db)):
    return {"items": [role_data(r) for r in db.scalars(select(Role).where(Role.code.is_not(None)).order_by(Role.code))]}


@router.get("/permissions")
def permissions(current=Depends(require_permission("permissions.read")), db: Session = Depends(get_db)):
    return {"items": sorted(PERMISSIONS)}


@router.put("/roles/{code}/permissions")
def role_permissions(code: str, body: RolePermissions,
                     current=Depends(require_permission("permissions.manage")), db: Session = Depends(get_db)):
    security_lock(db)
    if code in {"admin", "customer"} or code in current.roles:
        raise HTTPException(403, "Protected or own-role permissions cannot be changed")
    requested = set(body.permission_codes)
    if code not in ROLE_CEILINGS or not requested <= ROLE_CEILINGS[code]:
        raise HTTPException(422, "Permissions exceed the policy ceiling")
    if any(not p.endswith(".read") and p.split(".")[0] + ".read" not in requested for p in requested):
        raise HTTPException(422, "Write permissions require the matching read permission")
    role = db.scalar(select(Role).where(Role.code == code).with_for_update())
    if not role: raise HTTPException(404, "Role not found")
    role.permissions = list(db.scalars(select(Permission).where(Permission.code.in_(requested))))
    audit(db, "permissions.change", "role", role.id, current.user.id)
    db.commit()
    return role_data(role)


@router.get("/staff/account-options")
def account_options(current=Depends(require_permission("staff.read")), db: Session = Depends(get_db)):
    query = select(User).where(~User.roles.any(Role.code == "customer"),
                              ~User.id.in_(select(CustomerAccount.user_id)))
    if "admin" not in current.roles:
        query = query.where(~User.roles.any(Role.code == "admin"))
    # Bounded minimal directory; includes linked accounts so edit forms can preserve their link.
    return {"items": [{"id": str(u.id), "login_name": u.login_name}
                     for u in db.scalars(query.order_by(User.login_name).limit(500))]}


@router.get("/staff")
def staff_list(q: str = Query("", max_length=150), role: str | None = None,
               job_title: str = Query("", max_length=100), active: bool | None = None,
               limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
               current=Depends(require_permission("staff.read")), db: Session = Depends(get_db)):
    query = select(Staff)
    if q: query = query.where(Staff.display_name.ilike(f"%{q}%"))
    if job_title: query = query.where(Staff.job_title.ilike(f"%{job_title}%"))
    if role: query = query.where(Staff.user.has(User.roles.any(Role.code == role)))
    if active is not None: query = query.where(Staff.active == active)
    return page(db, query.order_by(Staff.display_name), staff_data, limit, offset)


def validate_staff_link(db, current, user_id):
    if not user_id: return
    user = employee(db, user_id, True)
    if any(r.code == "admin" for r in user.roles) and "admin" not in current.roles:
        raise HTTPException(403, "Only administrators may manage administrator staff records")


@router.post("/staff", status_code=201)
def create_staff(body: StaffBody, current=Depends(require_permission("staff.create")),
                 db: Session = Depends(get_db)):
    security_lock(db)
    validate_staff_link(db, current, body.user_id)
    if body.user_id and not body.active:
        protect_last_admin(db, employee(db, body.user_id))
        revoke_sessions(db, body.user_id)
    staff = Staff(**body.model_dump())
    db.add(staff); db.flush()
    audit(db, "staff.create", "staff", staff.id, current.user.id)
    db.commit()
    return staff_data(staff)


@router.get("/staff/{staff_id}")
def staff_detail(staff_id: UUID, current=Depends(require_permission("staff.read")), db: Session = Depends(get_db)):
    staff = db.get(Staff, staff_id)
    if not staff: raise HTTPException(404, "Staff member not found")
    return staff_data(staff)


@router.put("/staff/{staff_id}")
def update_staff(staff_id: UUID, body: StaffBody,
                 current=Depends(require_permission("staff.update")), db: Session = Depends(get_db)):
    security_lock(db)
    staff = db.scalar(select(Staff).where(Staff.id == staff_id).with_for_update())
    if not staff: raise HTTPException(404, "Staff member not found")
    validate_staff_link(db, current, staff.user_id)
    validate_staff_link(db, current, body.user_id)
    if staff.user_id and (not body.active or staff.user_id != body.user_id):
        if not body.active: protect_last_admin(db, employee(db, staff.user_id))
        revoke_sessions(db, staff.user_id)
    if body.user_id and not body.active:
        protect_last_admin(db, employee(db, body.user_id))
        revoke_sessions(db, body.user_id)
    for key, value in body.model_dump().items(): setattr(staff, key, value)
    audit(db, "staff.update", "staff", staff.id, current.user.id)
    db.commit()
    db.expire(staff)
    return staff_data(staff)


@router.get("/schedules/staff-options")
def schedule_staff_options(current=Depends(require_permission("schedules.read")), db: Session = Depends(get_db)):
    return {"items": [{"id": str(s.id), "display_name": s.display_name, "active": s.active}
                     for s in db.scalars(select(Staff).order_by(Staff.display_name).limit(500))]}


@router.get("/schedules")
def schedules(staff_id: UUID | None = None, start: date | None = None, end: date | None = None,
              canceled: bool | None = False, limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
              current=Depends(require_permission("schedules.read")), db: Session = Depends(get_db)):
    if start and end and start > end: raise HTTPException(422, "Invalid date range")
    query = select(StaffSchedule)
    if staff_id: query = query.where(StaffSchedule.staff_id == staff_id)
    if start: query = query.where(StaffSchedule.work_date >= start)
    if end: query = query.where(StaffSchedule.work_date <= end)
    if canceled is not None: query = query.where(StaffSchedule.canceled == canceled)
    return page(db, query.order_by(StaffSchedule.work_date, StaffSchedule.start_time),
                schedule_data, limit, offset)


def save_schedule(db, body, existing=None):
    # Parent row lock serializes all schedule writers for one staff member, even empty days.
    staff = db.scalar(select(Staff).where(Staff.id == body.staff_id).with_for_update())
    if not staff: raise HTTPException(404, "Staff member not found")
    if not staff.active: raise HTTPException(409, "Staff member is inactive")
    if body.start_time >= body.end_time: raise HTTPException(422, "End time must follow start time")
    query = select(StaffSchedule.id).where(StaffSchedule.staff_id == body.staff_id,
        StaffSchedule.work_date == body.work_date, StaffSchedule.canceled.is_(False),
        StaffSchedule.start_time < body.end_time, StaffSchedule.end_time > body.start_time)
    if existing:
        db.refresh(existing)
        if existing.staff_id != body.staff_id: raise HTTPException(422, "Cancel and recreate to change staff")
        if existing.canceled: raise HTTPException(409, "Canceled schedules cannot be edited")
        query = query.where(StaffSchedule.id != existing.id)
    if db.scalar(query.limit(1)): raise HTTPException(409, "Schedule overlaps an existing shift")
    if existing:
        from app.modules.clinic.scheduling import protect_shift
        protect_shift(db, existing, body)
    schedule = existing or StaffSchedule()
    for key, value in body.model_dump().items(): setattr(schedule, key, value)
    db.add(schedule); db.flush()
    return schedule


@router.post("/schedules", status_code=201)
def create_schedule(body: ScheduleBody, current=Depends(require_permission("schedules.create")),
                    db: Session = Depends(get_db)):
    schedule = save_schedule(db, body)
    audit(db, "schedules.create", "staff_schedule", schedule.id, current.user.id)
    db.commit()
    return schedule_data(schedule)


@router.put("/schedules/{schedule_id}")
def update_schedule(schedule_id: UUID, body: ScheduleBody,
                    current=Depends(require_permission("schedules.update")), db: Session = Depends(get_db)):
    schedule = db.get(StaffSchedule, schedule_id)
    if not schedule: raise HTTPException(404, "Schedule not found")
    schedule = save_schedule(db, body, schedule)
    audit(db, "schedules.update", "staff_schedule", schedule.id, current.user.id)
    db.commit()
    return schedule_data(schedule)


@router.post("/schedules/{schedule_id}/cancel")
def cancel_schedule(schedule_id: UUID, current=Depends(require_permission("schedules.cancel")),
                    db: Session = Depends(get_db)):
    schedule = db.get(StaffSchedule, schedule_id)
    if not schedule: raise HTTPException(404, "Schedule not found")
    db.scalar(select(Staff).where(Staff.id == schedule.staff_id).with_for_update())
    db.refresh(schedule)
    from app.modules.clinic.scheduling import protect_shift
    protect_shift(db, schedule)
    schedule.canceled = True
    audit(db, "schedules.cancel", "staff_schedule", schedule.id, current.user.id)
    db.commit()
    return schedule_data(schedule)


@router.get("/services")
def services(q: str = Query("", max_length=150), category: str | None = None, active: bool | None = None,
             limit: int = Query(25, ge=1, le=100), offset: int = Query(0, ge=0),
             current=Depends(require_permission("services.read")), db: Session = Depends(get_db)):
    query = select(Service)
    if q: query = query.where(Service.name.ilike(f"%{q}%") | Service.code.ilike(f"%{q}%"))
    if category: query = query.where(Service.category == category)
    if active is not None: query = query.where(Service.active == active)
    return page(db, query.order_by(Service.code), service_data, limit, offset)


@router.post("/services", status_code=201)
def create_service(body: ServiceBody, current=Depends(require_permission("services.create")),
                   db: Session = Depends(get_db)):
    service = Service(**body.model_dump(), active=True)
    db.add(service); db.flush()
    audit(db, "services.create", "service", service.id, current.user.id)
    db.commit()
    return service_data(service)


@router.put("/services/{service_id}")
def update_service(service_id: UUID, body: ServiceBody,
                   current=Depends(require_permission("services.update")), db: Session = Depends(get_db)):
    service = db.get(Service, service_id)
    if not service: raise HTTPException(404, "Service not found")
    for key, value in body.model_dump().items(): setattr(service, key, value)
    audit(db, "services.update", "service", service.id, current.user.id)
    db.commit()
    return service_data(service)


@router.patch("/services/{service_id}/status")
def service_status(service_id: UUID, body: StatusBody,
                   current=Depends(require_permission("services.deactivate")), db: Session = Depends(get_db)):
    service = db.get(Service, service_id)
    if not service: raise HTTPException(404, "Service not found")
    service.active = body.active
    audit(db, "services.status", "service", service.id, current.user.id)
    db.commit()
    return service_data(service)
