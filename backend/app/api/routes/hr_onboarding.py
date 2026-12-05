"""HR onboarding case, checklist, approval and organisation-placement APIs."""
from __future__ import annotations

from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from app import models
from app.api.deps import employee_scope_ids, require_permission
from app.db.session import get_db
from app.modules.core.audit import log_audit
from app.modules.hr.onboarding_models import HROnboardingCase, HROnboardingChecklistItem
from app.modules.hr.onboarding_schemas import (
    OnboardingCaseOut,
    OnboardingChecklistItemCreate,
    OnboardingChecklistItemOut,
    OnboardingChecklistItemUpdate,
    OnboardingCreate,
    OnboardingReasonIn,
)

router = APIRouter(prefix="/hr/onboarding", tags=["hr", "onboarding"])
branches_router = APIRouter(prefix="/hr/branches", tags=["hr", "branches"])
read_access = Depends(require_permission("hr", "employee_onboarding", "read", "tenant"))
create_access = Depends(require_permission("hr", "employee_onboarding", "create", "tenant"))
update_access = Depends(require_permission("hr", "employee_onboarding", "update", "tenant"))
submit_access = Depends(require_permission("hr", "employee_onboarding", "submit", "tenant"))
approve_access = Depends(require_permission("hr", "employee_onboarding", "approve", "tenant"))
return_access = Depends(require_permission("hr", "employee_onboarding", "return", "tenant"))
cancel_access = Depends(require_permission("hr", "employee_onboarding", "cancel", "tenant"))
branch_read_access = Depends(require_permission("hr", "branches", "read", "tenant"))


def _employee_ids(
    db: Session, user: models.User, action: str, as_of_date: date,
) -> set[str] | None:
    values = employee_scope_ids(
        db, user, "hr", "employees", action, as_of_date=as_of_date,
    )
    return None if values is None else set(values)


def _scope_context(db: Session, user: models.User, action: str, as_of_date: date) -> dict:
    """Resolve the actor's current employee scope for existing and proposed placements."""
    allowed = _employee_ids(db, user, action, as_of_date)
    grants = db.query(models.RolePermissionGrant).filter_by(
        role=user.role.value, module="hr", feature="employees", action=action,
    ).all()
    scopes = {grant.data_scope for grant in grants if grant.allowed}
    link = db.query(models.EmployeeUserLink).filter_by(user_id=user.id).first()
    actor = db.get(models.Employee, link.employee_id) if link else None
    actor_assignment = None
    if actor is not None:
        rows = db.query(models.EmployeeOrgAssignment).filter(
            models.EmployeeOrgAssignment.employee_id == actor.id,
            models.EmployeeOrgAssignment.valid_from <= as_of_date,
            or_(
                models.EmployeeOrgAssignment.valid_to.is_(None),
                models.EmployeeOrgAssignment.valid_to >= as_of_date,
            ),
        ).all()
        if len(rows) == 1:
            actor_assignment = rows[0]
    return {
        "allowed": allowed,
        "scopes": scopes,
        "actor_id": actor.id if actor else None,
        "actor_department": (
            actor_assignment.department if actor_assignment and actor_assignment.department
            else actor.department if actor else ""
        ),
        "actor_branch_id": actor_assignment.branch_id if actor_assignment else None,
    }


def _assert_employee_scope(
    db: Session,
    user: models.User,
    employee_id: str,
    action: str,
    as_of_date: date,
    *,
    department: str | None = None,
    branch_id: str | None = None,
    manager_employee_id: str | None = None,
) -> None:
    scope = _scope_context(db, user, action, as_of_date)
    allowed = scope["allowed"]
    if allowed is None:
        return
    scopes = scope["scopes"]
    if "self" in scopes and employee_id == scope["actor_id"]:
        return
    if (
        "department" in scopes
        and department
        and scope["actor_department"]
        and department.strip().casefold() == scope["actor_department"].strip().casefold()
    ):
        return
    if (
        "branch" in scopes
        and branch_id
        and scope["actor_branch_id"]
        and branch_id == scope["actor_branch_id"]
    ):
        return
    if (
        "team" in scopes
        and manager_employee_id
        and (manager_employee_id == scope["actor_id"] or manager_employee_id in allowed)
    ):
        return
    raise HTTPException(403, "Employee is outside your configured access scope for the onboarding effective date")


