from typing import Annotated
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]

class StrictBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

class RecordBody(StrictBody):
    version: int = Field(ge=0)
    symptoms: str = Field(default="", max_length=10000)
    findings: str = Field(default="", max_length=10000)
    diagnosis_note: str = Field(default="", max_length=10000)
    care_note: str = Field(default="", max_length=10000)

class VersionBody(StrictBody):
    version: int = Field(ge=1)

class ItemBody(StrictBody):
    medicine_name: Short
    dosage: Short
    frequency: Short
    duration: Short
    instructions: Text

class PrescriptionBody(StrictBody):
    items: list[ItemBody] = Field(min_length=1, max_length=50)
    notes: str = Field(default="", max_length=10000)

class PrescriptionUpdate(PrescriptionBody):
    version: int = Field(ge=1)

class PrescriptionCorrection(StrictBody):
    prescription_id: UUID
    items: list[ItemBody] = Field(min_length=1, max_length=50)

class ReminderCorrection(StrictBody):
    reminder_id: UUID
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
    content: Text

class AmendmentBody(StrictBody):
    expected_version: int = Field(ge=0)
    reason: Text
    symptoms: Text | None = None
    findings: Text | None = None
    diagnosis_note: Text | None = None
    care_note: Text | None = None
    prescriptions: list[PrescriptionCorrection] = Field(default_factory=list, max_length=50)
    reminders: list[ReminderCorrection] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def validate_changes(self):
        if not any((self.symptoms, self.findings, self.diagnosis_note, self.care_note, self.prescriptions, self.reminders)):
            raise ValueError("At least one correction is required")
        for values, key in ((self.prescriptions, "prescription_id"), (self.reminders, "reminder_id")):
            if len({getattr(v, key) for v in values}) != len(values):
                raise ValueError("Duplicate correction reference")
        return self
