from datetime import date
from uuid import UUID
from pydantic import Field, model_validator
from .clinical_schemas import StrictBody, Text, VersionBody
from .schemas import AppointmentBody

class FollowUpBody(AppointmentBody):
    instructions: Text

class FollowUpUpdate(FollowUpBody):
    version: int = Field(ge=1)

class ReminderBody(StrictBody):
    title: str = Field(min_length=1, max_length=150)
    content: Text
    due_date: date | None = None

    @model_validator(mode="after")
    def nonblank_title(self):
        self.title = self.title.strip()
        if not self.title: raise ValueError("Title is required")
        return self

class ReminderUpdate(ReminderBody):
    version: int = Field(ge=1)

class PublicationBody(StrictBody):
    expected_version: int = Field(ge=0)
    record_version: int = Field(ge=1)
    amendment_id: UUID | None = None
    reason: Text | None = None
    prescription_ids: list[UUID] = Field(default_factory=list, max_length=50)
    reminder_ids: list[UUID] = Field(default_factory=list, max_length=50)
    measurement_ids: list[UUID] = Field(default_factory=list, max_length=50)

    @model_validator(mode="after")
    def selected_artifacts(self):
        for ids in (self.prescription_ids, self.reminder_ids, self.measurement_ids):
            if len(set(ids)) != len(ids): raise ValueError("Duplicate selected artifact")
        if self.expected_version and not self.reason: raise ValueError("Republication reason is required")
        return self
