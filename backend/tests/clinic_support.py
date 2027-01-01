"""Synthetic clinic fixtures; never connects without the existing test-database guards."""
from contextlib import ExitStack
from datetime import date
import secrets
from uuid import UUID
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, text
from sqlalchemy.orm import Session
from test_database import database
from app.main import app
from app.db.base import Base
from app.db.session import get_db
from app.shared.models import Role, User
from app.modules.administration.models import Staff, Service, StaffSchedule
from app.modules.auth.passwords import hash_password
from app.modules.auth.policy import seed_permissions
from app.modules.clinic.models import Visit
from app.modules.auth.security import utcnow
from scripts.seed_dev import seed

ORIGIN = "http://127.0.0.1:8443"

class Clinic:
    names={"walkin":"Synthetic Browser Child","scheduled":"Synthetic Scheduled Child","validation":"Synthetic validation","guardian":"Synthetic Guardian"}
    def __init__(self, engine, stack):
        self.engine, self.stack = engine, stack
        self.accounts, self.clients = {}, {}
        with Session(engine) as db:
            seed(db); seed_permissions(db)
            for label in ("admin", "manager", "receptionist", "doctor", "doctor2", "nurse", "nurse2", "customer"):
                code = label.rstrip("2")
                password = secrets.token_urlsafe(12)
                user = User(login_name="clinic." + label, password_hash=hash_password(password),
                            active=True, must_change_password=False)
                user.roles = [db.scalar(select(Role).where(Role.code == code))]
                db.add(user); db.flush()
                staff = Staff(user_id=user.id, display_name="Synthetic " + label, active=True)
                db.add(staff); db.flush()
                self.accounts[label] = {"id": user.id, "staff_id": staff.id, "password": password, "name": user.login_name}
            service = db.scalar(select(Service).where(Service.code == "PK_GENERAL"))
            self.service_id = str(service.id)
            db.commit()

    def client(self, role):
        if role not in self.clients:
            client = self.stack.enter_context(TestClient(app, headers={"Origin": ORIGIN}))
            account = self.accounts[role]
            token = client.get("/api/v1/auth/csrf").json()["csrf_token"]
            response = client.post("/api/v1/auth/login", headers={"X-CSRF-Token": token},
                                   json={"login_name": account["name"], "password": account["password"]})
            assert response.status_code == 200
            self.clients[role] = client
        return self.clients[role]

    def request(self, role, method, path, body=None):
        client = self.client(role)
        headers = {}
        if method != "GET":
            headers["X-CSRF-Token"] = client.get("/api/v1/auth/csrf").json()["csrf_token"]
        return client.request(method, "/api/v1/clinic" + path, json=body, headers=headers)

    def patient(self, name="Synthetic child"):
        response = self.request("receptionist", "POST", "/patients", {
            "full_name": name, "birth_date": "2020-01-01", "gender": "other"})
        assert response.status_code == 201
        return response.json()

    def assigned_visit(self, patient_id, doctor="doctor", nurse="nurse", status="waiting"):
        with Session(self.engine) as db:
            visit = Visit(patient_id=UUID(patient_id), provider_id=self.accounts[doctor]["staff_id"],
                          nurse_id=self.accounts[nurse]["staff_id"], arrival_time=utcnow(), status=status,
                          legacy_incomplete=False)
            db.add(visit); db.commit()
            return str(visit.id)

    def shift(self, day=date(2027, 1, 4), start="08:00", end="17:00", doctor="doctor"):
        with Session(self.engine) as db:
            shift = StaffSchedule(staff_id=self.accounts[doctor]["staff_id"], work_date=day,
                                  start_time=start, end_time=end)
            db.add(shift); db.commit(); return str(shift.id)


@pytest.fixture
def clinic(database):
    # TRUNCATE is confined to tables created by the already guarded database fixture.
    with database.begin() as conn:
        assert conn.scalar(text("SELECT current_database()")) == "nurturecare_test"
        names = ", ".join('"' + table.name + '"' for table in Base.metadata.sorted_tables)
        conn.execute(text("TRUNCATE TABLE " + names + " CASCADE"))
    def override():
        with Session(database, expire_on_commit=False) as db:
            yield db
    app.dependency_overrides[get_db] = override
    try:
        with ExitStack() as stack:
            yield Clinic(database, stack)
    finally:
        app.dependency_overrides.pop(get_db, None)
