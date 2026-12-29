import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text, func
from sqlalchemy.orm import Session
from test_database import database
from app.main import app
from app.db.session import get_db
from app.db.base import Base
from app.shared.models import User, Role
from app.modules.auth.models import AuthSession, LoginThrottle
from app.modules.auth.passwords import hash_password, verify_password
from fastapi import HTTPException
from app.modules.auth.policy import seed_permissions
from app.modules.auth.security import utcnow
from app.modules.administration.models import Staff, StaffSchedule, AuditLog
from app.core.config import get_settings
from scripts.seed_dev import seed
from scripts.bootstrap_admin import bootstrap

ORIGIN = "http://127.0.0.1:8443"


def test_password_policy_boundaries():
    for password in ("12345", "12345678901234567890"):
        assert verify_password(hash_password(password), password)
    for password in ("1234", "123456789012345678901"):
        with pytest.raises(HTTPException) as caught:
            hash_password(password)
        assert caught.value.status_code == 422


@pytest.fixture
def system(database):
    # database fixture has already enforced the unchanged destructive-test guards.
    with database.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(table.delete())
    password = secrets.token_urlsafe(12)
    with Session(database) as db:
        seed(db)
        seed_permissions(db)
        admin = User(login_name="test.admin", password_hash=hash_password(password),
                     active=True, must_change_password=False)
        admin.roles = [db.scalar(select(Role).where(Role.code == "admin"))]
        db.add(admin); db.commit()
        admin_id = str(admin.id)
    def override():
        with Session(database, expire_on_commit=False) as db:
            yield db
    app.dependency_overrides[get_db] = override
    with TestClient(app, headers={"Origin": ORIGIN}) as client:
        yield client, database, password, admin_id
    app.dependency_overrides.pop(get_db, None)


def csrf(client):
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return {"X-CSRF-Token": response.json()["csrf_token"]}


def mutate(client, method, path, body=None):
    return client.request(method, "/api/v1" + path, headers=csrf(client), json=body)


def login(client, password, name="test.admin"):
    return mutate(client, "POST", "/auth/login", {"login_name": name, "password": password})


def add_user(engine, code, temporary=False, active=True):
    password = secrets.token_urlsafe(12)
    name = "test." + secrets.token_hex(5)
    with Session(engine) as db:
        user = User(login_name=name, password_hash=hash_password(password), active=active,
                    must_change_password=temporary)
        user.roles = [db.scalar(select(Role).where(Role.code == code))]
        db.add(user); db.commit()
        return str(user.id), name, password


def test_login_me_cookie_and_hash(system):
    client, engine, password, _ = system
    before = client.get("/api/v1/auth/me")
    assert before.status_code == 401
    token = csrf(client)
    old_cookie = client.cookies.get(get_settings().cookie_name)
    response = client.post("/api/v1/auth/login", headers=token,
                           json={"login_name": "test.admin", "password": password})
    assert response.status_code == 200
    assert not {"password", "password_hash", "session_token", "token_hash", "csrf_hash"}.intersection(response.json())
    cookie = client.cookies.get(get_settings().cookie_name)
    assert cookie != old_cookie
    assert "HttpOnly" in response.headers["set-cookie"]
    assert "SameSite=lax" in response.headers["set-cookie"]
    assert response.headers["cache-control"] == "no-store"
    assert client.get("/api/v1/auth/me").json()["roles"] == ["admin"]
    with Session(engine) as db:
        user = db.scalar(select(User).where(User.login_name == "test.admin"))
        assert user.password_hash.startswith("$argon2id$")
        assert verify_password(user.password_hash, password)
        assert all(row.token_hash != cookie for row in db.scalars(select(AuthSession)))