def _onboarding_scope_predicates(db: Session, user: models.User, as_of_date: date):
    scope = _scope_context(db, user, "read", as_of_date)
    if scope["allowed"] is None:
        return None
    predicates = []
    if "self" in scope["scopes"] and scope["actor_id"]:
        predicates.append(HROnboardingCase.employee_id == scope["actor_id"])
    if "department" in scope["scopes"] and scope["actor_department"]:
        predicates.append(HROnboardingCase.department.ilike(scope["actor_department"]))
    if "branch" in scope["scopes"] and scope["actor_branch_id"]:
        predicates.append(HROnboardingCase.branch_id == scope["actor_branch_id"])
    if "team" in scope["scopes"] and scope["actor_id"]:
        team_ids = set(scope["allowed"] or []) | {scope["actor_id"]}
        predicates.append(HROnboardingCase.manager_employee_id.in_(team_ids))
    return predicates


def _get_case(db: Session, case_id: str) -> HROnboardingCase:
    row = db.get(HROnboardingCase, case_id)
    if row is None:
        raise HTTPException(404, "Onboarding case not found")
    return row


def _get_item(db: Session, case_id: str, item_id: str) -> HROnboardingChecklistItem:
    row = db.query(HROnboardingChecklistItem).filter_by(
        id=item_id, onboarding_id=case_id,
    ).first()
    if row is None:
        raise HTTPException(404, "Onboarding checklist item not found")
    return row


def _assert_existing_employee_scope(
    db: Session, user: models.User, employee_id: str, action: str, as_of_date: date,
) -> None:
    """Authorize looking up an existing employee against their current organization scope."""
    allowed = _employee_ids(db, user, action, as_of_date)
    if allowed is not None and employee_id not in allowed:
        raise HTTPException(403, "Employee is outside your configured access scope")


def _assert_case_scope(
    db: Session, user: models.User, row: HROnboardingCase, action: str,
) -> None:
    _assert_employee_scope(
        db, user, row.employee_id, action, row.joining_date,
        department=row.department, branch_id=row.branch_id,
        manager_employee_id=row.manager_employee_id,
    )


def _case_out(db: Session, row: HROnboardingCase, *, include_items: bool = True) -> dict:
    employee = db.get(models.Employee, row.employee_id)
    if employee is None:
        raise HTTPException(409, "Onboarding employee reference is unavailable")
    items = db.query(HROnboardingChecklistItem).filter_by(
        onboarding_id=row.id,
    ).order_by(HROnboardingChecklistItem.sort_order, HROnboardingChecklistItem.created_at, HROnboardingChecklistItem.id).all() if include_items else []
    return {
        "id": row.id,
        "employee_id": row.employee_id,
        "employee_code": employee.emp_code,
        "employee_name": employee.name,
        "joining_date": row.joining_date,
        "department": row.department,
        "designation": row.designation,
        "branch_id": row.branch_id,
        "manager_employee_id": row.manager_employee_id,
        "status": row.status,
        "created_by": row.created_by,
        "submitted_by": row.submitted_by,
        "submitted_at": row.submitted_at,
        "decided_by": row.decided_by,
        "decided_at": row.decided_at,
        "decision_reason": row.decision_reason,
        "completed_at": row.completed_at,
        "cancelled_at": row.cancelled_at,
        "cancellation_reason": row.cancellation_reason,
        "created_at": row.created_at,
        "updated_at": row.updated_at,
        "checklist_items": [
            {
                "id": item.id,
                "onboarding_id": item.onboarding_id,
                "category": item.category,
                "title": item.title,
                "description": item.description,
                "required": item.required,
                "status": item.status,
                "evidence_reference": item.evidence_reference,
                "waiver_reason": item.waiver_reason,
                "completed_by": item.completed_by,
                "completed_at": item.completed_at,
                "sort_order": item.sort_order,
                "created_at": item.created_at,
                "updated_at": item.updated_at,
            }
            for item in items
        ],
    }


