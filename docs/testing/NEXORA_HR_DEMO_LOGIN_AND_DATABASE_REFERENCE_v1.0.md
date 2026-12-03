# Nexora HR Demo — Login and Database Verification Reference

**Document ID:** NEX-HR-DEMO-003  
**Version:** 1.0  
**Status:** Reference for the two-tenant HR demo seed  
**Integration branch:** `docs/hr-phase-2-implementation-status`  
**Seeder:** `backend/app/hr_demo_seed.py`  
**Automated tests:** `backend/tests/test_hr_demo_seed.py`  
**Related runbook:** [Nexora HR Two-Tenant Demo Dataset Guide](NEXORA_HR_TWO_TENANT_DEMO_DATASET_GUIDE_v1.0.md)

> **Important provisioning boundary:** This document describes the records the seeder is designed to create and the expected counts asserted by its automated tests. It is not a live database export. The two remote PostgreSQL demo tenants have not been provisioned by the repository workflow. Actual login is possible only after the seeder has been applied successfully to the intended two tenant databases and both companies are active/ready in the control plane.

## 1. Quick login reference

The login page asks for three values: **Company code**, **Username**, and **Password**. The backend resolves the company code first, then checks the username and password hash inside that company's tenant database. Use the company code shown below; do not use the display name as the company code.

| Login target | Company code | Tenant display name | Prefix |
|---|---|---|---|
| Tenant Alpha | `NEXORA-HR-A` | Nexora HR Demo — Alpha Works | `DEMOA` |
| Tenant Beta | `NEXORA-HR-B` | Nexora HR Demo — Beta Components | `DEMOB` |

**Shared demo-only password for seeded accounts:** `DemoOnly!2026`

The same usernames and demo password are intentionally present in both tenant databases. The company code determines which tenant is authenticated. For example, `demo.hr` under `NEXORA-HR-A` is a different tenant-local user from `demo.hr` under `NEXORA-HR-B`.

The seed sets seeded accounts to `active = true` and `must_change_password = false`. There is no first-login forced password change for these seeded accounts.

### Login examples

| Field | Alpha HR login | Beta HR login |
|---|---|---|
| Company code | `NEXORA-HR-A` | `NEXORA-HR-B` |
| Username | `demo.hr` | `demo.hr` |
| Password | `DemoOnly!2026` | `DemoOnly!2026` |

After authentication, verify the displayed company/tenant is the expected Alpha or Beta tenant before checking records.

## 2. Login accounts and intended use

Each tenant has **14 login accounts**: 3 tenant-level accounts and 11 employee-linked accounts.

| Username | Application role | Employee / department mapping | Suggested use |
|---|---|---|---|
| `demo.admin` | Admin | Tenant administrator | Organization, branch and access checks |
| `demo.hr` | HR | HR manager | HR workspaces, attendance review, corrections, overtime verification and payroll preview |
| `demo.finance` | Accountant | Finance reviewer | Finance/payroll posting review where enabled |
| `demo.emp001` | Operator | Aarav Desai — Production Supervisor; Production department HOD mapping | Supervisor/employee view for Production |
| `demo.emp002` | Operator | Isha Kulkarni — CNC Operator | Employee self-service; pending casual-leave request; source mismatch scenario |
| `demo.emp003` | Operator | Kabir Patil — Assembly Operator | Employee self-service; missing-punch correction request |
| `demo.emp004` | Operator | Meera Joshi — Machine Operator | Overtime candidate awaiting submission |
| `demo.emp005` | Operator | Rohan Shah — Fabrication Supervisor; Fabrication department HOD mapping | Supervisor/employee view for Fabrication |
| `demo.emp006` | Operator | Sana Khan — Welder | Applied attendance correction example |
| `demo.emp007` | Operator | Dev Mehta — Fabrication Operator | Overtime submitted and awaiting supervisor approval |
| `demo.emp008` | Operator | Anaya Rao — Quality Supervisor; Quality department HOD mapping | Supervisor/employee view for Quality |
| `demo.emp009` | Operator | Vihaan More — Quality Inspector | Overtime supervisor-approved, awaiting HR verification |
| `demo.emp010` | Operator | Tara Nair — Stores Supervisor; Stores department HOD mapping | Supervisor/employee view for Stores; false-positive source discrepancy |
| `demo.emp011` | Operator | Myra Deshmukh — Production Shift Operator | Overtime HR-verified; individual night-shift assignment |

