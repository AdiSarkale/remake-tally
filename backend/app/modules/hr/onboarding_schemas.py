"""Pydantic contracts for employee onboarding."""
from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


class OnboardingChecklistItemCreate(BaseModel):
    category: Literal["task", "document"]
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(default="", max_length=4000)
    required: bool = True
    sort_order: int = Field(default=0, ge=0, le=10000)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Checklist title is required")
        return normalized


class OnboardingCreate(BaseModel):
    employee_id: str = Field(min_length=1, max_length=36)
    department: str = Field(min_length=1, max_length=120)
    designation: str = Field(default="", max_length=120)
    branch_id: str | None = Field(default=None, max_length=36)
    manager_employee_id: str | None = Field(default=None, max_length=36)
    checklist_items: list[OnboardingChecklistItemCreate] = Field(default_factory=list, max_length=100)

    @field_validator("department")
    @classmethod
    def normalize_department(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Department is required")
        return normalized

    @field_validator("designation")
    @classmethod
    def normalize_designation(cls, value: str) -> str:
        return value.strip()


class OnboardingChecklistItemUpdate(BaseModel):
    status: Literal["pending", "completed", "waived"]
    evidence_reference: str = Field(default="", max_length=500)
    waiver_reason: str = Field(default="", max_length=2000)

    @field_validator("evidence_reference", "waiver_reason")
    @classmethod
    def trim_text(cls, value: str) -> str:
        return value.strip()


class OnboardingReasonIn(BaseModel):
    reason: str = Field(min_length=1, max_length=2000)

    @field_validator("reason")
    @classmethod
    def normalize_reason(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("A reason is required")
        return normalized


class OnboardingChecklistItemOut(BaseModel):
    id: str
    onboarding_id: str
    category: str
    title: str
    description: str
    required: bool
    status: str
    evidence_reference: str
    waiver_reason: str
    completed_by: str | None
    completed_at: datetime | None
    sort_order: int
    created_at: datetime | None
    updated_at: datetime | None


class OnboardingCaseOut(BaseModel):
    id: str
    employee_id: str
    employee_code: str
    employee_name: str
    joining_date: date
    department: str
    designation: str
    branch_id: str | None
    manager_employee_id: str | None
    status: str
    created_by: str
    submitted_by: str | None
    submitted_at: datetime | None
    decided_by: str | None
    decided_at: datetime | None
    decision_reason: str
    completed_at: datetime | None
    cancelled_at: datetime | None
    cancellation_reason: str
    created_at: datetime | None
    updated_at: datetime | None
    checklist_items: list[OnboardingChecklistItemOut] = Field(default_factory=list)
