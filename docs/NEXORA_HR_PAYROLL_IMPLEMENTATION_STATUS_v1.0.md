# Nexora HR & Payroll — Implementation Status and Next Work

**Document ID:** NEX-HR-STATUS-001  
**Version:** 1.37  
**Status:** Active implementation tracker  
**Baseline:** 9 November 2026  
**Last status update:** 4 December 2026  
**Integration branch:** `docs/hr-phase-2-implementation-status`  
**Latest CI-verified application-code SHA:** `c5ac383afcb4b982d1295912c38ab632d685cd56` (subsequent commits on this branch update tracking documents only)  
**Integration PR:** [#27](https://github.com/AdiSarkale/remake-tally/pull/27) — open, not merged into `main`  
**Audience:** GodlyKO and Adi Sarkale  
**Purpose:** One shared reference for completed HR/Payroll work, remaining gaps, implementation decisions, ownership, and verification. Both project contributors should read this before changing HR, Payroll, authorization, or related data models.
**Approved product decisions:** [Nexora HR — Final Product Decision Register v1.0](NEXORA_HR_DECISION_REGISTER_v1.0.md) — records 39 initial decisions, 8 follow-up clarifications, accepted dependencies and post-MVP deferrals.  
**P0.1 architecture:** [Nexora HR — P0.1 Architecture & MVP Implementation Specification v1.0](NEXORA_HR_P0.1_ARCHITECTURE_SPECIFICATION_v1.0.md) — approved design authority. The full P0.1 work breakdown P0.1-00 through P0.1-12 is preserved in Section 12 below; P0.1 implementation and verification state is tracked separately from P1.1 employee lifecycle work.

> This is an implementation tracker, not a claim that every planned capability is complete. “Merged” means present in the repository baseline; it does not mean this document independently reran every test or verified production deployment.

---

## 1. Current position

The existing HR foundation and payroll workspace are in place. The next phase is not a rewrite. It is a controlled extension of the current employee, payroll, authorization, and audit foundations.

| Area | Current status | Next action |
|---|---|---|
| Employee master and lifecycle | Implemented in the current baseline | Maintain regression coverage |
| Employee skills and production linkage | Implemented | Preserve cross-module ownership |
| Payroll, attendance, calendar, payslips and leave workflows | Implemented as the current payroll foundation; PF/PT/TDS remain manual/configured and non-certified | Add effective-dated statutory rules only after qualified compliance review |
| Payroll-to-Finance reversal | **Implemented** — linked opposite journal is posted atomically with payroll reversal | Preserve journal linkage and regression coverage |
| Employee onboarding (P1.1) | **First implementation slice present; current branch-head backend, tenant-isolation, PostgreSQL migration/provisioning and frontend CI passed.** | Complete dedicated onboarding browser/manual acceptance and owner review; confirm the bounded HR/Admin approval model or specify configurable Core workflow integration. |
| Attendance events/reconciliation/summary | **P0.1-05–10 implemented; backend tests and tenant isolation pass on the 3 December integration head.** | P0.1-11 initial reports/UI slice is implemented and live-browser accepted for roster, attendance summaries/events, corrections, daily/monthly reports, supervisor overview, shift/break edits and department assignment. Package-level owner acceptance remains pending. |
| P0.1 shift foundation | **Schema, resolver, shift catalog and break-rule APIs/UI, assignment APIs/UI, roster generation/override and roster read/self-service APIs/UI are present.** | Preserve effective-dated assignments, idempotent roster generation, immutable override history and branch/tenant timezone behavior; keep end-to-end acceptance coverage. |
| Audit service integration | Implemented for the covered HR/P1 events | Expand the event catalogue as new capabilities are added |
| Branch/team data scopes | **Implemented and extended to attendance read/write/import with historical effective-date checks** | Continue applying scope checks to every new HR/attendance endpoint; no legacy auto-backfill |
| Granular feature/action authorization | **Exact route grants enforced; legacy wildcard fallback retired in migration 015** | Review and approve narrower role-specific access profiles; add explicit grants for every new protected route |
| Automatic leave accrual | **Implemented for monthly and monthly-prorated policies** | HR triggers each accrual period; background scheduling and annual-upfront automation remain out of scope |
| Statutory payroll jurisdiction | **PF/PT/TDS remain manual; no certified statutory ruleset** | Implement only after jurisdiction/effective-date model and qualified compliance review |

## 2. Completed work in the current repository baseline

The following capabilities are present in the repository's merged implementation history.

### 2.1 Employee / HR foundation

- Tenant-scoped employee master and employee-type definitions.
- Backend-generated employee codes with configurable patterns and numbering.
- Employee details editing without allowing employee-code changes.
- Employee activation/deactivation with historical records retained.
- Employee skills used by production assignment workflows.
- Employee master and lifecycle API ownership placed under the HR domain rather than Manufacturing.
- Joining date and optional end date on employee records.
- New employee creation requires a joining date; an end date cannot precede it.
- Legacy employees with unknown joining dates remain explicitly unknown; migration does not invent employment history.
- Employee deactivation is blocked when unfinished production operations remain assigned.
- Tenant-isolation, lifecycle, and payroll-readiness regression coverage has been added.

### 2.2 Payroll foundation

- Annual salary profiles and salary-component breakdown.
- Configurable salary counting modes: working days, calendar days, or fixed monthly days.
- Configurable weekly offs and editable holiday/week-off calendar overrides.
- Month-wise daily attendance.
- Excel attendance template and validated attendance import.
- Payroll preview and finalized monthly payroll snapshots.
- Downloadable PDF payslips for finalized payroll periods.
- Payroll audit events for covered salary, calendar, attendance, import, finalization, and payslip operations.
- Mid-month joining/end-date proration for monthly gross and configured PF/PT/TDS deductions.
- Attendance and overtime outside the employee's employment period are excluded from payroll calculations.
- Tenant-level IANA timezone setting, defaulting to `Asia/Kolkata`; attendance punches are interpreted in tenant-local time and stored in UTC.

### 2.3 Shared platform work used by HR

- Tenant-specific database context and tenant isolation.
- Centralized Core audit event service for the covered P1 changes.
- Backend authorization guards for module/area access.
- Dedicated HR role exists in the current role model; HR access remains separate from Finance and Settings/system administration.
- HR and payroll routes enforce HR access for protected management operations.
- P0 adds persisted role/module/feature/action/data-scope grants, explicit employee-account links, branch/site records, effective-dated reporting assignments, leave workflows and an accrual ledger.
- P0 adds payroll preparation, separate approval, finalization, locking, reversal and Finance journal posting safeguards.

### 2.4 Contributor history / attribution

This section records repository contribution history so both contributors can see the work already carried out. It is not a ranking of contribution.

| Contributor | Merged work referenced here | Evidence |
|---|---|---|
| **Adi Sarkale** | Payroll backend and frontend phases: salary profiles, attendance, calendar, payroll snapshots, Excel import/template, payslips, payroll UI and tests | PR [#16](https://github.com/AdiSarkale/remake-tally/pull/16) |
| **GodlyKO** | Consolidated P1 work: HR-owned employee lifecycle, employment dates, payroll employment-period safeguards, tenant timezone, centralized audit integration, deactivation safeguards and regression tests | PR [#24](https://github.com/AdiSarkale/remake-tally/pull/24) |
| **Both contributors** | Continue from the reviewed integration branch and coordinate follow-up work through reviewed branches/PRs | PR [#28](https://github.com/AdiSarkale/remake-tally/pull/28), merged into the PR #27 head branch only |

Earlier planning and authorization groundwork should also be reviewed before changing the access model. Do not assume an older closed/unmerged branch is the current source of truth.

---

## 3. Workstream A — Branch and team scopes

**Status: Implemented in P0 integration**

The data model and backend scope enforcement are now present. The implementation uses stable tenant-local branch records and effective-dated employee organization assignments rather than inferring authorization from free-text department fields.

### Implemented data model and APIs

- `hr_branches`: tenant-local branch code, name, address, IANA timezone and active status.
- `employee_org_assignments`: employee, branch, department, reporting manager, `valid_from`, `valid_to`, creator and creation timestamp.
- Admin APIs:
  - `GET/POST /api/v1/authorization/branches`
  - `PUT /api/v1/authorization/branches/{branch_id}`
  - `GET/POST /api/v1/authorization/employee-org-assignments`
- A new assignment closes a prior overlapping open assignment on the day before the new effective date.
- The API rejects self-reporting and reporting cycles and validates branch/manager references.
- Existing employees are deliberately **not auto-assigned**. Admin must create verified assignments; no relationships are fabricated from legacy department/designation text.

### Implemented data scopes

- `tenant`: tenant-wide records.
- `self`: only the employee linked to the authenticated login.
- `department`: employee department relationship.
- `branch`: employees with the same current effective branch assignment.
- `team`: direct and indirect reports through effective-dated manager assignments.

Scope filtering is applied to employee lists and leave balance/request collections. Direct employee mutation and skill routes also enforce the configured employee scope. Missing or ambiguous branch/team relationships fail closed.

### Operational requirements still remaining

1. Admin must configure branch records and employee assignments before granting branch/team-scoped access.
2. Backfill legacy employee relationships only after HR verifies them.
3. Extend the same scope policy to any future employee-backed exports, reports, bulk actions and newly added APIs.
4. Add organization assignment history review/reporting and optional multiple-branch membership only if the business requires it.

### Acceptance checks

- Branch/team grants cannot cross tenant boundaries.
- Team access follows direct and indirect reporting relationships.
- Reassignment changes current scope without rewriting prior assignment or audit history.
- Unlinked users cannot obtain self/branch/team access.
- Employee list, duplicate search, update, status and skills endpoints apply scope checks.

**Status:** Core branch/team data model and employee/leave scope enforcement implemented; operational configuration and broader future endpoint coverage remain ongoing responsibilities.

---

## 4. Workstream B — Granular authorization

**Status: Implemented — exact route grants enforced and legacy wildcard fallback retired**

The P0 implementation adds persisted role grants at module, feature, action and data-scope level.

### Implemented authorization model

`Role → Module → Feature → Action → Data scope`

Persisted grant fields:

- Role
- Module
- Feature
- Action
- Data scope (`tenant`, `self`, `department`, `branch`, `team`)
- Allowed/denied
- Updated by and timestamp

### Implemented components

- `role_permission_grants` with a unique constraint across role/module/feature/action/data-scope.
- `require_permission(module, feature, action, data_scope)` for explicit protected actions.
- Route-level feature/action derivation for module-guarded endpoints; explicit workflow transitions such as approve, prepare, finalize, lock, reverse and cancel are mapped to their action names.
- Each module-guarded route now requires an exact feature/action grant; wildcard fallback is retired.
- Explicit denied grants block the matching route, including where another action on the same feature remains allowed.
- Admin-only APIs to list and upsert role grants.
- Audit events for permission grant creation and changes.
- Admin UI to manage role grants and their data scopes.
- Tenant isolation and regression tests for denial, role boundaries, route action mapping and grant revocation.

### Migration behavior and current boundary

Migration `p0_authz_exact_015` seeds exact feature/action grants for the module-guarded route inventory using the existing role-to-module access matrix, then removes legacy `feature='*' / action='*'` grants. The backend route guard no longer falls back to wildcard access: an unregistered route/action fails closed. Existing explicit grants (including HR payroll and leave scopes) are preserved.

**The technical wildcard migration is complete, but the business-level least-privilege review is not.** This migration preserves the legacy role/module boundary at route level; it does not invent job-specific restrictions that have not been approved. Admin should review the explicit role/feature/action matrix and narrow it where required.

### Remaining authorization work

1. Review and approve narrower role-specific feature/action grants; the wildcard fallback is already retired.
2. Review routes that use bespoke role checks or do not use the common module guard.
3. Extend explicit feature/action checks to new background jobs, exports and integration endpoints as they are introduced.
4. Add permission administration UX for bulk profile management only after the permission registry is stable.

**Status:** Exact feature/action grants, route enforcement, scoped grants and Admin management UI implemented. Legacy wildcard grants have been removed. Role-specific least-privilege tuning and routes using bespoke guards remain review items.

---

## 5. Workstream C — Automatic leave accrual

**Status: Implemented for monthly and monthly-prorated policies**

Leave policy, balance, request and approval workflows are present. The P0 implementation adds automatic accrual calculation and a period ledger so HR no longer needs to manually allocate every monthly credit.

### Implemented policy methods

- `annual_upfront`: annual entitlement is still allocated by HR.
- `monthly`: one-twelfth of annual entitlement is accrued for each eligible month.
- `monthly_prorated`: monthly entitlement is prorated by eligible calendar days in the month, considering employee joining date, end date and policy effective date.

The current v1 leave year is calendar-year based. A leave request cannot span two calendar years.

### Implemented accrual engine

- `hr_leave_accrual_ledger` stores employee, leave type, year, month, accrued amount, actor and timestamp.
- Unique constraint on employee + leave type + year + month prevents duplicate period entries.
- HR can trigger the accrual run from the Leave workspace.
- Re-running an already processed period skips existing ledger entries.
- Accrual calculations round to two decimal places.
- Inactive employees without a verified end date are excluded; a known end date is respected even if the legacy active flag was not updated.
- Balance records are created/updated in the same transaction as ledger entries and audit events.
- Leave requests check available balance; approval updates attendance and consumes the balance once.
- Leave type policy becomes immutable once it is referenced by balances or requests, preserving the calculation basis.

### Operational limitations

- Accrual execution is **HR-triggered**, not a scheduled background job. A scheduler/automation can be added after deployment cadence and failure/retry ownership are defined.
- `annual_upfront` remains HR-managed.
- Carry-forward is HR-triggered and limited by the configured cap; it is not automatically scheduled.
- Policy year is calendar-year based in this release.
- Historical balances created manually before enabling monthly accrual must be reconciled before the first run to avoid duplicating already-allocated entitlement.

### Verification coverage added

- Full monthly accrual amount.
- Mid-month joining pro-rata.
- Mid-month exit pro-rata.
- Policy effective-date pro-rata.
- Unique ledger constraint.
- Existing API integration coverage runs the same period twice and checks that the second run does not create duplicate accrual.

**Status:** Monthly and monthly-prorated calculation, ledger, HR trigger, idempotency and balance integration implemented. Scheduled execution, financial-year policy support and annual-upfront automation remain future enhancements.

---

## 6. Workstream D — Statutory payroll jurisdiction

**Status: NOT IMPLEMENTED as a certified jurisdiction-aware statutory ruleset.**

Current PF, Professional Tax (PT) and TDS values remain configured/manual deductions. The payroll UI now labels them as non-certified and instructs users to verify jurisdiction, eligibility, effective dates and current rules before live finalization. No statutory-compliance claim is made.

**Confirmed product decision:** Maharashtra is the first statutory payroll jurisdiction and will be **Configuration 1**. The design must support additional jurisdictions later without changing the core payroll calculation engine.

### Target configuration model

- Jurisdiction identifier: `IN-MH`.
- Display name: Maharashtra, India.
- Configuration sequence: 1.
- Effective-dated statutory rule sets.
- Separate rule categories for central and state-level obligations.
- Configurable thresholds, rates, caps, slabs, exemptions, employee/employer applicability, rounding, and payment/reporting periods where applicable.
- Versioned rule sources and approval metadata.
- Payroll run snapshots that retain the exact jurisdiction and rule-set versions used.

### Important design boundary

Do not hardcode Maharashtra-specific statutory values throughout payroll formulas. The calculation engine should consume effective-dated configuration.

Do not assume every statutory component is state-specific. Central and state-level obligations must be represented separately and composed for the selected jurisdiction.

### Initial statutory coverage to assess for Maharashtra

The specification must assess applicability and required calculation/data for:

- Provident Fund (central framework; applicable establishment/employee rules).
- Employees' State Insurance (central framework; applicability and wage thresholds).
- Maharashtra Profession Tax.
- Maharashtra Labour Welfare Fund.
- Income-tax/TDS under the applicable central rules.
- Any other statutory payroll obligation that a qualified compliance reviewer confirms is in scope for the target customer and release.

This list is a research/specification checklist, not a claim that every item applies to every SPW employee or that statutory rates have already been verified.

### Compliance control

Before production use, every statutory rule, threshold, slab, contribution rate, wage definition, exemption, due date, return, and effective date must be verified against authoritative government material and reviewed by a qualified payroll/compliance professional. Do not use illustrative defaults to finalize live payroll.

### Acceptance requirements

- SPW can select Maharashtra Configuration 1.
- Payroll calculation resolves the effective rule set for the payroll period.
- A later rule update does not alter already finalized payroll snapshots.
- Additional jurisdictions can be added as configuration without rewriting shared calculation logic.
- Every statutory line item exposes its calculation basis and rule version for audit.
- Missing or expired mandatory statutory configuration blocks finalization rather than silently assuming zero or using stale values.

---

## 7. Recommended implementation order

The baseline CI is now green on the current PR head. The remaining work is acceptance, tenant setup and the next approved HR lifecycle package—not another broad rewrite.

| Order | Work package | Reason / exit condition |
|---:|---|---|
| 1 | Close P0.1 operational acceptance | Complete the owner walkthrough for the attendance, roster, correction, overtime, payroll and reporting paths. Keep P0.1-00 through P0.1-12 in the tracker; CI success alone is not business sign-off. |
| 2 | Provision the two demo tenants in a disposable demo environment | Run the dedicated seeder only after supplying two distinct, non-production tenant database targets and control-plane credentials; verify the resulting databases using the read-only reference. This has not yet been done. |
| 3 | Complete P1.1 onboarding acceptance | Test create → checklist → submit → distinct reviewer approve/return → resubmit/cancel, placement scope, audit and retained history in a dedicated browser/manual walkthrough; obtain owner acceptance. |
| 4 | Confirm P1.1 approval boundary | Decide whether explicit HR/Admin approvers are acceptable for the first SPW release. If configurable approver routing is required, specify and integrate the shared Core workflow engine before claiming tenant-configurable approvals. |
| 5 | Specify P1.2 Employee Documents | Define metadata, upload/storage, access inheritance, versioning, expiry reminders, retention/deletion, audit and employee/HR access before implementation. Onboarding currently stores references only. |
| 6 | Continue P1.3–P1.6 employee lifecycle | Transfer, promotion, separation and full/final settlement depend on effective-dated employment history, workflow authority and Payroll/Finance boundaries. |
| 7 | Maintain authorization and leave operations | Review role-by-role grants, verify real branch/manager assignments, reconcile opening leave balances before accrual, and decide whether monthly accrual needs scheduling. |
| 8 | Advance statutory payroll only after compliance review | PF/PT/TDS remain manual/non-certified; do not activate Maharashtra rules until authoritative rule research and qualified review are complete. |

Do not treat CI, demo seed tests or synthetic data as proof of remote tenant provisioning, live customer acceptance or production readiness.

---

## 8. Shared working agreement for GodlyKO and Adi

1. Both GodlyKO and Adi must read this tracker and the relevant module specification before changing HR/Payroll/Core.
2. For this integration, use `docs/hr-phase-2-implementation-status` as the shared PR #27 head branch. Do not merge PR #27 into `main` until both contributors approve.
3. Create a focused feature branch for each work package.
4. Keep migrations, backend logic, frontend behavior, tests, and documentation in the same reviewable change where practical.
5. Do not overwrite or rewrite another contributor's unmerged work.
6. Record the responsible contributor and reviewer in the PR.
7. Do not merge a migration or security-sensitive change without reviewing upgrade/downgrade behavior and tenant isolation.
8. Record actual test/CI outcomes. “Tests added” is not the same as “tests passed.”
9. Update this tracker when a capability changes status; include the PR/commit reference.
10. Preserve historical payroll, leave ledger, approvals, and audit records.

### Suggested ownership split

Ownership is assigned per work package, not permanently by person. GodlyKO and Adi should agree the assignee/reviewer in each PR so parallel work does not collide.

| Work package | Suggested coordination |
|---|---|
| Leave accrual specification and policy decisions | Joint review before implementation |
| Leave accrual backend and tests | Implemented in P0; both contributors review operational policy and first-run reconciliation |
| Maharashtra statutory rule research/configuration | Joint review with qualified compliance input |
| Granular authorization migration | Exact route grants enforced; jointly approve narrower role-level access and review bespoke routes |
| Branch/site and reporting-manager model | Data model implemented; Admin/HR must verify and configure assignments |
| Branch/team scopes | Core enforcement implemented; jointly review coverage as new employee-backed endpoints are added |

---

## 9. Definition of done

A workstream may be marked **Implemented** only when all applicable items are complete:

- Reviewed requirements and explicit decisions.
- Database migration and rollback/compatibility review.
- Backend implementation and authorization.
- Frontend integration, if required.
- Audit behavior.
- Unit and API tests, including negative cases.
- Tenant-isolation tests.
- Regression tests for existing HR, Payroll, and Production behavior.
- CI results recorded from the actual target branch/PR.
- Documentation and this tracker updated.
- PR reviewed and merged.

---

## 10. High-value implementation roadmap

The prioritized forward-looking HR implementation plan is maintained as a separate document so that the active status tracker remains focused on current implementation state.

**Primary roadmap:** [Nexora HR — High-Value Implementation Roadmap v1.0](NEXORA_HR_HIGH_VALUE_IMPLEMENTATION_ROADMAP_v1.0.md)

The roadmap prioritizes work in four phases:

1. **P0 — Workforce foundations:** baseline verification, shift and roster management, attendance corrections, effective-dated salary revisions, additional earnings/deductions, leave and holiday improvements, and payroll validation/reconciliation.
2. **P1 — Employee lifecycle:** onboarding, employee documents, transfers, promotions, separation and full-and-final settlement.
3. **P1 — Manufacturing workforce intelligence:** training, certifications, skill matrix, workforce qualification and shift/overtime reporting.
4. **P2 — Advanced HR and compliance:** statutory payroll, tax declarations, recruitment, performance, advances, expenses, loans, benefits and grievances.

The roadmap is a proposed implementation sequence, not evidence that these features are already implemented or an authorization to modify locked specifications. Each package requires a baseline review, approved change request, detailed feature specification, acceptance criteria, and the Definition of Done before it is marked complete.

**P0.1 architecture authority:** [Nexora HR — P0.1 Architecture & MVP Implementation Specification v1.0](NEXORA_HR_P0.1_ARCHITECTURE_SPECIFICATION_v1.0.md). The project owner authorized implementation on 9 November 2026. A separate contributor architecture review is not a prerequisite. The older [P0.1 Shift & Roster Enhancement Specification v1.1](NEXORA_HR_ENHANCEMENT_SPECIFICATION_v1.1_P0.1_SHIFT_ROSTER.md) remains a historical audit/design draft; the Decision Register and architecture v1.0 govern current work.

**AUD-05–AUD-08 verification (9 November 2026):**

| Audit | Remediation / verification | Result |
|---|---|---|
| AUD-05 — Excel import timezone | Both Punch In and Punch Out are interpreted in the selected IANA import timezone and converted to UTC. Regression tests cover Asia/Kolkata and America/New_York, including both punch fields. | <strong>Verified</strong> — backend suite and integrated CI passed. |
| AUD-06 — attendance DELETE authorization | DELETE requires the exact `hr/payroll/write/tenant` permission. A regression test verifies the route dependency, denial without a grant and acceptance with the grant. | <strong>Verified</strong> — backend suite and integrated CI passed. |
| AUD-07 — attendance employee scope | Monthly attendance is filtered by employee scope on each work date; manual upsert, DELETE and Excel import enforce the `hr/employees/update` scope. Scope resolution now accepts an effective date so historical branch/team assignments are respected. The blank template contains no employee records. | <strong>Verified for current attendance routes</strong> — branch-history and write-scope regression tests passed. New P0.1 routes must use the same scope guard. |
| AUD-08 — employment-period payroll counters | Attendance rows outside the employee's employment period are skipped before present/absence/leave counters and overtime are accumulated. A regression test covers pre-joining and post-exit records. | <strong>Verified</strong> — backend suite and integrated CI passed. |

**P0.1 implementation — database schema, shift assignment engine and shift catalog API slice:**

- Added SQLAlchemy models and tenant migration `p0_hr_shift_roster_016` for workforce policy versions, shift types, break rules, effective-dated shift assignments and daily roster entries.
- Added `backend/app/modules/hr/shift_assignment.py`: resolves date-specific roster entry > employee-specific assignment > department default > legacy calendar fallback. Conflicting department defaults and overlapping assignments fail closed.
- The resolver uses branch IANA timezone with tenant fallback, treats overnight shifts as belonging to their local shift-start work date, stores resolved boundaries as UTC, and rejects ambiguous/nonexistent daylight-saving boundaries.
- Assignment changes supersede a prior effective period without silently truncating an open-ended schedule for a temporary assignment. Resolution respects employee joining and end dates.
- Added focused tests for precedence, branch/global default conflicts, recurring weekday patterns, supersession, employment dates, overnight boundaries and daylight-saving edge cases.
- Added tenant-scoped shift catalog endpoints under `/api/v1/hr/shifts`: list/detail/create/update, soft activation/deactivation, and nested break-rule list/create/update/soft-deactivation. Protected with exact `hr.shifts.read` and `hr.shifts.write` tenant grants; all mutations write audit events.
- Shift code and break-rule code are immutable identifiers. Shift schedule changes are rejected once assignments or rosters reference the shift; create a new shift code for revised hours. Break schedules must fit within the shift's local-time window.
- Added shift catalog API tests for authorization, CRUD, duplicate handling, soft deactivation, immutable identifiers, schedule locking, overnight break validation and invalid shift durations.
- **Backend implemented:** employee/department assignment APIs, idempotent future roster generation, weekly-off/holiday materialization, date-specific overrides with immutable version history, exact write authorization, effective-date employee scope checks and audit events. Migrations 016 and 017 provide the roster and override-history persistence.
- **Still pending:** roster read/list endpoints and roster UI; shift catalog and assignment UI; daily summary projection/corrections (P0.1-08), overtime/comp-leave (P0.1-09), payroll daily snapshots (P0.1-10), and related attendance UI/reports (P0.1-11). P0.1-07 adds the source-reconciliation foundation but does not calculate the payroll-facing daily summary.

**Verification evidence:**

- For the shift catalog API slice, integrated [Minitally CI #42521044228](https://github.com/AdiSarkale/remake-tally/actions/runs/42521044228) passed backend, PostgreSQL migration and frontend jobs.
- [Backend Tests #42521044237](https://github.com/AdiSarkale/remake-tally/actions/runs/42521044237) and [Backend tenant isolation #42521044351](https://github.com/AdiSarkale/remake-tally/actions/runs/42521044351) passed. Both backend suites reported **132 passed, 5 skipped and 7 warnings**.
- The first tenant-isolation run exposed a test assertion that incorrectly expected every write endpoint to remain denied after the write grant had already been added. The test was corrected to verify denial before grants and success after both exact grants; all final workflows passed.

**P0.1-03 — Shift Assignment API implementation (9 November 2026):**

- Added `backend/app/api/routes/hr_shift_assignments.py` and registered it in the FastAPI application.
- Added Pydantic request/response contracts in `backend/app/modules/hr/shift_assignment_schemas.py` and exported them through `app.schemas`.
- Endpoints: `GET /api/v1/hr/shift-assignments`, `POST /api/v1/hr/shift-assignments`, `GET /api/v1/hr/shift-assignments/{assignment_id}`, `PUT /api/v1/hr/shift-assignments/{assignment_id}` (creates an effective-dated successor rather than rewriting the old record), and `PATCH /api/v1/hr/shift-assignments/{assignment_id}/end` (shortens/closes an assignment without deleting it).
- Supports employee-specific recurring assignments and branch-scoped or tenant-wide department defaults; validates weekdays, target shape, effective dates, active shift/branch references, and employee branch consistency at the assignment start date.
- Reuses the existing create_shift_assignment service and resolver precedence. Overlap/conflict errors fail closed; successor creation closes the prior assignment on the preceding day and records the supersession link.
- Exact tenant permissions required: `hr.shift_assignments.read` and `hr.shift_assignments.write`. Employee-targeted operations additionally use the existing effective-date-aware `hr.employees.read/update` employee-scope grants. Scoped users cannot create global department defaults; branch-scoped department defaults are allowed only when every currently assigned employee in the department/branch is within scope.
- All assignment create, successor, prior-period closure and end-date mutations write Core audit events in the same database transaction.
- Added API tests for exact permissions, create/list/detail/revise/end lifecycle, transactional audit events, department defaults, overlap rejection without mutation, current and future branch mismatch, branch/team-scoped user denial and malformed weekday/target payloads. Added the new read endpoint to the two-tenant route-isolation regression test.
- **Verification: CI passed on 9 November 2026.** Backend Tests #42522229984, Backend tenant isolation #42522230145 and Minitally CI #42522229991 all passed. Each backend run reported **141 passed, 5 skipped, 7 warnings**. Minitally CI also passed PostgreSQL control-plane/tenant migrations and provisioning, frontend typecheck/build and Playwright smoke. The first run exposed two test-fixture contamination failures; the fixture was corrected to seed a department default without adding an employee, and the complete rerun passed. No new migration was required because `hr_shift_assignments` was created in migration 016.

**P0.1-04 — Roster generation and date-specific override implementation (9 November 2026):**

- Repository inspection confirmed the integration branch already contains `backend/app/modules/hr/shift_roster_generation.py`, `backend/app/api/routes/hr_shift_rosters.py`, request/response schemas, migration 017 for immutable roster-entry history, and `backend/tests/test_hr_shift_roster_generation.py`.
- Generation is explicit and limited to a 31-calendar-day range and 500 employees per request. Scope supports explicit employee IDs, branch/department filters, or all active employees.
- It resolves effective organization assignment and shift precedence for each local work date, stores branch/tenant timezone and UTC shift boundaries, snapshots active break rules, and applies versioned holiday/roster precedence. No holiday precedence is invented.
- It materializes scheduled, weekly-off and holiday rows; preserves legacy calendar/week-off behavior for employees without shift assignments; skips unassigned legacy working days rather than inventing shifts.
- Generation is future-only, blocked for non-draft payroll periods, idempotent against the employee/work-date unique key, and does not overwrite any existing roster entry or manual override.
- Date-specific override endpoint: `PUT /api/v1/hr/shift-rosters/{employee_id}/{work_date}/override`. It supports scheduled, weekly-off and cancelled states, requires a reason, blocks historical/frozen-period changes, and records immutable prior versions in `hr_shift_roster_entry_history`.
- Exact permission: `hr.shift_rosters.write`; employee update scope is enforced for every employee/work date in generation and for individual overrides. Core audit events are written in the same transaction.
- **Corrections made in this work session:** override response schema now uses the shared ORM-enabled schema base; historical generation is checked before the idempotency skip; missing override employees map to HTTP 404. Regression tests cover each correction.
- **Verification: P0.1-04 backend corrections CI-verified on 9 November 2026.** [Backend Tests #42563454496](https://github.com/AdiSarkale/remake-tally/actions/runs/42563454496), [Backend tenant isolation #42563454509](https://github.com/AdiSarkale/remake-tally/actions/runs/42563454509) and [Minitally CI #42563454579](https://github.com/AdiSarkale/remake-tally/actions/runs/42563454579) all passed. Each backend run reported **157 passed, 5 skipped, 7 warnings**. Integrated CI passed PostgreSQL control-plane/tenant migration and provisioning tests (5 passed), frontend typecheck/build and existing Playwright smoke. The Playwright smoke remains API-mocked and does not constitute roster UI verification; roster read/view UI remains pending.
- **Remaining boundary:** this package does not add roster list/read APIs or frontend roster screens; those belong to the roster view/report UI work package. No raw attendance or payroll shift integration is included here.

**P0.1-05 — Branch-aware timezone engine and daily attendance context (9 November 2026):**

- Reuses the approved effective-dated organization assignment and shift/roster resolver; it does not create a second branch-assignment model.
- `resolve_employee_work_context` resolves employee employment eligibility, effective branch, department snapshot and IANA timezone for a work date. Branch timezone is preferred; tenant timezone is the fallback where branch timezone is blank or employee has no branch.
- Daily attendance import now requires one selected branch for branch-assigned employees and rejects mixed-branch workbooks. One selected IANA timezone applies to the entire batch; branch timezone is the default and the existing authorized `import_timezone` override remains available. Full workbook validation runs before writes; employee scope is evaluated for each work date.
- Imported local punch times are converted to UTC using the selected batch timezone. DST gaps and ambiguous local times fail closed through the existing shift localizer.
- `employee_attendance` now stores nullable `branch_id` and `timezone_name` provenance beside UTC punch instants. Migration 018 adds these columns and a branch index. Existing historical rows remain NULL; no branch/timezone is guessed from the employee's current assignment and no historical UTC data is rewritten.
- Manual daily attendance uses the employee's effective branch timezone, validates punch-in against the resolved local work date/shift window, and preserves entries without punches (e.g. absence/leave). Monthly attendance displays stored rows in their recorded timezone snapshot.
- The existing seven-column time-only attendance workbook is retained. Overnight punch-out is accepted only where an effective scheduled overnight roster exists and the punch-in falls inside that roster's UTC window. P0.1-06 adds append-only raw events and import batches; P0.1-07 adds cross-source discrepancy detection and anomaly review; daily summary projection/corrections remain P0.1-08, overtime/comp-leave P0.1-09, and payroll daily snapshots P0.1-10.
- Added regression coverage for effective branch timezone, tenant fallback, effective-dated transfer, local-midnight timezone changes on branch transfer, DST gap/fold rejection, branch import normalization, wrong-branch and mixed-branch rejection, overnight shift-start work-date attribution, and missing scheduled overnight shift rejection.
- The first CI pass exposed test-maintenance issues: a shift fixture omitted its required audit actor, migration tests still expected revision 017 as the latest head, and the overnight test used an obsolete roster-generator argument and a historical date. Fixtures/assertions were corrected; the production future-only roster guard was retained.
- **Verification: P0.1-05 CI-verified on 9 November 2026.** [Backend Tests #42570132429](https://github.com/AdiSarkale/remake-tally/actions/runs/42570132429), [Backend tenant isolation #42570132415](https://github.com/AdiSarkale/remake-tally/actions/runs/42570132415), and [Minitally CI #42570132478](https://github.com/AdiSarkale/remake-tally/actions/runs/42570132478) all passed on commit `390b8ef67408e7c87a2d3038f5f074c153ed210f`. Both standalone backend runs reported **167 passed, 5 skipped, 7 warnings**. Integrated CI passed backend tests, PostgreSQL control-plane/tenant migration and provisioning lifecycle, frontend typecheck/build, and Playwright smoke.

**P0.1-06 — Raw attendance events and import-batch architecture (9 November 2026):**

- Added tenant migration `p0_hr_attendance_events_019` with `hr_attendance_import_batches` and `hr_attendance_events`. Event foreign keys use RESTRICT semantics to preserve historical source records; event identity is unique by `source_type + source_reference`.
- Added append-only `HRAttendanceEvent` and `HRAttendanceImportBatch` models. Events retain employee, local work date, UTC instant, IANA timezone snapshot, event type, source, stable source reference, roster/break-rule links, import batch, actor, note and controlled supersession/void provenance fields.
- Added manual HR event capture at `POST /api/v1/hr/attendance/events`. The existing manual daily attendance upsert also appends raw punch-in/punch-out events in the same transaction; clearing or replacing a daily summary does not delete the original raw events.
- Added employee self-punch at `POST /api/v1/hr/attendance/self-punch`. The employee is resolved from the authenticated `EmployeeUserLink`; the request schema rejects a client-supplied `employee_id`. A stable source reference is required for idempotent retries.
- Preserved the existing legacy daily-summary Excel import. It now creates an import-batch record and raw punch events linked to that batch while continuing to update the payroll-facing `employee_attendance` summary. Ambiguous overnight time-only rows are rejected and directed to the v2 event workbook.
- Added the v2 one-row-per-event workbook and download endpoint `GET /api/v1/hr/attendance/event-template`. Import endpoint: `POST /api/v1/hr/attendance/import-events`. Required columns are Employee Code, Work Date, Event Type and Event DateTime (Local); Source Reference, Break Code and Note are optional. Local event datetimes support next-day events for scheduled overnight rosters.
- Import batches record branch, selected timezone, template version, filename, SHA-256 file hash, uploader, timestamp, status (`validated`, `imported`, `rejected`), row counts and bounded error summary. The event and legacy-summary imports validate the full workbook before attendance writes; event/summary mutations are atomic, and rejected attempts are retained as rejected batches.
- Idempotency uses stable source references: deterministic file/row identity for v2 imports, deterministic source-row identity for legacy imports, and caller-provided request references for manual/self-punch APIs. Replaying the same source does not create another event; reusing a reference for a different event is rejected.
- Migration 019 seeds exact grants for Admin/HR tenant attendance view, event creation and import, plus own-scope event creation for linked employee self-punch. Backend employee read/update scope checks are still applied to HR event reads, manual events and imports. Core audit events cover event creation and batch validation/import/rejection.
- Added regression tests for source-reference idempotency/conflicts, timezone conversion, required-only and optional workbook columns, workbook template shape, self-punch identity rejection, batch metadata, and import atomicity/retry behavior.
- **Verification: P0.1-06 CI-verified on 9 November 2026** at code commit `482b344425eef176f170939be853c5cc160b3fe8`. [Backend Tests #42574866468](https://github.com/AdiSarkale/remake-tally/actions/runs/42574866468) and [Backend tenant isolation #42574866477](https://github.com/AdiSarkale/remake-tally/actions/runs/42574866477) passed with **176 passed, 5 skipped, 7 warnings** each. [Minitally CI #42574866478](https://github.com/AdiSarkale/remake-tally/actions/runs/42574866478) passed backend tests, PostgreSQL control-plane/tenant migrations and provisioning (including exact attendance grants), frontend typecheck/build and Playwright smoke.
- **Not included in P0.1-06:** source comparison/anomaly queue (P0.1-07), daily summary projection and correction/void workflow (P0.1-08), overtime/compensatory leave (P0.1-09), payroll daily snapshots (P0.1-10), and dedicated attendance UI/reports (P0.1-11). The v2 event API currently persists raw events; it does not yet project them into the daily summary.

**P0.1-07 — Attendance source reconciliation and anomaly handling (9 November 2026):**

- Added tenant migration `p0_hr_att_reconcile_020` and the `hr_attendance_anomalies` table. Each source-mismatch record retains employee, local work date, optional roster, both raw source-event IDs, observed difference in minutes, threshold snapshot, policy-version reference, status, resolution reason/result, actor and timestamp. A deterministic unique comparison key prevents duplicate anomaly records for the same source-event pair.
- Added `HRAttendanceAnomaly` to the HR model and compatibility facade. Raw attendance events remain unchanged; reconciliation creates a separate review record.
- Implemented effective-dated tenant threshold configuration using `HRWorkforcePolicyVersion.configuration.attendance_source_error_margin_minutes`. New policy versions preserve the previous configuration and close the previous effective period when a later version begins. Policy ambiguity, missing threshold, malformed threshold or a non-integer threshold fails closed: no guessed default is applied.
- New settings APIs: `GET /api/v1/hr/attendance/anomaly-settings` and `POST /api/v1/hr/attendance/anomaly-settings`. The setting is tenant-wide and snapshotted into each anomaly with its policy-version ID.
- Source comparison runs when a new event is appended and compares only equivalent event types for the same employee and local work date across different source types. A discrepancy creates an anomaly only when the absolute time difference is strictly greater than the configured threshold; a difference equal to the threshold does not create one. Same-source events are not treated as cross-source discrepancies.
- Reconciliation ignores voided and superseded source events as current comparison candidates. Concurrent duplicate anomaly creation is guarded by the unique comparison key and a savepoint; retries do not create duplicate anomalies.
- Added a controlled backfill/re-run endpoint: `POST /api/v1/hr/attendance/anomalies/reconcile?from_date=YYYY-MM-DD&to_date=YYYY-MM-DD`. It supports a bounded date range, applies employee read scope and reports the number of employee-dates checked and new anomalies created. This is useful when a tenant configures its threshold after raw events already exist.
- Added anomaly review APIs: `GET /api/v1/hr/attendance/anomalies` with status, employee and date filters; `POST /api/v1/hr/attendance/anomalies/{id}/resolve` with a mandatory reason and an explicitly selected compared event; and `POST /api/v1/hr/attendance/anomalies/{id}/false-positive` with a mandatory reason. Resolution cannot select a voided or superseded event. Both decisions are blocked after the payroll period is frozen and enforce employee scope.
- Resolution records the selected event as the reviewed result for the next attendance-summary slice. It does not rewrite the raw events or update the daily attendance summary; that projection/correction workflow belongs to P0.1-08.
- Migration 020 seeds exact Admin/HR tenant grants for `hr.attendance_anomalies.view/resolve/false_positive` and `hr.workforce_settings.view/edit`. Policy creation, automatic anomaly creation, re-reconciliation, resolution and false-positive decisions create Core audit records.
- Regression tests cover threshold exceeded, threshold equal/below, missing/ambiguous threshold, same-source exclusion, idempotent retry, re-reconciliation after configuration, policy version boundaries, resolution and false-positive preservation of raw events.
- **Verification: P0.1-07 CI-verified on 9 November 2026** at code commit `a951347478be5ebd02393609a7c81954cee96634`. [Backend Tests #42577217620](https://github.com/AdiSarkale/remake-tally/actions/runs/42577217620) passed with **184 passed, 5 skipped, 7 warnings**. [Backend tenant isolation #42577217629](https://github.com/AdiSarkale/remake-tally/actions/runs/42577217629) passed. [Minitally CI #42577217650](https://github.com/AdiSarkale/remake-tally/actions/runs/42577217650) passed backend tests/compile, PostgreSQL control-plane and tenant migrations, tenant provisioning and grant seeding, frontend typecheck/build, and Playwright smoke.
- **Not included in P0.1-07:** missing-punch detection, overlapping-shift and incomplete-break anomalies, daily summary projection, correction/void workflow, payroll-finalization blocking and anomaly UI/reporting. These remain in P0.1-08, P0.1-10 and P0.1-11 as applicable. P0.1-07 currently detects cross-source event-time mismatches only; it is not a complete anomaly-detection suite.

**P0.1-08 — Daily attendance summary projection and correction workflow (27 November 2026; implementation/CI pending):**

- Added migration `p0_hr_att_summary_021`: current daily projection, immutable summary revisions and correction-request ledger; exact Admin/HR tenant grants and Operator self-service summary/correction view/create grants.
- Added the projection service. It fingerprints raw active events plus roster snapshot, retains source-event IDs and timezone, derives first/last punches, elapsed minutes and paired break duration, and classifies `no_events`, `complete`, `incomplete` or `invalid_sequence`. Missing/invalid sequence exceptions are explicit. It does **not** infer absence, half-day, late/early, payable overtime or mutate legacy payroll attendance.
- Summary projections refresh transactionally when raw events are appended. Bulk event-v2 and legacy attendance imports batch recalculation by employee/work date to avoid recalculating the same day for every row. Unchanged input fingerprints do not create duplicate revisions.
- Added summary list/self-view/detail/history/recalculate APIs. Exact permissions and employee scope checks are backend enforced.
- Added correction requests for adding a missing punch or replacing a referenced punch event, with reason and optional evidence reference. Workflow: submitted → approve/reject/return; returned requests can be resubmitted; approval appends a linked superseding raw event, recalculates the summary and marks the request applied atomically. Requesters cannot approve their own requests. Prepared/approved/finalized/locked payroll periods block correction mutation.
- Added regression tests for complete/incomplete/invalid sequences, revision idempotency, superseding corrections, self-approval denial and two-tenant summary/correction isolation.
- **Not included:** daily status override workflow, late/early/absence/half-day rules, detailed break-pay rules, overtime/compensatory leave, payroll snapshot/finalization integration, UI/reporting, evidence-file upload or payroll reopening. P0.1-10/11 remain owners of those integrations.
- **Verification:** Fresh backend, tenant-isolation, PostgreSQL migration/provisioning, frontend and integrated CI have not yet been confirmed. Local clone/test execution was unavailable in this environment; the implementation branch must be validated by CI before being considered verified.

**Next action:** Treat the 3 December branch-head CI as green for the implemented P0.1/P1.1 code. Close the remaining P0.1 owner acceptance and disposable demo-tenant provisioning separately. For P1.1, add a dedicated onboarding browser/manual test and owner walkthrough; the current live browser acceptance covers P0.1-11 attendance/roster/reporting, not the onboarding UI. Resolve the HR/Admin-only reviewer limitation explicitly. Then move to the P1.2 Employee Documents specification. Keep deferred HR decisions deferred unless a new approved change request resolves them.

---

## 10. Change log

| Version | Date | Change |
|---|---|---|
| 1.0 | 7 November 2026 | Initial shared HR/Payroll implementation tracker. |
| 1.1 | 8 November 2026 | Updated after P0 integration into the PR #27 head branch: records branch/team scopes, granular authorization framework and monthly/pro-rata leave accrual as implemented, with operational and migration limitations explicitly retained. |
| 1.2 | 8 November 2026 | Records follow-up branch-scope regression coverage, Playwright smoke selector corrections and actual CI outcomes. |
| 1.3 | 8 November 2026 | Records the final Payroll smoke navigation fix integrated through PR #30 and the latest CI rerun status. |
| 1.4 | 8 November 2026 | Records successful latest integrated CI: backend, tenant isolation, PostgreSQL migrations/provisioning, frontend typecheck/build and Playwright smoke suite passed. |
| 1.5 | 8 November 2026 | Retires module wildcard authorization fallback with exact route grants; adds payroll-to-Finance reversal regression coverage, HOD Playwright approval smoke coverage and explicit PF/PT/TDS non-certification notice; records CI run 42483216968 passing and remaining manual staging verification. |
| 1.6 | 8 November 2026 | Adds a dedicated high-value HR implementation roadmap and links it from this tracker; records the phased P0/P1/P2 sequence and the immediate P0.1 shift-and-roster specification deliverable. |
| 1.7 | 8 November 2026 | Links the P0.1 Shift & Roster Enhancement Specification; records the attendance/payroll source audit, identified risks, draft design, test matrix and joint decisions required before implementation. |
| 1.8 | 8 November 2026 | Records the first two P0 audit remediations: Excel punch-out timezone conversion and attendance DELETE write authorization; updates the regression expectation and explicitly records that CI has not yet been run. |
| 1.9 | 8 November 2026 | Adds a per-import IANA timezone selector, tenant-timezone default, API validation and audit provenance; adds selected-timezone conversion regression coverage. CI remains pending. |
| 1.10 | 9 November 2026 | Links the approved HR Decision Register v1.0 and records the 39 product decisions, eight follow-up clarifications, accepted dependencies and post-MVP deferrals. |
| 1.11 | 9 November 2026 | Adds the complete P0.1 Architecture & MVP Implementation Specification v1.0; updates the next gate to contributor review and baseline verification. Architecture is documented; implementation and CI remain pending. |
| 1.12 | 9 November 2026 | Records owner authorization, AUD-05–AUD-08 verification, effective-dated attendance scopes, initial P0.1 shift schema and assignment resolver, and passing integrated CI. Shift APIs, roster generation and attendance-event integration remain pending. |
| 1.13 | 9 November 2026 | Adds the P0.1 shift catalog and break-rule API slice, exact permission requirements, audit behavior, immutable identifiers and assignment/roster schedule-lock safeguards. CI for this slice is pending. |
| 1.14 | 9 November 2026 | Records passing integrated CI, PostgreSQL migration checks, backend and tenant-isolation tests (132 passed, 5 skipped each), and clarifies that shift catalog UI and assignment/roster workflows remain pending. |
| 1.15 | 9 November 2026 | Adds P0.1-03 employee/department shift assignment APIs, effective-dated successor/end lifecycle, branch/team scope checks, exact permissions, transactional audit events and API regression tests; CI pending. |
| 1.16 | 9 November 2026 | Extends assignment validation across future employee branch transfers, adds scoped department-default and audit assertions, and adds the assignment read endpoint to two-tenant route-isolation coverage; CI pending. |
| 1.17 | 9 November 2026 | Records successful P0.1-03 rerun: Backend Tests, tenant isolation and integrated Minitally CI passed; 141 passed, 5 skipped, 7 warnings; PostgreSQL migration/provisioning, frontend and browser smoke passed. Corrects test fixture isolation before the successful rerun. |
| 1.18 | 9 November 2026 | Audits the existing P0.1-04 roster engine, generation/override APIs and migration 017; fixes ORM response validation, historical-date idempotency bypass and missing-employee HTTP status; adds regression tests. Fresh CI pending. |
| 1.19 | 9 November 2026 | Adds branch-scoped denial regression coverage for both roster generation and date-specific overrides; confirms the latest correction commits still await fresh CI. |
| 1.20 | 9 November 2026 | Records passing P0.1-04 CI: backend and tenant-isolation suites 157 passed, 5 skipped, 7 warnings; PostgreSQL migrations/provisioning, frontend typecheck/build and existing Playwright smoke passed. Marks roster backend corrections CI-verified; roster read/view UI remains pending. |
| 1.21 | 9 November 2026 | Records P0.1-05 branch-aware daily attendance context: effective branch/timezone resolution, single-branch/single-timezone import batches, UTC normalization, attendance provenance migration 018, historical snapshot behavior, manual attendance timezone handling, and regression tests. |
| 1.22 | 9 November 2026 | Records CI corrections and successful verification for P0.1-05 on integration commit 390b8ef: 167 passed, 5 skipped, 7 warnings in each standalone backend suite; tenant isolation passed; integrated PostgreSQL migration/provisioning, frontend build and Playwright smoke passed. |
| 1.23 | 9 November 2026 | Implements and CI-verifies P0.1-06 raw attendance events and import batches: migration 019, manual/self-punch APIs, legacy summary event capture, v2 event workbook/template, exact permissions, idempotency and atomic import. Backend and tenant-isolation suites: 176 passed, 5 skipped, 7 warnings; PostgreSQL migrations/provisioning, frontend and Playwright smoke passed. |
| 1.24 | 9 November 2026 | Implements and CI-verifies P0.1-07 tenant-configured source reconciliation and anomaly handling: migration 020, effective-dated threshold versions, cross-source mismatch detection, bounded re-reconciliation, scoped anomaly listing, reasoned resolution/false-positive decisions and audit. Backend: 184 passed, 5 skipped, 7 warnings; tenant isolation and integrated PostgreSQL/frontend/Playwright CI passed. |
| 1.25 | 27 November 2026 | Adds P0.1-08 daily summary projection/revisions, sequence exceptions, correction request workflow, superseding raw events, automatic/batched projection refresh, exact grants, API endpoints and tests. Fresh CI pending; UI, payroll snapshot integration and policy-deferred attendance outcomes remain out of scope. |

## 11. Integration and verification record

- P0 feature branch: `feat/p0-hr-leave-payroll-authorization`.
- Integrated into the PR #27 head branch through [PR #28](https://github.com/AdiSarkale/remake-tally/pull/28), merged on 8 November 2026.
- Follow-up branch-scope regression coverage and initial UI smoke-selector fixes integrated through [PR #29](https://github.com/AdiSarkale/remake-tally/pull/29), merged on 8 November 2026.
- Final Payroll smoke navigation fix integrated through [PR #30](https://github.com/AdiSarkale/remake-tally/pull/30), merged on 8 November 2026.
- Previous verified integration baseline: `e4c2b40f5a1cc60a22574b5a674ec5c0a008a7bf`.
- AUD-05–AUD-08 remediation and test commits are on `docs/hr-phase-2-implementation-status`; the current attendance scope guard uses effective-date-aware employee scope resolution.
- Initial P0.1 implementation commits include `3d2d3a6bd2c213b2a0a1ba7d25e343ab89e7664c` (shift models), `af20975197c451c4b0bb52fe151db7a47315edb2` (migration 016), `bf8e9dcf7dbe0aab1b1d1b15b6d309bddd93b26d` (assignment resolver) and `7d70f1bee6c8f16070f61d7378fa4f8cc11791ab` (resolver tests).
- P0.1-06 verified code commit: `482b344425eef176f170939be853c5cc160b3fe8`.
- Integrated [Minitally CI #42519334843](https://github.com/AdiSarkale/remake-tally/actions/runs/42519334843), [Backend Tests #42519334777](https://github.com/AdiSarkale/remake-tally/actions/runs/42519334777) and [Backend tenant isolation #42519334849](https://github.com/AdiSarkale/remake-tally/actions/runs/42519334849) passed. Backend: 123 passed, 5 skipped, 7 warnings. PostgreSQL migrations/provisioning, frontend typecheck/build and Playwright smoke passed.
- PR #27 remains open and unmerged; its target is `main`. No merge to `main` has been performed.

**End of document.**

| 1.26 | 27 November 2026 | Starts P0.1-10 payroll integration: migration 026 adds daily payroll provenance and exception tables; shift-aware readiness and divisor compatibility checks; approved overtime candidates are integrated into shift-context payroll preview; prepared payroll stores daily snapshots and blocks finalization on open blocking attendance exceptions; controlled supersession and exception visibility APIs added. Initial tests added; CI and acceptance remain pending. |

| 1.27 | 27 November 2026 | Adds migration 027 for supersession actor/time/reason persistence and initial integration tests for approved OT/source anomaly snapshots and payroll supersession. CI and acceptance remain pending. |

| 1.28 | 27 November 2026 | Adds payroll exception visibility, employee-filtered daily provenance viewer, supersession controls and reason display in revision history. CI and acceptance remain pending. |

| 1.29 | 27 November 2026 | Adds finalization source fingerprint recheck; stale attendance, roster, summary, anomaly, calendar or OT inputs require supersession and re-preparation. Regression test added; latest CI pending. |
\n| 1.30 | 27 November 2026 | P0.1-10 latest CI verification confirmed green; business acceptance remains pending. Starts P0.1-11 with bounded employee-scope roster read API, tenant roster-read grants, HR Attendance & Shifts workspace tabs for roster, summaries/raw events, anomalies, corrections, reports and shift/assignment management, plus browser smoke coverage. CI/acceptance pending. |\n\n| 1.31 | 27 November 2026 | Adds employee self-service roster API and route, own attendance summary/correction view and correction request/resubmission form; browser smoke added. P0.1-11 CI and acceptance pending. |\n


## P1.1 — Employee Onboarding implementation addendum (implementation 3 December; verification update 4 December 2026)

**Status: First bounded slice implemented and automated-CI verified on the current PR head; not yet package-complete. Dedicated onboarding browser/manual acceptance and owner review remain pending.**

The roadmap's next HR lifecycle package is P1.1 Employee Onboarding. Implementation is being carried on the existing `docs/hr-phase-2-implementation-status` integration branch; no new branch was created and PR #27 remains open/unmerged.

### Implemented in this slice

- Added onboarding case and checklist persistence models:
  - `backend/app/modules/hr/onboarding_models.py`
  - Tenant migration `hr_onboarding_029`, after `p0_hr_roster_ui_read_028`.
  - One onboarding case per existing employee; task/document checklist entries have required/optional, pending/completed/waived status and evidence reference / waiver reason fields.
- Added API schemas and router:
  - `backend/app/modules/hr/onboarding_schemas.py`
  - `backend/app/api/routes/hr_onboarding.py`
  - Create/list/detail, checklist add/update, submit/resubmit, approve, return and cancel actions.
- Seeded exact Admin/HR grants for `hr.employee_onboarding` read/create/update/submit/approve/return/cancel. Employee read/update data scope is also enforced on onboarding operations.
- Approval requires a distinct reviewer; the requester cannot approve their own request. Approval creates the effective-dated `EmployeeOrgAssignment` from the employee master joining date and synchronizes current Employee department/designation in the same transaction. Overlapping placement is rejected; no employee/login account is provisioned.
- Added the Onboarding tab and checklist workspace to the existing HR frontend.
- Added backend regression coverage for lifecycle, required checklists, document evidence references, waiver/return/cancel reasons, self-approval denial, placement overlap, exact grants, tenant-database separation, and branch-scope restrictions.

### Explicit limitations

- This implementation stores a document evidence reference only; binary upload, retention and secure document access remain part of the shared Document Management/P1.2 work.
- The repository still lacks a reusable tenant-configurable Core workflow engine. This slice uses explicit Admin/HR approval grants and requester/reviewer separation; it does not claim configurable approver routing, delegation or escalation.
- P1.1 is not complete until a dedicated onboarding browser/manual walkthrough and owner review pass, and the fixed HR/Admin reviewer model is either explicitly accepted as a bounded first-release limitation or replaced by a specified tenant-configurable Core workflow integration.

### Verification record

- First suite run found a test setup defect: the placement-overlap test submitted a case without completing its required starter checklist. The API correctly returned HTTP 409. The test now completes the required checklist before testing the overlap guard.
- A further scope review found and fixed a potential branch-scope escalation: an employee being visible in the user's current branch is not sufficient to authorize an onboarding placement into another branch. The proposed department/branch/manager context is now checked against the actor's configured employee data scope; list filtering uses the onboarding placement scope.
- Latest code commit when this addendum was written: `d484e79c72547800680aa3682e153615d0864d9e`.
- The onboarding code/test change is included in the current branch head `c5ac383afcb4b982d1295912c38ab632d685cd56`. Pull-request checks completed successfully on 4 December 2026 (India local date): Backend Tests, Minitally CI and Backend tenant isolation. See the verification snapshot below.
- This does **not** constitute dedicated onboarding browser acceptance: the live FastAPI/SQLite browser job is explicitly the P0.1-11 roster/attendance/correction/reporting acceptance. The generic mock-API smoke is not recorded as an onboarding-specific scenario.

| Version | Date | Change |
|---|---|---|
| 1.32 | 3 December 2026 | Adds P1.1 employee onboarding specification and first implementation slice: case/checklist model, migration 029, scoped APIs, HR workspace tab and lifecycle/security regression tests. |

### 4 December 2026 — current branch-head verification snapshot

CI-tested application-code SHA: `c5ac383afcb4b982d1295912c38ab632d685cd56` (the onboarding implementation/test commit `d484e79c72547800680aa3682e153615d0864d9e` is in its history). The status and CI-ledger commits that follow it modify documentation only. PR #27 remains **open, draft and unmerged**.

| Check | Result | Evidence |
|---|---|---|
| Backend Tests | **PASS — 224 passed, 5 skipped, 7 warnings** | [Run 47179464387](https://github.com/AdiSarkale/remake-tally/actions/runs/47179464387) |
| Backend tenant isolation | **PASS — 224 passed, 5 skipped, 7 warnings** | [Run 47179464614](https://github.com/AdiSarkale/remake-tally/actions/runs/47179464614) |
| PostgreSQL migrations/provisioning | **PASS — 5 passed, 4 warnings** | [Minitally CI run 47179464439](https://github.com/AdiSarkale/remake-tally/actions/runs/47179464439), `postgres-migrations` job; tenant upgrade includes `hr_onboarding_029` |
| Frontend | **PASS** | Same Minitally CI run: TypeScript typecheck and production build passed |
| Browser/API acceptance | **PASS for the P0.1-11 scope only** | Same Minitally CI run: mock-API smoke and live FastAPI + SQLite acceptance passed for login, roster, summary/events, corrections, daily/monthly reports, supervisor view, shift/break edits and department assignment |

**Warnings to track:** Python/Pydantic, `passlib`/`crypt`, ReportLab and `datetime.utcnow()` deprecations; Recharts 2.x maintenance/deprecation warning; GitHub Actions Node 20 deprecation warning. They did not fail these runs.

**Still open:** dedicated P1.1 onboarding browser acceptance; owner/business acceptance; configurable tenant approver routing (or explicit acceptance of the HR/Admin-only bounded flow); actual remote demo-tenant provisioning (`--apply` has not been run); P1.2 document upload and governed document lifecycle.

Do not mark P1.1 complete or production-ready from these green CI results alone.


---

## 12. P0.1 — Complete workforce-foundation subtopic register

**Scope rule:** P0.1 consists of all work packages P0.1-00 through P0.1-12. This index is carried forward in full; moving to P1.1 Employee Onboarding does not close, replace, rename or remove any P0.1 work package. The approved technical scope remains [P0.1 Architecture & MVP Implementation Specification v1.0](NEXORA_HR_P0.1_ARCHITECTURE_SPECIFICATION_v1.0.md), Section 19.

| ID | Subtopic | Required scope / deliverable | Current implementation and verification state |
|---|---|---|---|
| **P0.1-00** | Baseline verification | Re-run baseline CI; verify timezone and attendance DELETE fixes; verify branch/team scope on attendance routes; verify employment-period payroll counters (AUD-05–AUD-08). | **Complete / CI-verified.** AUD-05–AUD-08 verification evidence remains in this document's audit history. |
| **P0.1-01** | Schema and migrations | Persist shift types, break rules, shift assignments, roster entries and workforce policy versions; then add attendance events/import batches, anomalies, corrections, overtime/comp-leave and payroll daily snapshots through subsequent migrations. | **Implemented across the P0.1 migration series.** Latest PostgreSQL tenant migration and provisioning CI passed on integration head `3772dfeadafb31d463bba8900ed1122242afc0e0`. Keep migration upgrade, fresh-provisioning and rollback checks with every schema change. |
| **P0.1-02** | Shift catalog | Shift type create/read/update/deactivate; break-rule create/read/update/deactivate; immutable identifiers, schedule validation, permissions and audit. | **Backend and UI implemented; CI-verified.** The live acceptance flow edited a shift and its break rule successfully. |
| **P0.1-03** | Assignment engine | Department defaults, employee-specific overrides, effective dates, branch constraints, conflict validation, successor revisions and assignment ending. | **Backend and UI implemented; CI-verified.** Live acceptance created a department-default shift assignment; retain effective-date and scope regressions. |
| **P0.1-04** | Roster engine | Idempotent roster generation, scheduled/weekly-off/holiday/cancelled outcomes, date-specific overrides, payroll freeze guards and immutable override history. | **Generation/override backend implemented and CI-verified.** Roster read/self-service APIs and UI are tracked with P0.1-11; live acceptance verified the roster view. |
| **P0.1-05** | Timezone engine | Branch IANA timezone with tenant fallback, local work-date boundaries, overnight shift handling, UTC storage, DST gap/ambiguity rejection and branch-scoped import context. | **Implemented and CI-verified** in the backend workstream; preserve branch-aware context and selected-import-timezone behavior. |
| **P0.1-06** | Attendance event intake | Manual, employee self-service and Excel raw event ingestion; import batches; idempotency and atomicity; compatibility with existing daily summaries. | **Implemented and CI-verified.** Raw-event and import regression tests pass; live acceptance verified attendance event visibility. |
| **P0.1-07** | Attendance reconciliation | Tenant-configured source tolerance, source comparison, anomaly queue, scoped review, resolution and false-positive decisions without last-write-wins mutation. | **Implemented and CI-verified.** Tenant-policy-driven comparison and auditable anomaly decisions remain distinct from daily summary projection. |
| **P0.1-08** | Attendance summary and correction | Daily summary projection/revisions, missing-punch and invalid-sequence exceptions, reviewed correction/void workflow, source-event supersession and projection refresh. | **Backend implemented; included in the passing backend suite.** Correction UI/API flow is included in the live acceptance slice. Daily status/late/absence policy remains governed by approved decisions and deferrals; do not invent extra attendance rules. |
| **P0.1-09** | Overtime and compensatory leave | Overtime candidate calculation, supervisor approval, separate HR verification, payable gating and configured compensatory-leave credit behavior. | **Backend implemented; included in passing backend tests.** Do not treat a candidate as payable before the approved supervisor and HR verification chain; report/UI acceptance remains part of P0.1-11. |
| **P0.1-10** | Payroll integration | Shift-aware payroll readiness, divisor compatibility/safety guard, daily payroll snapshots, blocking exceptions, reproducible inputs, controlled supersession/revisions and Finance posting/reversal integrity. | **CI-verified; business acceptance remains a separate gate.** Backend, Finance regressions, PostgreSQL migration/provisioning and the latest integrated CI passed. |
| **P0.1-11** | Reports and UI | Roster, attendance, overtime and exception screens/reports; employee self-service; supervisor/team overview; shift/assignment/break-rule management. | **Initial UI/report slice CI-verified and live-browser accepted; isolated two-tenant HR demo seeder and regression coverage added.** Twelve synthetic employees and 15 logins per tenant with linked P0.1 scenarios. Actual tenant database provisioning and the remaining screen-level owner walkthrough are still pending. |
| **P0.1-12** | Release hardening | Exact authorization, tenant isolation, audit, migration/provisioning, backend/frontend regression, browser acceptance and documentation. | **Current integration verification passed on 3 December 2026.** Owner/business acceptance and PR review/merge are still separate; PR #27 remains open and unmerged. |

### P0.1-11 / P1.1 — two-tenant HR and onboarding demonstration dataset (3 December 2026)

**Implementation status: seeder, guide and automated regression coverage added; remote demo tenant databases have not been provisioned in this session.**

- Seeder: `backend/app/hr_demo_seed.py`; dedicated tests: `backend/tests/test_hr_demo_seed.py`; operating guide: [Nexora HR Two-Tenant Demo Dataset Guide](testing/NEXORA_HR_TWO_TENANT_DEMO_DATASET_GUIDE_v1.0.md); login/verification reference: [Nexora HR Demo Login and Database Verification Reference](testing/NEXORA_HR_DEMO_LOGIN_AND_DATABASE_REFERENCE_v1.0.md).
- Tenant Alpha: `NEXORA-HR-A`; Tenant Beta: `NEXORA-HR-B`. The seed uses two separately configured tenant database URLs and rejects matching physical database targets.
- Each tenant contains **15 employee records and 14 login accounts**: 11 active staff with employee-linked Operator accounts, four onboarding employee records without logins, plus Admin, HR and Finance accounts. Each has two branches, four departments, reporting assignments, employee skills, salary profiles, four shifts and break rules, department defaults, an employee-specific shift, and a 14-day roster horizon.
- Scenario data includes current-month attendance history, source discrepancies (open/resolved/false-positive), submitted/returned/applied/rejected corrections, overtime candidate/submitted/supervisor-approved/HR-verified states, compensatory-leave credit, leave balances/requests and payroll-preview attendance inputs. P1.1 onboarding includes four cases (in progress, pending approval, returned, completed) and 15 task/document checklist items; the completed case has an effective-dated organization placement and salary profile.
- The script is independent of `backend/app/seed.py` and never calls the ERP `--reset-demo` workflow. It refuses production/prod environments, shared tenant database targets, non-demo ERP/company/Finance records and any existing payroll run, including a draft preview. It persists a tenant-local seed as-of date to preserve cross-day repeatability and has a separate dry-run mode.
- Earlier green baseline on code head `80b4ae8ec6a26337acab4c024f0bd313c5da2997`: Backend Tests #1848 / run `47174850027` **PASS — 223 passed, 5 skipped, 7 warnings**; Backend tenant isolation #982 / run `47174850085` **PASS**; Minitally CI #1108 / run `47174849942` **PASS**, including PostgreSQL migration/provisioning, frontend typecheck/build, mock browser smoke and live P0.1-11 browser acceptance. The cross-day seed-date and P1.1 onboarding dataset expansion are later changes and are not covered by that baseline.
- **Latest expanded-dataset verification:** code/test commit `e90a99f4130d0dd938d8e42d56bfb8175e5e1f1f`; current PR checks #1849 / run `47177144286`, Minitally CI #1111 / run `47177144403`, and tenant-isolation #983 / run `47177144290` were queued at the time of this update. Do not treat them as green until GitHub reports completion.
- **Provisioning boundary:** `--apply` has not been run because dedicated disposable database URLs and control-plane credentials were not configured in this session. The CI tests use isolated SQLite databases and do not create remote tenants. Do not report the two tenant databases as provisioned until `--apply` has been executed successfully in the intended demo environment.

### P0.1 verification snapshot — 3 December 2026

Primary pull-request CI evidence for branch head `3772dfeadafb31d463bba8900ed1122242afc0e0`:

- [Minitally CI #1097 / 47071629398](https://github.com/AdiSarkale/remake-tally/actions/runs/47071629398) — **PASS**: backend tests, PostgreSQL tenant migrations/provisioning, TypeScript typecheck, production build, mock-API browser smoke and live P0.1-11 HR API/browser acceptance.
- [Backend Tests #1839 / 47071629099](https://github.com/AdiSarkale/remake-tally/actions/runs/47071629099) — **PASS: 220 passed, 5 skipped, 7 warnings**.
- [Backend tenant isolation #977 / 47071629116](https://github.com/AdiSarkale/remake-tally/actions/runs/47071629116) — **PASS: 220 passed, 5 skipped, 7 warnings**.
- PostgreSQL tenant migration/provisioning job in Minitally CI — **PASS: 5 passed, 4 warnings**.
- Live acceptance output confirmed: roster, summary/events, corrections, daily/monthly reports, supervisor view, shift/break edits and department assignment.

**Boundary:** green CI verifies the tested integration snapshot, not production deployment or owner sign-off. P0.1 remains fully tracked as a 13-package scope. P1.1 Onboarding is additional Phase 2 work and is not a substitute for P0.1-00 through P0.1-12.


| 1.33 | 3 December 2026 | Preserves the complete P0.1-00 through P0.1-12 work-package hierarchy in the tracker, refreshes package states and records passing 3 December backend, tenant-isolation, PostgreSQL, frontend and live HR acceptance CI. Keeps P1.1 onboarding separate from P0.1. |
| 1.34 | 3 December 2026 | Adds the isolated two-tenant HR demo seeder, synthetic P0.1 attendance/overtime/leave/payroll-preview scenarios, safety checks, operating guide and CI regression evidence. Explicitly records that remote tenant provisioning and full P0.1-11 owner acceptance remain pending. |
| 1.35 | 3 December 2026 | Expands each demo tenant to 15 employee records and 14 logins, adds four P1.1 onboarding states and 15 checklist items, and adds cross-day seed-date idempotency plus a refusal to reseed after any payroll run. Records the latest CI runs as queued pending completion. |
| 1.36 | 4 December 2026 | Adds a companion login and database verification reference with exact demo accounts, employee and onboarding roster, expected per-tenant record counts, scenario map, control-plane checks and read-only PostgreSQL verification queries. Links it from the demo runbook. |
| 1.37 | 4 December 2026 | Confirms current branch-head CI is green: 224 backend tests passed (5 skipped), tenant isolation passed, PostgreSQL migration/provisioning passed (5 tests), frontend typecheck/build and P0.1-11 live browser acceptance passed. Corrects P1.1 to CI-verified but not owner/browser accepted; records current next steps and unchanged tenant-provisioning boundary. |
