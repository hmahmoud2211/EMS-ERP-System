# Decision Log

This file records technical decisions, interpretations of the rules, and owner-authorized changes to [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md).

- Entries are append-only. To change a decision, add a new entry that supersedes the old one.
- Entry format: **ID · date · status** (Accepted / Proposed / Superseded), followed by the decision and the reason for it.

---

## Accepted

### D-001 · 2026-12-14 · Accepted — Engineering rules baseline

**Decision:** CLAUDE.md and DEVELOPMENT_RULES.md are adopted as the permanent engineering rules.

- They take precedence over conflicting technical recommendations in later requirements unless the owner explicitly authorizes a change.
- Django, DRF, or any other backend framework is replaced by FastAPI.
- A separate web admin app is a future optional expansion.

**Why:** The owner established these rules before handing over the business requirements.

### D-002 · 2026-12-14 · Accepted — Shared component catalogue is built on demand

**Decision:** The component list in Rule §3 describes what the library is expected to contain, not a set of components to build up front. Each component is created when the first real feature needs it and is documented in COMPONENT_LIBRARY.md at that time.

**Why:** Rule §3 also says "Do not create abstractions without a meaningful purpose", and the original brief said not to create unnecessary boilerplate. Building all ~80 components ahead of time would produce untested, speculative APIs.

### D-003 · 2026-12-14 · Accepted — Definition of "screen file" and CI scope

**Decision:**

- A screen file is any of:
  - a `.tsx` file under `mobile/src/features/*/screens/`
  - a route file under `mobile/app/`
  - any file whose main export is a `*Screen` component
- CI **fails** the build when a screen file or a reusable UI component exceeds 150 lines.
- CI **warns** when a file exceeds one of the "preferably" limits.

**Why:** A CI check needs an exact glob. "Maximum" limits are treated as hard limits, and "preferably" limits as soft ones.

### D-004 · 2026-12-14 · Accepted — API wire format

**Decision:**

- JSON fields are snake_case, so FastAPI's defaults and the OpenAPI-generated TypeScript types match exactly without a mapping layer.
- Money is sent as a decimal string plus an ISO 4217 currency code.
- Timestamps are ISO 8601 UTC.

**Why:**

- One naming style end to end avoids alias bugs.
- Sending decimal strings keeps JavaScript floats out of money values, which Rule §13 requires.

### D-005 · 2026-12-14 · Accepted — Token storage

**Decision:**

- **Access token:** held in memory only, in a non-persisted Zustand store.
- **Refresh token:** kept in Expo SecureStore.
- **Server side:** refresh tokens are stored hashed, rotated on every use, and revocable. Reusing an already-rotated token revokes the whole token family.

**Why:** These follow Rules §8 and §16 on secure token storage, refresh rotation, and revocation.

### D-006 · 2026-12-14 · Accepted — Documentation is created when it has content

**Decision:** The 14 documents listed in Rule §26 are created when each first has real content. CLAUDE.md tracks the status of each one.

**Why:** Empty placeholder files add noise and go stale.

### D-007 · 2026-12-14 · Accepted — Raw design values only in theme tokens

**Decision:**

- Hex colors, font sizes, spacing values, and radii are allowed only inside the token definitions in `mobile/src/theme/`.
- ESLint (`react-native/no-color-literals`, `no-inline-styles`) enforces this everywhere else.

**Why:** Rule §17 says never to hardcode these values, but they have to be defined somewhere. This sets the single allowed place.

### D-008 · 2026-12-14 · Accepted — Switching layout direction requires an app reload

**Decision:**

- Switching language updates text immediately.
- A switch that changes layout direction (Arabic ↔ English) triggers a reload that the user confirms first.

**Why:** In React Native, layout direction (`I18nManager`) only takes effect after a restart. The decision reconciles Rule §18's "dynamic language switching" with full RTL support.

### D-009 · 2026-12-14 · Accepted — Backend integration tests run on PostgreSQL

**Decision:** Backend integration tests run against PostgreSQL (in Docker), never against SQLite.

**Why:** Numeric precision, constraints, locking, and transaction behaviour must match production. Rules §13 and §24 require financial and inventory integrity tests that depend on this.

