"""Add Core organization departments and locations without replacing HR branches.

Revision ID: core_org_foundation_030
Revises: hr_onboarding_029
"""
from __future__ import annotations

import hashlib
import uuid

from alembic import op
import sqlalchemy as sa

revision = "core_org_foundation_030"
down_revision = "hr_onboarding_029"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "organization_departments",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("branch_id", sa.String(36), sa.ForeignKey("hr_branches.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("code", sa.String(32), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("branch_id", "code", name="uq_org_department_branch_code"),
    )
    op.create_index("ix_organization_departments_branch_id", "organization_departments", ["branch_id"])

    op.create_table(
        "organization_locations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("department_id", sa.String(36), sa.ForeignKey("organization_departments.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("code", sa.String(32), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("address", sa.Text(), nullable=False, server_default=""),
        sa.Column("timezone", sa.String(64), nullable=False, server_default="Asia/Kolkata"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("department_id", "code", name="uq_org_location_department_code"),
    )
    op.create_index("ix_organization_locations_department_id", "organization_locations", ["department_id"])

    with op.batch_alter_table("employee_org_assignments") as batch_op:
        batch_op.add_column(sa.Column("department_id", sa.String(36), nullable=True))
        batch_op.add_column(sa.Column("location_id", sa.String(36), nullable=True))
        batch_op.create_foreign_key(
            "fk_employee_org_assignments_department_id",
            "organization_departments", ["department_id"], ["id"], ondelete="RESTRICT",
        )
        batch_op.create_foreign_key(
            "fk_employee_org_assignments_location_id",
            "organization_locations", ["location_id"], ["id"], ondelete="RESTRICT",
        )
    op.create_index("ix_employee_org_assignments_department_id", "employee_org_assignments", ["department_id"])
    op.create_index("ix_employee_org_assignments_location_id", "employee_org_assignments", ["location_id"])

    # Preserve the legacy department text and branch_id. Create one normalized
    # department per branch/name pair, then attach historical assignments.
    bind = op.get_bind()
    rows = bind.execute(sa.text(
        "SELECT id, branch_id, department FROM employee_org_assignments "
        "WHERE branch_id IS NOT NULL AND TRIM(department) <> ''"
    )).mappings().all()
    department_ids: dict[tuple[str, str], str] = {}
    for assignment in rows:
        branch_id = assignment["branch_id"]
        name = assignment["department"].strip()
        key = (branch_id, name.casefold())
        department_id = department_ids.get(key)
        if department_id is None:
            department_id = str(uuid.uuid4())
            digest = hashlib.sha1((branch_id + ":" + name.casefold()).encode("utf-8")).hexdigest()[:12].upper()
            code = "LEGACY-" + digest
            bind.execute(sa.text(
                "INSERT INTO organization_departments "
                "(id, branch_id, code, name, active, created_at) "
                "VALUES (:id, :branch_id, :code, :name, :active, CURRENT_TIMESTAMP)"
            ), {"id": department_id, "branch_id": branch_id, "code": code, "name": name, "active": True})
            department_ids[key] = department_id
        bind.execute(sa.text(
            "UPDATE employee_org_assignments SET department_id = :department_id WHERE id = :assignment_id"
        ), {"department_id": department_id, "assignment_id": assignment["id"]})

    # Seed explicit organization-management grants for the existing Admin and
    # HR roles. No module-wide wildcard permission is introduced.
    grants = sa.Table("role_permission_grants", sa.MetaData(), autoload_with=bind)
    existing = {
        (row.role, row.feature, row.action, row.data_scope)
        for row in bind.execute(sa.select(
            grants.c.role, grants.c.feature, grants.c.action, grants.c.data_scope,
        ).where(grants.c.module == "hr"))
    }
    grant_rows = []
    for role in ("Admin", "HR"):
        for feature in ("org_branches", "org_departments", "org_locations"):
            for action in ("read", "create", "update"):
                key = (role, feature, action, "tenant")
                if key not in existing:
                    grant_rows.append({
                        "id": str(uuid.uuid4()), "role": role, "module": "hr",
                        "feature": feature, "action": action, "data_scope": "tenant",
                        "allowed": True, "updated_by": "migration:core_org_foundation_030",
                    })
    if grant_rows:
        op.bulk_insert(grants, grant_rows)


def downgrade() -> None:
    bind = op.get_bind()
    grants = sa.Table("role_permission_grants", sa.MetaData(), autoload_with=bind)
    op.execute(sa.delete(grants).where(
        grants.c.updated_by == "migration:core_org_foundation_030",
    ))
    op.drop_index("ix_employee_org_assignments_location_id", table_name="employee_org_assignments")
    op.drop_index("ix_employee_org_assignments_department_id", table_name="employee_org_assignments")
    with op.batch_alter_table("employee_org_assignments") as batch_op:
        batch_op.drop_constraint("fk_employee_org_assignments_location_id", type_="foreignkey")
        batch_op.drop_constraint("fk_employee_org_assignments_department_id", type_="foreignkey")
        batch_op.drop_column("location_id")
        batch_op.drop_column("department_id")
    op.drop_index("ix_organization_locations_department_id", table_name="organization_locations")
    op.drop_table("organization_locations")
    op.drop_index("ix_organization_departments_branch_id", table_name="organization_departments")
    op.drop_table("organization_departments")
