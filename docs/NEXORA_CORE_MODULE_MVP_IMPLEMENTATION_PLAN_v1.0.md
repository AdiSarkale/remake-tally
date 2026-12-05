# NEXORA CORE MODULE
## MVP Implementation Plan v1.0

**Project:** Nexora ERP  
**Repository:** AdiSarkale/remake-tally  
**Implementation branch:** core/mvp-implementation  
**Source branch:** docs/hr-phase-2-implementation-status  
**Source baseline commit:** 807e4c9fbc22e7cc9385a4567e2f03230f97bc35  
**Specification reference:** Nexora Core Module Detailed Specification v1.0  
**Document status:** Implementation plan — ready for execution  
**Scope:** Core foundation required for the Nexora ERP MVP

---

## 1. Purpose

Build Nexora Core as the shared platform foundation for every business, people and operations module in Nexora ERP.

Core provides the common services consumed by Sales, Procurement, Inventory, Finance, HR, Manufacturing and future modules.

The Core module consists of eight capability areas:

1. Authentication and Identity
2. Organization Management
3. Users, Roles and Permissions
4. Shared Master Data
5. Audit and Activity
6. Notifications
7. Document Management
8. Workflow and Approval Engine

The objective is not to build eight disconnected screens. It is to build reusable backend services, data structures, policies and APIs that other modules consume.

**Core principle:** A domain module owns its business rules. Core owns shared identity, access control, organization boundaries, audit, documents, notifications and reusable workflow machinery.

This document is the implementation roadmap. It does not claim that planned work has already been implemented.

## 2. Existing implementation assessment

The repository already contains useful foundations. Implementation must extend these foundations and avoid building parallel systems.

| Capability | Existing implementation | Remaining work |
|---|---|---|
| Tenant management | Separate control-plane database and tenant-specific database connections | Formalize the organization model and verify every Core service respects tenant boundaries |
| Authentication | Company-aware login, JWT authentication and active-user validation | Secure invitations, session lifecycle, recovery and token revocation |
| User management | User model, user directory APIs, creation, editing and password reset | Proper provisioning lifecycle, role assignments, deactivation and invitation |
| Authorization | Exact module/feature/action grants, employee-user links and employee data scopes | Generalize role assignments, standardize policy evaluation and cover every protected operation |
| Organization | Branches, employee organizational assignments and department-related logic | Establish Core-owned organization structures and preserve existing HR relationships |
| Master data | Party, Product, RawMaterial and ScrapType models | Formal ownership, canonical references and duplicate-resolution rules |
| Audit | AuditLog model and shared transaction-aware audit writer | Richer event records, standard coverage, access controls and retention |
| Approvals | Existing department/HOD approval endpoint | Replace the department-specific design with a reusable approval engine |
| Notifications | No dedicated shared notification service identified in the baseline review | Build event-driven notification infrastructure |
| Documents | No dedicated shared document-management service identified in the baseline review | Build secure storage, metadata and record attachments |

### Repository observations

- The current Core models file contains user, party, product, raw-material, scrap-type, audit-log and company-settings models.
- Core authorization already contains RolePermissionGrant and EmployeeUserLink.
- API dependencies already perform permission checks and employee data-scope enforcement.
- Authorization APIs already support employee-account links and persisted role grants.
- Branch and effective-dated employee organization assignments already exist through HR-related models and migrations.
- The approvals route currently contains department-specific logic and a purchase-requisition-specific side effect.
- The approvals module model and schema files are currently only empty foundations.
- The existing audit writer stages an audit event in the caller's transaction, but its event structure is limited.
- User roles are still represented by a single role field in the User model. This does not fully support the target multiple-role assignment model.
- The existing user creation route contains a hardcoded initial password. This must be removed before the account-provisioning flow is considered secure.

**Assessment:** Tenant isolation, authentication, granular authorization, employee-account linking, basic organization structures, basic audit and some master data already exist. Documents, notifications and a genuinely reusable workflow engine are major gaps.

## 3. MVP scope and boundaries

### 3.1 Included in Core MVP

- Tenant-aware organization structure.
- Human user accounts and their lifecycle.
- Role templates, role assignments, permissions and data scopes.
- Shared master-data identity and reference rules.
- Central audit and activity events.
- Secure document uploads and attachments.
- In-app notifications.
- Sequential configurable approvals.
- Core administration screens.
- Backend, integration and tenant-isolation testing.

### 3.2 Deferred beyond Core MVP

