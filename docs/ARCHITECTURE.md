# EMS ERP — System Architecture

> **Status:** **Approved.** The owner signed off Phase 0 on 2026-12-14. This document is binding; changes are recorded in [DECISIONS.md](DECISIONS.md).
> **Inputs:** [PRODUCT_REQUIREMENTS.md](PRODUCT_REQUIREMENTS.md) for the business needs, and [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md) for the engineering rules, which take precedence.
> **Related:** [MODULE_REGISTRY.md](MODULE_REGISTRY.md) · [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) · [PERMISSIONS.md](PERMISSIONS.md) · [BUSINESS_WORKFLOWS.md](BUSINESS_WORKFLOWS.md) · [ACCOUNTING_RULES.md](ACCOUNTING_RULES.md) · [API_CONVENTIONS.md](API_CONVENTIONS.md) · [SECURITY.md](SECURITY.md)

---

## 1. Architecture at a Glance

| Concern    | Choice                                                                                                                                                                                  |
| ---------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Client     | One React Native (Expo) app for Android and iOS, used by internal staff and, from Phase 9, external customers and suppliers. A web admin app is a **deferred** expansion (D-012). |
| Backend    | A FastAPI **modular monolith**: one deployable unit with strict module boundaries (D-011, Rule §10)                                                                              |
| Data       | PostgreSQL as the single source of truth, managed through SQLAlchemy 2.0 and Alembic                                                                                                    |
| Async work | Celery workers and Celery beat, with Redis as broker and cache                                                                                                                          |
| Real-time  | WebSockets with Redis pub/sub, used for notification and update pushes (D-033)                                                                                                          |
| Files      | S3-compatible object storage: MinIO in development and on-prem, any S3 service in the cloud                                                                                             |
| Tenancy    | **Single-tenant per deployment** for the EMS group. `organizations` are the group's companies and legal entities (D-013).                                                       |
| Deployment | Docker images orchestrated by Docker Compose. The same images run in the cloud or on-prem. Nginx is the reverse proxy in staging and production (D-028).                                |

## 2. System Context

```mermaid
flowchart LR
  subgraph People
    EMP["Employees and field engineers"]
    MGR["Managers and executives"]
    ADM["Administrators"]
    CUS["Customer users - Phase 9"]
    SUP["Supplier users - Phase 9"]
  end
  APP["EMS ERP mobile app - iOS and Android"]
  API["EMS ERP backend - FastAPI modular monolith"]
  EMP --> APP
  MGR --> APP
  ADM --> APP
  CUS --> APP
  SUP --> APP
  APP -->|HTTPS REST + WebSocket| API
  API --> SMTP["Email - SMTP"]
  API --> PUSH["Push gateway - APNs and FCM"]
  API --> STORE["Object storage - S3 or MinIO"]
  API -.->|optional, admin-authorized| AI["AI provider - cloud or local"]
  API -.->|adapter, no auto-transmission| ETA["Egyptian e-invoicing"]
  API -.->|adapters| CAL["Outlook / Google Workspace"]
  API -.->|adapter| BIO["Biometric attendance devices"]
  API -.->|read-only export| BI["BI tools"]
  GW["Industrial read-only gateway"] -.->|telemetry, alarms, events| API
```

Dashed lines are optional integrations, each switched on by a feature flag. The industrial gateway **pushes** read-only data into the ERP. The ERP never connects into operational technology (OT) networks and never sends control commands (D-032).

## 3. Containers and Deployment

```mermaid
flowchart TB
  MOB["Mobile app"] --> NGX["Nginx - TLS, staging and production only"]
  NGX --> API["api - FastAPI on Uvicorn"]
  API --> PG[("PostgreSQL")]
  API --> RD[("Redis")]
  API --> S3[("Object storage")]
  WRK["worker - Celery"] --> PG
  WRK --> RD
  WRK --> S3
  BEAT["scheduler - Celery beat"] --> RD
  WRK --> MAIL["SMTP"]
  WRK --> PUSHG["Push gateway"]
  API -.-> AV["ClamAV - optional"]
  WRK -.-> AIP["AI provider - optional"]
```

| Environment                   | Topology                                                                                                    | Notes                                                                                        |
| ----------------------------- | ----------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------- |
| Development                   | Docker Compose: postgres, redis, minio, mailpit (captures email), api, worker, beat                         | The mobile app runs on the iOS simulator through a local dev build (D-020)                   |
| Staging                       | The same images plus Nginx, with production-like configuration and synthetic data only                      | All release candidates are verified here                                                     |
| Production (cloud or on-prem) | The same images plus Nginx; managed or self-hosted PostgreSQL with automated encrypted backups; S3 or MinIO | Backups must have a **tested** restore procedure (Phase 11, [SECURITY.md](SECURITY.md)) |

Configuration comes only from environment variables. Each environment has its own secrets, and no secret is committed (Rule §16).

## 4. Repository Structure (D-014)

```text
ems-erp/                         # repository root (the owner renames the folder before Phase 1)
  CLAUDE.md
  README.md
  docker-compose.yml             # development stack
  .env.example                   # placeholders only
  .github/workflows/ci.yml       # Rule §25 checks
  contracts/                     # API contracts with the app: openapi.json, bootstrap.schema.json (D-074, D-079)
  mobile/                        # Expo app (Rule §5 layout)
    app/                         # Expo Router route files only
    src/{components,features,hooks,api,stores,config,constants,providers,
         theme,localization,types,utils,validation,storage,permissions}
    assets/  scripts/  tests/
  backend/
    app/
      main.py                    # app factory: loads modules through their register() hooks
      core/                      # config, database, security, permissions engine, exceptions, logging, middleware
      api/v1/router.py           # mounts each module's router
      modules/<module_id>/       # one folder per module id in MODULE_REGISTRY §4
      shared/                    # cross-module primitives: models, schemas, services, utilities, registries
      integrations/              # adapter implementations (SMTP, push, storage, AI, e-invoicing, …)
      workers/                   # Celery app, queues, beat schedule
      cli/                       # `python -m app.cli`: bootstrap super admin, permission sync, synthetic seed (D-075)
    migrations/                  # Alembic
    scripts/                     # dev-time tooling, e.g. generate_reference_data.py (D-055)
    tests/                       # cross-module and end-to-end API tests
    Dockerfile  pyproject.toml  uv.lock
  infrastructure/
    docker/                      # Dockerfiles and compose overrides for staging and production
    nginx/                       # reverse-proxy configuration (Phase 11)
    monitoring/                  # health checks and metrics configuration (Phase 11)
  scripts/                       # repository tooling, e.g. check-file-lengths.mjs
  docs/
```

