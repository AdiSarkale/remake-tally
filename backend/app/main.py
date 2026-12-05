"""FastAPI application entrypoint."""

from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select, text
from sqlalchemy.exc import SQLAlchemyError

from app.api.routes import organization, approvals, authorization, auth, customer_pos, dashboard, delivery, dispatches, finance, inventory, masters, production, purchasing, quotations, sales, sales_orders, scrap, users, bom, manufacturing, hr, hr_leave, hr_payroll, hr_shifts, hr_shift_assignments, hr_shift_rosters, hr_attendance_events, hr_attendance_summary, hr_overtime, hr_overtime_policies, hr_onboarding
from app.core.config import get_settings
from app.db.control import dispose_control_engine, get_control_db
from app.db.control_models import TenantCompany
from app.db.tenant import dispose_tenant_engines

settings = get_settings()

# Schema changes are owned by Alembic. Application startup must never create
# or mutate control-plane tables implicitly.
app = FastAPI(title=settings.app_name, version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (organization.router, auth.router, masters.router, inventory.router, production.router, scrap.router, sales.router, dashboard.router, users.router, quotations.router, sales_orders.router,
               delivery.router, dispatches.router, purchasing.router, customer_pos.router, bom.router, finance.router, manufacturing.router, approvals.router, authorization.router, hr.router, hr_leave.router, hr_payroll.router, hr_shifts.router, hr_shift_assignments.router, hr_shift_rosters.router, hr_attendance_events.router, hr_attendance_summary.router, hr_overtime.router, hr_overtime_policies.router, hr_onboarding.router, hr_onboarding.branches_router):
    app.include_router(router, prefix=settings.api_v1_prefix)


@app.on_event("shutdown")
def shutdown() -> None:
    dispose_tenant_engines()
    dispose_control_engine()


@app.get("/health/live", tags=["system"])
def liveness() -> dict[str, str]:
    """Process-level liveness check with no database dependency."""
    return {"status": "ok"}


@app.get("/health/ready", tags=["system"])
def readiness() -> dict[str, str]:
    """Readiness check for the control plane required by authenticated traffic."""
    db = None
    try:
        db = next(get_control_db())
        db.execute(text("SELECT 1"))
        db.execute(select(TenantCompany.id).limit(1))
    except (SQLAlchemyError, RuntimeError) as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Control-plane database is not ready") from exc
    finally:
        if db is not None:
            db.close()
    return {"status": "ready"}


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Backward-compatible health endpoint; use /health/live and /health/ready for probes."""
    return {"status": "ok"}
