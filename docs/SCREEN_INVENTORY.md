# Screen Inventory

> **Status:** **Approved** (Phase 0 signed off 2026-12-14).
> **Detail level:** Phase 1–2 screens are listed **one by one**. Later phases are listed **per module** and expanded when their phase starts.
> **Rules:** Every screen is ≤ 150 lines (Rule §2), composes shared components (Rule §3), and handles every standard state (Rule §19). Module ids, routes, and tabs come from [MODULE_REGISTRY.md](MODULE_REGISTRY.md). Permissions come from [PERMISSIONS.md](PERMISSIONS.md).

---

## 1. Screen Types

| Type | Meaning | Built from |
|---|---|---|
| **L** list | Searchable, filterable, sortable, infinite list | `ListScreen` over `DataList`: the search, `FilterBar`, the count and the order (`ListSummary`), `ListItem` with a `StatusBadge`, and every state |
| **D** detail | Record header, sections, and actions that depend on permissions | `IdentityHeader`, `AppCard` with `DetailRow`s, `SectionHeader`, `AppTabs`, `TimelineItem`, `ActionList` |
| **F** form | Create or edit, using React Hook Form and Zod | `FormScreen` or `StepsScreen` with the `Form*` components, or `DynamicForm` when the definition comes from the backend |
| **G** generic | One screen that serves many request or record types through configuration | `DynamicForm`, `FormAnswers`, and the approval's steps and history |
| **S** specialized | A screen with an interaction no generic screen can provide (Rule §4) | Feature components |

Every **L** and **D** screen takes its data from a query hook, never from direct API calls. Every **F** screen re-validates on the server.

## 2. Phase 1: Foundation

### Authentication (`app/(auth)/…`, no session)

| Screen | Route | Type | Notes |
|---|---|---|---|
| Login | `/login` | F | Email or employee ID (`auth.employee_id_login`), password, language toggle |
| MFA challenge | `/mfa` | F | TOTP or recovery code |
| Forgot password | `/forgot-password` | F | The response is identical whether or not the account exists (SECURITY §3) |
| Reset password | `/reset-password` | F | Opened by a deep link with a single-use token. Enforces the password policy. |
| Verify email | `/verify-email` | D | Deep-link result. Like reset password, it opens signed in or not, so both sit outside `(auth)` (D-082). |
| Forced password change | `/change-password-required` | F | When `must_change_password` is set. Behind sign-in; the protected layout holds the user here (D-082). |
| Biometric unlock | `/unlock` | S | Built (P1-25, D-085). Before the saved refresh token is used at start: one biometric prompt as it opens, Unlock to try again, or the password instead. Outside `(auth)`, like the email links; sign-in and signed-in links wait behind it. |

### Tabs (`app/(protected)/(tabs)/…`)

Since the redesign (D-116) the floating navigation shows four destinations over these five routes: Home, Modules (`/work`), Activity (`/notifications` and `/requests`, side by side), and Profile (`/more`), with the quick actions in the middle.

| Screen | Route | Type | Phase-1 behaviour |
|---|---|---|---|
| Home | `/home` | S | A greeting; an overview card with the day and up to a few figures of the user's role, one for each list they may see; checking in and out; the quick actions; the permitted widgets: one's week, leave, and hours with their charts, where the team stands today, who is away, the open pipeline and one's follow-ups, the quotations awaiting the customer's answer (D-132), what is to order again, the orders on the way, and the invoices that don't match (D-174), the orders waiting for one's department, announcements, and the account's security; then what happened last (D-111, D-118). A notice while the role needs MFA (D-083). |
| Modules | `/work` | S | Every module the user can open, from the registry, grouped by category and with a search: those they work in, their workspace, and administration. |
| Requests | `/requests` | S | Joined in Phase 2 (§3). Shown while `module.approvals` is on and the user may open it. |
| Notifications | `/notifications` | L | Joined in Phase 2 (§3). Shown while `module.notifications` is on. |
| Profile | `/more` | S | The account, the organization (a switcher when there are several), Settings (preferences, security, notifications), about, sign out |

### Account and Preferences (Profile)

| Screen | Route | Type | Permission |
|---|---|---|---|
| My profile | `/profile` | D | Self |
| Edit contact details | `/profile/edit` | F | Self: the phone; the name and email stay the administrator's (D-083) |
| Preferences | `/settings/preferences` | F | Self: language (with the reload confirmation from D-008; also saved for emails), appearance, time zone, and the digits in Arabic |
| Time zone | `/settings/preferences/time-zone` | L | Self: the API's list, searched on the device, or this device's |
| Security | `/settings/security` | D | Self. Also the biometric unlock switch, where the `auth.biometric_unlock` flag and the device allow it (D-085). |
| Change password | `/settings/security/password` | F | Self |
| Two-step verification | `/settings/security/two-step` | S | Self: set up (password, the key by link or by hand, no QR code, a first code), recovery codes shown once, replace them or turn MFA off (step-up) (D-083) |
| Signed-in devices | `/settings/security/sessions` | L | Self: sign out one other device, or all the others (step-up) |
| About | `/about` | D | App version and environment |

### Administration (`/admin/…`)

As built in P1-24 (D-084). The Administration group of Modules is the administration home: it lists the modules the user may open, so there is no `/admin` screen. The structure, the audit trail, and the settings each open on a hub of the sections the user may open. Every screen shows Access denied without its grant, and its actions appear only with theirs.

