# Module Registry

> **Status:** **Approved** (Phase 0 signed off 2026-12-14).
> **Rules:** Rule §15 (dynamic modules and navigation) and Rule §4 (configuration-driven design). Related decisions: D-016 (module list) and D-027 (mobile navigation).

This file is the **canonical list of module identifiers**. Every other document uses these ids: [ARCHITECTURE.md](ARCHITECTURE.md), [PERMISSIONS.md](PERMISSIONS.md), [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md), [SCREEN_INVENTORY.md](SCREEN_INVENTORY.md), and [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md).

---

## 1. How the Registry Works

There are two halves, a frontend half and a backend half.

| Half | Where | Owns |
|---|---|---|
| **Mobile route registry** | `mobile/src/config/modules.ts` (typed, local) | Icon, route, title translation key, category, display order. This is presentation only. |
| **Backend module settings** | Each module's `register()` (permissions, flags and their defaults) and the `settings` module (`module_settings`, `feature_flags`) | Whether the module is enabled for each organization, feature flags, and the permissions each module declares |

At login, `GET /api/v1/me/bootstrap` returns the user's effective permissions, the modules enabled for their organization, and the active feature flags. The app shows a module only when **all** of these are true:

1. The module exists in the local route registry (the allowlist).
2. The module is enabled for the active organization.
3. The module's feature flag, if it has one, is on.
4. The user holds at least one of the module's entry permissions, if it has any. Notifications and search have none: every member has their own (D-096).

A module is enabled in an organization while its `module.<id>` flag is on and the organization hasn't switched it off (`PUT /api/v1/module-settings/{id}`). Platform modules have no module flag, so they are always on (D-074).

Hiding a module in the app is for usability only. The backend still checks permissions on every endpoint and rejects calls to a disabled module with `403 module_disabled`. `RequirePermission` makes that check after the grant, so every route has it (D-074).

### Registry Entry Shape (TypeScript sketch)

```ts
type ModuleId = 'projects' | 'procurement' | /* …every id in §4 */ string;

interface ModuleRegistryEntry {
  id: ModuleId;                       // canonical id (§4)
  titleKey: string;                   // e.g. 'modules.projects.title'
  icon: AppIconName;                  // allowlisted icon name
  route: Href;                        // typed Expo Router href, e.g. '/projects'
  entryPermissions: string[];         // any-of, e.g. ['projects.view']
  featureFlag?: string;               // e.g. 'module.projects'
  category: NavigationCategory;       // §2
  order: number;                      // ascending within its category
  aboutKey: string;                   // what is in it, in a few words
  placement: 'tab' | 'work' | 'more' | 'admin'; // 'tab': a tab of its own (navigation/tabs.ts)
}
```

## 2. Navigation Categories

All of them are on **Modules** (D-116), in the order of this table: what people work in (`placement: 'work'`), then their workspace (`'more'`), then administration (`'admin'`). Each category has a color (`config/categoryTones.ts`), so a module is found by its place and not only by its name.

| Category | Placement | Display order within it |
|---|---|---|
| `people` | `work` | 10 |
| `commercial` | `work` | 20 |
| `projects` | `work` | 30 |
| `operations` | `work` | 40 |
| `finance` | `work` | 50 |
| `insights` | `work` | 60 |
| `self_service` | `more` | 10 |
| `workspace` | `more` | 20 |
| `administration` | `admin` | 90 |

## 3. Mobile Navigation (D-027, D-116)

The routes are the five tabs of D-027. The floating navigation shows Notifications and Requests as one destination, **Activity**, and has the **quick actions** in its middle (DESIGN_SYSTEM §10).

| Destination | Route | What feeds it | Hidden when |
|---|---|---|---|
| Home | `/home` | `dashboard`: permission-aware widgets (Rule §4) | Never |
| Modules | `/work` | Every registry entry the user can access that isn't a tab of its own, grouped by category, with a search | The user can access no module |
| Activity: Requests | `/requests` | `approvals`: my requests, the new-request catalogue, the approval inbox | `module.approvals` is off, or the user holds none of its entry permissions |
| Activity: Notifications | `/notifications` | `notifications` | `module.notifications` is off |
| Profile | `/more` | The account, the organization, settings, about, and sign-out | Never |
| Quick actions | — | The allowlist in `features/quick-actions/constants/quickActions.ts`. A module adds its action with its first form. | The user may start nothing |