The HOD mapping is configured on the seeded department records as follows: Production → `demo.emp001`; Fabrication → `demo.emp005`; Quality → `demo.emp008`; Stores → `demo.emp010`. These employee accounts have the application role `Operator`; the HOD relationship is a separate department mapping.

**Use the same username/password in either tenant, but change the Company code to switch tenants.** Do not assume that a login in Alpha grants access to Beta.

## 3. Employee master reference

Employee codes are tenant-prefixed. The suffix `001`–`011` maps to the same synthetic person in both tenants; the full employee code and employee row are distinct in each tenant.

| Suffix | Employee code (Alpha / Beta) | Synthetic name | Department | Designation | Branch | Reports to |
|---:|---|---|---|---|---|---|
| 001 | `DEMOA-001` / `DEMOB-001` | Aarav Desai | Production | Production Supervisor | Main Branch / HQ | — |
| 002 | `DEMOA-002` / `DEMOB-002` | Isha Kulkarni | Production | CNC Operator | Main Branch / HQ | Aarav Desai |
| 003 | `DEMOA-003` / `DEMOB-003` | Kabir Patil | Production | Assembly Operator | Main Branch / HQ | Aarav Desai |
| 004 | `DEMOA-004` / `DEMOB-004` | Meera Joshi | Production | Machine Operator | Main Branch / HQ | Aarav Desai |
| 005 | `DEMOA-005` / `DEMOB-005` | Rohan Shah | Fabrication | Fabrication Supervisor | Manufacturing Plant | — |
| 006 | `DEMOA-006` / `DEMOB-006` | Sana Khan | Fabrication | Welder | Manufacturing Plant | Rohan Shah |
| 007 | `DEMOA-007` / `DEMOB-007` | Dev Mehta | Fabrication | Fabrication Operator | Manufacturing Plant | Rohan Shah |
| 008 | `DEMOA-008` / `DEMOB-008` | Anaya Rao | Quality | Quality Supervisor | Main Branch / HQ | — |
| 009 | `DEMOA-009` / `DEMOB-009` | Vihaan More | Quality | Quality Inspector | Main Branch / HQ | Anaya Rao |
| 010 | `DEMOA-010` / `DEMOB-010` | Tara Nair | Stores | Stores Supervisor | Manufacturing Plant | — |
| 011 | `DEMOA-011` / `DEMOB-011` | Myra Deshmukh | Production | Shift Operator | Main Branch / HQ | Aarav Desai |

Each tenant also has four onboarding-only employee records, listed in Section 7. These are employees in the employee master but have no login accounts. This is intentional: the onboarding implementation does not provision user credentials.

## 4. Branches, departments, shifts and policy reference

### Branches

| Tenant | Branch code | Display name | Timezone |
|---|---|---|---|
| Alpha | `DEMOA-HQ` | Alpha Works — Main Branch | `Asia/Kolkata` |
| Alpha | `DEMOA-PLANT` | Alpha Works — Manufacturing Plant | `Asia/Kolkata` |
| Beta | `DEMOB-HQ` | Beta Components — Main Branch | `Asia/Kolkata` |
| Beta | `DEMOB-PLANT` | Beta Components — Manufacturing Plant | `Asia/Kolkata` |

### Department master and HOD mapping

| Department | Alpha department code | Beta department code | HOD username |
|---|---|---|---|
| Production | `DEMOA-PROD` | `DEMOB-PROD` | `demo.emp001` |
| Fabrication | `DEMOA-FAB` | `DEMOB-FAB` | `demo.emp005` |
| Quality | `DEMOA-QUAL` | `DEMOB-QUAL` | `demo.emp008` |
| Stores | `DEMOA-STORES` | `DEMOB-STORES` | `demo.emp010` |

### Shift catalog

The `DAY`, `EVE`, `NIGHT`, and `GEN` codes are prefixed with `DEMOA-` in Alpha and `DEMOB-` in Beta.

