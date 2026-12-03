"""Seed two isolated Nexora HR demo tenants with repeatable P0.1 and P1.1 scenarios.

This is deliberately separate from app.seed. It never resets ERP transactions.
Tenant database URLs are resolved from secret references:
  TENANT_DB_URL_NEXORA_HR_DEMO_ALPHA
  TENANT_DB_URL_NEXORA_HR_DEMO_BETA

Usage (from backend):
  python -m app.hr_demo_seed --dry-run
  python -m app.hr_demo_seed --apply

Demo logins use the shared password documented in the demo guide. Never use
these credentials or this dataset in a production environment.
"""
from __future__ import annotations

import argparse
import hashlib
from datetime import date, datetime, time, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app import models
from app.api.routes.approvals import ApprovalRequest, Department
from app.core.config import get_settings
from app.core.security import hash_password
from app.db.control import get_control_session_factory
from app.db.control_models import TenantCompany
from app.db.session import Base
from app.modules.hr.attendance_events import append_attendance_event
from app.modules.core.audit import log_audit
from app.modules.hr.overtime import calculate_candidate
from app.modules.hr.shift_roster_generation import generate_shift_roster
from app.services.tenant_credentials import resolve_tenant_database_url
from app.services.tenants import register_company


DEMO_PASSWORD = "DemoOnly!2026"
TIMEZONE = "Asia/Kolkata"
ROSTER_DAYS = 14

TENANTS = (
    {
        "code": "NEXORA-HR-A",
        "name": "Nexora HR Demo — Tenant Alpha",
        "company_name": "Nexora HR Demo — Alpha Works",
        "secret_ref": "NEXORA_HR_DEMO_ALPHA",
        "prefix": "DEMOA",
        "display_name": "Alpha Works",
        "city": "Pune",
    },
    {
        "code": "NEXORA-HR-B",
        "name": "Nexora HR Demo — Tenant Beta",
        "company_name": "Nexora HR Demo — Beta Components",
        "secret_ref": "NEXORA_HR_DEMO_BETA",
        "prefix": "DEMOB",
        "display_name": "Beta Components",
        "city": "Nashik",
    },
)

EMPLOYEE_ROWS = (
    ("Aarav Desai", "Production", "Production Supervisor", "DEMO-HQ", None, "CNC Machining"),
    ("Isha Kulkarni", "Production", "CNC Operator", "DEMO-HQ", 1, "CNC Machining"),
    ("Kabir Patil", "Production", "Assembly Operator", "DEMO-HQ", 1, "Assembly"),
    ("Meera Joshi", "Production", "Machine Operator", "DEMO-HQ", 1, "Machine Operation"),
    ("Rohan Shah", "Fabrication", "Fabrication Supervisor", "DEMO-PLANT", None, "Welding"),
    ("Sana Khan", "Fabrication", "Welder", "DEMO-PLANT", 5, "Welding"),
    ("Dev Mehta", "Fabrication", "Fabrication Operator", "DEMO-PLANT", 5, "Fabrication"),
    ("Anaya Rao", "Quality", "Quality Supervisor", "DEMO-HQ", None, "Quality Inspection"),
    ("Vihaan More", "Quality", "Quality Inspector", "DEMO-HQ", 8, "Quality Inspection"),
    ("Tara Nair", "Stores", "Stores Supervisor", "DEMO-PLANT", None, "Inventory Control"),
    ("Myra Deshmukh", "Production", "Shift Operator", "DEMO-HQ", 1, "Assembly"),
)

DEPARTMENT_HODS = {
    "Production": "demo.emp001",
    "Fabrication": "demo.emp005",
    "Quality": "demo.emp008",
    "Stores": "demo.emp010",
}


class DemoSeedSafetyError(RuntimeError):
    """Raised when a target does not look like a dedicated empty demo tenant."""


def _upsert(
    db: Session,
    model: type,
    filters: dict[str, Any],
    values: dict[str, Any],
):
    row = db.query(model).filter_by(**filters).one_or_none()
    if row is None:
        row = model(**{**filters, **values})
        db.add(row)
        db.flush()
    else:
        for key, value in values.items():
            setattr(row, key, value)
    return row


def _assert_demo_target(db: Session, tenant: dict[str, str]) -> None:
    """Fail closed rather than mixing synthetic data into a real company."""
    prefix = tenant["prefix"]
    foreign_employees = db.query(models.Employee).filter(
        ~models.Employee.emp_code.like(f"{prefix}-%")
    ).count()
    foreign_users = db.query(models.User).filter(
        ~models.User.username.like("demo.%")
    ).count()
    foreign_branches = db.query(models.HRBranch).filter(
        ~models.HRBranch.code.like(f"{prefix}-%")
    ).count()
    if foreign_employees or foreign_users or foreign_branches:
        raise DemoSeedSafetyError(
            f"{tenant['code']} contains non-demo employees, users or branches; "
            "refusing to mix demo data with existing company records."
        )

    settings = db.get(models.CompanySettings, 1)
    if settings and settings.name not in {
        "MiniTally Manufacturing",
        "Nexora HR Demo",
        tenant["company_name"],
    }:
        raise DemoSeedSafetyError(
            f"{tenant['code']} company settings do not identify a demo tenant."
        )

    unrelated_erp_counts = {
        "parties": db.query(models.Party).count(),
        "products": db.query(models.Product).count(),
        "raw_materials": db.query(models.RawMaterial).count(),
        "purchase_orders": db.query(models.PurchaseOrder).count(),
        "production_orders": db.query(models.ProductionOrder).count(),
        "invoices": db.query(models.Invoice).count(),
        "finance_accounts": db.query(models.FinanceAccount).count(),
        "finance_journals": db.query(models.FinanceJournalEntry).count(),
    }
    populated_erp_tables = [name for name, count in unrelated_erp_counts.items() if count]
    if populated_erp_tables:
        raise DemoSeedSafetyError(
            f"{tenant['code']} contains unrelated ERP data in {', '.join(populated_erp_tables)}; "
            "refusing to mix the HR demo with ERP demo or customer records."
        )

    existing_payroll_runs = db.query(models.HRPayrollRun).count()
    if existing_payroll_runs:
        raise DemoSeedSafetyError(
            f"{tenant['code']} already has a payroll run. Use a fresh disposable "
            "demo tenant to seed again; do not change attendance underneath a payroll preview."
        )


def _ensure_user(
    db: Session,
    username: str,
    full_name: str,
    role: models.Role,
    email: str,
) -> models.User:
    row = db.query(models.User).filter_by(username=username).one_or_none()
    if row is None:
        row = models.User(
            username=username,
            full_name=full_name,
            password_hash=hash_password(DEMO_PASSWORD),
            role=role,
            email=email,
            active=True,
            must_change_password=False,
        )
        db.add(row)
        db.flush()
    else:
        row.full_name = full_name
        row.role = role
        row.email = email
        row.active = True
        row.must_change_password = False
    return row


