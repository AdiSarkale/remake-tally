"""Regression tests for P1.1 employee onboarding and placement safeguards."""
from datetime import date
import inspect

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from fastapi.params import Depends as DependsParam
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app import models
from app.api.routes import hr_onboarding
from app.modules.hr.onboarding_schemas import (
    OnboardingChecklistItemCreate,
    OnboardingChecklistItemUpdate,
    OnboardingCreate,
    OnboardingReasonIn,
)


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    models.Base.metadata.create_all(engine)
    session = Session(engine)
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def _user(db: Session, user_id: str, username: str, role: models.Role) -> models.User:
    row = models.User(
        id=user_id, username=username, full_name=username,
        password_hash="test", role=role, active=True, must_change_password=False,
    )
    db.add(row)
    db.flush()
    return row


def _grants(db: Session, roles=("Admin", "HR")):
    for role in roles:
        for action in ("read", "create", "update", "submit", "approve", "return", "cancel"):
            db.add(models.RolePermissionGrant(
                role=role, module="hr", feature="employee_onboarding",
                action=action, data_scope="tenant", allowed=True, updated_by="test",
            ))
        for action in ("read", "update"):
            db.add(models.RolePermissionGrant(
                role=role, module="hr", feature="employees",
                action=action, data_scope="tenant", allowed=True, updated_by="test",
            ))
        db.add(models.RolePermissionGrant(
            role=role, module="hr", feature="branches",
            action="read", data_scope="tenant", allowed=True, updated_by="test",
        ))
    db.flush()


def _seed(db: Session):
    employee = models.Employee(
        id="onb-employee", emp_code="ONB001", name="New Starter",
        employee_type="staff", department="General", designation="Trainee",
        joining_date=date(2026, 12, 10), active=True,
    )
    manager = models.Employee(
        id="onb-manager", emp_code="ONB002", name="Team Manager",
        employee_type="staff", department="Production", designation="Manager",
        joining_date=date(2025, 1, 1), active=True,
    )
    branch = models.HRBranch(
        id="onb-branch", code="PLANT-A", name="Plant A",
        timezone="Asia/Kolkata", active=True,
    )
    db.add_all([employee, manager, branch])
    admin = _user(db, "onb-admin", "hr-admin", models.Role.admin)
    hr = _user(db, "onb-hr", "hr-reviewer", models.Role.hr)
    _grants(db)
    db.commit()
    return employee, manager, branch, admin, hr


def _create_payload(employee, manager, branch):
    return OnboardingCreate(
        employee_id=employee.id,
        department="Production",
        designation="Machine Operator",
        branch_id=branch.id,
        manager_employee_id=manager.id,
        checklist_items=[
            OnboardingChecklistItemCreate(
                category="task", title="Issue ID card", required=True, sort_order=1,
            ),
            OnboardingChecklistItemCreate(
                category="document", title="Collect identity proof", required=True, sort_order=2,
            ),
            OnboardingChecklistItemCreate(
                category="task", title="Share handbook", required=False, sort_order=3,
            ),
        ],
    )


def test_onboarding_happy_path_creates_effective_org_assignment_after_separate_approval(db):
    employee, manager, branch, admin, reviewer = _seed(db)
    created = hr_onboarding.create_onboarding(_create_payload(employee, manager, branch), db, admin)

    assert created["status"] == "in_progress"
    assert created["joining_date"] == date(2026, 12, 10)
    assert created["employee_code"] == employee.emp_code
    assert len(created["checklist_items"]) == 3
    assert db.query(models.EmployeeOrgAssignment).filter_by(employee_id=employee.id).count() == 0

    task, document, optional_task = created["checklist_items"]
    hr_onboarding.update_checklist_item(
        created["id"], task["id"],
        OnboardingChecklistItemUpdate(status="completed"), db, admin,
    )
    with pytest.raises(HTTPException) as missing_evidence:
        hr_onboarding.update_checklist_item(
            created["id"], document["id"],
            OnboardingChecklistItemUpdate(status="completed"), db, admin,
        )
    assert missing_evidence.value.status_code == 422

    hr_onboarding.update_checklist_item(
        created["id"], document["id"],
        OnboardingChecklistItemUpdate(
            status="completed", evidence_reference="employee-files/ONB001/id-proof",
        ),
        db, admin,
    )
    hr_onboarding.update_checklist_item(
        created["id"], optional_task["id"],
        OnboardingChecklistItemUpdate(status="waived", waiver_reason="Not applicable for this position"),
        db, admin,
    )

    submitted = hr_onboarding.submit_onboarding(created["id"], db, admin)
    assert submitted["status"] == "pending_approval"
    with pytest.raises(HTTPException) as self_approval:
        hr_onboarding.approve_onboarding(created["id"], db, admin)
    assert self_approval.value.status_code == 403

    approved = hr_onboarding.approve_onboarding(created["id"], db, reviewer)
    assert approved["status"] == "completed"
    assert approved["decided_by"] == reviewer.username
    assert approved["completed_at"] is not None

    db.refresh(employee)
    assert employee.department == "Production"
    assert employee.designation == "Machine Operator"
    assignment = db.query(models.EmployeeOrgAssignment).filter_by(employee_id=employee.id).one()
    assert assignment.branch_id == branch.id
    assert assignment.manager_employee_id == manager.id
    assert assignment.department == "Production"
    assert assignment.valid_from == employee.joining_date
    assert db.query(models.AuditLog).filter_by(entity="hr_onboarding").count() >= 3