| Shift suffix | Name | Start | End | End-day offset |
|---|---|---:|---:|---:|
| `DAY` | Day Shift | 08:00 | 17:00 | 0 |
| `EVE` | Evening Shift | 14:00 | 22:00 | 0 |
| `NIGHT` | Night Shift | 22:00 | 06:00 next day | 1 |
| `GEN` | General Shift | 09:00 | 18:00 | 0 |

Each shift has one unpaid meal break rule. Planned break windows are Day 12:30–13:00 (30 minutes), Evening 18:00–18:30 (30 minutes), Night 02:00–02:30 (30 minutes), and General 13:00–14:00 (60 minutes).

Department defaults: Production → Day; Fabrication → Evening; Quality → General; Stores → Day. Employee `011` has an employee-specific Night assignment. Default assignments are effective-dated and configured for weekdays Monday–Friday (weekday values `0`–`4`).

The workforce policy version is `DEMO-WORKFORCE-2026-01`; the overtime policy version is `DEMO-OT-2026-01`. The workforce policy JSON stores `demo_seed_as_of_date`, which is the anchor date for the demo data.

## 5. Attendance, correction and overtime scenario map

The date is dynamic. Read it from the `demo_seed_as_of_date` JSON value in `hr_workforce_policy_versions`; do not assume it equals the day on which you open this document.

| Employee | Scenario | What to look for |
|---|---|---|
| `DEMO?-001` Aarav | Normal completed day | Employee punch-in at 08:00 and punch-out at 17:00 |
| `DEMO?-002` Isha | Source mismatch | Manual HR punch-in at 08:05 versus imported punch-in at 08:35; configured discrepancy margin is 10 minutes; open anomaly expected |
| `DEMO?-003` Kabir | Missing punch-out | Employee punch-in at 08:10 only; correction request to add a 17:05 punch-out is `submitted` |
| `DEMO?-004` Meera | Overtime candidate | Calculated candidate with no supervisor submission yet; status `candidate` |
| `DEMO?-005` Rohan | Resolved discrepancy and returned correction | Manual punch-in at 14:00 versus employee event at 14:25; anomaly is `resolved`; correction request is `returned` awaiting evidence |
| `DEMO?-006` Sana | Applied correction | Original punch-in at 14:10 is superseded by corrected 14:00 event; correction request is `applied` |
| `DEMO?-007` Dev | Overtime submitted | Candidate submitted; Core/HOD approval request is pending; overtime status `submitted` |
| `DEMO?-008` Anaya | Rejected correction | Manual punch-in at 09:00 and punch-out at 13:00; correction request is `rejected` |
| `DEMO?-009` Vihaan | Supervisor-approved overtime | HOD has approved; awaiting HR verification; status `supervisor_approved` |
| `DEMO?-010` Tara | False-positive discrepancy | Normal 08:00–17:00 employee events plus imported duplicate 08:25 event; anomaly status `false_positive` |
| `DEMO?-011` Myra | HR-verified overtime | HOD-approved and HR-verified; status `approved`; earned compensatory-leave credit is recorded |

Replace `DEMO?-` with `DEMOA-` for Alpha or `DEMOB-` for Beta.

The legacy `employee_attendance` row is a compatibility/payroll input and is not the immutable source-event ledger. For investigation, inspect `hr_attendance_events`, `hr_attendance_anomalies`, `hr_attendance_correction_requests`, and `hr_attendance_daily_summaries` together. A legacy daily status by itself does not explain whether raw punches are complete or disputed.

## 6. Leave and payroll reference

### Leave types

| Code | Name | Paid | Annual entitlement | Carry-forward limit |
|---|---|---:|---:|---:|
| `DEMO-CL` | Demo Casual Leave | Yes | 12 days | 3 days |
| `DEMO-SL` | Demo Sick Leave | Yes | 6 days | 0 |
| `DEMO-UL` | Demo Unpaid Leave | No | 0 days | 0 |

There are 33 leave-balance rows per tenant: 11 login-linked active employees × 3 leave types. Three leave requests are included:

| Employee | Request | Status | Approver |
|---|---|---|---|
| `DEMO?-002` Isha | Casual Leave, one day | `pending` | `demo.emp001` |
| `DEMO?-006` Sana | Sick Leave, one day | `approved` | `demo.emp005` |
| `DEMO?-009` Vihaan | Casual Leave, two days | `rejected` | `demo.emp008` |

