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
| Minitally CI (push) | #1032 / 46410938886 | IN PROGRESS | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/46410938886) |
| Minitally CI (pull request) | #1033 / 46410947988 | IN PROGRESS | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/46410947988) |
| Backend Tests (push) | #1782 / 46410938922 | IN PROGRESS | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/46410938922) |
| Backend Tests (pull request) | #1783 / 46410947759 | IN PROGRESS | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/46410947759) |
| Backend tenant isolation (pull request) | #946 / 46410948074 | IN PROGRESS | [GitHub Actions](https://github.com/AdiSarkale/remake-tally/actions/runs/46410948074) |

The push and pull-request runs are duplicate triggers for the same commit. Use the pull-request run as the primary review record and retain the push run as trigger history.

**Verification rule:** do not mark the correction CI-verified until the relevant Minitally CI run completes and its live HR API acceptance step passes. If any run fails, record the exact failed job, step, error and commit, fix the underlying cause, then append a new entry.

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

## 9. Current verdict

**Pending fresh CI.** The failing acceptance fixture was corrected in commit `c4f22a8`. The verification runs for that commit had started but were still running when this version of the ledger was written. No passing result is claimed here.