def _seed_accounts_and_employees(
    db: Session, tenant: dict[str, str], today: date
) -> tuple[dict[str, models.Employee], dict[str, models.User], dict[str, models.HRBranch]]:
    prefix = tenant["prefix"]
    branches = {
        "DEMO-HQ": _upsert(
            db, models.HRBranch,
            {"code": f"{prefix}-HQ"},
            {
                "name": f"{tenant['display_name']} — Main Branch",
                "address": f"Industrial Estate, {tenant['city']}, Maharashtra",
                "timezone": TIMEZONE,
                "active": True,
            },
        ),
        "DEMO-PLANT": _upsert(
            db, models.HRBranch,
            {"code": f"{prefix}-PLANT"},
            {
                "name": f"{tenant['display_name']} — Manufacturing Plant",
                "address": f"Manufacturing Zone, {tenant['city']}, Maharashtra",
                "timezone": TIMEZONE,
                "active": True,
            },
        ),
    }

    _ensure_user(db, "demo.admin", "Demo Tenant Administrator", models.Role.admin, "admin@nexora-demo.example")
    _ensure_user(db, "demo.hr", "Demo HR Manager", models.Role.hr, "hr@nexora-demo.example")
    _ensure_user(db, "demo.finance", "Demo Finance Reviewer", models.Role.accountant, "finance@nexora-demo.example")

    employees: dict[str, models.Employee] = {}
    users: dict[str, models.User] = {}
    for index, (name, department, designation, branch_key, manager_index, skill) in enumerate(EMPLOYEE_ROWS, 1):
        employee_code = f"{prefix}-{index:03d}"
        username = f"demo.emp{index:03d}"
        employee = _upsert(
            db,
            models.Employee,
            {"emp_code": employee_code},
            {
                "name": f"{name} ({tenant['display_name']})",
                "employee_type": "shop_floor" if department in {"Production", "Fabrication", "Stores"} else "staff",
                "department": department,
                "designation": designation,
                "joining_date": today - timedelta(days=180 + index * 3),
                "end_date": None,
                "active": True,
            },
        )
        user = _ensure_user(
            db,
            username,
            name,
            models.Role.operator,
            f"employee{index:03d}@nexora-demo.example",
        )
        link = db.query(models.EmployeeUserLink).filter_by(employee_id=employee.id).one_or_none()
        if link is None:
            link = models.EmployeeUserLink(
                user_id=user.id,
                employee_id=employee.id,
                created_by="demo.seed",
            )
            db.add(link)
            db.flush()
        elif link.user_id != user.id:
            raise DemoSeedSafetyError(
                f"Employee {employee_code} is linked to a different login; refusing to rewrite identity."
            )

        _upsert(
            db,
            models.EmployeeSkill,
            {"employee_id": employee.id, "skill": skill},
            {"level": 3 if index % 3 else 4, "certified": index % 2 == 0, "active": True},
        )
        employees[employee_code] = employee
        users[username] = user

    employee_by_index = {
        index: employees[f"{prefix}-{index:03d}"]
        for index in range(1, len(EMPLOYEE_ROWS) + 1)
    }
    department_rows = (
        ("PROD", "Production", "demo.emp001"),
        ("FAB", "Fabrication", "demo.emp005"),
        ("QUAL", "Quality", "demo.emp008"),
        ("STORES", "Stores", "demo.emp010"),
    )
    for code, name, hod_username in department_rows:
        _upsert(
            db,
            Department,
            {"code": f"{prefix}-{code}"},
            {
                "name": f"{tenant['display_name']} {name}",
                "hod_username": hod_username,
                "active": True,
            },
        )

    for index, (name, department, _designation, branch_key, manager_index, _skill) in enumerate(EMPLOYEE_ROWS, 1):
        employee = employee_by_index[index]
        manager_id = employee_by_index[manager_index].id if manager_index else None
        _upsert(
            db,
            models.EmployeeOrgAssignment,
            {"employee_id": employee.id, "valid_from": today - timedelta(days=180)},
            {
                "branch_id": branches[branch_key].id,
                "manager_employee_id": manager_id,
                "department": department,
                "valid_to": None,
                "created_by": "demo.hr",
            },
        )

    return employees, users, branches


def _seed_payroll_basics(
    db: Session, today: date, employees: dict[str, models.Employee], tenant: dict[str, str]
) -> None:
    _upsert(
        db,
        models.HRPayrollSettings,
        {"id": 1},
        {
            "salary_count_mode": "working_days",
            "monthly_salary_days": 26,
            "week_off_days": "5,6",
            "timezone": TIMEZONE,
        },
    )
    _upsert(
        db,
        models.CompanySettings,
        {"id": 1},
        {
            "name": tenant["company_name"],
            "gst_number": None,
            "address": "Synthetic demo environment — India",
            "invoice_prefix": "DEMO",
            "financial_year": f"{today.year}-{today.year + 1}",
        },
    )
    for index, employee in enumerate(employees.values(), 1):
        annual_salary = 360000 + (index * 42000)
        _upsert(
            db,
            models.EmployeeSalaryProfile,
            {"employee_id": employee.id},
            {
                "annual_salary": annual_salary,
                "basic_pct": 50,
                "hra_pct": 40,
                "da_pct": 0,
                "conveyance_monthly": 1600,
                "medical_allowance_monthly": 1250,
                "pf_pct": 12,
                "professional_tax_monthly": 200,
                "tds_monthly": 0,
            },
        )


def _seed_workforce_policy(
    db: Session, today: date
) -> models.HRWorkforcePolicyVersion:
    return _upsert(
        db,
        models.HRWorkforcePolicyVersion,
        {"version_code": "DEMO-WORKFORCE-2026-01"},
        {
            "effective_from": today - timedelta(days=180),
            "effective_to": None,
            "configuration": {
                "attendance_source_error_margin_minutes": 10,
                "holiday_roster_precedence": "holiday_overrides_roster",
                "demo_seed_as_of_date": today.isoformat(),
            },
            "created_by": "demo.hr",
        },
    )