Request dates are relative to the stored demo as-of date: start offsets +5, +7 and +9 days respectively. The rejected request ends at +10 days.

### Salary profiles

There are 12 salary profiles per tenant: one for each of the 11 active staff and one for the completed onboarding employee, Rhea. Active-staff annual salary values are synthetic and follow the seeder's illustrative formula `360000 + (employee sequence × 42000)`. Rhea's completed onboarding case has an illustrative annual salary of ₹468,000. PF, professional tax and TDS fields are demo configuration only; this is not a statutory payroll validation dataset.

**No payroll run is seeded.** Expected initial count in `hr_payroll_runs` is zero. Create a draft preview through the application only after checking attendance exceptions. Once any payroll run exists, including a draft, the seeder refuses to run again.

## 7. Onboarding-only employees (no login)

These four records are added to `employees` and `hr_onboarding_cases` but are not linked to `users` or `employee_user_links`.

| Employee code | Name | Department | Case status | Joining-date relation |
|---|---|---|---|---|
| `DEMOA-ONB-001` / `DEMOB-ONB-001` | Nisha Applicant | Production | `in_progress` | As-of date +7 days |
| `DEMOA-ONB-002` / `DEMOB-ONB-002` | Ira Applicant | Quality | `pending_approval` | As-of date +10 days |
| `DEMOA-ONB-003` / `DEMOB-ONB-003` | Arjun Applicant | Fabrication | `returned` | As-of date +12 days |
| `DEMOA-ONB-004` / `DEMOB-ONB-004` | Rhea Applicant | Stores | `completed` | As-of date −30 days |

The four cases contain 15 checklist items in total. Nisha's case is in progress; Ira's is pending approval; Arjun's has been returned asking for bank-account evidence; Rhea's is complete and has a placement and salary profile. The evidence strings are synthetic references, not actual uploaded identity/bank documents. Do not expect a login for these four records.

## 8. Expected per-tenant record counts

These are the assertions in `test_two_hr_demo_tenants_have_isolated_complete_repeatable_data`, not live server counts. The test verifies independent in-memory databases and repeats the seed with the next day's input date to check idempotency.

| Tenant table / entity | Expected count or assertion |
|---|---:|
| `employees` | 15 |
| `users` (demo usernames) | 14 |
| `employee_user_links` | 11 |
| `hr_branches` | 2 |
| `hr_shift_types` | 4 |
| `hr_shift_roster_entries` | At least 11 |
| `employee_salary_profiles` | 12 |
| `hr_attendance_events` | At least 24 |
| `hr_attendance_anomalies` | At least 3; expected statuses include open, resolved, false_positive |
| `hr_attendance_correction_requests` | 4: submitted, returned, applied, rejected |
| `hr_overtime_candidates` | 4: candidate, submitted, supervisor_approved, approved |
| `hr_comp_leave_credit_ledger` | At least 1 earned credit from HR-verified overtime |
| `hr_leave_types` | 3 |
| `hr_leave_balances` | 33 |
| `hr_leave_requests` | 3 |
| `hr_onboarding_cases` | 4 |
| `hr_onboarding_checklist_items` | 15 |
| `hr_payroll_runs` | 0 immediately after seeding |

Roster and attendance-event values are lower bounds, not exact expected counts. Historical weekday event rows are generated for the current month before the stored as-of date, so totals depend on the date on which a fresh demo tenant is first seeded.

## 9. Database verification queries (read-only PostgreSQL)

Run these only after connecting to the correct database. First confirm whether you are connected to Alpha or Beta; substitute the matching prefix in each query. All queries below are read-only `SELECT` statements.

### 9.1 Control-plane tenant registration

Run against the control-plane database, not a tenant database:

```sql
SELECT code, name, active, provisioning_status, database_secret_ref
FROM tenant_companies
WHERE code IN ('NEXORA-HR-A', 'NEXORA-HR-B')
ORDER BY code;
```

