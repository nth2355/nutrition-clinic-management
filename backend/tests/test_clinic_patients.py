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


def test_dual_role_nurse_assignment_does_not_grant_doctor_history_or_writes(clinic):
    from app.shared.models import User, Role
    patient = clinic.patient()
    clinic.assigned_visit(patient["id"])
    with Session(clinic.engine) as db:
        user = db.get(User, clinic.accounts["nurse"]["id"])
        user.roles.append(db.scalar(select(Role).where(Role.code == "doctor")))
        db.get(Patient, patient["id"]).medical_history_note = "Synthetic doctor-only history"
        db.commit()
    response = clinic.request("nurse", "GET", f"/patients/{patient['id']}/clinical-profile")
    assert response.status_code == 200
    assert "medical_history_note" not in response.json()
    response = clinic.request("nurse", "PUT", f"/patients/{patient['id']}/clinical-profile",
                              {"version": 1, "medical_history_note": "Should not persist"})
    assert response.status_code == 404


def test_assignment_revocation_and_clinical_profile_version(clinic):
    patient = clinic.patient()
    visit_id = clinic.assigned_visit(patient["id"])
    path = f"/patients/{patient['id']}/clinical-profile"
    body = {"version": 1, "allergy_note": "Synthetic allergy", "medical_history_note": "Synthetic history"}
    assert clinic.request("doctor", "PUT", path, body).status_code == 200
    assert clinic.request("doctor", "PUT", path, body).status_code == 409
    with Session(clinic.engine) as db:
        db.get(Visit, visit_id).provider_id = clinic.accounts["doctor2"]["staff_id"]
        db.commit()
    assert clinic.request("doctor", "GET", path).status_code == 404
    assert clinic.request("doctor2", "GET", path).json()["medical_history_note"] == "Synthetic history"


def test_guardian_link_update_and_conflict_rollback(clinic):
    from app.modules.clinic.models import Guardian
    from sqlalchemy import func
    first, second = clinic.patient("Synthetic first"), clinic.patient("Synthetic second")
    path = f"/patients/{first['id']}/guardians"
    body = {"full_name": "Synthetic parent", "relationship_type": "parent", "is_primary": True, "verified": True}
    created = clinic.request("receptionist", "POST", path, body).json()
    guardian_id = created["guardian_id"]
    linked = {"guardian_id": guardian_id, "relationship_type": "parent", "verified": False}
    assert clinic.request("receptionist", "POST", f"/patients/{second['id']}/guardians", linked).status_code == 201
    assert clinic.request("receptionist", "POST", f"/patients/{second['id']}/guardians", linked).status_code == 409
    assert clinic.request("receptionist", "PUT", path + "/" + guardian_id, {**body, "full_name": "Changed shared"}).status_code == 409
    updated = clinic.request("receptionist", "PUT", path + "/" + guardian_id, linked)
    assert updated.status_code == 200 and updated.json()["verified_at"] is None
    assert updated.json()["full_name"] == "Synthetic parent"


def test_revoked_patient_permission_and_archive_open_visit(clinic):
    from app.shared.models import Role
    patient = clinic.patient()
    clinic.assigned_visit(patient["id"])
    body = {"full_name": "Synthetic child", "birth_date": "2020-01-01", "gender": "other", "version": 1, "archived": True}
    assert clinic.request("receptionist", "PUT", f"/patients/{patient['id']}", body).status_code == 409
    with Session(clinic.engine) as db:
        role = db.scalar(select(Role).where(Role.code == "receptionist"))
        role.permissions = [p for p in role.permissions if p.code != "clinic.patients.manage"]
        db.commit()
    assert clinic.request("receptionist", "PUT", f"/patients/{patient['id']}", body).status_code == 403
