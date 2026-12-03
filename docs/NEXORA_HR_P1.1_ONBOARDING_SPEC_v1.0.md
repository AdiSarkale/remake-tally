# Nexora HR — P1.1 Employee Onboarding Specification

**Document ID:** NEX-HR-P1.1-ONB-SPEC-001  
**Version:** 1.0  
**Status:** In development — first implementation slice  
**Baseline:** 3 December 2026  
**Integration branch:** `docs/hr-phase-2-implementation-status`  
**Dependencies:** Existing Employee master; EmployeeOrgAssignment; Core role permissions; Core Audit; tenant-selected database context  
**Source baseline:** Nexora HR High-Value Implementation Roadmap v1.0, Sections 4, 7–10; Nexora Master Module Planning Requirements v1.0, Sections 1, 3, 7–11.

## 1. Purpose

Provide a traceable onboarding case for an existing employee master record. HR can capture the planned joining placement, maintain a joining checklist, record required-document evidence references, submit the case for review, and have a distinct authorized HR/Admin reviewer approve or return it.

This is an extension of the HR employee lifecycle. It does not create a login account and does not replace the employee master.

## 2. Scope

### 2.1 Included in this first slice

- One onboarding case per employee record.
- Joining date taken from the existing employee master; it is not independently rewritten by onboarding.
- Proposed department, designation, optional branch and optional reporting manager.
- Checklist entries categorized as task or document.
- Required/optional checklist entries and ordered display.
- Checklist outcomes: pending, completed, or waived with a mandatory reason.
- Text evidence reference for completed document items.
- Onboarding lifecycle: in progress → pending approval → completed; pending approval may be returned for correction; incomplete/returned cases may be cancelled with a reason.
- Approval by a distinct HR/Admin user. The requester cannot approve their own case.
- Approval creates the first effective-dated EmployeeOrgAssignment at the employee joining date and synchronizes the employee's legacy department/designation fields in one transaction.
- Server-side exact permission checks, effective-date employee scope enforcement, tenant isolation and Core audit records.
- Bounded list API and detail retrieval.

### 2.2 Explicit exclusions

- Login account creation, invitation or user provisioning.
- Employee/Worker commercial classification.
- Binary file upload, document versioning, retention and secure file access; these belong to the shared Document Management capability / P1.2. This slice stores an evidence reference only.
- Multi-stage configurable approval routing, delegation, escalation, quorum or workflow versioning. The current codebase does not contain a reusable configurable Core workflow engine. The first slice uses an explicit Admin/HR approval grant and separation of duties; that limitation must remain visible.
- Transfer, promotion, separation and full/final settlement.
- Automatic attendance, payroll, leave, subscription or access changes.
- Statutory or compliance claims.

## 3. Ownership and invariants

- HR owns the employee and onboarding records.
- Employee remains the person/employment master; onboarding is a linked lifecycle case, not a second employee record.
- EmployeeOrgAssignment remains the authoritative effective-dated source for branch, department and reporting manager.
- Department/designation in Employee are synchronized compatibility/current-profile fields; onboarding must not create a duplicate organisation master.
- Employee and login account remain separate. Completing onboarding must not create or link a user.
- Each tenant's records live in its tenant database. Tenant identity comes from the authenticated context, never a client-supplied tenant identifier.
- Historical cases and checklist decisions are retained. Completed onboarding cases are immutable through these APIs.
- Approval is not a permission to perform unrelated HR, payroll, finance or system-administration actions.

## 4. State model

| Current state | Action | Next state | Guard |
|---|---|---|---|
| In progress | Submit | Pending approval | All required checklist items completed or waived; completed document items have evidence references |
| Returned | Resubmit | Pending approval | Same checklist requirements as Submit |
| Pending approval | Approve | Completed | Reviewer is not submitter; employee scope and placement validations pass; no overlapping organisation assignment |
| Pending approval | Return | Returned | Reviewer differs from submitter; reason required |
| In progress / Returned | Cancel | Cancelled | Cancellation reason required |
| Pending approval / Completed / Cancelled | Mutations | Not allowed | Terminal or awaiting decision state |

Approval and organisation placement are committed atomically. If placement validation or audit fails, neither the case nor the employee organisation assignment is partially updated.

## 5. Data model

### 5.1 HROnboardingCase

- `id`: UUID primary key.
- `employee_id`: required FK to Employee, unique (one onboarding case per employee).
- `joining_date`: snapshot of Employee.joining_date.
- `department`: required proposed department.
- `designation`: proposed designation snapshot.
- `branch_id`: optional FK to active HRBranch.
- `manager_employee_id`: optional FK to another active Employee; self-management is prohibited.
- `status`: in_progress, pending_approval, returned, completed, cancelled.
- `created_by`, `submitted_by`, `decided_by`: attributable usernames.
- `submitted_at`, `decided_at`, `completed_at`, `cancelled_at`: lifecycle timestamps.
- `decision_reason`, `cancellation_reason`: retained reason text.
- `created_at`, `updated_at`: timestamps.

### 5.2 HROnboardingChecklistItem

- `id`: UUID primary key.
- `onboarding_id`: required FK to HROnboardingCase.
- `category`: task or document.
- `title`, `description`.
- `required`: whether submission is blocked until resolved.
- `status`: pending, completed, waived.
- `evidence_reference`: optional text reference; required when a document item is completed.
- `waiver_reason`: mandatory when status is waived.
- `completed_by`, `completed_at`.
- `sort_order`, `created_at`, `updated_at`.

Checklist items are editable only while the case is in progress or returned. A waiver is auditable and cannot be silent.