def _assert_editable(row: HROnboardingCase) -> None:
    if row.status not in {"in_progress", "returned"}:
        raise HTTPException(409, "Onboarding checklist can only be changed while in progress or returned")


def _validate_placement(
    db: Session, row: HROnboardingCase,
) -> tuple[models.Employee, models.HRBranch | None, models.Employee | None]:
    employee = db.get(models.Employee, row.employee_id)
    if employee is None or not employee.active:
        raise HTTPException(409, "Onboarding employee must remain active until approval")
    branch = None
    if row.branch_id:
        branch = db.get(models.HRBranch, row.branch_id)
        if branch is None or not branch.active:
            raise HTTPException(409, "The proposed onboarding branch does not exist or is inactive")
    manager = None
    if row.manager_employee_id:
        if row.manager_employee_id == row.employee_id:
            raise HTTPException(422, "An employee cannot be their own reporting manager")
        manager = db.get(models.Employee, row.manager_employee_id)
        if manager is None or not manager.active:
            raise HTTPException(409, "The proposed reporting manager does not exist or is inactive")
    overlap = db.query(models.EmployeeOrgAssignment).filter(
        models.EmployeeOrgAssignment.employee_id == row.employee_id,
        or_(
            models.EmployeeOrgAssignment.valid_to.is_(None),
            models.EmployeeOrgAssignment.valid_to >= row.joining_date,
        ),
    ).first()
    if overlap is not None:
        raise HTTPException(409, "Employee already has an organisation assignment overlapping the onboarding start date")
    return employee, branch, manager


@router.get("", response_model=list[OnboardingCaseOut])
def list_onboarding(
    status_filter: str | None = Query(default=None, pattern="^(in_progress|pending_approval|returned|completed|cancelled)$"),
    employee_id: str | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0, le=1000000),
    db: Session = Depends(get_db),
    user: models.User = read_access,
):
    if from_date and to_date and to_date < from_date:
        raise HTTPException(422, "Onboarding date range is invalid")
    predicates = _onboarding_scope_predicates(db, user, date.today())
    query = db.query(HROnboardingCase)
    if predicates is not None:
        if not predicates:
            return []
        query = query.filter(or_(*predicates))
    if employee_id:
        query = query.filter(HROnboardingCase.employee_id == employee_id)
    if status_filter:
        query = query.filter(HROnboardingCase.status == status_filter)
    if from_date:
        query = query.filter(HROnboardingCase.joining_date >= from_date)
    if to_date:
        query = query.filter(HROnboardingCase.joining_date <= to_date)
    rows = query.order_by(
        HROnboardingCase.joining_date.desc(),
        HROnboardingCase.created_at.desc(),
        HROnboardingCase.id.desc(),
    ).offset(offset).limit(limit).all()
    return [_case_out(db, row) for row in rows]