def _seed_shift_catalog(
    db: Session, tenant: dict[str, str], today: date
) -> tuple[dict[str, models.HRShiftType], dict[str, models.HRShiftBreakRule]]:
    prefix = tenant["prefix"]
    definitions = {
        "DAY": ("Day Shift", time(8, 0), time(17, 0), 0),
        "EVE": ("Evening Shift", time(14, 0), time(22, 0), 0),
        "NIGHT": ("Night Shift", time(22, 0), time(6, 0), 1),
        "GEN": ("General Shift", time(9, 0), time(18, 0), 0),
    }
    shifts: dict[str, models.HRShiftType] = {}
    breaks: dict[str, models.HRShiftBreakRule] = {}
    for code, (name, start, end, end_offset) in definitions.items():
        shift = _upsert(
            db,
            models.HRShiftType,
            {"code": f"{prefix}-{code}"},
            {
                "name": name,
                "start_time": start,
                "end_time": end,
                "end_day_offset": end_offset,
                "active": True,
                "created_by": "demo.hr",
            },
        )
        shifts[code] = shift
        break_start, break_end, duration = (
            (time(12, 30), time(13, 0), 30) if code == "DAY"
            else (time(18, 0), time(18, 30), 30) if code == "EVE"
            else (time(2, 0), time(2, 30), 30) if code == "NIGHT"
            else (time(13, 0), time(14, 0), 60)
        )
        breaks[code] = _upsert(
            db,
            models.HRShiftBreakRule,
            {"shift_type_id": shift.id, "code": f"{prefix}-LUNCH"},
            {
                "name": "Unpaid meal break",
                "sequence": 1,
                "is_paid": False,
                "planned_duration_minutes": duration,
                "scheduled_start_time": break_start,
                "scheduled_end_time": break_end,
                "active": True,
            },
        )

    assignments = (
        ("department", "Production", "DAY", None),
        ("department", "Fabrication", "EVE", None),
        ("department", "Quality", "GEN", None),
        ("department", "Stores", "DAY", None),
    )
    for scope, department, shift_code, employee_id in assignments:
        _upsert(
            db,
            models.HRShiftAssignment,
            {
                "scope_type": scope,
                "department": department,
                "employee_id": employee_id,
                "valid_from": today - timedelta(days=180),
            },
            {
                "branch_id": None,
                "shift_type_id": shifts[shift_code].id,
                "weekdays": [0, 1, 2, 3, 4],
                "valid_to": None,
                "supersedes_assignment_id": None,
                "created_by": "demo.hr",
            },
        )

    employee_override = db.query(models.Employee).filter_by(
        emp_code=f"{prefix}-011"
    ).one()
    _upsert(
        db,
        models.HRShiftAssignment,
        {
            "scope_type": "employee",
            "employee_id": employee_override.id,
            "department": None,
            "valid_from": today - timedelta(days=30),
        },
        {
            "branch_id": None,
            "shift_type_id": shifts["NIGHT"].id,
            "weekdays": [0, 1, 2, 3, 4],
            "valid_to": None,
            "supersedes_assignment_id": None,
            "created_by": "demo.hr",
        },
    )
    return shifts, breaks


def _seed_calendar_and_roster(
    db: Session,
    today: date,
    tenant: dict[str, str],
) -> dict[str, models.HRShiftRosterEntry]:
    holiday = today + timedelta(days=10)
    working_day = today + timedelta(days=11)
    _upsert(
        db, models.HRCalendarDay, {"work_date": holiday},
        {"day_type": "holiday", "description": "Demo regional holiday"},
    )
    _upsert(
        db, models.HRCalendarDay, {"work_date": working_day},
        {"day_type": "working_day", "description": "Demo compensatory working day"},
    )
    generate_shift_roster(
        db,
        start_date=today,
        end_date=today + timedelta(days=ROSTER_DAYS - 1),
        created_by="demo.hr",
        all_employees=True,
    )
    rows = db.query(models.HRShiftRosterEntry).filter(
        models.HRShiftRosterEntry.work_date == today,
    ).all()
    return {row.employee_id: row for row in rows}


def _local_to_utc(work_date: date, hour: int, minute: int, timezone_name: str) -> datetime:
    local = datetime.combine(work_date, time(hour, minute)).replace(
        tzinfo=ZoneInfo(timezone_name)
    )
    return local.astimezone(timezone.utc)


def _append_event(
    db: Session,
    employee: models.Employee,
    work_date: date,
    event_type: str,
    when_utc: datetime,
    source_type: str,
    source_reference: str,
    actor: str,
    timezone_name: str,
    roster: models.HRShiftRosterEntry | None,
    break_rule_id: str | None = None,
    import_batch_id: str | None = None,
    supersedes_event_id: str | None = None,
):
    event, _created = append_attendance_event(
        db,
        employee_id=employee.id,
        work_date=work_date,
        event_type=event_type,
        occurred_at_utc=when_utc,
        timezone_name=timezone_name,
        source_type=source_type,
        source_reference=source_reference,
        recorded_by=actor,
        roster_entry_id=roster.id if roster else None,
        break_rule_id=break_rule_id,
        import_batch_id=import_batch_id,
        supersedes_event_id=supersedes_event_id,
    )
    return event




def _seed_onboarding_scenarios(
    db: Session,
    tenant: dict[str, str],
    today: date,
    branches: dict[str, models.HRBranch],
    employees: dict[str, models.Employee],
) -> None:
    """Seed four representative employee lifecycle cases with checklist evidence."""
    prefix = tenant["prefix"]
    managers = {
        "Production": employees[f"{prefix}-001"],
        "Fabrication": employees[f"{prefix}-005"],
        "Quality": employees[f"{prefix}-008"],
        "Stores": employees[f"{prefix}-010"],
    }
    scenarios = (
        {
            "code": f"{prefix}-ONB-001",
            "name": "Nisha Applicant",
            "joining_date": today + timedelta(days=7),
            "department": "Production",
            "designation": "CNC Trainee",
            "branch_key": "DEMO-HQ",
            "status": "in_progress",
            "submitted_by": None,
            "decided_by": None,
            "decision_reason": "",
            "items": (
                ("task", "Signed offer letter", True, "completed", "", ""),
                ("document", "Identity proof", True, "completed", "DEMO-ONB-ID-001", ""),
                ("document", "Bank account proof", True, "pending", "", ""),
                ("task", "Plant induction", False, "pending", "", ""),
            ),
        },
        {
            "code": f"{prefix}-ONB-002",
            "name": "Ira Applicant",
            "joining_date": today + timedelta(days=10),
            "department": "Quality",
            "designation": "Quality Associate",
            "branch_key": "DEMO-HQ",
            "status": "pending_approval",
            "submitted_by": "demo.hr",
            "decided_by": None,
            "decision_reason": "",
            "items": (
                ("task", "Signed offer letter", True, "completed", "", ""),
                ("document", "Identity proof", True, "completed", "DEMO-ONB-ID-002", ""),
                ("document", "Qualification certificate", True, "completed", "DEMO-ONB-QUAL-002", ""),
                ("task", "Laptop allocation", False, "pending", "", ""),
            ),
        },
        {
            "code": f"{prefix}-ONB-003",
            "name": "Arjun Applicant",
            "joining_date": today + timedelta(days=12),
            "department": "Fabrication",
            "designation": "Welder Trainee",
            "branch_key": "DEMO-PLANT",
            "status": "returned",
            "submitted_by": "demo.hr",
            "decided_by": "demo.admin",
            "decision_reason": "Please provide a valid bank-account evidence reference before approval.",
            "items": (
                ("task", "Signed offer letter", True, "completed", "", ""),
                ("document", "Identity proof", True, "completed", "DEMO-ONB-ID-003", ""),
                ("document", "Bank account proof", True, "pending", "", ""),
            ),
        },
        {
            "code": f"{prefix}-ONB-004",
            "name": "Rhea Applicant",
            "joining_date": today - timedelta(days=30),
            "department": "Stores",
            "designation": "Storekeeper",
            "branch_key": "DEMO-PLANT",
            "status": "completed",
            "submitted_by": "demo.hr",
            "decided_by": "demo.admin",
            "decision_reason": "Approved after checklist and placement review.",
            "items": (
                ("task", "Signed offer letter", True, "completed", "", ""),
                ("document", "Identity proof", True, "completed", "DEMO-ONB-ID-004", ""),
                ("document", "Qualification certificate", True, "completed", "DEMO-ONB-QUAL-004", ""),
                ("task", "Non-applicable induction module", False, "waived", "", "Prior certified induction accepted."),
            ),
        },
    )

    now = datetime.now(timezone.utc)
    for item in scenarios:
        employee = _upsert(
            db,
            models.Employee,
            {"emp_code": item["code"]},
            {
                "name": f"{item['name']} ({tenant['display_name']})",
                "employee_type": "shop_floor" if item["department"] in {"Production", "Fabrication", "Stores"} else "staff",
                "department": item["department"],
                "designation": item["designation"],
                "joining_date": item["joining_date"],
                "end_date": None,
                "active": True,
            },
        )
        manager = managers[item["department"]]
        submitted_at = now if item["submitted_by"] else None
        decided_at = now if item["decided_by"] else None
        completed_at = now if item["status"] == "completed" else None
        case = _upsert(
            db,
            models.HROnboardingCase,
            {"employee_id": employee.id},
            {
                "joining_date": item["joining_date"],
                "department": item["department"],
                "designation": item["designation"],
                "branch_id": branches[item["branch_key"]].id,
                "manager_employee_id": manager.id,
                "status": item["status"],
                "created_by": "demo.hr",
                "submitted_by": item["submitted_by"],
                "submitted_at": submitted_at,
                "decided_by": item["decided_by"],
                "decided_at": decided_at,
                "decision_reason": item["decision_reason"],
                "completed_at": completed_at,
                "cancelled_at": None,
                "cancellation_reason": "",
            },
        )
        for order, (category, title, required, status, evidence, waiver_reason) in enumerate(item["items"]):
            completed = status in {"completed", "waived"}
            _upsert(
                db,
                models.HROnboardingChecklistItem,
                {"onboarding_id": case.id, "category": category, "title": title},
                {
                    "description": f"Synthetic demo onboarding evidence for {item['name']}.",
                    "required": required,
                    "status": status,
                    "evidence_reference": evidence,
                    "waiver_reason": waiver_reason,
                    "completed_by": "demo.hr" if completed else None,
                    "completed_at": now if completed else None,
                    "sort_order": order,
                },
            )

        # Only the completed onboarding case receives its effective-dated org placement.
        if item["status"] == "completed":
            _upsert(
                db,
                models.EmployeeOrgAssignment,
                {"employee_id": employee.id, "valid_from": item["joining_date"]},
                {
                    "branch_id": branches[item["branch_key"]].id,
                    "manager_employee_id": manager.id,
                    "department": item["department"],
                    "valid_to": None,
                    "created_by": "demo.admin",
                },
            )
            _upsert(
                db,
                models.EmployeeSalaryProfile,
                {"employee_id": employee.id},
                {
                    "annual_salary": 468000,
                    "basic_pct": 50,
                    "hra_pct": 40,
                    "da_pct": 0,
                    "conveyance_monthly": 1600,
                    "medical_allowance_monthly": 1250,
                    "pf_pct": 12,
                    "professional_tax_monthly": 200,
                    "tds_monthly": 0,
                },
            )