### D-010 · 2026-12-14 · Accepted — Naming conventions

**Decision:** The naming conventions in DEVELOPMENT_RULES Appendix A apply throughout the project.

**Why:** CLAUDE.md must define the project's naming conventions (Rule §26).

---

## Phase 0 Decisions (2026-12-14)

**Status legend**

- **Accepted:** settled by the rules, or decided explicitly by the owner.
- **Proposed:** an architecture decision that becomes Accepted when the owner signs off Phase 0.
- **The owner signed off Phase 0 on 2026-12-14.** D-016 to D-041 are now Accepted. D-042 stays Proposed until its Phase 4 verification.

### D-011 · 2026-12-14 · Accepted — FastAPI replaces Django/DRF

**Decision:** Requirements §4 recommends Django and DRF. The backend is built as a FastAPI modular monolith instead.

**Why:** Rule §0 and D-001.

### D-012 · 2026-12-14 · Accepted — Web administration platform deferred

**Decision:**

- The React/Vite web app is a future optional expansion.
- All administration in Phases 1–10 is done in the mobile Administration area.
- APIs stay client-agnostic, so the web app can be added later without changing them.

**Why:** Rule §0.

**Related:** SCREEN_INVENTORY §6 lists the screens that are constrained on mobile (R-003, Q-017).

### D-013 · 2026-12-14 · Accepted (owner) — Single-tenant deployment

**Decision:**

- One deployment serves the EMS group.
- `organizations` are the group's companies and legal entities.
- There is no SaaS tenant layer.

**Why:** The owner decided this in the Phase 0 planning questions.

### D-014 · 2026-12-14 · Accepted — Repository structure

**Decision:**

- The repository root holds `mobile/`, `backend/`, `infrastructure/`, `docs/`, and `scripts/`.
- There are no `apps/` or `packages/` folders until a second client exists.

**Why:** Rules §5 and §10 lay out this structure. Requirements §5 allows a justified adaptation.

### D-015 · 2026-12-14 · Accepted — Documentation names

**Decision:** Where the requirements and the rules name the same document differently, the rules' name is kept:

| Requirements name | Kept as |
|---|---|
| DATABASE_ERD | DATABASE_SCHEMA |
| ROLE_PERMISSIONS | PERMISSIONS |
| UI_DESIGN_SYSTEM | DESIGN_SYSTEM |
| PROJECT_OVERVIEW | PROJECT_CONTEXT |

**Added documents:**

- PRODUCT_REQUIREMENTS
- BUSINESS_WORKFLOWS
- ACCOUNTING_RULES
- SECURITY
- SCREEN_INVENTORY
- MODULE_REGISTRY
- DEPLOYMENT (Phase 11)

**Why:** The rules take precedence for technical and process matters (Rule §0). Each document is still created only when it has content (D-006).

### D-016 · 2026-12-14 · Accepted (Phase 0 sign-off) — Module list

**Decision:** The project has 38 modules, as listed in MODULE_REGISTRY §4.

**Refinements compared with the plan:**

- `access` is a separate module for RBAC.
- `settings` handles feature flags, module enablement, and sequences.
- `search` and `dashboard` are separate modules.
- `restaurant` is its own module, so it can stay isolated.

**Why:** These refinements keep each module to one responsibility.

### D-017 · 2026-12-14 · Accepted (Phase 0 sign-off) — Primary keys

**Decision:** Primary keys are UUIDv7, generated by the application.

**Why:** Python 3.14 provides `uuid.uuid7()`. Time-ordered IDs keep B-tree indexes more compact than random UUIDv4.

### D-018 · 2026-12-14 · Accepted (Phase 0 sign-off) — Bilingual master data

**Decision:** Names entered by users are stored in explicit `*_en` and `*_ar` columns.

**Why:** These are relational, indexable, and searchable, and they avoid JSON blobs (requirements §33).

### D-019 · 2026-12-14 · Accepted (Phase 0 sign-off) — RBAC model

**Decision:** Access control works as follows (PERMISSIONS §1–§3):