def test_onboarding_submission_blocks_missing_required_checklist_items(db):
    employee, manager, branch, admin, _reviewer = _seed(db)
    created = hr_onboarding.create_onboarding(_create_payload(employee, manager, branch), db, admin)
    with pytest.raises(HTTPException) as incomplete:
        hr_onboarding.submit_onboarding(created["id"], db, admin)
    assert incomplete.value.status_code == 409
    assert "incomplete" in str(incomplete.value.detail).lower()


def test_onboarding_return_resubmit_and_approval_state_guards(db):
    employee, manager, branch, admin, reviewer = _seed(db)
    created = hr_onboarding.create_onboarding(
        OnboardingCreate(
            employee_id=employee.id, department="Production",
            branch_id=branch.id, manager_employee_id=manager.id,
        ),
        db, admin,
    )
    hr_onboarding.submit_onboarding(created["id"], db, admin)
    returned = hr_onboarding.return_onboarding(
        created["id"], OnboardingReasonIn(reason="Confirm shift allocation"), db, reviewer,
    )
    assert returned["status"] == "returned"
    assert returned["decision_reason"] == "Confirm shift allocation"
    resubmitted = hr_onboarding.submit_onboarding(created["id"], db, admin)
    assert resubmitted["status"] == "pending_approval"
    approved = hr_onboarding.approve_onboarding(created["id"], db, reviewer)
    assert approved["status"] == "completed"
    with pytest.raises(HTTPException) as repeated:
        hr_onboarding.approve_onboarding(created["id"], db, reviewer)
    assert repeated.value.status_code == 409


def test_onboarding_rejects_duplicate_case_self_manager_and_placement_overlap(db):
    employee, manager, branch, admin, reviewer = _seed(db)
    payload = _create_payload(employee, manager, branch)
    created = hr_onboarding.create_onboarding(payload, db, admin)
    with pytest.raises(HTTPException) as duplicate:
        hr_onboarding.create_onboarding(payload, db, admin)
    assert duplicate.value.status_code == 409

    self_manager = OnboardingCreate(
        employee_id=employee.id, department="Production",
        manager_employee_id=employee.id,
    )
    db.query(models.HROnboardingCase).filter_by(id=created["id"]).delete()
    db.commit()
    with pytest.raises(HTTPException) as invalid_manager:
        hr_onboarding.create_onboarding(self_manager, db, admin)
    assert invalid_manager.value.status_code == 422

    created = hr_onboarding.create_onboarding(payload, db, admin)
    for item in created["checklist_items"]:
        hr_onboarding.update_checklist_item(
            created["id"],
            item["id"],
            OnboardingChecklistItemUpdate(
                status="completed",
                evidence_reference="onboarding-test/" + item["title"] if item["category"] == "document" else "",
            ),
            db,
            admin,
        )
    hr_onboarding.submit_onboarding(created["id"], db, admin)
    db.add(models.EmployeeOrgAssignment(
        employee_id=employee.id, department="Old Department",
        valid_from=date(2026, 12, 1), created_by="seed",
    ))
    db.commit()
    with pytest.raises(HTTPException) as overlap:
        hr_onboarding.approve_onboarding(created["id"], db, reviewer)
    assert overlap.value.status_code == 409
    db.refresh(employee)
    assert employee.department == "General"
    assert db.query(models.EmployeeOrgAssignment).filter_by(employee_id=employee.id).count() == 1


