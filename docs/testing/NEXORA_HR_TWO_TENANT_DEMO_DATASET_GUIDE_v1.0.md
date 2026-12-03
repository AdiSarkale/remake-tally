# Nexora HR — Two-Tenant Demo Dataset Guide

**Document ID:** NEX-HR-DEMO-002  
**Version:** 1.0  
**Status:** Seeder and automated regression tests added; tenant databases not yet provisioned  
**Integration branch:** `docs/hr-phase-2-implementation-status`  
**Purpose:** Provide two isolated synthetic tenants for P0.1 HR/Payroll testing, UI demonstrations and owner acceptance.

**Login and verification reference:** Use the companion [Nexora HR Demo Login and Database Verification Reference](NEXORA_HR_DEMO_LOGIN_AND_DATABASE_REFERENCE_v1.0.md) for the exact account roster, employee mappings, expected per-tenant counts and read-only PostgreSQL verification queries.

## 1. Dataset overview

The dedicated command `app.hr_demo_seed` provisions two tenant records and seeds each tenant's own database. It is separate from the generic ERP seeder at `app.seed`; it does not call the ERP `--reset-demo` workflow.

| Tenant | Company code | Demo name | Location |
|---|---|---|---|
| Alpha | `NEXORA-HR-A` | Nexora HR Demo — Alpha Works | Pune |
| Beta | `NEXORA-HR-B` | Nexora HR Demo — Beta Components | Nashik |

Each tenant receives **15 employee records and 14 login accounts**: 11 active staff with employee-linked Operator accounts, four onboarding employees/cases without login accounts yet, plus one Admin, one HR and one Finance account. The same usernames are intentionally reused across tenants because each login database is isolated; the employee IDs and records are different.

Each tenant contains two branches, four departments, manager/reporting assignments, employee-skill examples, salary profiles, four shift definitions, break rules, department shift defaults, one employee-specific shift override and a 14-day roster horizon. Four onboarding candidates demonstrate in-progress, pending-approval, returned and completed lifecycle states with required/optional task and document checklist evidence; only the completed case receives an effective-dated organization placement and salary profile. New-hire login provisioning is intentionally not fabricated.

## 2. Demo accounts

All accounts use the shared demo-only password:

`DemoOnly!2026`

| Login | Role / purpose |
|---|---|
| `demo.admin` | Tenant administrator; organization and authorization setup |
| `demo.hr` | HR manager; attendance review, corrections, overtime verification and payroll |
| `demo.finance` | Finance reviewer |
| `demo.emp001` | Production HOD / employee |
| `demo.emp002`–`demo.emp004` | Production employees |
| `demo.emp005` | Fabrication HOD / employee |
| `demo.emp006`–`demo.emp007` | Fabrication employees |
| `demo.emp008` | Quality HOD / employee |
| `demo.emp009` | Quality employee |
| `demo.emp010` | Stores HOD / employee |
| `demo.emp011` | Production shift operator with an individual night-shift assignment |

The four department approval accounts are `demo.emp001`, `demo.emp005`, `demo.emp008` and `demo.emp010`. They are Operator-role employee accounts and act as the configured HOD logins in their respective departments. Four onboarding candidate employee records are intentionally not linked to login accounts because P1.1 does not provision user credentials.

Active staff codes use `DEMOA-001`–`DEMOA-011` in Alpha and `DEMOB-001`–`DEMOB-011` in Beta. Onboarding-only employee records use `DEMOA-ONB-001`–`DEMOA-ONB-004` and `DEMOB-ONB-001`–`DEMOB-ONB-004`.

## 3. Included HR scenarios

| Area | Seeded examples |
|---|---|
| Organization | Main branch and manufacturing plant; Production, Fabrication, Quality and Stores; manager hierarchy |
| Shift catalog | Day, Evening, Night and General shifts; unpaid meal breaks |
| Assignment engine | Department defaults plus employee-specific night-shift override |
| Roster | 14-day schedule horizon, weekly-off outcomes, holiday and working-day examples |
| Attendance reports | Current-month historical daily summaries plus today's varied attendance scenarios |
| Source reconciliation | Open discrepancy, resolved discrepancy and false-positive discrepancy |
| Corrections | Submitted, returned, applied and rejected requests; applied correction has an actual source-event supersession link |
| Overtime | Calculated candidate, awaiting HOD approval, awaiting HR verification and HR-verified candidate |
| Compensatory leave | Earned-credit ledger example after synthetic HR verification |
| Leave | Casual, sick and unpaid leave types; balances; pending, approved and rejected requests |
| Payroll preparation | Salary profiles and legacy daily attendance history to support payroll preview and attendance counters |
| Employee onboarding (P1.1) | Four cases: in-progress, pending approval, returned and completed; 15 checklist items total; document evidence references; optional checklist waiver |

