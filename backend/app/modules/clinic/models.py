from datetime import date, time, datetime
from uuid import UUID

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, Integer, Numeric, String, Text, Time, UniqueConstraint, DateTime, Index, ForeignKeyConstraint, text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSONB, ExcludeConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin


class Guardian(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "guardians"

    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30))
    id_document_masked: Mapped[str | None] = mapped_column(String(30))


class Patient(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "patients"
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")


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
        Index("uq_primary_guardian", "patient_id", unique=True, postgresql_where=text("is_primary")),
    )
    verified_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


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
        UniqueConstraint("id", "patient_id", name="uq_appointment_patient"),
        CheckConstraint("legacy_incomplete OR (provider_id IS NOT NULL AND service_id IS NOT NULL AND end_time IS NOT NULL AND time_slot < end_time AND end_time <= '17:00:00' AND status IN ('pending','confirmed','checked_in','canceled'))", name="ck_appointment_complete"),
        ExcludeConstraint(("provider_id", "="), (text("tsrange(appointment_date + time_slot, appointment_date + end_time, '[)')"), "&&"), where=text("status <> 'canceled' AND provider_id IS NOT NULL AND end_time IS NOT NULL"), name="ex_appointment_provider_time", using="gist"),
        Index("ix_appointment_patient_date", "patient_id", "appointment_date"),
        CheckConstraint("time_slot IS NULL OR time_slot >= '08:00:00' AND time_slot <= '17:00:00'", name="ck_appointment_time"),
    )
    provider_id: Mapped[UUID | None] = mapped_column(ForeignKey("staff.id"))
    service_id: Mapped[UUID | None] = mapped_column(ForeignKey("services.id"))
    end_time: Mapped[time | None] = mapped_column(Time)
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    legacy_incomplete: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")


    patient_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    appointment_date: Mapped[date] = mapped_column(Date, nullable=False)
    time_slot: Mapped[time] = mapped_column(Time, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="pending")
    walk_in: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    patient: Mapped[Patient] = relationship(back_populates="appointments")
    visit: Mapped["Visit | None"] = relationship(back_populates="appointment", uselist=False, foreign_keys="Visit.appointment_id")


class Visit(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "visits"
    __table_args__ = (
        UniqueConstraint("id", "patient_id", name="uq_visit_patient"),
        ForeignKeyConstraint(["appointment_id", "patient_id"], ["appointments.id", "appointments.patient_id"], name="fk_visit_appointment_patient"),
        ForeignKeyConstraint(["patient_id", "guardian_id"], ["patient_guardians.patient_id", "patient_guardians.guardian_id"], name="fk_visit_guardian"),
        CheckConstraint("legacy_incomplete OR (provider_id IS NOT NULL AND arrival_time IS NOT NULL AND status IN ('registered','waiting','in_progress','completed','canceled'))", name="ck_visit_complete"),
        Index("ix_visit_queue", "status", "arrival_time", "id"),
        Index("ix_visit_provider", "provider_id", "status"),
        Index("ix_visit_nurse", "nurse_id", "status"),
    )
    provider_id: Mapped[UUID | None] = mapped_column(ForeignKey("staff.id"))
    nurse_id: Mapped[UUID | None] = mapped_column(ForeignKey("staff.id"))
    guardian_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    verified_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    arrival_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    idempotency_key: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), unique=True)
    request_fingerprint: Mapped[str | None] = mapped_column(String(64))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    legacy_incomplete: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")


    patient_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    appointment_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("appointments.id"), unique=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="registered")
    arrived_at: Mapped[str | None] = mapped_column(String(30))
    patient: Mapped[Patient] = relationship(back_populates="visits")
    appointment: Mapped[Appointment | None] = relationship(back_populates="visit", foreign_keys=[appointment_id])
    medical_record: Mapped["MedicalRecord | None"] = relationship(back_populates="visit", uselist=False)
    follow_up: Mapped["FollowUp | None"] = relationship(back_populates="visit", uselist=False)


class VitalMeasurement(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "vital_measurements"
    __table_args__ = (
        ForeignKeyConstraint(["visit_id", "patient_id"], ["visits.id", "visits.patient_id"], name="fk_measurement_visit_patient"),
        Index("ix_measurement_patient_time", "patient_id", "recorded_at"),
        CheckConstraint("height_cm > 0", name="ck_vital_height_positive"),
        CheckConstraint("weight_kg > 0", name="ck_vital_weight_positive"),
    )
    visit_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    recorded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    supersedes_id: Mapped[UUID | None] = mapped_column(ForeignKey("vital_measurements.id"), unique=True)
    correction_reason: Mapped[str | None] = mapped_column(Text)


    patient_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    recorded_by_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"))
    measured_at: Mapped[date] = mapped_column(Date, nullable=False)
    height_cm: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    weight_kg: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    note: Mapped[str | None] = mapped_column(Text)
    patient: Mapped[Patient] = relationship(back_populates="vital_measurements")


class MedicalRecord(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "medical_records"
    __table_args__ = (
        UniqueConstraint("id", "visit_id", name="uq_record_visit"),
        CheckConstraint("status IN ('draft','finalized')", name="ck_medical_record_status"),
    )
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    symptoms: Mapped[str | None] = mapped_column(Text)
    findings: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    finalized_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")
    legacy_incomplete: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")


    visit_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("visits.id"), unique=True, nullable=False)
    provider_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("staff.id"))
    diagnosis_note: Mapped[str | None] = mapped_column(Text)
    care_note: Mapped[str | None] = mapped_column(Text)
    visit: Mapped[Visit] = relationship(back_populates="medical_record")