Route groups:

```text
app/(auth)/…
app/(protected)/(tabs)/{home,work,requests,notifications,more}
app/(protected)/<feature>/…
```

Session protection lives in `app/(protected)/_layout.tsx`, so the tabs are always protected.

## 4. Module Catalogue

**How to read this table**

- **Route**: the Expo Router base path. **Phase**: the delivery phase, from [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md).
- **Entry permission**: any-of. **Flag**: the per-organization feature flag.
- **Icon**: a MaterialCommunityIcons name, to be checked against the icon set at implementation.

### Platform and Administration

| id | Title key | Icon | Route | Entry permission | Flag | Category / placement | Phase |
|---|---|---|---|---|---|---|---|
| `core` | — | — | — | — | — | Kernel. No UI. | 1 |
| `auth` | `modules.auth.title` | — | `/(auth)/login` | — | — | No menu entry | 1 |
| `users` | `modules.users.title` | `account-multiple-outline` | `/admin/users` | `users.view` | — | administration / admin | 1 |
| `access` | `modules.access.title` | `shield-key-outline` | `/admin/roles` | `access.roles.view` | — | administration / admin | 1 |
| `organizations` | `modules.organizations.title` | `domain` | `/admin/organization` | `organizations.view` | — | administration / admin | 1 |
| `audit` | `modules.audit.title` | `clipboard-text-clock-outline` | `/admin/audit` | `audit.view` | — | administration / admin | 1 |
| `settings` | `modules.settings.title` | `cog-outline` | `/admin/settings` | `settings.view`, or the grant of any other section of its hub (`SETTINGS_LINKS`, D-096) | — | administration / admin | 1 (flags and modules), 2 (rest) |
| `integrations` | `modules.integrations.title` | `connection` | `/admin/integrations` | `integrations.view` | — | administration / admin | With its first adapter: it has no API or screen yet (D-096) |
| `dashboard` | `modules.dashboard.title` | `view-dashboard-outline` | `/home` | — (widgets are checked one by one) | — | Home tab | 1 (system), 10 (executive KPIs) |

### Shared Business Services

| id | Title key | Icon | Route | Entry permission | Flag | Category / placement | Phase |
|---|---|---|---|---|---|---|---|
| `approvals` | `modules.approvals.title` | `check-decagram-outline` | `/requests` | any of `approvals.requests.create`, `approvals.tasks.act` (every employee holds both), or `approvals.requests.view` (D-090) | `module.approvals` | Requests tab | 2 |
| `notifications` | `modules.notifications.title` | `bell-outline` | `/notifications` | — (every user has their own) | `module.notifications` | Notifications tab | 2 |
| `documents` | `modules.documents.title` | `folder-outline` | `/documents` | `documents.view` | `module.documents` | workspace / more | 2 |
| `search` | `modules.search.title` | `magnify` | `/search` | — (results are filtered by permission) | `module.search` | Header action | 2 |
| `calendar` | `modules.calendar.title` | `calendar-month-outline` | `/calendar` | `calendar.view` | `module.calendar` | workspace / more | 2 |
| `communication` | `modules.communication.title` | `bullhorn-outline` | `/communication` | `communication.announcements.view` | `module.communication` | workspace / more | 3 (announcements), 9 (rest) |

### People

