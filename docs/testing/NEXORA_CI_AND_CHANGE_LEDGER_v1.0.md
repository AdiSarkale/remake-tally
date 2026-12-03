# Nexora CI Test & Change Ledger

**Document ID:** NEX-CI-LOG-001  
**Version:** 1.0  
**Status:** Active; append-only verification history  
**Repository:** `AdiSarkale/remake-tally`  
**Tracked branch:** `docs/hr-phase-2-implementation-status`  
**Created:** 30 November 2026

## 1. Purpose

This ledger records code changes made to address CI failures, the workflow runs used to verify those changes, concrete test outcomes, and remaining verification gaps. It is the audit trail for this branch's CI stabilization work.

A green workflow is evidence only for the checks that actually ran. A passing mock-API browser smoke test is not equivalent to live API acceptance; a passing backend suite is not evidence that PostgreSQL provisioning or browser workflows passed.

## 2. Status definitions

| Status | Meaning |
|---|---|
| PASS | Workflow/job completed successfully on the recorded commit |
| FAIL | Workflow/job completed with a failing conclusion |
| IN PROGRESS | GitHub Actions has started but has not completed |
| NOT RUN | No execution evidence is available |
| BLOCKED | Execution could not proceed because a prerequisite failed |

## 3. Workflow coverage

The current `Minitally CI` workflow (`.github/workflows/production-ci.yml`) runs these checks:

1. Backend dependency installation, `pytest -q`, and backend compilation.
2. PostgreSQL 16 control-plane migrations, tenant migrations, and PostgreSQL tenant provisioning lifecycle tests.
3. Frontend dependency installation, TypeScript typecheck, production build, Playwright installation, mock-API browser smoke, and live FastAPI + SQLite HR browser acceptance.

Separate workflows also run the backend test suite and backend tenant-isolation checks. Their outcomes are recorded independently below; do not count duplicate push and pull-request runs as separate test coverage.

## 4. Failure investigation — 30 November 2026

### Failing baseline

