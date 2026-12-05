"""Tenant-scoped Core organization hierarchy APIs.

The tenant boundary is the tenant database selected by the authenticated JWT.
Branches remain the existing HRBranch records; this API extends that identity.
"""
from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session

from app import models
from app.api.deps import require_permission
from app.db.session import get_db
from app.modules.core.audit import log_audit

router = APIRouter(prefix="/core/organization", tags=["core", "organization"])

branch_read = Depends(require_permission("hr", "org_branches", "read", "tenant"))
branch_create = Depends(require_permission("hr", "org_branches", "create", "tenant"))
branch_update = Depends(require_permission("hr", "org_branches", "update", "tenant"))
department_read = Depends(require_permission("hr", "org_departments", "read", "tenant"))
department_create = Depends(require_permission("hr", "org_departments", "create", "tenant"))
department_update = Depends(require_permission("hr", "org_departments", "update", "tenant"))
location_read = Depends(require_permission("hr", "org_locations", "read", "tenant"))
location_create = Depends(require_permission("hr", "org_locations", "create", "tenant"))
location_update = Depends(require_permission("hr", "org_locations", "update", "tenant"))


class BranchIn(BaseModel):
    code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Za-z0-9._-]+$")
    name: str = Field(min_length=1, max_length=120)
    address: str = Field(default="", max_length=4000)
    timezone: str = Field(default="Asia/Kolkata", max_length=64)
    active: bool = True

    @field_validator("code", "name", "address", "timezone")
    @classmethod
    def trim(cls, value: str) -> str:
        return value.strip()


class DepartmentIn(BaseModel):
    branch_id: str = Field(min_length=1, max_length=36)
    code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Za-z0-9._-]+$")
    name: str = Field(min_length=1, max_length=120)
    active: bool = True

    @field_validator("code", "name")
    @classmethod
    def trim(cls, value: str) -> str:
        return value.strip()


class LocationIn(BaseModel):
    department_id: str = Field(min_length=1, max_length=36)
    code: str = Field(min_length=2, max_length=32, pattern=r"^[A-Za-z0-9._-]+$")
    name: str = Field(min_length=1, max_length=120)
    address: str = Field(default="", max_length=4000)
    timezone: str = Field(default="Asia/Kolkata", max_length=64)
    active: bool = True

    @field_validator("code", "name", "address", "timezone")
    @classmethod
    def trim(cls, value: str) -> str:
        return value.strip()


class LocationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    department_id: str
    code: str
    name: str
    address: str
    timezone: str
    active: bool


class DepartmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    branch_id: str
    code: str
    name: str
    active: bool
    locations: list[LocationOut] = []


class BranchOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    code: str
    name: str
    address: str
    timezone: str
    active: bool
    departments: list[DepartmentOut] = []


def _timezone(value: str) -> str:
    try:
        ZoneInfo(value)
    except ZoneInfoNotFoundError as exc:
        raise HTTPException(422, "Unknown IANA timezone") from exc
    return value


def _duplicate(query, message: str) -> None:
    if query.first() is not None:
        raise HTTPException(409, message)


@router.get("", response_model=list[BranchOut])
def get_organization_tree(
    include_inactive: bool = False,
    db: Session = Depends(get_db),
    user: models.User = branch_read,
):
    branches = db.query(models.HRBranch)
    departments = db.query(models.OrganizationDepartment)
    locations = db.query(models.OrganizationLocation)
    if not include_inactive:
        branches = branches.filter(models.HRBranch.active.is_(True))
        departments = departments.filter(models.OrganizationDepartment.active.is_(True))
        locations = locations.filter(models.OrganizationLocation.active.is_(True))
    branch_rows = branches.order_by(models.HRBranch.code).all()
    department_rows = departments.order_by(models.OrganizationDepartment.name).all()
    location_rows = locations.order_by(models.OrganizationLocation.name).all()
    locations_by_department: dict[str, list] = {}
    for row in location_rows:
        locations_by_department.setdefault(row.department_id, []).append(row)
    departments_by_branch: dict[str, list] = {}
    for row in department_rows:
        departments_by_branch.setdefault(row.branch_id, []).append({
            "id": row.id, "branch_id": row.branch_id, "code": row.code,
            "name": row.name, "active": row.active,
            "locations": locations_by_department.get(row.id, []),
        })
    return [{
        "id": row.id, "code": row.code, "name": row.name,
        "address": row.address, "timezone": row.timezone,
        "active": row.active, "departments": departments_by_branch.get(row.id, []),
    } for row in branch_rows]


@router.post("/branches", response_model=BranchOut, status_code=201)
def create_branch(payload: BranchIn, db: Session = Depends(get_db), user: models.User = branch_create):
    _duplicate(db.query(models.HRBranch).filter(models.HRBranch.code.ilike(payload.code)), "Branch code already exists")
    row = models.HRBranch(**payload.model_dump(exclude={"active"}), active=payload.active)
    row.timezone = _timezone(row.timezone)
    db.add(row)
    log_audit(db, user.username, "CREATE", "hr_branch", f"{row.code}: {row.name}")
    db.commit()
    db.refresh(row)
    return {**row.__dict__, "departments": []}