| id | Title key | Icon | Route | Entry permission | Flag | Category / placement | Phase |
|---|---|---|---|---|---|---|---|
| `employees` | `modules.employees.title` | `badge-account-horizontal-outline` | `/employees` | `employees.directory.view` | `module.employees` | people / work | 1 (employee record and reporting lines, maintained by HR), 3 (full HR profile) |
| `attendance` | `modules.attendance.title` | `account-clock-outline` | `/attendance` | — (everyone checks in; the rest by permission, D-106) | `module.attendance` | people / work | 3 |
| `leave` | `modules.leave.title` | `beach` | `/leave` | — (everyone asks for leave; the rest by permission, D-107) | `module.leave` | people / work | 3 |
| `timesheets` | `modules.timesheets.title` | `timetable` | `/timesheets` | — (everyone fills in their own week; the rest by permission, D-109) | `module.timesheets` | people / work | 3 |
| `employee_services` | `modules.employeeServices.title` | `account-heart-outline` | `/employee-services` | — (everyone asks for things; the rest by permission, D-111) | `module.employee_services` | self_service / more | 3 |
| `payroll` | `modules.payroll.title` | `cash-multiple` | `/payroll` | `payroll.view` (staff open their own payslips through self-service) | `module.payroll` | people / work | 7 |
| `recruitment` | `modules.recruitment.title` | `account-search-outline` | `/recruitment` | `recruitment.view` | `module.recruitment` | people / work | 9 |
| `performance` | `modules.performance.title` | `chart-timeline-variant` | `/performance` | `performance.view` | `module.performance` | people / work | 9 |
| `restaurant` | `modules.restaurant.title` | `food-outline` | `/restaurant` | `restaurant.view` | `module.restaurant` | self_service / more | 9 (optional) |

### Commercial and Projects

| id | Title key | Icon | Route | Entry permission | Flag | Category / placement | Phase |
|---|---|---|---|---|---|---|---|
| `crm` | `modules.crm.title` | `handshake-outline` | `/crm` | `crm.view` | `module.crm` | commercial / work | 4 |
| `sales` | `modules.sales.title` | `file-document-multiple-outline` | `/sales` | `sales.view` | `module.sales` | commercial / work | 4 |
| `tenders` | `modules.tenders.title` | `gavel` | `/tenders` | `tenders.view` | `module.tenders` | commercial / work | 4 |
| `contracts` | `modules.contracts.title` | `file-certificate-outline` | `/contracts` | `contracts.view` | `module.contracts` | commercial / work | 4 |
| `projects` | `modules.projects.title` | `clipboard-flow-outline` | `/projects` | `projects.view` | `module.projects` | projects / work | 5 |

### Operations

| id | Title key | Icon | Route | Entry permission | Flag | Category / placement | Phase |
|---|---|---|---|---|---|---|---|
| `procurement` | `modules.procurement.title` | `cart-outline` | `/procurement` | `procurement.view`, `procurement.supplier_invoices.view` | `module.procurement` | operations / work | 6 |
| `inventory` | `modules.inventory.title` | `warehouse` | `/inventory` | `inventory.view` | `module.inventory` | operations / work | 6 |
| `maintenance` | `modules.maintenance.title` | `wrench-outline` | `/maintenance` | `maintenance.view` | `module.maintenance` | operations / work | 8 |
| `assets` | `modules.assets.title` | `laptop` | `/assets` | `assets.view` | `module.assets` | operations / work | 8 |
| `qhse` | `modules.qhse.title` | `shield-check-outline` | `/qhse` | `qhse.view` | `module.qhse` | operations / work | 8 |

### Finance and Insights

| id | Title key | Icon | Route | Entry permission | Flag | Category / placement | Phase |
|---|---|---|---|---|---|---|---|
| `finance` | `modules.finance.title` | `bank-outline` | `/finance` | any of `finance.journal_entries.view`, `finance.accounts.view`, or `finance.view` (D-096) | `module.finance` | finance / work | 2 (structures and posting interfaces), 7 (full) |
| `reporting` | `modules.reporting.title` | `chart-box-outline` | `/reports` | `reporting.view` | `module.reporting` | insights / work | 10 (module reports ship with each module) |
| `ai_assistant` | `modules.aiAssistant.title` | `robot-outline` | `/assistant` | `ai_assistant.use` | `module.ai_assistant` | insights / work | 10 (optional) |

### External Portals