- Permissions are identified as `module[.resource].action`.
- Roles are editable bundles of permissions.
- Role assignments are scoped to an organization, branch, department, or project.
- Data scopes are own, team, project, department, branch, organization, or all.
- Field-level access is controlled by sensitive permissions.
- Nine separation-of-duties rules apply (PERMISSIONS §8).

**Why:** This meets requirements §7 and Rule §16.

### D-020 · 2026-12-14 · Accepted (owner) — Mobile verification platform

**Decision:**

- Verification uses the iOS simulator with free local development builds.
- Android is verified once Android Studio is installed, before the first release candidate.
- EAS is not used.

**Why:** The owner decided this in the Phase 0 planning questions.

### D-021 · 2026-12-14 · Accepted (Phase 0 sign-off) — Approval engine

**Decision:** One approval engine serves the whole system (ARCHITECTURE §10):

- workflow definitions are versioned, and each request is pinned to the version it used
- each step uses an approver resolver, and steps can run in parallel groups
- step conditions are declarative predicates, never code
- entities hook in through code-registered handlers
- delegation and escalation are supported

**Why:** Requirements §20, and Rule §12, which forbids a separate approval engine in each module.

### D-022 · 2026-12-14 · Accepted (Phase 0 sign-off) — Accounting ledger

**Decision:** The ledger works as follows (ACCOUNTING_RULES):

- Double entry. Amounts are `numeric(19,4)` and exchange rates `numeric(18,8)`.
- A single idempotent `PostingService`.
- Posted entries are immutable and corrected by reversal.
- Periods can be locked.
- Commitments are **not** posted to the general ledger.
- Dimensions are cost center, analytic account, and finance partner.

**Why:** Requirements §16 and Rule §13.

### D-023 · 2026-12-14 · Accepted (Phase 0 sign-off) — Inventory ledger

**Decision:**

- An immutable `stock_moves` ledger is the source of truth.
- `stock_quants` are updated under row locks.
- A `CHECK (quantity >= 0)` constraint blocks negative stock. Exceptions are audited.
- Stock can be reserved against a source document.

**Why:** Requirements §15.

### D-024 · 2026-12-14 · Accepted (Phase 0 sign-off) — Audit tamper evidence

**Decision:**

- A trigger makes the audit table append-only.
- The application role has only `INSERT` and `SELECT` on it.
- **Each organization has its own** SHA-256 hash chain, verified nightly.
- Payloads are redacted.

**Why:** Requirements §32.

### D-025 · 2026-12-14 · Accepted (Phase 0 sign-off) — Authentication design

**Decision:** Authentication is designed as in SECURITY §3:

- **Passwords:** Argon2id.
- **Access token:** a 15-minute JWT that carries no permissions.
- **Refresh token:** opaque, rotated, valid 30 days. Reuse revokes the session, with a 30-second grace window.
- **Sessions:** a 90-day absolute limit and a 30-day idle limit.
- **MFA:** TOTP plus recovery codes.
- **Step-up:** re-authentication within the last 5 minutes for sensitive actions.
- **Lockout:** progressive delays, never a permanent lock.
- **Login:** by email or employee ID.
- **Biometrics:** unlock locally only.

**Why:** Requirements §7 and Rule §16.

### D-026 · 2026-12-14 · Accepted (Phase 0 sign-off) — JSONB only for configurable forms

**Decision:**

- Simple configurable request types store their dynamic-form values as JSONB, validated against the versioned form schema.
- Business-critical requests use typed tables.

**Why:** Rule §14 calls for dynamic forms. Requirements §33 rules out JSON for relational business records.

### D-027 · 2026-12-14 · Accepted (Phase 0 sign-off) — Five mobile tabs

**Decision:**

- The app has five tabs: Home, Work, Requests, Notifications, More.
- The tabs are driven by the module registry.
- A tab whose module is not built yet is hidden by its feature flag. There are no placeholder screens.

**Why:** Requirements §28 and Rule §27.

### D-028 · 2026-12-14 · Accepted (Phase 0 sign-off) — Nginx in staging and production

**Decision:** Nginx is the reverse proxy and terminates TLS in staging and production. It is not used in development.

**Why:** Requirements §4. It is open source and needs no paid service.