No payroll run is pre-seeded. HR can prepare a draft payroll preview during the walkthrough. Once any payroll run exists, including a draft, the seeder refuses to re-run so it cannot alter attendance or master data underneath payroll.

PF/PT/TDS values are illustrative manual configuration only. They are not a certified statutory calculation or suitable for real payroll.

## 4. Provisioning prerequisites

Use two **different, dedicated, disposable PostgreSQL tenant databases**. Do not point either tenant secret at an existing company database.

Set these environment variables in the backend execution environment:

- `CONTROL_DATABASE_URL`: control-plane database connection.
- `TENANT_DB_URL_NEXORA_HR_DEMO_ALPHA`: database URL for Alpha.
- `TENANT_DB_URL_NEXORA_HR_DEMO_BETA`: database URL for Beta.
- `ENVIRONMENT`: must not be `production`.
- `SECRET_PROVIDER`: normally `environment` for local/demo use.

The actual connection strings belong in local environment or the deployment secret store; do not commit them to Git or paste them into project documents.

## 5. Run the seeder

Run commands from the `backend` directory.

First, inspect the intended tenant configuration:

```bash
python -m app.hr_demo_seed --dry-run
```

The dry run prints tenant codes and secret-reference names. It does not connect to or modify any database.

After confirming both connection strings point to separate, disposable demo databases:

```bash
python -m app.hr_demo_seed --apply
```

For a tenant code not yet registered in the control plane, the command registers the tenant and the existing provisioning service runs its Alembic migration chain. An already-registered tenant must already be `ready` and migrated to the current tenant schema head; this command does not fleet-migrate existing tenants. It then seeds each tenant database.

The command prints the resulting counts and the shared demo password. Select the appropriate company/tenant code at login to switch between Alpha and Beta.

## 6. Safety and reset rules

- Production environment is explicitly rejected.
- The two configured tenant URLs must resolve to different databases.
- Existing non-demo employee, user or branch records cause the seed to stop.
- Existing ERP/customer records (parties, products, raw materials, purchase orders, production orders, invoices or Finance journals) cause the seed to stop.
- The company settings must identify a demo company.
- Any existing payroll run, including a draft preview, causes the seed to stop.
- The first seed stores its synthetic as-of date in the tenant-local workforce policy. Later-day reruns reuse that original date and stable source references, so they do not create overlapping assignments or shift the demo cases.
- Any existing payroll run, including a draft preview, causes the seed to stop.
- Four onboarding cases are seeded with no employee login accounts for the prospective joiners.
- The seeder never deletes or resets ERP records. Do not use `python -m app.seed --reset-demo` as an HR demo reset.
- This dataset uses synthetic names and illustrative salary amounts. Do not substitute actual employee, identity, bank or statutory payroll data.

To start from a clean state after the demo has been used, create fresh disposable tenant databases and fresh tenant registrations using an approved environment reset procedure. Do not delete tenant records or drop databases from this script.

## 7. Suggested walkthrough

1. Log in as `demo.admin` and inspect branches, employee organization assignments and role grants.
2. Switch to `demo.hr`; open shift catalog, assignments and roster.
3. Inspect current-month attendance history and today's attendance summary/event timelines.
4. Open the anomaly queue: an open anomaly is associated with employee 002, a resolved example with employee 005 and a false-positive example with employee 010.
5. Open correction requests: employee 003 submitted, employee 005 returned, employee 006 applied and employee 008 rejected.
6. Open overtime: employee 004 is an unsubmitted candidate, employee 007 awaits HOD approval, employee 009 awaits HR verification, and employee 011 is HR-verified.
7. Log in as an employee to inspect own roster, attendance summary, correction history and leave requests.
8. Log in as the configured department HOD to inspect the assigned overtime/approval queue.
9. Return to HR and prepare a payroll preview. Check attendance and blocking/warning data before proceeding; do not finalize synthetic payroll as if it were real payroll.
10. Review daily/monthly/shift-wise attendance, overtime, exception and roster coverage reports and exports.

## 8. Implementation and verification status

- Seeder: `backend/app/hr_demo_seed.py`.
- Automated tests: `backend/tests/test_hr_demo_seed.py`.
- Seeder command safety and two-tenant repeatability are covered by tests.
- The database-backed `--apply` step has not been run in this repository session because actual disposable tenant connection settings have not been configured. Do not interpret merged code or passing unit tests as proof that the two remote demo databases have already been provisioned.