@pytest.mark.parametrize("scenario", ["wrong_password", "missing_account", "disabled"])
def test_generic_failed_login(system, scenario):
    client, engine, password, _ = system
    if scenario == "disabled":
        _, name, supplied = add_user(engine, "doctor", active=False)
    else:
        name = "test.admin" if scenario == "wrong_password" else "does.not.exist"
        supplied = secrets.token_urlsafe(24)
    response = login(client, supplied, name)
    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid login credentials"


@pytest.mark.parametrize("expiration", ["absolute", "idle", "revoked"])
def test_session_lifecycle(system, expiration):
    client, engine, password, admin_id = system
    assert login(client, password).status_code == 200
    with Session(engine) as db:
        session = db.scalar(select(AuthSession).where(AuthSession.user_id == admin_id))
        if expiration == "absolute": session.expires_at = utcnow() - timedelta(seconds=1)
        if expiration == "idle": session.last_seen_at = utcnow() - timedelta(hours=1)
        if expiration == "revoked": session.revoked_at = utcnow()
        db.commit()
    assert client.get("/api/v1/auth/me").status_code == 401


def test_logout_restoration_and_revocation(system):
    client, engine, password, _ = system
    login(client, password)
    saved = client.cookies.get(get_settings().cookie_name)
    with TestClient(app, headers={"Origin": ORIGIN}) as restored:
        restored.cookies.set(get_settings().cookie_name, saved)
        assert restored.get("/api/v1/auth/me").status_code == 200
        assert mutate(restored, "POST", "/auth/logout").status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401


def test_password_change_and_force_change(system):
    client, engine, _, _ = system
    _, name, password = add_user(engine, "manager", temporary=True)
    assert login(client, password, name).json()["must_change_password"]
    assert client.get("/api/v1/admin/staff").status_code == 403
    new = secrets.token_urlsafe(12)
    response = mutate(client, "POST", "/auth/change-password",
                      {"current_password": password, "new_password": new})
    assert response.status_code == 200
    assert not client.get("/api/v1/auth/me").json()["must_change_password"]
    assert client.get("/api/v1/admin/staff").status_code == 200
    assert login(client, password, name).status_code == 401
    assert login(client, new, name).status_code == 200


def test_csrf_origin_and_no_sensitive_validation(system):
    client, _, password, _ = system
    assert client.post("/api/v1/auth/login", json={"login_name": "test.admin", "password": password}).status_code == 403
    token = csrf(client)
    response = client.post("/api/v1/auth/login", headers={**token, "Origin": "https://evil.invalid"},
                           json={"login_name": "test.admin", "password": password})
    assert response.status_code == 403
    assert login(client, password).status_code == 200
    assert client.post("/api/v1/admin/services", json={}).status_code == 403
    response = mutate(client, "POST", "/admin/users", {"login_name": "x", "temporary_password": password, "role_codes": ["doctor"]})
    assert response.status_code == 422 and password not in response.text


def test_rate_limit_persists_across_clients(system, monkeypatch):
    client, engine, _, _ = system
    monkeypatch.setattr(get_settings(), "login_account_limit", 2)
    for _ in range(2):
        assert login(client, secrets.token_urlsafe(24), "missing.user").status_code == 401
    with TestClient(app, headers={"Origin": ORIGIN}) as other:
        assert login(other, secrets.token_urlsafe(24), "missing.user").status_code == 429
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(LoginThrottle)) > 0


@pytest.mark.parametrize("role", ["customer", "doctor", "nurse", "receptionist", "nutritionist", "cashier", "manager"])
def test_rbac_direct_api_and_customer_boundary(system, role):
    client, engine, _, _ = system
    _, name, password = add_user(engine, role)
    login(client, password, name)
    assert client.get("/api/v1/admin/users").status_code == 403
    expected = 403 if role == "customer" else 200
    assert client.get("/api/v1/admin/services").status_code == expected
    assert client.get("/api/v1/admin/staff").status_code == (200 if role == "manager" else 403)
    assert mutate(client, "POST", "/admin/users", {}).status_code == 403


