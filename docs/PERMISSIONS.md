# Permissions and Role Matrix

> **Status:** **Approved** (Phase 0 signed off 2026-12-14). The role templates are **editable starting points**, not hardcoded roles (requirements §7).
> **Rules:** Rule §16 and D-019. Enforcement is described in [SECURITY.md](SECURITY.md) §4. Data model: [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) §5. Module ids: [MODULE_REGISTRY.md](MODULE_REGISTRY.md).

---

## 1. Model

```text
permission  (code in the form module[.resource].action, declared in each module's code, synced to the DB)
   └─ granted to a role, with a data scope   (role_permissions)
        └─ role assigned to a user, within a scope   (role_assignments: organization, branch, department, or project)
```

**How permissions combine**

- A user's **effective permission** for an action is the union of every active assignment that grants it.
- When several grants apply, the **widest data scope** wins.
- Assignments can be time-boxed with `valid_from` and `valid_until`.

**Where checks happen**

- **Every check happens in FastAPI.** The mobile app only hides what the user cannot use.
- Records outside the user's scope return `404`. A visible record with a forbidden action returns `403 permission_denied` (API_CONVENTIONS §7).

**Implicit self-service rights** need no permission.

- Every internal user may view and edit their own profile contact fields, preferences, sessions, MFA settings, and notifications.
- They may also act on workflow tasks assigned or delegated to them.
- *As built (P2-05, D-091):* notifications belong to an organization, so their routes use `require_membership("notifications")`: the caller must belong to the active organization, the module must be on there, and a required password change comes first. Someone who reaches an organization only through a group-wide grant has no notifications there (`403 permission_denied`).
- Every internal user is automatically given the `employee` template (§5).

*As built (P1-12, D-072):*

- A grant in the active organization is the union of three sources:
  - the user's live assignments there;
  - live organization-wide assignments in other organizations whose role grants the permission at `all`;
  - the `employee` template, which every current (active or suspended) employee of the organization holds without an assignment.
- A user who holds any role that requires MFA, without MFA turned on, is refused every permission check with `403 mfa_enrollment_required` until they enroll ([SECURITY.md](SECURITY.md) §3.7).
- Permissions are declared in code with their EN and AR descriptions in the module's locale catalogs (`permissions.<code>`). `sync_permissions` keeps the table in line: it deprecates a removed code rather than deleting it, and a deprecated permission grants nothing.

## 2. Permission Identifier Rules

| Rule | Example |
|---|---|
| Primary resource: `<module>.<action>` | `projects.view`, `projects.create` |
| Sub-resource: `<module>.<resource>.<action>` (resource plural) | `projects.tasks.update`, `finance.journal_entries.post` |
| Field-level or confidential: `<module>.<field_group>.view` | `employees.national_id.view` |
| Standard actions | `view`, `create`, `update`, `delete`, `approve`, `export`, `manage` (configuration) |
| Domain actions | `post`, `reverse`, `submit`, `assign`, `issue`, `receive`, `authorize`, `lock`, `suspend`, `unlock`, `sign_off` |

## 3. Data Scopes

| Scope | A user with this scope sees… |
|---|---|
| `own` | Records they created, own, are assigned to, or are the subject of |
| `team` | `own`, plus records of members of teams they lead, and their direct and indirect reports (through `employees.manager_employee_id`) |
| `project` | Records belonging to projects where they hold a project-scoped role assignment or are a project member |
| `department` | Records in their department **and its sub-departments** (`departments.path` prefix) |
| `branch` | Records in their branch |
| `organization` | All records in the active organization |
| `all` | All organizations in the deployment. Group-level only. Cross-organization queries are audited. |

A role assignment's scope **narrows** the scope its permissions grant. For example, `department_manager` assigned to the Automation department sees `department` data for that department only.

*As built (P1-12, D-072):*

- **Anchors:**
  - An assignment to a branch or department caps its role's scopes at that place.
  - A narrower scope, or one with no cap, is anchored to the user's own employee record: their branch, their department's subtree, their team, or themselves.
  - Narrow grants add their reaches together. A scope with nothing to anchor to, such as `team` for someone with no employee record, is no grant at all.
  - `project` reaches the user's own records, and the projects they manage or are a member of (P5-01, D-135). A role given over one project reaches that project alone (P5-04, D-139).
- **Reads and changes:**
  - Reads (`*.view`) accept a narrow grant, and lists and records are filtered to its reach. Anything outside it is `404`.
  - Every other action changes the organization's records, so it needs an `organization` or `all` grant (`403 permission_denied` otherwise).
- **Per module:**

  | Module | What a narrow grant reaches |
  |---|---|
  | `organizations` | The branches and departments in reach (and their teams and positions); the active organization itself |
  | `employees` | The employees in reach |
  | `users` | The accounts of the employees in reach, and the caller's own account |
  | `access` | The role assignments of those accounts. The catalogue and the roles have no data scope. |
  | `documents` | The documents whose owner is in reach, and the caller's own. Here a narrow grant also allows changes (`update`, `delete`) to the documents it reaches, because a document is its owner's, not the organization's setup (D-092). Folders have no data scope: whoever holds a level's permission sees its folders. Whoever sees another module's record reads its internal documents there, without a grant over them; above internal, these rules hold (D-125). |
  | `calendar` | For `calendar.events.create`, the audience one may address: `own` means only people one invites, `department` also one's department, `organization` everyone. For `calendar.events.manage`, the departments whose events one sees and changes (D-093). Nobody's grant opens a meeting that only its invitees see. `calendar.view` has no data scope: each event has its own audience. |
  | `crm` | The customers whose account manager is in reach, the leads and opportunities whose sales representative is, and the activities of whoever does them. Here a narrow grant also allows changes to what it reaches, as with documents. Whoever sees a lead or an opportunity sees its customer, and whoever sees any of them sees its activities. Whoever may change a customer or an opportunity adds documents of the library that they read to it, and takes them off (D-125). The lists of §4.3 are the organization's (D-121, D-122). |
  | `sales` | The quotations whose owner is in reach. Here a narrow grant also allows changes to what it reaches, as in the CRM. `sales.quotations.cost_view` shows costs and margins of the quotations whose owner it reaches. A quotation's approvers read it while they decide, without a grant. Its customer is one the caller sees in the CRM (D-126). Whoever reads a quotation may have its PDF, which never shows costs; an approved revision's kept PDF is downloaded by whoever reads the quotation, and a preview only by whoever asked for it (D-127). |
  | `tenders` | The tenders whose owner is in reach. Here a narrow grant also allows changes to what it reaches, as in sales. The commercial offer shows only to whoever sees the quotation in sales. Whoever sees a tender reads its documents, as the documents module decides (D-125, D-129). |
  | `contracts` | The contracts whose owner is in reach, and a narrow grant also allows changes to what it reaches. Their approvers, and those of their variations, read them while they decide. The figures show where `contracts.financials.view` reaches (D-130). |

## 4. Permission Catalogue

### 4.1 Phase 1 (full list)