A `web/` folder and `packages/` (shared types, API client, tokens, validation) are added only when the deferred web app is approved (D-012, D-014).

## 5. Mobile Architecture

The mobile app follows Rules §5–§9, §14–§15, and §17–§21. Here is how its main parts fit together.

| Concern         | Implementation                                                                                                                                                                                                                                                                                                                     |
| --------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Startup         | Providers wrap the app in this order: `QueryClientProvider → I18nProvider → ThemeProvider → ToastProvider → AuthProvider` (D-080, D-081). The theme takes the organization's branding from the bootstrap. The providers also report the device's network to TanStack Query (`useNetworkStatus`). Auth restores the session from SecureStore, then calls `GET /me/bootstrap`. Without a network, or when the API takes longer than 5 seconds, it opens with the bootstrap it kept, and the first request that gets through renews the session (D-105).                                                                                                                                      |
| Session         | Zustand `useAuthStore` holds the access token in memory only, the status, and the active organization; the user comes from the bootstrap query. The refresh token stays in SecureStore (D-005, D-080). Every end of a session wipes the device (D-105).                                                                                                                                                                             |
| Server data     | TanStack Query with a query-key factory per feature. Mutations invalidate the matching keys.                                                                                                                                                                                                                                       |
| API             | `src/api/client.ts` holds the Axios instance and its interceptors: auth header, `Accept-Language`, `X-Organization-ID`, `X-Request-ID`, a refresh that runs once even when several requests fail together, and `ApiError` normalization. Types are generated from OpenAPI (`contracts/openapi.json`) into `src/api/generated/` (D-079).                   |
| Navigation      | Expo Router uses the groups `(auth)` and `(protected)/(tabs)`. The emails' links (`/reset-password`, `/verify-email`) sit outside both, so they open signed in or not (D-082). The tabs (D-027) and the module grid render from `src/config/modules.ts`, filtered using the bootstrap payload (MODULE_REGISTRY §1). Routes are named in `src/config/routes.ts` (D-080).                                                                                                                    |
| Permissions     | `usePermissions`, `hasPermission`, `CanAccess`, `PermissionGuard`, `ProtectedRoute`. They read the effective permissions from the bootstrap payload.                                                                                                                                                                     |
| Dynamic UI      | `DynamicForm` renders versioned form definitions from the backend, which may use allowlisted field types only. The dashboard renders allowlisted widget types.                                                                                                                                                                   |
| Theme and i18n  | `src/theme` tokens and `createStyles`. i18next resources live under `src/localization/locales/{ar,en}/<module>.json`. Switching direction triggers a confirmed reload (D-008).                                                                                                                                               |
| Offline         | `src/offline` (D-105). Only approved workflows work offline (Rule §21). `expo-sqlite` with SQLCipher holds two things: the answers of queries marked `KEPT_OFFLINE`, for 7 days, and the queue of changes. Its key is in SecureStore. `sendOrKeep` sends a change or keeps it; each has an `Idempotency-Key` and its own lane, and is sent again when the network is back. On `409 version_conflict` the user chooses on `/sync`. |
| Live updates    | One WebSocket while the app is in the foreground, online, and signed in (`src/api/live.ts`, `useLiveUpdates`). A message only refetches lists (D-096). |
| Files           | `expo-document-picker` and `expo-image-picker` choose them, `expo-file-system` sends them to storage on a signed URL and downloads the one that is opened, and the system's viewer shows it (D-096). |
| Push            | Not built in the app: it waits for a gateway (Q-018). Planned: `expo-notifications`. The device token is registered with the `notifications` module. Push payloads carry only a generic title and a deep link, never confidential content. The choice of gateway is the owner's.                                                                                                      |
| Device features | Camera and barcode scanning through `expo-camera` (Phases 5 and 6), location through `expo-location` (attendance, only when the flag is on), biometrics through `expo-local-authentication` (local unlock only).                                                                                                             |

## 6. Backend Architecture

### 6.1 Request Lifecycle

```mermaid
sequenceDiagram
  participant C as Mobile client
  participant M as Middleware
  participant R as Router
  participant P as Permission dependency
  participant S as Service
  participant Repo as Repository
  participant DB as PostgreSQL
  C->>M: HTTPS request
  M->>M: request id, structured log, rate limit, locale
  M->>R: authenticated principal + organization context
  R->>P: require_permission("projects.update")
  P-->>R: allowed, with data scope
  R->>S: call with validated schema + principal
  S->>Repo: scoped query - organization filter taken from the principal
  Repo->>DB: SQL with bound parameters
  S->>S: business rules, state transition, audit + outbox in the same transaction
  S-->>R: domain result
  R-->>C: response schema - field masking applied
```

### 6.2 Layers (Rule §11)

| Layer            | File(s)                                              | Rules                                                                                                                                                    |
| ---------------- | ---------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Router           | `router.py`                                        | Thin. Validates through Pydantic, declares `require_permission`, calls the service, returns the response schema.                                       |
| Service          | `service.py` (split into `services/` when large) | Holds the business rules, state machines, calculations, and cross-module calls through public interfaces. **Owns the transaction** (unit of work). |
| Repository       | `repository.py`                                    | Holds queries, filters, sorting, and keyset pagination. Takes an `OrgScope` built from the principal. **Never commits.**                         |
| Schemas          | `schemas.py`                                       | `XCreate`, `XUpdate`, `XRead`, `XListItem`. Masks fields by permission.                                                                          |
| Models           | `models.py` (a `models/` package when large)      | SQLAlchemy models with constraints and indexes. No HTTP logic.                                                                                           |
| Policies         | `permissions.py`                                   | Declares the module's permissions and its record-level policy functions                                                                                  |
| Public interface | `interface.py`                                     | **The only thing other modules may import:** service functions and DTOs                                                                            |
| Registration     | `module.py`                                        | `register(registry)`, described in §6.3                                                                                                               |

