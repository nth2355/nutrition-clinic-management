"""Live PostgreSQL tests. Reset is allowed only on an empty, dedicated test DB."""
import os
from datetime import date
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from dotenv import dotenv_values
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select, text, func
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import app.db.models
from app.db.base import Base
from app.modules.clinic.models import Patient, PatientGuardian
from app.modules.administration.models import Service
from app.modules.billing.models import ServicePrice
from app.shared.models import Role
from scripts.seed_dev import seed

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def database():
    values = {**dotenv_values(ROOT / ".env"), **os.environ}
    raw = values.get("TEST_DATABASE_URL")
    if not raw:
        pytest.skip("BLOCKED: TEST_DATABASE_URL is not configured")
    try:
        url = make_url(raw)
    except Exception:
        pytest.fail("Invalid TEST_DATABASE_URL", pytrace=False)
    if (url.drivername != "postgresql+psycopg" or url.database != "nurturecare_test"
            or url.host not in {"localhost", "127.0.0.1", "::1"}
            or url.query or values.get("ALLOW_DATABASE_TEST_RESET") != "nurturecare_test"):
        pytest.fail("Refusing reset: require local nurturecare_test and explicit reset opt-in", pytrace=False)
    engine = create_engine(url, hide_parameters=True, connect_args={"connect_timeout": 5})
    try:
        with engine.connect() as conn:
            assert conn.scalar(text("SELECT current_database()")) == "nurturecare_test"
            assert not conn.scalar(text("SELECT rolsuper OR rolcreatedb OR rolcreaterole FROM pg_roles WHERE rolname=current_user"))
            assert conn.scalar(text("SELECT pg_get_userbyid(datdba) = current_user FROM pg_database WHERE datname=current_database()"))
            assert not conn.scalar(text("SELECT EXISTS (SELECT 1 FROM pg_database WHERE datname='nurturecare' AND pg_get_userbyid(datdba)=current_user)"))
            assert conn.scalar(text("SELECT count(*) FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname NOT LIKE 'pg_%' AND n.nspname <> 'information_schema' AND c.relkind IN ('r','p','v','m','S','f')")) == 0, "Test database must be empty"
    except Exception:
        engine.dispose()
        pytest.fail("Test database preflight failed; check connection, isolated role and empty database locally", pytrace=False)
    patch = pytest.MonkeyPatch()
    from app.core.config import get_settings
    patch.setenv("DATABASE_URL", raw)
    get_settings.cache_clear()
    config = Config(str(ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(ROOT / "migrations"))
    try:
        command.current(config)
        command.heads(config)
        command.upgrade(config, "head")
        command.current(config)
        command.downgrade(config, "base")
        assert set(inspect(engine).get_table_names()) <= {"alembic_version"}
        command.upgrade(config, "head")
        yield engine
    finally:
        # Only objects created after the empty-database preflight may be removed.
        try:
            command.downgrade(config, "base")
            with engine.begin() as conn:
                conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
        finally:
            engine.dispose()
            patch.undo()
            get_settings.cache_clear()


@pytest.fixture
def session(database):
    with database.connect() as conn:
        transaction = conn.begin()
        with Session(bind=conn, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


def test_connection_and_migration(database):
    with database.connect() as conn:
        assert conn.scalar(text("SELECT 1")) == 1
        assert conn.scalar(text("SELECT version_num FROM alembic_version")) == "20261230_0003"
        assert set(inspect(conn).get_table_names()) == set(Base.metadata.tables) | {"alembic_version"}
        assert not compare_metadata(MigrationContext.configure(conn, opts={"compare_type": True}), Base.metadata)
        inspector = inspect(conn)
        for table in Base.metadata.sorted_tables:
            assert set(inspector.get_pk_constraint(table.name)["constrained_columns"]) == {c.name for c in table.primary_key}
            assert len(inspector.get_foreign_keys(table.name)) == len(table.foreign_key_constraints)
            assert len(inspector.get_check_constraints(table.name)) == sum(c.__class__.__name__ == "CheckConstraint" for c in table.constraints)


@pytest.mark.parametrize("kind,sqlstate", [("pk", "23505"), ("unique", "23505"), ("fk", "23503"), ("check", "23514"), ("null", "23502")])
def test_constraints(session, kind, sqlstate):
    service = Service(code="TEST-SERVICE", name="Synthetic", active=True)
    session.add(service)
    session.flush()
    with pytest.raises(IntegrityError) as error:
        with session.begin_nested():
            if kind == "pk":
                session.execute(Service.__table__.insert().values(id=service.id, code="OTHER", name="Synthetic", active=True))
            elif kind == "unique":
                session.add(Service(code=service.code, name="Synthetic", active=True))
            elif kind == "null":
                session.execute(Service.__table__.insert().values(code="NULL", name=None, active=True))
            else:
                session.add(ServicePrice(service_id=uuid4() if kind == "fk" else service.id,
                                         amount=1 if kind == "fk" else -1, currency="VND", effective_from=date(2026, 1, 1)))
            session.flush()
    assert error.value.orig.sqlstate == sqlstate


def test_transaction_rollback(database):
    identifier = uuid4()
    with database.connect() as conn:
        transaction = conn.begin()
        conn.execute(Role.__table__.insert().values(id=identifier, name="Synthetic rollback"))
        transaction.rollback()
    with database.connect() as conn:
        assert conn.scalar(select(Role.id).where(Role.id == identifier)) is None


def test_seed_consistency(session):
    seed(session)
    counts = {name: session.scalar(select(func.count()).select_from(table)) for name, table in Base.metadata.tables.items()}
    seed(session)
    assert counts == {name: session.scalar(select(func.count()).select_from(table)) for name, table in Base.metadata.tables.items()}
    patient = session.scalar(select(Patient).where(Patient.public_code == "DEMO-PHASE11"))
    assert patient is not None
    assert session.scalar(select(func.count()).select_from(PatientGuardian).where(PatientGuardian.patient_id == patient.id)) == 1
    assert counts["users"] == 0
    assert counts["roles"] == 8
    assert counts["services"] == 3


def test_live_health_and_readiness(session):
    from app.main import app
    from app.db.session import get_db
    def override():
        yield session
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client:
            assert client.get("/api/v1/health").status_code == 200
            response = client.get("/api/v1/health/ready")
            assert response.status_code == 200
            assert response.json() == {"status": "ready", "database": "connected"}
    finally:
        app.dependency_overrides.pop(get_db, None)