def test_user_management_and_reset(system):
    client, engine, password, admin_id = system
    login(client, password)
    temporary = secrets.token_urlsafe(12)
    response = mutate(client, "POST", "/admin/users",
                      {"login_name": "created.employee", "temporary_password": temporary, "role_codes": ["doctor"]})
    assert response.status_code == 201
    user_id = response.json()["id"]
    assert response.json()["must_change_password"]
    assert mutate(client, "PATCH", f"/admin/users/{user_id}", {"login_name": "renamed.employee"}).status_code == 200
    assert mutate(client, "PUT", f"/admin/users/{user_id}/roles", {"role_codes": ["nurse"]}).status_code == 200
    assert client.get("/api/v1/admin/users?q=renamed&role=nurse").json()["total"] == 1
    assert mutate(client, "PUT", f"/admin/users/{admin_id}/roles", {"role_codes": ["doctor"]}).status_code == 403
    assert mutate(client, "POST", "/admin/users", {"login_name": "customer", "temporary_password": temporary,
                                                 "role_codes": ["customer"]}).status_code == 422
    with TestClient(app, headers={"Origin": ORIGIN}) as other:
        assert login(other, temporary, "renamed.employee").status_code == 200
        reset = secrets.token_urlsafe(12)
        assert mutate(client, "POST", f"/admin/users/{user_id}/reset-password", {"temporary_password": reset}).status_code == 200
        assert other.get("/api/v1/auth/me").status_code == 401
        assert login(other, reset, "renamed.employee").status_code == 200
        assert mutate(client, "PATCH", f"/admin/users/{user_id}/status", {"active": False}).status_code == 200
        assert other.get("/api/v1/auth/me").status_code == 401


def test_last_admin_and_protected_permissions(system):
    client, _, password, admin_id = system
    login(client, password)
    assert mutate(client, "PATCH", f"/admin/users/{admin_id}/status", {"active": False}).status_code == 409
    assert mutate(client, "PUT", "/admin/roles/admin/permissions", {"permission_codes": []}).status_code == 403
    assert mutate(client, "PUT", "/admin/roles/customer/permissions", {"permission_codes": ["users.read"]}).status_code == 403
    assert mutate(client, "PUT", "/admin/roles/doctor/permissions", {"permission_codes": ["users.read"]}).status_code == 422


def test_permission_revocation_next_request(system):
    client, engine, password, _ = system
    _, name, manager_password = add_user(engine, "manager")
    login(client, password)
    with TestClient(app, headers={"Origin": ORIGIN}) as manager:
        login(manager, manager_password, name)
        assert manager.get("/api/v1/admin/staff").status_code == 200
        assert mutate(client, "PUT", "/admin/roles/manager/permissions", {"permission_codes": ["services.read"]}).status_code == 200
        assert manager.get("/api/v1/admin/staff").status_code == 403


def test_staff_services_schedules_audit(system):
    client, engine, password, admin_id = system
    login(client, password)
    staff = mutate(client, "POST", "/admin/staff", {"display_name": "Synthetic staff", "job_title": "Doctor"}).json()
    sid = staff["id"]
    assert client.get(f"/api/v1/admin/staff/{sid}").status_code == 200
    assert client.get("/api/v1/admin/staff?job_title=Doctor").json()["total"] == 1
    body = {"staff_id": sid, "work_date": "2027-01-04", "start_time": "08:00", "end_time": "12:00"}
    created = mutate(client, "POST", "/admin/schedules", body)
    assert created.status_code == 201
    assert mutate(client, "POST", "/admin/schedules", {**body, "start_time": "09:00"}).status_code == 409
    assert mutate(client, "POST", "/admin/schedules", {**body, "start_time": "12:00", "end_time": "13:00"}).status_code == 201
    assert mutate(client, "POST", "/admin/schedules", {**body, "start_time": "14:00"}).status_code == 422
    assert mutate(client, "POST", f"/admin/schedules/{created.json()['id']}/cancel").status_code == 200
    service = mutate(client, "POST", "/admin/services", {"code": "SYNTH", "name": "Synthetic service", "category": "nutrition"})
    assert service.status_code == 201
    assert mutate(client, "PATCH", f"/admin/services/{service.json()['id']}/status", {"active": False}).status_code == 200
    assert client.get("/api/v1/admin/services?active=false&q=SYNTH").json()["total"] == 1
    with Session(engine) as db:
        actions = set(db.scalars(select(AuditLog.action)))
        assert {"staff.create", "services.create", "schedules.create", "schedules.cancel"} <= actions
        assert all(row.detail is None for row in db.scalars(select(AuditLog)))