### 6.3 Module Registration (Extension Registries)

Lower layers must never import higher ones. To make that possible, the kernel in `app/shared/registries.py` provides typed registries. At startup, each module adds its own extensions to them.

| Registry                | A module registers…                                                                                              | Consumed by          |
| ----------------------- | ----------------------------------------------------------------------------------------------------------------- | -------------------- |
| `permissions`         | its permission identifiers and descriptions (synced to the DB)                                                    | `access`           |
| `routers`             | its API router                                                                                                    | `api/v1/router.py` |
| `events`              | its event types with their payload models, and handlers for other modules' types (D-087)                          | outbox dispatcher    |
| `numbering`           | its numbered document types, each with a default number format, whether it is gapless, and whether each series counts on its own (D-088, D-095) | `settings` (sequences) |
| `approvals`           | its approvable entity types, each with the hook that hears every outcome and the facts conditions may test, and its approver resolvers, such as `projects.project_manager` (D-089) | `approvals`        |
| `usage_checks`        | checks that a lower module's record is still in use, under targets such as `organizations.department` (registered by `employees`, D-058) | the owning module, before it deactivates a record |
| `authenticator`       | the function that turns a bearer token into a principal (registered by `auth`, D-063) | every protected route |
| `session_revoker`     | the function that ends a user's sessions (registered by `auth`, D-063) | `users`: suspension and password change |
| `permission_resolver` | the function that turns role assignments into a grant (registered by `access`) | `require_permission` |
| `placement_provider` | the user's employee placement: branch, department path, team, reports (registered by `employees`, D-072) | the `access` resolver (data scopes), `users` narrow reads |
| `project_reach` | the projects somebody manages or is a member of (registered by `projects`, D-135) | the `access` resolver (the `project` scope) |
| `membership_queries` | who belongs to which organization: current employees and live role assignments (added by `employees` and `access`, D-072) | `users` (`MembershipsDependency`) |
| `dashboard_widgets`   | widget types and their data providers                                                                             | `dashboard`        |
| `search`              | its searchable record types (`SearchSource`): the app route, the statement its own list runs for the caller, and how a record shows (D-094) | `search`           |
| `report_definitions`  | report types, their parameters, and the permissions required                                                      | `reporting`        |
| `ai_tools`            | read-only, permission-aware query tools                                                                           | `ai_assistant`     |
| `postings`            | the kinds of posting it makes, under their names in ACCOUNTING_RULES §5: the journal type each goes to, and the dimensions it needs (D-095) | `finance`          |
| `notifications`       | its notification types: the event, who hears of it, the app route, and the default channels; `notifications` sets the sink that records them (D-091) | outbox dispatcher, `notifications` |
| `files`               | what uploads are for, each purpose with its allowed file types, and who may read the files of its records (D-092) | the upload service, `/files` downloads |
| `document_links`      | its record types that library documents can belong to, each with who sees a record and who may change it (D-125) | `documents`: a record's documents |
| `token_verifier`      | the function that checks an access token that arrives in a message (registered by `auth`, D-091) | the WebSocket |
| `organization_setups` | what a new organization starts with, in the transaction that creates it, such as the sales pipeline (D-122) | `organizations`: creation, also by the command-line tools |
| `scheduled_jobs`      | its beat jobs: a name, an interval, and the async work, which beat runs through the one task `jobs.run` (D-089) | `workers`          |

Registries hold **code** that the module registered. Configuration stored in the database can only *select* entries that already exist in a registry. It never adds new behaviour (Rule §4).

### 6.4 Cross-Module Communication

1. **Synchronous calls** go through the target module's `interface.py`, and only in the allowed dependency direction (§7). `tests/core/test_module_boundaries.py` fails on any other import between modules (D-061).
2. **Asynchronous reactions** use the **transactional outbox** (D-087). A service calls `emit()`, which adds an `outbox_events` row to the same transaction as its change. The worker then dispatches the event to the registered handlers, delivering it at least once, and every handler is idempotent. Examples: notifications and asset creation from goods receipts.
   - Event types are named `<module>.<aggregate>.<verb>`. Each has a Pydantic payload model that carries ids and minimal facts, never restricted data.
   - The dispatcher takes one due event at a time with `FOR UPDATE SKIP LOCKED`, so several workers can run side by side. It runs all of the event's handlers in one savepoint and marks the event dispatched in the same commit.
   - Handlers never commit. If one fails, none of the handlers' changes are kept. The event is retried with exponential backoff (30 s, doubling, at most an hour) and left `failed` after the last attempt.
   - There is no ordering guarantee between events.
3. **Dependency inversion** through registries (§6.3), for example approvals resolving a project manager without importing `projects`.
4. **No shared mutable tables across modules.** Each table belongs to exactly one module. Foreign keys may only point toward a module's dependencies.

### 6.5 Transactions, Idempotency, and Concurrency

- Each request runs in one database transaction, opened and committed by the service. A POST with an `Idempotency-Key` is the exception: its middleware opens the transaction, the service's commit releases a savepoint, and the middleware commits once the response is stored. The request's emails wait for that commit (D-087). Celery tasks open their own session for each unit of work.
- The operations named in Rule §13 are atomic: financial posting, inventory movements, payroll, payments, approval transitions, and contract changes.
- **Idempotency** (D-030):
  - The `Idempotency-Key` header is accepted on any POST, and required where API_CONVENTIONS §9 says so. Routes whose request or response carries credentials never store or replay a response (`x-idempotency: unsupported`).
  - A key is claimed after authorization. The stored response is written in the same transaction as the request's changes, in `idempotency_keys`, and kept 24 hours. Concurrent requests with the same key are separated by an advisory lock on the key (D-087).
  - Postings are protected by a unique `(source_type, source_id, posting_kind)` key.