### D-029 · 2026-12-14 · Accepted (Phase 0 sign-off) — Document numbering

**Decision:**

- Each organization has a sequence per document type and fiscal year.
- Numbers are allocated `FOR UPDATE`.
- Numbering is gapless wherever it is legally required.

**Why:** Requirements §6 asks for configurable numbering.

### D-030 · 2026-12-14 · Accepted (Phase 0 sign-off) — Concurrency control

**Decision:**

- **Optimistic locking:** a `version` field sent in the request body. A mismatch returns `409 version_conflict`.
- **Idempotency:** an `Idempotency-Key` scoped to user, method, and route, kept for 24 hours.

**Why:** Requirements §38, rule 17, and Rule §21 (offline sync).

### D-031 · 2026-12-14 · Accepted (Phase 0 sign-off) — AI assistant boundaries

**Decision:**

- Tools are read-only and permission-aware. There is no raw SQL.
- External providers are disabled by default and need an administrator's authorization.
- The assistant takes no autonomous actions, and its answers cite the records they use.
- The ERP works fully with the AI disabled.

**Why:** Requirements §25.

### D-032 · 2026-12-14 · Accepted (Phase 0 sign-off) — Industrial integration boundaries

**Decision:**

- A read-only gateway pushes data into the ERP.
- There is no inbound path to operational technology networks.
- The ERP never sends control commands.

**Why:** Requirements §27.

### D-033 · 2026-12-14 · Accepted (Phase 0 sign-off) — Real-time updates

**Decision:**

- WebSockets with Redis pub/sub are used only to signal a change. The data itself is fetched through REST.
- A WebSocket connection authenticates with its first message, never with a token in the URL.

**Why:** Rule §1, which allows WebSockets where they are required.

### D-034 · 2026-12-14 · Accepted (Phase 0 sign-off) — Configuration storage

**Decision:**

- There is no generic key-value settings store. Settings live in typed tables owned by the module that uses them.
- Core statuses are defined in code as state machines.
- Administrators may configure labels and colours, plus stages or sub-statuses that map onto a core status (for example, CRM pipeline stages).

**Why:** Rule §4 makes statuses configurable. Configuration must never break state-machine integrity.

### D-035 · 2026-12-14 · Accepted (Phase 0 sign-off) — Module boundaries

**Decision:** Module boundaries are enforced as follows (ARCHITECTURE §6.3–§7):

- **Public interface:** a module may import another module only through its `interface.py`.
- **Asynchronous reactions:** a transactional outbox, with idempotent handlers.
- **Extension registries:** typed registries populated by each module's `register()`, used for dependency inversion.
- **Direction:** dependencies only point to lower layers.
- **Enforcement:** an import-linter contract once there are enough modules.

**Why:** This keeps the modular monolith maintainable for a small team (requirements §38, rule 23).

### D-036 · 2026-12-14 · Accepted (owner) — The HR module owns reporting lines

**Decision:**

- The `employees` (HR) module owns each person's employee record: employee code, names in Arabic and English, login-account link, branch, department, team, position, **direct manager**, and department-head and team-lead flags. **HR maintains it directly.**
- The basic employee record ships in **Phase 1**. The full HR profile (contracts, qualifications, restricted personal details, bank accounts) follows in Phase 3.
- `employees` sits in layer L1, so approvals (L2) can import it to route to a direct manager or department head from Phase 2.
- `access` gets placement data for the `team` and `department` scopes through a placement provider that `employees` registers in the kernel registry. This avoids an import cycle.
- This replaces the earlier proposal to keep reporting lines in an `organization_members` table owned by `organizations`.

**Why:** The owner wants HR to own reporting lines directly. Moving the basic record into Phase 1 keeps manager-based approval routing available from Phase 2.

### D-037 · 2026-12-14 · Accepted (Phase 0 sign-off) — Counterpart records owned by finance

**Decision:** `analytic_accounts` and `finance_partners` belong to finance. Projects, contracts, work orders, customers, suppliers, and employees create them through the finance interface.

**Why:** Finance stays at layer L3, with no foreign keys pointing up into business modules.

### D-038 · 2026-12-14 · Accepted — Phase 1 tooling and libraries