| Module | Permission | Notes |
|---|---|---|
| `users` | `users.view`, `users.create`, `users.update` | Staff and external user accounts. An account belongs to the organizations where it has a current employee record or a live role assignment. An organization-wide grant reaches the organization's members, and `all` reaches every account. Changing an account that also belongs to another organization needs `all` (D-064, D-072). **Built (P1-09, P1-12).** |
| | `users.export` | Registered with the shared export service |
| | `users.suspend`, `users.unlock` | `suspend` also covers reactivating. Suspending revokes all of the user's sessions; nobody can suspend themselves. **Built (P1-09).** |
| | `users.reset_mfa` | **Sensitive**, requires step-up. Turns MFA off and ends every session of the user. **Built (P1-11).** |
| | `users.sessions.revoke` | Revoke another user's sessions. **Built (P1-09).** |
| (any signed-in user) | none | `/me`, `/me/password`, `/me/mfa`, `/me/sessions`, `/me/email-verification`, `/auth/reauthenticate`, and `/auth/logout` need only a signed-in user. Turning off one's own MFA, new recovery codes, and ending all other sessions also need step-up (§9). While a password change is required, every permission check answers `403 password_change_required` (D-063). |
| `access` | `access.permissions.view` | Read the permission catalogue. No data scope applies. **Built (P1-12).** |
| | `access.roles.view`, `access.roles.create`, `access.roles.update`, `access.roles.delete` | `view` has no data scope. `super_admin` is a system role and cannot be changed. Changing a template needs `all`, templates are never deleted, and a custom role that was ever assigned can't be deleted. Custom roles can't grant `all`. **Built (P1-12).** |
| | `access.assignments.view` | A narrow grant shows the assignments of the accounts in its reach. **Built (P1-12).** |
| | `access.assignments.manage` | **Sensitive**, requires step-up. Users can never grant roles to themselves (SoD-06). **Built (P1-12).** |
| `organizations` | `organizations.view` | The organization structure: companies, branches, departments, teams, positions, cost centers, and business locations. **Built (P1-08).** A narrow grant shows the locations of its branches and those of no branch (P3-04). |
| | `organizations.create`, `organizations.update` | Companies and legal entities. `create` needs the `all` scope. With `update`, changing the parent organization or the status also needs `all` (D-052). |
| | `organizations.branches.manage`, `organizations.departments.manage`, `organizations.teams.manage`, `organizations.positions.manage` | Create, update, activate, deactivate, and delete (when unreferenced) |
| | `organizations.cost_centers.manage` | Cost centers. Changes need an organization-wide grant; reading them needs `organizations.view`. **Built (P2-09, D-095).** |
| | `organizations.locations.manage` | Business locations, with their coordinates. Changes need an organization-wide grant; reading them needs `organizations.view`. **Built (P3-04, D-103).** |
| `employees` (HR) | `employees.directory.view` | Basic directory: name, position, department, work contacts, and reporting lines, for active employees only. Every internal user holds it through the `employee` template. **Built (P1-08b).** |
| | `employees.view` | The full employee record, excluding restricted fields, including suspended employees and leavers. **Built (P1-08b).** With their qualifications, certificates, experience, and skills, and the papers of those (P3-02, D-101). |
| | `employees.create`, `employees.update` | **Maintained by HR:** `create` also imports employees from a file, with `employees.contracts.manage` when it has contracts (P3-13, D-112). Placement (branch, department, team, position), direct manager, department-head and team-lead flags, and the login-account link (P1-09). `update` also covers the status actions: suspend, reinstate, end employment. **Built (P1-08b).** Also the photo, and what an employee brings with them: qualifications, certificates, experience, and skills (P3-02). |
| | `employees.delete` | Delete only records that nothing references yet; otherwise end the employment. **Built (P1-08b).** |
| | `employees.contracts.view` | Employment contracts, and the types they choose from. They hold no salary (D-099). A narrow grant shows the contracts of the employees in its reach. **Built (P3-01, D-100).** |
| | `employees.contracts.manage`, `employees.employment_types.manage` | Add, change, and delete contracts; the organization's list of employment types. **Built (P3-01).** |
| | `employees.personal_details.view`, `employees.personal_details.manage` | **Sensitive.** Date of birth, gender, marital status, nationality, private contact details, and emergency contacts. The national ID can be written with `manage`, but is only shown as present or missing. **Built (P3-01).** |
| | `employees.national_id.view` | **Sensitive.** The national ID itself, by a request of its own; each one is audited. **Built (P3-01).** |
| | `employees.bank_accounts.view` | **Sensitive.** Employees' bank accounts. The number is shown by its last characters; the whole of it is a request of its own under the same permission, and each one is audited. **Built (P3-02, D-101).** |
| | `employees.bank_accounts.manage` | **Sensitive.** Add, change, and remove accounts, and choose the primary one. **Built (P3-02).** |
| | `employees.skills.manage` | The organization's list of specializations and skills. Reading it needs `employees.view`. **Built (P3-02).** |
| | `employees.export` | Registered with the shared export service, which doesn't exist yet (D-062) |
| `audit` | `audit.view` | **Sensitive**. The audit trail, and verifying the hash chains (organization-wide grants only; `all` verifies every chain). An organization-wide grant shows the organization's events and the account events of its members; a narrower one, what the accounts in its reach did (D-073). **Built (P1-13).** |
| | `audit.export` | Requires step-up. Arrives with the shared export service. |
| | `audit.login_history.view`, `audit.security_events.view` | The members' sign-ins and security events. Sign-in attempts that matched no account need `all`. **Built (P1-13).** |
| `settings` | `settings.view` | The organization's flags, module switches, security policy, branding, and document sequences. **Built (P1-14, P2-02).** |
| | `settings.modules.manage`, `settings.feature_flags.manage` | Organization-wide grants only. A flag's deployment-wide choice needs `all` (D-074). **Built (P1-14).** |
| | `settings.password_policy.manage`, `settings.branding.manage` | `settings.password_policy.manage` is **sensitive** and requires step-up (§9). **Built (P1-14).** |
| | `settings.sequences.manage` | Document number formats and the next number. Organization-wide grants only; reading the sequences needs `settings.view` (D-088). **Built (P2-02).** |
| | `settings.currencies.manage` | Which currencies are in use. Every organization shares the list, so it needs `all`. Reading it needs no permission. **Built (P2-09, D-095).** |
| `dashboard` | `dashboard.executive.view` | **Sensitive**. Executive KPI widgets. Other widgets require the permissions of the module they come from. |

### 4.2 Phase 2