@router.post("", response_model=OnboardingCaseOut, status_code=201)
def create_onboarding(
    payload: OnboardingCreate,
    db: Session = Depends(get_db),
    user: models.User = create_access,
):
    employee = db.get(models.Employee, payload.employee_id)
    if employee is None:
        raise HTTPException(404, "Employee not found")
    if not employee.active or employee.joining_date is None:
        raise HTTPException(409, "Onboarding requires an active employee with a joining date")
    _assert_employee_scope(
        db, user, employee.id, "update", employee.joining_date,
        department=payload.department, branch_id=payload.branch_id,
        manager_employee_id=payload.manager_employee_id,
    )
    if db.query(HROnboardingCase.id).filter_by(employee_id=employee.id).first():
        raise HTTPException(409, "An onboarding case already exists for this employee")
    department = payload.department.strip()
    if not department:
        raise HTTPException(422, "Department is required")
    if payload.branch_id:
        branch = db.get(models.HRBranch, payload.branch_id)
        if branch is None or not branch.active:
            raise HTTPException(422, "Select an active branch")
    if payload.manager_employee_id:
        if payload.manager_employee_id == employee.id:
            raise HTTPException(422, "An employee cannot be their own reporting manager")
        manager = db.get(models.Employee, payload.manager_employee_id)
        if manager is None or not manager.active:
            raise HTTPException(422, "Select an active reporting manager")
        _assert_existing_employee_scope(db, user, manager.id, "read", employee.joining_date)
    overlap = db.query(models.EmployeeOrgAssignment).filter(
        models.EmployeeOrgAssignment.employee_id == employee.id,
        or_(
            models.EmployeeOrgAssignment.valid_to.is_(None),
            models.EmployeeOrgAssignment.valid_to >= employee.joining_date,
        ),
    ).first()
    if overlap is not None:
        raise HTTPException(409, "Employee already has an organisation assignment overlapping the onboarding start date")
    row = HROnboardingCase(
        employee_id=employee.id,
        joining_date=employee.joining_date,
        department=department,
        designation=payload.designation.strip() or employee.designation,
        branch_id=payload.branch_id,
        manager_employee_id=payload.manager_employee_id,
        status="in_progress",
        created_by=user.username,
    )
    db.add(row)
    db.flush()
    for item in payload.checklist_items:
        db.add(HROnboardingChecklistItem(
            onboarding_id=row.id,
            category=item.category,
            title=item.title.strip(),
            description=item.description.strip(),
            required=item.required,
            sort_order=item.sort_order,
        ))
    log_audit(
        db, user.username, "CREATE", "hr_onboarding",
        f"case={row.id}; employee={employee.emp_code}; joining_date={row.joining_date}; department={department}",
    )
    db.commit()
    db.refresh(row)
    return _case_out(db, row)


@router.get("/{case_id}", response_model=OnboardingCaseOut)
def get_onboarding(
    case_id: str,
    db: Session = Depends(get_db),
    user: models.User = read_access,
):
    row = _get_case(db, case_id)
    _assert_case_scope(db, user, row, "read")
    return _case_out(db, row)


@router.post("/{case_id}/checklist", response_model=OnboardingCaseOut)
def add_checklist_item(
    case_id: str,
    payload: OnboardingChecklistItemCreate,
    db: Session = Depends(get_db),
    user: models.User = update_access,
):
    row = _get_case(db, case_id)
    _assert_case_scope(db, user, row, "update")
    _assert_editable(row)
    item = HROnboardingChecklistItem(
        onboarding_id=row.id,
        category=payload.category,
        title=payload.title.strip(),
        description=payload.description.strip(),
        required=payload.required,
        sort_order=payload.sort_order,
    )
    db.add(item)
    log_audit(
        db, user.username, "CREATE", "hr_onboarding_checklist",
        f"case={row.id}; item={item.title}; category={item.category}; required={item.required}",
    )
    db.commit()
    db.refresh(row)
    return _case_out(db, row)