| Item | Evidence |
|---|---|
| Commit under test | `d2e7a4a626c219ae20e21c439d8276e23d87c1be` |
| Minitally CI (PR run) | [Run #1031 / 46409426876](https://github.com/AdiSarkale/remake-tally/actions/runs/46409426876) — FAIL |
| Backend Tests | [Run #1781 / 46409426855](https://github.com/AdiSarkale/remake-tally/actions/runs/46409426855) — PASS |
| Backend tenant isolation | [Run #945 / 46409426789](https://github.com/AdiSarkale/remake-tally/actions/runs/46409426789) — PASS |
| Failing job/step | `frontend` → `Verify P0.1-11 HR workflows against live FastAPI + SQLite` |
| Failure | Shift-assignment POST returned HTTP 403 instead of 201 |

**Observed error**

```text
Shift assignment POST failed:
{"detail":"Scoped access cannot create or view a global department default"}

403 !== 201
```

The mock-API browser smoke, frontend typecheck/build, backend pytest/compile, and PostgreSQL migration/provisioning jobs passed on that run. The live API acceptance step failed while creating a department-level shift assignment.

### Root cause

The live acceptance server fixture in `backend/scripts/hr_p0_11_live_api_server.py` states that its seeded Admin must have tenant-wide grants for the workflows under test. Its grant list included `hr.employees.read` but omitted `hr.employees.update`.

The shift-assignment endpoint intentionally applies employee data-scope checks to department-level assignments. When the acceptance Admin had only restricted employee-update scope, the endpoint correctly refused a global department default. The corresponding backend regression test, `test_branch_scoped_user_can_only_create_department_default_for_fully_scoped_branch`, explicitly protects this behavior.

**Security decision:** preserve the endpoint's restriction. Do not weaken backend scope enforcement to make the acceptance test pass.

## 5. Change ledger

| Date | Commit | File | Change | Reason |
|---|---|---|---|---|
| 30 Nov 2026 | [`c4f22a8`](https://github.com/AdiSarkale/remake-tally/commit/c4f22a893d81ae46574bde2f2726c7c6570dcfca) | `backend/scripts/hr_p0_11_live_api_server.py` | Added `("employees", "update")` to the live acceptance Admin's tenant-wide grant seed. | Align the fixture with its stated tenant-wide Admin role and the route's existing scope contract; retain production authorization behavior. |

No production authorization endpoint or permission-scope rule was loosened in this fix.

## 6. Verification runs after the correction

All runs below target commit `c4f22a893d81ae46574bde2f2726c7c6570dcfca`.

| Workflow | Run | Status at ledger creation | Link |
|---|---:|---|---|
| Minitally CI (push) | #1032 / 46410938886 | PASS | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/46410938886) |
| Minitally CI (pull request) | #1033 / 46410947988 | PASS | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/46410947988) |
| Backend Tests (push) | #1782 / 46410938922 | PASS | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/46410938922) |
| Backend Tests (pull request) | #1783 / 46410947759 | PASS | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/46410947759) |
| Backend tenant isolation (pull request) | #946 / 46410948074 | PASS | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/46410948074) |

The push and pull-request runs are duplicate triggers for the same commit. Use the pull-request run as the primary review record and retain the push run as trigger history.

**Verification result:** the correction is CI-verified on code commit `c4f22a893d81ae46574bde2f2726c7c6570dcfca`. Both full Minitally CI triggers completed successfully, including the live HR API acceptance step. The separate Backend Tests and Backend tenant-isolation runs also passed.

## 7. Ongoing entry template

Append one row per meaningful code change and one result entry for each verification cycle. Do not rewrite prior failures; mark them superseded by a later passing run while preserving their evidence.

### Change entry

| Date | Commit | Files | Change summary | Failure/requirement addressed |
|---|---|---|---|---|
| YYYY-MM-DD | `<sha>` | `<paths>` | <change> | <reason> |

### CI result entry

| Commit | Workflow/run | Job and step | Result | Test counts / failure details | Follow-up |
|---|---|---|---|---|---|
| `<sha>` | <workflow + run URL> | <job / step> | PASS / FAIL | <counts or exact error> | <next action> |

## 8. Governance

- Keep this ledger in the tracked branch alongside the implementation it verifies.
- Record exact commit SHAs and GitHub Actions run links; avoid unsupported statements such as “all tests pass.”
- Distinguish backend unit tests, tenant isolation, PostgreSQL integration/provisioning, frontend static/build checks, mock browser smoke, and live API acceptance.
- Record skipped tests, warnings, manually verified behavior, and unrun checks separately.
- A code change made after a passing run requires a new relevant CI run before that change can be called verified.
- This ledger does not authorize merging PR #27 or merging the branch into `main`.

## 9. Verification outcome — 30 November 2026

**Verified on code commit `c4f22a8`.**

### Full Minitally CI — PASS

Primary review run: [Minitally CI #1033 / 46410947988](https://github.com/AdiSarkale/remake-tally/actions/runs/46410947988). The duplicate push run [#1032 / 46410938886](https://github.com/AdiSarkale/remake-tally/actions/runs/46410938886) also passed.

| Check | Result / evidence |
|---|---|
| Backend pytest | **211 passed, 5 skipped, 7 warnings** (61.58 seconds) |
| Backend compile | PASS — `python -m compileall -q backend/app` |
| PostgreSQL client compatibility | PASS |
| Control-plane migrations | PASS |
| Tenant migrations | PASS |
| PostgreSQL tenant provisioning lifecycle | PASS |
| Frontend TypeScript typecheck | PASS |
| Frontend production build | PASS |
| Playwright mock-API browser smoke | PASS — Operator self-service, HR workflows, Admin access control and Finance ledger |
| Playwright live HR API acceptance | PASS — login, roster, attendance summary/raw events, corrections, daily/monthly reports, supervisor view, shift/break edits and department assignment |

The original failing operation now returned the expected successful response; the live test printed:

```text
P0.1-11 LIVE API acceptance passed: login, roster, summary/events, corrections,
daily/monthly reports, supervisor view, shift/break edits, and department assignment.
```

### Independent workflows — PASS

- [Backend Tests #1783 / 46410947759](https://github.com/AdiSarkale/remake-tally/actions/runs/46410947759): PASS (pull-request trigger).
- [Backend Tests #1782 / 46410938922](https://github.com/AdiSarkale/remake-tally/actions/runs/46410938922): PASS (push trigger).
- [Backend tenant isolation #946 / 46410948074](https://github.com/AdiSarkale/remake-tally/actions/runs/46410948074): PASS.

### Non-blocking warnings

The backend suite reported seven warnings, including Pydantic configuration deprecation, Python `crypt` deprecation from Passlib, ReportLab AST deprecation, FastAPI `on_event` deprecation, and `datetime.utcnow()` deprecation in the leave route. These did not fail CI and should be handled as separate cleanup work. GitHub also emitted a Node 20 action-runtime deprecation warning; this is not an application test failure.

### Current verdict

**PASS — the original repeated Minitally CI failure is fixed and verified on `c4f22a8`.** The code SHA tested by CI is `c4f22a893d81ae46574bde2f2726c7c6570dcfca`. This ledger was updated afterward in a documentation-only commit; no application code changed after the tested SHA.

PR #27 remains open and unmerged. No merge to `main` has been performed.


---

## 10. P1.1 Employee Onboarding — implementation and CI cycle (3 December 2026)

**Tracked branch:** `docs/hr-phase-2-implementation-status`  
**PR:** [#27 — existing HR integration PR](https://github.com/AdiSarkale/remake-tally/pull/27) — remains open and unmerged.  
**Latest code commit recorded for this cycle:** `d484e79c72547800680aa3682e153615d0864d9e`.

### Changes made

| Area | Files | Change |
|---|---|---|
| Specification | `docs/NEXORA_HR_P1.1_ONBOARDING_SPEC_v1.0.md` | Scope, state model, data fields, APIs, permission model, acceptance criteria and explicit exclusions |
| Persistence | `backend/app/modules/hr/onboarding_models.py`, `backend/alembic/versions/hr_onboarding_029.py`, `backend/app/models.py` | Onboarding case/checklist tables and exact HR/Admin grants; migration follows revision 028 |
| API | `backend/app/modules/hr/onboarding_schemas.py`, `backend/app/api/routes/hr_onboarding.py`, `backend/app/main.py` | Tenant-local create/read/checklist/submit/approve/return/cancel routes with scope checks and audit |
| Frontend | `frontend/src/components/hr-onboarding-panel.tsx`, `frontend/src/routes/_app.hr.tsx`, `frontend/src/lib/api/types.ts` | HR Onboarding tab, starter checklist, document reference, approval/return/cancel actions |
| Tests | `backend/tests/test_hr_onboarding.py`, `backend/tests/test_hr_permissions.py` | Lifecycle, validation, scope, self-approval, placement and tenant separation tests; migration-head assertion |

### Failure found and correction

The first backend test run reported **1 failed, 217 passed, 5 skipped, 7 warnings**. The failing test attempted to submit a newly created onboarding case while its required checklist items were still pending. The API correctly rejected the submission with HTTP 409. The test was corrected to complete task items and provide document evidence references before submitting; production validation was not weakened.

A further authorization review found that checking only the employee's current branch could allow a branch-scoped user to propose a placement in another branch. The backend guard now evaluates the proposed onboarding placement against the caller's configured scope, and a regression test covers an employee already visible in Branch A being proposed for Branch B.

### Verification runs for code commit `d484e79c`

| Workflow | Run | Status when recorded | Link |
|---|---:|---|---|
| Minitally CI (pull request) | #1068 / 47070034691 | QUEUED | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/47070034691) |
| Backend Tests (pull request) | #1814 / 47070034765 | QUEUED | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/47070034765) |
| Backend tenant isolation (pull request) | #963 / 47070034817 | QUEUED | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/47070034817) |
| Minitally CI (push) | #1067 / 47070027035 | QUEUED | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/47070027035) |
| Backend Tests (push) | #1813 / 47070027091 | QUEUED | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/47070027091) |

These runs are duplicate push/pull-request triggers for the same code SHA. Use the pull-request runs as the review evidence.

**Verification status: PENDING.** No P1.1 CI pass is claimed yet. After the runs complete, append their actual conclusions, test counts, migration/provisioning outcome, frontend build, Playwright/browser result and any warnings. Do not overwrite this failure history.

### Acceptance boundaries still open

- Real-tenant/manual owner walkthrough.
- Configurable approver resolution through a reusable Core workflow engine (not present in the inspected repository).
- Actual document upload and governed document lifecycle (P1.2 / shared Document Management).
- Future integration with employee account provisioning, employee separation and full/final settlement.



---

## 11. P0.1 scope preservation and latest CI verification — 3 December 2026

**Verified branch head:** `3772dfeadafb31d463bba8900ed1122242afc0e0`  
**Tracked branch:** `docs/hr-phase-2-implementation-status`  
**Existing PR:** [#27](https://github.com/AdiSarkale/remake-tally/pull/27) — open and unmerged.

### Complete P0.1 subtopic index

The approved [P0.1 Architecture & MVP Implementation Specification v1.0](../NEXORA_HR_P0.1_ARCHITECTURE_SPECIFICATION_v1.0.md), Section 19, defines 13 work packages. All are retained; P1.1 onboarding does not replace them.

| ID | Subtopic | Scope retained in the implementation tracker |
|---|---|---|
| P0.1-00 | Baseline verification | AUD-05–AUD-08, timezone/DELETE fixes, employee branch/team scope and employment-period payroll counters |
| P0.1-01 | Schema/migrations | Shift/break/assignment/roster/workforce policy schema, then raw attendance/import/anomaly/correction/overtime/comp-leave/payroll snapshot persistence |
| P0.1-02 | Shift catalog | Shift types and break-rule catalog, CRUD, validation, exact grants and audit |
| P0.1-03 | Assignment engine | Department defaults, employee overrides, effective dates, conflicts, branch constraints and successor/end lifecycle |
| P0.1-04 | Roster engine | Idempotent generation, roster states, date overrides, payroll freeze and immutable override history |
| P0.1-05 | Timezone engine | Branch timezone/tenant fallback, overnight boundaries, UTC and DST safety, branch-aware import context |
| P0.1-06 | Attendance event intake | Manual, employee and Excel raw events/import batches, idempotency, atomicity and legacy compatibility |
| P0.1-07 | Reconciliation | Tenant margin/policy, source comparison, anomaly queue, scoped resolution and false-positive decisions |
| P0.1-08 | Attendance summary/correction | Daily projection/revisions, missing-punch/sequence exceptions, reviewed correction and source-event supersession |
| P0.1-09 | Overtime | Candidate calculation, supervisor approval, HR verification and comp-leave/payable gating |
| P0.1-10 | Payroll integration | Shift-aware readiness, divisor safety, daily snapshots, exception blocking, supersession and Finance integrity |
| P0.1-11 | Reports/UI | Roster/attendance/overtime/exception views, employee self-service, supervisor/team reports and shift/assignment UI |
| P0.1-12 | Release hardening | Authorization, tenant isolation, audit, migrations, CI, browser acceptance and documentation |

### CI evidence — current branch head

| Workflow | Run | Result |
|---|---:|---|
| Minitally CI (pull request) | #1097 / 47071629398 | **PASS** — [run](https://github.com/AdiSarkale/remake-tally/actions/runs/47071629398) |
| Backend Tests (pull request) | #1839 / 47071629099 | **PASS — 220 passed, 5 skipped, 7 warnings** — [run](https://github.com/AdiSarkale/remake-tally/actions/runs/47071629099) |
| Backend tenant isolation (pull request) | #977 / 47071629116 | **PASS — 220 passed, 5 skipped, 7 warnings** — [run](https://github.com/AdiSarkale/remake-tally/actions/runs/47071629116) |

Minitally CI job-level evidence:

- Backend suite: **220 passed, 5 skipped, 7 warnings**.
- PostgreSQL tenant migration/provisioning lifecycle: **5 passed, 4 warnings**.
- Frontend TypeScript typecheck: PASS.
- Frontend production build: PASS.
- Playwright mock-API browser smoke: PASS (Operator self-service, HR workflows, Admin access control and Finance ledger).
- Live P0.1-11 HR API/browser acceptance: PASS — login, roster, attendance summary/raw events, corrections, daily/monthly reports, supervisor view, shift/break edits and department assignment. Output: `P0.1-11 LIVE API acceptance passed`.

### Verification interpretation

- P0.1-00 through P0.1-12 remain individually tracked. Green CI does not imply every item is fully closed or owner-accepted; the package table in the implementation tracker records the current evidence and remaining acceptance boundaries.
- P0.1-10 has passing integration/regression CI; business acceptance remains separate.
- P0.1-11 has a passing live-browser acceptance slice for the workflows listed above; do not infer untested screens from that result.
- P0.1-12 has passing current integration verification; owner release sign-off and PR merge remain outstanding.
- P1.1 onboarding is a separate next-phase lifecycle package. It must not cause any P0.1 work package to disappear from the tracker.
- This documentation update does not merge PR #27 or merge the integration branch into `main`.


---

## 12. P0.1-11 two-tenant HR and P1.1 onboarding demonstration dataset — 3 December 2026

**Branch:** `docs/hr-phase-2-implementation-status`  
**Code/test commit:** `e90a99f4130d0dd938d8e42d56bfb8175e5e1f1f`  
**PR:** [#27](https://github.com/AdiSarkale/remake-tally/pull/27) — remains open and unmerged.

### Added

- `backend/app/hr_demo_seed.py` — dedicated `--dry-run` / `--apply` seeder for two independent tenant databases. It does not use or modify the generic ERP demo reset.
- `backend/tests/test_hr_demo_seed.py` — isolated two-database seed, employee/login linkage, P0.1 and onboarding scenario states, later-day repeatability, unrelated ERP/Finance data rejection, payroll-preview refusal and physical database target comparison tests.
- `docs/testing/NEXORA_HR_TWO_TENANT_DEMO_DATASET_GUIDE_v1.0.md` — tenant configuration, demo logins, scenario index, invocation and safety instructions.

### Dataset shape

| Per tenant | Seeded quantity |
|---|---:|
| Employee records | 15 (11 active staff + 4 onboarding employees) |
| Login accounts | 14 (11 linked employee accounts + Admin + HR + Finance) |
| Employee-linked accounts for onboarding candidates | 0 (intentionally not provisioned by P1.1) |
| Branches | 2 |
| Departments | 4 |
| Shift types | 4 |
| Roster horizon | 14 calendar days |
| Leave types / requests | 3 / 3 |
| Attendance correction states | submitted / returned / applied / rejected |
| Overtime states | candidate / submitted / supervisor-approved / HR-verified |
| Source anomaly states | open / resolved / false-positive |
| Onboarding cases | 4 (in progress / pending approval / returned / completed) |
| Onboarding checklist items | 15 |

The dataset also includes current-month attendance history, import batch/source records, employee skills, salary profiles, effective-dated organization and shift assignments, break rules, workforce/overtime policy versions, supervisor/HOD links, leave balances, compensatory-leave credit and payroll-preview attendance inputs. No payroll run is pre-created; HR can prepare a draft preview during the walkthrough.

### Safety

- Production and `prod` environments are refused.
- Tenant URL targets are compared by backend/host/port/database, independent of credentials and URL options.
- Both tenant databases must be distinct; non-demo users/employees/branches, unrelated ERP/customer/Finance master or transaction records, or any existing payroll run (including a draft preview) stop the seed.
- The first seed's as-of date is persisted in the tenant-local workforce policy and reused on later-day reruns. Legacy seed policies without that marker are rejected rather than guessed.
- Any existing payroll run, including a draft, blocks reseeding; this prevents a payroll preview from becoming stale underneath the operator.
- Seeded data is synthetic; no real employee/identity/bank data is used. Four onboarding candidates intentionally have no login credentials.

### Verification state

- Earlier green baseline at commit `80b4ae8ec6a26337acab4c024f0bd313c5da2997`: Backend Tests #1848 / run `47174850027` **PASS — 223 passed, 5 skipped, 7 warnings**; Backend tenant isolation #982 / run `47174850085` **PASS**; Minitally CI #1108 / run `47174849942` **PASS**, including PostgreSQL tenant migration/provisioning, frontend typecheck/build, mock browser smoke and live P0.1-11 browser acceptance.
- The cross-day as-of anchor and expanded P1.1 onboarding scenarios were added after that baseline.
- Latest checks for the expanded dataset at the time of this ledger update: Backend Tests #1849 / run `47177144286`, Minitally CI #1111 / run `47177144403`, Backend tenant isolation #983 / run `47177144290` — **QUEUED / not yet verified**. Do not interpret the earlier green baseline as verification of these later changes.

### Provisioning boundary

Automated tests seed two separate in-memory SQLite databases. They do **not** provision the two remote demo tenant databases. The `--apply` command has not been executed because dedicated disposable tenant database URLs and control-plane credentials were not configured in this session. Database provisioning must be separately evidenced.

**P0.1-11 and P1.1 are not thereby marked complete.** This dataset supports their screen/API testing and owner walkthrough; remaining UI acceptance, business acceptance and release sign-off remain separate gates.



---

## 13. HR demo login and database verification reference — 4 December 2026

**Reference:** [Nexora HR Demo Login and Database Verification Reference v1.0](NEXORA_HR_DEMO_LOGIN_AND_DATABASE_REFERENCE_v1.0.md)

Added a practical lookup document for the two-tenant HR demo. It records:

- Exact login company codes, shared demo password, account usernames and application roles.
- All 11 login-linked employee records, department/HOD mappings, reporting managers and the four onboarding-only employee records with no logins.
- Branch, department, shift, break-rule, leave and policy identifiers.
- Attendance source discrepancy, correction, overtime, leave and onboarding scenario-to-employee mapping.
- Test-backed expected per-tenant record counts and read-only PostgreSQL queries for control-plane tenant readiness, login accounts, employee links, organization assignments, shift/roster, attendance, corrections, overtime, leave, onboarding and payroll.
- A clear distinction between expected test counts and a live database snapshot; remote tenant provisioning remains an independent step.

The SQL examples are read-only and intentionally do not select password hashes, access tokens or secret values. The reference is linked from the main [Two-Tenant Demo Dataset Guide](NEXORA_HR_TWO_TENANT_DEMO_DATASET_GUIDE_v1.0.md).

**Verification boundary:** Adding the reference document does not provision either tenant database and does not change P0.1-11 acceptance status.


---

## 14. Current branch-head verification — 4 December 2026

**Repository:** `AdiSarkale/remake-tally`  
**Branch:** `docs/hr-phase-2-implementation-status`  
**CI-tested application-code SHA:** `c5ac383afcb4b982d1295912c38ab632d685cd56`  
**Relevant P1.1 onboarding implementation/test commit:** `d484e79c72547800680aa3682e153615d0864d9e`  
**Integration PR:** [#27](https://github.com/AdiSarkale/remake-tally/pull/27) — open, draft and unmerged into `main`.

The following pull-request checks completed successfully on the CI-tested application-code SHA (GitHub run timestamps: 3 December 2026 UTC; 4 December 2026 India local date). The subsequent tracker/ledger commits changed only these Markdown documents; they did not change backend or frontend code:

| Workflow | Result | Evidence |
|---|---|---|
| Backend Tests | **PASS — 224 passed, 5 skipped, 7 warnings** | [Run 47179464387](https://github.com/AdiSarkale/remake-tally/actions/runs/47179464387) |
| Minitally CI — backend job | **PASS — 224 passed, 5 skipped, 7 warnings** | [Run 47179464439](https://github.com/AdiSarkale/remake-tally/actions/runs/47179464439) |
| Minitally CI — PostgreSQL migrations | **PASS — 5 passed, 4 warnings** | Same run; control-plane and tenant migrations plus tenant provisioning lifecycle passed. The tenant migration advanced through `hr_onboarding_029`. |
| Minitally CI — frontend job | **PASS** | Same run; frontend TypeScript typecheck and production build passed. |
| Minitally CI — browser/API | **PASS for P0.1-11 scope** | Same run; mock-API smoke and live FastAPI + SQLite acceptance passed for login, roster, attendance summaries/events, corrections, daily/monthly reports, supervisor view, shift/break edits and department assignment. |
| Backend tenant isolation | **PASS — 224 passed, 5 skipped, 7 warnings** | [Run 47179464614](https://github.com/AdiSarkale/remake-tally/actions/runs/47179464614) |

### Interpretation and limits

- These checks validate the application-code snapshot at the stated SHA, including the onboarding migration and backend tests. The later status/ledger commits are documentation-only. They do not mean the branch has been merged into `main` or deployed.
- The live browser/API acceptance is specifically the P0.1-11 attendance/roster/reporting slice. No dedicated P1.1 onboarding UI/browser walkthrough is evidenced by this CI cycle.
- P1.1 backend tests cover onboarding lifecycle, required checklist enforcement, evidence references, reasons, self-approval denial, branch/data-scope checks, placement overlap, exact grants and tenant database separation.
- P1.1 still uses explicit Admin/HR approval grants and distinct requester/reviewer enforcement. A reusable tenant-configurable Core workflow/approver engine is not present in the inspected repository.
- The onboarding checklist stores a document evidence reference only. Actual binary upload, governed access, versioning and retention are not implemented in P1.1; these belong to the P1.2 Employee Documents / shared Document Management work.
- The two synthetic demo tenant databases have **not** been remotely provisioned. Seeder tests use isolated databases; the `--apply` command has not been run because dedicated disposable database targets and control-plane credentials were not configured.
- PR #27 has no submitted review records at this snapshot and remains open/draft. Do not merge it without the separately required owner/contributor approval.

### Non-blocking warnings observed

- Pydantic class-based configuration deprecation.
- `passlib` / Python `crypt` deprecation and ReportLab `ast.NameConstant` deprecation.
- `datetime.utcnow()` deprecation in the leave route.
- Recharts 2.x maintenance/deprecation warning.
- GitHub Actions warning that actions targeting Node.js 20 are being run under Node.js 24.

These warnings did not fail the recorded CI runs. Track the application deprecations for planned cleanup; do not confuse them with test failures.