- **Optimistic locking:** every mutable business record has a `version` column. A stale update fails with `409 version_conflict`.
- **Pessimistic locks** (`SELECT … FOR UPDATE`) are used only where serialization is required: stock quants, document sequences, and period locks. A document number is taken by an upsert that keeps its counter row locked until the document's transaction ends, so a rollback gives the number back (D-088).
- **Advisory locks** (`shared/services/locks.py`, D-060) serialize rules that span rows no single row lock covers, per organization: the reporting line (`employees.reporting_lines`) and the use of records that may be deactivated (`shared.usage`, D-058). An idempotency key takes one too, without waiting (D-087).
- **Status changes** go through a `StateMachine` declared next to the status enum (D-034, D-087). It raises `409 invalid_state_transition` for an action the current status does not allow.

### 6.6 Shared Infrastructure Catalogue (Rule §12)

| Capability                                                     | Location                                                          | Phase |
| -------------------------------------------------------------- | ----------------------------------------------------------------- | ----- |
| Keyset pagination, filtering, sorting, search params           | `shared/services/query.py`                                      | 1     |
| Error envelope and error codes                                 | `core/exceptions.py`                                            | 1     |
| Authentication and the principal                               | `modules/auth`, `core/security.py`                            | 1     |
| Authorization engine (permissions, data scopes, field masking) | `core/permissions.py`, `modules/access`                       | 1     |
| Organization isolation (`OrgScope`)                          | `shared/services/scope.py`                                      | 1     |
| Shared record rules (scope, lookups, names, references, status) | `shared/services/records.py` (D-061)                           | 1     |
| Lists an organization keeps (code, names, status), and queries for one kind of record | `shared/services/catalogs.py`, `shared/repositories/records.py` (D-100) | 3 (built) |
| Usage checks across modules                                    | `shared/services/usage.py`, `registries.usage_checks` (D-058)   | 1     |
| Advisory locks for rules that span records                     | `shared/services/locks.py` (D-060)                              | 1     |
| Audit logging, hash chains, security events                    | `shared/services/audit/` (writer, D-073), `modules/audit` (reader) | 1     |
| Feature flags, module enablement, account security policy     | `shared/services/configuration.py`, `shared/services/account_policy.py` (kernel), `modules/settings` (storage, cache, API; D-074) | 1     |
| Idempotency keys                                               | `core/idempotency.py`, `core/idempotency_middleware.py`, `shared/services/idempotency.py` (D-087) | 2 (built) |
| Search sources and normalized text                             | `shared/services/search.py`, `search_column` in `shared/models/columns.py`, `normalized` and `containing` in `shared/services/query/` (D-094) | 2 (built) |
| Transactional outbox and domain events                         | `shared/services/outbox.py`, `shared/services/outbox_dispatcher.py`, `workers/` (D-087) | 2 (built) |
| Document numbering                                             | `shared/services/numbering.py` (types), `modules/settings` (formats, counters, `interface.allocate_number`) (D-088) | 2 (built) |
| Status transitions (state machines declared in code)           | `shared/services/state_machine.py` (D-087)                      | 2 (built) |
| Approval workflows                                             | `shared/services/approvables.py` (types), `approvers.py` (resolvers), `modules/approvals` (engine, API, `interface`; request types, forms, and generic requests) (D-089, D-090) | 2 (built) |
| Notifications (in-app, email; push without a gateway)         | `shared/services/notification_types.py` (types), `app_links.py` (routes), `modules/notifications` (recording, API, delivery) (D-091) | 2 (built) |
| Live updates (WebSocket)                                       | `shared/services/live.py` (messages after the commit, Redis), `modules/notifications` (the socket) (D-091) | 2 (built) |
| Files (presigned URLs, inspection, scanning, download history)  | `shared/services/files/` (D-092), `integrations/object_storage.py`, `integrations/clamav.py`, `modules/documents` (the `/files` API) | 2 (built) |
| Importing records from a CSV file (sheet, cells, problems, the check; parties with their contacts) | `shared/services/imports/`, `shared/schemas/imports.py` (D-112, D-132, D-174) | 4 (built) |
| Working days, hours, and holidays                              | `modules/calendar/interface.py` (`work_schedule`, D-093)          | 2 (built) |
| Background jobs and scheduling                                 | `workers/` (Celery and beat, D-087), `shared/services/jobs.py` (module jobs, D-089) | 2 (built) |
| Accounting posting interface                                   | `modules/finance/interface.py`, `shared/services/postings.py` (kinds) (D-095) | 2 (built) |
| Trees (materialized paths)                                     | `shared/services/tree.py`: departments, cost centers, accounts (D-095) | 2 (built) |

## 7. Module Dependency Graph

Dependencies point **downward only**, from higher layers to lower ones. Cycles are forbidden. Once there are enough modules to make it worthwhile, an import-linter contract will enforce this in CI; that dependency will be justified in DECISIONS when it is added.

```mermaid
flowchart TB
  subgraph L5["L5 Insight - read-only consumers"]
    dashboard; reporting; ai_assistant; portals
  end
  subgraph L4b["L4b Operations"]
    maintenance; assets; qhse; restaurant
  end
  subgraph L4a["L4a Business domains"]
    projects; contracts; tenders; sales; crm
    procurement; inventory
    payroll; timesheets; attendance; leave
    recruitment; performance; employee_services
  end
  subgraph L3["L3 Financial core"]
    finance
  end
  subgraph L2["L2 Shared business services"]
    approvals; notifications; documents; search; calendar; communication
  end
  subgraph L1["L1 Platform foundation"]
    auth; users; access; organizations; employees; audit; settings; integrations
  end
  subgraph L0["L0 Kernel"]
    core; shared
  end
  L5 --> L4b --> L4a --> L3 --> L2 --> L1 --> L0
```

### Allowed Direct Dependencies (Beyond the Lower Layers)