def _seed_recent_report_history(
    db: Session,
    tenant: dict[str, str],
    today: date,
    employees: dict[str, models.Employee],
    shifts: dict[str, models.HRShiftType],
) -> None:
    """Create current-month synthetic daily summaries and payroll attendance rows."""
    month_start = date(today.year, today.month, 1)
    department_shift = {
        "Production": shifts["DAY"],
        "Fabrication": shifts["EVE"],
        "Quality": shifts["GEN"],
        "Stores": shifts["DAY"],
    }
    target_dates = [
        month_start + timedelta(days=offset)
        for offset in range((today - month_start).days)
        if (month_start + timedelta(days=offset)).weekday() < 5
    ]
    prefix = tenant["prefix"]
    for work_date in target_dates:
        for employee in employees.values():
            number = int(employee.emp_code.split("-")[-1])
            shift = shifts["NIGHT"] if number == 12 else department_shift[employee.department]
            local_start = datetime.combine(work_date, shift.start_time).replace(
                tzinfo=ZoneInfo(TIMEZONE)
            )
            local_end_date = work_date + timedelta(days=shift.end_day_offset)
            local_end = datetime.combine(local_end_date, shift.end_time).replace(
                tzinfo=ZoneInfo(TIMEZONE)
            )
            start_utc = local_start.astimezone(timezone.utc)
            end_utc = local_end.astimezone(timezone.utc)
            _append_event(
                db, employee, work_date, "punch_in", start_utc, "employee",
                f"{prefix}:{employee.emp_code}:{work_date.isoformat()}:history:IN",
                f"demo.emp{number:03d}", TIMEZONE, None,
            )
            _append_event(
                db, employee, work_date, "punch_out", end_utc, "employee",
                f"{prefix}:{employee.emp_code}:{work_date.isoformat()}:history:OUT",
                f"demo.emp{number:03d}", TIMEZONE, None,
            )
            org = db.query(models.EmployeeOrgAssignment).filter_by(
                employee_id=employee.id,
                valid_from=today - timedelta(days=180),
            ).one()
            _upsert(
                db,
                models.EmployeeAttendance,
                {"employee_id": employee.id, "work_date": work_date},
                {
                    "status": "present",
                    "branch_id": org.branch_id,
                    "timezone_name": TIMEZONE,
                    "punch_in": start_utc,
                    "punch_out": end_utc,
                    "overtime_minutes": 0,
                    "note": "Synthetic HR demo history; not a real employee record.",
                },
            )