def test_concurrent_schedule_conflict(system):
    client, engine, password, _ = system
    login(client, password)
    staff = mutate(client, "POST", "/admin/staff", {"display_name": "Concurrency staff"}).json()
    clients = [TestClient(app, headers={"Origin": ORIGIN}) for _ in range(2)]
    for item in clients: assert login(item, password).status_code == 200
    tokens = [csrf(item) for item in clients]
    barrier = Barrier(2)
    body = {"staff_id": staff["id"], "work_date": "2027-01-05", "start_time": "08:00", "end_time": "12:00"}
    def write(index):
        barrier.wait(timeout=10)
        return clients[index].post("/api/v1/admin/schedules", json=body, headers=tokens[index]).status_code
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(write, range(2))) == [201, 409]
    finally:
        for item in clients: item.close()


def test_bootstrap_does_not_reset_existing_admin(system):
    _, engine, password, admin_id = system
    with Session(engine) as db:
        assert bootstrap(db, "another.admin", secrets.token_urlsafe(24)) is False
        db.commit()
        assert verify_password(db.get(User, admin_id).password_hash, password)


def test_production_settings_require_https():
    from app.core.config import Settings
    with pytest.raises(ValueError):
        Settings(app_env="production", cors_origins=ORIGIN, public_api_origin="http://127.0.0.1:8100")
    settings = Settings(app_env="production", cors_origins="https://clinic.example",
                        public_api_origin="https://api.clinic.example")
    assert settings.secure_cookie and settings.cookie_name.startswith("__Host-")

def test_concurrent_last_admin_protection(system):
    client, engine, password, admin_id = system
    other_id, other_name, other_password = add_user(engine, "admin")
    second = TestClient(app, headers={"Origin": ORIGIN})
    assert login(client, password).status_code == 200
    assert login(second, other_password, other_name).status_code == 200
    clients = [client, second]
    ids = [admin_id, other_id]
    tokens = [csrf(item) for item in clients]
    barrier = Barrier(2)
    def disable(index):
        barrier.wait(timeout=10)
        return clients[index].patch("/api/v1/admin/users/" + ids[index] + "/status",
                                    json={"active": False}, headers=tokens[index]).status_code
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(disable, range(2))) == [200, 409]
    finally:
        second.close()
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(User).where(
            User.active.is_(True), User.roles.any(Role.code == "admin"))) == 1


def test_bootstrap_first_admin_and_catalog_idempotency(system):
    _, engine, _, admin_id = system
    password = secrets.token_urlsafe(12)
    with Session(engine) as db:
        previous = db.get(User, admin_id)
        previous.roles = []
        previous.active = False
        db.commit()
        assert bootstrap(db, "bootstrap.admin", password)
        db.commit()
        assert not bootstrap(db, "bootstrap.admin", secrets.token_urlsafe(24))
        db.commit()
        created = db.scalar(select(User).where(User.login_name == "bootstrap.admin"))
        assert verify_password(created.password_hash, password)
        manager = db.scalar(select(Role).where(Role.code == "manager"))
        manager.permissions = []
        db.commit()
        seed_permissions(db); db.commit()
        assert not manager.permissions