@router.patch("/{case_id}/checklist/{item_id}", response_model=OnboardingChecklistItemOut)
def update_checklist_item(
    case_id: str,
    item_id: str,
    payload: OnboardingChecklistItemUpdate,
    db: Session = Depends(get_db),
    user: models.User = update_access,
):
    row = _get_case(db, case_id)
    _assert_case_scope(db, user, row, "update")
    _assert_editable(row)
    item = _get_item(db, row.id, item_id)
    if payload.status == "waived" and not payload.waiver_reason:
        raise HTTPException(422, "A waiver reason is required")
    if payload.status == "completed" and item.category == "document" and not payload.evidence_reference:
        raise HTTPException(422, "A completed document checklist item requires an evidence reference")
    if payload.status != "waived" and payload.waiver_reason:
        raise HTTPException(422, "Waiver reason is only valid when the item is waived")
    item.status = payload.status
    item.evidence_reference = payload.evidence_reference
    item.waiver_reason = payload.waiver_reason
    if payload.status == "completed":
        item.completed_by = user.username
        item.completed_at = datetime.now(timezone.utc)
    elif payload.status == "waived":
        item.completed_by = user.username
        item.completed_at = datetime.now(timezone.utc)
    else:
        item.completed_by = None
        item.completed_at = None
    log_audit(
        db, user.username, "UPDATE", "hr_onboarding_checklist",
        f"case={row.id}; item={item.id}; status={item.status}; evidence_reference={bool(item.evidence_reference)}; waiver_reason={item.waiver_reason}",
    )
    db.commit()
    db.refresh(item)
    return {
        "id": item.id, "onboarding_id": item.onboarding_id,
        "category": item.category, "title": item.title, "description": item.description,
        "required": item.required, "status": item.status,
        "evidence_reference": item.evidence_reference, "waiver_reason": item.waiver_reason,
        "completed_by": item.completed_by, "completed_at": item.completed_at,
        "sort_order": item.sort_order, "created_at": item.created_at, "updated_at": item.updated_at,
    }


@router.post("/{case_id}/submit", response_model=OnboardingCaseOut)
def submit_onboarding(
    case_id: str,
    db: Session = Depends(get_db),
    user: models.User = submit_access,
):
    row = _get_case(db, case_id)
    _assert_case_scope(db, user, row, "update")
    if row.status not in {"in_progress", "returned"}:
        raise HTTPException(409, "Only an in-progress or returned onboarding case can be submitted")
    items = db.query(HROnboardingChecklistItem).filter_by(onboarding_id=row.id).all()
    missing = [
        item.title for item in items
        if item.required and (
            item.status == "pending"
            or (item.category == "document" and item.status == "completed" and not item.evidence_reference.strip())
        )
    ]
    if missing:
        raise HTTPException(409, "Required onboarding checklist items are incomplete: " + ", ".join(missing[:10]))
    now = datetime.now(timezone.utc)
    row.status = "pending_approval"
    row.submitted_by = user.username
    row.submitted_at = now
    row.decided_by = None
    row.decided_at = None
    row.decision_reason = ""
    log_audit(db, user.username, "SUBMIT", "hr_onboarding", f"case={row.id}; employee={row.employee_id}")
    db.commit()
    db.refresh(row)
    return _case_out(db, row)


@router.post("/{case_id}/approve", response_model=OnboardingCaseOut)
def approve_onboarding(
    case_id: str,
    db: Session = Depends(get_db),
    user: models.User = approve_access,
):
    row = _get_case(db, case_id)
    _assert_case_scope(db, user, row, "update")
    if row.status != "pending_approval":
        raise HTTPException(409, "Only a pending onboarding case can be approved")
    if row.submitted_by == user.username:
        raise HTTPException(403, "The onboarding requester cannot approve their own submission")
    employee, _branch, _manager = _validate_placement(db, row)
    department_record = None
    if row.branch_id:
        department_record = db.query(models.OrganizationDepartment).filter(
            models.OrganizationDepartment.branch_id == row.branch_id,
            models.OrganizationDepartment.name.ilike(row.department),
            models.OrganizationDepartment.active.is_(True),
        ).first()
    placement = models.EmployeeOrgAssignment(
        employee_id=employee.id,
        branch_id=row.branch_id,
        department_id=department_record.id if department_record else None,
        manager_employee_id=row.manager_employee_id,
        department=row.department,
        valid_from=row.joining_date,
        created_by=user.username,
    )
    db.add(placement)
    employee.department = row.department
    employee.designation = row.designation
    now = datetime.now(timezone.utc)
    row.status = "completed"
    row.decided_by = user.username
    row.decided_at = now
    row.completed_at = now
    row.decision_reason = "Approved"
    log_audit(
        db, user.username, "APPROVE", "hr_onboarding",
        f"case={row.id}; employee={employee.emp_code}; org_assignment_effective={row.joining_date}; department={row.department}; branch={row.branch_id}; manager={row.manager_employee_id}",
    )
    log_audit(
        db, user.username, "CREATE", "employee_org_assignment",
        f"employee={employee.emp_code}; onboarding_case={row.id}; valid_from={row.joining_date}",
    )
    log_audit(
        db, user.username, "UPDATE", "employee",
        f"employee={employee.emp_code}; onboarding_case={row.id}; department={row.department}; designation={row.designation}",
    )
    db.commit()
    db.refresh(row)
    return _case_out(db, row)