## 6. API contract

All routes are under `/api/v1/hr/onboarding`.

| Method | Path | Purpose |
|---|---|---|
| GET | `/onboarding` | Bounded list with status, employee and date filters |
| POST | `/onboarding` | Create case for an existing active employee |
| GET | `/onboarding/{case_id}` | Read case and ordered checklist |
| POST | `/onboarding/{case_id}/checklist` | Add checklist item |
| PATCH | `/onboarding/{case_id}/checklist/{item_id}` | Complete, reopen or waive an item |
| POST | `/onboarding/{case_id}/submit` | Submit or resubmit for approval |
| POST | `/onboarding/{case_id}/approve` | Approve and create effective-dated organisation placement |
| POST | `/onboarding/{case_id}/return` | Return with mandatory reason |
| POST | `/onboarding/{case_id}/cancel` | Cancel with mandatory reason |

List pagination is bounded (default 50, maximum 200). Employee read/update scopes are applied before returning records. The employee ID in the path or payload never overrides tenant context.

## 7. Permission and audit matrix

Feature identifier: `hr.employee_onboarding`.

| Action | Admin | HR | Additional enforcement |
|---|---|---|---|
| read | exact grant | exact grant | Employee read scope |
| create | exact grant | exact grant | Employee update scope |
| update | exact grant | exact grant | Employee update scope |
| submit | exact grant | exact grant | Submitter attribution |
| approve | exact grant | exact grant | Separate reviewer; employee update scope |
| return | exact grant | exact grant | Separate reviewer; reason required |
| cancel | exact grant | exact grant | Reason required |

Exact role grants are seeded by migration. Frontend visibility is not security enforcement.

Audit events cover case creation, checklist creation/update/waiver, submit/resubmit, approve, return and cancel. Audit details contain identifiers and state/reason context; never store credentials or secrets.

## 8. Validation rules

- Employee must exist, be active, have a joining date and be within the caller's employee update scope.
- A second onboarding case for the same employee is rejected.
- Department must be non-empty and normalized.
- Branch, when supplied, must exist and be active.
- Manager, when supplied, must exist, be active and differ from the employee.
- Joining date is copied from Employee and is not overridden by the request.
- No active or future EmployeeOrgAssignment may overlap the joining date onward when approval attempts to create the initial placement.
- Required checklist items must be completed or waived before submission.
- A completed document item requires a non-empty evidence reference.
- Waiver, return and cancellation require non-empty reasons.
- Requester/submitter cannot approve or return their own submission.
- Approval after the case is no longer pending is rejected.
- Completed and cancelled cases cannot be silently edited or reopened.

## 9. Acceptance tests

- Create, list and read an onboarding case within the authenticated tenant.
- Reject duplicate cases, inactive/missing employees, invalid branch/manager and empty department.
- Enforce exact feature/action grants for every route action.
- Enforce employee read/update scope on list, detail, create and approval.
- Reject submission with unresolved required checklist items.
- Require evidence reference for completed document items.
- Require reason for waiver, return and cancellation.
- Reject self-approval and stale/duplicate approval attempts.
- On approval, create one effective-dated EmployeeOrgAssignment and update the employee department/designation atomically.
- Reject placement overlap without partial writes.
- Preserve case, checklist, decision and audit history.
- Prove Tenant A cannot read or mutate Tenant B onboarding cases.
- Run backend tests, tenant isolation, PostgreSQL migration/provisioning CI, frontend typecheck/build and browser tests.

## 10. Rollout and rollback

- Additive tenant migration after current head `p0_hr_roster_ui_read_028`.
- No backfill: existing employees remain unchanged and do not receive synthetic onboarding cases.
- Downgrade removes only onboarding tables and grants introduced by this migration; do not alter Employee or existing attendance/payroll data.
- Deploy code and migration together. No automatic case creation on startup.

## 11. Known limitation / next integration

This initial slice does not implement tenant-configurable approver selection. It uses explicit HR/Admin grants plus requester/approver separation while the reusable Core Workflow & Approval Engine remains unavailable in the repository. Before declaring P1.1 fully accepted or using it for tenants requiring a different approval chain, approval routing must be connected to the versioned, tenant-configurable Core workflow model.

## 12. Definition of done

This package remains **In development** until implementation, UI, backend and scope regression tests, tenant-isolation tests, PostgreSQL migration CI, browser acceptance, documentation and owner review pass. Passing CI alone does not constitute owner acceptance.


---

## 13. Implementation update — 3 December 2026

The first P1.1 implementation slice has been added on the existing HR integration branch:

- Onboarding case/checklist SQLAlchemy models and migration `hr_onboarding_029`.
- Exact Admin/HR feature/action grants, tenant-local API routes and backend employee-scope checks.
- Approval requires a different reviewer from the submitter. Approval creates the joining-date organisation placement and updates Employee department/designation transactionally.
- The HR workspace now has an Onboarding tab with starter checklist items, evidence references, completion/waiver, submit, approve, return and cancel actions.
- Regression tests cover lifecycle, data validation, tenant database separation, self-approval, placement overlap and branch-scope restrictions.

A backend test initially failed because the test fixture skipped completing required checklist items; the test was corrected. A separate scope review hardened branch authorization so an employee's existing visibility in one branch does not authorize onboarding placement in another branch.

**Latest code commit:** `d484e79c72547800680aa3682e153615d0864d9e`.  
**CI status:** queued at time of update; this specification does not mark P1.1 verified or owner-accepted. See [the CI ledger](testing/NEXORA_CI_AND_CHANGE_LEDGER_v1.0.md) for exact runs and their final outcomes.
