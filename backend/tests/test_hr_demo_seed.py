"""Regression tests for the isolated two-tenant Nexora HR demo dataset."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import models
from app.hr_demo_seed import (
    DEMO_PASSWORD,
    TENANTS,
    DemoSeedSafetyError,
    seed_tenant_data,
    _database_fingerprint,
)


def _new_database():
    engine = create_engine("sqlite:///:memory:")
    models.Base.metadata.create_all(engine)
    return engine, Session(engine)


def test_two_hr_demo_tenants_have_isolated_complete_repeatable_data():
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    databases = []
    sessions = []
    try:
        for tenant in TENANTS:
            engine, session = _new_database()
            databases.append(engine)
            sessions.append(session)

        results = [
            seed_tenant_data(sessions[index], tenant, today=today)
            for index, tenant in enumerate(TENANTS)
        ]
        for index, result in enumerate(results):
            db = sessions[index]
            prefix = TENANTS[index]["prefix"]

            assert result["employees"] == 15  # 11 active staff + 4 onboarding candidates
            assert result["users"] == 14  # 11 employee logins + Admin + HR + Finance
            assert result["branches"] == 2
            assert result["shift_types"] == 4
            assert result["roster_entries"] >= 11
            assert result["attendance_events"] >= 24
            assert result["attendance_anomalies"] >= 3
            assert result["correction_requests"] == 4
            assert result["overtime_candidates"] == 4
            assert result["leave_requests"] == 3

            assert db.query(models.Employee).filter(
                ~models.Employee.emp_code.like(f"{prefix}-%")
            ).count() == 0
            assert db.query(models.EmployeeUserLink).count() == 11
            assert db.query(models.EmployeeSalaryProfile).count() == 12  # 11 staff + 1 completed onboarding
            assert db.query(models.HRLeaveBalance).count() == 33
            assert db.query(models.HROnboardingCase).count() == 4
            assert {
                row.status for row in db.query(models.HROnboardingCase).all()
            } == {"in_progress", "pending_approval", "returned", "completed"}
            assert db.query(models.HROnboardingChecklistItem).count() == 15
            assert db.query(models.HRPayrollRun).count() == 0

            assert {
                row.status for row in db.query(models.HRAttendanceAnomaly).all()
            } >= {"open", "resolved", "false_positive"}
            assert {
                row.status for row in db.query(models.HRAttendanceCorrectionRequest).all()
            } == {"submitted", "returned", "applied", "rejected"}
            assert {
                row.status for row in db.query(models.HROvertimeCandidate).all()
            } == {"candidate", "submitted", "supervisor_approved", "approved"}

            night_shift = db.query(models.HRShiftType).filter(
                models.HRShiftType.code == f"{prefix}-NIGHT"
            ).one()
            assert night_shift.end_day_offset == 1

            # A second pass must not duplicate the connected records.
            before = {
                "employees": db.query(models.Employee).count(),
                "users": db.query(models.User).count(),
                "events": db.query(models.HRAttendanceEvent).count(),
                "summaries": db.query(models.HRAttendanceDailySummary).count(),
                "revisions": db.query(models.HRAttendanceSummaryRevision).count(),
                "anomalies": db.query(models.HRAttendanceAnomaly).count(),
                "corrections": db.query(models.HRAttendanceCorrectionRequest).count(),
                "overtime": db.query(models.HROvertimeCandidate).count(),
                "leave_requests": db.query(models.HRLeaveRequest).count(),
            }
            # The seed's original tenant-local as-of date must be reused
            # even when an operator reruns the command on a later calendar day.
            again = seed_tenant_data(
                db, TENANTS[index], today=today + timedelta(days=1)
            )
            after = {
                "employees": db.query(models.Employee).count(),
                "users": db.query(models.User).count(),
                "events": db.query(models.HRAttendanceEvent).count(),
                "summaries": db.query(models.HRAttendanceDailySummary).count(),
                "revisions": db.query(models.HRAttendanceSummaryRevision).count(),
                "anomalies": db.query(models.HRAttendanceAnomaly).count(),
                "corrections": db.query(models.HRAttendanceCorrectionRequest).count(),
                "overtime": db.query(models.HROvertimeCandidate).count(),
                "leave_requests": db.query(models.HRLeaveRequest).count(),
            }
            assert after == before
            assert again["employees"] == 15
            assert again["users"] == 14

        # Same usernames exist in separate tenant databases, but identity rows
        # and employee IDs must never be shared between those databases.
        alpha_ids = {
            row.id for row in sessions[0].query(models.Employee).all()
        }
        beta_ids = {
            row.id for row in sessions[1].query(models.Employee).all()
        }
        assert alpha_ids.isdisjoint(beta_ids)
        assert sessions[0].query(models.User).filter_by(username="demo.hr").one().id != (
            sessions[1].query(models.User).filter_by(username="demo.hr").one().id
        )
        assert DEMO_PASSWORD.startswith("DemoOnly!")
    finally:
        for session in sessions:
            session.close()
        for engine in databases:
            engine.dispose()


def test_hr_demo_seed_refuses_database_with_existing_erp_records():
    engine, db = _new_database()
    try:
        db.add(models.Product(code="REAL-PRODUCT", name="Existing customer product"))
        db.commit()
        today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
        with pytest.raises(DemoSeedSafetyError, match="unrelated ERP data"):
            seed_tenant_data(db, TENANTS[0], today=today)
        assert db.query(models.Product).count() == 1
        assert db.query(models.Employee).count() == 0
    finally:
        db.close()
        engine.dispose()


def test_database_fingerprint_ignores_credentials_and_connection_options():
    first = "postgresql+psycopg://demo_user:secret-a@DB.EXAMPLE:5432/hr_demo?sslmode=require"
    same_database = "postgresql://other_user:secret-b@db.example/hr_demo?sslmode=disable"
    other_database = "postgresql://other_user:secret-b@db.example/hr_demo_beta"

    assert _database_fingerprint(first) == _database_fingerprint(same_database)
    assert _database_fingerprint(first) != _database_fingerprint(other_database)


def test_hr_demo_seed_refuses_to_reseed_after_a_draft_payroll_preview_exists():
    engine, db = _new_database()
    try:
        today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
        db.add(
            models.HRPayrollRun(
                year=today.year,
                month=today.month,
                status="draft",
                created_by="demo.hr",
                revision=1,
            )
        )
        db.commit()

        with pytest.raises(DemoSeedSafetyError, match="already has a payroll run"):
            seed_tenant_data(db, TENANTS[0], today=today)

        assert db.query(models.Employee).count() == 0
        assert db.query(models.HRPayrollRun).count() == 1
    finally:
        db.close()
        engine.dispose()
