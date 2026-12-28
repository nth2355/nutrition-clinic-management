from datetime import date, time
from uuid import UUID

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Integer, Numeric, String, Text, Time, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin


class Guardian(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "guardians"

    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30))
    id_document_masked: Mapped[str | None] = mapped_column(String(30))


class Patient(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "patients"

    public_code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    birth_date: Mapped[date | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(String(20))
    allergy_note: Mapped[str | None] = mapped_column(Text)
    medical_history_note: Mapped[str | None] = mapped_column(Text)
    archived: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    guardians: Mapped[list["PatientGuardian"]] = relationship(back_populates="patient")
    appointments: Mapped[list["Appointment"]] = relationship(back_populates="patient")
    visits: Mapped[list["Visit"]] = relationship(back_populates="patient")
    vital_measurements: Mapped[list["VitalMeasurement"]] = relationship(back_populates="patient")
    customer_account: Mapped["CustomerAccount | None"] = relationship(back_populates="patient", uselist=False)


class PatientGuardian(Base, TimestampMixin):
    __tablename__ = "patient_guardians"
    __table_args__ = (
        UniqueConstraint("patient_id", "guardian_id", "relationship_type", name="uq_patient_guardian_relationship"),
    )

    patient_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("patients.id"), primary_key=True)
    guardian_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("guardians.id"), primary_key=True)
    relationship_type: Mapped[str] = mapped_column(String(50), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    patient: Mapped[Patient] = relationship(back_populates="guardians")
    guardian: Mapped[Guardian] = relationship()


class Appointment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "appointments"
    __table_args__ = (
        CheckConstraint("time_slot IS NULL OR time_slot >= '08:00:00' AND time_slot <= '17:00:00'", name="ck_appointment_time"),
    )

    patient_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    appointment_date: Mapped[date] = mapped_column(Date, nullable=False)
    time_slot: Mapped[time] = mapped_column(Time, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    walk_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    patient: Mapped[Patient] = relationship(back_populates="appointments")
    visit: Mapped["Visit | None"] = relationship(back_populates="appointment", uselist=False)


class Visit(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "visits"

    patient_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    appointment_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("appointments.id"), unique=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="registered")
    arrived_at: Mapped[str | None] = mapped_column(String(30))
    patient: Mapped[Patient] = relationship(back_populates="visits")
    appointment: Mapped[Appointment | None] = relationship(back_populates="visit")
    medical_record: Mapped["MedicalRecord | None"] = relationship(back_populates="visit", uselist=False)
    follow_up: Mapped["FollowUp | None"] = relationship(back_populates="visit", uselist=False)


class VitalMeasurement(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "vital_measurements"
    __table_args__ = (
        CheckConstraint("height_cm > 0", name="ck_vital_height_positive"),
        CheckConstraint("weight_kg > 0", name="ck_vital_weight_positive"),
    )

    patient_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    recorded_by_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"))
    measured_at: Mapped[date] = mapped_column(Date, nullable=False)
    height_cm: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    weight_kg: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    patient: Mapped[Patient] = relationship(back_populates="vital_measurements")


class MedicalRecord(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "medical_records"

    visit_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("visits.id"), unique=True, nullable=False)
    provider_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("staff.id"))
    diagnosis_note: Mapped[str | None] = mapped_column(Text)
    care_note: Mapped[str | None] = mapped_column(Text)
    visit: Mapped[Visit] = relationship(back_populates="medical_record")


class Prescription(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "prescriptions"

    medical_record_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("medical_records.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    notes: Mapped[str | None] = mapped_column(Text)


class MedicalReminder(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "medical_reminders"

    patient_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    visit_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("visits.id"))
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class FollowUp(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "follow_ups"

    visit_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("visits.id"), unique=True, nullable=False)
    follow_up_date: Mapped[date | None] = mapped_column(Date)
    reason: Mapped[str | None] = mapped_column(Text)
    visit: Mapped[Visit] = relationship(back_populates="follow_up")