**Decision:**

- **Backend:** uv with a lockfile, mypy, Ruff, psycopg 3 (async in the API, sync in Celery), pydantic-settings, argon2-cffi, PyJWT, pyotp, redis, uvicorn, and httpx (tests only).
- **Mobile:** i18next, react-i18next, expo-localization, jest-expo with React Native Testing Library, openapi-typescript, and expo-local-authentication.

**Why:** These were proposed at scaffolding in D-001–D-010. Each covers a stack requirement with the smallest maintained dependency. Exact versions are pinned during Phase 1.

### D-039 · 2026-12-14 · Accepted (Phase 0 sign-off) — API conventions

**Decision:** API_CONVENTIONS.md is adopted:

- state changes only through `POST …/actions/{action}`
- shared approval-task endpoints
- the active organization set with `X-Organization-ID`
- `404` outside the caller's scope, `403` for a forbidden action on a visible record
- allowlisted filters and sorting
- cursor pagination (default 25, maximum 100)
- the error envelope and error codes
- `426 client_upgrade_required` for app versions that are too old

**Why:** Rules §9 and §12.

### D-040 · 2026-12-14 · Accepted (Phase 0 sign-off) — Security parameters

**Decision:** SECURITY.md is adopted, covering data classification, token lifetimes, lockout policy, step-up actions, default MFA roles, the file-upload pipeline, logging redaction, and mobile protections.

**Why:** Rule §16 and requirements §31.

### D-041 · 2026-12-14 · Accepted (Phase 0 sign-off) — Design-system choices

**Decision:** DESIGN_SYSTEM.md is adopted:

- **Fonts:** IBM Plex Sans and IBM Plex Sans Arabic (SIL OFL), through `@expo-google-fonts`. These dependencies are justified in Phase 1.
- **Icons:** MaterialCommunityIcons, through `AppIcon`, which mirrors directional icons in RTL.
- **Styles:** `createStyles` returns a `useStyles()` hook.
- **Numbers and dates:** formatted with an explicit digit style (`-u-nu-latn` / `-u-nu-arab`) and the Gregorian calendar.
- **Statuses:** six status tones.
- **Branding:** brand overrides are limited to primary and secondary colours plus the logo, and fall back when the contrast check fails.
- **Breakpoints:** phone below 600, tablet 600–899, large tablet 900 and above.
- **New shared components:** `AppToast` and `OfflineBanner`.

**Why:** Rules §17 and §18.

### D-042 · 2026-12-14 · Proposed — PDF engine

**Decision:** WeasyPrint is proposed for server-side bilingual PDFs. It is verified in Phase 4 for correct Arabic text shaping before it is adopted (R-006).

**Why:** Requirements §12 and §29 call for bilingual and Arabic PDFs.

### D-043 · 2026-12-14 · Accepted (owner) — Phase 1 question defaults

**Decision:** The owner accepted the proposed default for every question that blocks Phase 1 (PROJECT_CONTEXT §6):

| Question | Accepted default |
|---|---|
| Q-009 MFA roles | MFA is required for super_admin, ceo, general_manager, hr_manager, hr_officer, finance_manager, accountant, it_admin, auditor, and any custom role holding a payroll or payment permission |
| Q-010 Arabic digits | A per-user setting, defaulting to Western digits (0–9) |
| Q-011 Employee codes | Unique across the whole deployment and entered by HR. Imports are covered by Q-013. |
| Q-012 Brand assets | The DESIGN_SYSTEM placeholder palette and fonts until EMS supplies brand assets. These can be changed later in Branding settings. |
| Q-014 Go-live entities | One organization, EMS Egypt: EGP, Africa/Cairo, January–December fiscal year |
| Q-027 Tablets and charts | Phone first, with layouts that still work on tablets. Charts are not mirrored in RTL. |

**Why:** The owner chose the defaults on 2026-12-14. Assumptions A-001, A-002 and A-010 are now confirmed.

## Phase 1 Decisions (2026-12-14)

### D-044 · 2026-12-14 · Accepted — Development infrastructure versions

**Decision:** `docker-compose.yml` (Compose project name `ems-erp`) runs these pinned images:

