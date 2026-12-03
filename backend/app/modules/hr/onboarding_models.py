"""Employee onboarding persistence models."""
from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.session import Base
from app.modules._base import _uuid


class HROnboardingCase(Base):
    """A tenant-local onboarding case linked to one existing employee master."""

    __tablename__ = "hr_onboarding_cases"
    __table_args__ = (
        UniqueConstraint("employee_id", name="uq_hr_onboarding_employee"),
        CheckConstraint(
            "status IN ('in_progress', 'pending_approval', 'returned', 'completed', 'cancelled')",
            name="ck_hr_onboarding_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    employee_id: Mapped[str] = mapped_column(
        ForeignKey("employees.id", ondelete="RESTRICT"), nullable=False, index=True,
    )
    joining_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    department: Mapped[str] = mapped_column(String(120), nullable=False)
    designation: Mapped[str] = mapped_column(String(120), nullable=False, default="")
    branch_id: Mapped[str | None] = mapped_column(
        ForeignKey("hr_branches.id", ondelete="RESTRICT"), nullable=True, index=True,
    )
    manager_employee_id: Mapped[str | None] = mapped_column(
        ForeignKey("employees.id", ondelete="RESTRICT"), nullable=True, index=True,
    )
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="in_progress", index=True)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    submitted_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    cancellation_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False,
    )


class HROnboardingChecklistItem(Base):
    """An auditable task or required-document reference within an onboarding case."""

    __tablename__ = "hr_onboarding_checklist_items"
    __table_args__ = (
        CheckConstraint("category IN ('task', 'document')", name="ck_hr_onboarding_item_category"),
        CheckConstraint("status IN ('pending', 'completed', 'waived')", name="ck_hr_onboarding_item_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    onboarding_id: Mapped[str] = mapped_column(
        ForeignKey("hr_onboarding_cases.id", ondelete="CASCADE"), nullable=False, index=True,
    )
    category: Mapped[str] = mapped_column(String(16), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    required: Mapped[bool] = mapped_column(nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    evidence_reference: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    waiver_reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    completed_by: Mapped[str | None] = mapped_column(String(64), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False,
    )
