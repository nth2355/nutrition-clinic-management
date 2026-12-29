from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import Boolean, CheckConstraint, Index, Date, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin


class Staff(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "staff"

    user_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"), unique=True)
    job_title: Mapped[str] = mapped_column(String(100), nullable=False, server_default="")
    display_name: Mapped[str] = mapped_column(String(150), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    user: Mapped["User | None"] = relationship(back_populates="staff")
    schedules: Mapped[list["StaffSchedule"]] = relationship(back_populates="staff")


class StaffSchedule(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "staff_schedules"
    __table_args__ = (
        CheckConstraint("start_time ~ '^([01][0-9]|2[0-3]):[0-5][0-9]$' AND end_time ~ '^([01][0-9]|2[0-3]):[0-5][0-9]$' AND start_time < end_time", name="ck_schedule_time_range"),
        Index("ix_staff_schedule_day", "staff_id", "work_date"),
    )
    canceled: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    staff_id: Mapped[UUID] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("staff.id"), nullable=False)
    work_date: Mapped[date] = mapped_column(Date, nullable=False)
    start_time: Mapped[str] = mapped_column(String(5), nullable=False)
    end_time: Mapped[str] = mapped_column(String(5), nullable=False)
    staff: Mapped[Staff] = relationship(back_populates="schedules")


class Service(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "services"
    __table_args__ = (CheckConstraint("category IN ('general', 'pediatrics', 'nutrition', 'combined')", name="ck_service_category"),)
    category: Mapped[str] = mapped_column(String(30), nullable=False, server_default="general")

    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    prices: Mapped[list["ServicePrice"]] = relationship(back_populates="service")


class AuditLog(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "audit_logs"

    actor_id: Mapped[UUID | None] = mapped_column(PG_UUID(as_uuid=True), ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(150), nullable=False)
    target_type: Mapped[str] = mapped_column(String(100), nullable=False)
    target_id: Mapped[str] = mapped_column(String(100), nullable=False)
    result: Mapped[str] = mapped_column(String(50), nullable=False)
    detail: Mapped[str | None] = mapped_column(Text, nullable=True)