| Service | Image | Host ports |
|---|---|---|
| PostgreSQL | `postgres:18.7-alpine` | 5433 |
| Redis | `redis:8.12.2-alpine`, password-protected, append-only file | 6379 |
| Object storage | `cgr.dev/chainguard/minio:latest-dev`, pinned by digest | 9010 (API), 9011 (console) |
| Mail | `axllent/mailpit:v1.35.1` | 1025 (SMTP), 8025 (UI) |

- Every port is bound to `127.0.0.1`. Every service has a healthcheck. Required variables fail fast when they are missing.
- Host ports avoid 5432 and 9000, which a local PostgreSQL or other tools often hold. All ports can be changed in `.env`.
- The GitHub Actions backend job uses the same PostgreSQL and Redis images.

**Why:**

- PostgreSQL 18 is the newest major line with a full history of minor releases. 19.0 is the first release of its line. An upgrade is considered at a phase gate (R-010).
- The MinIO community edition is archived upstream and its Docker Hub image has been removed. The Chainguard build is used **for development only**. The S3-compatible server for staging and production is chosen before the documents module (P2-06). See R-019.

### D-045 · 2026-12-14 · Accepted — Two database roles

**Decision:**

- **`ems_owner`** owns the schema and runs migrations (`DATABASE_MIGRATION_URL`).
- **`ems_app`** is the API's login (`DATABASE_URL`). It is not a superuser, cannot create databases or roles, and cannot run DDL. The first migration grants it `SELECT`, `INSERT`, `UPDATE` and `DELETE` on tables, and `USAGE` and `SELECT` on sequences, through `ALTER DEFAULT PRIVILEGES`.
- A table that needs tighter rights revokes them in its own migration. For example, `audit_events` keeps only `INSERT` and `SELECT` (SECURITY §13).
- The tests connect as `ems_app`, so a missing grant fails a test instead of production.

**Why:** Least privilege at the database (SECURITY §4). A bug or injection in the API cannot change the schema or bypass append-only tables.

### D-046 · 2026-12-14 · Accepted — Backend test harness

**Decision:**

- **pytest-asyncio** runs the async tests on one event loop per session. It is an extra development dependency (Apache-2.0, maintained by the pytest-dev organization).
- **Test database:** each test session recreates `<database>_test`, migrates it with Alembic, and drops it at the end. The harness refuses production settings and any database name without the `_test` suffix.
- **Isolation:** each test runs inside a transaction that is always rolled back. A commit in the code under test becomes a savepoint (`join_transaction_mode="create_savepoint"`).
- **Fixture tables** use their own SQLAlchemy metadata (`tests/support/models.py`), so Alembic never sees them.
- **Factories** are plain generic classes. No factory library is added.
- **Warnings fail the run** (`filterwarnings = error`).
- **pip-audit** (Apache-2.0, maintained by PyPA) audits the locked dependencies (SECURITY §18). It is an extra development dependency.

**Why:** D-009 requires PostgreSQL for tests. Rolled-back transactions keep tests independent and fast. Treating warnings as errors surfaces deprecations before an upgrade breaks something.

### D-047 · 2026-12-14 · Accepted — CI runs the same scripts as local development

**Decision:**

- `scripts/ci/repository-checks.sh` and `scripts/ci/backend-checks.sh` hold every check. The GitHub Actions workflow only prepares the environment and calls them, so a green local run means a green CI run.
- Supply-chain controls:
  - Actions are pinned by commit SHA.
  - gitleaks and actionlint run from container images pinned by version and digest.
  - The workflow token is read-only (`permissions: contents: read`).
- **gitleaks** (MIT) scans the whole git history. `.gitleaks.toml` extends the default rules. Each allowlist entry must be narrow and give its reason. The first entry covers the example `Idempotency-Key` UUIDs in API_CONVENTIONS.
- **mypy** (strict) also checks the tests and the migrations.
- The mobile job is added with P1-16.

**Why:** Rule §25 and SECURITY §18. There is no GitHub repository yet, so CI must be fully runnable locally.

### D-048 · 2026-12-14 · Accepted — Backend runtime and library versions