| Module | Permissions |
|---|---|
| `approvals` | `approvals.tasks.act`: the inbox, and deciding, delegating, or commenting on one's own tasks and those delegated to one. The routing decides which tasks are whose, not a scope; every employee holds it through the `employee` template. Delegating one's own tasks needs only this. **Built (P2-03).** · `approvals.requests.view` (scoped by the requester): oversight of every request. One approval is also read by the people in it, that is its requester, whoever prepared the record, and its approvers, past ones included, without any permission (D-096). **Built (P2-03).** · `approvals.workflows.view`: the approval configuration, that is workflows with their versions and steps, request types, and forms (widened in P2-04), and the names of the organization's roles and of the people a step names (D-096) · `approvals.workflows.manage` (changes and the unassigned queue need organization-wide grants). **Built (P2-03).** · `approvals.delegations.manage`: other people's delegations. **Built (P2-03).** · `approvals.requests.create`: raising one's own generic requests and following them; every employee holds it through the `employee` template, and a request is its requester's alone. **Built (P2-04).** · `approvals.request_types.manage`, `approvals.forms.manage`: changes need organization-wide grants. **Built (P2-04).** · `approvals.requests.export`: registered with the shared export service, which doesn't exist yet |
| `documents` | `documents.view`, `documents.create`, `documents.update` (also versions, archiving, submitting, and the download history), `documents.delete`. All but `create` are scoped by the document's owner. · `documents.confidential.view` and `documents.restricted.view` (**sensitive**, scoped the same way) open those levels, besides `documents.view`; `restricted` opens both. · `documents.folders.manage`: folders, organization-wide grants only. · `documents.retention.manage`: categories and retention policies (changes need organization-wide grants), and the policy of a document in reach. **Built (P2-06, D-092).** · A record's documents (`/document-links`, D-125) need no permission of their own: the record's module says who sees the record and who may change it, and linking also needs the document to be readable in the library. · There is no `documents.approve`: the workflow decides who approves. · `documents.export`: registered with the shared export service, which doesn't exist yet |
| `calendar` | `calendar.view`, `calendar.events.create`, `calendar.events.manage` · `calendar.work_calendars.manage`, `calendar.holidays.manage` |
| `finance` (structures) | Organization-wide grants only, for reading too. · `finance.view`: journals, fiscal years, exchange rates, partners, and the settings · `finance.accounts.view`: the chart of accounts and the account roles · `finance.accounts.manage`: those and the journals · `finance.fiscal_years.manage` · `finance.periods.lock` (**sensitive**, step-up): locking and unlocking · `finance.exchange_rates.manage` · `finance.journal_entries.view` · `finance.journal_entries.create`: drafts; only its preparer edits one · `finance.journal_entries.post` (SoD-02) · `finance.journal_entries.reverse` · `finance.analytic_accounts.view` · `finance.settings.manage` (**sensitive**, step-up): the dual-control amount. **Built (P2-09, D-095).** `finance.tax_codes.manage` comes with the tax codes (Phase 7). |
| `integrations` | `integrations.view` · `integrations.manage` (step-up) |
| `notifications` | `notifications.types.manage`: which notification types the organization sends, and whether by email and push. Organization-wide grants only. A user's own notifications, choices, and devices need no permission (§3). **Built (P2-05, D-091).** |
| `search` | No permissions of its own; every member may search. Each source needs its module's permission: `employees.directory.view`, `documents.view` (with the confidentiality levels), `approvals.requests.create` (one's own requests only), and `calendar.view`. Without it, that source finds nothing. **Built (P2-08, D-094).** |

### 4.3 Later Phases (core set; refined when each phase starts)