def _seed_attendance_scenarios(
    db: Session,
    tenant: dict[str, str],
    today: date,
    employees: dict[str, models.Employee],
    users: dict[str, models.User],
    rosters: dict[str, models.HRShiftRosterEntry],
    shifts: dict[str, models.HRShiftType],
    breaks: dict[str, models.HRShiftBreakRule],
) -> None:
    prefix = tenant["prefix"]
    _seed_recent_report_history(db, tenant, today, employees, shifts)
    employee_by_number = {
        number: employees[f"{prefix}-{number:03d}"]
        for number in range(1, len(EMPLOYEE_ROWS) + 1)
    }
    batch_hash = hashlib.sha256(f"{tenant['code']}|{today}|attendance-import".encode()).hexdigest()
    batch = _upsert(
        db,
        models.HRAttendanceImportBatch,
        {"file_hash": batch_hash},
        {
            "branch_id": employee_by_number[2] and db.query(models.EmployeeOrgAssignment).filter_by(
                employee_id=employee_by_number[2].id
            ).one().branch_id,
            "import_timezone": TIMEZONE,
            "template_version": "attendance-events-v2",
            "file_name": f"{prefix.lower()}-attendance-demo.xlsx",
            "uploaded_by": "demo.hr",
            "status": "imported",
            "rows_total": 2,
            "rows_imported": 2,
            "rows_rejected": 0,
            "error_summary": "",
        },
    )

    # Regular employee attendance.
    emp1 = employee_by_number[1]
    roster1 = rosters.get(emp1.id)
    _append_event(db, emp1, today, "punch_in", _local_to_utc(today, 8, 0, TIMEZONE), "employee", f"{prefix}:E001:IN", "demo.emp001", TIMEZONE, roster1)
    _append_event(db, emp1, today, "punch_out", _local_to_utc(today, 17, 0, TIMEZONE), "employee", f"{prefix}:E001:OUT", "demo.emp001", TIMEZONE, roster1)

    # Two source systems disagree by more than the configured 10-minute margin.
    emp2 = employee_by_number[2]
    roster2 = rosters.get(emp2.id)
    _append_event(db, emp2, today, "punch_in", _local_to_utc(today, 8, 5, TIMEZONE), "manual_hr", f"{prefix}:E002:HR-IN", "demo.hr", TIMEZONE, roster2)
    _append_event(db, emp2, today, "punch_in", _local_to_utc(today, 8, 35, TIMEZONE), "excel_import", f"{prefix}:E002:IMPORT-IN", "demo.hr", TIMEZONE, roster2, import_batch_id=batch.id)
    _append_event(db, emp2, today, "punch_out", _local_to_utc(today, 17, 0, TIMEZONE), "manual_hr", f"{prefix}:E002:HR-OUT", "demo.hr", TIMEZONE, roster2)

    # An incomplete day and a submitted correction request.
    emp3 = employee_by_number[3]
    roster3 = rosters.get(emp3.id)
    missing_in = _append_event(
        db, emp3, today, "punch_in", _local_to_utc(today, 8, 10, TIMEZONE),
        "employee", f"{prefix}:E003:IN", "demo.emp003", TIMEZONE, roster3,
    )
    _upsert(
        db,
        models.HRAttendanceCorrectionRequest,
        {"employee_id": emp3.id, "work_date": today, "reason": "Demo request to add missing punch-out"},
        {
            "correction_kind": "add",
            "target_event_id": None,
            "proposed_event_type": "punch_out",
            "proposed_at_utc": _local_to_utc(today, 17, 5, TIMEZONE),
            "timezone_name": TIMEZONE,
            "break_rule_id": None,
            "evidence_reference": "DEMO-EVIDENCE-MISSING-PUNCH",
            "status": "submitted",
            "requested_by": "demo.emp003",
            "reviewer": None,
            "reviewed_at": None,
            "decision_reason": "",
            "applied_event_id": None,
        },
    )

    # Completed attendance with pre/post-shift work and an unpaid break; OT is calculated below.
    _seed_attendance_for_overtime(
        db, prefix, today, employee_by_number[4], rosters.get(employee_by_number[4].id),
        users, shifts, breaks, status="candidate",
    )

    # A complete day whose correction was returned for more information.
    emp5 = employee_by_number[5]
    roster5 = rosters.get(emp5.id)
    original5 = _append_event(db, emp5, today, "punch_in", _local_to_utc(today, 14, 0, TIMEZONE), "manual_hr", f"{prefix}:E005:IN", "demo.hr", TIMEZONE, roster5)
    _append_event(db, emp5, today, "punch_out", _local_to_utc(today, 22, 0, TIMEZONE), "manual_hr", f"{prefix}:E005:OUT", "demo.hr", TIMEZONE, roster5)
    _upsert(
        db,
        models.HRAttendanceCorrectionRequest,
        {"employee_id": emp5.id, "work_date": today, "reason": "Demo correction returned for evidence"},
        {
            "correction_kind": "replace",
            "target_event_id": original5.id,
            "proposed_event_type": "punch_in",
            "proposed_at_utc": _local_to_utc(today, 13, 50, TIMEZONE),
            "timezone_name": TIMEZONE,
            "break_rule_id": None,
            "evidence_reference": "",
            "status": "returned",
            "requested_by": "demo.emp005",
            "reviewer": "demo.hr",
            "reviewed_at": datetime.now(timezone.utc),
            "decision_reason": "Please provide supporting evidence for the proposed time.",
            "applied_event_id": None,
        },
    )

    # A real supersession chain backs the applied-correction example.
    emp6 = employee_by_number[6]
    roster6 = rosters.get(emp6.id)
    original6 = _append_event(db, emp6, today, "punch_in", _local_to_utc(today, 14, 10, TIMEZONE), "manual_hr", f"{prefix}:E006:IN-ORIGINAL", "demo.hr", TIMEZONE, roster6)
    _append_event(db, emp6, today, "punch_out", _local_to_utc(today, 22, 0, TIMEZONE), "manual_hr", f"{prefix}:E006:OUT", "demo.hr", TIMEZONE, roster6)
    replacement6 = _append_event(
        db, emp6, today, "punch_in", _local_to_utc(today, 14, 0, TIMEZONE), "manual_hr",
        f"{prefix}:E006:IN-CORRECTED", "demo.hr", TIMEZONE, roster6,
        supersedes_event_id=original6.id,
    )
    _upsert(
        db,
        models.HRAttendanceCorrectionRequest,
        {"employee_id": emp6.id, "work_date": today, "reason": "Demo correction successfully applied"},
        {
            "correction_kind": "replace",
            "target_event_id": original6.id,
            "proposed_event_type": "punch_in",
            "proposed_at_utc": _local_to_utc(today, 14, 0, TIMEZONE),
            "timezone_name": TIMEZONE,
            "break_rule_id": None,
            "evidence_reference": "DEMO-EVIDENCE-CORRECTION-APPLIED",
            "status": "applied",
            "requested_by": "demo.emp006",
            "reviewer": "demo.hr",
            "reviewed_at": datetime.now(timezone.utc),
            "decision_reason": "Approved and applied in the synthetic demo workflow.",
            "applied_event_id": replacement6.id,
        },
    )

    # Resolved anomaly example (both immutable sources remain inspectable).
    emp5_source = _append_event(
        db, emp5, today, "punch_in", _local_to_utc(today, 14, 25, TIMEZONE),
        "employee", f"{prefix}:E005:EMPLOYEE-IN", "demo.emp005", TIMEZONE, roster5,
    )
    resolved_anomaly = db.query(models.HRAttendanceAnomaly).filter_by(
        employee_id=emp5.id, work_date=today, status="open",
    ).order_by(models.HRAttendanceAnomaly.created_at.desc()).first()
    if resolved_anomaly is not None:
        resolved_anomaly.status = "resolved"
        resolved_anomaly.resolution_reason = "Synthetic demo: supervisor confirmed the manually recorded event."
        resolved_anomaly.resolution_result = {"selected_event_id": emp5_source.id}
        resolved_anomaly.resolved_by = "demo.hr"
        resolved_anomaly.resolved_at = datetime.now(timezone.utc)
        log_audit(db, "demo.hr", "RESOLVE", "hr_attendance_anomaly", resolved_anomaly.id)

    # Rejected correction example.
    emp8 = employee_by_number[8]
    roster8 = rosters.get(emp8.id)
    original8 = _append_event(db, emp8, today, "punch_in", _local_to_utc(today, 9, 0, TIMEZONE), "manual_hr", f"{prefix}:E008:IN", "demo.hr", TIMEZONE, roster8)
    _append_event(db, emp8, today, "punch_out", _local_to_utc(today, 13, 0, TIMEZONE), "manual_hr", f"{prefix}:E008:OUT", "demo.hr", TIMEZONE, roster8)
    _upsert(
        db,
        models.HRAttendanceCorrectionRequest,
        {"employee_id": emp8.id, "work_date": today, "reason": "Demo correction rejected"},
        {
            "correction_kind": "replace",
            "target_event_id": original8.id,
            "proposed_event_type": "punch_in",
            "proposed_at_utc": _local_to_utc(today, 8, 30, TIMEZONE),
            "timezone_name": TIMEZONE,
            "break_rule_id": None,
            "evidence_reference": "DEMO-EVIDENCE-REJECTED",
            "status": "rejected",
            "requested_by": "demo.emp008",
            "reviewer": "demo.hr",
            "reviewed_at": datetime.now(timezone.utc),
            "decision_reason": "Rejected in demo data: the requested change is unsupported.",
            "applied_event_id": None,
        },
    )

    # Additional completed attendance and one deliberately empty employee-day for dashboard states.
    emp10 = employee_by_number[10]
    roster10 = rosters.get(emp10.id)
    _append_event(db, emp10, today, "punch_in", _local_to_utc(today, 8, 0, TIMEZONE), "employee", f"{prefix}:E010:IN", "demo.emp010", TIMEZONE, roster10)
    _append_event(db, emp10, today, "punch_out", _local_to_utc(today, 17, 0, TIMEZONE), "employee", f"{prefix}:E010:OUT", "demo.emp010", TIMEZONE, roster10)
    imported_duplicate = _append_event(
        db, emp10, today, "punch_in", _local_to_utc(today, 8, 25, TIMEZONE),
        "excel_import", f"{prefix}:E010:IMPORTED-IN", "demo.hr", TIMEZONE, roster10,
        import_batch_id=batch.id,
    )
    false_positive_anomaly = db.query(models.HRAttendanceAnomaly).filter_by(
        employee_id=emp10.id, work_date=today, status="open",
    ).order_by(models.HRAttendanceAnomaly.created_at.desc()).first()
    if false_positive_anomaly is not None:
        false_positive_anomaly.status = "false_positive"
        false_positive_anomaly.resolution_reason = "Synthetic demo: the import row was a known duplicate, not a corrected clock-in."
        false_positive_anomaly.resolution_result = {"selected_event_id": imported_duplicate.id}
        false_positive_anomaly.resolved_by = "demo.hr"
        false_positive_anomaly.resolved_at = datetime.now(timezone.utc)
        log_audit(db, "demo.hr", "FALSE_POSITIVE", "hr_attendance_anomaly", false_positive_anomaly.id)

    # Overtime queue examples: pending Core approval, awaiting HR verification, and HR verified.
    _seed_attendance_for_overtime(
        db, prefix, today, employee_by_number[7], rosters.get(employee_by_number[7].id),
        users, shifts, breaks, status="submitted",
    )
    _seed_attendance_for_overtime(
        db, prefix, today, employee_by_number[9], rosters.get(employee_by_number[9].id),
        users, shifts, breaks, status="supervisor_approved",
    )
    _seed_attendance_for_overtime(
        db, prefix, today, employee_by_number[11], rosters.get(employee_by_number[11].id),
        users, shifts, breaks, status="approved",
    )

    attendance_statuses = {
        1: "present", 2: "present", 3: "present", 4: "present",
        5: "present", 6: "present", 7: "present", 8: "half_day",
        9: "present", 10: "present", 11: "present",
    }
    for index, employee in employee_by_number.items():
        start = _local_to_utc(today, 8, 0, TIMEZONE) if attendance_statuses[index] == "present" else None
        end = _local_to_utc(today, 17, 0, TIMEZONE) if attendance_statuses[index] == "present" and index not in {3} else None
        _upsert(
            db,
            models.EmployeeAttendance,
            {"employee_id": employee.id, "work_date": today},
            {
                "status": attendance_statuses[index],
                "branch_id": db.query(models.EmployeeOrgAssignment).filter_by(employee_id=employee.id).one().branch_id,
                "timezone_name": TIMEZONE,
                "punch_in": start,
                "punch_out": end,
                "overtime_minutes": 0,
                "note": "Synthetic HR demo attendance; not a real employee record.",
            },
        )


