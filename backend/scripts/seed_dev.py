"""Idempotent synthetic seed data for local development."""

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.db.models
from app.modules.administration.models import Service
from app.modules.clinic.models import Guardian, Patient, PatientGuardian
from app.shared.models import Role


ROLE_NAMES = [
    "Quản trị viên",
    "Quản lý phòng khám",
    "Nhân viên lễ tân",
    "Điều dưỡng",
    "Bác sĩ",
    "Chuyên gia dinh dưỡng",
    "Nhân viên thu ngân",
    "Khách hàng",
]

SERVICES = [
    ("PK_GENERAL", "Khám nhi tổng quát"),
    ("NUTRITION", "Tư vấn dinh dưỡng"),
    ("COMBINED", "Khám và tư vấn dinh dưỡng"),
]


def seed(session: Session) -> None:
    """Caller owns the transaction; never modify existing clinical records."""
    with session.begin_nested():
        for name in ROLE_NAMES:
            if session.scalar(select(Role).where(Role.name == name)) is None:
                session.add(Role(name=name))

        for code, name in SERVICES:
            if session.scalar(select(Service).where(Service.code == code)) is None:
                session.add(Service(code=code, name=name, active=True))

        if session.scalar(select(Patient).where(Patient.public_code == "DEMO-PHASE11")) is None:
            guardian = Guardian(full_name="Synthetic demo guardian", phone=None, id_document_masked=None)
            patient = Patient(
                public_code="DEMO-PHASE11",
                full_name="Synthetic demo patient",
                gender="Nữ",
                allergy_note="Chưa ghi nhận",
                medical_history_note="Dữ liệu tổng hợp minh họa",
                archived=False,
            )
            session.add_all([guardian, patient])
            session.flush()
            session.add(PatientGuardian(
                patient_id=patient.id, guardian_id=guardian.id,
                relationship_type="guardian", verified=False, is_primary=True,
            ))


def main() -> None:
    from app.core.config import get_settings
    from app.db.session import SessionLocal
    from sqlalchemy.engine import make_url

    settings = get_settings()
    if settings.app_env != "development" or make_url(settings.database_url).database != "nurturecare":
        raise SystemExit("Seed requires development environment and nurturecare database")
    with SessionLocal() as session:
        seed(session)
        session.commit()


if __name__ == "__main__":
    main()