**Decision:** Python 3.14, FastAPI 0.168, SQLAlchemy 2.1 (async, with the 2.0-style API), Alembic 1.20, Pydantic 2.14, pydantic-settings 2.16, psycopg 3.3, redis-py 8.2, and uvicorn 0.57. Exact pins are in `backend/pyproject.toml` and `uv.lock`.

**Why:** These are the current stable, mutually compatible releases. SQLAlchemy 2.1 is the current release of the 2.x API that Rule §1 refers to as "SQLAlchemy 2.0".

### D-049 · 2026-12-14 · Accepted — API contract details settled while building the core

**Decision:**

- **Error codes:**
  - New generic code `method_not_allowed` (405). The `Allow` header is kept.
  - New field code `unknown_field`, for a body field that the request schema does not define. Request schemas reject unknown fields.
  - Validation errors are classified by where they occur:

    | Problem | Response |
    |---|---|
    | Body JSON that cannot be parsed | `400 malformed_request` |
    | Body fields | `422 validation_error` |
    | Query parameters | `400 invalid_query_parameter` |
    | Path or header parameters | `400 malformed_request` |

  - Error messages never echo the submitted value. Only safe constraint parameters are returned, such as lengths, bounds, and digit counts.
- **OpenAPI:**
  - Swagger UI is served at `/api/v1/docs` and the schema at `/api/v1/openapi.json`, outside production only.
  - Each route's `operationId` is its route name.
- **Access log:** each entry records the `operation` (the operationId) instead of the route template. FastAPI 0.168 includes routers lazily, and the full path template is not available through a public API. The operationId identifies the endpoint just as well, and no path or query values are logged.
- **Cache-Control:** `no-store` is set on every `/api/` response, not only authenticated ones.
- **Keyset pagination:**
  - `NULL` values sort last in both directions.
  - The `id` tiebreaker follows the direction of the last sort term.
  - The cursor's fingerprint is the first 16 hex characters of a SHA-256 over the filters, sort, and search.
  - Cursors are not signed. A cursor only carries values that the caller has already received, and every page re-applies the caller's scope.
  - `eq` and `ne` filters accept at most 50 values each.

**Why:** These details were left open in API_CONVENTIONS and had to be fixed to implement the error envelope, logging, and pagination (P1-05, P1-07).

### D-050 · 2026-12-14 · Accepted — Migration file names

**Decision:** Alembic files are named `YYYY_MM_DD_HHMM-<revision>_<slug>.py` (UTC). The template is typed, and Ruff formats every generated file. CI fails if there is more than one head, or if `alembic check` finds models that the migrations do not cover.

**Why:** Date-prefixed names keep files in creation order. The head and drift checks catch a missing or conflicting migration before review.

---

## Open — Technical (decide when first needed; no owner input needed)

| Topic | Proposal | When |
|---|---|---|
| Mobile end-to-end tests | Maestro (must work with Expo development builds) | Phase 1 gate |
| Offline SQLite encryption | `expo-sqlite` with SQLCipher enabled (needs development builds) | Phase 3 (first offline feature) |
| Charts | An SVG-based library that works with Expo, justified as an extra dependency | Phase 2 / 10 |
| Bottom sheet, date/time picker, document/image picker, list virtualization | Prefer Expo or built-in options (`FlatList`) before adding third-party libraries | When first needed |
| Database-level tenant isolation (PostgreSQL RLS) | Evaluate as defence in depth. The application-level filter is mandatory either way. | Phase 2 |
| Import boundary enforcement | `import-linter` contract | When the module count makes it worthwhile |
| Semantic search for the AI assistant | The `pgvector` extension | Phase 10 |
| Metrics and error tracking | A self-hosted option (Q-028) | Phase 11 |

## Open — Needs Owner Input

All business and policy questions are tracked in **[PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) §6 (Q-001 to Q-034)**.

Earlier items that are now resolved:

| Earlier question | Resolution |
|---|---|
| Folder name with a space | The owner renames it to `ems-erp` before Phase 1 |
| EAS or local builds | Local builds, no EAS (D-020) |
| Arabic digit style | Moved to Q-010 |