| Screen | Route | Type | Permission |
|---|---|---|---|
| Users | `/admin/users` | L | `users.view`. Search and status filter. An organization's users are its members (D-064). |
| User detail | `/admin/users/[userId]` | D | `users.view`. Actions: suspend, reactivate, unlock, sign out everywhere, reset MFA (step-up where the API asks), roles. |
| Create or edit user | `/admin/users/new`, `/admin/users/[userId]/edit` | F | `users.create` / `users.update` |
| User role assignments | `/admin/users/[userId]/roles` | S | `access.assignments.view`; grant and revoke with `access.assignments.manage` |
| Roles | `/admin/roles` | L | `access.roles.view` |
| Role detail | `/admin/roles/[roleId]` | D | `access.roles.view`; delete with `access.roles.delete` |
| Role permission editor | `/admin/roles/[roleId]/permissions` | S | `access.roles.update`. Grouped by module, with search and a reach for each permission. |
| Create or edit role | `/admin/roles/new`, `/admin/roles/[roleId]/edit` | F | `access.roles.create` / `access.roles.update` |
| Organization structure (hub) | `/admin/structure` | S | Any of the structure grants |
| Organizations | `/admin/organizations` (`/new`) | L, F | `organizations.view` / `organizations.create` |
| Organization detail and edit | `/admin/organizations/[organizationId]` (`/edit`) | D, F | `organizations.view` / `organizations.update`; activate and deactivate |
| Branches | `/admin/branches` (`/new`, `/[branchId]`) | L, F | `organizations.view`; changes with `organizations.branches.manage`. The active organization's. |
| Departments tree | `/admin/departments` (`/new`) | S | `organizations.view`. A collapsible tree with search. |
| Department detail and edit | `/admin/departments/[departmentId]` (`/edit`) | D, F | `organizations.view` / `organizations.departments.manage` |
| Teams | `/admin/departments/[departmentId]/teams` (`/new`), `/admin/teams/[teamId]` | L, F | `organizations.view` / `organizations.teams.manage` |
| Job positions | `/admin/positions` (`/new`, `/[positionId]`) | L, F | `organizations.view` / `organizations.positions.manage` |
| Audit (hub) | `/admin/audit` | S | Any of the three audit grants |
| Audit log | `/admin/audit/events` | L | `audit.view`. Verifying the chains needs an organization-wide or `all` grant. |
| Audit event detail | `/admin/audit/events/[eventId]` | D | `audit.view` (redacted values) |
| Login history | `/admin/audit/logins` | L | `audit.login_history.view` |
| Security events | `/admin/audit/security` | L | `audit.security_events.view` |
| Organization settings (hub) | `/admin/settings` | S | `settings.view` |
| Modules | `/admin/settings/modules` | S | `settings.view`; switching with `settings.modules.manage` |
| Feature flags | `/admin/settings/feature-flags` | S | `settings.view`; choices with `settings.feature_flags.manage` (the deployment's with an `all` grant) |
| Password policy | `/admin/settings/password-policy` | F | `settings.view`; saving with `settings.password_policy.manage` (step-up) |
| Branding | `/admin/settings/branding` | F | `settings.view`; saving with `settings.branding.manage`. Previews both appearances and the contrast check. |

### Employees (HR, `/employees/…`)

HR maintains these records directly: placement, direct manager, and department-head and team-lead flags (D-036).

| Screen | Route | Type | Permission |
|---|---|---|---|
| Employee directory | `/employees` | L | `employees.directory.view` (all internal users; basic fields) |
| Employee detail | `/employees/[employeeId]` | D | `employees.directory.view` for basic fields; `employees.view` for the full record |
| Create or edit employee (placement, manager, head/lead flags, login link) | `/employees/new`, `/employees/[employeeId]/edit` | F | `employees.create` / `employees.update` |
| Reporting line | `/employees/[employeeId]/reporting-line` | S | `employees.directory.view`. The manager chain up and the direct reports down. |

**Phase 1 total:** planned at about 48 route files; built through P1-25, 63 route files and 4 layouts. Each route file only renders its screen, and most screens are thin over the shared list, form, and hub shells.

## 3. Phase 2: Shared Business Infrastructure

As built in P2-10 (D-096). Every screen shows Access denied without its grant, and its actions appear only with theirs. Each module's screens show only while its flag is on.

### Requests (`approvals`), in Activity

| Screen | Route | Type | Permission |
|---|---|---|---|
| Requests home (My requests, Approvals, and All for oversight) | `/requests` | S | Any of the module's entry permissions. The inbox shows assigned and delegated tasks, those waiting first. |
| New request catalogue | `/requests/new` | G | `approvals.requests.create`. The request types that are filled in with a form. |
| Request form | `/requests/new/[requestTypeId]`, `/requests/[requestId]/edit` | G | `approvals.requests.create`. A `DynamicForm` driven by the published form version, saved as a draft or submitted. |
| Request detail | `/requests/[requestId]` | G | The requester. The values, the files, the approval's steps and history, and the permitted actions. |
| Approval task | `/requests/tasks/[taskId]` | G | Its assignee or their delegate: approve, reject, send back, comment, or hand over |
| Approval detail | `/requests/approvals/[instanceId]` | G | The people in the approval, or `approvals.requests.view` (D-096) |
| Delegations | `/requests/delegations` (`/new`) | L, F | One's own with `approvals.tasks.act`; other people's with `approvals.delegations.manage` |
| Unassigned tasks | `/requests/unassigned` | L | `approvals.workflows.manage` for the whole organization. Assign each to someone. The "Approval without an approver" notification opens it (D-091). |

### Notifications, in Activity

| Screen | Route | Type | Notes |
|---|---|---|---|
| Notifications | `/notifications` | L | Unread and all, mark read, and links to allowlisted screens only |
| Notification preferences | `/settings/notifications` | F | Email and push, per type. The kinds the organization made mandatory are locked. |

### Workspace and Search

| Screen | Route | Type | Permission |
|---|---|---|---|
| Documents browser | `/documents`, `/documents/folders/[folderId]` | S | `documents.view`. One folder at a time; a search or a status looks through all of them. |
| New or edited folder | `/documents/folders/new`, `/documents/folders/[folderId]/edit` | F | `documents.folders.manage` |
| Upload a document | `/documents/upload` | F | `documents.create`. Started from a record (`recordType`, `recordId`): also the right to change it, and the record is next (D-125). |
| Add a document to a record: one of the library, or a new one | `/documents/link` | F | `documents.view`, and the right to change the record (D-125) |
| Document detail and versions | `/documents/[documentId]` | D | `documents.view`, plus the confidentiality permissions; also the approvers of a document in approval, without any documents permission (D-092). A file opens in the system's viewer, so there is no preview screen. |
| Edit details, new version | `/documents/[documentId]/edit`, `/documents/[documentId]/versions/new` | F | `documents.update` |
| Download history | `/documents/[documentId]/downloads` | L | Whoever may change the document |
| Retention of a document | `/documents/[documentId]/retention` | F | `documents.retention.manage` |
| Global search | `/search` | S | None of its own: each module finds only what the caller may open (D-094). Opened from the header of each tab; a result opens its record's `link`. |
| Calendar (month and agenda) | `/calendar` | S | `calendar.view` |
| Event detail and form | `/calendar/[eventId]` (`/edit`), `/calendar/new` | D, F | `calendar.view` for the detail, and to answer an invitation; `calendar.events.create` or `calendar.events.manage` to plan and change |

### Administration Additions

| Screen | Route | Type | Permission |
|---|---|---|---|
| Workflows | `/admin/workflows` (`/new`) | L, F | `approvals.workflows.view` / `approvals.workflows.manage` |
| Workflow and its versions | `/admin/workflows/[workflowId]` (`/edit`) | D, F | As above. A published version is changed by starting a draft. |
| Workflow version (steps by stage, publishing) | `/admin/workflows/[workflowId]/versions/[versionId]` | S | As above |
| Step editor (who decides, the condition, the place, the time limit) | `/admin/workflows/…/steps/new`, `/admin/workflows/…/steps/[stepId]` | S | `approvals.workflows.manage`. **Constrained on mobile:** see §6. |
| Request types | `/admin/request-types` (`/new`, `/[requestTypeId]`) | L, F | `approvals.workflows.view` / `approvals.request_types.manage` |
| Forms and their versions | `/admin/forms` (`/new`, `/[formId]`, `/[formId]/edit`) | L, D, F | `approvals.workflows.view` / `approvals.forms.manage` |
| Form version, its preview, and its field and section editors | `/admin/forms/[formId]/versions/[versionId]` (`/preview`, `/fields/new`, `/fields/[fieldKey]`, `/sections/[sectionKey]`) | S | As above. **Constrained on mobile:** see §6. |
| Document numbering | `/admin/settings/sequences` (`/[documentType]`, `/edit`, `/next-number`) | L, D, F | `settings.view` / `settings.sequences.manage` |
| Notification types | `/admin/settings/notifications` | S | `notifications.types.manage` |
| Document categories, retention policies | `/admin/settings/document-categories`, `/admin/settings/retention-policies` (each with `/new` and a record) | L, F | `documents.retention.manage` |
| Currencies | `/admin/settings/currencies` | L | `settings.currencies.manage` |
| Cost centers | `/admin/cost-centers` (`/new`, `/[costCenterId]`) | S, F | `organizations.view` / `organizations.cost_centers.manage` |
| Work calendars and holidays | `/admin/calendars` (`/new`, `/[workCalendarId]`, `/edit`, `/holidays/…`) | L, D, F | `calendar.view` / `calendar.work_calendars.manage`, `calendar.holidays.manage` |

### Finance

| Screen | Route | Type | Permission |
|---|---|---|---|
| Finance (hub) | `/finance` | S | Any of the three views below |
| Journal entries | `/finance/journal-entries` | L | `finance.journal_entries.view` |
| Journal entry | `/finance/journal-entries/[entryId]` | D | The same. Post, edit, delete, and reverse with their own grants. SoD-02 applies to posting. |
| New or edited draft, reversal | `/finance/journal-entries/new`, `/[entryId]/edit`, `/[entryId]/reverse` | S, F | `finance.journal_entries.create`, `finance.journal_entries.reverse` |
| Chart of accounts (tree) | `/finance/accounts` (`/new`, `/[accountId]`) | S, F | `finance.accounts.view` / `finance.accounts.manage` |
| Account roles | `/finance/account-roles` (`/[role]`) | L, F | `finance.accounts.view` / `finance.accounts.manage` |
| Journals | `/finance/journals` (`/new`, `/[journalId]`) | L, F | `finance.view` / `finance.accounts.manage` |
| Fiscal years and their periods | `/finance/periods` (`/new`, `/[fiscalYearId]`) | L, D, F | `finance.view` / `finance.fiscal_years.manage`; locking and unlocking with `finance.periods.lock` (step-up) |
| Exchange rates | `/finance/exchange-rates` (`/new`, `/[exchangeRateId]`) | L, F | `finance.view` / `finance.exchange_rates.manage` |
| Finance settings (the dual-control amount) | `/finance/settings` | F | `finance.view` / `finance.settings.manage` (step-up) |

**Not built:** integrations (`/admin/integrations`), which have no API yet, and tax codes (`/finance/tax-codes`), which come with their records in Phase 7.

**Phase 2 total:** 88 new route files, for 151 in all, with 4 layouts.

## 4. Phases 3 and 4 So Far, and Later Phases (per module)

### The HR Profile (`employees`, P3-03, D-102)

The employee's page of Phase 1 became four tabs: Record, Contracts, Personal, and Career. A tab appears only with a permission to open it, and a link can name one (`?tab=contracts`). Each part opens in its form, which needs the grant to manage it.

| Screen | Route | Type | Permission |
|---|---|---|---|
| Employee, with the photo | `/employees/[employeeId]` | D | Record: as in Phase 1. Contracts: `employees.contracts.view`. Personal: `employees.personal_details.view` for the details and emergency contacts, `employees.bank_accounts.view` for the accounts. Career: `employees.view`. The national ID in full needs `employees.national_id.view` too. |
| New employee in steps | `/employees/onboarding` | S | `employees.create` and `employees.contracts.manage`. The last two steps need `employees.personal_details.manage`. "New employee" opens it, or `/employees/new` without the contracts grant. |
| Import from a file (P3-13, D-112) | `/employees/import` | F | `employees.create`. Contracts in the file need `employees.contracts.manage` too. Opened from the settings, under "People". |
| Contract | `/employees/[employeeId]/contracts/new`, `/[contractId]` | F | `employees.contracts.manage` |
| Personal details | `/employees/[employeeId]/personal-details` | F | `employees.personal_details.manage` |
| Emergency contact | `/employees/[employeeId]/emergency-contacts/new`, `/[contactId]` | F | The same |
| Bank account | `/employees/[employeeId]/bank-accounts/new`, `/[bankAccountId]` | F | `employees.bank_accounts.manage`. The number is entered once and never changes. |
| Qualification, certificate, experience, skill | `/employees/[employeeId]/qualifications`, `/certifications`, `/experiences`, `/skills` (each with `/new` and a record) | F | `employees.update` |
| My employee record | `/profile/employment` | D | Self: whoever is an employee. The same four tabs. |
| My contact details, my emergency contacts | `/profile/employment/contact-details`, `/profile/employment/emergency-contacts/new`, `/[contactId]` | F | Self |
| Employment types | `/admin/settings/employment-types` (`/new`, `/[employmentTypeId]`) | L, F | `employees.contracts.view` / `employees.employment_types.manage` |
| Skills and specializations | `/admin/settings/skills` (`/new`, `/[skillId]`) | L, F | `employees.view` / `employees.skills.manage` |

### Working Without a Network (P3-06, D-105)

| Screen | Route | Type | Permission |
|---|---|---|---|
| Changes that haven't been sent | `/sync` | L | Self: what was changed on this device. The strip at the top of every screen opens it. A change that wasn't accepted is sent again or removed here, and a conflict is decided. |

### Attendance (P3-07, D-106)

Everyone who is an employee has the module, for their own days. The rest of its home appears by permission.

| Screen | Route | Type | Permission |
|---|---|---|---|
| Attendance, with check-in and check-out | `/attendance` | S | Self. Works without a network. |
| My days, and one of them | `/attendance/days`, `/[date]` | L, D | Self |
| Corrections | `/attendance/corrections` (`/new`, `/[correctionId]`, `/edit`) | L, D, F | Self: one's own. Everyone's: `attendance.view`. |
| Overtime | `/attendance/overtime` (`/new`, `/[overtimeId]`, `/edit`) | L, D, F | The same |
| Team board, attendance report | `/attendance/board`, `/attendance/report` | L | `attendance.view` |
| An employee's days, and one of them | `/attendance/employees/[employeeId]`, `/[date]` | L, D | `attendance.view` |
| Enter attendance | `/attendance/employees/[employeeId]/[date]/entry` | F | `attendance.records.manage` |
| Shifts | `/attendance/shifts` (`/new`, `/[shiftId]`) | L, F | `attendance.view` / `attendance.schedules.manage` |
| Work schedules | `/attendance/schedules` (`/new`, `/[scheduleId]`, `/edit`) | L, D, F | The same |
| Who works what | `/attendance/assignments` (`/new`, `/[assignmentId]`, `/shifts/new`) | L, F | The same |
| Attendance settings | `/attendance/settings` | F | `attendance.view` / `attendance.policies.manage` |
| Places of work | `/admin/business-locations` (`/new`, `/[locationId]`) | L, F | `organizations.view` / `organizations.locations.manage` |

### Leave (P3-09, D-108)

Everyone who is an employee has the module, for their own leave. The rest of its home appears by permission.

| Screen | Route | Type | Permission |
|---|---|---|---|
| Leave, with one's balances | `/leave` | S | Self |
| One of my balances, with its ledger | `/leave/mine/[leaveTypeId]` | D | Self |
| Leave requests | `/leave/requests` | L | Self: one's own. Everyone's: `leave.view`. |
| Ask for leave, with what it would come to | `/leave/requests/new`, `/[leaveRequestId]/edit` | F | Self |
| A leave request | `/leave/requests/[leaveRequestId]` | D | Self, whoever is asked to approve it, or `leave.view`. What it is for: also `leave.documents.view`. |
| Add documents | `/leave/requests/[leaveRequestId]/documents` | F | Self, or `leave.requests.manage` |
| Who is away | `/leave/calendar` | S | `leave.calendar.view` |
| The team's balances, an employee's, and one of them | `/leave/balances`, `/leave/employees/[employeeId]`, `/[leaveTypeId]` | L, D | `leave.view` |
| Enter leave for somebody | `/leave/entries/new` | F | `leave.requests.manage`, never for oneself |
| Adjust a balance | `/leave/employees/[employeeId]/adjustment` | F | `leave.balances.adjust`, never one's own |
| Leave types | `/leave/types` (`/new`, `/[leaveTypeId]`) | L, F | `leave.view` / `leave.types.manage` |
| Leave policies | `/leave/policies` (`/new`, `/[leavePolicyId]`) | L, F | `leave.view` / `leave.policies.manage` |
| Leave settings | `/leave/settings` | F | `leave.view` / `leave.policies.manage` |

### Timesheets (P3-11, D-110)

Everyone who is an employee has the module, for their own weeks. The rest of its home appears by permission.

| Screen | Route | Type | Permission |
|---|---|---|---|
| Timesheets, with this week | `/timesheets` | S | Self |
| A week of one's own. Works offline. | `/timesheets/weeks/[day]` | S | Self |
| Add time, or change it. Works offline. | `/timesheets/weeks/[day]/entries/new`, `/entries/[position]` | F | Self. Another cost center: also `organizations.view`. |
| Timesheets so far | `/timesheets/list` | L | Self: one's own. Everyone's: `timesheets.view`. |
| A timesheet | `/timesheets/[timesheetId]` | D | Self, whoever is asked to approve it, or `timesheets.view`. Opening it again: `timesheets.reopen`, never one's own. |
| Who has sent theirs | `/timesheets/board` | L | `timesheets.view` |
| Activities | `/timesheets/activities` (`/new`, `/[activityCodeId]`) | L, F | `timesheets.view` / `timesheets.activities.manage` |
| The weeks' first day | `/timesheets/settings` | F | `timesheets.view` / `timesheets.activities.manage` |

### Employee Services (P3-12, D-111)

Everyone has the module, to ask for things and follow them. What somebody asks for is a request, so it is asked for and followed on the requests' screens (§3): the page of an approved one shows what the department does about it. The rest appears by permission.

| Screen | Route | Type | Permission |
|---|---|---|---|
| Employee services: what is being done, what one can ask for, and one's own records | `/employee-services` | S | Self. Asking: `approvals.requests.create`. |
| What employees asked for | `/employee-services/orders` | L | `employee_services.view` |
| One of them, with what was asked | `/employee-services/orders/[orderId]` | D | `employee_services.view`. Taking and declining it: `employee_services.requests.fulfil`, never one's own. |
| It is done | `/employee-services/orders/[orderId]/complete` | F | `employee_services.requests.fulfil` |
| The services | `/employee-services/catalogue` (`/new`, `/[serviceId]`) | L, F | `employee_services.view` / `employee_services.catalogue.manage` |

### Announcements (P3-12, D-111)

| Screen | Route | Type | Permission |
|---|---|---|---|
| Announcements: those for the user, and those they may write | `/communication` | L | `communication.announcements.view` / `communication.announcements.publish` |
| An announcement | `/communication/[announcementId]` | D | The same |
| Write one, or correct it | `/communication/new`, `/communication/[announcementId]/edit` | F | `communication.announcements.publish` |

**Phase 3:** 101 new route files, for 252 in all, with 4 layouts.

### CRM (P4-04, D-123)

A narrow grant reaches the records of the people in it, so two people may see different lists. What one may do with a record comes from the API with it.

| Screen | Route | Type | Permission |
|---|---|---|---|
| CRM: the open pipeline in figures, and the way to each part | `/crm` | S | `crm.view`, or `crm.pipeline.manage` for the set-up alone |
| Customers | `/crm/customers` | L | `crm.view` |
| A customer: details with its documents (P4-03), contacts, sales, and activity in tabs | `/crm/customers/[customerId]` | D | `crm.view` |
| Customer form | `/crm/customers/new`, `/crm/customers/[customerId]/edit` | F | `crm.create` / `crm.update` |
| Import customers and their contacts from a file (P4-11, D-132) | `/crm/customers/import` | F | `crm.create`. Opened from the CRM's set-up. |
| A contact of a customer | `/crm/customers/[customerId]/contacts/new`, `/[contactId]` | F | `crm.update` |
| How satisfied a customer is, and a new answer | `/crm/customers/[customerId]/ratings` (`/new`) | L, F | `crm.view` / `crm.update` |
| Leads | `/crm/leads` | L | `crm.view` |
| A lead | `/crm/leads/[leadId]` | D | `crm.view` |
| Lead form | `/crm/leads/new`, `/crm/leads/[leadId]/edit` | F | `crm.create` / `crm.update` |
| Qualify a lead | `/crm/leads/[leadId]/qualify` | F | `crm.create` over whoever follows it up |
| **Pipeline** as a board, a list, and a calendar | `/crm/pipeline` | S | `crm.view` |
| An opportunity, with its documents (P4-03) and its way through the stages | `/crm/opportunities/[opportunityId]` | D | `crm.view` |
| Opportunity form | `/crm/opportunities/new`, `/crm/opportunities/[opportunityId]/edit` | F | `crm.create` / `crm.update` |
| Move it to another stage | `/crm/opportunities/[opportunityId]/move` | F | `crm.update` |
| Activities: what is planned, and what was done | `/crm/activities` | L | `crm.view` |
| An activity | `/crm/activities/[activityId]` | D | `crm.view` |
| Activity form | `/crm/activities/new`, `/crm/activities/[activityId]/edit` | F | `crm.activities.manage` |
| Pipeline stages | `/crm/stages` (`/new`, `/[stageId]`) | L, F | `crm.pipeline.manage` |
| Segments, lead sources, and reasons for losing, in the same two screens | `/crm/lists/[list]` (`/new`, `/[entryId]`) | L, F | `crm.pipeline.manage` |

### Quotations (`sales`, P4-07, D-128)

A quotation is shown to whoever it is of, whoever covers them, and whoever is asked to approve it (D-126). What one may do with it comes from the API with it.

| Screen | Route | Type | Permission |
|---|---|---|---|
| Quotations, with what is being prepared, in review, approved, sent, and answered | `/sales` | L | `sales.view` |
| A quotation: its totals, its bill of quantities section by section, its terms, its approval, and what may be done next, the PDF among it | `/sales/[quotationId]` | S | The module on; the API decides |
| New quotation, and the terms of the current revision | `/sales/new`, `/sales/[quotationId]/edit` | F | `sales.create` / `sales.update` |
| A section of the bill | `/sales/[quotationId]/sections/new`, `/[sectionId]` | F | `sales.update` |
| A line of the bill; its cost with `sales.quotations.cost_view` | `/sales/[quotationId]/lines/new`, `/[lineId]` | F | `sales.update` |
| Sent, accepted, or declined: the day, and what the customer said | `/sales/[quotationId]/customer?step=` | F | `sales.update` |
| Its revisions, and one as it was kept | `/sales/[quotationId]/revisions`, `/[revisionNo]` | L, D | The module on; the API decides |
| Two revisions side by side | `/sales/[quotationId]/compare?from=&to=` | S | The module on; the API decides |

The Branding screen (`/admin/settings/branding`) has the logo that documents show, under "On documents" (D-128).

### Tenders (`tenders`, P4-08, D-129)

A tender is shown to whoever it is of and whoever covers them. What one may do with it comes from the API with it.

| Screen | Route | Type | Permission |
|---|---|---|---|
| Tenders: mine, open, submitted, awarded, and closed, the soonest submission first | `/tenders` | L | `tenders.view` |
| Every coming deadline of the tenders one sees | `/tenders/deadlines` | L | `tenders.view` |
| A tender: whom it is for, what may be done next, its offers, its deadlines, and its documents | `/tenders/[tenderId]` | D | `tenders.view` |
| New tender, and its terms while it is open | `/tenders/new`, `/tenders/[tenderId]/edit` | F | `tenders.create` / `tenders.update` |
| Its offers: the quotation and the technical document | `/tenders/[tenderId]/offers` | F | `tenders.update` |
| A deadline, with its reminder | `/tenders/[tenderId]/deadlines/new`, `/[deadlineId]` | F | `tenders.update` |
| Awarded, lost, not bid for, or cancelled: the day and a note, and the value of an award | `/tenders/[tenderId]/outcome?outcome=` | F | `tenders.submit` (award, loss) / `tenders.update` |

### Contracts (`contracts`, P4-10, D-131)

A contract is shown to whoever it is of, whoever covers them, and whoever is asked to approve it, and so is a variation (D-130). What one may do with either comes from the API with it.

| Screen | Route | Type | Permission |
|---|---|---|---|
| Contracts: mine, being prepared, in review, approved or active, completed, and closed, the newest first | `/contracts` | L | `contracts.view` |
| A contract: its value and days, its approval and what may be done next, its terms, its cost and margin with `contracts.financials.view`, its milestones, guarantees, variations, amendments, and documents | `/contracts/[contractId]` | S | The module on; the API decides |
| New contract, from an accepted quotation or a won tender, which the quotation's or the tender's page names (`?quotationId=`, `?tenderId=`); one already made says so and opens it | `/contracts/new` | F | `contracts.create` |
| Its terms, while it is a draft or returned | `/contracts/[contractId]/edit` | F | `contracts.update` |
| Signed, completed, or terminated: the day, and why it was terminated | `/contracts/[contractId]/step?step=` | F | `contracts.update` |
| A milestone | `/contracts/[contractId]/milestones/new`, `/[milestoneId]` | F | `contracts.update` |
| A guarantee, and its release | `/contracts/[contractId]/guarantees/new`, `/[guaranteeId]` | F | `contracts.update` |
| A variation order: what it changes, its approval, and what may be done next | `/contracts/variations/[variationId]` | D | The module on; the API decides |
| New variation order, and one that is a draft or returned; its cost estimate with `contracts.financials.view` | `/contracts/[contractId]/variations/new`, `/contracts/variations/[variationId]/edit` | F | `contracts.variations.manage` |
| Accepted or declined by the customer: the day, and what they said | `/contracts/variations/[variationId]/answer?answer=` | F | `contracts.amendments.manage` |

An accepted quotation and a won tender offer "Make a contract" on their pages, with `contracts.create`.

**Phase 4 so far:** 64 new route files, for 320 in all.

### Inventory (`inventory`, P6-04, D-164)

The catalogue is the whole organization's (D-161). Changing it takes `inventory.products.manage` for the organization.

| Screen | Route | Type | Permission |
|---|---|---|---|
| The module's home: products, the scanner, and the catalogue's lists | `/inventory` | L | `inventory.view` |
| Products, by kind and by category with those under it, searched by anything written on them | `/inventory/products` | L | `inventory.view` |
| A product: what is written on it, its unit and tracking, its specifications, its documents, and what may be done with it | `/inventory/products/[productId]` | D | `inventory.view` |
| New product (`?barcode=` from the scanner), and an existing one, with its specifications and the scanner for its barcode | `/inventory/products/new`, `/[productId]/edit` | F | `inventory.products.manage` |
| **The barcode scanner**: the camera, or the barcode typed; the product found opens, and one that is missing can be added | `/inventory/scan` | S | `inventory.view` |
| Categories, as an outline, and one of them | `/inventory/categories`, `/new`, `/[categoryId]` | L, F | `inventory.products.manage` |
| Manufacturers, and one of them | `/inventory/manufacturers`, `/new`, `/[manufacturerId]` | L, F | `inventory.products.manage` |
| Importing products from a file (P6-14, D-174) | `/inventory/products/import` | F | `inventory.products.manage` |
| Units of measure, and one of them | `/inventory/units`, `/new`, `/[unitId]` | L, F | `inventory.products.manage` |

The scanner is a quick action too, and the search opens products.

### Stock (`inventory`, P6-05, D-165)

A branch's grant reaches the branch's own warehouses (D-162). All of these can be read with `inventory.view`; the permission named is for what they change.

| Screen | Route | Type | Permission |
|---|---|---|---|
| On hand, by warehouse, bin, lot, and serial number | `/inventory/stock` | L | `inventory.view` |
| The stock ledger: every move, newest first | `/inventory/moves` | L | `inventory.view` |
| Stock operations, and one of them with its lines | `/inventory/operations`, `/[operationId]` | L, D | `inventory.view` |
| A receipt, an issue, or a transfer (`?kind=`; `?reservationId=` to issue what is reserved) | `/inventory/operations/new` | F | `inventory.moves.create` |
| Taking back what was issued | `/inventory/operations/[operationId]/return` | F | `inventory.moves.create` |
| Serial numbers, and where one has been | `/inventory/serials`, `/[serialId]` | L, D | `inventory.view` |
| Reservations, one of them, and a new one | `/inventory/reservations`, `/[reservationId]`, `/new` | L, D, F | `inventory.reservations.manage` |
| Adjustments, one of them with its approval, and asking for one | `/inventory/adjustments`, `/[adjustmentId]`, `/new` | L, D, F | `inventory.moves.create` to ask, `inventory.adjustments.approve` to decide |
| Counts, and a new one | `/inventory/counts`, `/new` | L, F | `inventory.counts.manage` |
| **A count**, also without a network: its lines, searched or scanned, each counted in a sheet | `/inventory/counts/[countId]` | S | `inventory.counts.manage` |
| Something found that isn't on the count | `/inventory/counts/[countId]/add` | F | `inventory.counts.manage` |
| Reorder points, or only what is to order again (`?show=due`), and one of them (P6-14, D-174) | `/inventory/reorder-points`, `/new`, `/[ruleId]` | L, F | `inventory.warehouses.manage` |
| Warehouses, one with its bins, and their forms | `/inventory/warehouses`, `/new`, `/[warehouseId]`, `/[warehouseId]/edit`, `/[warehouseId]/bins/new`, `/[warehouseId]/bins/[binId]` | L, D, F | `inventory.warehouses.manage` |

### Procurement, first part (`procurement`, P6-12, D-172)

Suppliers are the whole organization's (D-166). Purchase requests are seen as far as a grant reaches, by whoever asked, and by the approvers while they decide. Prices, bank accounts, and the comparison need grants of their own.

| Screen | Route | Type | Permission |
|---|---|---|---|
| The module's home: what the user may open | `/procurement` | L | `procurement.view` |
| Suppliers, by approval and category, and searched | `/procurement/suppliers` | L | `procurement.view` |
| A supplier: how to reach it, its people, its terms, how it did, its documents, and approving, refusing, or archiving it | `/procurement/suppliers/[supplierId]` | D | `procurement.view` |
| New supplier, an existing one, somebody to talk to there, and how it did | `/procurement/suppliers/new`, `/[supplierId]/edit`, `/[supplierId]/contacts/new`, `/contacts/[contactId]`, `/[supplierId]/evaluations/new` | F | `procurement.suppliers.manage` |
| Importing suppliers and their contacts from a file (P6-14, D-174) | `/procurement/suppliers/import` | F | `procurement.suppliers.manage` |
| Supplier categories, and one of them | `/procurement/categories`, `/new`, `/[categoryId]` | L, F | `procurement.suppliers.manage` |
| Price list, of all suppliers or one, and a price | `/procurement/prices`, `/new`, `/[priceId]` | L, F | `procurement.prices.view`; changing it also `procurement.suppliers.manage` |
| Suppliers' bank accounts, those waiting first; one of them, its number shown on request, and deciding on it; a new one | `/procurement/bank-accounts`, `/[accountId]`, `/new` | L, D, F | `procurement.bank_details.manage` |
| Purchase requests, by where they stand and one's own | `/procurement/requests` | L | `procurement.view` |
| A purchase request: its lines, its approval, and the requests for quotation made from it | `/procurement/requests/[purchaseRequestId]` | D | `procurement.view`, whoever asked for it, and its approvers while they decide |
| New purchase request, and an existing one: products of the catalogue, or things described | `/procurement/requests/new`, `/[purchaseRequestId]/edit` | F | `procurement.requests.create` |
| Requests for quotation, by where they stand | `/procurement/rfqs` | L | `procurement.view` |
| One of them: its lines, the suppliers asked, and what each answered | `/procurement/rfqs/[rfqId]` | D | `procurement.view` |
| New one from an approved request, and an existing one; asking one more supplier | `/procurement/rfqs/new`, `/[rfqId]/edit`, `/[rfqId]/ask` | F | `procurement.rfqs.manage` |
| A supplier's quotation, and writing it down | `/procurement/quotations/[quotationId]`, `/[quotationId]/edit`, `/rfqs/[rfqId]/quotations/new?supplierId=` | D, F | `procurement.prices.view`; writing also `procurement.rfqs.manage` |
| **The comparison**: every quotation in the organization's currency, line by line, and selecting one with why | `/procurement/rfqs/[rfqId]/compare` | S | `procurement.prices.view`; selecting `procurement.quotations.compare` |

The search opens suppliers, purchase requests, and requests for quotation, and an approval opens its purchase request.

### Procurement, second part (`procurement`, P6-13, D-173)

| Screen | Route | Pattern | Permission |
|---|---|---|---|
| Purchase orders, by where they stand and supplier | `/procurement/orders` | L | `procurement.view` |
| An order: its lines with what came and was billed, its approval, its receipts, invoices, and earlier revisions | `/procurement/orders/[purchaseOrderId]` | D | `procurement.view`, and its approvers while they decide; amounts need `procurement.prices.view` |
| New order for an approved request, and an existing one | `/procurement/orders/new`, `/[purchaseOrderId]/edit` | F | `procurement.orders.create` and `procurement.prices.view` |
| Goods receipts, and one with its inspections and returns | `/procurement/receipts`, `/[goodsReceiptId]` | L, D | `procurement.view` |
| **Receiving goods**, counted or scanned | `/procurement/receipts/new` | S | `procurement.receipts.create` |
| Inspecting a receipt | `/procurement/receipts/[goodsReceiptId]/inspect` | F | `procurement.inspections.record` |
| Sending goods back | `/procurement/receipts/[goodsReceiptId]/return` | F | `procurement.receipts.create` |
| Returns to suppliers, and one of them | `/procurement/returns`, `/[purchaseReturnId]` | L, D | `procurement.view` |
| Suppliers' invoices, or only those that don't match, and one with what doesn't match and the decision | `/procurement/invoices`, `/[supplierInvoiceId]` | L, D | `procurement.supplier_invoices.view`; deciding `procurement.match_exceptions.approve` |
| Entering an invoice, and spreading its charges over the goods | `/procurement/invoices/new`, `/[supplierInvoiceId]/spread` | F | `procurement.supplier_invoices.manage` |
| How far an invoice may differ | `/procurement/tolerances` | F | `procurement.supplier_invoices.view`; changing it `procurement.match_exceptions.approve` |

The search opens orders, receipts, and invoices, and an approval opens its order.

**Phase 6 so far:** 90 new route files.

### Projects (`projects`, P5-04 and P5-05, D-139, D-140)

Off by default until Phase 5 is signed off.

| Screen | Route | Type | Permission |
|---|---|---|---|
| Projects: managed by me, in planning, under way, completed, and closed or cancelled, the newest first | `/projects` | L | `projects.view` |
| A project: its progress, what may be done next, its details, its contract's value with `projects.costs.view`, its members, and its documents | `/projects/[projectId]` | D | `projects.view`; the API decides |
| New project, from a signed contract, which the contract's page names (`?contractId=`), or without one; a contract that has a project says so and opens it | `/projects/new` | F | `projects.create` |
| Its details, until it is closed or cancelled | `/projects/[projectId]/edit` | F | `projects.update` |
| Started, held, completed, closed, or cancelled: the day, and why | `/projects/[projectId]/step?step=` | F | `projects.update` |
| A member and what they do in it, or removing them | `/projects/[projectId]/members/new`, `/[memberId]` | F | `projects.members.manage` |
| Its plan, in tabs: the tasks, the **board** by status, the **timeline** one level at a time, and the milestones beside the contract's payments | `/projects/[projectId]/plan` | S | `projects.view` |
| My tasks, those left to do or done, over every project | `/projects/tasks` | L | `projects.view` |
| A task: its details, what may be done next, its subtasks, and what it waits for | `/projects/tasks/[taskId]` | D | `projects.view`; the API decides |
| Started, blocked, done, or cancelled: the day, or why | `/projects/tasks/[taskId]/step?step=` | F | Whom it is given to, or `projects.tasks.manage`, which alone cancels |
| A task or a subtask (`?parentId=`) | `/projects/[projectId]/tasks/new`, `/projects/tasks/[taskId]/edit` | F | `projects.tasks.manage` |
| A milestone, and recording it as reached | `/projects/[projectId]/milestones/new`, `/[milestoneId]` | F | `projects.tasks.manage` |
| The parts of the work, as an outline | `/projects/[projectId]/structure` (`/new`, `/[partId]`) | L, F | `projects.view` / `projects.tasks.manage` |
| Types of projects | `/admin/settings/project-categories` (`/new`, `/[categoryId]`) | L, F | `projects.view` / `projects.categories.manage` |

An active contract offers "Start its project" on its page, with `projects.create`. An account's roles (`/admin/users/[userId]/roles`) can be given over one project.

### To Come

The "Generic reuse" column lists the parts each module gets from shared screens (G): requests, approvals, documents, and dynamic forms.

| Phase | Module | Specialized and pattern screens | Generic reuse | Offline |
|---|---|---|---|---|
| 4 | `contracts` | Contracts list and detail, amendments, **variation orders** (S), milestones, guarantees | Approval (G) | — |
| 5 | `projects` | Budget (budget, committed, actual), risks and issues, change requests, engineering documents (submittals, RFIs, inspections, FAT/SAT, punch list, handover), **site report** (S, photos) | Documents, approval | Assigned tasks, site reports, photos |
| 7 | `finance` | Customer invoices, supplier invoices, payments (prepare and authorize), bank accounts, **bank reconciliation** (S, see §6), expense claims (self and review), budgets, financial reports viewer, fixed assets | Approval (G) | — |
| 7 | `payroll` | Payroll runs (L, D), **run review** (S), my payslips with screenshot protection, compensation (restricted), loans and advances, payroll rules admin | Approval (G) | **Never** (restricted data) |
| 8 | `maintenance` | Tickets (L, D, F), **work order execution** (S: checklist, parts, hours, photos), **signature capture** (S), service report, installed equipment, service contracts and SLAs, preventive plans | Approval, documents | Work orders, checklists, photos, signatures |
| 8 | `assets` | Assets (L, D, F), assign and return, **custody acknowledgment** (S), transfers, incidents, disposal, licenses | Approval (G) | — |
| 8 | `qhse` | **Safety inspection checklist** (S), incident report (restricted), near miss, NCR, CAPA, risk register, certificates | Approval, documents | Inspection drafts |
| 9 | `restaurant` | Today's selection and vote, menu, **order** (S), my orders, admin (restaurants, menus, daily summary and export, subsidies) | — | — |
| 9 | `communication` | Record discussions and mentions, direct messages (flag) | — | — |
| 9 | `recruitment` | Vacancies, **candidate pipeline** (S), interviews and feedback, offers, onboarding checklist, hire conversion | Approval (G) | — |
| 9 | `performance` | Evaluation periods, my evaluation, team evaluations, objectives, department KPIs | — | — |
| 9 | `portals` | **Customer home**: projects with approved progress, quotations (accept), invoices, payment status, service requests and tickets, service reports, feedback. **Supplier home**: RFQs, quotation submission, purchase orders, delivery confirmation, invoices, payment status. | Documents (shared only) | — |
| 10 | `reporting` | Report catalogue, **report viewer** (filters, grouping, drill-down), saved reports, schedules, exports (PDF, Excel, CSV) | — | — |
| 10 | `dashboard` | Executive widgets added to Home, widget customization (S) | — | — |
| 10 | `ai_assistant` | **Assistant chat** (S: record citations, proposed actions need confirmation through normal screens) | — | — |

## 5. Shared Components First Needed

| Phase | Components |
|---|---|
| 1 | AppText, AppButton, AppInput, AppIcon, AppCard, AppBadge, AppAvatar, AppSwitch, AppDivider, AppSkeleton, AppSpinner · FormInput, FormSelect, FormCheckbox, FormErrorMessage, FormSection · ScreenContainer, ScreenHeader, SectionHeader, KeyboardAwareContainer, AppModal, ConfirmationDialog, AppTabs · DataList, InfiniteList, ListItem, SearchBar, FilterBar, FilterSheet, StatusBadge, EmptyState, ErrorState, LoadingState · DashboardGrid, DashboardWidget, StatCard · CanAccess, PermissionGuard · EmployeeCard, EmployeeSelector · AppToast, OfflineBanner (DESIGN_SYSTEM proposal) |
| 2 | DynamicForm, FormMultiSelect, FormDatePicker, FormTimePicker, FormTextArea, FormFileUpload, FormSearchableDropdown, UserSelector, DepartmentSelector · RequestCard, ApprovalCard, ApprovalTimeline, ActivityLog, Timeline, DocumentCard, NotificationCard · BottomSheet, SortSelector, FloatingActionButton |
| 3+ | FormCurrencyInput, FormNumberInput, CurrencyDisplay, ProjectSelector, ProjectCard, TaskCard, CustomerCard, SupplierCard, ProductCard, InvoiceCard, ProgressIndicator, charts (LineChart, BarChart, PieChart, ProgressChart, ChartContainer), KPICard, QuickActionCard, SummaryCard, DataTable, Pagination |

Each component is created when it is first needed and documented in COMPONENT_LIBRARY.md (D-002).

As built through P1-24 (D-080, D-081, D-083, D-084), some names differ from the plan above:

- `AppInput` and `FormInput` are `AppTextInput` and `FormTextField`; `AppBadge` is `StatusBadge`; `AppDivider` is `ListSeparator`; `AppSkeleton` is `ListSkeleton`; `AppSpinner` is `LoadingState`.
- `DataList` also covers `InfiniteList` and pages itself.
- `KeyboardAwareContainer` is part of `ScreenContainer`.
- `ConfirmationDialog` is `useConfirm()`.
- `BottomSheet` came early, with `SelectField`.
- `DashboardGrid`, `DashboardWidget`, and `StatCard` are built (P1-23), with `ListGroup` and `NoticeCard`. Pushed screens used the native stack header until the redesign (D-117).
- P1-24 added the shells `ListScreen`, `FormScreen`, and `HubScreen`; the record pickers `RecordPicker` and `FormRecordPicker` (the employee and organization selectors' job); `DateField` and `FormDateField` (the planned `FormDatePicker`); and `ChoiceButton`, `FormFieldFrame`, `ActionList`, `IdentityHeader`, `QueryState`, and `AccessDeniedScreen`.
- P2-04 added `DynamicForm`, `FormCheckbox` with `FormRadioGroup` (on `ChoiceRow`), `MultiSelectField` and `FormMultiSelect`, `FormCurrencyField` (the planned `FormCurrencyInput`, early), and `FormDateRangeField`. `FormDateField`'s `mode="time"` is the planned `FormTimePicker`; `SelectField`'s `searchable` is `FormSearchableDropdown`; `FormRecordPicker` is the user and department selectors; and `FormTextField`'s `multiline` is `FormTextArea`.
- P2-10 added `AppTabs`, `FilterBar` (one row of chips, without a sheet), `FormFileUpload` with `AddFileSheet`, `UploadRow`, and `FileRow` (the planned `DocumentCard`), `FormRecordsPicker`, `LifecycleBadge`, `ReasonSheet`, `ChoiceSheet`, `IconButton`, `CodeAndNames`, the rows for set-up records (`RecordRow`, `RecordTreeRow`, `RecordStatusRow`), `VersionList`, and `FormCondition`. Requests, tasks, and notifications are `ListItem`s, so `RequestCard`, `ApprovalCard`, and `NotificationCard` aren't needed; the approval's steps and history belong to the `approvals` feature.
- P3-03 added `StepsScreen` with `ProgressIndicator`, and photos in `AppAvatar` and `IdentityHeader`.
- The redesign (D-114 to D-119) added the glass (`GlassSurface`, `GlassHeader`, `GlassBottomNav`), the app's own `ScreenHeader`, `FloatingActionButton`, `KPICard`, `HeroCard`, `BentoGrid` (in place of `DashboardGrid`), `ModuleCard`, `QuickActionButton` (the planned `QuickActionCard`), `SortButton` (the planned `SortSelector`), `SwipeRow`, `TimelineItem` (the planned `Timeline`), and the charts. `StatCard` went.
- P4-04 added `Board`. A customer is an `IdentityHeader` and `ListItem`s, so `CustomerCard` isn't needed.
- P4-03 made the CRM's `RelatedGroup` shared, for a record's documents.
- Still to come with their first screens: `AppModal` and `FilterSheet`.

## 6. Screens Constrained on Mobile (candidates for the deferred web app)

The web app is deferred (D-012), so the screens below get **simplified, functional mobile versions**. They are the strongest reasons to prioritize the web expansion later (risk R-003 in [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md)).

| Screen | Mobile approach |
|---|---|
| Workflow step and condition editor | Steps by stage; a step's place is chosen by its neighbours. Conditions are rows of a fact, a comparison, and a value, joined by all or any. A condition the rows can't show is kept as it is (D-096). |
| Form definition editor | A list of fields by section, with a type picker from the allowlist. Move earlier and Move later instead of dragging, and a preview (D-096). |
| Role permission editor | One module at a time, with a scope picker for each permission |
| Gantt charts | A read-only horizontal timeline per WBS level. Editing is done on the task form. |
| Bank reconciliation | Statement lines on one side, with a suggested match on a sheet |
| Wide financial reports and DataTable | Frozen first column with horizontal scrolling. Export to PDF or Excel for full width. |
| BOQ editing | Section-by-section editing with totals pinned to the bottom |

## 7. Future Web Platform Inventory (deferred, D-012)

This is recorded only so that APIs stay client-agnostic. Nothing here is built until it is approved.

- **Admin console:** users, the roles × permissions grid, visual workflow designer, form builder, settings.
- **Finance back-office:** journals, reconciliation, period close, full-width reports.
- **Projects:** interactive Gantt, resource planning, portfolio dashboards.
- **Procurement:** wide comparison tables, supplier management.
- **Reporting and BI:** report designer, scheduled delivery management.
- **Customer and supplier web portals:** the same APIs as the mobile portals.
- **Shell:** global navigation shell (collapsible sidebar, global search, organization and branch selector, breadcrumbs, notification center, quick-create), per requirements §28.