Expected after successful provisioning: both rows exist, `active = true`, `provisioning_status = 'ready'`. The secret-reference values should be `NEXORA_HR_DEMO_ALPHA` and `NEXORA_HR_DEMO_BETA`. Do not display, copy or expose the underlying database URL secret values.

### 9.2 Login accounts (tenant database)

Change the username prefix only if you have intentionally changed the seed; the same account set exists independently in each tenant:

```sql
SELECT username, full_name, role, active, must_change_password
FROM users
WHERE username LIKE 'demo.%'
ORDER BY username;
```

Expected: 14 rows; all active; `must_change_password = false`. Never query, export or share `password_hash`.

### 9.3 Employee-to-login links

Use `DEMOA-%` for Alpha or `DEMOB-%` for Beta:

```sql
SELECT e.emp_code, e.name, u.username, u.role
FROM employees e
JOIN employee_user_links link ON link.employee_id = e.id
JOIN users u ON u.id = link.user_id
WHERE e.emp_code LIKE 'DEMOA-%'
ORDER BY e.emp_code;
```

Expected: 11 rows. Onboarding-only employee codes (`DEMOA-ONB-%` or `DEMOB-ONB-%`) should not appear in this login-link query.

### 9.4 Employee, branch and manager verification

This query uses the seeded as-of date to select the effective organizational assignment:

```sql
WITH seed_date AS (
  SELECT (configuration->>'demo_seed_as_of_date')::date AS as_of_date
  FROM hr_workforce_policy_versions
  WHERE version_code = 'DEMO-WORKFORCE-2026-01'
)
SELECT
  e.emp_code,
  e.name,
  e.department,
  e.designation,
  e.active,
  b.code AS branch_code,
  manager.emp_code AS manager_code,
  a.valid_from,
  a.valid_to
FROM employees e
CROSS JOIN seed_date s
LEFT JOIN LATERAL (
  SELECT org.*
  FROM employee_org_assignments org
  WHERE org.employee_id = e.id
    AND org.valid_from <= s.as_of_date
    AND (org.valid_to IS NULL OR org.valid_to >= s.as_of_date)
  ORDER BY org.valid_from DESC
  LIMIT 1
) a ON true
LEFT JOIN hr_branches b ON b.id = a.branch_id
LEFT JOIN employees manager ON manager.id = a.manager_employee_id
WHERE e.emp_code LIKE 'DEMOA-%'
ORDER BY e.emp_code;
```

Expected: 15 employee records. The three onboarding cases that are not completed do not have an effective employee placement; Rhea's completed case does.

### 9.5 Shifts, break rules and assignments

```sql
SELECT code, name, start_time, end_time, end_day_offset, active
FROM hr_shift_types
WHERE code LIKE 'DEMOA-%'
ORDER BY code;

SELECT s.code AS shift_code, br.code AS break_code, br.name,
       br.is_paid, br.planned_duration_minutes,
       br.scheduled_start_time, br.scheduled_end_time
FROM hr_shift_break_rules br
JOIN hr_shift_types s ON s.id = br.shift_type_id
WHERE s.code LIKE 'DEMOA-%'
ORDER BY s.code, br.sequence;

SELECT a.scope_type, a.department, e.emp_code,
       s.code AS shift_code, a.valid_from, a.valid_to, a.weekdays
FROM hr_shift_assignments a
JOIN hr_shift_types s ON s.id = a.shift_type_id
LEFT JOIN employees e ON e.id = a.employee_id
WHERE s.code LIKE 'DEMOA-%'
ORDER BY a.scope_type, a.department, e.emp_code;
```

Expected: four shift types, one unpaid break rule per shift, four department defaults and one employee-specific night-shift assignment.

### 9.6 Today's attendance events and discrepancies