- Customer and vendor portals.
- External service/integration account lifecycle.
- Subscription billing and payment collection.
- Multi-company consolidated accounting.
- Enterprise identity federation and advanced SSO rollout.
- Advanced MFA deployment beyond the minimum security baseline.
- Parallel approvals, approval quorum, delegation and complex escalation.
- SMS and WhatsApp notifications.
- Advanced document collaboration, electronic signatures and legal holds.
- Advanced analytics over audit and workflow events.

These exclusions do not remove the need to design secure extension points for future capabilities.

## 4. Decisions to lock before coding

The Core specification contains implementation decisions that must be made explicit before database and API work. The following are recommended MVP defaults and must be recorded in the decision register.

| Area | Recommended MVP decision |
|---|---|
| Tenant structure | One tenant represents one customer/company initially |
| Organization | Support branches, departments and locations under a tenant |
| Multiple legal companies | Defer multiple legal companies within one tenant |
| Account types | Human user accounts in MVP; external service and portal accounts later |
| Initial provisioning | Nexora provisions initial client accounts; authorized tenant administrators manage subsequent accounts within configured limits |
| User identity | Tenant-local unique login identifiers and stable internal user IDs |
| Authentication | Secure password login, expiring access tokens, revocable sessions and secure account recovery |
| Multiple roles | Predefined role templates, with multiple role assignments where permitted |
| Permission evaluation | Explicit grants only; no grant means deny; explicit denial takes precedence |
| Data scope | Own, team, department, branch and tenant |
| Approval model | Sequential approval levels in MVP |
| Workflow changes | New workflow versions apply to new requests; existing requests retain their original configuration snapshot |
| Notification channels | In-app notifications; transactional email for account invitation and recovery |
| Document storage | Private object storage behind a common storage interface |
| Master-data ownership | Domain modules own detailed business records; Core provides shared identity and reference rules |
| Audit | Append-only application event history with sensitive-value masking |
| Commercial entitlements | Deployment-configured tenant and module limits; subscription billing deferred |

These are implementation proposals, not claims that every open policy has already been approved. Record any changed decision and its rationale before implementing dependent work.

## 5. Implementation phases

### Phase 0 — Baseline audit and implementation readiness

**Priority:** P0 — Mandatory

**Tasks**

1. Confirm the exact code commit and branch used as the implementation baseline.
2. Record current backend test, tenant-isolation, migration and frontend build results.
3. Inventory existing models, APIs, authorization dependencies and HR organizational relationships.
4. Identify legacy APIs and business flows that depend on existing user roles, audit logs and approval requests.
5. Finalize the Core MVP decisions in Section 4.
6. Prepare:
   - Core entity relationship diagram.
   - User and organization lifecycle flows.
   - Permission matrix.
   - Approval state-transition table.
   - Document lifecycle.
   - Notification event catalogue.
   - API contracts.
   - Migration and compatibility strategy.

**Deliverables**

- Core implementation decision register.
- Existing-to-target model mapping.
- Approved implementation contracts.
- Baseline test report.

**Exit condition:** No unresolved decision that materially affects Core database structure, authorization rules, account lifecycle or workflow state model.

### Phase 1 — Organization Management and Identity

**Priority:** P0

**Backend work**

- Formalize tenant organization structures.
- Introduce company/tenant, branch, department and location relationships.
- Preserve current branch records and effective-dated employee assignments.
- Improve the existing user identity model.
- Keep user accounts independent from employee records.
- Implement invitation and activation.
- Implement secure password setup, change and recovery.
- Implement user suspension, deactivation and session revocation.
- Remove the hardcoded initial password.
- Record account lifecycle events.

**Frontend work**

Build the Core administration pages:

- Organization Structure
- Branch Management
- Department Management
- Location Management
- User Directory
- Create/Invite User
- User Profile and Access Status

**Acceptance tests**

- An employee can exist without a login.
- A user account can exist without an employee record.
- Duplicate account identifiers are rejected.
- An inactive user cannot authenticate or continue using a revoked session.
- Deactivation preserves historical transactions and audit events.
- One tenant administrator cannot manage another tenant's users.

**Exit condition:** A complete, secure user lifecycle works through the API and administration UI.

### Phase 2 — Roles, Permissions and Authorization

**Priority:** P0 — Security critical

**Backend work**

Create or formalize:

- Role
- Permission
- RolePermission
- UserRoleAssignment
- DataScopeAssignment
- AuthorizationPolicy

Retain the existing granular permission vocabulary:

**Module → Feature → Action → Data Scope**

MVP actions:

- View
- Create
- Edit
- Delete
- Approve
- Reject
- Export
- Download

Implement:

- Multiple role assignments where allowed.
- Tenant-specific role configuration.
- Explicit allow/deny evaluation.
- Own, team, department, branch and tenant scopes.
- Separate approval authority from ordinary permissions.
- Backend authorization for APIs, exports, file downloads and background operations.
- Permission changes with immediate effect and audit history.

**Migration strategy**

The existing User.role and RolePermissionGrant structures must not simply be deleted. Migrate existing role values and grants into the target model, preserve access behavior during transition, and remove compatibility code only after all consumers have migrated.

**Frontend work**

- Role Directory
- Role Creation or Template Management
- Permission Matrix
- User Role Assignment
- Access Scope Configuration

**Acceptance tests**

- No permission means access is denied.
- Explicit denied permissions override allowed permissions.
- Enabling a module does not automatically give every user access.
- Permission, assignment and approval authority are evaluated independently.
- Employee data scopes cannot be bypassed through direct API calls.
- Tenant isolation is tested against direct IDs, search and list endpoints.

**Exit condition:** Every protected Core operation and consuming-module endpoint uses the centralized authorization policy.

### Phase 3 — Audit and Activity

**Priority:** P0

**Backend work**

Introduce a standardized audit-event structure containing:

- Event ID
- Actor user ID
- Tenant and organization context
- Event timestamp
- Action
- Resource type
- Resource ID
- Before/after change information where appropriate
- Request or correlation ID
- Event metadata
- Sensitive-value masking rules

Cover at minimum:

- User creation and account lifecycle.
- Role and permission changes.
- Organization configuration.
- Master-data changes.
- Document operations.
- Workflow requests and decisions.
- Sensitive business actions.

Extend the existing audit service without breaking existing callers. Keep historical audit records available.

**Frontend work**

Create an Audit & Activity screen with:

- Search and filters.
- Actor and date filters.
- Resource history.
- Action details.
- Permission-protected viewing and export.

**Acceptance tests**

- Important actions create attributable events.
- Business changes and their audit events succeed or fail atomically where they share a transaction.
- Sensitive credentials and secret values are never logged.
- Normal application users cannot modify or delete audit history.

**Exit condition:** Important Core operations and selected business flows generate consistent, searchable audit history.

### Phase 4 — Shared Master Data

**Priority:** P1

**Backend work**

First finalize the ownership of each master.

| Master | Authoritative domain owner |
|---|---|
| Customer | Customer Management |
| Vendor | Vendor Management |
| Employee | HR |
| Product / Item | Product or Inventory ownership to be finalized |
| Material | Inventory/Product ownership to be finalized |
| Login Account | Core |

Then implement the shared master-data contract:

- Stable internal IDs.
- Canonical references.
- Owner-module information.
- Tenant-local identifier uniqueness.
- Duplicate detection.
- Validation before imports.
- Active and archived states.
- Controlled master-data changes.
- Reference resolution across modules.

Do not create duplicate customer, vendor, employee or item records merely to make Core appear centralized. Domain modules retain ownership of their detailed business data.

**Migration strategy**

Preserve existing Party, Product, RawMaterial and other records. Introduce shared identity/reference services incrementally rather than performing a risky bulk rewrite of all domain tables.

**Acceptance tests**

- The same customer is referenced consistently by Sales and Finance.
- The same vendor is referenced consistently by Procurement and Finance.
- Employee identity remains HR-owned.
- Duplicate identifiers are rejected or resolved through a documented process.
- Archiving a master does not destroy historical transactions.

**Exit condition:** Modules share stable master references and no longer create independent copies of the same business identity.

### Phase 5 — Document Management

**Priority:** P1

**Backend work**

Implement:

- Document metadata.
- Upload and retrieval service.
- Private storage adapter.
- Document-to-record attachment relationship.
- File type and size validation.
- File integrity checks.
- Authorized download.
- Document status and deletion/archival policy.
- Basic version history.
- Document audit events.

Documents should be attachable to records from Sales, Procurement, Finance, HR and Manufacturing through the same shared service.

Store file metadata in the tenant database and file contents in private storage. Do not store uploaded binaries directly in business-record tables or expose permanent public file URLs.

**Frontend work**

- Upload attachment.
- View document details.
- Download authorized documents.
- Manage attachments on business records.
- View basic document history.

**Acceptance tests**

- Users cannot access documents belonging to another tenant.
- Users cannot download a document without access to its underlying record.
- Invalid file types and oversized files are rejected.
- Replacing an attachment preserves the required history.
- Document operations are audited.

**Exit condition:** At least two different business modules use the same secure document service.