| id | Title key | Icon | Route | Entry permission | Flag | Category / placement | Phase |
|---|---|---|---|---|---|---|---|
| `portals` | `modules.portals.title` | `account-tie-outline` | `/portal` | `portals.customer.access`, `portals.supplier.access` | `portals.customer`, `portals.supplier` | Replaces Work for external users | 9 |

## 5. Feature Flag Catalogue

Each module declares its flags in code with their defaults (`registry.add_feature_flags`). `feature_flags` stores only the choices that differ: the deployment's and each organization's. The organization's choice wins, then the deployment's, then the default. The result is cached in Redis for 60 seconds and delivered in the bootstrap response. Flag keys are typed constants on both ends (D-074).

Declared so far: `module.employees`, `auth.employee_id_login` and `auth.biometric_unlock` (P1-14); `module.approvals` (P2-03); `module.notifications`, `notifications.email`, and `notifications.push` (P2-05); `module.documents` and `documents.malware_scan` (P2-06); `module.calendar` (P2-07); `module.search` (P2-08); `module.finance` (P2-09); `module.attendance` (P3-04); `attendance.location_check` (P3-05); and `module.leave` (P3-08), `module.timesheets` (P3-10), `module.employee_services`, and `module.communication` (both P3-12); `module.crm` (P4-01); and `module.sales` (P4-05); `module.tenders` (P4-08); `module.contracts` (P4-09). The six Phase 2 module flags are on since the owner signed that phase off (2026-12-16), the five of Phase 3 since 2026-12-17, and the four of Phase 4 since 2026-12-23. The rest of this catalogue is declared by each module when it is built.

### Module Flags (`module.<id>`)

There is one flag per module with a "Flag" value in §4.

- **Every phase:** a new module's flag is **off** until its phase passes its gate and the owner signs it off; then its default becomes on. This follows the requirement to "use feature flags to disable incomplete or unvalidated modules".
- **Phase 1 itself:** only the foundation modules are on, including `employees` for the basic employee record.

### Capability Flags

| Flag | Default | Purpose |
|---|---|---|
| `auth.employee_id_login` | on | Allow login by employee ID as well as email |
| `auth.biometric_unlock` | on | Allow opt-in local biometric unlock on devices. Read by the app since P1-25: off hides the choice, and a device that turned it on drops it after its next unlock (D-085). |
| `attendance.location_check` | off | The location is compared with the business locations at check-in and check-out only, and never kept. The app says so first. **Built (P3-05, D-104)** |
| `attendance.biometric_devices` | off | Biometric attendance device integration |
| `documents.malware_scan` | off | Scan uploads with ClamAV before anyone can download them. Needs `CLAMAV_HOST`; without a working scanner, files wait (D-092). |
| `communication.direct_messages` | off | Direct messages between users |
| `notifications.email` | on | Email notification channel |
| `notifications.push` | off | Mobile push channel. Off until the owner chooses a gateway (Q-018, D-091). |
| `finance.e_invoicing` | off | Egyptian e-invoicing adapter. **No transmission** until it is configured, tested, and approved. |
| `inventory.negative_stock_exceptions` | off | Allow audited negative-stock exceptions |
| `restaurant.finance_integration` | off | Post restaurant subsidies and charges to accounting |
| `ai.external_providers` | off | Allow external AI providers. Needs administrator authorization (requirements §25). |
| `portals.customer` | off | Customer portal |
| `portals.supplier` | off | Supplier portal |

## 6. Adding a Module

1. Add the id to the backend `ModuleId` enum and create `backend/app/modules/<id>/module.py` with its `register()` hook (see ARCHITECTURE §6.3).
2. Declare the module's permissions in `modules/<id>/permissions.py` and document them in PERMISSIONS.md.
3. Declare a `module.<id>` flag, off by default, in `register()` with `registry.add_feature_flags` (D-074). No data migration is needed.
4. Add the registry entry in `mobile/src/config/modules.ts` and add the translation keys for both AR and EN.
5. Add a row to §4 of this file and the module's screens to SCREEN_INVENTORY.md.

You never change the navigation code itself.
