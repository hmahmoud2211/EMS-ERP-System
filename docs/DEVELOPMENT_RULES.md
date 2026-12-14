# EMS ERP — Development Rules

> **Status:** Permanent and mandatory. Established 2026-12-14.
> **Scope:** Every development task, module, screen, component, API, database model, and architectural decision.
> **Precedence:** These rules take precedence over conflicting technical recommendations in any later project requirements, unless the project owner explicitly authorizes a change. Authorized changes are recorded in [DECISIONS.md](DECISIONS.md).

[CLAUDE.md](../CLAUDE.md) summarizes this document. This document holds the full detail and wins if the two differ, so update both together. Section numbers are stable. Refer to them as **Rule §N**.

---

## Contents

0. [Precedence and Scope Handling](#0-precedence-and-scope-handling)
1. [Mandatory Technology Stack](#1-mandatory-technology-stack)
2. [Strict File Size Rules](#2-strict-file-size-rules)
3. [Reusable Component Architecture](#3-reusable-component-architecture)
4. [Dynamic and Configuration-Driven Architecture](#4-dynamic-and-configuration-driven-architecture)
5. [Feature-Based Frontend Architecture](#5-feature-based-frontend-architecture)
6. [Screen Implementation Rules](#6-screen-implementation-rules)
7. [Custom Hooks](#7-custom-hooks)
8. [State Management](#8-state-management)
9. [Centralized API Communication](#9-centralized-api-communication)
10. [FastAPI Backend Architecture](#10-fastapi-backend-architecture)
11. [Backend Separation of Responsibilities](#11-backend-separation-of-responsibilities)
12. [Reusable Backend Infrastructure](#12-reusable-backend-infrastructure)
13. [Database Rules](#13-database-rules)
14. [Dynamic Forms](#14-dynamic-forms)
15. [Dynamic Module and Navigation System](#15-dynamic-module-and-navigation-system)
16. [Permissions and Security](#16-permissions-and-security)
17. [UI/UX and Centralized Design System](#17-uiux-and-centralized-design-system)
18. [Arabic and English Localization](#18-arabic-and-english-localization)
19. [Standard Screen States](#19-standard-screen-states)
20. [Performance Requirements](#20-performance-requirements)
21. [Offline Support](#21-offline-support)
22. [TypeScript Coding Standards](#22-typescript-coding-standards)
23. [Python Coding Standards](#23-python-coding-standards)
24. [Automated Testing](#24-automated-testing)
25. [Git and Development Workflow](#25-git-and-development-workflow)
26. [Documentation and Persistent Project Context](#26-documentation-and-persistent-project-context)
27. [Prohibited Development Practices](#27-prohibited-development-practices)
28. [Mandatory Workflow Before Implementing Any Feature](#28-mandatory-workflow-before-implementing-any-feature)
29. [Required Implementation Summary](#29-required-implementation-summary)
- [Appendix A — Naming Conventions](#appendix-a--naming-conventions)

---

## 0. Precedence and Scope Handling

- When later requirements recommend **Django, Django REST Framework, or any other backend framework**, replace that recommendation with the FastAPI architecture in §10–§12.
- When later requirements mention a **separate web administration application**, treat it as a future optional expansion. It is not part of the initial mobile scope.
- The size of the ERP requirements never justifies weakening code quality, modularity, component reuse, security, or the 150-line screen limit.
- Make minor technical decisions without asking, and document them in [DECISIONS.md](DECISIONS.md).
- **Get the owner's authorization** before any destructive operation, major architecture change, production deployment, paid service, or consequential unresolved business rule.

---

## 1. Mandatory Technology Stack

### Mobile Application

| Concern | Technology |
|---|---|
| Framework | React Native + Expo |
| Language | TypeScript (strict mode) |
| Routing | Expo Router |
| Server state | TanStack Query |
| Global client state | Zustand |
| Forms | React Hook Form |
| Validation | Zod |
| HTTP | Axios (one centralized instance) |
| Sensitive credentials | Expo SecureStore |
| Approved offline functionality | SQLite |
| Animation | React Native Reanimated |
| Text | Centralized localization system |

The application must support **Android and iOS**.

### Backend

| Concern | Technology |
|---|---|
| Language / framework | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy 2.0 |
| Migrations | Alembic |
| Schemas / validation | Pydantic |
| Cache and job infrastructure | Redis |
| Background tasks (where required) | Celery |
| Real-time (where required) | WebSockets |
| Authentication | JWT |
| Testing | Pytest |
| API documentation | OpenAPI and Swagger |

### Infrastructure

- Docker and Docker Compose
- Git and GitHub Actions
- Environment-based configuration
- S3-compatible storage or MinIO for documents
- Development, staging, and production environments

### Stack Rules

- Use stable, mutually compatible dependency versions.
- Install Expo-managed native packages with `npx expo install <pkg>` so their versions match the Expo SDK.
- Pin backend dependency versions in `pyproject.toml` together with a lockfile.
- Never replace any part of the stack without explicit authorization.
- Every dependency added beyond the stack above needs a justification recorded in DECISIONS.md, because §27 prohibits unnecessary dependencies.
- Do not build a separate web application unless the owner specifically requests one.

---

## 2. Strict File Size Rules

This rule is mandatory. A **physical line** is any line in the file, including imports, comments, and blank lines.

| File type | Limit | CI behaviour |
|---|---|---|
| Screen files | **150 lines maximum**. Aim for 40–100 lines. Refactor once a screen reaches 120. | **Fails the build** |
| Reusable UI components | **150 lines maximum** | **Fails the build** |
| Custom hooks | Preferably under 120 | Warns |
| API service files | Preferably under 150 | Warns |
| Backend routers | Preferably under 150 | Warns |
| Backend service files | Preferably under 200 | Warns |
| Utility files | Preferably under 150 | Warns |
| Test files | May exceed when test coverage justifies it | Exempt |
| Generated files (e.g. OpenAPI types) and database migrations | Exempt | Exempt |

### What Counts as a Screen File

A screen file is any of:

- a `.tsx` file under `mobile/src/features/*/screens/`
- a route file under `mobile/app/`
- any other file whose main export is a screen component (named `*Screen`)

### Screen Content Rules

Screens must mainly compose reusable components and hooks. A screen must not contain:

- complex business logic
- large inline styles
- direct API calls
- large static datasets
- duplicated UI sections

### No Bypassing

- Do not get under a limit by compressing code, removing useful formatting, or moving unrelated code into arbitrary files.
- Split large files along meaningful responsibilities.
- Never reduce test coverage to meet a line limit.

### CI Enforcement

An automated check runs in CI. It:

- rejects any screen file over 150 lines
- rejects any reusable UI component over 150 lines
- warns on the "preferably" limits

The check counts physical lines correctly, including a final line that has no trailing newline. It is created when the repository is scaffolded.

---

## 3. Reusable Component Architecture

Build the whole application from reusable components. Never build the same UI element separately on several screens.

### Shared Component Catalogue

The centralized library contains these components where appropriate. "Location" is the default folder under `mobile/src/components/`.

| Group | Components | Location |
|---|---|---|
| Basic | AppButton, AppText, AppInput, AppIcon, AppCard, AppBadge, AppAvatar, AppCheckbox, AppRadioButton, AppSwitch, AppDivider, AppSkeleton, AppSpinner | `ui/` (AppSkeleton and AppSpinner may live in `feedback/`) |
| Form | FormInput, FormSelect, FormMultiSelect, FormDatePicker, FormTimePicker, FormTextArea, FormCheckbox, FormCurrencyInput, FormNumberInput, FormFileUpload, FormSearchableDropdown, FormErrorMessage, DynamicForm, FormSection | `forms/` |
| Layout | ScreenContainer, ScreenHeader, PageHeader, SectionHeader, SafeAreaContainer, KeyboardAwareContainer, BottomSheet, AppModal, ConfirmationDialog, AppTabs, FloatingActionButton | `layout/` |
| Data display | DataList, DataTable, ListItem, SearchBar, FilterBar, FilterSheet, SortSelector, Pagination, StatusBadge, RefreshableList, InfiniteList | `data-display/` |
| Feedback | EmptyState, ErrorState, LoadingState | `feedback/` |
| ERP | EmployeeCard, ProjectCard, CustomerCard, SupplierCard, ProductCard, InvoiceCard, RequestCard, ApprovalCard, DocumentCard, TaskCard, NotificationCard, Timeline, ApprovalTimeline, ActivityLog, ProgressIndicator, UserSelector, DepartmentSelector, ProjectSelector, EmployeeSelector, CurrencyDisplay | `shared/` |
| Dashboard | DashboardGrid, DashboardWidget, KPICard, StatCard, QuickActionCard, SummaryCard | `data-display/`, or `features/dashboard/components/` when only the dashboard uses it |
| Charts | LineChart, BarChart, PieChart, ProgressChart, ChartContainer | `charts/` |

### Requirements for Every Shared Component

Each shared component must:

- use TypeScript
- have clearly defined props
- support light and dark themes
- support Arabic and English
- support RTL and LTR
- support accessibility (labels, roles, touch targets, contrast, font scaling)
- use centralized design tokens
- be configurable
- contain no hardcoded business data
- stay free of unnecessary module-specific logic

### Creation Rules

- Before creating a component, check `COMPONENT_LIBRARY.md` and `src/components/` for an equivalent. Reuse it if one exists.
- **The catalogue is built on demand.** Create a component when the first real feature needs it, not ahead of time. Do not build abstractions that have no current purpose.
- A component used by only one feature lives in that feature's `components/` folder. When a second feature needs it, move it to the shared layer.
- Document every new shared component in COMPONENT_LIBRARY.md: its purpose, props, a usage example, and related components.

---

## 4. Dynamic and Configuration-Driven Architecture

The ERP is dynamic, not hardcoded. Build configurable systems for:

- application modules and navigation menus
- user permissions and user roles
- dashboard widgets
- form fields
- approval workflows
- status definitions
- notification types
- report configurations
- department structures
- employee types
- project categories
- leave types
- expense categories
- currency settings and company settings
- feature flags

### Rules

- **The backend is the source of truth** for organization-specific configuration and for permissions.
- Use local typed configuration only for presentation details that administrators never need to edit.
- **Use one reusable dashboard system.** Do not build a dashboard screen per role. The dashboard renders widgets according to the user's permissions, role, department, organization, enabled modules, and preferences.
- **Do not build near-identical screens per request type.** Use shared request components, configurable forms, and the reusable approval workflow.
- Build a specialized screen only when the business process needs a genuinely different interaction.

### Server-Driven Configuration Safety

- Backend-driven configuration is validated with Pydantic on the server and parsed with Zod on the client.
- Configuration may reference only **allowlisted** component, widget, and field types. The client ignores unknown types safely (renders nothing or a neutral fallback) and logs them. Unknown types never crash the app.
- Never execute JavaScript, SQL, or Python received through configuration. That rules out `eval`, `new Function`, dynamic imports built from config strings, and SQL assembled from config text.

---

## 5. Feature-Based Frontend Architecture

```text
mobile/
  app/                  # Expo Router: lightweight route files only
    _layout.tsx
    (auth)/             # unauthenticated routes
    (protected)/        # authenticated routes; session guard lives in its _layout
    (tabs)/             # tab navigator; reachable only when authenticated
  src/
    components/         # ui/ forms/ layout/ feedback/ data-display/ charts/ shared/
    features/           # auth/ dashboard/ employees/ attendance/ leave/ payroll/ crm/ sales/
                        # projects/ procurement/ inventory/ finance/ maintenance/ approvals/
                        # documents/ notifications/ settings/ (others as required)
    hooks/  api/  stores/  config/  constants/  providers/  theme/
    localization/  types/  utils/  validation/  storage/  permissions/
  assets/
  scripts/
  tests/
```

### Inside a Feature

A feature contains only the folders it needs:

```text
features/projects/
  components/  screens/  hooks/  api/  types/  schemas/  utils/  constants/  tests/
  index.ts      # the feature's public API
```

### Rules

- Route files in `app/` stay light. They import and render the matching feature screen, and pass typed route parameters to it.
- Expo Router requires route files to use a default export. This is the only place default exports are allowed.
- `(tabs)` must never be reachable without a session. If it stays a sibling of `(protected)`, its layout applies the same session guard. The final nesting is decided at scaffolding.
- A feature must not depend on the internals of an unrelated feature. Cross-feature imports go only through the other feature's `index.ts`. Code used by several features belongs in the shared layer.
- Do not create circular dependencies. ESLint `import/no-cycle` enforces this.
- The import alias `@/` maps to `mobile/src/`.

---

## 6. Screen Implementation Rules

Every screen follows a clean composition structure. The screen coordinates components; it does not implement everything itself.

```tsx
import { ScreenContainer } from '@/components/layout';
import { ProjectHeader } from '../components/ProjectHeader';
import { ProjectSummary } from '../components/ProjectSummary';
import { ProjectList } from '../components/ProjectList';
import { ProjectFilters } from '../components/ProjectFilters';
import { useProjectsScreen } from '../hooks/useProjectsScreen';

export function ProjectsScreen() {
  const {
    projects,
    summary,
    filters,
    isLoading,
    error,
    updateFilters,
    refresh,
    openProject,
  } = useProjectsScreen();

  return (
    <ScreenContainer>
      <ProjectHeader />
      <ProjectSummary data={summary} />
      <ProjectFilters filters={filters} onChange={updateFilters} />
      <ProjectList
        projects={projects}
        loading={isLoading}
        error={error}
        onRefresh={refresh}
        onSelect={openProject}
      />
    </ScreenContainer>
  );
}
```

### What to Extract, and Where

| Concern | Goes to |
|---|---|
| API communication | API services and query hooks |
| Complex state management | Hooks |
| Forms | Reusable form components |
| Validation | Schemas |
| Styles | Centralized tokens or dedicated style files |
| Business logic | Services and utilities |
| Repeated sections | Reusable components |

Do not create monolithic screens.

---

## 7. Custom Hooks

Move reusable functionality into custom hooks. Expected examples:

- **Session and identity:** `useAuth`, `useCurrentUser`, `usePermissions`
- **Domain data:** `useDashboard`, `useProjects`, `useEmployees`, `useAttendance`, `useApprovals`
- **Lists:** `usePagination`, `useSearch`, `useFilters`, `useDebounce`
- **Device and app:** `useNetworkStatus`, `useNotifications`, `useTheme`, `useLocalization`, `useOfflineSync`
- **Actions:** `useFileUpload`, `useFormSubmission`

### Rules

- Do not duplicate logic for fetching, filtering, pagination, form handling, or permission checks.
- Give each hook one clear purpose and keep it independently testable.
- Never write one oversized hook that holds all application logic.
- A screen hook (`use<Name>Screen`) combines query hooks, filter state, and navigation handlers for a single screen.

---

## 8. State Management

| Mechanism | Use for |
|---|---|
| **TanStack Query** | Backend data, queries, mutations, cache management, pagination, background refetching, query invalidation, optimistic updates where safe |
| **Zustand** | Authentication session, theme preference, language preference, active organization, active branch, global UI preferences, other genuinely shared client state |
| **React Hook Form** | Form values, validation, field errors, submission state |
| **Local React state** | Temporary UI state belonging to one component |

### Rules

- Do not copy server data into Zustand without a real need.
- Do not create global state for a value that only one component uses.
- Never store passwords or sensitive credentials in unencrypted persistent state.
  - The **access token** is held in memory only, in a non-persisted store.
  - The **refresh token** is stored in Expo SecureStore.
- Persisted client preferences, such as theme and language, must be non-sensitive. Prefer storage already in the stack over adding a new storage dependency.

---

## 9. Centralized API Communication

All backend communication goes through one centralized API layer.

### Infrastructure to Implement

- a single central Axios instance (`src/api/`)
- the API URL taken from the environment
- authentication headers
- request and response interceptors
- token refresh management
- **concurrent refresh protection:** one in-flight refresh promise shared by every request that receives a 401
- standardized error handling: one normalized `ApiError` type carrying `status`, `code`, `message`, `fieldErrors`, and `requestId`
- request cancellation
- timeout configuration
- safe retry policies
- network error handling

If the token refresh fails, clear the session and send the user to the auth routes.

### Organization

- API services are organized by business feature, for example `authApi`, `employeesApi`, `projectsApi`, `attendanceApi`, `procurementApi`, `inventoryApi`, `financeApi`, `approvalsApi`.
- Each service lives at `features/<feature>/api/<feature>Api.ts` and is used only through TanStack Query hooks.
- Each feature has a query-key factory, for example `projectKeys`.
- Request and response contracts are typed. Where practical, generate TypeScript types from the FastAPI OpenAPI schema into a generated folder that nobody edits by hand.

### Prohibitions

- Never place Axios or `fetch` calls directly in screens or components.
- Never automatically retry a non-idempotent business operation unless duplicates are prevented (an `Idempotency-Key` header that the server enforces).
- Retry only GET requests and other idempotent requests.

---

## 10. FastAPI Backend Architecture

The backend is a **modular monolith**. Do not introduce microservices during initial development.

```text
backend/
  app/
    main.py
    core/          # config.py database.py security.py permissions.py exceptions.py logging.py middleware.py
    api/v1/        # router.py (mounts module routers)
    modules/       # auth organizations users employees attendance leave payroll crm sales projects
                   # procurement inventory finance assets maintenance documents approvals
                   # notifications reporting ai_assistant audit
    shared/        # models/ schemas/ services/ utilities/
    integrations/
    workers/
  migrations/
  scripts/
  tests/
  Dockerfile
  pyproject.toml
```

### Inside a Module

Each module contains the layers it needs:

```text
modules/projects/
  models.py  schemas.py  router.py  service.py  repository.py
  permissions.py  dependencies.py  enums.py  exceptions.py  tests/
```

Split these files further when a responsibility grows too large. Do not create files or layers that simple functionality does not need.

---

## 11. Backend Separation of Responsibilities

Requests flow **API Router → Service Layer → Repository / Data Access → PostgreSQL**.

| Layer | Responsible for | Must not |
|---|---|---|
| **Router** | Endpoints, request validation, authentication and permission dependencies, calling services, returning responses | Contain complex business logic or raw database operations. Routers stay thin. |
| **Service** | Business logic and rules, workflow validation, transaction management (the unit of work), cross-module coordination, calculations, approval rules | Know about HTTP |
| **Repository** | Queries, data retrieval, persistence, filtering, pagination, query optimization | Commit transactions. The service owns transaction boundaries. |
| **Schema** | Request and response schemas, validation, serialization. Use separate Create, Update, List, and Detail schemas where appropriate. | — |
| **Model** | Database entities, relationships, constraints, indexes | Contain HTTP-specific logic |

Use repositories where they add meaningful separation and reuse.

---

## 12. Reusable Backend Infrastructure

Build each of these once and reuse it across all ERP modules:

- pagination, filtering, sorting, and search
- authentication and authorization
- organization isolation
- audit logging
- file uploads
- notifications
- approval workflows
- document numbering
- status transitions
- background jobs
- database transactions
- idempotency
- standardized error responses

### Rules

- Never build a separate approval engine, notification system, or permission system inside a module.
- Avoid over-general CRUD abstractions that bypass a module's business rules.

---

## 13. Database Rules

Use PostgreSQL with SQLAlchemy 2.0 and Alembic.

### Design Requirements

- proper relational design
- UUID identifiers where appropriate
- foreign keys, unique constraints, check constraints, and indexes
- organization and branch isolation: tenant-scoped tables carry `organization_id`, plus `branch_id` where relevant
- `created_at` and `updated_at` as UTC `timestamptz`
- `created_by` and `updated_by` where appropriate
- explicit status definitions
- auditability
- configurable retention policies
- a deterministic SQLAlchemy naming convention for constraints and indexes (Appendix A)

### Migrations

- Every schema change needs an Alembic migration.
- Review autogenerated migrations by hand.
- Never change a production schema manually.
- CI verifies that there is a single migration head and that migrations apply cleanly to an empty database.

### Money

- Monetary values use `Numeric` with an explicit precision and scale, stored alongside an ISO 4217 currency code.
- **Never use floating-point arithmetic for financial calculations.** This applies to both the backend and the mobile app.
- Money travels over the API as a decimal string.

### Transactions and Integrity

The following must run in atomic transactions:

- financial posting
- inventory movements
- payroll processing
- payment registration
- approval transitions
- contract modifications

Prevent duplicate financial transactions and stock movements with unique constraints and idempotency keys.

### Deletion and Immutability

- Use soft deletion only where it is appropriate.
- Posted accounting records and audit history are immutable. They are corrected by reversal entries, never by editing or deleting.

### Documentation

Keep an Entity Relationship Diagram (Mermaid `erDiagram`) in `DATABASE_SCHEMA.md`.

---

## 14. Dynamic Forms

Build one reusable dynamic form engine for suitable business workflows.

### Field Types

| Group | Types |
|---|---|
| Text-like | text, email, phone, password |
| Numeric | number, currency |
| Date and time | date, time, date range |
| Choice | select, multi-select, searchable select, checkbox, radio buttons, switch |
| Files | file upload |
| ERP selectors | employee selector, department selector, project selector |

### Capabilities

- required fields and default values
- conditional visibility and conditional validation
- read-only fields and permission-controlled fields
- dependent fields and dynamic options
- form sections and multi-step forms
- Arabic and English labels

### Rules

- Frontend validation uses React Hook Form with Zod. The client builds the Zod schema from the validated form definition; it never evaluates code to do so.
- **Always repeat the authoritative validation on the backend** with Pydantic and the applicable business rules.
- Field types are allowlisted (§4).
- Do not force complex financial or engineering transactions into generic forms when a dedicated interface gives better correctness or usability.

---

## 15. Dynamic Module and Navigation System

A centralized module registry describes every module. Each entry has:

- a unique identifier
- a translation key
- an icon
- a route
- the required permission
- a feature flag
- an enabled status
- a navigation category
- a display order

### Rules

- Navigation is rendered dynamically from the user's permissions and the enabled modules. For example, users without finance permissions do not see finance modules.
- Adding a module must not require rewriting the navigation system.
- Routes come from a **typed, allowlisted route registry**. Expo Router routes are file-based, so a route exists only if its file exists. The registry controls visibility, grouping, and order. Backend configuration can enable or disable modules but can never create routes.
- Frontend navigation restrictions are for usability only. Backend authorization protects every applicable API.

---

## 16. Permissions and Security

### Role-Based Access Control

Centralized RBAC with granular permissions covers these scopes:

- module
- record
- organization
- branch
- department
- project
- field
- approval

Permission identifiers are lowercase and dotted, for example `projects.create` or `finance.invoices.approve`. They are catalogued in `PERMISSIONS.md`.

### Frontend Utilities

The app provides `PermissionGuard`, `ProtectedRoute`, `CanAccess`, `usePermissions`, and `hasPermission`:

```tsx
<CanAccess permission="projects.create">
  <AppButton label={t('projects.create')} onPress={openCreateProject} />
</CanAccess>
```

- **Every authoritative permission check happens in FastAPI.**
- Never scatter checks such as `role === 'admin'` across screens. Use permission identifiers and centralized authorization policies.

### Security Requirements

- **Access tokens:** short-lived JWTs.
- **Refresh tokens:** rotated on every use, revocable, and stored hashed on the server. Reuse of an already-rotated refresh token revokes the whole token family.
- **Passwords:** secure password hashing (Argon2id preferred).
- **Device token storage:** the access token stays in memory; the refresh token goes in SecureStore.
- **Rate limiting:** backed by Redis, and applied to authentication endpoints at a minimum.
- **Input validation:** on every endpoint.
- **HTTPS:** required for staging and production. Plain HTTP is allowed only for local development.
- **Audit logs:** append-only.
- **File uploads:**
  - verify content type and size limits
  - generate random object keys
  - keep files in private buckets
  - serve files only through short-lived presigned URLs
- **Secrets:** come from environment variables or a secret manager. Commit `.env.example` with placeholders and never commit `.env`.
- **Organization isolation:**
  - The organization and branch come from the authenticated principal, never from the request body or query string.
  - Every tenant-scoped query filters on them.
  - Isolation tests are mandatory.
- **Sensitive fields:** protected by field-level permissions and excluded from unauthorized responses.

### Never

- Hardcode API keys, passwords, or production secrets.
- Expose confidential records through logs, notifications, caches, or unauthorized API responses. Logs never contain tokens, passwords, salaries, or personal identifiers.

---

## 17. UI/UX and Centralized Design System

Build a premium, modern enterprise mobile app on one centralized design system in `mobile/src/theme/`.

### Tokens

Define tokens for:

- primary, secondary, background, surface, and text colors
- semantic colors and status colors
- typography: font families, sizes, and weights
- spacing
- border radius
- shadows
- icon sizes
- animation durations
- responsive breakpoints

### Themes

- light, dark, and system
- organization-specific branding: validated overrides from the backend, merged into the theme, with contrast still checked

### Rules

- Never hardcode hex colors, font sizes, spacing values, or border radii in screens or components. Raw values appear **only** in the theme token definitions. ESLint enforces this, for example with `react-native/no-color-literals` and `no-inline-styles`.
- Use semantic tokens:

  ```tsx
  const styles = createStyles(theme => ({
    container: {
      backgroundColor: theme.colors.surface,
      padding: theme.spacing.md,
      borderRadius: theme.radius.lg,
    },
  }));
  ```

- Build the theme and the styling utilities (such as `createStyles`) before anything uses them.
- Keep these consistent across the app:
  - headers, cards, forms, buttons
  - bottom sheets, lists, navigation
  - status indicators, error messages, loading states
- Avoid excessive animations, gradients, visual clutter, and inconsistent design patterns.

Design tokens are documented in `DESIGN_SYSTEM.md`.

---

## 18. Arabic and English Localization

Arabic and English are supported from the start.

### Requirements

- full RTL and full LTR support
- centralized translations
- dynamic language switching
- localized dates, numbers, and currency formatting
- Arabic-compatible fonts
- mirrored layouts where appropriate
- localized validation errors
- localized notifications

### Rules

- **Never hardcode user-facing text.** Use translation keys everywhere, for example `<AppButton label={t('projects.create')} />`.
- Organize translations by business module: `localization/locales/{ar,en}/<module>.json`.
- Use logical style properties (`start`/`end`, `marginStart`, `paddingEnd`) instead of left/right, and mirror directional icons in RTL.
- Store timestamps in UTC and display them in the user's timezone.
- The backend returns stable error `code`s, and the client maps them to localized messages.
- Push and in-app notifications are localized on the server in the recipient's preferred language.

### Platform Constraint

In React Native, changing the layout direction (RTL↔LTR) requires an app reload. Switching language updates text immediately, but a change of direction triggers a controlled reload that the user confirms. See DECISIONS.md.

---

## 19. Standard Screen States

Every data-driven screen handles each of these, using the shared components (LoadingState, AppSkeleton, EmptyState, ErrorState, and the offline indicator):

- initial loading and skeleton loading
- empty data
- API errors
- network disconnection
- permission denial
- refreshing
- successful operations
- failed operations

### Rules

- Never show a blank screen when a request fails.
- Never fall back to fake data when an API request fails.
- Show clear validation errors and business-rule errors.

---

## 20. Performance Requirements

### Server and Data

- server-side pagination, filtering, and sorting
- query caching with controlled background refetching
- database indexing and efficient SQL
- no N+1 queries
- background processing for expensive reports

### Client

- debounced search
- efficient list virtualization
- lazy loading where appropriate
- image optimization
- no unnecessary re-renders

### Rules

- Never download an entire table in order to filter it on the client.
- Memoize only when there is an actual performance need.
- Avoid premature optimization that adds complexity without a measurable benefit.

---

## 21. Offline Support

Offline functionality exists only for approved workflows.

### Supported Where Appropriate

- cached authorized records
- assigned engineering tasks
- draft reports and draft timesheets
- maintenance work orders
- pending file uploads

### Required Mechanisms

- **Synchronization queue:** each entry carries a client-generated idempotency key and the record version it was based on.
- **Conflict detection:** the server returns 409 when the version does not match.
- **Retry mechanisms**
- **Network status indicators**
- **Idempotency**
- **Secure local storage:** the SQLite store is encrypted at rest, its key is kept in SecureStore, and local data is wiped on logout.
- **Clear synchronization status**

### Never

- Allow offline approval of sensitive financial transactions.
- Cache sensitive payroll or financial data without an explicitly approved security policy.

---

## 22. TypeScript Coding Standards

- TypeScript strict mode is enabled.
- **Required:**
  - strong typing and explicit API contracts
  - typed component props, hooks, navigation parameters, and configuration
  - consistent naming (Appendix A)
  - explicit return types where they help
- **Avoid:**
  - `any` without justification
  - `@ts-ignore`
  - unsafe type assertions
  - duplicate type definitions
  - large inline objects
  - magic numbers
  - hardcoded business rules
- Use ESLint and Prettier, with automated formatting and type checking (`tsc --noEmit`) in CI.
- An `eslint-disable` must state its reason on the same line.

---

## 23. Python Coding Standards

- **Required:**
  - type hints
  - Pydantic validation
  - dependency injection (FastAPI `Depends`)
  - clear service boundaries
  - meaningful exception handling
  - structured logging that includes a request ID
  - consistent naming (Appendix A)
  - async operations where appropriate
  - correct database session management (one session per request or task; the service controls commit and rollback)
- **Tooling:** Ruff for linting and formatting, Pytest for tests, and a static type checker in CI.
- **Avoid:**
  - Never mix blocking I/O into async endpoints without proper handling.
  - Never use broad exception handlers that silently hide failures.

---

## 24. Automated Testing

Write tests continuously throughout development.

### Mobile

- component tests
- hook tests
- form validation tests
- navigation tests
- permission tests
- RTL tests
- end-to-end tests for critical workflows

### Backend

- unit tests and API tests
- database integration tests
- authentication and permission tests
- organization isolation tests
- business workflow tests and transaction tests
- financial integrity tests and inventory integrity tests

### Rules

- Use synthetic test data only. Never use real personal or business data.
- Backend integration tests run against **PostgreSQL**, not SQLite, so constraints, `Numeric`, and transaction behaviour match production.
- **Never claim a test passed unless it actually ran and passed.**
- **Never disable failing tests** to make a build look successful.
- Test locations:
  - feature-level tests in `features/<x>/tests/` and `modules/<x>/tests/`
  - cross-cutting and end-to-end tests in `mobile/tests/` and `backend/tests/`

---

## 25. Git and Development Workflow

### Practices

- Make small, meaningful changes with descriptive commit messages (Conventional Commits; see Appendix A).
- Keep unrelated changes in separate commits, and keep the repository clean.
- Never commit secrets or unnecessary generated files.
- Never delete existing working functionality without justification.
- Never force-push or run other destructive Git operations without authorization.

### CI Checks (GitHub Actions)

- screen and component line limits (§2)
- formatting
- linting
- type checking
- backend tests and frontend tests
- migration consistency
- security checks (dependency audit and secret scanning)
- application build validation

---

## 26. Documentation and Persistent Project Context

```text
CLAUDE.md
docs/
  ARCHITECTURE.md  PROJECT_CONTEXT.md  DEVELOPMENT_RULES.md  COMPONENT_LIBRARY.md
  DESIGN_SYSTEM.md  DATABASE_SCHEMA.md  API_CONVENTIONS.md  PERMISSIONS.md
  MODULE_REGISTRY.md  DEVELOPMENT_ROADMAP.md  IMPLEMENTATION_STATUS.md
  DECISIONS.md  TESTING.md  CHANGELOG.md
```

- A document is created when it first has real content. There are no empty placeholders. CLAUDE.md lists each document's status.
- **CLAUDE.md** contains:
  - project purpose and mandatory stack
  - file size limits
  - architecture rules and reusable component requirements
  - backend rules and security requirements
  - naming conventions
  - testing commands
  - development workflow
  - links to the detailed documents

  It stays focused; detailed domain rules go in the relevant document.
- **COMPONENT_LIBRARY.md** documents, for each existing component, its purpose, available props, usage examples, and related components. Check it before creating any component.
- **IMPLEMENTATION_STATUS.md** tracks:
  - completed, in-progress, and pending modules
  - completed features
  - known issues and test status
  - the current phase and the next recommended task

  **Update it after every implementation session.**
- **DECISIONS.md** records every technical decision and every authorized change to these rules.

---

## 27. Prohibited Development Practices

**Architecture and code**

- Create a screen over 150 lines.
- Build an entire module inside one large file.
- Duplicate existing reusable components or API communication logic.
- Put business logic directly in screens.
- Put complex business logic directly in FastAPI routers.
- Introduce unnecessary microservices.
- Install unnecessary dependencies.
- Rewrite existing working code without a valid reason.

**Hardcoding**

- Hardcode organization-specific data.
- Hardcode user roles in UI components.
- Hardcode colors or translations.

**Data and correctness**

- Skip database migrations.
- Use floating-point calculations for accounting.
- Disable security checks to simplify implementation.

**Honesty and completeness**

- Build fake functionality and describe it as complete.
- Use mock data as a permanent replacement for the backend.
- Create buttons that perform no action.
- Ignore loading, empty, and error states.
- Claim successful implementation without verification.
- Reduce test coverage to meet line limits.

---

## 28. Mandatory Workflow Before Implementing Any Feature

1. Read `CLAUDE.md`.
2. Read the relevant architecture and feature documentation.
3. Inspect the existing components, hooks, APIs, and services.
4. Identify what can be reused.
5. Identify the files to create or modify.
6. Plan the implementation.
7. Make the database changes, if any, through Alembic migrations.
8. Implement the backend logic and APIs.
9. Implement the frontend using reusable components.
10. Verify permissions and security.
11. Check screen file lengths.
12. Run the relevant tests.
13. Run linting and type checking.
14. Update the documentation: always IMPLEMENTATION_STATUS.md, plus COMPONENT_LIBRARY.md, DECISIONS.md, CHANGELOG.md, and others as relevant.
15. Report the completed functionality and the remaining issues (§29).

Do not ask unnecessary questions about minor technical decisions; make reasonable, documented decisions that fit the architecture. Request authorization for destructive operations, major architecture changes, production deployment, paid services, or consequential unresolved business rules.

---

## 29. Required Implementation Summary

Every development task ends with a report under these headings:

| Heading | Content |
|---|---|
| **Completed** | The functionality implemented |
| **Files Created** | Each new file and its responsibility |
| **Files Modified** | Each changed file and why it changed |
| **Reused Components** | Existing components and services that were reused |
| **New Reusable Components** | New shared functionality |
| **Screen Line Count** | The physical line count of every created or modified screen, with confirmation that none exceeds 150 |
| **Testing** | The tests run and their results, plus lint and type-check results. Only report checks that actually ran. |
| **Known Issues** | Incomplete functionality, failed checks, risks, and limitations |
| **Next Task** | The next logical development task |

---

## Appendix A — Naming Conventions

### TypeScript / React Native

| Item | Convention | Example |
|---|---|---|
| Components and screens (file and export) | PascalCase, named export | `AppButton.tsx`, `ProjectsScreen.tsx` |
| Expo Router route files | kebab-case static segments, camelCase dynamic params, default export | `app/(protected)/projects/[projectId].tsx` |
| Hooks | `use` + camelCase | `useProjectsScreen.ts` |
| Query and mutation hooks | `use<Thing>Query`, `use<Action><Thing>Mutation` | `useProjectsQuery`, `useCreateProjectMutation` |
| Query key factories | `<entity>Keys` | `projectKeys.list(filters)` |
| API services | `<feature>Api.ts` exporting `<feature>Api` | `projectsApi.ts` |
| Zustand stores | `<name>Store.ts` exporting `use<Name>Store` | `authStore.ts` → `useAuthStore` |
| Zod schemas and inferred types | `<name>Schema` (camelCase); type in PascalCase | `projectFormSchema` → `ProjectFormValues` |
| Feature folders | kebab-case | `features/purchase-orders/` |
| Types and interfaces | PascalCase, no `I` prefix | `Project`, `ApprovalStep` |
| True constants | SCREAMING_SNAKE_CASE | `MAX_UPLOAD_SIZE_MB` |
| Translation keys | `module.section.key`, camelCase segments | `projects.list.emptyTitle` |
| Permission identifiers | lowercase dotted `module[.resource].action` | `finance.invoices.approve` |

### Python / Database / API

| Item | Convention | Example |
|---|---|---|
| Modules, functions, variables | snake_case | `get_project()` |
| Classes | PascalCase | `ProjectService` |
| Pydantic schemas | `<Entity><Purpose>` | `ProjectCreate`, `ProjectUpdate`, `ProjectRead`, `ProjectListItem` |
| SQLAlchemy models | Singular PascalCase | `PurchaseOrder` |
| Tables | Plural snake_case | `purchase_orders` |
| Columns | snake_case; foreign keys `<entity>_id`; timestamps `*_at` | `organization_id`, `posted_at` |
| Constraints and indexes | `pk_<table>`, `fk_<table>_<column>_<ref>`, `uq_<table>_<cols>`, `ck_<table>_<name>`, `ix_<table>_<cols>` (set in SQLAlchemy `MetaData(naming_convention=…)`) | `ix_projects_organization_id` |
| REST paths | `/api/v1/<plural-kebab-resource>` | `/api/v1/purchase-orders/{purchase_order_id}` |
| JSON fields | snake_case, so OpenAPI-generated TS types match exactly | `project_code` |
| Money over the wire | Decimal string plus ISO 4217 code | `{"amount": "1250.50", "currency": "SAR"}` |
| Timestamps over the wire | ISO 8601 UTC | `2026-12-14T09:30:00Z` |

### Git

| Item | Convention | Example |
|---|---|---|
| Commits | Conventional Commits | `feat(projects): add project list endpoint` |
| Branches | `<type>/<scope>-<summary>` | `feature/projects-list-api`, `fix/auth-refresh-race` |