def test_onboarding_cancel_requires_reason_and_preserves_employee_record(db):
    employee, manager, branch, admin, _reviewer = _seed(db)
    created = hr_onboarding.create_onboarding(
        OnboardingCreate(employee_id=employee.id, department="Production"),
        db, admin,
    )
    with pytest.raises(ValidationError):
        OnboardingReasonIn(reason="   ")
    cancelled = hr_onboarding.cancel_onboarding(
        created["id"], OnboardingReasonIn(reason="Candidate did not join"), db, admin,
    )
    assert cancelled["status"] == "cancelled"
    assert cancelled["cancellation_reason"] == "Candidate did not join"
    assert db.get(models.Employee, employee.id) is not None


def test_hr_branch_directory_requires_its_own_exact_grant(db):
    admin = _user(db, "branch-directory-admin", "branch-directory-admin", models.Role.admin)
    db.flush()
    dependency = inspect.signature(hr_onboarding.list_hr_branches).parameters["user"].default
    assert isinstance(dependency, DependsParam)
    with pytest.raises(HTTPException) as denied:
        dependency.dependency(user=admin, db=db)
    assert denied.value.status_code == 403

    db.add(models.RolePermissionGrant(
        role="Admin", module="hr", feature="branches", action="read",
        data_scope="tenant", allowed=True, updated_by="test",
    ))
    db.commit()
    assert dependency.dependency(user=admin, db=db) is admin


def test_onboarding_routes_use_exact_core_feature_action_grants(db):
    admin = _user(db, "permission-admin", "permission-admin", models.Role.admin)
    db.flush()
    endpoints = (
        (hr_onboarding.list_onboarding, "read"),
        (hr_onboarding.create_onboarding, "create"),
        (hr_onboarding.get_onboarding, "read"),
        (hr_onboarding.add_checklist_item, "update"),
        (hr_onboarding.update_checklist_item, "update"),
        (hr_onboarding.submit_onboarding, "submit"),
        (hr_onboarding.approve_onboarding, "approve"),
        (hr_onboarding.return_onboarding, "return"),
        (hr_onboarding.cancel_onboarding, "cancel"),
    )
    dependencies = []
    for endpoint, _action in endpoints:
        dependency = inspect.signature(endpoint).parameters["user"].default
        assert isinstance(dependency, DependsParam)
        assert dependency.dependency is not None
        dependencies.append(dependency)
        with pytest.raises(HTTPException) as denied:
            dependency.dependency(user=admin, db=db)
        assert denied.value.status_code == 403

    for action in ("read", "create", "update", "submit", "approve", "return", "cancel"):
        db.add(models.RolePermissionGrant(
            role="Admin", module="hr", feature="employee_onboarding",
            action=action, data_scope="tenant", allowed=True, updated_by="test",
        ))
    db.commit()
    for dependency in dependencies:
        assert dependency.dependency(user=admin, db=db) is admin


def test_onboarding_data_is_isolated_between_tenant_databases(tmp_path):
    engine_a = create_engine(f"sqlite:///{tmp_path / 'tenant-a.db'}")
    engine_b = create_engine(f"sqlite:///{tmp_path / 'tenant-b.db'}")
    models.Base.metadata.create_all(engine_a)
    models.Base.metadata.create_all(engine_b)
    session_a = Session(engine_a)
    session_b = Session(engine_b)
    try:
        employee = models.Employee(
            id="tenant-a-employee", emp_code="TA001", name="Tenant A Employee",
            joining_date=date(2026, 12, 10), active=True,
        )
        user_a = _user(session_a, "tenant-a-admin", "tenant-a-admin", models.Role.admin)
        _grants(session_a, roles=("Admin",))
        session_a.add(employee)
        session_a.flush()
        session_a.add(models.HROnboardingCase(
            id="tenant-a-onboarding", employee_id=employee.id,
            joining_date=employee.joining_date, department="Production",
            designation="", status="in_progress", created_by=user_a.username,
        ))
        session_a.commit()

        user_b = _user(session_b, "tenant-b-admin", "tenant-b-admin", models.Role.admin)
        _grants(session_b, roles=("Admin",))
        session_b.commit()
        assert hr_onboarding.list_onboarding(
            db=session_b, user=user_b, status_filter=None, employee_id=None,
            from_date=None, to_date=None, limit=50, offset=0,
        ) == []
        with pytest.raises(HTTPException) as missing:
            hr_onboarding.get_onboarding("tenant-a-onboarding", db=session_b, user=user_b)
        assert missing.value.status_code == 404
    finally:
        session_a.close()
        session_b.close()
        engine_a.dispose()
        engine_b.dispose()