def test_staff_link_and_customer_boundaries(system):
    client, engine, password, admin_id = system
    login(client, password)
    customer_id, _, _ = add_user(engine, "customer")
    assert mutate(client, "POST", "/admin/staff", {"display_name": "Synthetic",
                  "user_id": customer_id}).status_code == 403
    assert mutate(client, "POST", "/admin/staff", {"display_name": "Synthetic admin",
                  "user_id": admin_id, "active": False}).status_code == 409
    _, name, manager_password = add_user(engine, "manager")
    login(client, manager_password, name)
    assert mutate(client, "POST", "/admin/staff", {"display_name": "Synthetic admin",
                  "user_id": admin_id}).status_code == 403


def test_role_assignment_revocation_and_conflicting_grants(system):
    client, engine, password, _ = system
    user_id, name, manager_password = add_user(engine, "manager")
    login(client, password)
    with TestClient(app, headers={"Origin": ORIGIN}) as other:
        login(other, manager_password, name)
        assert other.get("/api/v1/admin/staff").status_code == 200
        assert mutate(client, "PUT", "/admin/users/" + user_id + "/roles",
                      {"role_codes": ["doctor"]}).status_code == 200
        assert other.get("/api/v1/admin/staff").status_code == 403
    assert mutate(client, "PUT", "/admin/roles/manager/permissions",
                  {"permission_codes": ["staff.create"]}).status_code == 422
    assert mutate(client, "PUT", "/admin/roles/doctor/permissions",
                  {"permission_codes": ["invented.permission"]}).status_code == 422


def test_password_rotation_revokes_previous_cookie(system):
    client, engine, password, _ = system
    login(client, password)
    old_cookie = client.cookies.get(get_settings().cookie_name)
    new_password = secrets.token_urlsafe(12)
    assert mutate(client, "POST", "/auth/change-password", {
        "current_password": password, "new_password": new_password}).status_code == 200
    with TestClient(app, headers={"Origin": ORIGIN}) as old:
        old.cookies.set(get_settings().cookie_name, old_cookie)
        assert old.get("/api/v1/auth/me").status_code == 401


@pytest.mark.parametrize("kind", ["schedule", "category"])
def test_new_postgresql_constraints(system, kind):
    from sqlalchemy.exc import IntegrityError
    from app.modules.administration.models import Service
    _, engine, _, _ = system
    with Session(engine) as db:
        staff = Staff(display_name="Synthetic constraint staff", active=True)
        db.add(staff); db.flush()
        with pytest.raises(IntegrityError) as caught:
            with db.begin_nested():
                if kind == "schedule":
                    db.add(StaffSchedule(staff_id=staff.id, work_date=__import__("datetime").date(2027, 1, 1),
                                         start_time="25:00", end_time="26:00"))
                else:
                    db.add(Service(code="BAD_CATEGORY", name="Synthetic", active=True, category="invalid"))
                db.flush()
        assert caught.value.orig.sqlstate == "23514"
        db.rollback()


def test_csrf_same_origin_referer_and_untrusted_origin(system):
    client, _, _, _ = system
    client.headers.pop("origin", None)
    assert client.get("/api/v1/auth/csrf", headers={"Referer": ORIGIN + "/"}).status_code == 200
    assert client.get("/api/v1/auth/csrf", headers={"Referer": "https://evil.invalid/"}).status_code == 403

def test_production_cookie_and_https_middleware(system, monkeypatch):
    _, engine, password, _ = system
    settings = get_settings()
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(settings, "cors_origins", "https://clinic.example")
    monkeypatch.setattr(settings, "public_api_origin", "https://api.clinic.example")
    with TestClient(app, base_url="https://api.clinic.example",
                    headers={"Origin": "https://clinic.example"}) as client:
        response = login(client, password)
        assert response.status_code == 200
        header = response.headers["set-cookie"]
        assert "__Host-nurturecare_session=" in header
        assert "Secure" in header and "HttpOnly" in header and "Path=/" in header
        assert "Domain=" not in header
        assert client.get("/api/v1/auth/me").status_code == 200
        assert "strict-transport-security" in response.headers
    with TestClient(app, base_url="http://api.clinic.example") as insecure:
        assert insecure.get("/api/v1/health").status_code == 400