def _seed_attendance_for_overtime(
    db: Session,
    prefix: str,
    today: date,
    employee: models.Employee,
    roster: models.HRShiftRosterEntry | None,
    users: dict[str, models.User],
    shifts: dict[str, models.HRShiftType],
    breaks: dict[str, models.HRShiftBreakRule],
    status: str,
) -> None:
    assignment = db.query(models.HRShiftAssignment).filter(
        models.HRShiftAssignment.scope_type == "employee",
        models.HRShiftAssignment.employee_id == employee.id,
        models.HRShiftAssignment.valid_from <= today,
        (models.HRShiftAssignment.valid_to.is_(None) | (models.HRShiftAssignment.valid_to >= today)),
    ).first()
    if roster and roster.shift_type_id:
        shift = db.get(models.HRShiftType, roster.shift_type_id)
    elif assignment:
        shift = db.get(models.HRShiftType, assignment.shift_type_id)
    else:
        shift = shifts["DAY"]
    shift_code = next(
        (code for code, value in shifts.items() if value.id == shift.id),
        "DAY",
    )
    break_rule = breaks[shift_code]
    if roster and roster.status == "scheduled" and roster.scheduled_start_at_utc and roster.scheduled_end_at_utc:
        start_local = roster.scheduled_start_at_utc.astimezone(ZoneInfo(TIMEZONE))
        end_local = roster.scheduled_end_at_utc.astimezone(ZoneInfo(TIMEZONE))
        work_start = start_local - timedelta(minutes=30)
        work_end = end_local + timedelta(minutes=60)
    else:
        work_start = datetime.combine(today, time(8, 0), tzinfo=ZoneInfo(TIMEZONE))
        work_end = work_start + timedelta(hours=10, minutes=30)
    break_start = work_start + timedelta(hours=4)
    break_end = break_start + timedelta(minutes=30)

    events = (
        ("punch_in", work_start, None),
        ("break_start", break_start, break_rule.id),
        ("break_end", break_end, break_rule.id),
        ("punch_out", work_end, None),
    )
    for event_type, local_time, break_id in events:
        source_reference = (
            f"{prefix}:{employee.emp_code}:OT:{today.isoformat()}:{event_type}"
        )
        _append_event(
            db,
            employee,
            today,
            event_type,
            local_time.astimezone(timezone.utc),
            "employee",
            source_reference,
            f"demo.{employee.emp_code.split('-')[-1]}",
            TIMEZONE,
            roster,
            break_rule_id=break_id,
        )

    calculation = calculate_candidate(db, employee.id, today, "demo.hr")
    if calculation.get("state") != "candidate":
        raise RuntimeError(
            f"Could not build the expected overtime demo candidate for {employee.emp_code}: "
            f"{calculation.get('state')} / {calculation.get('reason', calculation.get('exception_codes', ''))}"
        )

    candidate = db.query(models.HROvertimeCandidate).filter_by(
        employee_id=employee.id,
        work_date=today,
        input_fingerprint=calculation["input_fingerprint"],
    ).one_or_none()
    if candidate is None:
        snapshot = {
            key: value for key, value in calculation.items()
            if key not in {"employee_id", "work_date", "calculated_by"}
        }
        candidate = models.HROvertimeCandidate(
            employee_id=employee.id,
            work_date=today,
            revision=1,
            status="candidate",
            day_type=calculation["day_type"],
            policy_id=calculation["policy_id"],
            policy_version=calculation["policy_version"],
            raw_candidate_minutes=calculation["raw_candidate_minutes"],
            rounded_candidate_minutes=calculation["rounded_candidate_minutes"],
            calculation_snapshot=snapshot,
            input_fingerprint=calculation["input_fingerprint"],
            source_event_ids=calculation["source_event_ids"],
            summary_id=calculation["summary_id"],
            summary_revision=calculation["summary_revision"],
            roster_entry_id=calculation["roster_entry_id"],
        )
        db.add(candidate)
        db.flush()

    hod_username = DEPARTMENT_HODS.get(employee.department)
    if not hod_username:
        raise RuntimeError(f"No demo HOD mapping exists for department {employee.department!r}")
    department = db.query(Department).filter_by(hod_username=hod_username).one()
    employee_number = int(employee.emp_code.split("-")[-1])

    if status in {"submitted", "supervisor_approved", "approved"}:
        approval_status = "Pending" if status == "submitted" else "Approved"
        approval_ref = f"OT-{employee.emp_code}-{today.isoformat()}"
        approval = db.query(ApprovalRequest).filter_by(reference_no=approval_ref).one_or_none()
        if approval is None:
            approval = ApprovalRequest(
                department_id=department.id,
                request_type="Overtime",
                reference_id=candidate.id,
                reference_no=approval_ref,
                title=f"Overtime review — {employee.name}",
                amount=0,
                requested_by=f"demo.emp{employee_number:03d}",
                status=approval_status,
                remarks="Synthetic overtime approval scenario.",
                decided_by=hod_username if approval_status == "Approved" else "",
                decided_at=datetime.now(timezone.utc) if approval_status == "Approved" else None,
            )
            db.add(approval)
            db.flush()
        candidate.approval_request_id = approval.id
        candidate.requested_by = f"demo.emp{employee_number:03d}"
        candidate.submitted_at = candidate.submitted_at or datetime.now(timezone.utc)
        candidate.supervisor_username = hod_username
        if status in {"supervisor_approved", "approved"}:
            candidate.status = "supervisor_approved" if status == "supervisor_approved" else "approved"
            candidate.supervisor_decision = "approve"
            candidate.supervisor_reason = "Approved by the synthetic demo HOD."
            candidate.supervisor_at = approval.decided_at or datetime.now(timezone.utc)
        else:
            candidate.status = "submitted"
        if status == "approved":
            candidate.hr_verifier = "demo.hr"
            candidate.hr_decision = "verify"
            candidate.hr_reason = "Verified in the synthetic demo workflow."
            candidate.hr_verified_at = datetime.now(timezone.utc)
            ratio = float((calculation.get("compensation_snapshot") or {}).get("credit_minutes_per_source_minute") or 1)
            _upsert(
                db,
                models.HRCompLeaveCredit,
                {"source_candidate_id": candidate.id, "entry_type": "earned"},
                {
                    "employee_id": employee.id,
                    "source_minutes": candidate.rounded_candidate_minutes,
                    "credit_minutes": candidate.rounded_candidate_minutes * ratio,
                    "conversion_ratio_snapshot": ratio,
                    "policy_id": candidate.policy_id,
                    "policy_snapshot": calculation.get("compensation_snapshot") or {},
                    "reason": "Synthetic demo compensatory-leave credit after HR verification.",
                    "created_by": "demo.hr",
                },
            )
    else:
        candidate.status = "candidate"


