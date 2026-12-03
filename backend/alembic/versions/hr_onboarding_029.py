"""Add onboarding cases, checklist items and exact authorization grants.

Revision ID: hr_onboarding_029
Revises: p0_hr_roster_ui_read_028
"""
from alembic import op
import sqlalchemy as sa
import uuid

revision = "hr_onboarding_029"
down_revision = "p0_hr_roster_ui_read_028"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "hr_onboarding_cases",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("employee_id", sa.String(length=36), sa.ForeignKey("employees.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("joining_date", sa.Date(), nullable=False),
        sa.Column("department", sa.String(length=120), nullable=False),
        sa.Column("designation", sa.String(length=120), nullable=False, server_default=""),
        sa.Column("branch_id", sa.String(length=36), sa.ForeignKey("hr_branches.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("manager_employee_id", sa.String(length=36), sa.ForeignKey("employees.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="in_progress"),
        sa.Column("created_by", sa.String(length=64), nullable=False),
        sa.Column("submitted_by", sa.String(length=64), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decided_by", sa.String(length=64), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancellation_reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("employee_id", name="uq_hr_onboarding_employee"),
        sa.CheckConstraint(
            "status IN ('in_progress', 'pending_approval', 'returned', 'completed', 'cancelled')",
            name="ck_hr_onboarding_status",
        ),
    )
    op.create_index("ix_hr_onboarding_cases_employee_id", "hr_onboarding_cases", ["employee_id"])
    op.create_index("ix_hr_onboarding_cases_joining_date", "hr_onboarding_cases", ["joining_date"])
    op.create_index("ix_hr_onboarding_cases_status", "hr_onboarding_cases", ["status"])
    op.create_index("ix_hr_onboarding_cases_branch_id", "hr_onboarding_cases", ["branch_id"])
    op.create_index("ix_hr_onboarding_cases_manager_employee_id", "hr_onboarding_cases", ["manager_employee_id"])

    op.create_table(
        "hr_onboarding_checklist_items",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("onboarding_id", sa.String(length=36), sa.ForeignKey("hr_onboarding_cases.id", ondelete="CASCADE"), nullable=False),
        sa.Column("category", sa.String(length=16), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("required", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="pending"),
        sa.Column("evidence_reference", sa.String(length=500), nullable=False, server_default=""),
        sa.Column("waiver_reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("completed_by", sa.String(length=64), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("category IN ('task', 'document')", name="ck_hr_onboarding_item_category"),
        sa.CheckConstraint("status IN ('pending', 'completed', 'waived')", name="ck_hr_onboarding_item_status"),
    )
    op.create_index("ix_hr_onboarding_items_onboarding_id", "hr_onboarding_checklist_items", ["onboarding_id"])

    grants = sa.Table("role_permission_grants", sa.MetaData(), autoload_with=op.get_bind())
    existing = {
        (row.role, row.module, row.feature, row.action, row.data_scope)
        for row in op.get_bind().execute(sa.select(
            grants.c.role, grants.c.module, grants.c.feature,
            grants.c.action, grants.c.data_scope,
        ))
    }
    rows = []
    for role in ("Admin", "HR"):
        for action in ("read", "create", "update", "submit", "approve", "return", "cancel"):
            key = (role, "hr", "employee_onboarding", action, "tenant")
            if key not in existing:
                rows.append({
                    "id": str(uuid.uuid4()),
                    "role": role,
                    "module": "hr",
                    "feature": "employee_onboarding",
                    "action": action,
                    "data_scope": "tenant",
                    "allowed": True,
                    "updated_by": "migration:hr_onboarding_029",
                })
    for role in ("Admin", "HR"):
        key = (role, "hr", "branches", "read", "tenant")
        if key not in existing:
            rows.append({
                "id": str(uuid.uuid4()),
                "role": role,
                "module": "hr",
                "feature": "branches",
                "action": "read",
                "data_scope": "tenant",
                "allowed": True,
                "updated_by": "migration:hr_onboarding_029",
            })
    if rows:
        op.bulk_insert(grants, rows)


def downgrade() -> None:
    grants = sa.Table("role_permission_grants", sa.MetaData(), autoload_with=op.get_bind())
    op.execute(sa.delete(grants).where(
        grants.c.updated_by == "migration:hr_onboarding_029",
    ))
    op.drop_index("ix_hr_onboarding_items_onboarding_id", table_name="hr_onboarding_checklist_items")
    op.drop_table("hr_onboarding_checklist_items")
    op.drop_index("ix_hr_onboarding_cases_manager_employee_id", table_name="hr_onboarding_cases")
    op.drop_index("ix_hr_onboarding_cases_branch_id", table_name="hr_onboarding_cases")
    op.drop_index("ix_hr_onboarding_cases_status", table_name="hr_onboarding_cases")
    op.drop_index("ix_hr_onboarding_cases_joining_date", table_name="hr_onboarding_cases")
    op.drop_index("ix_hr_onboarding_cases_employee_id", table_name="hr_onboarding_cases")
    op.drop_table("hr_onboarding_cases")
