from datetime import date, datetime, timedelta, timezone
from typing import Literal
from uuid import UUID
from pydantic import ConfigDict, Field, field_validator, model_validator
from app.modules.auth.schemas import StrictBody

CLINIC_TZ = timezone(timedelta(hours=7))

def clinic_today():
    return datetime.now(CLINIC_TZ).date()

class ClinicBody(StrictBody):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

class VersionBody(ClinicBody):
    version: int = Field(ge=1)

class PatientCreate(ClinicBody):
    full_name: str = Field(min_length=1, max_length=150)
    birth_date: date
    gender: Literal["male", "female", "other", "unknown"]

    @field_validator("birth_date")
    @classmethod
    def valid_birth(cls, value):
        if value > clinic_today(): raise ValueError("Birth date cannot be in the future")
        return value

class PatientUpdate(PatientCreate):
    version: int = Field(ge=1)
    archived: bool = False

class ClinicalProfileBody(VersionBody):
    allergy_note: str = Field(default="", max_length=5000)
    medical_history_note: str = Field(default="", max_length=10000)

class GuardianBody(ClinicBody):
    guardian_id: UUID | None = None
    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    phone: str | None = Field(default=None, max_length=30, pattern=r"^[+0-9 ()-]{6,30}$")
    id_document_masked: str | None = Field(default=None, max_length=30, pattern=r"^[*xX•]{2,}[0-9]{0,4}$")
    relationship_type: Literal["parent", "guardian", "grandparent", "other"]
    is_primary: bool = False
    verified: bool = False

    @model_validator(mode="after")
    def guardian_identity(self):
        if not self.guardian_id and not self.full_name: raise ValueError("Guardian name required")
        if self.guardian_id and any((self.full_name, self.phone, self.id_document_masked)):
            raise ValueError("Link an existing guardian without overwriting shared identity")
        return self

from datetime import time

class AppointmentBody(ClinicBody):
    patient_id: UUID
    provider_id: UUID
    service_id: UUID
    appointment_date: date
    time_slot: time
    end_time: time
    reason: str = Field(min_length=1,max_length=1000)

    @model_validator(mode="after")
    def valid_slot(self):
        if self.appointment_date<clinic_today():raise ValueError("Past appointment date")
        if self.time_slot.tzinfo or self.end_time.tzinfo:raise ValueError("Use local clinic time")
        if not time(8)<=self.time_slot<self.end_time<=time(17):raise ValueError("Invalid clinic hours")
        if self.time_slot.second or self.end_time.second or self.time_slot.microsecond or self.end_time.microsecond:raise ValueError("Whole minutes required")
        return self

class AppointmentUpdate(AppointmentBody):
    version: int = Field(ge=1)

class AppointmentTransition(VersionBody):
    status: Literal["confirmed","canceled"]

from decimal import Decimal

class ReceptionBody(ClinicBody):
    patient_id: UUID
    guardian_id: UUID
    provider_id: UUID
    nurse_id: UUID | None = None
    service_ids: list[UUID] = Field(min_length=1,max_length=20)
    appointment_id: UUID | None = None
    idempotency_key: UUID
    identity_verified: Literal[True]

    @field_validator("service_ids")
    @classmethod
    def unique_services(cls,value):
        if len(set(value))!=len(value):raise ValueError("Duplicate service")
        return sorted(value,key=str)

class AssignmentBody(VersionBody):
    provider_id: UUID
    nurse_id: UUID | None = None

class VisitTransition(VersionBody):
    status: Literal["waiting","in_progress","completed","canceled"]

class MeasurementBody(ClinicBody):
    height_cm: Decimal = Field(gt=0,le=999.99,max_digits=5,decimal_places=2,allow_inf_nan=False)
    weight_kg: Decimal = Field(gt=0,le=999.99,max_digits=5,decimal_places=2,allow_inf_nan=False)
    recorded_at: datetime
    note: str = Field(default="",max_length=2000)
    supersedes_id: UUID | None = None
    correction_reason: str | None = Field(default=None,min_length=1,max_length=1000)

    @model_validator(mode="after")
    def valid_measurement(self):
        if self.recorded_at.tzinfo is None or self.recorded_at>datetime.now(timezone.utc):raise ValueError("Invalid measurement timestamp")
        if bool(self.supersedes_id)!=bool(self.correction_reason):raise ValueError("Correction requires reference and reason")
        return self

class LegacyVisitReconcile(ClinicBody):
    version: int = Field(ge=1)
    provider_id: UUID
    nurse_id: UUID | None = None
    guardian_id: UUID
    service_ids: list[UUID] = Field(min_length=1,max_length=20)
    arrival_time: datetime
    identity_verified: Literal[True]

    @model_validator(mode="after")
    def verified_facts(self):
        if self.arrival_time.tzinfo is None or self.arrival_time>datetime.now(timezone.utc):
            raise ValueError("Verified nonfuture arrival timestamp required")
        if len(set(self.service_ids))!=len(self.service_ids): raise ValueError("Duplicate service")
        return self