### Phase 6 — Notifications and Event Infrastructure

**Priority:** P1

**Backend work**

Build:

- Notification event catalogue.
- Shared event publisher.
- Transactional outbox.
- Notification records.
- Delivery attempts and retry handling.
- Recipient resolution.
- Read/unread state.
- Idempotent event processing.

Initial event types:

- Approval requested.
- Approval approved, rejected or returned.
- User invitation.
- Account activation.
- Access or role change.
- Important security event.
- Selected operational events from consuming modules.

Implement in-app notifications for the MVP. Use transactional email for account invitation and recovery; general email notifications can follow.

**Frontend work**

- Notification centre.
- Unread notification indicator.
- Notification details.
- Linked record navigation.
- Mark as read.

**Acceptance tests**

- Notifications are not published for transactions that roll back.
- Duplicate event delivery does not create duplicate notifications.
- Only intended recipients can read their notifications.
- Failed delivery attempts can be retried.

**Exit condition:** At least two modules publish events into the shared notification infrastructure.

### Phase 7 — Reusable Workflow and Approval Engine

**Priority:** P1

**Backend work**

Create the reusable workflow components:

- WorkflowDefinition
- WorkflowVersion
- WorkflowStep
- ApprovalRequest
- ApprovalDecision
- ApprovalAssignment

Support the MVP lifecycle:

**Draft → Submitted → Pending → Approved / Rejected / Returned / Cancelled**

Implement:

- Configurable approver resolution.
- Sequential approval steps.
- Request submission and validation.
- Approver authorization.
- Self-approval prevention.
- Approve, reject and return.
- Reason and decision history.
- Resubmission.
- Workflow configuration versioning.
- In-flight request snapshots.
- Audit and notification integration.

The requester must not be allowed to choose an arbitrary approver.

**Important architectural boundary**

Core manages workflow routing and decisions. The domain module owns the business consequences.

For example, Core may approve a purchase requisition, but Procurement owns the resulting requisition state and subsequent purchase process.

**Migration strategy**

Move the current department/HOD approval logic out of the approvals API route into the shared approvals module. Retain a compatibility path during migration, and remove purchase-requisition-specific logic from the generic engine.

**Frontend work**

- Workflow Configuration
- My Pending Approvals
- Approval Request Details
- Approval History
- Approval and Return Actions

**Acceptance tests**

- The engine works for at least two distinct modules.
- Requesters cannot select unauthorized approvers.
- Self-approval is prevented.
- Invalid state transitions are rejected.
- Approval decisions are audited.
- Workflow changes do not silently alter in-flight requests.
- Business transactions cannot execute before required approval.

**Exit condition:** Two different modules use the same reusable approval engine without implementing separate approval machinery.

### Phase 8 — Core Administration and Module Integration

**Priority:** P1

Connect the eight capabilities into a coherent Core experience.

Required administration areas:

1. Organization Management
2. User Management
3. Roles and Permissions
4. Master Data Controls
5. Audit & Activity
6. Notifications
7. Document Management
8. Workflow Configuration

Integrate the shared services with:

- Sales
- Procurement
- Inventory
- Finance
- HR
- Manufacturing

Each module should consume Core APIs and shared policies rather than create its own isolated version.

**Exit condition:** Users experience one consistent administration and authorization model across the ERP.

### Phase 9 — Security, Regression and Release Hardening

**Priority:** P0 — Required before declaring Core MVP complete

Run:

- Backend unit and integration tests.
- Tenant-isolation tests.
- PostgreSQL migration and provisioning tests.
- API authorization tests.
- Document access tests.
- Workflow state-transition tests.
- Notification delivery tests.
- Frontend typecheck and production build.
- Browser-level administrative workflows.
- Regression tests across existing HR and business functions.
- Manual staging verification with real tenant accounts.

**Release gate**

Core MVP cannot be marked complete simply because all screens load. All acceptance criteria in Section 10 must pass.

## 6. Cross-module acceptance scenarios

These scenarios are the final proof that Core works as a platform.

| Scenario | Expected result |
|---|---|
| User from Tenant A requests a Tenant B record | Access denied |
| Employee is created in HR | No login account is automatically created |
| Tenant administrator creates a user | Only permitted roles and scopes are assigned |
| Administrator deactivates a user | Access is revoked; history remains |
| User accesses a protected API directly | Backend permission check is enforced |
| Sales creates an approval request | Shared workflow engine routes it |
| Procurement creates an approval request | Same workflow engine processes it |
| Approver makes a decision | Audit and notification events are generated |
| User uploads a document | Secure document service stores it and checks access |
| Business transaction rolls back | Its transactional audit/event records do not falsely indicate success |
| Master is shared by two modules | Both reference the same authoritative identity |