```sql
WITH seed_date AS (
  SELECT (configuration->>'demo_seed_as_of_date')::date AS as_of_date
  FROM hr_workforce_policy_versions
  WHERE version_code = 'DEMO-WORKFORCE-2026-01'
)
SELECT e.emp_code, ev.work_date, ev.event_type, ev.source_type,
       ev.occurred_at_utc AT TIME ZONE 'Asia/Kolkata' AS local_time,
       ev.source_reference, ev.recorded_by, ev.supersedes_event_id
FROM hr_attendance_events ev
JOIN employees e ON e.id = ev.employee_id
CROSS JOIN seed_date s
WHERE e.emp_code LIKE 'DEMOA-%'
  AND ev.work_date = s.as_of_date
ORDER BY e.emp_code, ev.occurred_at_utc, ev.created_at;

WITH seed_date AS (
  SELECT (configuration->>'demo_seed_as_of_date')::date AS as_of_date
  FROM hr_workforce_policy_versions
  WHERE version_code = 'DEMO-WORKFORCE-2026-01'
)
SELECT e.emp_code, a.work_date, a.status, a.observed_delta_minutes,
       a.threshold_minutes, a.resolution_reason, a.resolved_by
FROM hr_attendance_anomalies a
JOIN employees e ON e.id = a.employee_id
CROSS JOIN seed_date s
WHERE e.emp_code LIKE 'DEMOA-%'
  AND a.work_date = s.as_of_date
ORDER BY e.emp_code;
```

Expected anomaly states include one open discrepancy for employee 002, a resolved discrepancy for employee 005 and a false-positive discrepancy for employee 010.

### 9.7 Correction requests and overtime queue

```sql
SELECT e.emp_code, c.work_date, c.correction_kind, c.proposed_event_type,
       c.status, c.requested_by, c.reviewer, c.decision_reason,
       c.target_event_id, c.applied_event_id
FROM hr_attendance_correction_requests c
JOIN employees e ON e.id = c.employee_id
WHERE e.emp_code LIKE 'DEMOA-%'
ORDER BY e.emp_code, c.work_date;

SELECT e.emp_code, o.work_date, o.status,
       o.raw_candidate_minutes, o.rounded_candidate_minutes,
       o.requested_by, o.supervisor_username, o.hr_verifier
FROM hr_overtime_candidates o
JOIN employees e ON e.id = o.employee_id
WHERE e.emp_code LIKE 'DEMOA-%'
ORDER BY e.emp_code, o.work_date;

SELECT e.emp_code, credit.entry_type, credit.source_minutes,
       credit.credit_minutes, credit.created_by
FROM hr_comp_leave_credit_ledger credit
JOIN employees e ON e.id = credit.employee_id
WHERE e.emp_code LIKE 'DEMOA-%'
ORDER BY e.emp_code;
```

Expected correction states: four rows, one each submitted/returned/applied/rejected. Expected overtime states: four rows, one each candidate/submitted/supervisor_approved/approved. At least one earned compensatory-leave credit should belong to employee 011.

### 9.8 Leave and onboarding

```sql
SELECT e.emp_code, lt.code AS leave_code, bal.year,
       bal.opening_balance, bal.accrued, bal.adjusted, bal.used
FROM hr_leave_balances bal
JOIN employees e ON e.id = bal.employee_id
JOIN hr_leave_types lt ON lt.id = bal.leave_type_id
WHERE e.emp_code LIKE 'DEMOA-%'
ORDER BY e.emp_code, lt.code;

SELECT e.emp_code, c.start_date, c.end_date, c.status,
       c.requested_by, c.approver_username, c.decided_by
FROM hr_leave_requests c
JOIN employees e ON e.id = c.employee_id
WHERE e.emp_code LIKE 'DEMOA-%'
ORDER BY e.emp_code;

SELECT e.emp_code, e.name, c.status, c.joining_date, c.department,
       c.designation, b.code AS branch_code
FROM hr_onboarding_cases c
JOIN employees e ON e.id = c.employee_id
LEFT JOIN hr_branches b ON b.id = c.branch_id
WHERE e.emp_code LIKE 'DEMOA-ONB-%'
ORDER BY e.emp_code;

SELECT e.emp_code, item.category, item.title, item.required,
       item.status, item.evidence_reference, item.waiver_reason
FROM hr_onboarding_checklist_items item
JOIN hr_onboarding_cases c ON c.id = item.onboarding_id
JOIN employees e ON e.id = c.employee_id
WHERE e.emp_code LIKE 'DEMOA-ONB-%'
ORDER BY e.emp_code, item.sort_order;
```

Expected: 33 leave balances, 3 leave requests, 4 onboarding cases and 15 onboarding checklist items.

### 9.9 Payroll must start empty

