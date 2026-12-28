from datetime import date
from uuid import UUID

from sqlalchemy import Boolean, Date, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDMixin


class Food(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "foods"

    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class NutritionAssessment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "nutrition_assessments"

    patient_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    visit_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("visits.id"))
    assessor_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("staff.id"))
    assessment_date: Mapped[date] = mapped_column(Date, nullable=False)
    summary: Mapped[str | None] = mapped_column(Text)


class NutritionPlan(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "nutrition_plans"

    patient_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("patients.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="draft")


class NutritionPlanVersion(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "nutrition_plan_versions"

    plan_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("nutrition_plans.id"), nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    approved_by_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"))
    approved_at: Mapped[date | None] = mapped_column(Date)
    published_at: Mapped[date | None] = mapped_column(Date)
