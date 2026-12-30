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
