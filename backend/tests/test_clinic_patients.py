from uuid import UUID
from datetime import date, timedelta
import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session
from fastapi.testclient import TestClient
from clinic_support import clinic, database
from app.main import app
from app.modules.clinic.models import Patient, Visit
from app.modules.administration.models import AuditLog


def test_patient_crud_search_duplicates_archive_and_audit(clinic):
    patient = clinic.patient()
    assert patient["public_code"] and patient["version"] == 1
    assert not {"allergy_note", "medical_history_note"}.intersection(patient)
    found = clinic.request("receptionist", "GET", "/patients?q=Synthetic%20child&limit=1").json()
    assert found["total"] == 1 and len(found["items"]) == 1
    duplicates = clinic.request("receptionist", "GET", "/patients/duplicates?full_name=Synthetic%20child&birth_date=2020-01-01").json()
    assert duplicates["items"][0]["id"] == patient["id"]
    body = {"full_name": "Synthetic updated", "birth_date": "2020-01-01", "gender": "other", "version": 1, "archived": True}
    changed = clinic.request("receptionist", "PUT", "/patients/" + patient["id"], body)
    assert changed.status_code == 200 and changed.json()["version"] == 2
    assert clinic.request("receptionist", "PUT", "/patients/" + patient["id"], body).status_code == 409
    with Session(clinic.engine) as db:
        assert db.get(Patient, patient["id"]).archived
        assert db.scalar(select(AuditLog).where(AuditLog.action == "clinic.patient.update")) is not None


@pytest.mark.parametrize("body", [
    {"full_name": " ", "birth_date": "2020-01-01", "gender": "other"},
    {"full_name": "Synthetic", "birth_date": "2100-01-01", "gender": "other"},
    {"full_name": "Synthetic", "birth_date": "2020-01-01", "gender": "invalid"},
])
def test_invalid_demographics_rejected(clinic, body):
    assert clinic.request("receptionist", "POST", "/patients", body).status_code == 422


def test_guardian_primary_verification_and_masked_identity(clinic):
    patient = clinic.patient()
    body = {"full_name": "Synthetic guardian", "phone": "0900000000",
            "relationship_type": "parent", "is_primary": True, "verified": True}
    first = clinic.request("receptionist", "POST", f"/patients/{patient['id']}/guardians", body)
    assert first.status_code == 201
    assert first.json()["verified_at"] and first.json()["verified_by_id"]
    second = clinic.request("receptionist", "POST", f"/patients/{patient['id']}/guardians",
                            {**body, "full_name": "Synthetic second"})
    assert second.status_code == 409
    bad = clinic.request("receptionist", "POST", f"/patients/{patient['id']}/guardians",
                         {**body, "is_primary": False, "id_document_masked": "123456789012"})
    assert bad.status_code == 422


@pytest.mark.parametrize("role", ["admin", "manager", "receptionist", "customer"])
def test_general_roles_never_grant_clinical_access(clinic, role):
    patient = clinic.patient()
    response = clinic.request(role, "GET", f"/patients/{patient['id']}/clinical-profile")
    assert response.status_code == 403


def test_assigned_doctor_and_nurse_have_distinct_scope(clinic):
    patient = clinic.patient()
    visit_id = clinic.assigned_visit(patient["id"])
    with Session(clinic.engine) as db:
        row = db.get(Patient, patient["id"])
        row.allergy_note, row.medical_history_note = "Synthetic allergy", "Synthetic private history"
        db.commit()
    doctor = clinic.request("doctor", "GET", f"/patients/{patient['id']}/clinical-profile")
    nurse = clinic.request("nurse", "GET", f"/patients/{patient['id']}/clinical-profile")
    assert doctor.status_code == nurse.status_code == 200
    assert doctor.json()["medical_history_note"] == "Synthetic private history"
    assert nurse.json()["allergy_note"] == "Synthetic allergy"
    assert "medical_history_note" not in nurse.json()
    assert clinic.request("doctor2", "GET", f"/patients/{patient['id']}/clinical-profile").status_code == 404
    assert clinic.request("doctor2", "GET", "/patients").json()["items"] == []
    with Session(clinic.engine) as db:
        db.get(Visit, visit_id).status = "completed"; db.commit()
    assert clinic.request("doctor", "GET", f"/patients/{patient['id']}/clinical-profile").status_code == 404


def test_unauthenticated_and_customer_patient_directory_denied(clinic):
    with TestClient(app) as client:
        assert client.get("/api/v1/clinic/patients").status_code == 401
    assert clinic.request("customer", "GET", "/patients").status_code == 403