| Module | Permissions (`*` = sensitive) |
|---|---|
| `employees` | Complete in §4.1. Salaries are `payroll.compensation.view`'s (D-099). A file is as open as the record it belongs to, and nothing medical is kept, so neither has a permission (D-101). |
| `attendance` | view · `attendance.schedules.manage` (shifts, work schedules, and who works them). **Built (P3-04, D-103).** `attendance.view` shows the days of the employees in its reach, and the shifts and schedules, which are nobody's, at any scope. · `attendance.records.manage` (attendance entered for an employee in reach, never for oneself, and recorded days counted again) · `attendance.policies.manage` (the grace, the absences, and the limits; organization-wide grants only). **Built (P3-05, D-104).** Corrections and overtime are approved through workflows, and asking for one needs no permission. |
| `leave` | view (balances, the ledger, and requests of the employees in its reach, without what they are for; types and policies at any scope) · `leave.types.manage` · `leave.policies.manage` (the rules and the leave year; like the types, organization-wide grants only) · `leave.requests.manage` (leave entered for an employee in reach, never for oneself, and approved leave cancelled) · `leave.balances.adjust`* · `leave.calendar.view` (who is away, never what for) · `leave.documents.view`* (the reason and the documents). **Built (P3-08, D-107).** Asking for leave needs no permission, and it is approved through workflows. |
| `timesheets` | view (sheets that employees in its reach sent, and who sent none; never a draft) · `timesheets.activities.manage` (activity codes, and the day a week begins; organization-wide grants only) · `timesheets.reopen` (approved sheets of employees in reach, never one's own) · export (with the export service). **Built (P3-10, D-109).** Filling in one's own needs no permission, and approval goes through workflows. |
| `employee_services` | view (the services, and what was asked of the departments in its reach, with the files) · `employee_services.requests.fulfil` (doing it for a department in reach, never what one asked for oneself) · `employee_services.catalogue.manage` (organization-wide grants only). **Built (P3-12, D-111).** Seeing what one can ask for, asking (with `approvals.requests.create`), and following it need no permission of this module. |
| `communication` | `communication.announcements.view` (the audience decides who reads one, not a scope) · `communication.announcements.publish` (writing, publishing, correcting, and withdrawing: for a department in reach, and for everybody with an organization-wide grant). **Built (P3-12, D-111).** · `communication.discussions.participate` · `communication.messages.use` (Phase 9) |
| `payroll` | view · `payroll.compensation.view`*, `payroll.compensation.manage`* · `payroll.runs.prepare` · `payroll.runs.review` · `payroll.runs.approve`* (step-up) · `payroll.payments.authorize`* (step-up) · `payroll.payslips.view_all`* · `payroll.rules.manage`* · `payroll.loans.manage` · `payroll.export`* |
| `recruitment` | view · `recruitment.vacancies.manage` · `recruitment.candidates.manage` · `recruitment.interviews.feedback` · `recruitment.offers.approve` · `recruitment.hire` |
| `performance` | view · `performance.evaluations.manage` · `performance.objectives.manage` · `performance.kpis.manage` |
| `crm` | view, create, update, delete (customers, leads, and opportunities of the people in its reach; `create` also qualifies a lead, and imports customers and their contacts from a file, as their account manager, P4-11, D-132) · `crm.pipeline.manage` (stages, segments, lead sources, and reasons for losing; organization-wide grants only, and `crm.view` at any scope reads them) · `crm.activities.manage` (calls, meetings, and follow-ups of the people in its reach). Seeing a lead or an opportunity shows its customer too. · export (with the export service). **Built (P4-01 and P4-02, D-121, D-122).** |
| `sales` | view, create, update (also the bill of quantities, a new revision, sending for approval and to the customer, and the customer's answer), delete (a quotation never sent for approval), for the quotations of the people in its reach · `sales.quotations.cost_view`* (costs and margins of those quotations) · export (with the export service). Approving is the workflow's, routed by its resolvers. **Built (P4-05, D-126).** |
| `tenders` | view, create, update (also the deadlines, the offers, not bidding, and the issuer's cancellation), delete (an open tender without documents, opened by mistake), for the tenders of the people in its reach · `tenders.submit` (handing a tender in, and whether it was won or lost: an **A** in the role matrix) · `tenders.documents.manage` (linking library documents to those tenders and taking them off) (D-129) |
| `contracts` | view, create (converting an accepted quotation or an awarded tender), update (also the milestones, the guarantees, the documents, sending for approval, signing, completing, and terminating), delete (one never approved), for the contracts of the people in its reach · `contracts.financials.view`* (the expected cost, the margin, and the cost estimates of variations) · `contracts.variations.manage` (raising variation orders and sending them for approval) · `contracts.amendments.manage` (the customer's answer, which amends the contract). Approving a contract or a variation is the workflow's, routed by its resolvers. **Built (P4-09, D-130).** |
| `projects` | view, create (from a signed contract the caller sees, or without one), update (also the manager, the documents, and what becomes of it), delete (one in planning, without documents), `projects.members.manage`, `projects.costs.view`* (today what the contract is worth), `projects.categories.manage` (the types of projects; organization-wide grants only). `projects.tasks.manage` (the plan: structure, tasks, and milestones). `projects.budgets.view`* (the budget against what was spent), `projects.budgets.manage` (preparing one and sending it for approval). **Built (P5-01 to P5-03, D-135 to D-137).** · export · `projects.site_reports.submit` · `projects.engineering_docs.manage` · `projects.change_requests.approve` |
| `procurement` | view · `procurement.requests.create` (asking for purchases, for what the grant reaches or one's own department. **Built, P6-07, D-167**) · `procurement.rfqs.manage` (asking suppliers for quotations, and writing down what they answer) · `procurement.quotations.compare` (selecting one) (**both built, P6-08, D-168**, organization-wide grants only) · `procurement.orders.create` (making orders, and sending, changing, and cancelling them. **Built, P6-09, D-169**, organization-wide grants only. Approving one is the workflow's, so there is no `procurement.orders.approve`) · `procurement.receipts.create` (what suppliers deliver, and what goes back) · `procurement.inspections.record` (accepting or rejecting it) (**both built, P6-10, D-170**, within the grant's reach: the order, or its warehouse) · `procurement.supplier_invoices.view`* (suppliers' invoices, and the match tolerances) · `procurement.supplier_invoices.manage` (entering, matching, and cancelling them, and spreading their charges over goods) · `procurement.match_exceptions.approve`* (deciding on one that doesn't match, and changing the tolerances) (**all three built, P6-11, D-171**, organization-wide grants only) · `procurement.suppliers.manage` (suppliers with their categories, contacts, prices, and evaluations, and importing them from a file, D-174) · `procurement.suppliers.approve` (the approved list) · `procurement.prices.view`* (what suppliers ask) · `procurement.bank_details.manage`* (SoD-09). **Built, P6-06, D-166:** view and the last four; view reads every supplier at any scope, and the others need an organization-wide grant |
| `inventory` | view (the whole catalogue at any scope) · `inventory.products.manage` (products, categories, manufacturers, and units, a product's documents, and importing products from a file, D-174; organization-wide grants only. **Built, P6-01, D-161**) · `inventory.warehouses.manage` (warehouses and bins, and reorder points) · `inventory.moves.create` (receipts, issues, transfers, returns) (**both built, P6-02, D-162**: a branch's grant reaches the branch's warehouses, and so does `inventory.view` for stock) · `inventory.reservations.manage` (keeping stock and releasing it) · `inventory.counts.manage` · `inventory.adjustments.approve`* · `inventory.negative_stock.approve`* (both decide on what somebody else asked for with `inventory.moves.create`, SoD-08) (**all four built, P6-03, D-163**, for the branch's warehouses too) · `inventory.valuation.view`* (what stock cost; stating a receipt's cost needs it too. **Built, P6-02**) |
| `finance` (Phase 7) | `finance.invoices.create`, `finance.invoices.approve` (above the organization threshold, before posting), `finance.invoices.post` · `finance.payments.prepare` · `finance.payments.authorize`* (step-up) · `finance.bank_reconciliation.manage` · `finance.expenses.review` · `finance.budgets.manage` · `finance.fixed_assets.manage` · `finance.reports.view`, `finance.reports.export` · `finance.e_invoicing.manage`* |
| `maintenance` | view · `maintenance.tickets.create`, `maintenance.tickets.assign` · `maintenance.work_orders.execute`, `maintenance.work_orders.manage` · `maintenance.contracts.manage` · `maintenance.plans.manage` · `maintenance.reports.sign_off` |
| `assets` | view · `assets.manage` · `assets.assign` · `assets.dispose` |
| `qhse` | view · `qhse.inspections.record` · `qhse.incidents.report` · `qhse.incidents.restricted.view`* · `qhse.ncr.manage` · `qhse.capa.manage` · `qhse.risks.manage` |
| `restaurant` | view (place orders) · `restaurant.manage` · `restaurant.orders.export` · `restaurant.subsidies.manage` |
| `portals` | `portals.customer.access` and `portals.supplier.access` (external roles only) · `portals.accounts.manage` (internal staff invite or deactivate external users) |
| `reporting` | view · `reporting.reports.run` · `reporting.reports.schedule` · `reporting.templates.manage` · export |
| `ai_assistant` | `ai_assistant.use` (always with the user's own permissions) · `ai_assistant.manage`* (provider configuration and external-provider authorization; step-up) |

## 5. Role Templates

The templates are seeded once and are group-wide: the same definitions apply in every organization (D-072). Administrators with an `all` grant can edit them. Each organization creates its own custom roles, for example by starting from a template's permissions (requirements §7). `super_admin` is the only non-editable system role.

| Role id | Purpose | MFA |
|---|---|---|
| `super_admin` | Break-glass platform administration. Holds every permission at `all` scope, and its use is audited. | Required |
| `ceo` | Group-wide oversight and final approvals | Required |
| `general_manager` | Organization-wide oversight and approvals | Required |
| `department_manager` | Line management of a department: team visibility and approvals | Recommended |
| `hr_manager` | HR administration, including sensitive HR data and payroll review | Required |
| `hr_officer` | HR operations and payroll preparation | Required |
| `finance_manager` | Finance administration, posting, payment authorization, payroll approval | Required |
| `accountant` | Accounting preparation and posting within limits | Required |
| `sales_manager` | CRM, sales, and tendering ownership | Recommended |
| `sales_engineer` | Leads, opportunities, quotations | Optional |
| `project_manager` | Delivery of the projects assigned to them | Recommended |
| `project_engineer` | Engineering execution on assigned projects | Optional |
| `site_engineer` | Site execution, reports, and inspections | Optional |
| `procurement_manager` | Procurement ownership and approvals | Recommended |
| `purchasing_officer` | RFQs, purchase orders, supplier records | Optional |
| `warehouse_manager` | Warehouse ownership for a branch | Recommended |
| `warehouse_keeper` | Stock movements and counts | Optional |
| `maintenance_engineer` | Field service on assigned work orders | Optional |
| `it_admin` | User accounts, security settings, integrations, IT assets | Required |
| `employee` | Self-service, auto-assigned to every internal user | Optional |
| `auditor` | Read-only access to everything, including audit, with export | Required |
| `external_customer` | Customer portal for their own company's records | Optional |
| `external_supplier` | Supplier portal for their own company's records | Optional |

MFA defaults follow [SECURITY.md](SECURITY.md) §3. "Required" is seeded as `requires_mfa = true`. "Recommended" and "Optional" are seeded as `false`, and an administrator can turn it on. Any custom role that holds a payroll or payment permission also requires MFA; that rule arrives with those permissions (Phase 6).

### 5.1 Seeded Phase 1 Grants

The migration that creates the roles seeds these grants (P1-12); the audit migration adds the `audit` grants (P1-13), the settings migration the `settings` grants (P1-14), the sequences migration `settings.sequences.manage` (P2-02), the approval-engine migration the `approvals` grants (P2-03), the request-types migration `approvals.requests.create`, `approvals.request_types.manage`, and `approvals.forms.manage` (P2-04), the documents migration the `documents` grants (P2-06), the calendar migration the `calendar` grants (P2-07), the cost-center, currency, and finance migrations theirs (P2-09), the HR-profile migration the new `employees` grants (P3-01), and the attendance-setup migration the `attendance` grants and `organizations.locations.manage` (P3-04). Each later phase adds its modules' grants through a data migration, following §6. `app/modules/access/tests/test_templates.py` holds the same table and fails if the seed drifts.

| Template | Grants (scope) |
|---|---|
| `super_admin` | Every permission at `all`. The permission sync (`python -m app.cli sync-permissions`) keeps this complete. The first holder is made by `python -m app.cli bootstrap-admin`, the only way to assign it outside the app (D-075). |
| `ceo` | `users.view`, `organizations.view`, `employees.directory.view`, `employees.view`, `audit.view`, `approvals.requests.view`, `approvals.workflows.view` (`all`) |
| `general_manager` | `users.view`, the three `access` views, `organizations.view`, `employees.directory.view`, `employees.view`, `audit.view`, `settings.view`, `approvals.requests.view`, `approvals.workflows.view` (`organization`) |
| `department_manager` | `users.view`, `organizations.view`, `employees.view`, `approvals.requests.view` (`department`) |
| `hr_manager` | `users.view`, `users.create`, `users.update`; the three `access` views; `organizations.view`, `organizations.update`, and the four structure `manage` permissions; `employees.directory.view`, `employees.view`, `employees.create`, `employees.update`, `employees.delete`; `audit.view`; `approvals.workflows.view`, `approvals.delegations.manage` (`organization`) |
| `hr_officer` | `users.view`, `organizations.view`, `employees.directory.view`, `employees.view`, `employees.create`, `employees.update` (`organization`) |
| `finance_manager` | `users.view`, `organizations.view`, `employees.directory.view`, `audit.view`, `approvals.workflows.view` (`organization`) |
| `sales_manager` | `users.view`, `organizations.view` (`organization`) |
| `accountant`, `sales_engineer`, `project_manager`, `project_engineer`, `site_engineer`, `procurement_manager`, `purchasing_officer`, `maintenance_engineer` | `organizations.view` (`organization`) |
| `warehouse_manager`, `warehouse_keeper` | `organizations.view` (`branch`) |
| `it_admin` | Every `users` permission; the three `access` views, `access.roles.update`, `access.assignments.manage`; `organizations.view`, `employees.directory.view`; `audit.security_events.view`, `audit.login_history.view`; every `settings` permission; `notifications.types.manage` (`organization`) |
| `employee` | `organizations.view`, `employees.directory.view`, `approvals.tasks.act`, `approvals.requests.create` (`organization`) |
| `auditor` | `users.view`, the three `access` views, `organizations.view`, `employees.directory.view`, `employees.view`, the three `audit` views, `settings.view`, `approvals.requests.view`, and `approvals.workflows.view` (`all`) |
| `external_customer`, `external_supplier` | None until the portals (Phase 9). Only accounts of the matching type can hold them. |

The three `access` views are `access.permissions.view`, `access.roles.view`, and `access.assignments.view`.

**Documents (P2-06, D-092).** Every grant has the scope the role has in §6.1's documents column.

| Grants | Templates |
|---|---|
| view | `it_admin`, `employee` |
| view, create | `site_engineer`, `warehouse_keeper`, `maintenance_engineer` |
| view, create, update | `hr_officer`, `accountant`, `sales_manager`, `sales_engineer`, `project_manager`, `project_engineer`, `procurement_manager`, `purchasing_officer`, `warehouse_manager` |
| view, create, update, confidential | `general_manager`, `department_manager`, `finance_manager` |
| view, create, update, delete, confidential, restricted | `hr_manager` |
| view, confidential | `ceo` |
| view, confidential, restricted | `auditor` |
| all, including folders and retention | `super_admin` |

The project roles reach their own documents until projects exist (Phase 5). Only `super_admin` manages folders, categories, and retention by default; an organization that wants someone else to do it makes a role for it.

**HR profile (P3-01, P3-02; D-100, D-101)**

| Grants | Templates |
|---|---|
| `employees.contracts.view` | `ceo` (`all`), `general_manager` (`organization`) |
| `employees.contracts.view`, `employees.contracts.manage` | `hr_officer` (`organization`) |
| the two above, `employees.employment_types.manage`, `employees.personal_details.view`, `employees.personal_details.manage`, `employees.national_id.view`, `employees.bank_accounts.view`, `employees.bank_accounts.manage`, `employees.skills.manage` | `hr_manager` (`organization`) |
| `employees.contracts.view`, `employees.personal_details.view`, `employees.national_id.view`, `employees.bank_accounts.view` | `auditor` (`all`) |

`department_manager` sees no contracts, and `hr_officer` no restricted details, until the owner says otherwise.

**Attendance setup (P3-04, D-103)**

| Grants | Templates |
|---|---|
| `attendance.view` | `ceo`, `auditor` (`all`); `general_manager`, `hr_officer` (`organization`); `department_manager` (`department`) |
| `attendance.view`, `attendance.schedules.manage`, `organizations.locations.manage` | `hr_manager` (`organization`), `super_admin` (`all`) |

One's own days need no permission (§6.2). The project roles get theirs with the projects (Phase 5).

**Attendance records (P3-05, D-104)**

| Grants | Templates |
|---|---|
| `attendance.records.manage`, `attendance.policies.manage` | `hr_manager` (`organization`), `super_admin` (`all`) |
| `attendance.records.manage` | `hr_officer` (`organization`) |

`attendance.view` now shows what was worked too, so its holders above see the board and the report of those in their reach.

**Leave (P3-08, D-107)**

| Grants | Templates |
|---|---|
| `leave.view`, `leave.calendar.view` | `ceo`, `auditor` (`all`), `general_manager`, `hr_manager`, `hr_officer` (`organization`), `department_manager` (`department`), `super_admin` (`all`) |
| `leave.requests.manage` | `hr_manager`, `hr_officer` (`organization`), `super_admin` (`all`) |
| `leave.types.manage`, `leave.policies.manage`, `leave.balances.adjust`, `leave.documents.view` | `hr_manager` (`organization`), `super_admin` (`all`) |

What leave is for may be medical, so a manager sees it only while they are asked to approve it.

**Timesheets (P3-10, D-109)**

| Grants | Templates |
|---|---|
| `timesheets.view` | `ceo`, `auditor` (`all`), `general_manager`, `hr_manager`, `hr_officer`, `finance_manager` (`organization`), `department_manager` (`department`), `super_admin` (`all`) |
| `timesheets.activities.manage`, `timesheets.reopen` | `hr_manager` (`organization`), `super_admin` (`all`) |

**Employee services (P3-12, D-111)**

| Grants | Templates |
|---|---|
| `employee_services.view`, `employee_services.requests.fulfil` | `hr_manager` (`organization`), `hr_officer`, `it_admin` (`department`), `super_admin` (`all`) |
| `employee_services.view` | `auditor` (`all`) |
| `employee_services.catalogue.manage` | `hr_manager` (`organization`), `super_admin` (`all`) |

**Announcements (P3-12, D-111)**

| Grants | Templates |
|---|---|
| `communication.announcements.view` | Every internal template |
| `communication.announcements.publish` | `super_admin`, `ceo` (`all`), `general_manager`, `hr_manager` (`organization`), `department_manager` (`department`) |

**Calendar (P2-07, D-093)**

| Grants | Templates |
|---|---|
| `calendar.view` | Every internal template |
| `calendar.events.create` | `department_manager` (`department`), `hr_manager` (`organization`), `project_manager` (`own`, until projects exist) |
| `calendar.events.manage`, `calendar.holidays.manage` | `hr_manager` (`organization`) |
| all, including work calendars | `super_admin` |

Only `super_admin` manages work calendars by default, because they change how leave and attendance are counted.

**Finance (P2-09, D-095).** The four views are `finance.view`, `finance.accounts.view`, `finance.analytic_accounts.view`, and `finance.journal_entries.view`.

| Grants | Templates |
|---|---|
| The four views | `ceo`, `auditor` (`all`), `general_manager` (`organization`) |
| The four views; `finance.journal_entries.create`, `finance.journal_entries.post`, `finance.exchange_rates.manage` | `accountant` (`organization`) |
| Everything but `finance.settings.manage`; also `organizations.cost_centers.manage` | `finance_manager` (`organization`) |
| Everything, also `settings.currencies.manage` | `super_admin` (`all`) |

The finance manager posts entries, so by default they don't choose the amount above which posting takes two people. Only `super_admin` does.

## 6. Role × Module Matrix (defaults)

**Legend**

- **Actions:** **V** view · **C** create · **E** edit · **D** delete · **A** approve, post, or authorize · **X** export · **M** manage configuration · **U** use (AI)
- **Scope:** `own` · `team` · `proj` · `dept` · `br` · `org` · `all` · **self** = only the user's own data, through self-service
- **Markers:** **\*** includes that module's sensitive permissions · **—** no access · **†** line-manager rights come from the user *also* holding `department_manager` for their department
- **Approvals:** an **A** in this matrix is a role capability. A specific approval task is still routed by the workflow resolver (ARCHITECTURE §10).

### 6.1 Platform and Administration

| Role | users | access | organizations | settings | audit | integrations | approval config | documents |
|---|---|---|---|---|---|---|---|---|
| super_admin | VCEDXM·all\* | VCEDM·all | VCEDM·all | M·all | VX·all | M·all | M·all | VCEDAXM·all\* |
| ceo | V·all | — | V·all | — | V·all | — | V·all | VX·all |
| general_manager | V·org | V·org | V·org | V·org | V·org | — | V·org | VCEAX·org |
| department_manager | V·dept | — | V·dept | — | — | — | — | VCE·dept |
| hr_manager | VCE·org | V·org | VCE·org | — | V·org | — | V·org | VCEDA·org\* |
| hr_officer | V·org | — | V·org | — | — | — | — | VCE·org |
| finance_manager | V·org | — | V·org | — | V·org | — | V·org | VCEA·org |
| accountant | — | — | V·org | — | — | — | — | VCE·org |
| sales_manager | V·org | — | V·org | — | — | — | — | VCEA·org |
| sales_engineer | — | — | V·org | — | — | — | — | VCE·own |
| project_manager | — | — | V·org | — | — | — | — | VCEA·proj |
| project_engineer | — | — | V·org | — | — | — | — | VCE·proj |
| site_engineer | — | — | V·org | — | — | — | — | VC·proj |
| procurement_manager | — | — | V·org | — | — | — | — | VCEA·org |
| purchasing_officer | — | — | V·org | — | — | — | — | VCE·org |
| warehouse_manager | — | — | V·br | — | — | — | — | VCE·br |
| warehouse_keeper | — | — | V·br | — | — | — | — | VC·br |
| maintenance_engineer | — | — | V·org | — | — | — | — | VC·own |
| it_admin | VCEDX·org (suspend, unlock, MFA reset) | VE·org (no self-grant) | V·org | M·org | V·org (login history, security events) | M·org | — | V·org |
| employee | — | — | V·org (structure) | — | — | — | — | V·org (internal) |
| auditor | V·all | V·all | V·all | V·all | VX·all | V·all | V·all | VX·all\* |
| external_customer, external_supplier | — | — | — | — | — | — | — | Portal only (§7) |

### 6.2 People

| Role | employees | attendance | leave | timesheets | payroll | recruitment | performance | employee services |
|---|---|---|---|---|---|---|---|---|
| super_admin | all\* | all | all | all | all\* | all | all | all |
| ceo | V·all | V·all | V·all | V·all | VA·all\* | VA·all | V·all | self |
| general_manager | V·org | V·org | VA·org | V·org | VA·org\* (final approval) | VA·org | VA·org | self |
| department_manager | V·dept | VA·dept | VA·dept | VA·dept | self | VC·dept (vacancy requests, interviews) | VCEA·dept | self |
| hr_manager | VCEDX·org\* (including placement and managers) | VCEDAXM·org | VCEDAXM·org\* | VX·org | VEX·org\* (review) | VCEDAXM·org | VCEDAXM·org | VCE·org (fulfil, and the catalogue) |
| hr_officer | VCEX·org (including placement and managers) | VCEX·org | VCEX·org | V·org | VC·org\* (prepare) | VCE·org | VCE·org | V·dept (fulfil their department's, D-111) |
| finance_manager | V·org (basic) | — | — | V·org | VAX·org\* (approve, authorize payment) | — | — | self |
| accountant | — | — | — | — | V·org (journal aggregates only) | — | — | self |
| sales_manager, procurement_manager, warehouse_manager | † | † | † | † | self | — | † | self |
| project_manager | V·proj (basic) | V·proj | V·proj | VA·proj | self | — | † | self |
| sales_engineer, project_engineer, site_engineer, purchasing_officer, warehouse_keeper, maintenance_engineer | self | self | self | self | self | — | self | self |
| it_admin | V·org (basic) | self | self | self | self | — | self | V·dept (fulfil their department's, D-111) |
| employee | self (view; edit contact fields) + directory·org | self (check in and out, history, correction requests) | self | self | self (own payslips) | — | self | self |
| auditor | VX·all\* | VX·all | VX·all | VX·all | VX·all\* | V·all | V·all | V·all |
| external roles | — | — | — | — | — | — | — | — |

**Employees column:** from Phase 1 the employee record, including department, team and direct manager, is maintained **by HR directly** (`hr_manager`, `hr_officer`). Other roles read it through `employees.directory.view` (basic fields) or `employees.view` within their scope. The sensitive (\*) parts are the restricted personal details and the national ID (P3-01), and the bank accounts (P3-02).

**Self:** everyone's own record is `/me/employee-profile`, which needs membership and no permission (P3-02, D-101). They read all of it, with the national ID and the account numbers covered, and change their private contact details and emergency contacts. What they are to work, day by day, is `/me/work-days`, also with no permission (P3-04, D-103). So are checking in and out (`/me/attendance`), what they worked (`/me/attendance-days`), asking for a correction or for overtime (P3-05, D-104), one's leave balances with their ledger (`/me/leave-balances`, `/me/leave-ledger-entries`), asking for leave (P3-08, D-107), and filling in and sending one's timesheets (`/me/timesheet-weeks`, `/me/timesheets`, P3-10, D-109). What one can ask for and what became of it are `/me/employee-services` and `/me/service-orders` (P3-12, D-111). Such a request is read by the employee, by whoever sees their attendance, their leave, or their timesheets, and by whoever was asked to approve it. A timesheet that wasn't sent is read by its employee alone.

### 6.3 Commercial and Projects

| Role | crm | sales (quotations, BOQ) | tenders | contracts | projects |
|---|---|---|---|---|---|
| super_admin | all | all\* | all | all\* | all\* |
| ceo | VX·all | VAX·all\* | VAX·all | V·all\* | VAX·all\* |
| general_manager | VX·org | VAX·org\* | VAX·org | V·org\* | VAX·org\* |
| department_manager | V·dept | V·dept | V·dept | V·dept | VA·dept |
| finance_manager | V·org | V·org\* | V·org | V·org\* (financial terms) | V·org\* (costs) |
| accountant | V·org | V·org | — | V·org | V·org\* |
| sales_manager | VCEDAXM·org | VCEDAX·org\* | VCEDAX·org | VCED·org\* (and variations, amendments) | V·org |
| sales_engineer | VCE·own (with their activities) | VCE·own\* | VCE·team | V·own | V·own (their customers) |
| project_manager | V·org | V·org | — | V·org | VCEAX·proj\* |
| project_engineer | — | — | — | V·proj | VCE·proj |
| site_engineer | — | — | — | — | VE·proj (tasks, site reports, inspections) |
| procurement_manager | — | — | — | V·org | V·org |
| purchasing_officer | — | — | — | — | V·org (basic, for request context) |
| warehouse_manager | — | — | — | — | V·br |
| maintenance_engineer | V·own (customer details for tickets) | — | — | — | V·proj (when assigned) |
| employee | — | — | — | — | V·proj (projects they belong to) |
| auditor | VX·all | VX·all\* | VX·all | V·all\* | VX·all\* |
| hr_manager, hr_officer, warehouse_keeper, it_admin | — | — | — | — | — |
| external_customer | Portal: their projects (approved progress), quotations (view and accept where enabled), invoices, payment status, service tickets (§7) | | | | |
| external_supplier | — | — | — | — | — |

**Contracts as built (D-130):** approving a contract or a variation is the workflow's, not a permission, so no role holds an **A** for them. The sales manager manages variations and records the customer's answer until engineering projects carry contracts out (Phase 5); the project manager sees contracts organization-wide until projects give it a project scope. Export comes with the export service.

**Projects as built (P5-01, D-135):** the grants are the matrix's for seeing projects and their costs. The project manager creates, changes, and staffs the projects they manage; the **A** is a workflow's, which may name the project's manager (P5-03), and the site engineer's **E** is moving on the tasks given to them, with site reports and inspections to come (P5-07). Only `super_admin` deletes projects and sets up their types.

**Planning as built (P5-02, D-136):** the project manager and the project engineer hold `projects.tasks.manage` over their projects. Whoever a task is given to starts, blocks, completes, and reopens it with `projects.view` alone; the service checks that it is theirs, and answers `403` otherwise. Only a planner changes, cancels, or deletes a task.

**Budgets as built (P5-03, D-137):** whoever sees what projects cost sees their budgets, and the project manager prepares those of their projects. No permission approves one: the organization's workflow says who does, and its approvers read the budget without a permission. Neither whoever sends it nor whoever wrote it approves it (SoD-01).

### 6.4 Operations

| Role | procurement | inventory | maintenance | assets | qhse |
|---|---|---|---|---|---|
| super_admin | all\* | all\* | all | all | all\* |
| ceo | VAX·all\* | VX·all\* | VX·all | VX·all | VX·all\* |
| general_manager | VAX·org\* | VX·org\* | VX·org | VAX·org | VAX·org\* |
| department_manager | VC·dept (purchase requests) | V·dept | V·dept | V·dept (custody) | VC·dept |
| hr_manager | — | — | — | V·org (custody for offboarding) | V·org\* (training, injuries) |
| hr_officer | — | — | — | V·org | V·org (training records) |
| finance_manager | VA·org\* (invoices, match exceptions) | V·org\* (valuation) | V·org | VA·org (disposal, depreciation) | — |
| accountant | V·org (supplier invoices) | V·org\* (valuation) | — | V·org | — |
| sales_manager | — | V·org (availability) | V·org (customer tickets) | — | — |
| sales_engineer | — | V·org (catalogue, availability) | V·own | — | — |
| project_manager | VCA·proj (requests, project-level approval) | VC·proj (reservations, issue requests) | V·proj | V·proj | VCE·proj |
| project_engineer, site_engineer | VC·proj | VC·proj | — | — | VC·proj (inspections, incident reports) |
| procurement_manager | VCEDAXM·org\* | V·org | V·org | V·org | V·org (supplier non-conformance) |
| purchasing_officer | VCE·org (RFQs, draft purchase orders, supplier invoice entry) | V·org | — | — | — |
| warehouse_manager | VC·br (receipts, requests) | VCEDAXM·br\* | V·br | VC·br (asset intake) | VC·br |
| warehouse_keeper | VC·br (receipts) | VCE·br (moves, counts) | — | — | VC·br (incident reports) |
| maintenance_engineer | VC·own (spare-part requests) | VC·own (issue requests) | VCE·own (assigned work orders) | V·own | VC·own |
| it_admin | VC·org (IT purchases) | — | — | VCEDA·org (IT assets) | — |
| employee | — | — | — | self (my custody, acknowledgements) | C·self (incident and near-miss reports) |
| auditor | VX·all\* | VX·all\* | VX·all | VX·all | VX·all\* |
| external_supplier | Portal: RFQs, quotations, purchase orders, delivery confirmations, invoices, approved payment status (§7) | | | | |

**Inventory as built (P6-01, D-161):** the grants are the matrix's for `inventory.view`. The catalogue is the whole organization's, so the warehouse manager holds `inventory.products.manage` for the organization and the rest for their branch. The project roles get theirs with the `project` scope (P6-15). **Units of measure are read by every member (P6-12, D-172):** asking for a purchase needs one, and may be granted without `inventory.view`.

**Stock as built (P6-02, D-162):** a star in the matrix is `inventory.valuation.view`. The warehouse manager holds it, `inventory.warehouses.manage`, and `inventory.moves.create` for their branch, and the warehouse keeper holds `inventory.moves.create` for theirs. The department manager's and the maintenance engineer's grants reach no warehouse: they read the catalogue, and the maintenance engineer's issue requests come with Phase 8.

**Stock control as built (P6-03, D-163):** the warehouse manager holds the four new permissions for their branch, and the warehouse keeper holds `inventory.counts.manage` for theirs. The keeper asks for adjustments and the manager approves them. **What the manager asks for needs another approver,** and the templates have only the super admin and another warehouse manager of the same branch: an organization with one manager gives `inventory.adjustments.approve` to somebody else too.

**Suppliers as built (P6-06, D-166):**

- **Changing suppliers:** the procurement manager holds all five permissions. The purchasing officer holds view, `procurement.suppliers.manage`, and `procurement.prices.view`, which the matrix gives no star for: nobody orders without prices.
- **The approved list:** the CEO, the general manager, and the procurement manager.
- **Prices:** those three, the auditor, the finance manager, and the purchasing officer.
- **Bank accounts:** the procurement manager and the finance manager, so that one asks and the other approves. An organization without both gives the permission to somebody else too.
- The project roles get their view with the `project` scope (P6-15).

**Purchase requests as built (P6-07, D-167):** the department manager (department), the warehouse manager (branch), the maintenance engineer (own), and the procurement manager, the purchasing officer, and the IT administrator (organization) ask for purchases. The warehouse keeper's **C** in the matrix is for receipts (P6-10), so they see their branch's requests and ask for none. Seeing requests is `procurement.view`, within its reach. Approving one is the workflow's, not a permission.

**Requests for quotation as built (P6-08, D-168):** the procurement manager and the purchasing officer ask suppliers and write their quotations down, and the procurement manager selects one. Whoever sees a purchase request sees its requests for quotation, without prices. The quotations and their comparison are read with `procurement.prices.view`.

**Purchase orders as built (P6-09, D-169):** the procurement manager and the purchasing officer make orders and send them, and the organization's workflow names who approves them. Whoever sees a purchase request sees its orders, without amounts.

**Goods receipts as built (P6-10, D-170):** the warehouse keeper (branch), the warehouse manager (branch), and the procurement manager (organization) write receipts and returns down, and the two managers inspect. Whoever sees a warehouse sees the orders that are delivered to it and what came, without costs. No rule keeps the buyer, the receiver, and the inspector apart.

**Suppliers' invoices as built (P6-11, D-171):**

- **Seeing them:** the CEO, the general manager, the auditor, the finance manager, the accountant, the procurement manager, and the purchasing officer. `procurement.supplier_invoices.view` was added for that: the accountant sees invoices without seeing what suppliers quote.
- **Entering them:** the procurement manager and the purchasing officer.
- **Deciding on exceptions:** the finance manager and the procurement manager, who also set the tolerances. The procurement manager usually has a part in the order, so most exceptions are the finance manager's.

### 6.5 Finance, Insights, and Workspace

| Role | finance | reporting | executive dashboard | AI assistant | calendar | communication | restaurant | portal administration |
|---|---|---|---|---|---|---|---|---|
| super_admin | all\* | all | V·all | UM·all | all | all | all | all |
| ceo | VAX·all\* | VX·all | V·all | U | V | VC (announcements) | self | — |
| general_manager | VAX·org\* | VX·org | V·org | U | V | VC | self | V·org |
| department_manager | V·dept (budget vs actual) | VX·dept | — | U | VC·dept | VC·dept | self | — |
| hr_manager | — | VX·org (HR) | — | U | VCM·org (holidays) | VC·org | VCEX·org | — |
| hr_officer | — | VX·org (HR) | — | U | V | V | VCEX·org (menus, daily order export) | — |
| finance_manager | VCEDAXM·org\* | VX·org | V·org | U | V | V | V·org (expense reports) | — |
| accountant | VCEX·org + A within limits (no payment authorization) | VX·org (finance) | — | U | V | V | self | — |
| sales_manager | V·org (receivables aging) | VX·org (sales) | — | U | V | V | self | VC·org (customer invites) |
| procurement_manager | V·org (payables) | VX·org (procurement) | — | U | V | V | self | VC·org (supplier invites) |
| project_manager | V·proj (project financials) | VX·proj | — | U | VC·proj | VC·proj | self | VC·proj (sharing project progress) |
| other internal roles | self (own expense claims) | V·own or V·proj where relevant | — | U | V | V | self | — |
| it_admin | — | V·org (security reports) | — | UM·org (provider configuration, step-up) | V | V | self | M·org (portal accounts) |
| auditor | VX·all\* | VX·all | V·all | — | V | V | V·all | V·all |
| external roles | — | — | — | — | — | — | — | Portal only |

**AI assistant rule:** the assistant never adds permissions. It answers only with data the user could already reach (ARCHITECTURE §13).

## 7. External Users (Portals, Phase 9)

- External users have `user_type` `external_customer` or `external_supplier`. Each is linked through `portal_accounts` to one customer or supplier contact.
- **Every portal query is filtered by that party, in the repository.** The external roles hold no organization, branch, or department scope.
- **Never exposed** to external users:
  - internal margins and costs
  - salaries
  - private project costs
  - internal comments and approval chains
  - other parties' records
  - unpublished documents

  Requirements §24.
- Customers see project progress only once it has been **approved for sharing** (`projects.portal_progress.publish`, Phase 9).

## 8. Separation-of-Duties Rules

| Id | Rule | Enforced in |
|---|---|---|
| SoD-01 | A requester never approves their own request | Approval engine (`self_approval_forbidden`) |
| SoD-02 | Whoever prepared a journal entry cannot post it when it is above the organization's dual-control amount. *As built (P2-09, D-095):* while the organization has set no amount, they can't post any entry they prepared (`403 finance.dual_control`). Only its preparer edits a draft. | finance service (built) |
| SoD-03 | Whoever prepared a payment cannot authorize it | finance service |
| SoD-04 | Payroll moves through four different people: prepared (`hr_officer`) → reviewed (`hr_manager`) → approved (`general_manager` or `finance_manager`) → payment authorized (`finance_manager`). No one person may do two consecutive steps. | payroll service |
| SoD-05 | Whoever created a purchase order cannot approve it. Three-way-match exceptions need an approver who was not involved in the purchase order. *As built (P6-09, D-169):* neither who made an order nor who sends it approves it, and one that no approval step applies to isn't sent. *As built (P6-11, D-171):* an exception is decided by nobody who entered the invoice, or who made, revised, approved, or took a step in the approval of its order. | procurement service, the approval engine, and database checks |
| SoD-06 | No user can grant roles or permissions to themselves. Assigning admin-level roles (`super_admin`, `it_admin`, `auditor`) requires `super_admin`. *As built (P1-12, D-072):* nobody assigns a role to themselves (`403 access.self_grant`), and nobody widens a role they hold except a `super_admin` holder; internal users hold `employee`. Granting or revoking an admin-level role, or any role that can change roles or assignments, needs a `super_admin` holder (`403 access.super_admin_required`). | access service (built) |
| SoD-07 | Whoever prepared a quotation cannot approve it internally | The approval engine: whoever sends it and its owner (or whoever opened the revision) are never its approvers (D-126) |
| SoD-08 | Whoever requested a stock adjustment cannot approve it | inventory service, and a check in the database (built, P6-03, D-163; the same for an exception to negative stock) |
| SoD-09 | A change to a supplier's bank details needs a second person to approve it before any payment uses the new details (fraud control) | procurement service, and a check and a trigger in the database (built, P6-06, D-166) |

Each rule has automated tests (Rule §24).

## 9. Step-Up Re-Authentication

These actions require a password or TOTP confirmation from the last 5 minutes. Without it they return `403 reauthentication_required` ([SECURITY.md](SECURITY.md) §3).

- `payroll.runs.approve` and `payroll.payments.authorize`
- `finance.payments.authorize`, `finance.periods.lock`, and `finance.settings.manage`
- `access.assignments.manage`, `users.reset_mfa`, `settings.password_policy.manage`, and `integrations.manage`
- `ai_assistant.manage` (and enabling external providers in particular)
- Exports of restricted data (for example `payroll.export` and `audit.export`)
- Disabling your own MFA, new recovery codes, or revoking all your other sessions

*As built (P1-11, D-070):* routes add `require_recent_authentication` beside their access rule, and OpenAPI marks them `x-step-up: true`. Signing in counts as authentication; `POST /auth/reauthenticate` renews it with the password, or a TOTP code when MFA is on. The window is `AUTH_STEP_UP_MINUTES` (default 5). Built so far: `users.reset_mfa`, `access.assignments.manage` (granting and revoking roles, P1-12), `settings.password_policy.manage` (changing the policy, P1-14), `finance.periods.lock` and `finance.settings.manage` (P2-09), `DELETE /me/mfa`, `POST /me/mfa/recovery-codes`, and `POST /me/sessions/actions/end-others`. The other permissions in this list get the dependency with their routes.

## 10. Maintenance of this Document

[ROLES_AND_FEATURES.md](ROLES_AND_FEATURES.md) says what each role can do in plain words, from the seeded templates and this catalogue's descriptions. Update it whenever a template's grants change.

- A permission is added in the module's `permissions.py`, then synced, then added to §4 and to the matrix in the **same** change.
- Template defaults change only through a data migration and a DECISIONS entry.
- The organization's own role edits live in the database and are audited.
