"""Server-owned catalog. Customer data access requires a future patient policy."""
from sqlalchemy import select, text
from app.shared.models import Role, Permission

ROLE_NAMES = {
    "admin": "Quản trị viên", "manager": "Quản lý phòng khám",
    "receptionist": "Nhân viên lễ tân", "nurse": "Điều dưỡng",
    "doctor": "Bác sĩ", "nutritionist": "Chuyên gia dinh dưỡng",
    "cashier": "Nhân viên thu ngân", "customer": "Khách hàng",
}
PERMISSIONS = {
    "users.read", "users.create", "users.update", "users.disable",
    "users.reset_password", "users.revoke_sessions", "roles.read", "roles.assign",
    "permissions.read", "permissions.manage", "staff.read", "staff.create", "staff.update",
    "schedules.read", "schedules.create", "schedules.update", "schedules.cancel",
    "services.read", "services.create", "services.update", "services.deactivate",
}
OPERATIONS = {p for p in PERMISSIONS if p.startswith(("staff.", "schedules.", "services."))}
READ_ONLY = {"schedules.read", "services.read"}
DEFAULT_MATRIX = {code: (PERMISSIONS if code == "admin" else OPERATIONS if code == "manager"
                         else set() if code == "customer" else READ_ONLY) for code in ROLE_NAMES}
from app.modules.clinic.permissions import CLINIC_ROLE_PERMISSIONS
DEFAULT_MATRIX = {code: set(grants) | CLINIC_ROLE_PERMISSIONS.get(code, set()) for code, grants in DEFAULT_MATRIX.items()}
PERMISSIONS = set(PERMISSIONS) | set().union(*CLINIC_ROLE_PERMISSIONS.values())
# Non-admin roles may never acquire account/security administration capabilities.
ROLE_CEILINGS = {code: set(perms) for code, perms in DEFAULT_MATRIX.items()}


def security_lock(db):
    db.execute(text("SELECT pg_advisory_xact_lock(71202901)"))


def seed_permissions(db):
    """Idempotent bootstrap catalog. Never overwrite an existing role's adjusted grants."""
    security_lock(db)
    permissions = {p.code: p for p in db.scalars(select(Permission))}
    new_codes = PERMISSIONS - permissions.keys()
    changed = bool(new_codes)
    for code in sorted(new_codes):
        permission = Permission(code=code)
        db.add(permission)
        permissions[code] = permission
    for code, name in ROLE_NAMES.items():
        role = db.scalar(select(Role).where(Role.code == code))
        if role is None:
            role = db.scalar(select(Role).where(Role.name == name))
        created = role is None
        if created:
            changed = True
            role = Role(name=name, code=code)
            db.add(role)
        if role.code != code:
            changed = True
            role.code = code
        # New catalog permissions only; revoked existing grants stay revoked.
        existing = {p.code for p in role.permissions}
        for permission_code in DEFAULT_MATRIX[code]:
            if (created or permission_code in new_codes) and permission_code not in existing:
                role.permissions.append(permissions[permission_code])
    if changed:
        from .audit import audit
        audit(db, "permissions.catalog_initialized", "role_catalog")
    db.flush()


def effective_permissions(user):
    """Stored grants may revoke policy rights, never expand their server-owned ceiling."""
    return {p.code for role in user.roles for p in role.permissions
            if p.code in ROLE_CEILINGS.get(role.code, set())}