def _seed_overtime_policy(db: Session, today: date) -> None:
    _upsert(
        db,
        models.HROvertimePolicyVersion,
        {"version_code": "DEMO-OT-2026-01"},
        {
            "effective_from": today - timedelta(days=180),
            "effective_to": None,
            "status": "published",
            "scope": {},
            "configuration": {
                "workday_mode": "beyond_scheduled_net",
                "weekly_off_mode": "actual_work",
                "holiday_mode": "actual_work",
                "eligibility": {
                    "pre_shift": True,
                    "post_shift": True,
                    "require_complete_attendance": True,
                    "minimum_minutes": 30,
                    "maximum_minutes_per_day": 240,
                },
                "rounding": {"method": "nearest", "increment_minutes": 15},
                "compensation": {
                    "method": "both",
                    "credit_minutes_per_source_minute": 1.0,
                },
            },
            "created_by": "demo.hr",
            "published_by": "demo.admin",
            "published_at": datetime.now(timezone.utc),
        },
    )


def _seed_leave_data(
    db: Session, today: date, employees: dict[str, models.Employee]
) -> None:
    leave_types = {
        "CL": _upsert(
            db, models.HRLeaveType, {"code": "DEMO-CL"},
            {
                "name": "Demo Casual Leave", "is_paid": True,
                "annual_entitlement": 12, "accrual_method": "monthly",
                "accrual_effective_from": today - timedelta(days=180),
                "carry_forward_limit": 3, "count_week_offs": False,
                "count_holidays": False, "allow_half_day": True, "active": True,
            },
        ),
        "SL": _upsert(
            db, models.HRLeaveType, {"code": "DEMO-SL"},
            {
                "name": "Demo Sick Leave", "is_paid": True,
                "annual_entitlement": 6, "accrual_method": "monthly",
                "accrual_effective_from": today - timedelta(days=180),
                "carry_forward_limit": 0, "count_week_offs": False,
                "count_holidays": False, "allow_half_day": True, "active": True,
            },
        ),
        "UL": _upsert(
            db, models.HRLeaveType, {"code": "DEMO-UL"},
            {
                "name": "Demo Unpaid Leave", "is_paid": False,
                "annual_entitlement": 0, "accrual_method": "annual_upfront",
                "accrual_effective_from": today - timedelta(days=180),
                "carry_forward_limit": 0, "count_week_offs": False,
                "count_holidays": False, "allow_half_day": True, "active": True,
            },
        ),
    }
    for index, employee in enumerate(employees.values(), 1):
        for code, leave_type in leave_types.items():
            _upsert(
                db,
                models.HRLeaveBalance,
                {"employee_id": employee.id, "leave_type_id": leave_type.id, "year": today.year},
                {
                    "opening_balance": 5 if code == "CL" else 2 if code == "SL" else 0,
                    "accrued": 1.0 if code in {"CL", "SL"} else 0,
                    "adjusted": 0,
                    "used": 0.5 if code == "CL" and index % 3 == 0 else 0,
                    "updated_by": "demo.hr",
                },
            )

    requests = (
        (2, "CL", 5, 5, "pending", "Personal appointment", "demo.emp001", ""),
        (6, "SL", 7, 7, "approved", "Medical appointment", "demo.emp005", "Approved for demo."),
        (9, "CL", 9, 10, "rejected", "Family function", "demo.emp008", "Rejected in demo to demonstrate decision history."),
    )
    for employee_number, leave_code, start_offset, end_offset, status, reason, approver, note in requests:
        employee = list(employees.values())[employee_number - 1]
        leave_type = leave_types[leave_code]
        _upsert(
            db,
            models.HRLeaveRequest,
            {
                "employee_id": employee.id,
                "start_date": today + timedelta(days=start_offset),
                "end_date": today + timedelta(days=end_offset),
                "reason": f"DEMO: {reason}",
            },
            {
                "leave_type_id": leave_type.id,
                "total_days": float(end_offset - start_offset + 1),
                "half_day": False,
                "status": status,
                "requested_by": f"demo.emp{employee_number:03d}",
                "approver_username": approver,
                "decided_by": approver if status != "pending" else "",
                "decision_note": note,
                "decided_at": datetime.now(timezone.utc) if status != "pending" else None,
            },
        )