| Module                                         | May depend on                                                                                | Must NOT depend on                                                                                                                                                 |
| ---------------------------------------------- | -------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `finance`                                    | organizations (cost centers), settings (currencies, sequences), approvals, documents         | Any L4 module. Sources call `finance.interface.post(...)` and keep their own `analytic_account_id`.                                                            |
| `employees` (L1) | organizations, users, access, settings | Every L2+ module. Photos and papers are files of the record, through the kernel's file service (D-092, D-101); they are uploaded and opened through `documents`' routes. HR approvals hook in through kernel registries. |
| `attendance`, `leave`                      | employees, calendar, approvals                                                               | payroll                                                                                                                                                            |
| `timesheets`                                 | employees, organizations (cost centers), settings (sequences), approvals; `projects` (task validation, from Phase 5 on) | payroll                                                                                                                                                            |
| `payroll`                                    | employees, attendance, leave, timesheets, finance, approvals                                 | —                                                                                                                                                                 |
| `crm`                                        | organizations, users, settings (numbers), finance (a customer is a partner of the ledger), documents (a record's documents, D-125) | sales, projects                                                                                                                                                    |
| `sales` (quotations, BOQ)                    | crm (through its interface: the customer, contact, and opportunity a quotation names, D-126, and whom its PDF is for), users, settings (numbers, currencies, the brand colour and logo), organizations (the letterhead of its PDF, D-127), approvals; inventory (through its interface: the product a line may name, D-174); documents | contracts, projects                                                                                                                                                |
| `tenders`                                    | crm, sales, documents (each through its interface: the issuer, the quotation offered, the document links, D-129), users, settings (numbers, currencies) | contracts                                                                                                                                                          |
| `contracts`                                  | crm, sales, tenders (each through its interface: the agreed revision, the awarded tender, D-130), approvals, documents, users, settings (numbers, currencies) | projects                                                                                                                                                           |
| `projects`                                   | contracts, crm, employees, timesheets, procurement, inventory, finance, approvals, documents | maintenance                                                                                                                                                        |
| `procurement`                                | inventory (through its interface: the products that prices and requests name, units, and warehouses, D-166, D-167, the stock that receipts bring in and returns take out, D-170, and the costs that are added to it later, D-171), finance (a supplier's partner, and a day's exchange rates for comparing quotations and for what a delivery and its freight and customs cost, D-168, D-170, D-171), organizations, settings (numbers), documents (of suppliers, requests, quotations, orders, receipts, and invoices), approvals (purchase requests, D-167, and purchase orders, D-169, with who had a part in an order's approval, D-171) | projects, maintenance. Requests originate from them through `source_type`/`source_id`, and budget checks run through the budget provider that a type of record is registered with (`registry.purchase_sources`, D-167). |
| `inventory`                                  | organizations, settings (numbers), documents (a product's documents, D-161), finance (from Phase 7 on, when stock is posted) | projects, maintenance, procurement, sales. Reservations and issues reference the source document.                                                                                      |
| `maintenance`                                | crm, contracts, employees, inventory, procurement, finance, approvals, documents             | —                                                                                                                                                                 |
| `assets`                                     | employees, finance, procurement (events)                                                     | —                                                                                                                                                                 |
| `qhse`                                       | employees, projects, maintenance, documents                                                  | —                                                                                                                                                                 |
| `restaurant`                                 | employees; `finance` only when `restaurant.finance_integration` is on                    | Every other business module                                                                                                                                        |
| `portals`                                    | read-only interfaces of crm, sales, contracts, projects, finance, maintenance, procurement   | Any write path that skips the owning module's service                                                                                                              |
| `dashboard`, `reporting`, `ai_assistant` | read-only interfaces and registries of every module                                          | Any write path (the AI assistant can only *propose* actions; see §13)                                                                                           |

**Reporting lines live in the HR module (`employees`), at layer L1 (D-036).**

- The employee record holds each person's branch, department, team, position, direct manager, and whether they head a department or lead a team. **HR maintains it directly.**
- `employees` sits in L1 and its basic record ships in Phase 1. Approvals (L2, Phase 2) can therefore import `employees.interface` to resolve `direct_manager`, `manager_level(n)`, and `department_head`.
- Inside L1 the order is `users → organizations → access → employees`. `access` needs placement data for the `team` and `department` scopes, so `employees` registers a **placement provider** in the kernel registry (§6.3). This avoids an `access ↔ employees` import cycle.
- `settings` comes last in L1: it reads `users`, `organizations`, and `access` through their interfaces for the bootstrap. Lower modules reach its flags and security policies only through the kernel registry (the configuration reader and `SecurityPolicies`), never by importing it (D-074).
- `app/cli` sits above every module, like the app factory: the command-line tools call the modules' services directly, and no module imports them (D-075, checked by `tests/core/test_module_boundaries.py`).
- The HR profile is added to the same module in Phase 3: contracts, restricted personal details, emergency contacts, and onboarding (P3-01, D-100), then bank accounts, qualifications, certificates, experience, skills, files, reminders, and everyone's own profile (P3-02, D-101).

See [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) §3.

## 8. Organization Model and Isolation (D-013)

```text
Deployment (the EMS group)
└── organizations              companies and legal entities: base currency, fiscal settings, branding
    ├── branches               offices and sites of its own
    ├── business_locations     where people work: an office of a branch, or a client's site
    ├── departments (tree)     may be limited to one branch
    │   └── teams
    ├── job_positions
    ├── cost_centers
    └── employees (HR module)  each person's branch, department, team, position, direct manager,
                               head/lead flags; maintained by HR; may exist without a login account
users ─┬─ employees            (internal staff with a login)
       └─ party_contacts       (external customer and supplier users, Phase 9)
```

**Active organization**

- The client sends `X-Organization-ID`.
- The backend checks that the principal has an active employee record or a role assignment in that organization. If not, it returns `403 permission_denied`. A missing header returns `400 organization_context_required` ([API_CONVENTIONS.md](API_CONVENTIONS.md) §8).

**Isolation**

- Repositories receive an `OrgScope` taken from the principal, never from the request body or query.
- Every tenant-scoped query filters on `organization_id`, plus `branch_id` or `department_id` according to the user's data scope (PERMISSIONS §3).
- Group-level roles with `all` scope, such as the CEO or an auditor, can run consolidated queries across organizations. These queries are audited.
- **Tests:** every module ships organization-isolation tests (Rule §24). PostgreSQL row-level security, an extra layer of defence, is looked at again before the portals (D-098).

## 9. Identity and Access Summary

- **Authentication:** Argon2id passwords; a JWT access token of about 15 minutes; rotating refresh tokens with family revocation; sessions; TOTP MFA with recovery codes; login history; suspension; Redis rate limits; per-organization password policies; login by email or employee ID (D-025). Details: [SECURITY.md](SECURITY.md).
- **Authorization:**

  - permissions use the form `module[.resource].action`
  - roles are editable bundles of permissions
  - `role_assignments` carry a scope: organization, branch, department, or project
  - data scopes are own, team, department, branch, organization, or all
  - field-level permissions mask sensitive fields
  - separation-of-duties rules apply (D-019)

  Details: [PERMISSIONS.md](PERMISSIONS.md).
- **Bootstrap:** `GET /api/v1/me/bootstrap` returns everything the app needs to build its navigation.
  - *As built (P1-14, D-074):* it lives in `settings` and returns the profile, the organizations the user can act in, the active one (`X-Organization-ID`, else the first by code), its permissions with their data scopes, its modules, the flags, and the branding. The permissions come from `access`'s `effective_access`, which applies the resolver's rules to every permission at once; a test keeps the two equal. The shape is the contract `contracts/bootstrap.schema.json`.
- **As built in P1-09 (D-063):**
  - `users` owns accounts, passwords, and the lockout state.
  - `auth` owns sessions, refresh tokens, the login history, and the authenticator, which reads the session and account on every request.
  - `auth` reaches `users` and `employees` (sign-in by employee code) only through their interfaces.
  - `users` ends sessions through the kernel's `session_revoker`, so it never imports `auth`.
  - Records name their authors through `AuthoredMixin`, stamped at flush from the signed-in user (D-066).

## 10. Approval Workflow Engine (D-021)

One engine serves every request type in requirements §20.

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> submitted: submit
  submitted --> in_review: first step activated
  in_review --> in_review: step approved, next step
  in_review --> approved: final step approved
  in_review --> rejected: reject
  in_review --> returned: return for revision or request changes
  returned --> submitted: resubmit - same workflow version
  draft --> cancelled: cancel
  submitted --> cancelled: cancel by requester
  in_review --> cancelled: cancel by requester, if the definition allows it
  approved --> [*]
  rejected --> [*]
  cancelled --> [*]
```

| Element              | Design                                                                                                                                                                                                                                                                                                    |
| -------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Definition           | `workflow_definitions` (one per request type and organization) → `workflow_versions` (immutable once published) → `workflow_steps`                                                                                                                                                                |
| Step                 | Has an order and an optional parallel group (`all`/`any` of the group must approve). Its condition is a declarative predicate over allowlisted fields, such as `amount >= 50000 EGP` or `department in [...]`, never code. It names a resolver and has an SLA in hours.                           |
| Resolvers            | `direct_manager`, `manager_level(n)`, `department_head`, `role_in_scope(role, scope)`, `specific_user`, plus resolvers registered by modules, such as `project_manager` and `warehouse_manager`                                                                                             |
| Instance             | A `workflow_instances` row is pinned to `workflow_version_id` and linked to `(entity_type, entity_id)`. Each approver gets a `workflow_tasks` row. Every action is recorded in `workflow_actions`.                                                                                              |
| Actions              | approve, reject, request changes, return for revision, cancel, delegate, comment                                                                                                                                                                                                                          |
| Separation of duties | The requester can never approve their own request. Whoever *prepared* a financial document can never *authorize* it. These rules are checked in the service and tested.                                                                                                                               |
| Delegation           | `approval_delegations` covers a date range and an optional request-type filter. The delegate acts *on behalf of* the delegator, and both names are recorded.                                                                                                                                          |
| Escalation           | A beat job finds tasks past their SLA, then notifies or reassigns them according to the step's escalation rule.                                                                                                                                                                                           |
| Entity hook          | The owning module's registered `approvable_handlers` apply the business effect inside the same transaction as the final approval, for example taking leave off its balance or releasing a purchase order.                                                                                                |
| Inbox                | `GET /api/v1/approval-tasks?status=pending` lists the open tasks assigned to the user or delegated to them, across all request types. This feeds the Requests tab. Decisions are made only through `POST /api/v1/approval-tasks/{id}/actions/{action}` ([API_CONVENTIONS.md](API_CONVENTIONS.md) §2). |

**As built (P2-03, D-089):**

- The instance's statuses are `in_review`, `approved`, `rejected`, `returned`, and `cancelled`. `draft` and `submitted` belong to the record, in its own module. An instance starts in review, or is approved at once when no step applies.
- A parallel group is the steps that share an order: a **stage**. Each applicable step gets one task per eligible approver, and one approval settles the step. An `all` stage needs every step; an `any` stage its first approval.
- A condition that can't be decided, because a fact is missing or the amount is in another currency, applies the step.
- A step that finds no eligible approver gets an unassigned task, which a workflow administrator assigns.
- The owning module calls `approvals.interface.submit`, `resubmit`, and `cancel` in its own transaction, and its registered hook hears every outcome in the same one.
- Every transition locks the instance, then its tasks. Submissions are serialized per record.

**As built (P2-04, D-090):**

- A **request type** names the workflow that routes it and, for a generic request, the form it collects. The workflow must route the same entity type. The catalog offers the active types whose workflow, and form if any, is active and published.
- A **form** is a definition with immutable published versions, like a workflow. A version's schema is sections of fields of 15 allowlisted types. `visible_when` and `required_when` are declarative conditions over earlier fields, never code; one that can't be decided neither shows nor requires a field.
- The server checks every value against the version: a draft may be partial, a submission must be complete. Hidden values are dropped, floats are refused, and people and departments must be active in the organization. The amount field supplies the `amount` and `currency_code` facts that steps test.
- A **generic request** (`generic_requests`) keeps the form version it was drafted under and is numbered `REQ-{YYYY}-00001` at its first submission. It is its requester's alone. Approvals routes it through its own hook; the `request_type` fact lets one workflow route several types, and a delegation may be limited to one request type.
- On mobile, `DynamicForm` renders a version with the shared `Form*` controls and checks it with the same rules (COMPONENT_LIBRARY).
- A request type may be for one department and those under it, and a workflow for generic requests may be published without steps, when whoever publishes it says so (P3-12, D-111). An approved request whose type is a service becomes an order of `employee_services`, through the outbox.
- Typed module requests (leave, expenses, and so on) register their request types when their modules arrive. What an employee asks for shares one service, `EmployeeRequestService`: numbering, submitting, sending again, withdrawing, and who may read it (attendance corrections, overtime, leave, and timesheets so far, D-107, D-109).

Workflow configuration screens are in the mobile Administration area (SCREEN_INVENTORY). Simple configurable request types store their dynamic-form values as JSONB, validated against the versioned form definition (D-026). Business-critical requests (leave, expense, purchase, payment, and so on) use typed tables.

## 11. Financial Core (Summary)

The ledger design is in [ACCOUNTING_RULES.md](ACCOUNTING_RULES.md).

**Ledger**

- A double-entry ledger: `journal_entries` and `journal_lines` hold amounts in `Numeric(19,4)` and exchange rates in `Numeric(18,8)`.
- Every line stores both the transaction currency and the base currency.

**Posting**

- `finance.interface.post(session, organization_id, source, kind, …)` is the **only** way for another module to post an entry. Entries made by hand go through the same service (D-095).
- It checks the balance, the period lock, the accounts, and the dimensions.
- It is idempotent on `(source_type, source_id, posting_kind)`.
- Triggers check the balance and the period again, whoever writes to the tables.

**Corrections**

- Posted entries are immutable, by triggers too, and are corrected only by reversing entries.

**Analytic dimensions**

- `cost_center_id`, owned by `organizations`.
- `analytic_account_id`, owned by `finance`. Projects, contracts, and work orders each get an analytic account through the finance interface.

## 12. Inventory Ledger (Summary, D-023)

- `stock_moves` is the immutable movement ledger. Every receipt, issue, transfer, adjustment, or return is a `stock_operations` row with its moves. PostgreSQL refuses to change or delete either (D-162).
- `stock_quants` holds the current quantity for each `(product, location, lot/serial)`, updated in the same transaction under `FOR UPDATE`. Every operation first locks the `product_costs` rows of its products, in one order, so moves of one product run one after the other. Only `inventory/services/ledger.py` writes any of them. A check constraint enforces `quantity >= 0` unless an audited negative-stock exception exists, which requires `inventory.negative_stock_exceptions`.
- `stock_reservations` holds stock against a source document (a project or a maintenance work order), or a note. Available quantity is on hand less what is reserved or damaged. Modules above `inventory` register the records that stock can be kept for in `registry.stock_sources` (D-163).
- Adjustments, also those that a count makes, and exceptions to negative stock are asked for by one person and approved by another. An approved adjustment is an operation of the ledger like any other (D-163).
- Valuation is the weighted average per product and organization (`product_costs`, Q-002, D-162). It posts through `finance.interface` from Phase 7 on, once accounting has approved it.
- Serialized equipment carries `serial_numbers` with their history: procurement → stock → installation (`installed_equipment` in maintenance) → warranty → service → replacement.

## 13. AI Assistant Architecture (D-031, Phase 10)

```mermaid
flowchart LR
  U["User question"] --> ORCH["ai_assistant orchestrator"]
  ORCH --> PROV["Provider adapter: local or cloud, cloud disabled by default"]
  ORCH --> TOOLS["Registered ai_tools - read-only, permission-aware"]
  TOOLS --> IFACE["Module interfaces with the user's principal"]
  ORCH --> RAG["Document retrieval over documents the user may read"]
  ORCH --> AUD["Audit every tool call"]
  ORCH --> ANS["Answer with record references"]
  ORCH -.->|proposal only| ACT["Proposed action: the user confirms it through the normal API"]
```

- **Access:** no raw SQL and no unrestricted database access. Every tool runs **with the user's own principal and permissions**.
- **Untrusted content:** text taken from documents is treated as data, never as instructions (prompt-injection mitigations are in SECURITY.md).
- **External providers:** sending data to one requires `ai.external_providers` plus an administrator's authorization.
- **No autonomous actions:** the assistant never executes payments, approvals, or record changes. At most it prepares a draft that the user submits themselves.
- **Uncertainty:** forecasts appear only when enough history exists, and their uncertainty is labelled.
- **Graceful degradation:** with the AI switched off, the ERP is fully functional.
- **Vector search:** if semantic search is adopted, the PostgreSQL `pgvector` extension is proposed. That decision is made in Phase 10.

## 14. Integration Architecture (D-032)

| Pattern                                     | Use                                                                                                                                                                                          |
| ------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Outbound adapter (`integrations/<name>/`) | SMTP, push, object storage, calendars, AI providers, e-invoicing, BI exports. Each sits behind a typed interface and is switched on by a flag or configuration.                              |
| Inbound webhook                             | Signed requests (HMAC), replay protection, an idempotency key, and an allowlisted payload schema                                                                                             |
| Read-only industrial gateway                | Telemetry, equipment status, maintenance events, and alarms. The gateway pushes into the ERP. The ERP never has a network path to PLCs or control systems and never issues control commands. |
| E-invoicing (Egypt)                         | A validated adapter. **No live transmission** until it is configured, tested, and approved by an authorized person. No claim of regulatory certification is made.                      |

## 15. Notifications and Real-Time (D-033)

- **Fan-out:** a domain event writes to the outbox. The notifications handler resolves the recipients and their preferences, de-duplicates on `(event_id, type, recipient)`, and writes the in-app notification with its pending email and push deliveries. A job on the worker sends those, and Redis carries the live WebSocket updates.
- **Localization:** each notification is rendered on the server: in the app, in the language of the request; by email and push, in the recipient's language. Previews never contain confidential content.
- **WebSocket use:** WebSockets only push changes, such as a new notification or an updated count. The client then refreshes the data through REST.

**As built (P2-05, D-091):**

```text
approve() ─► emit() ─► outbox_events ─► dispatcher ─► describe() ─► notifications + deliveries ─► commit
                                                                          │                        │
                                              notifications.deliver (1 min) ◄┘       Redis ─► /ws ─► app refetches
                                                 email ─► SMTP
                                                 push  ─► suppressed until a gateway is chosen (Q-018)
```

- A module declares its types on the registry and never imports `notifications`. With the module missing or off, nothing is recorded and the event still counts as handled.
- Live messages wait on the session and go out after the commit, so the app never refetches before the data is there. They are dropped when a handler fails.
- Each API process forwards a user's Redis channel to that user's open sockets, so any number of processes can run side by side.

## 16. Background Jobs and Schedules

| Queue             | Jobs                                                                         |
| ----------------- | ---------------------------------------------------------------------------- |
| `default`       | Outbox dispatch and scheduled jobs                                           |
| `notifications` | Push and email delivery, reminders, escalations                              |
| `reports`       | Large reports and exports (PDF, Excel, CSV), scheduled report delivery       |
| `finance`       | Depreciation runs, payroll calculation, exchange-rate imports (later phases) |
| `integrations`  | Adapter calls with retry and back-off                                        |

Beat schedules include approval escalation, document-expiry reminders, leave accrual, preventive-maintenance scheduling, hash-chain verification of the audit log, idempotency-key cleanup, and backup verification hooks.

**As built (P2-01, D-087):**

- Celery runs with Redis as the broker. Tasks keep no results, because what they change is in PostgreSQL.
- Only the `default` queue exists so far. Each of the other queues is added with its first task.
- Each task runs the same async services as the API, in its own event loop with its own engine.

| Beat entry | Task | Schedule |
|---|---|---|
| `outbox-dispatch` | `outbox.dispatch`: up to `OUTBOX_BATCH_SIZE` due events. While batches come back full, it starts another run at once. | every `OUTBOX_POLL_SECONDS` (5 s); a poll left waiting longer is dropped |
| `outbox-delete-dispatched` | `outbox.delete_dispatched`: dispatched events older than `OUTBOX_RETENTION_DAYS` (7) | daily |
| `idempotency-delete-expired` | `idempotency.delete_expired` | hourly |
| `approvals.escalate_overdue` | `jobs.run`: overdue approval tasks escalate once, by their step's rule (D-089) | every 15 minutes; a run left waiting longer is dropped |
| `notifications.deliver` | `jobs.run`: up to 100 due email and push deliveries, one transaction each (D-091) | every minute; a run left waiting longer is dropped |
| `notifications.delete_read` | `jobs.run`: notifications read more than a year ago (D-091) | daily |
| `documents.scan_files` | `jobs.run`: up to 100 files waiting for the malware scan (D-092) | every minute; a run left waiting longer is dropped |
| `documents.delete_files` | `jobs.run`: files their records gave up, and uploads no record took within a day (D-092) | daily |
| `documents.apply_retention` | `jobs.run`: retention policies that are due (D-092) | daily |
| `documents.remind_of_expiry` | `jobs.run`: reminders before a document expires (D-092) | daily |
| `calendar.remind_of_events` | `jobs.run`: reminders before an event starts, once per start (D-093) | every minute; a run left waiting longer is dropped |
| `audit.verify_chains` | `jobs.run`: recomputes every audit chain; a break is a critical security event (D-098) | daily |

A module adds a beat entry by registering a `ScheduledJob` (`registry.scheduled_jobs`). Beat runs every one through the generic task `jobs.run`, named after the job, so modules never import the workers. A job must be safe to run twice or side by side.

Run the worker with `uv run celery -A app.workers.celery_app worker --queues default`, and beat with `uv run celery -A app.workers.celery_app beat`. Their container services come with the API's Dockerfile (Phase 11).

## 17. Search, Reporting, Documents, and Localization

| Area                | Design                                                                                                                                                                                                                                                 |
| ------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Global search       | `GET /search` runs one query per registered source (`registry.search`), each built on the statement of that module's own list, and ranks the matches by trigram similarity (`pg_trgm`). Nothing is copied into an index table (D-094). |
| Reporting           | Reports declared in code through `report_definitions`, each with KPI definitions documented next to it. Heavy reports run on the `reports` queue. Exports to PDF, Excel, and CSV. Results are always filtered by the user's permissions.           |
| PDF                 | HTML templates rendered on the server with **WeasyPrint**, which shapes Arabic with HarfBuzz and Pango (D-042, verified and adopted in P4-06, D-127). `app/shared/services/pdf/`: the shared frame (brand colour, logo, letterhead, page numbers, draft watermark), the app's bundled fonts, escaped and strict Jinja2 templates, and a fetcher that loads only the bundled fonts and `data:` images. A module keeps its templates in `templates/` and its labels in `pdfs.<module>.*`. Documents are bilingual and branded per organization. |
| Documents           | Versioned files in a private bucket, with metadata in PostgreSQL. Uploads and downloads use presigned URLs (D-092). A file belongs to at most one record, whose module decides who may read it. A library document can also belong to other modules' records (`document_links`, D-125): whoever sees the record reads its internal ones there.                                                                       |
| Server localization | Message catalogs for emails, notifications, and PDFs in AR and EN. Errors return stable codes. Timestamps are stored in UTC and rendered in the recipient's timezone.                                                                                  |

## 18. Observability

- **Logs and tracing:** structured JSON logs with `request_id`, `user_id`, and `organization_id`, and never sensitive values (SECURITY.md). The worker logs the same way. An outbox event keeps the id of the request that emitted it, and the dispatcher logs it as `origin_request_id`. A task the API enqueues directly will carry the request ID in its message headers; no such task exists yet.
- **Health and metrics:** `/health/live` and `/health/ready` check the DB, Redis, and storage. A metrics endpoint and an error-tracking choice (self-hosted, no paid service without approval) are decided in Phase 11.
- **Security events:** these are logged and also written as audit events (SECURITY.md).

## 19. Quality Gates

CI (Rule §25) runs:

- formatting, linting, and type checks
- backend tests against PostgreSQL and mobile tests
- the file-length check (D-003)
- the Alembic single-head and empty-database upgrade check
- `pip-audit` and `npm audit`
- secret scanning
- an Expo build check (iOS locally until Android tooling is available, D-020)

## 20. Decisions Index

Every architectural decision referenced here is recorded in [DECISIONS.md](DECISIONS.md), from D-011 onward.