## 7. Repository and migration strategy

Target repository organization should evolve incrementally toward:

    backend/app/
        modules/
            core/
                identity/
                organization/
                authorization/
                master_data/
                audit/
                notifications/
                documents/
            approvals/
                models.py
                schemas.py
                service.py
                policies.py

        api/
            routes/
                core/
                approvals.py

        services/
            event_dispatcher.py
            storage.py

This is the target organization, not a requirement to move every existing file in one large refactor.

### Migration rules

1. Tenant-owned Core tables belong in the tenant Alembic migration stream.
2. Platform control-plane tables belong in control_alembic.
3. Never introduce a second independent migration sequence for the Core module.
4. Verify the current migration heads before creating each migration.
5. Preserve existing user, employee, branch, master and audit records.
6. Use compatibility adapters while transitioning legacy routes.
7. Test both clean database provisioning and upgrades of existing tenant databases.
8. Do not force-reset or rewrite an existing tenant database to make a migration pass.

## 8. Priority and execution order

| Priority | Phase | Main outcome |
|---|---|---|
| P0 | Phase 0 | Baseline and implementation decisions |
| P0 | Phase 1 | Organization and Identity |
| P0 | Phase 2 | Authorization |
| P0 | Phase 3 | Audit |
| P1 | Phase 4 | Shared Master Data |
| P1 | Phase 5 | Documents |
| P1 | Phase 6 | Notifications |
| P1 | Phase 7 | Workflow and Approvals |
| P1 | Phase 8 | Administration and integration |
| P0 | Phase 9 | Release hardening |

The order reflects dependencies, not a rule that every phase must be fully finished before development can begin on the next. Each phase should produce a testable vertical slice.

## 9. Definition of Core MVP complete

Core MVP is complete only when:

- [ ] Organization and tenant boundaries are enforced.
- [ ] User provisioning and account lifecycle work.
- [ ] Role and permission evaluation is centralized.
- [ ] Backend authorization is applied consistently.
- [ ] Shared masters have clear ownership and stable references.
- [ ] Important activity is auditable.
- [ ] Documents are securely stored and accessed.
- [ ] Notifications are generated reliably.
- [ ] Multiple modules use the shared approval engine.
- [ ] Cross-tenant access tests pass.
- [ ] Existing module and HR regression tests pass.
- [ ] Database provisioning and migration tests pass.
- [ ] Manual staging acceptance is recorded.

## 10. First implementation milestone

The first coding milestone is:

**CORE-001 — Identity, Organization and Authorization Foundation**

It starts with the exact branch baseline, migration heads, existing identity model and target organization/authorization data model. Then implement organization structures, account lifecycle and the centralized authorization model in dependency order.

Do not begin by building the notification bell, document upload UI or approval screens. Those features depend on identity, access control and reliable audit behavior.

### CORE-001 initial task sequence

1. Verify source baseline and current integration branch head.
2. Run or inspect current backend, tenant-isolation, migration and frontend CI checks.
3. Inspect tenant and control-plane migration heads.
4. Produce current-to-target entity mapping and migration plan.
5. Define organization, user, role and assignment data model changes.
6. Define compatibility approach for User.role and RolePermissionGrant.
7. Add migration and model tests before changing production behavior.
8. Implement the first backend vertical slice.
9. Add API tests for positive and negative authorization cases.
10. Add or update the Core administration UI only after the API contract is stable.

**CORE-001 exit condition:** Organization structures, account lifecycle and centralized authorization work with migration safety, tenant isolation and regression tests.

## 11. Engineering rules for the implementation

1. Build shared backend services before module-specific UI.
2. Do not duplicate approvals, files, notifications or permission logic inside business modules.
3. Preserve tenant isolation on every database query, API, file operation and background task.
4. All protected operations must be authorized server-side.
5. Fail closed when identity, scope or permission context is missing or ambiguous.
6. Preserve historical records and audit attribution when users or masters are deactivated.
7. Keep domain business consequences inside their owning modules.
8. Do not introduce breaking database changes without a tested migration and compatibility plan.
9. Every phase must include tests and explicit exit criteria.
10. Do not mark a feature complete because its UI exists; completion requires working behavior and passing acceptance tests.

**Final engineering rule:** Build the shared backend service first, expose its API, test its security, then connect the frontend and consuming modules. Do not build a screen and treat the existence of that screen as implementation completion.