def test_duplicate_account_rolls_back_without_leaking_secret(system):
    client, engine, password, _ = system
    login(client, password)
    temporary = secrets.token_urlsafe(12)
    response = mutate(client, "POST", "/admin/users", {
        "login_name": "TEST.ADMIN", "temporary_password": temporary, "role_codes": ["doctor"]})
    assert response.status_code == 409
    assert temporary not in response.text
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(User)) == 1
        assert db.scalar(select(func.count()).select_from(AuditLog).where(
            AuditLog.action == "users.create")) == 0


@pytest.mark.parametrize("change", ["revoke", "disable_user", "disable_staff"])
def test_password_rotation_revalidates_after_concurrent_revocation(system, monkeypatch, change):
    from app.modules.auth.security import revoke_sessions
    client, engine, password, admin_id = system
    assert login(client, password).status_code == 200
    headers = csrf(client)
    original = Session.scalar
    injected = False

    def interleave(db, statement, *args, **kwargs):
        nonlocal injected
        descriptions = getattr(statement, "column_descriptions", [])
        if not injected and getattr(statement, "_for_update_arg", None) is not None and any(
                item.get("entity") is User for item in descriptions):
            injected = True
            with Session(engine) as concurrent:
                user = concurrent.get(User, admin_id)
                if change == "disable_user":
                    user.active = False
                if change == "disable_staff":
                    concurrent.add(Staff(user_id=user.id, display_name="Synthetic inactive staff", active=False))
                revoke_sessions(concurrent, user.id)
                concurrent.commit()
        return original(db, statement, *args, **kwargs)

    monkeypatch.setattr(Session, "scalar", interleave)
    response = client.post("/api/v1/auth/change-password", headers=headers, json={
        "current_password": password, "new_password": secrets.token_urlsafe(12)})
    assert injected
    assert response.status_code == 401
    with Session(engine) as db:
        assert verify_password(db.get(User, admin_id).password_hash, password)
        assert db.scalar(select(func.count()).select_from(AuthSession).where(
            AuthSession.user_id == admin_id, AuthSession.revoked_at.is_(None))) == 0


def test_session_context_matches_csrf_and_changes_on_login(system):
    client, _, password, _ = system
    anonymous = client.get("/api/v1/auth/csrf").json()
    response = login(client, password)
    identity = response.json()
    assert "session_context" in identity
    assert identity["session_context"] != anonymous.get("session_context")
    assert client.get("/api/v1/auth/me").json()["session_context"] == identity["session_context"]
    assert client.get("/api/v1/auth/csrf").json()["session_context"] == identity["session_context"]
    assert login(client, password).json()["session_context"] != identity["session_context"]


@pytest.mark.parametrize("source", ["recognized_role", "unknown_role"])
def test_legacy_grants_cannot_exceed_server_policy(system, source):
    from app.shared.models import Permission
    client, engine, _, _ = system
    user_id, name, password = add_user(engine, "doctor")
    with Session(engine) as db:
        user = db.get(User, user_id)
        role = user.roles[0] if source == "recognized_role" else Role(name="Legacy synthetic role")
        db.add(role)
        role.permissions.append(db.scalar(select(Permission).where(Permission.code == "users.read")))
        if source == "unknown_role":
            user.roles.append(role)
        db.commit()
    identity = login(client, password, name).json()
    assert "users.read" not in identity["permissions"]
    assert "users.read" not in client.get("/api/v1/auth/me").json()["permissions"]
    assert client.get("/api/v1/admin/users").status_code == 403
