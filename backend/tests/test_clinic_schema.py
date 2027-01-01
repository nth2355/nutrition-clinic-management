"""Clinic integrity on the isolated PostgreSQL database; existing safety guards are reused."""
from datetime import date, time
from uuid import uuid4
import pytest
from sqlalchemy import MetaData, Table, inspect, select, text
from sqlalchemy.exc import IntegrityError
from test_database import database, session


def add(db, table_name, **values):
    table = Table(table_name, MetaData(), autoload_with=db.connection())
    if "id" in table.c:
        values.setdefault("id", uuid4())
    db.execute(table.insert().values(**values))
    return values


def base(db):
    patient = add(db, "patients", public_code=uuid4().hex[:24], full_name="Synthetic child",
                  birth_date=date(2020, 1, 1), archived=False)
    provider = add(db, "staff", display_name="Synthetic doctor", active=True)
    service = add(db, "services", code=str(uuid4())[:20], name="Synthetic medical service", active=True)
    actor = add(db, "users", login_name=str(uuid4()), active=True, must_change_password=False)
    return patient, provider, service, actor


def appointment(db, patient, provider, service, start=time(9), end=time(10)):
    return add(db, "appointments", patient_id=patient["id"], provider_id=provider["id"],
               service_id=service["id"], appointment_date=date(2027, 1, 4), time_slot=start,
               end_time=end, reason="Synthetic", status="pending", walk_in=False, legacy_incomplete=False)


def test_clinic_schema_contract(database):
    inspector = inspect(database)
    assert {"visit_services", "prescription_items", "medical_amendments", "medical_publications"} <= set(inspector.get_table_names())
    assert {"provider_id", "service_id", "end_time", "legacy_incomplete"} <= {c["name"] for c in inspector.get_columns("appointments")}
    assert {"nurse_id", "idempotency_key", "arrival_time", "version"} <= {c["name"] for c in inspector.get_columns("visits")}


def test_provider_overlap_is_rejected_by_postgresql(session):
    patient, provider, service, _ = base(session)
    appointment(session, patient, provider, service)
    with pytest.raises(IntegrityError) as caught:
        with session.begin_nested():
            appointment(session, patient, provider, service, time(9, 30), time(10, 30))
    assert caught.value.orig.sqlstate == "23P01"
    appointment(session, patient, provider, service, time(10), time(11))


def test_visit_cannot_reference_another_patients_appointment(session):
    patient, provider, service, _ = base(session)
    scheduled = appointment(session, patient, provider, service)
    other = add(session, "patients", public_code=uuid4().hex[:24], full_name="Other synthetic", archived=False)
    with pytest.raises(IntegrityError) as caught:
        with session.begin_nested():
            add(session, "visits", patient_id=other["id"], appointment_id=scheduled["id"], status="registered")
    assert caught.value.orig.sqlstate == "23503"


def test_measurement_cannot_reference_another_patients_visit(session):
    patient, _, _, _ = base(session)
    visit = add(session, "visits", patient_id=patient["id"], status="registered")
    other = add(session, "patients", public_code=uuid4().hex[:24], full_name="Other synthetic", archived=False)
    with pytest.raises(IntegrityError) as caught:
        with session.begin_nested():
            add(session, "vital_measurements", patient_id=other["id"], visit_id=visit["id"],
                measured_at=date(2026, 12, 30), height_cm=100, weight_kg=15)
    assert caught.value.orig.sqlstate == "23503"


def test_only_one_primary_guardian(session):
    patient, _, _, _ = base(session)
    first = add(session, "guardians", full_name="Synthetic guardian one")
    second = add(session, "guardians", full_name="Synthetic guardian two")
    add(session, "patient_guardians", patient_id=patient["id"], guardian_id=first["id"],
        relationship_type="guardian", verified=False, is_primary=True)
    with pytest.raises(IntegrityError) as caught:
        with session.begin_nested():
            add(session, "patient_guardians", patient_id=patient["id"], guardian_id=second["id"],
                relationship_type="guardian", verified=False, is_primary=True)
    assert caught.value.orig.sqlstate == "23505"


def test_open_patient_service_cannot_be_received_twice(session):
    patient, _, service, _ = base(session)
    for attempt in range(2):
        visit = add(session, "visits", patient_id=patient["id"], status="registered")
        if attempt == 0:
            add(session, "visit_services", visit_id=visit["id"], patient_id=patient["id"], service_id=service["id"], active=True)
        else:
            with pytest.raises(IntegrityError) as caught:
                with session.begin_nested():
                    add(session, "visit_services", visit_id=visit["id"], patient_id=patient["id"], service_id=service["id"], active=True)
            assert caught.value.orig.sqlstate == "23505"


def test_finalized_records_and_snapshots_are_immutable(session):
    patient, provider, _, actor = base(session)
    visit = add(session, "visits", patient_id=patient["id"], status="registered")
    record = add(session, "medical_records", visit_id=visit["id"], provider_id=provider["id"],
                 status="finalized", diagnosis_note="Synthetic clinician input")
    snapshot = add(session, "medical_publications", medical_record_id=record["id"], version=1,
                   published_by_id=actor["id"], source_record_version=1, snapshot={"diagnosis": "Synthetic"})
    for table, identifier, change in [("medical_records", record["id"], "diagnosis_note='Changed'"),
                                      ("medical_publications", snapshot["id"], "version=2")]:
        with pytest.raises(IntegrityError) as caught:
            with session.begin_nested():
                session.execute(text(f"UPDATE {table} SET {change} WHERE id=:identifier"), {"identifier": identifier})
        assert caught.value.orig.sqlstate == "23514"


@pytest.mark.parametrize("kind", ["prescription_item", "record_status", "appointment_time"])
def test_clinic_required_fields_and_states(session, kind):
    patient, provider, service, _ = base(session)
    visit = add(session, "visits", patient_id=patient["id"], status="registered")
    record = add(session, "medical_records", visit_id=visit["id"], status="draft")
    prescription = add(session, "prescriptions", medical_record_id=record["id"], status="draft")
    with pytest.raises(IntegrityError) as caught:
        with session.begin_nested():
            if kind == "prescription_item":
                add(session, "prescription_items", prescription_id=prescription["id"],
                    medicine_name=" ", dosage="Entered", frequency="Entered",
                    duration="Entered", instructions="Entered")
            elif kind == "record_status":
                session.execute(text("UPDATE medical_records SET status='invalid' WHERE id=:id"), {"id": record["id"]})
            else:
                appointment(session, patient, provider, service, time(10), time(9))
    assert caught.value.orig.sqlstate in {"23514", "22000"}


def test_legacy_rows_are_preserved_without_invented_provenance(session):
    patient, _, _, _ = base(session)
    visit = add(session, "visits", patient_id=patient["id"], status="registered")
    row = session.execute(text("SELECT legacy_incomplete, provider_id, arrival_time FROM visits WHERE id=:id"),
                          {"id": visit["id"]}).one()
    assert row.legacy_incomplete and row.provider_id is None and row.arrival_time is None