@router.post("/{case_id}/return", response_model=OnboardingCaseOut)
def return_onboarding(
    case_id: str,
    payload: OnboardingReasonIn,
    db: Session = Depends(get_db),
    user: models.User = return_access,
):
    row = _get_case(db, case_id)
    _assert_case_scope(db, user, row, "update")
    if row.status != "pending_approval":
        raise HTTPException(409, "Only a pending onboarding case can be returned")
    if row.submitted_by == user.username:
        raise HTTPException(403, "The onboarding requester cannot return their own submission")
    row.status = "returned"
    row.decided_by = user.username
    row.decided_at = datetime.now(timezone.utc)
    row.decision_reason = payload.reason
    log_audit(db, user.username, "RETURN", "hr_onboarding", f"case={row.id}; reason={payload.reason}")
    db.commit()
    db.refresh(row)
    return _case_out(db, row)


@router.post("/{case_id}/cancel", response_model=OnboardingCaseOut)
def cancel_onboarding(
    case_id: str,
    payload: OnboardingReasonIn,
    db: Session = Depends(get_db),
    user: models.User = cancel_access,
):
    row = _get_case(db, case_id)
    _assert_case_scope(db, user, row, "update")
    if row.status not in {"in_progress", "returned"}:
        raise HTTPException(409, "Only an in-progress or returned onboarding case can be cancelled")
    row.status = "cancelled"
    row.cancelled_at = datetime.now(timezone.utc)
    row.cancellation_reason = payload.reason
    log_audit(db, user.username, "CANCEL", "hr_onboarding", f"case={row.id}; reason={payload.reason}")
    db.commit()
    db.refresh(row)
    return _case_out(db, row)



class HRBranchReadOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    name: str
    active: bool


@branches_router.get("", response_model=list[HRBranchReadOut])
def list_hr_branches(
    db: Session = Depends(get_db),
    user: models.User = branch_read_access,
):
    """List active branches visible within the caller's current employee scope."""
    allowed = _employee_ids(db, user, "read", date.today())
    query = db.query(models.HRBranch).filter(models.HRBranch.active.is_(True))
    if allowed is None:
        return query.order_by(models.HRBranch.code).all()
    if not allowed:
        return []
    branch_rows = db.query(models.EmployeeOrgAssignment.branch_id).filter(
        models.EmployeeOrgAssignment.employee_id.in_(allowed),
        models.EmployeeOrgAssignment.valid_from <= date.today(),
        or_(
            models.EmployeeOrgAssignment.valid_to.is_(None),
            models.EmployeeOrgAssignment.valid_to >= date.today(),
        ),
        models.EmployeeOrgAssignment.branch_id.is_not(None),
    ).distinct().all()
    branch_ids = [row[0] for row in branch_rows if row[0]]
    if not branch_ids:
        return []
    return query.filter(models.HRBranch.id.in_(branch_ids)).order_by(models.HRBranch.code).all()