def _ensure_tenant(tenant: dict[str, str]) -> TenantCompany:
    control = get_control_session_factory()()
    try:
        company = control.query(TenantCompany).filter_by(code=tenant["code"]).one_or_none()
        if company is not None:
            if company.name != tenant["name"] or company.database_secret_ref != tenant["secret_ref"]:
                raise DemoSeedSafetyError(
                    f"Control-plane tenant {tenant['code']} already exists with a different name or database secret reference."
                )
            if not company.active or company.provisioning_status != "ready":
                raise DemoSeedSafetyError(
                    f"Tenant {tenant['code']} exists but is not active/ready; resolve provisioning separately."
                )
            return company
    finally:
        control.close()

    register_company(
        tenant["code"],
        tenant["name"],
        tenant["secret_ref"],
        initialize_schema=True,
    )
    control = get_control_session_factory()()
    try:
        company = control.query(TenantCompany).filter_by(code=tenant["code"]).one()
        return company
    finally:
        control.close()


def _database_fingerprint(database_url: str) -> str:
    """Identify the physical database target without relying on credentials or URL options."""
    url = make_url(database_url)
    backend = url.get_backend_name().lower()
    host = (url.host or "").strip().lower()
    port = url.port or (5432 if backend == "postgresql" else "")
    database = url.database or ""
    return f"{backend}|{host}|{port}|{database}"


def _seed_one_tenant(tenant: dict[str, str], database_url: str) -> dict[str, Any]:
    engine = create_engine(database_url, pool_pre_ping=True)
    try:
        if not inspect(engine).has_table("employees"):
            raise DemoSeedSafetyError(
                f"Tenant schema for {tenant['code']} is not initialized; provision it before seeding."
            )
        factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
        with factory.begin() as db:
            summary = seed_tenant_data(db, tenant)
        return summary
    finally:
        engine.dispose()


def seed_tenant_data(
    db: Session,
    tenant: dict[str, str],
    today: date | None = None,
) -> dict[str, Any]:
    """Seed one already-provisioned, isolated tenant; safe to call repeatedly."""
    today = today or datetime.now(ZoneInfo(TIMEZONE)).date()
    _assert_demo_target(db, tenant)

    # Freeze the synthetic scenario date on the tenant-local policy record.
    # A later-day rerun therefore reuses the original as-of date instead of
    # creating overlapping effective assignments or shifting demo scenarios.
    seeded_policy = db.query(models.HRWorkforcePolicyVersion).filter_by(
        version_code="DEMO-WORKFORCE-2026-01"
    ).one_or_none()
    if seeded_policy is not None:
        seeded_date = (seeded_policy.configuration or {}).get("demo_seed_as_of_date")
        if not seeded_date:
            raise DemoSeedSafetyError(
                "Existing demo workforce policy has no seed-date marker. Use a fresh disposable tenant database."
            )
        try:
            today = date.fromisoformat(seeded_date)
        except (TypeError, ValueError) as exc:
            raise DemoSeedSafetyError(
                "Existing demo workforce policy has an invalid seed-date marker. Use a fresh disposable tenant database."
            ) from exc

    employees, users, branches = _seed_accounts_and_employees(db, tenant, today)
    _seed_onboarding_scenarios(db, tenant, today, branches, employees)
    _seed_payroll_basics(db, today, employees, tenant)
    _seed_workforce_policy(db, today)
    shifts, breaks = _seed_shift_catalog(db, tenant, today)
    rosters = _seed_calendar_and_roster(db, today, tenant)
    _seed_overtime_policy(db, today)
    _seed_leave_data(db, today, employees)
    _seed_attendance_scenarios(db, tenant, today, employees, users, rosters, shifts, breaks)

    db.flush()
    return {
        "tenant_code": tenant["code"],
        "employees": db.query(models.Employee).count(),
        "users": db.query(models.User).count(),
        "branches": db.query(models.HRBranch).count(),
        "shift_types": db.query(models.HRShiftType).count(),
        "roster_entries": db.query(models.HRShiftRosterEntry).count(),
        "attendance_events": db.query(models.HRAttendanceEvent).count(),
        "attendance_anomalies": db.query(models.HRAttendanceAnomaly).count(),
        "correction_requests": db.query(models.HRAttendanceCorrectionRequest).count(),
        "overtime_candidates": db.query(models.HROvertimeCandidate).count(),
        "leave_requests": db.query(models.HRLeaveRequest).count(),
    }


def run(apply: bool = False) -> None:
    settings = get_settings()
    if settings.environment.strip().lower() in {"production", "prod"}:
        raise DemoSeedSafetyError("HR demo seeding is disabled in production.")
    if not apply:
        print("DRY RUN — no control-plane or tenant database was opened.")
        print("Configured demo tenants:")
        for tenant in TENANTS:
            print(f"  {tenant['code']}: {tenant['name']}")
            print(f"    secret reference: {tenant['secret_ref']}")
            print(f"    environment secret: TENANT_DB_URL_{tenant['secret_ref']}")
        print("Set two different database URLs and CONTROL_DATABASE_URL, then rerun with --apply.")
        return

    resolved_urls = {
        tenant["code"]: resolve_tenant_database_url(tenant["secret_ref"])
        for tenant in TENANTS
    }
    fingerprints = {_database_fingerprint(url) for url in resolved_urls.values()}
    if len(fingerprints) != len(TENANTS):
        raise DemoSeedSafetyError(
            "The two HR demo tenant secret references resolve to the same database. "
            "Use two independent tenant databases."
        )

    if not settings.control_database_url:
        raise DemoSeedSafetyError("CONTROL_DATABASE_URL is required to provision the two demo tenants.")

    results = []
    for tenant in TENANTS:
        _ensure_tenant(tenant)
        results.append(_seed_one_tenant(tenant, resolved_urls[tenant["code"]]))

    print("Nexora HR demo data seeded successfully.")
    for result in results:
        print(
            f"{result['tenant_code']}: {result['employees']} employees, "
            f"{result['users']} logins, {result['branches']} branches, "
            f"{result['shift_types']} shifts, {result['roster_entries']} roster rows, "
            f"{result['attendance_events']} events, {result['attendance_anomalies']} anomalies, "
            f"{result['correction_requests']} corrections, "
            f"{result['overtime_candidates']} overtime candidates, "
            f"{result['leave_requests']} leave requests."
        )
    print(f"Demo password for all demo accounts: {DEMO_PASSWORD}")
    print("Use the tenant selector/company code to switch between the two demo tenants.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed two isolated Nexora HR demo tenants.")
    parser.add_argument("--apply", action="store_true", help="Provision and seed both demo tenant databases.")
    parser.add_argument("--dry-run", action="store_true", help="Show configuration without opening databases.")
    args = parser.parse_args()
    run(apply=args.apply)