@router.patch("/branches/{branch_id}", response_model=BranchOut)
def update_branch(branch_id: str, payload: BranchIn, db: Session = Depends(get_db), user: models.User = branch_update):
    row = db.get(models.HRBranch, branch_id)
    if row is None:
        raise HTTPException(404, "Branch not found")
    _duplicate(db.query(models.HRBranch).filter(
        models.HRBranch.id != row.id, models.HRBranch.code.ilike(payload.code),
    ), "Branch code already exists")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    row.timezone = _timezone(row.timezone)
    log_audit(db, user.username, "UPDATE", "hr_branch", f"{row.code}: organization details updated")
    db.commit()
    db.refresh(row)
    return {**row.__dict__, "departments": []}


@router.post("/departments", response_model=DepartmentOut, status_code=201)
def create_department(payload: DepartmentIn, db: Session = Depends(get_db), user: models.User = department_create):
    branch = db.get(models.HRBranch, payload.branch_id)
    if branch is None or not branch.active:
        raise HTTPException(422, "Select an active branch")
    _duplicate(db.query(models.OrganizationDepartment).filter(
        models.OrganizationDepartment.branch_id == branch.id,
        models.OrganizationDepartment.code.ilike(payload.code),
    ), "Department code already exists in this branch")
    _duplicate(db.query(models.OrganizationDepartment).filter(
        models.OrganizationDepartment.branch_id == branch.id,
        models.OrganizationDepartment.name.ilike(payload.name),
    ), "Department name already exists in this branch")
    row = models.OrganizationDepartment(**payload.model_dump())
    db.add(row)
    log_audit(db, user.username, "CREATE", "organization_department", f"{branch.code}/{row.code}: {row.name}")
    db.commit()
    db.refresh(row)
    return {**row.__dict__, "locations": []}


@router.patch("/departments/{department_id}", response_model=DepartmentOut)
def update_department(department_id: str, payload: DepartmentIn, db: Session = Depends(get_db), user: models.User = department_update):
    row = db.get(models.OrganizationDepartment, department_id)
    if row is None:
        raise HTTPException(404, "Department not found")
    branch = db.get(models.HRBranch, payload.branch_id)
    if branch is None or not branch.active:
        raise HTTPException(422, "Select an active branch")
    if row.branch_id != branch.id and db.query(models.EmployeeOrgAssignment.id).filter_by(department_id=row.id).first():
        raise HTTPException(409, "A department with employee history cannot be moved to another branch")
    _duplicate(db.query(models.OrganizationDepartment).filter(
        models.OrganizationDepartment.id != row.id,
        models.OrganizationDepartment.branch_id == branch.id,
        models.OrganizationDepartment.code.ilike(payload.code),
    ), "Department code already exists in this branch")
    _duplicate(db.query(models.OrganizationDepartment).filter(
        models.OrganizationDepartment.id != row.id,
        models.OrganizationDepartment.branch_id == branch.id,
        models.OrganizationDepartment.name.ilike(payload.name),
    ), "Department name already exists in this branch")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    log_audit(db, user.username, "UPDATE", "organization_department", f"{row.code}: details updated")
    db.commit()
    db.refresh(row)
    return {**row.__dict__, "locations": []}


@router.post("/locations", response_model=LocationOut, status_code=201)
def create_location(payload: LocationIn, db: Session = Depends(get_db), user: models.User = location_create):
    department = db.get(models.OrganizationDepartment, payload.department_id)
    if department is None or not department.active:
        raise HTTPException(422, "Select an active department")
    _duplicate(db.query(models.OrganizationLocation).filter(
        models.OrganizationLocation.department_id == department.id,
        models.OrganizationLocation.code.ilike(payload.code),
    ), "Location code already exists in this department")
    _duplicate(db.query(models.OrganizationLocation).filter(
        models.OrganizationLocation.department_id == department.id,
        models.OrganizationLocation.name.ilike(payload.name),
    ), "Location name already exists in this department")
    row = models.OrganizationLocation(**payload.model_dump())
    row.timezone = _timezone(row.timezone)
    db.add(row)
    log_audit(db, user.username, "CREATE", "organization_location", f"{department.code}/{row.code}: {row.name}")
    db.commit()
    db.refresh(row)
    return row


@router.patch("/locations/{location_id}", response_model=LocationOut)
def update_location(location_id: str, payload: LocationIn, db: Session = Depends(get_db), user: models.User = location_update):
    row = db.get(models.OrganizationLocation, location_id)
    if row is None:
        raise HTTPException(404, "Location not found")
    department = db.get(models.OrganizationDepartment, payload.department_id)
    if department is None or not department.active:
        raise HTTPException(422, "Select an active department")
    if row.department_id != department.id and db.query(models.EmployeeOrgAssignment.id).filter_by(location_id=row.id).first():
        raise HTTPException(409, "A location with employee history cannot be moved to another department")
    _duplicate(db.query(models.OrganizationLocation).filter(
        models.OrganizationLocation.id != row.id,
        models.OrganizationLocation.department_id == department.id,
        models.OrganizationLocation.code.ilike(payload.code),
    ), "Location code already exists in this department")
    _duplicate(db.query(models.OrganizationLocation).filter(
        models.OrganizationLocation.id != row.id,
        models.OrganizationLocation.department_id == department.id,
        models.OrganizationLocation.name.ilike(payload.name),
    ), "Location name already exists in this department")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    row.timezone = _timezone(row.timezone)
    log_audit(db, user.username, "UPDATE", "organization_location", f"{row.code}: details updated")
    db.commit()
    db.refresh(row)
    return row
