from datetime import date
from typing import Literal
from uuid import UUID
from pydantic import Field, SecretStr, field_validator
from app.modules.auth.schemas import StrictBody

class UserCreate(StrictBody):
    login_name: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9_.-]+$")
    temporary_password: SecretStr
    role_codes: list[str] = Field(min_length=1, max_length=7)

class UserUpdate(StrictBody):
    login_name: str = Field(min_length=3, max_length=100, pattern=r"^[a-zA-Z0-9_.-]+$")

class StatusBody(StrictBody):
    active: bool

class ResetPassword(StrictBody):
    temporary_password: SecretStr

class RoleAssignment(StrictBody):
    role_codes: list[str] = Field(min_length=1, max_length=7)

class RolePermissions(StrictBody):
    permission_codes: list[str] = Field(max_length=100)

class StaffBody(StrictBody):
    display_name: str = Field(min_length=1, max_length=150)
    job_title: str = Field(default="", max_length=100)
    user_id: UUID | None = None
    active: bool = True

    @field_validator("display_name")
    @classmethod
    def nonblank(cls, value):
        if not value.strip(): raise ValueError("Name is required")
        return value.strip()

class ScheduleBody(StrictBody):
    staff_id: UUID
    work_date: date
    start_time: str = Field(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")
    end_time: str = Field(pattern=r"^([01][0-9]|2[0-3]):[0-5][0-9]$")

class ServiceBody(StrictBody):
    code: str = Field(min_length=1, max_length=30, pattern=r"^[A-Z0-9_]+$")
    name: str = Field(min_length=1, max_length=150)
    category: Literal["general", "pediatrics", "nutrition", "combined"] = "general"

    @field_validator("name")
    @classmethod
    def nonblank(cls, value):
        if not value.strip(): raise ValueError("Name is required")
        return value.strip()