class Prescription(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "prescriptions"
    __table_args__ = (CheckConstraint("status IN ('draft','finalized')", name="ck_prescription_status"),)
    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")


    medical_record_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("medical_records.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")
    notes: Mapped[str | None] = mapped_column(Text)


class MedicalReminder(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "medical_reminders"
    __table_args__ = (
        ForeignKeyConstraint(["visit_id", "patient_id"], ["visits.id", "visits.patient_id"], name="fk_reminder_visit_patient"),
        ForeignKeyConstraint(["medical_record_id", "visit_id"], ["medical_records.id", "medical_records.visit_id"], name="fk_reminder_record_visit"),
        CheckConstraint("status IN ('draft','published','canceled')", name="ck_reminder_status"),
    )
    medical_record_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True))
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default="draft")
    due_date: Mapped[date | None] = mapped_column(Date)
    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    published_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    version: Mapped[int] = mapped_column(Integer, nullable=False, server_default="1")


    patient_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    visit_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("visits.id"))
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    published: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class FollowUp(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "follow_ups"
    appointment_id: Mapped[UUID | None] = mapped_column(ForeignKey("appointments.id"), unique=True)
    instructions: Mapped[str | None] = mapped_column(Text)
    created_by_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))


    visit_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("visits.id"), unique=True, nullable=False)
    follow_up_date: Mapped[date | None] = mapped_column(Date)
    reason: Mapped[str | None] = mapped_column(Text)
    visit: Mapped[Visit] = relationship(back_populates="follow_up")


class VisitService(Base, TimestampMixin):
    __tablename__ = "visit_services"
    __table_args__ = (
        ForeignKeyConstraint(["visit_id", "patient_id"], ["visits.id", "visits.patient_id"], name="fk_visit_service_patient"),
        Index("uq_open_patient_service", "patient_id", "service_id", unique=True, postgresql_where=text("active")),
    )
    visit_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), primary_key=True)
    service_id: Mapped[UUID] = mapped_column(ForeignKey("services.id"), primary_key=True)
    patient_id: Mapped[UUID] = mapped_column(ForeignKey("patients.id"), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="true")


class PrescriptionItem(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "prescription_items"
    __table_args__ = (CheckConstraint("length(trim(medicine_name)) > 0 AND length(trim(dosage)) > 0 AND length(trim(frequency)) > 0 AND length(trim(duration)) > 0 AND length(trim(instructions)) > 0", name="ck_prescription_item_required"),)
    prescription_id: Mapped[UUID] = mapped_column(ForeignKey("prescriptions.id"), nullable=False, index=True)
    medicine_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dosage: Mapped[str] = mapped_column(String(200), nullable=False)
    frequency: Mapped[str] = mapped_column(String(200), nullable=False)
    duration: Mapped[str] = mapped_column(String(200), nullable=False)
    instructions: Mapped[str] = mapped_column(Text, nullable=False)


class MedicalAmendment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "medical_amendments"
    __table_args__ = (
        UniqueConstraint("medical_record_id", "version", name="uq_medical_amendment_version"),
        CheckConstraint("version > 0 AND length(trim(reason)) > 0", name="ck_amendment_valid"),
    )
    medical_record_id: Mapped[UUID] = mapped_column(ForeignKey("medical_records.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    author_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    changes: Mapped[dict] = mapped_column(JSONB, nullable=False)


class MedicalPublication(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "medical_publications"
    __table_args__ = (
        UniqueConstraint("medical_record_id", "version", name="uq_medical_publication_version"),
        CheckConstraint("version > 0", name="ck_publication_version"),
    )
    medical_record_id: Mapped[UUID] = mapped_column(ForeignKey("medical_records.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    published_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    prior_version_id: Mapped[UUID | None] = mapped_column(ForeignKey("medical_publications.id"))
    amendment_id: Mapped[UUID | None] = mapped_column(ForeignKey("medical_amendments.id"))
    source_record_version: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text)
    snapshot: Mapped[dict] = mapped_column(JSONB, nullable=False)