```sql
SELECT COUNT(*) AS payroll_run_count
FROM hr_payroll_runs;
```

Expected immediately after seeding: `0`. Once you create a preview or any payroll run, it is no longer zero. The demo seeder intentionally refuses to re-run after a payroll run exists.

### 9.10 One-shot entity count check

Run in each tenant database. Replace `DEMOA` with `DEMOB` for Beta.

```sql
SELECT 'employees' AS entity, COUNT(*) AS row_count FROM employees WHERE emp_code LIKE 'DEMOA-%'
UNION ALL SELECT 'demo_users', COUNT(*) FROM users WHERE username LIKE 'demo.%'
UNION ALL SELECT 'employee_login_links', COUNT(*) FROM employee_user_links
UNION ALL SELECT 'branches', COUNT(*) FROM hr_branches WHERE code LIKE 'DEMOA-%'
UNION ALL SELECT 'shift_types', COUNT(*) FROM hr_shift_types WHERE code LIKE 'DEMOA-%'
UNION ALL SELECT 'salary_profiles', COUNT(*) FROM employee_salary_profiles
UNION ALL SELECT 'attendance_events', COUNT(*) FROM hr_attendance_events
UNION ALL SELECT 'attendance_anomalies', COUNT(*) FROM hr_attendance_anomalies
UNION ALL SELECT 'correction_requests', COUNT(*) FROM hr_attendance_correction_requests
UNION ALL SELECT 'overtime_candidates', COUNT(*) FROM hr_overtime_candidates
UNION ALL SELECT 'comp_leave_credits', COUNT(*) FROM hr_comp_leave_credit_ledger
UNION ALL SELECT 'leave_types', COUNT(*) FROM hr_leave_types
UNION ALL SELECT 'leave_balances', COUNT(*) FROM hr_leave_balances
UNION ALL SELECT 'leave_requests', COUNT(*) FROM hr_leave_requests
UNION ALL SELECT 'onboarding_cases', COUNT(*) FROM hr_onboarding_cases
UNION ALL SELECT 'onboarding_checklist_items', COUNT(*) FROM hr_onboarding_checklist_items
UNION ALL SELECT 'payroll_runs', COUNT(*) FROM hr_payroll_runs;
```

Note: the login-link, salary-profile and all HR entity totals above are tenant-local. For this controlled demo database, a different number is a reason to investigate the seed result and any subsequent manual changes; do not blindly re-run the seeder to repair it.

## 10. Recommended verification sequence

1. Confirm both control-plane rows exist, are active and have `provisioning_status = 'ready'`.
2. Open the login page and sign in with Alpha's company code and `demo.hr`; verify the returned/displayed company is Alpha.
3. Sign out and log in with Beta's company code and the same username/password; verify the displayed company is Beta.
4. Run the users and employee-login-link queries in each respective tenant database. Confirm 14 user accounts and 11 employee links.
5. Verify the 15 employee records, branch/manager links, four shifts, five shift assignments and the 14-day roster.
6. Check the attendance scenario map by employee code and the stored as-of date.
7. Verify correction, overtime, leave and onboarding status distributions.
8. Confirm payroll run count is zero before starting a payroll preview.
9. After creating a payroll preview, do not run the demo seeder again. Use a fresh disposable tenant to recreate the original demo baseline.

## 11. Safety and data interpretation

- This is synthetic demonstration data. The employee names and salary values are illustrative and do not represent real people or statutory payroll values.
- The shared password is for a controlled demo only. Change or remove demo credentials before any environment is exposed beyond its intended audience.
- Do not use these accounts in production.
- Do not query or publish password hashes, access tokens, database URLs, secret values, or tenant credentials.
- Do not use `--reset-demo` from the generic ERP seeder to refresh this dataset. The HR seeder is intentionally separate.
- The seeder is idempotent for its frozen demo as-of date until a payroll run exists; it does not delete data. For a clean reset after a payroll preview or other stateful testing, use fresh disposable tenant databases and follow the approved environment reset procedure.
- Counts in this document are test-backed expected counts, not proof that remote PostgreSQL rows exist. The successful `--apply` run and the post-provisioning SELECT checks are the evidence that the real demo tenants are ready.