def test_branch_scoped_hr_can_onboard_only_into_their_branch(db):
    target = models.Employee(
        id="branch-onb-target", emp_code="B001", name="Branch Target",
        employee_type="staff", department="Production", joining_date=date(2026, 12, 10), active=True,
    )
    actor = models.Employee(
        id="branch-onb-actor", emp_code="B002", name="Branch HR",
        employee_type="staff", department="Production", joining_date=date(2025, 1, 1), active=True,
    )
    branch_a = models.HRBranch(id="branch-a", code="A", name="Branch A", active=True)
    branch_b = models.HRBranch(id="branch-b", code="B", name="Branch B", active=True)
    user = _user(db, "branch-onb-user", "branch-hr", models.Role.hr)
    db.add_all([target, actor, branch_a, branch_b])
    db.flush()
    db.add(models.EmployeeOrgAssignment(
        employee_id=actor.id, branch_id=branch_a.id, department="Production",
        valid_from=date(2025, 1, 1), created_by="seed",
    ))
    db.add(models.EmployeeUserLink(user_id=user.id, employee_id=actor.id, created_by="seed"))
    for action in ("read", "create", "update", "submit", "approve", "return", "cancel"):
        db.add(models.RolePermissionGrant(
            role="HR", module="hr", feature="employee_onboarding", action=action,
            data_scope="tenant", allowed=True, updated_by="test",
        ))
    for action in ("read", "update"):
        db.add(models.RolePermissionGrant(
            role="HR", module="hr", feature="employees", action=action,
            data_scope="branch", allowed=True, updated_by="test",
        ))
    db.commit()

    allowed = hr_onboarding.create_onboarding(
        OnboardingCreate(
            employee_id=target.id, department="Production",
            branch_id=branch_a.id, manager_employee_id=actor.id,
        ),
        db, user,
    )
    assert allowed["branch_id"] == branch_a.id
    visible_branches = hr_onboarding.list_hr_branches(db, user)
    assert [row.id for row in visible_branches] == [branch_a.id]
    assert [row["id"] for row in hr_onboarding.list_onboarding(
        status_filter=None, employee_id=None, from_date=None, to_date=None,
        limit=50, offset=0, db=db, user=user,
    )] == [allowed["id"]]

    other = models.Employee(
        id="branch-onb-other", emp_code="B003", name="Other Branch Target",
        employee_type="staff", department="Production", joining_date=date(2026, 12, 10), active=True,
    )
    db.add(other)
    db.commit()
    with pytest.raises(HTTPException) as denied:
        hr_onboarding.create_onboarding(
            OnboardingCreate(employee_id=other.id, department="Production", branch_id=branch_b.id),
            db, user,
        )
    assert denied.value.status_code == 403

    assigned_employee = models.Employee(
        id="branch-onb-already-assigned", emp_code="B004", name="Already Assigned",
        employee_type="staff", department="Production", joining_date=date(2026, 12, 10), active=True,
    )
    db.add(assigned_employee)
    db.flush()
    db.add(models.EmployeeOrgAssignment(
        employee_id=assigned_employee.id, branch_id=branch_a.id,
        department="Production", valid_from=date(2026, 1, 1), created_by="seed",
    ))
    db.commit()
    with pytest.raises(HTTPException) as cross_branch_reassignment:
        hr_onboarding.create_onboarding(
            OnboardingCreate(
                employee_id=assigned_employee.id,
                department="Production",
                branch_id=branch_b.id,
            ),
            db,
            user,
        )
    assert cross_branch_reassignment.value.status_code == 403

    outside_manager = models.Employee(
        id="branch-onb-outside-manager", emp_code="B005", name="Outside Branch Manager",
        employee_type="staff", department="Production", joining_date=date(2025, 1, 1), active=True,
    )
    manager_target = models.Employee(
        id="branch-onb-manager-target", emp_code="B006", name="Manager Scope Target",
        employee_type="staff", department="Production", joining_date=date(2026, 12, 10), active=True,
    )
    db.add_all([outside_manager, manager_target])
    db.flush()
    db.add(models.EmployeeOrgAssignment(
        employee_id=outside_manager.id, branch_id=branch_b.id,
        department="Production", valid_from=date(2025, 1, 1), created_by="seed",
    ))
    db.commit()
    with pytest.raises(HTTPException) as manager_denied:
        hr_onboarding.create_onboarding(
            OnboardingCreate(
                employee_id=manager_target.id, department="Production",
                branch_id=branch_a.id, manager_employee_id=outside_manager.id,
            ),
            db,
            user,
        )
    assert manager_denied.value.status_code == 403
