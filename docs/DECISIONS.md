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
- **The owner signed off Phase 0 on 2026-12-14.** D-016 to D-041 are now Accepted. D-042 stayed Proposed until its Phase 4 verification, and was accepted with D-127.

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

**As built:** D-089 (P2-03). Parallel groups are the steps that share an order.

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

**As built:** D-091 (P2-05).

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
- Amended by D-087 (P2-01): Celery tasks run the same async services and driver as the API, so there is no synchronous database code.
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

### D-042 · 2026-12-14 · Accepted (verified 2026-12-18, D-127) — PDF engine

**Decision:** WeasyPrint is proposed for server-side bilingual PDFs. It is verified in Phase 4 for correct Arabic text shaping before it is adopted (R-006). It was verified in P4-06 and adopted (D-127).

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
- The MinIO community edition is archived upstream and its Docker Hub image has been removed. The Chainguard build is used **for development only**. The S3-compatible server for staging and production is a deployment choice: the documents module uses only the S3 API (D-092). See R-019.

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
- **gitleaks** (MIT) scans the whole git history. `.gitleaks.toml` extends the default rules. Each allowlist entry must be narrow and give its reason. The first entry covers the example `Idempotency-Key` UUIDs in API_CONVENTIONS. The check fails when no commit was read (P2-10): gitleaks says "no leaks found" then too.
- **mypy** (strict) also checks the tests and the migrations.
- The mobile job is added with P1-16. *Done: `scripts/ci/mobile-checks.sh` (D-076).*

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

### D-051 · 2026-12-14 · Accepted — The authorization contract, and fail-closed defaults

**Decision:** The kernel defines how a request is authorized, before `auth` (P1-09) and `access` (P1-12) exist.

- **Who is calling:** an *authenticator* turns a request into a `Principal` (the user id). `auth` registers the real one in P1-09. With none registered, every protected route answers `401 authentication_required`.
- **What they may do:** a *permission resolver* returns the caller's `Grant` (permission and data scope) in the active organization. `access` registers the real one in P1-12. With none registered, every permission check answers `403 permission_denied`.
- **Access rules:** every route under `/api/v1` declares exactly one rule:
  - `require_permission("<id>")`, which gives the route an `AccessContext`: principal, active organization, and grant
  - `require_authenticated`
  - `public_access`
- **Startup checks:** the app refuses to start if a route has no rule, more than one, or a permission that no module registered, or if a module router nests another router (the nested routes could not be checked). The rule is published in OpenAPI as `x-permissions` or `x-access`.
- **Active organization:** the `X-Organization-ID` header. A missing header is `400 organization_context_required`, and a value that isn't a UUID is `400 malformed_request`. The resolver decides whether the caller has a role there.
- **Tests** register doubles instead (`backend/tests/support/access.py`): the caller is named by a test header and grants come from an in-memory table. Production code has no such path.

**Why:** Phase 1 requires every endpoint to enforce permissions. Building the contract first lets `organizations` enforce them now, and a missing piece of the authorization stack denies access instead of granting it (SECURITY §4).

### D-052 · 2026-12-14 · Accepted — Data scopes for the organization structure

**Decision:**

- Branches, departments, teams, positions, and organization records need an **organization-wide** grant (`organization` or `all`). A narrower grant (`own`, `team`, `project`, `department`, `branch`) is refused with `403` **until P1-12**, because applying it needs the caller's placement, which comes from `employees` and `access`. Refusing is the fail-closed choice; widening the grant would leak data.
- Acting across organizations needs the group-wide `all` scope: creating an organization, changing `parent_organization_id`, and activating or deactivating an organization. A caller with `all` lists every organization; anyone else sees only the active one.
- Branches, departments, teams, and positions are always those of the active organization, whatever the scope. To work in another company, the client switches `X-Organization-ID`.

**Follow-up for P1-12:** the role matrix (PERMISSIONS §6.1) gives `department_manager` `organizations` V·dept and the warehouse roles V·br. P1-12 decides what those scopes show of the structure (for example, their department subtree or their branch) and removes the refusal.

**Why:** PERMISSIONS §3 defines the scopes, but the data they depend on doesn't exist yet. Group-level changes affect every company in the group, which is what the `all` scope is for.

### D-053 · 2026-12-14 · Accepted — Organization structure rules

**Decision:**

- **Base currency** is set when an organization is created and can't be changed. The ledger, reports, and exchange-rate history depend on it (ACCOUNTING_RULES).
- **Codes** are trimmed and stored upper-case, so `alex-01` and `ALEX-01` can't both exist. Organization codes are unique in the deployment. Other structure codes are unique per organization.
- **Branch country** defaults to the organization's country. An organization has at most one headquarters branch.
- **Status:** records are activated and deactivated through actions, never through `PATCH`. Delete is allowed only while nothing refers to a record (`409 record_in_use` otherwise).
  - A new link to an inactive record is refused (`422`, field code `inactive_reference`).
  - A record can't be activated while the record it belongs to is inactive (`409 organizations.parent_inactive`).
  - A record can't be deactivated while active records depend on it (`409 organizations.active_dependents`). Those are an organization's active child organizations, a branch's active departments, and a department's active sub-departments, teams, and positions. Active employees are added to these checks in P1-08b.
- **Department tree:** a department can't be moved under itself or its own subtree (`422 organizations.hierarchy_cycle`; organization parents use the same code). A sub-department of a branch-limited department must be in the same branch (`422 organizations.department_branch_mismatch`). Removing a department's branch limit is allowed, because its children may stay narrower.
- **Deferred columns:** brand colours arrive with branding settings (P1-14), the logo with `documents` (Phase 2), and `departments.cost_center_id` with cost centers (Phase 2). `created_by_id` and `updated_by_id` arrive with `users` (P1-09).

**Why:** These rules keep the structure consistent for approval routing and data scopes (Phase 2), which read it. Deactivating instead of deleting preserves history (Rule §13).

### D-054 · 2026-12-14 · Accepted — Database-level organization isolation and naming

**Decision:**

- Links between records of the same organization are **composite foreign keys** on `(organization_id, <id>)`, which reference a `UNIQUE (organization_id, id)` on the target table. PostgreSQL then rejects a link into another organization, even if a service check were missed. A table whose primary key is itself composite, with no `id`, has nothing to link to and needs no such key (P2-07).
- The foreign-key naming convention covers every column, `fk_<table>_<col_1>_…_<col_n>_<referred_table>`. The previous form used only the first column, so composite keys would collide.
- Columns are ordered in the DDL with `id` first, then `organization_id`, `code`, and the business columns, and the status, timestamps, and `version` last (`sort_order` on the mixins).
- The department tree uses a materialized path, `/<root id>/…/<own id>/`, with a `text_pattern_ops` index, so the `department` scope can select a subtree with one `LIKE` prefix query.
- Violations of named constraints are mapped to field errors by `guarded_write`: unique gives `409 duplicate_record` (`not_unique`), and foreign key gives `422 invalid_reference`. A test checks that every mapped name exists in the schema, so a renamed constraint can't turn into a `500`.

**Why:** Organization isolation is the most important data rule (SECURITY §6). The application filter stays mandatory; the database is a second line of defence. PostgreSQL row-level security remains open as a Phase 2 evaluation.

### D-055 · 2026-12-14 · Accepted — Source of the reference data

**Decision:**

- Country codes come from `pycountry` 26.2.16 (ISO 3166-1, LGPL-2.1). English and Arabic names, currency symbols, and minor units come from Unicode CLDR through `babel` 2.19.0 (BSD-3-Clause; CLDR data under the Unicode License v3).
- Both packages are used **only** by `backend/scripts/generate_reference_data.py`, which runs at development time with `uv run --no-project --with …`. They are **not** project dependencies.
- The script writes `backend/migrations/data/reference_data.json`, which the migration reads. The CLDR license notice is committed beside it as `LICENSE-CLDR.txt`.
- The seed has 249 countries and the five active currencies that DATABASE_SCHEMA §2 lists: EGP, SAR, OMR, USD, and EUR. EGP is the go-live base currency (A-001).
- *Since P2-09 (D-095):* the list has every currency that is legal tender, and the minor units come from ISO 4217 through `iso4217` 1.16.20260101, also at development time only.

**Why:** Hand-typed names would be error-prone, especially in Arabic. Generating the file once and committing it keeps the migration reproducible and adds no runtime dependency.

### D-056 · 2026-12-14 · Accepted — API contract additions from the organizations module

**Decision:**

- New generic code `record_in_use` (409), for a delete refused because other records refer to the record.
- New field code `inactive_reference`, for a reference to a record that exists but is inactive.
- `null` sent in `PATCH` for a field that can't be cleared is `422` with field code `required`. Update schemas list such fields in `non_nullable`.
- A bilingual pair where at least one value is required reports `required` on both fields, with `params.any_of`.
- A version conflict reports the current version as a detail: field `version`, code `out_of_range`, `params.current_version`.
- Messages accept `{name}` parameters, which are filled only when every parameter has a value.
- **Module catalogs:** a module keeps its messages in `app/modules/<module>/locales/<locale>.json`, under `errors.<module>` only. Anything else in the file stops the app with a catalog error.

**Why:** The organizations module needed each of these. They are general, so they live in the kernel and every later module reuses them.

### D-057 · 2026-12-14 · Accepted — Where module tests live

**Decision:**

- A module's tests live in `app/modules/<module>/tests/` (Rule §10), and kernel tests stay in `backend/tests/`.
- The shared fixtures moved from `tests/conftest.py` to `tests/support/fixtures.py`. A root `backend/conftest.py` loads them as a pytest plugin, so module test folders get them too.
- Each module test suite has an endpoint table and runs these checks on every endpoint: no credentials, no active organization, a missing permission, an organization the caller has no role in, and a narrower-than-allowed scope. It also checks lists, record actions, and creates against another organization's data. A test fails if the table and the module's routes differ.
- Ruff's `PLR0917` (too many positional parameters) is ignored in tests, because pytest injects fixtures by name.

**Why:** The Phase 1 exit criterion asks for a permission-denied test and a cross-organization isolation test for every endpoint. A table-driven matrix keeps that true as endpoints are added.

### D-058 · 2026-12-14 · Accepted — Usage checks across modules

**Decision:**

- A lower module can't import a higher one (ARCHITECTURE §7), yet `organizations` must not deactivate a department that current employees sit in. The kernel therefore has a **usage-check registry**: `ModuleRegistry.add_usage_check(target, check)`, where `target` is `<module>.<resource>`, such as `organizations.department`, and a check answers "does anything still use this record?".
- `organizations` lists its targets in `organizations/usage.py` (re-exported by its interface). `employees` registers one check per target, which looks for active or suspended employees. Former employees don't count.
- Structure services gain `activate` and `deactivate(…, usage)`, which replace `set_status`. The routers pass the checks in through the `ActiveUsage` dependency, so a deactivate route can't forget them. A record in use gets `409 organizations.active_dependents`, the same code as active structure dependents (D-053).
- **Concurrency:** asking the checks takes the organization's usage lock (D-060), and a module takes the same lock (`lock_usage`) before it checks that records it starts to use are active. So a deactivation and a new placement can't both pass; whichever runs second sees the other.

**Why:** Dependency inversion keeps the layering. Organizations learns nothing about employees, and later modules (assets, projects) register their own checks the same way.

### D-059 · 2026-12-14 · Accepted — Employee record rules

**Decision:**

- **Placement:** the branch, department, team, and position must be in the employee's organization, and must fit together. If the department is limited to a branch, the employee works in that branch. The team belongs to the department. The position is organization-wide or belongs to the department. A mismatch is `422 employees.placement_mismatch`, with field code `invalid_choice` on each field that doesn't fit.
  - A reference that is new or changed must be active (`inactive_reference`). An unchanged one isn't checked again, so a rename never fails because of an old placement.
  - When any placement field changes, the whole placement is checked again. Changing the department doesn't change the team or position; HR sends them together.
  - A later structure change (moving a team, limiting a department to a branch) never moves employees.
- **Manager:** an active employee of the same organization (a composite foreign key), never the employee or anyone below them (`422 employees.reporting_cycle`). An unchanged manager isn't checked again.
- **Heads and leads:** one active department head per department and one active team lead per team, enforced by partial unique indexes (`409 duplicate_record` on `is_department_head` or `is_team_lead`). A team lead needs a team.
- **Status lifecycle** (actions, API_CONVENTIONS §2):
  - `suspend`: active → suspended.
  - `reinstate`: suspended or left → active. The branch, department, team, position, and manager must all be active (`409 employees.placement_inactive`). It clears `left_on`.
  - `end-employment`: active or suspended → left, on `left_on` (not before `joined_on`). It is refused while anyone current reports to the employee (`409 employees.has_direct_reports`).
  - Any other move is `409 invalid_state_transition`.
- **Delete** is only for a record nothing refers to, such as one created by mistake (`409 record_in_use` otherwise). Anyone with history leaves through `end-employment`.
- **Directory:** `employees.directory.view` lists active employees only, with names, department, position, and work contacts. The reporting line runs up the manager chain, nearest first, stopping at the first manager who isn't active, and lists active direct reports.
- **Codes** are unique across the deployment (A-010, Q-011).

**Why:** Approval routing (Phase 2) and data scopes (P1-12) read the placement and the reporting line, so they must be consistent. Refusing to end a manager's employment while people report to them keeps every reporting line leading to a current employee.

### D-060 · 2026-12-14 · Accepted — Advisory locks for rules that span records

**Decision:**

- Some rules depend on many rows at once, such as "no loop in the reporting line" or "nothing current uses this team". Every transaction that could break such a rule first takes a **transaction-scoped PostgreSQL advisory lock** for the rule in the organization (`app/shared/services/locks.py`). The key is a 64-bit BLAKE2b hash of `<rule name>:<organization id>`.
- Two locks so far:

  | Lock | Taken by |
  |---|---|
  | `shared.usage` | Usage checks (D-058); employee placement checks; reinstatement |
  | `employees.reporting_lines` | A new or changed manager; end of employment; reinstatement |

- Locks are always taken in that order (usage, then reporting lines), so they can't deadlock. PostgreSQL releases them when the transaction ends.
- Tests check that each change holds the right lock when it commits, because the transactional test session can't run two transactions at once.

**Why:** Row locks can't cover rows that don't exist yet (a new report, a new placement). `SERIALIZABLE` isolation would cover them, but it needs retry handling on every request. Per-organization locks are simple, and HR changes are infrequent, so the serialization costs nothing noticeable.

### D-061 · 2026-12-14 · Accepted — Shared record helpers and module boundaries

**Decision:**

- The record rules that `organizations` introduced (organization-wide scope, lookups, bilingual names, reference checks, status changes) move to `app/shared/services/records.py`, and `set_location` moves to `app/shared/http.py`, so `employees` reuses them instead of keeping its own copy (Rule §12).
- `organizations/interface.py` is the module's public interface: the structure models (for foreign keys and read-only summaries), the summary schemas, `find`, and the usage targets. `employees/interface.py` exposes `get_placement`, `manager_chain`, and `report_ids`.
- A kernel test (`tests/core/test_module_boundaries.py`) parses every module and fails when one imports another module other than through `interface.py`. A module's **tests** may also import another module's `tests` package, to reuse its factories and fixtures.
- The generic test helpers move to `tests/support/`: the endpoint table and request helpers (`api.py`), the per-module test client (`http.module_client`), `access.caller_with`, schema-test helpers (`constraints.py`), and lock inspection (`locks.py`).

**Why:** With a second module, duplicated helpers and direct imports between modules would start to spread. A test is enough to enforce the boundary for now; `import-linter` stays an option for layer contracts.

### D-062 · 2026-12-14 · Accepted — What the basic employee record defers

**Decision:**

- **`user_id` (the login link)** arrives with `users` in P1-09, together with `uq_employees_organization_id_user_id`.
- **The placement provider** that data scopes use is written now (`employees.interface.get_placement`, `manager_chain`, `report_ids`). It is registered with the kernel in P1-12, when the data-scope resolver needs it, because it is keyed by the user account.
- **`employees.export`** is registered when the shared export service exists. Registering it earlier would grant a permission that does nothing.
- **`created_by_id` and `updated_by_id`** arrive with `users` (P1-09), as for the structure tables (D-053).

**Why:** Each item depends on a module that doesn't exist yet. Building it now would mean placeholders.

### D-063 · 2026-12-14 · Accepted — How sign-in is built (P1-09)

**Decision:** D-025 and SECURITY §3 are built as follows.

- **Modules:**
  - `users` owns accounts, passwords, the password history, and the lockout state.
  - `auth` owns sessions, refresh tokens, the login history, and the authenticator.
  - `auth` uses `users` and `employees` only through their interfaces. `users` never imports `auth`: it ends sessions through a kernel slot, `ModuleRegistry.session_revoker`, which `auth` fills. Without `auth` there are no sessions to end.
  - Order: `users`, `organizations`, `employees`, `auth`.
- **Account status:**
  - `active` or `suspended`. A temporary lock is not a status: it is `locked_until`, which ends by itself.
  - `deactivated` waits for a real use.
  - Sign-in bookkeeping (failure count, lock, last sign-in) is written with Core `UPDATE`s, so it does not bump `version` or change the author.
- **Lockout:**
  - From the 5th consecutive failure, the account waits `2^(n−5)` seconds between attempts, at most 60.
  - The 10th failure locks the account for 15 minutes and resets the count.
  - Attempts during a wait or a lock are not counted. They still verify a dummy hash, so every failure takes the same time.
  - A suspended account is reported (`403 account_suspended`) only after the right password.
- **Login by employee code:** the identifier is an email when it contains `@`, otherwise an employee code. A code works only while its employee is current (active or suspended) and linked to an account (`employees.user_id`).
- **Each request reads the session and account from PostgreSQL** (one indexed join) instead of the Redis cache that SECURITY §3.3 describes. Revocation and suspension therefore take effect at once with nothing to invalidate. The cache can come later behind the same authenticator if the read shows up in profiles.
- **Forced password change:** while `must_change_password` is set, every permission-checked route answers `403 password_change_required`. `/me` routes and sign-in keep working. Changing the password clears the flag and ends the user's other sessions.
- **Refresh:**
  - The session row is locked, then the token row, so concurrent refreshes of one session are serialized.
  - A revoked token, or a used one outside the 30-second retry window, revokes the whole session.
- **Signing keys:** `AUTH_JWT_KEYS` is required in staging and production. Development and tests fall back to a random per-process key. A rotation keeps the old key configured, as a second entry, for at least one access-token lifetime.
- **Rate limits:**
  - `auth_login` (per identifier and per IP), `auth_refresh` (per session), and a new `me_password` class (5 per 15 minutes per user) are enforced from Redis.
  - If Redis is unreachable, limited routes answer `503` rather than run unlimited.
  - The general `read`, `write`, and `export` classes come with the middleware that applies them to every route.
- **Deferred items and when they come:**

  | Item | Arrives with |
  |---|---|
  | Common-password list | P1-10 |
  | Password-change notification email | P1-10 |
  | MFA, step-up, and the `mfa_required` sign-in branch | P1-11 |
  | Security events and notification on token reuse or lock | P1-13 (the login history already records them) |
  | Per-organization password policy | P1-14. Done: D-074. |
  | `theme_preference`, `email_verified_at`, `mfa_enabled` columns | Their features |

**Why:** The design follows SECURITY §3 with the smallest set of moving parts. Each deferral is to the roadmap item that owns the feature.

### D-064 · 2026-12-14 · Accepted — Account administration needs a group-wide grant

**Decision:**

- Accounts are global: one account can work in several organizations. Every `/users` endpoint therefore needs its permission at `all` scope (`group_wide_scope`).
- A grant limited to one organization, even organization-wide, is refused with `403 permission_denied`.
- Amended by D-072 (P1-12): organization membership now exists, and an organization-wide grant administers the organization's members.
- Nobody can suspend their own account (`409 users.self_suspension`).

**Why:** Without membership there is no safe way to say which accounts belong to an organization. Refusing narrower grants keeps one company's administrator away from accounts the whole group uses (D-052).

### D-065 · 2026-12-14 · Accepted — `argon2-cffi` and `PyJWT`

**Decision:**

- `argon2-cffi==25.1.0` hashes passwords with Argon2id (SECURITY §3.1). It brings `argon2-cffi-bindings`, `cffi`, and `pycparser`.
- `pyjwt==2.15.1` signs and verifies access tokens. Only HS256 is accepted.
- Both are pinned exactly and checked by `pip-audit` in CI.

**Why:** Both are the maintained reference libraries for their job. `argon2-cffi` wraps the reference C implementation of Argon2, and PyJWT covers HS256 with `kid` headers and claim validation without extra dependencies. Writing either would be riskier than adding them.

### D-066 · 2026-12-14 · Accepted — Authorship columns are stamped at flush

**Decision:**

- `AuthoredMixin` (`app/shared/models/authorship.py`) adds `created_by_id` and `updated_by_id` (foreign keys to `users`).
- It is on `users`, the structure tables, and `employees`.
- A `before_flush` listener fills both columns from the signed-in user of the request (`user_id_var`):
  - `created_by_id` on insert
  - `updated_by_id` on insert and on every real change
- Changes outside a request (migrations, command-line tools) and Core statements (sign-in bookkeeping) leave them unchanged. Rows that existed before P1-09 keep null authors.
- The test header authenticator creates the caller's synthetic account on first use, because the columns are foreign keys.

**Why:** Passing the user to every service would repeat the same code in every module. The request context already carries the user, and the listener can't be forgotten.

### D-067 · 2026-12-14 · Accepted — Transactional email before the notifications module (P1-10)

**Decision:**

- **Sending:** `app/shared/services/email.py` sends over SMTP with the standard library (`smtplib`, in a worker thread). Plain, STARTTLS, and implicit TLS are supported. Staging and production must use STARTTLS or TLS.
- **When:** emails are queued on the request's FastAPI background tasks. They go after the response, so sending time never shows in it, and only when the request succeeded. A failed send is logged with the template and the error type, never the address.
- **Templates:** each module keeps its emails in its message catalog, under `emails.<module>.<name>`: `subject`, `body` (paragraphs separated by blank lines), and an optional `action` label for the link. Module catalogs may now add `emails.<module>` beside `errors.<module>`. Each message has a plain-text part and an HTML part. The HTML part sets `lang` and `dir="rtl"` for Arabic and escapes every value.
- **Language:** the recipient's `preferred_locale`, else the request's language.
- **Links:** `EMAIL_LINK_BASE_URL` (default `emserp://`) plus `reset-password?token=…` or `verify-email?token=…`. The app opens them (SCREEN_INVENTORY). A web fallback page is a deployment choice (Phase 11).
- **Tests:** development and CI send to Mailpit. End-to-end tests read the caught emails through Mailpit's API (`tests/support/mailpit.py`).
- **Later:** the notifications module (Phase 2) moves sending to its outbox and a Celery worker, with retries. The templates and `compose` stay. **As built (D-091):** notification emails go through the worker with retries; these account emails stay on background tasks, because the outbox would store their one-time tokens.
- **Rate-limit keys** can carry a namespace (`RATE_LIMIT_NAMESPACE`). Deployments that share one Redis use it. The test suite sets a random one per run, because synthetic employee codes repeat between runs and the reset limit lasts an hour.

**Why:** Password reset needs email now, and Phase 2 brings the real delivery pipeline. The standard library avoids a new dependency. Background tasks keep the request fast without a worker that does not exist yet.

### D-068 · 2026-12-14 · Accepted — Password reset, email verification, and guessable passwords (P1-10)

**Decision:**

- **Tokens:** password-reset and email-verification tokens are 256-bit random values. Only their SHA-256 hashes are stored, in `password_reset_tokens` and `email_verification_tokens`. A new link replaces the user's earlier ones. Using a token deletes the user's tokens of that kind.
- **Reset request:** `POST /auth/password-reset/request` (email or employee code) always answers `202` with an empty body. Only an active account gets an email. Limits: 3 per hour per identifier and 20 per hour per IP.
- **Reset confirm:** `POST /auth/password-reset/confirm` checks the new password with the same policy as a change: length, guessable, and the last five. A refused password leaves the token usable. Success:
  - sets the password
  - clears a forced change and any sign-in lock
  - marks the email verified, since the link reached the inbox
  - ends **every** session
  - emails the password-changed notice

  An unknown, used, or expired token, or a suspended account, answers `400 auth.reset_token_invalid`. Limit: 10 per 15 minutes per IP.
- **Verification:** `POST /me/email-verification` (signed in, 3 per hour per user; `409 auth.email_already_verified`) sends a 24-hour link. `POST /auth/email-verification/confirm` needs no sign-in. The token records the address it was sent to, so it fails (`400 auth.verification_token_invalid`) once the address changes.
- **An administrator's email change takes effect at once and clears `email_verified_at`.** SECURITY §3.6 says the new address must be verified before it takes effect. That needs a pending-address flow, and only administrators can change an address today. The flow comes with self-service email change, if that is ever added. Whether an organization *requires* verification is a setting (P1-14).
- **Guessable passwords** are refused locally, with no external call (SECURITY §3.1). A password is guessable when:
  - its stem is on a bundled list of common passwords (`users/data/common_passwords.txt`). The stem is the password lower-cased, reduced to letters and digits, without digits at either end, and also with swaps such as `@`→`a` and `0`→`o` undone.
  - it has fewer than 4 distinct characters
  - it is an alphabet, digit, or keyboard run, forwards or backwards
  - it contains a word of 4 or more letters from the account's email or name

  The check answers `422` with the field code `too_common`. It applies to account creation, password change, and reset. Owners may replace the list with a larger local one. Breached-password services stay off unless the owner authorizes them (external data transfer).

**Why:** These follow SECURITY §3.1 and §3.6 and NIST SP 800-63B, which asks for a blocklist and the user's own context words rather than composition rules. One answer for every bad token, and one answer for every reset request, gives nothing away.

### D-069 · 2026-12-14 · Accepted — `cryptography` for application-level encryption

**Decision:**

- `cryptography==51.0.1` provides AES-256-GCM for secrets the application must read back, starting with TOTP seeds (SECURITY §8). It is pinned exactly and checked by `pip-audit`.
- **Keys:** `DATA_ENCRYPTION_KEYS` is a key ring of `kid:key` pairs, each key 32 random bytes in base64url. The first key seals; all of them open. It is required in staging and production. Development and tests fall back to one random key per process, with a warning; secrets sealed then can't be opened after a restart, and recovery codes still work.
- **Format:** a sealed value is `kid ‖ 0x00 ‖ nonce ‖ ciphertext and tag`, with a random 96-bit nonce per value. Each value is bound to a context, such as `mfa_factors.totp:<user id>`, as associated data, so a value copied to another row does not open.
- **Code:** `app/core/keys.py` parses the signing and encryption key rings; `app/shared/services/encryption.py` holds `SecretBox`.
- **Rotation:** add a new pair in front; re-sealing old values is a maintenance job when one is needed.

**Why:** The standard library has no AES. `cryptography` is the maintained reference library for it, already used across the Python ecosystem. With `cryptography` installed, PyJWT could also verify asymmetric algorithms, but the decoder accepts HS256 only (D-063), so that changes nothing.

### D-070 · 2026-12-14 · Accepted — How MFA and step-up are built (P1-11)

**Decision:**

- **Who owns what:**
  - `users` owns the credentials: `mfa_factors` (TOTP, pending until its first code), `mfa_recovery_codes`, and `users.mfa_enabled`. It also owns the self-service routes `/me/mfa` and the administrator's `users.reset_mfa`.
  - `auth` owns the sign-in challenge (`auth_mfa_challenges`), `POST /auth/mfa/verify`, and `POST /auth/reauthenticate`. It checks codes through `users.interface.verify_second_factor`.
- **Sign-in:** a right password for an account with MFA returns `{"mfa_required": true, "challenge_token", "expires_in": 300}`.
  - The challenge allows 5 codes. It remembers the device and the forced-change flag, so the session opens as if in one step, with `mfa_verified_at` set.
  - Codes are also limited per user (5 per 5 minutes), across challenges.
  - The password step already records the sign-in on the account (`last_login_at`, failure count reset), as in P1-09.
- **Step-up:** `Principal.authenticated_at` comes from `auth_sessions.authenticated_at`. That is set at sign-in and renewed by `POST /auth/reauthenticate` with the password, or a TOTP code (never a recovery code). The kernel's `require_recent_authentication` dependency sits beside a route's access rule. It answers `403 reauthentication_required` after `AUTH_STEP_UP_MINUTES` (default 5). A wrong password there counts toward the lockout. Sessions that existed before the migration count as authenticated when they were created.
- **Enrollment:** needs the current password. The first code confirms it and returns 10 recovery codes, once, with `Cache-Control: no-store`. Turning MFA off and new recovery codes need step-up. Every change, and every use of a recovery code, emails the user.
- **Administrator reset:** `POST /users/{id}/actions/reset-mfa` (`users.reset_mfa`, group-wide, step-up) removes the factor and codes and ends every session.
- **Deferred:**

  | Item | Arrives with |
  |---|---|
  | Required MFA by role and the organization's stricter policy | `access` (P1-12) and settings (P1-14). Done: D-072, D-074. |
  | Security events for MFA changes | `audit` (P1-13). The emails and the login history cover them until then. |
  | Step-up on the other sensitive permissions (PERMISSIONS §9) | Their routes |

**Why:** Credentials stay where passwords already are, and sessions stay in `auth`, so neither module reaches into the other's tables. A kernel dependency lets any module ask for step-up without importing `auth`. Per-user code limits matter because a challenge proves the password is known.

---

### D-071 · 2026-12-14 · Accepted — Synthetic test passphrases in the secret scan

**Decision:**

- `.gitleaks.toml` allowlists the synthetic test passphrases `maple-river-stone-<digit>` and `cedar-valley-brook-<digit>`. Both conditions must hold (`condition = "AND"`): the matched secret is exactly one of them, and the file is a module's `tests/*.py`. The same value anywhere else is still reported.
- These values reached the committed history in P1-10, so the history keeps them. It is not rewritten, because the values were never credentials.
- Published test vectors are derived in the test rather than written out, so nothing needs an allowlist. For example, the RFC 6238 secret's base32 form comes from `b32encode(RFC_SECRET)`.
- New synthetic secrets in tests reuse the existing constants (`PASSWORD`, `NEW_PASSWORD`) where they can. A new value that a scanner flags gets its own narrow allowlist entry and a reason, never a file or folder allowlist.
- *P1-15 (D-075):* the seed password in `backend/tests/cli/test_seed.py`, `pewter-orchard-73-kite`, has its own entry, limited to `backend/tests/cli/*.py`. It reached the history before the entry was added, and that history is not rewritten either.

**Why:** The default `generic-api-key` rule reads a password-shaped string next to the word "password" or "token" as a secret. Combining the exact value with the path keeps the scan strict for real code, configuration, and documentation.

---

### D-072 · 2026-12-15 · Accepted — How roles, assignments, and data scopes are built (P1-12)

**Decision:**

- **Roles:**
  - The system role `super_admin` and the 22 templates of PERMISSIONS §5 are group-wide (no organization). The migration seeds them once, with the Phase 1 grants of PERMISSIONS §5.
  - Each organization adds custom roles. A custom role can't grant `all` scope (`422 invalid_choice`): only a group-wide role reaches every organization.
  - Changing a group-wide role needs the `all` scope (`403 access.group_scope_required`). `super_admin` never changes (`409 access.system_role`), and templates are never deleted (`409 access.template_role`).
  - A role that was ever assigned can't be deleted (`409 record_in_use`). Its assignments, revoked ones included, are the history of who held it.
  - Role codes are lower-case identifiers. Upper case is refused, never folded.
- **Permission catalogue:**
  - Descriptions live in each module's locale catalogs (`permissions.<code>`), in English and Arabic.
  - `sync_permissions` adds, refreshes, and deprecates rows to match the code registry, and gives `super_admin` every current permission at `all`. It never deletes a row. A deprecated permission grants nothing and can't be granted.
  - `access.permissions.view` and `access.roles.view` describe access, not anyone's records, so they have no data scope.
- **Resolving a grant** (one permission, in the active organization). The grant is the union of:
  - the user's live assignments there (not revoked; today, in UTC, inside the inclusive validity dates);
  - live organization-wide assignments elsewhere whose role grants the permission at `all`;
  - the group-wide `employee` role, which every current (active or suspended) employee of the organization holds without an assignment.

  The widest scope wins. A user who is not a member of the organization gets nothing there unless an `all` grant reaches it and the organization exists.
- **Reach:**
  - An assignment to a branch or department caps its role's scopes at that place. For example, `department_manager` assigned to a department reaches that department's subtree.
  - A scope below the cap, or with no cap, is anchored to the user's own placement:

    | Scope | Reach |
    |---|---|
    | `own` | Their own employee record and account |
    | `team` | Themselves, everyone who reports to them, and the team they lead |
    | `department` | Their department's subtree |
    | `branch` | Their branch |

  - Narrow grants add their reaches together. A scope with nothing to anchor to is no grant at all (`403`). Examples: `team` for someone with no employee record, or `project` before the projects module exists.
- **Reading and changing:**
  - Reads (`*.view`) accept any grant, and repositories filter a narrow one by its reach (`record_scope`).
  - Every other action changes records of the whole organization, so it needs an organization-wide grant.
- **Membership (amends D-064):**
  - An account belongs to an organization while it has a current employee record there or a live role assignment. `employees` and `access` each register a membership query, so `users` imports neither.
  - An organization-wide `users.*` grant reaches the organization's members. A narrow grant reaches the accounts of the employees in its reach, and the caller's own account. `all` reaches every account.
  - Changing an account that also belongs to another organization needs `all`. One company's administrator can't lock out another company's member.
  - A new account belongs nowhere until it is linked to an employee or given a role.
- **SoD-06:**
  - Nobody assigns a role to themselves, not even a super admin (`403 access.self_grant`).
  - Nobody widens a role they hold. Internal users hold `employee`. The exception is a `super_admin` holder, whose access nothing can widen.
  - Only a `super_admin` holder grants or revokes administration roles (`403 access.super_admin_required`). These are the `super_admin`, `it_admin`, and `auditor` templates, and any role that can create, change, or delete roles or manage assignments.
  - Granting or revoking a role that grants `all` needs `all` (`403 access.group_scope_required`).
  - Granting and revoking need step-up, and revoking keeps the row (`revoked_at`, `revoked_by_id`).
- **Required MFA:** a user who holds any role with `requires_mfa` and has no MFA turned on is refused every permission check with `403 mfa_enrollment_required`. Self-service routes keep working so they can enroll.
- **Deferred:**

  | Item | Arrives with |
  |---|---|
  | `project` assignment scopes and the `project` data scope | The projects module (Phase 5). Done: the data scope with D-135, the assignments with D-139. |
  | Caching resolved grants | When measurements show the need. The resolver runs a few indexed queries per check. |
  | The organization's stricter MFA policy | Settings (P1-14). Done: D-074. |
  | Security events for role changes | `audit` (P1-13). Done: D-073. |
  | The bootstrap super admin and the sync command | P1-15. Done: D-075. |
  | Field-level permissions on real fields | The first restricted fields. `FieldMask` is ready and tested. |

**Why:**

- Group-wide templates mean one set of role definitions for every company, which is what the owner described (PRODUCT_REQUIREMENTS).
- Capping by assignment place gives managers their department without a role per department.
- Membership from employment and assignments lets each company administer its own people (D-064's open point) without a separate membership table that could drift from them.
- Refusing narrow writes keeps the Phase 1 rule simple: a narrow grant never changes shared organization data.

### D-073 · 2026-12-15 · Accepted — How the audit trail is built (P1-13)

**Decision:**

- **Capture in the kernel.** `app/shared/services/audit` listens to every ORM session; the engine factory installs it. A model opts in with `__audit__ = AuditPolicy(...)`:
  - an insert records the new values (`{"after": …}`), a delete the last ones (`{"before": …}`), an update only the changed columns, before and after;
  - orphans of a delete-orphan cascade, such as a grant removed from its role, are deletes too;
  - columns named `*_hash` or `*secret*`, and those the policy lists, are recorded as `"[REDACTED]"`. Bookkeeping (`id`, timestamps, authors, `version`) is never recorded. Ignored columns, such as sign-in counters, are left out, and a change to them alone is no event.
  - Audited in Phase 1: organizations, branches, departments, teams, job positions, employees, accounts, roles, role grants, and role assignments. Not audited: the permission catalogue (synced from code), sessions, tokens, MFA factors and codes, and password history. Their changes reach the trail as security events or the login history.
  - Bulk statements bypass capture. Today they only write derived or ignored columns (descendant department paths after a move, sign-in counters). A bulk change to audited data must record its own event.
- **Written with the change.** The outermost commit writes the events in its own transaction (`before_commit`), so they commit with the change or not at all.
  - Releasing a savepoint writes nothing. A savepoint that rolls back drops its own events. A rollback or a closed session forgets the rest.
  - An event recorded before any statement starts the transaction, so a rollback drops it too.
- **Chains.**
  - Each organization has its own chain. Records without one (accounts, group-wide roles, account security events) are in the deployment chain, `00000000-0000-0000-0000-000000000000`.
  - The commit locks each chain's head row (`FOR UPDATE`), in chain id order, so concurrent commits append in turn without deadlocking each other.
  - `hash = SHA-256(prev_hash ‖ canonical JSON of every other column)`. The JSON has sorted keys, no spaces, and UTF-8 text. The first `prev_hash` is 32 zero bytes. Verification reports the first sequence number in doubt: a changed, missing, or renumbered event, or the end of the chain when the head disagrees.
- **Who and where.** The actor is the signed-in user, `anonymous` for a request without one, or `system` outside requests. The request id, the client IP, and the user agent come from the request context.
- **Append-only.** Triggers refuse `UPDATE`, `DELETE`, and `TRUNCATE` on `audit_events` and `login_events`, and the application role has lost those privileges. On `security_events` only `alerted_at` may change. Chain heads are never deleted.
- **Security events.** `record_security_event` adds the `security_events` row and its audit event, `security.<type>`, to the same commit. Severity comes from a fixed map: high for token reuse, critical for a chain break. After the commit the event is logged to `ems.security`, without its details. Recorded for:
  - **auth:** temporary locks, refresh-token reuse, password resets;
  - **users:** password changes, MFA turned on or off, recovery codes regenerated or used, suspension, reactivation, unlocking, sessions ended by an administrator, MFA reset;
  - **access:** role creation, change, and deletion (`role_changed`), and role assignment and revocation.
- **Viewers (module `audit`).**
  - `GET /audit-events`, `GET /security-events`, and `GET /login-events`, newest first, with filters.
  - Organization-wide readers see the organization's records and the deployment-level records about its members' accounts. Narrower readers see those of the accounts in reach. `all` sees everything, including sign-in attempts that matched no account.
  - `POST /audit-events/actions/verify-chain` needs an organization-wide grant and verifies the organization's chain. With `all` it verifies every chain. A break records a critical `hash_chain_break` security event.
  - Template grants: `audit.view` for `ceo` (`all`) and for `general_manager`, `hr_manager`, and `finance_manager` (organization). `it_admin` gets the security events and the login history (organization). `auditor` and `super_admin` get all three (`all`).
- **Routine sign-ins stay in `login_events`**, outside the chains. Otherwise every sign-in would lock the deployment chain.
- **Deferred:**

  | Item | Arrives with |
  |---|---|
  | The nightly verification job | The Celery worker (Phase 2) |
  | Alert notifications. `alerted_at` stays null until then; high and critical events are logged. | Notifications (Phase 2) |
  | Detecting bursts of permission denials | With security alerts (D-098) |
  | `audit.export` | The export service |
  | `on_behalf_of_user_id` and `workflow_instance_id` | Approvals (Phase 2) |
  | Anchoring chain heads outside the database, retention, archiving, and partitioning | Phase 11 (backups and operations) |

**Why:**

- Capturing in the ORM means no service can forget to audit a change, and the event can't outlive a change that rolled back.
- One chain per organization keeps lock contention inside one organization (D-024).
- The chains reveal any change by someone who can't rewrite the whole chain. An attacker with the owner role could recompute every hash; anchoring the heads outside the database (Phase 11) closes that gap.

---

### D-074 · 2026-12-15 · Accepted — Settings: flags, module switches, policies, branding, and the bootstrap (P1-14)

**Decision:**

- **Flags are declared in code.** Each module declares its flags in `register()` with a default (`registry.add_feature_flags`). This replaces MODULE_REGISTRY §6 step 3, which seeded flags by data migration.
  - A key is `module.<id>`, which gates a whole module, or `<module>.<name>`. The registry refuses keys outside the declaring module and duplicates.
  - Declared so far: `module.employees` (on), `auth.employee_id_login` (on), and `auth.biometric_unlock` (on, read by the app in P1-25).
  - `feature_flags` stores only choices that differ from the default: the deployment's (no organization) and each organization's. The value in effect is the organization's choice, else the deployment's, else the default. Choosing `null` withdraws a choice. The deployment's choice needs a group-wide grant (`403 settings.group_scope_required`).
- **Module switches.** `module_settings` holds an organization's choice to switch a module off or on again.
  - A module is available while its `module.<id>` flag is on and the organization hasn't switched it off.
  - Platform modules have no module flag, so they are always on. Switching one is `422 settings.module_not_switchable`; an uninstalled module is `404`.
  - **The module check is in the kernel.** `RequirePermission` checks the permission's module after the grant is found: a switched-off module answers `403 module_disabled`. A caller without the grant gets `permission_denied`, so a refusal reveals nothing about the module's state.
- **Cache.** The kernel reads each organization's configuration through a reader that `settings` registers. It is cached in Redis for 60 seconds under `{namespace}:settings:configuration:{organization id | deployment}`.
  - A change clears the organization's key after its commit. A deployment-wide change clears every key.
  - If Redis is unreachable, the database answers and the problem is logged. A key that couldn't be cleared expires within a minute.
  - Without `settings`, every flag has its default and every module is on.
- **Security policy (`password_policies`).** One row per organization, with SECURITY's defaults until it saves its own:

  | Rule | Default | Allowed |
  |---|---|---|
  | `min_length` | 12 | 10–128 |
  | `require_upper`, `require_lower`, `require_digit`, `require_symbol` | off | — |
  | `max_age_days` | none | 30–730 |
  | `history_count` | 5 | 1–24 |
  | `lockout_threshold` | 10 | 3–10 |
  | `lockout_minutes` | 15 | 15–1440 |
  | `mfa_required` | off | — |

  - The kernel's `AccountPolicy` holds the rules. `settings` registers the provider (`registry.security_policies`).
  - **The strictest policy wins.** Password length, composition, history, expiry, and lockout follow the strictest policy among the account's organizations, rule by rule. An organization without its own row counts with the defaults, so a member of several organizations can't weaken its rules by joining one with a lax policy.
  - **MFA follows the organization being acted in.** A user acting in an organization whose policy requires MFA is refused every permission with `403 mfa_enrollment_required` until they turn it on, as a role that requires MFA does (D-072). Self-service routes keep working.
  - An expired password sets `must_change_password` at the next successful sign-in, through the ORM so the trail records it.
  - A composition failure is the field error `missing_characters` with `params.missing`. `too_short` carries `params.min_length`.
  - Changing the policy needs step-up (PERMISSIONS §9). Accounts created by an administrator get the defaults until their memberships exist.
  - The request schema's floor (`PASSWORD_MIN_LENGTH`) drops from 12 to 10, the lowest a policy may set. The policy's own minimum still applies.
- **Branding.** `organization_brandings` is a settings-owned table, not columns on `organizations` (DATABASE_SCHEMA §3 had planned columns). The module that changes the colours owns them, and `organizations` stays free of presentation.
  - Colours are `#RRGGBB`, stored in upper case; null keeps the app's default.
  - **The server checks only the format.** The app checks contrast against each theme's surfaces and falls back to its default. Every colour reaches at least 4.58:1 against black or white, so a server-side contrast rule would accept everything.
- **App version (`426`).** The middleware reads `X-Client-Version` (semver) and `X-Client-Platform` (`ios`, `android`, case-insensitive) on every `/api/` request.
  - The minimums come from `CLIENT_MIN_VERSION_IOS` and `CLIENT_MIN_VERSION_ANDROID`. Unset means no minimum. A pre-release counts as its release.
  - A version below the minimum: `426 client_upgrade_required`. A malformed version or an unknown platform: `400 malformed_request`.
  - Without both headers: served in development and tests, `426` in staging and production.
  - `/api/v1/docs` and `/api/v1/openapi.json` are exempt, so Swagger stays usable where it is served (D-049).
- **`auth.employee_id_login`.** Sign-in and password reset by employee code check the flag for the employee's organization. Where it is off, a code fails like an unknown account. The email always works.
- **`GET /me/bootstrap` (module `settings`).** It returns the profile, the organizations the user can act in, the active one, its permissions with their data scopes, its modules, the flags, and the branding.
  - The organizations are the user's memberships, or every active organization for the holder of a live organization-wide assignment that grants anything at `all`.
  - The active organization is `X-Organization-ID` when sent, which must be one of them (`403 permission_denied`), else the first by code.
  - The permissions come from `access`'s `effective_access`. It applies the resolver's own rules (`add_grants`, `GrantBuilder`) to every permission at once, and a test compares the two over the whole catalogue. While a password change or MFA enrollment is due, no permission is listed. A switched-off module's permissions are left out.
  - The shape is a contract with the app: `contracts/bootstrap.schema.json`, generated from the schema and checked by a test. Fields may be added, never removed or changed.
- **Layering.** `settings` reads `users`, `organizations`, and `access` through their interfaces, and no module imports `settings`: the kernel's configuration reader and security policies (`ModuleRegistry`) let `auth`, `users`, `access`, and `RequirePermission` use it without importing it. It is the last module of L1.
- **Templates.** `super_admin` gets every settings permission at `all`, `it_admin` every one at `organization`, `general_manager` `settings.view` (organization), and `auditor` `settings.view` (`all`).
- **Deferred:**

  | Item | Arrives with |
  |---|---|
  | Whether an organization requires a verified email (D-067) | The first self-service email change |
  | Activating more currencies | The first screen that needs them |
  | Logo | `documents` (Phase 2) |
  | Typed per-module settings tables (attendance, leave, ...) | Their modules (D-034) |

**Why:**

- Flags in code keep the set of flags, its keys, and its defaults reviewable, and a deployment never runs with a flag missing.
- Checking the module in `RequirePermission` means no route can forget it.
- The strictest-policy rule is the only one that is safe for an account shared by several organizations: an account has one password.
- One query plan for the bootstrap keeps it to a few round trips. Sharing the resolver's rules, and the parity test, keep the navigation from offering what the API refuses.

---

### D-075 · 2026-12-15 · Accepted — The command-line tools: bootstrap, permission sync, synthetic seed (P1-15)

**Decision:**

- **Where they live.** `backend/app/cli/` is a composition layer, like the app factory: it calls the modules' services and schemas, and no module imports it (a boundary test checks this). ARCHITECTURE §4 had planned `backend/scripts/`; that folder keeps the dev-time tooling (D-055). Run them with `uv run python -m app.cli <command>`; `argparse` needs no new dependency.
- **Exit codes:** `0` done, including "nothing to do"; `1` refused or invalid input; `2` a usage error. The result goes to stdout. The security events a command records are logged as JSON on stderr, like the API's.
- **Inputs.** Values come from environment variables, else from a prompt when the command runs in a terminal. Without a terminal, a missing value is refused with the variable's name.
  - Secrets (`EMS_ADMIN_PASSWORD`, `EMS_SEED_PASSWORD`) come from the environment or a hidden prompt, typed twice. They are never accepted as arguments, so they stay out of the shell history and the process list.
  - Refusals show error codes and field names, never the values given.
- **Acting without a signed-in user.** A command calls the services with a group-wide grant for every permission, so each record still goes through its module's rules: validation, the password policy, the place checks, and the audit trail. The trail records these changes as made by the system, since no one signed in.
- **`sync-permissions`** runs `sync_permissions`: it adds, refreshes, and deprecates catalogue rows, and keeps `super_admin` complete. Run it after every migration. A second run reports "up to date".
- **`bootstrap-admin`** makes the deployment's first super admin.
  - It syncs the permissions first, so the system role is complete.
  - **Organization.** With no organization yet, it creates the first one from `EMS_ORGANIZATION_*`. Otherwise it uses the one whose code is in `EMS_ORGANIZATION_CODE`, or the only one.
  - **Account and role.** It creates the account (`EMS_ADMIN_EMAIL`, `EMS_ADMIN_NAME`, `EMS_ADMIN_PASSWORD`; the password must meet the policy) and assigns `super_admin` over that organization.
    - The role is granted through `access/services/provisioning.py`, because SoD-06 lets only a super admin assign an administration role, and none exists yet.
    - The assignment records a `role_assigned` security event.
  - **MFA.** The super admin must turn MFA on before any permission is granted (the role requires MFA, D-072).
  - **Re-runs.** Once a live super admin exists, a run with the same email reports "Nothing else changed". A run with another email is refused; further super admins are made in the app. An existing account is never taken over.
  - **Recovery.** If every super admin's assignment has been revoked, the command can make a new one: someone with access to the server and the database can do that anyway.
- **`seed`** adds the synthetic demo organization `SYN-DEMO` for development and demos (Rule §24). It contains:
  - 2 branches, 6 departments, 2 teams, and 7 positions;
  - 8 people, each with an account at `@ems-demo.example` and an employee record;
  - role assignments for 5 of them: `general_manager`, `department_manager` over Engineering, `hr_manager`, `hr_officer`, and `finance_manager`. The others hold only the `employee` template.
  - **Labelled.** Every code starts with `SYN-`, and every name says "Synthetic". The data is in `app/cli/seed/data.py`.
  - **Refusals.** It refuses in production, and refuses without a super admin. It acts with the super admin's authority, so the SoD rules for assignments hold.
  - **Re-runs.** Each record is looked up by its code first (accounts by email, assignments by role and place), so a second run adds only what is missing, such as a revoked assignment. The shared password is asked for only when an account must be created, and it is never printed.

**Why:**

- Going through the services keeps one set of rules for every write. A command can't create a record the API would refuse.
- A single bootstrap path, refused once it has done its job, means a super admin is never made silently. The recovery case needs the same access that could change the database directly.
- Environment variables suit automated deployments, and prompts suit an operator at a terminal. Neither leaves a secret where it could leak.

---

### D-076 · 2026-12-15 · Accepted — The mobile foundation (P1-16)

**Decision:**

- **Versions.** Expo SDK 58, the latest stable release, with React Native 0.88, React 19.3, TypeScript 6.0, and Expo Router 58. Exact pins are in `mobile/package.json` and `package-lock.json`. Expo packages are added with `npx expo install`, so their versions match the SDK.
- **`react-dom` is a dependency** although the app doesn't target the web. Expo Router's web tabs depend on packages that need it. Without a pin, npm picks a `react-dom` that requires a newer React than the SDK's, and the install fails. `npx expo install react-dom` pins the SDK's version. Relaxing npm's peer checks (`legacy-peer-deps`) was rejected, because it would hide real conflicts.
- **Layout.** Routes live in `mobile/app/` (Expo Router's default) and everything else in `mobile/src/` (Rule §5). Expo's current templates put routes in `src/app/`; this project doesn't, and `src/app/` must never be created, because the router would then prefer it. The template's `AGENTS.md`, Claude settings, and licence file were removed: CLAUDE.md governs this repository.
- **TypeScript.** `strict`, plus `noUncheckedIndexedAccess`, `noImplicitOverride`, `noImplicitReturns`, and `noFallthroughCasesInSwitch`. TypeScript 6 no longer loads `@types` packages automatically, so `types` lists `jest`. `@/*` maps to `src/*`, in `tsconfig.json` and in Jest's `moduleNameMapper`.
- **ESLint** uses `eslint-config-expo` (flat config, with its import rules) and `eslint-config-prettier`. Warnings fail the run. The project's own rules:
  - `import/no-cycle`;
  - another feature is imported only through its `index.ts` (`@/features/<name>/...` deeper paths are refused, Rule §6);
  - route files, screens, and components can't import `axios` or call `fetch` (Rule §8).
- **Prettier:** single quotes, trailing commas, 100 columns.
- **Jest:** `jest-expo` with React Native Testing Library 14, whose `render` is asynchronous and whose matchers load with the library.
- **CI.** `scripts/ci/mobile-checks.sh` runs `npm ci`, ESLint, Prettier, TypeScript, Jest, and `npm audit`. The workflow's `mobile` job calls it.
  - **The audit gate is high and critical findings in the runtime dependencies** (`--omit=dev --audit-level=high`).
  - SDK 58 carries moderate advisories in `minimatch`, through Expo's build tooling (`@expo/fingerprint`): GHSA-g3hv-75wg-m249 and GHSA-c859-jr93-m5j4. That tooling matches the project's own patterns at build time. npm's only fix is a downgrade to SDK 52. Revisit with each SDK upgrade.
  - *Amended 2026-12-15 (P1-18):* the same audit also reports moderate advisories in `glob` 10 inside Jest's test tooling: GHSA-3g3m-2fjr-6pw4, GHSA-qxr8-q827-836c, and GHSA-c6wh-w8c3-cv3g. npm counts Jest as a runtime package because `expo-router` names React Native Testing Library as an optional peer, which names Jest as one in turn. Jest only runs in tests and is not in the app bundle. They are accepted on the same terms: 20 moderate findings in all, none high or critical, the same on `main` before P1-18.
- **The first route** renders `StartupScreen` (`features/startup`), which shows the app name from the app config while the app gets ready. Session restore and the bootstrap call join it in P1-20.
- **App config.** The name is `EMS ERP` and the scheme is `emserp` (the links in emails, D-067). `userInterfaceStyle` is `automatic`, so dark mode follows the system until the theme system arrives (P1-17). Typed routes are on.

**Why:** Rule §1 names the stack. The lint rules turn Rules §6 and §8 into checks, instead of relying on review. The audit gate fails on what matters at run time, and the accepted advisories are recorded instead of being ignored silently.

---

### D-077 · 2026-12-15 · Accepted — The theme system (P1-17)

**Decision:**

- **Files.** `mobile/src/theme/` follows DESIGN_SYSTEM §2.
  - `primitives.ts` is the only file with hex values, including the dark shades and status tints the design gave as raw values.
  - `tokens/light.ts` and `tokens/dark.ts` map semantic colours, status tones, and chart series to primitives.
  - `typography.ts`, `spacing.ts` (spacing, radius, icon sizes, layout), `elevation.ts`, `motion.ts`, `contrast.ts`, `branding.ts`, `createTheme.ts`, `ThemeProvider.tsx`, `useTheme.ts`, `createStyles.ts`, and `useBreakpoint.ts`.
  - Code outside the folder imports `@/theme` only.
- **Contrast adjustments.** Every pair DESIGN_SYSTEM §3 requires is tested against WCAG AA. Three failed as designed and were adjusted, as §3 instructs:

  | Token | Designed | Now | Ratio |
  |---|---|---|---|
  | `borderStrong` (light) | `#B8C2CE` (1.8:1) | `#788799` | at least 3.3:1 on every light surface |
  | `borderStrong` (dark) | `#3B4E6B` (2.1:1) | `#61789A` | at least 3.2:1 on every dark surface |
  | `success` text (light), `green700` | `#15803D` (4.47:1 on its background) | `#147A3A` | 4.8:1 |

- **Fonts.** Each weight is its own family (`IBMPlexSans_600SemiBold`, ...), imported from the per-weight paths of `@expo-google-fonts`, so only weights 400–700 are bundled and no weight is synthesized. The script of the interface language picks the family and the line heights; the language wiring comes with P1-18.
- **Modes.** The preference (`light`, `dark`, or `system`, the default) lives in `usePreferencesStore` (Zustand). It is persisted in AsyncStorage as a non-sensitive preference. The splash screen stays up until the fonts are loaded and the preferences are read, so the first frame already has the right mode and font. A font that fails to load falls back to the system font instead of blocking the app.
- **Branding** (`applyBranding`) checks the bootstrap's `#RRGGBB` colours for each mode.
  - **Primary** must reach 4.5:1 against both `surface` and `background`. In dark mode it is lightened in steps of 10%, up to 60%, until it does.
  - **On-primary** text is black or white, whichever reads better. `focusRing` follows the primary. A muted tint becomes `primaryMuted` when body text still reads on it.
  - **Secondary** must reach 3:1, with the same tinting in dark mode.
  - **Fallback.** A colour that is malformed or never reaches its target is dropped, the default stays, and a development warning names which colour fell back, never its value.
  - Status tones, typography, and spacing never change with the brand.
- **Lint.** `no-restricted-syntax` rules apply to every file outside `src/theme/` and the tests:
  - no hex, `rgb()`, or named colours (except `transparent`);
  - no positive numbers in spacing, size, radius, or type properties;
  - no physical `left`/`right` properties and no `textAlign: 'left' | 'right'`;
  - no inline `style={{ ... }}` objects.

  They replace the `eslint-plugin-react-native` rules DESIGN_SYSTEM §2 named. They are stricter, add no dependency, and a test lints sample code to prove each rule.
- **Root layout.** The root layout holds the splash screen, then renders `AppProviders`, which holds the `ThemeProvider` and `SystemBars` (the status bar and the root background), then `RootStack` (screens on the theme's background).
- **New dependencies** (`npx expo install`, versions from SDK 58):
  - `expo-font` and `expo-splash-screen`, to load the fonts before the first frame;
  - `expo-system-ui`, for the root background, which `userInterfaceStyle: automatic` needs on Android;
  - `@expo-google-fonts/ibm-plex-sans` and `@expo-google-fonts/ibm-plex-sans-arabic` (D-041);
  - `zustand` (Rule §1);
  - `@react-native-async-storage/async-storage`, for non-sensitive preferences. SecureStore is kept for credentials, and SQLite for approved offline data.

**Why:** Rules §17 and §18 and D-007. Tested contrast keeps the AA promise true as the palette changes. Fallbacks keep the app usable when a brand colour or a font fails.

---

### D-078 · 2026-12-15 · Accepted — Localization and RTL (P1-18)

**Decision:**

- **Files.** `mobile/src/localization/` holds the i18next set-up, the English and Arabic resources (`locales/<language>/<namespace>.json`), the direction helpers, the bidi isolates, and the formatters. Code outside it imports `@/localization` only.
  - Resources are bundled and typed: `i18next.d.ts` types every key from the English files, so `t('a.missing.key')` fails the type check.
  - A test keeps the two languages in step: the same keys, no empty text, and the same interpolation variables.
  - New modules add a namespace when their first screen needs one.
- **Language.** The interface language is a device preference in `usePreferencesStore` (persisted with the theme). Until the user chooses, the device's language applies when it is Arabic or English, otherwise English.
- **Direction switch** (D-008).
  - Text changes at once. A change of direction asks the user first, saves the choice, sets `I18nManager.allowRTL` and `forceRTL`, then reloads with `DevSettings.reload()`.
  - A release build cannot reload itself: `expo-updates`' `reloadAsync` refuses in Expo Go, in development, and without an update server, and no update server exists. The user is asked to reopen the app instead. This becomes a reload when an update server exists (Phase 11).
  - On every start, `AppProviders` sets the direction flags to the language's for the next start. It never reloads by itself, so the app can't loop.
  - The `expo-localization` plugin declares `supportsRTL` and the supported locales (`en`, `ar`), which iOS needs before it will lay out an Arabic device right to left.
  - Expo Go resets the direction flags each time it opens a project, so a switch made inside Expo Go does not survive a reopen. RTL layout was checked in Expo Go with the plugin's `forcesRTL` set temporarily; development builds keep the switch.
- **Digits.** A per-user setting (Q-010), Western by default. The formatters map Arabic-Indic digits and separators (`٬`, `٫`) themselves instead of asking `Intl` for `nu-arab`, because engines differ in their numbering-system support. This replaces DESIGN_SYSTEM §7's `ar-EG-u-nu-…` proposal.
- **Formatters.**
  - Money and other decimals are formatted from the API's decimal strings as text, never as floats (Rule §13).
  - The ISO code goes before the amount in English (`EGP 1,234.50`). In Arabic the amount is read first, inside a right-to-left isolate (U+2067 … U+2069), so the code shows on its left even when the line starts with digits.
  - Dates use `en-GB` and `ar-EG` with the Gregorian calendar and Western digits forced, then the chosen digit style. They are shown in the device's time zone until the user's profile sets one (P1-23).
  - A missing or invalid value shows `—`, never a false zero or an invented date.
- **Lint.** Two `no-restricted-syntax` rules refuse hardcoded text in JSX: letters (Latin or Arabic) between tags, and string or template literals in `accessibilityLabel`, `accessibilityHint`, `placeholder`, `title`, and `label`. A test lints sample code to prove both.
- **New dependencies** (`npx expo install`, versions from SDK 58):
  - `i18next` and `react-i18next`, the localization library: typed keys, interpolation, and Arabic's six plural forms;
  - `expo-localization`, for the device's language, time zone, and the RTL plugin.

**Why:** Rule §18 and D-008. Bundled resources keep the app working offline and avoid a loading state for text. Mapping digits in the app keeps iOS and Android identical.

---

### D-079 · 2026-12-15 · Accepted — The mobile API layer (P1-19)

**Decision:**

- **Files.** `mobile/src/api/` holds the one Axios client (`client.ts`), its configuration, `ApiError`, the token refresh, idempotency keys, the TanStack Query client and query-key factory, and the generated types (`generated/schema.ts`). Feature services use `apiClient`; screens and components never import it (Rule §8, enforced by ESLint since P1-16).
- **Base URL.** `EXPO_PUBLIC_API_URL`, compiled into the bundle (`mobile/.env.example`). Development falls back to the API on the machine that serves the app (D-120). Any other build without an HTTPS URL fails at start, so a release can't talk to the API in clear text (Rule §16).
- **Headers on every request:** `Accept-Language` (the interface language), `X-Request-ID` (a new UUID, which the API echoes and logs), `X-Client-Version` and `X-Client-Platform` (API_CONVENTIONS §1), the bearer token, and `X-Organization-ID` unless the request names one itself.
- **Session binding.** The client knows the session only through `ApiSession`: the access token, the active organization, the refresh token, saving new tokens, and ending the session. The session layer (P1-20) provides it from memory and SecureStore (D-005), so this layer stores no credentials.
- **Refresh** (Rule §9, SECURITY §3.4).
  - On `401 token_expired` the request is retried once after a refresh. Requests that fail together share one `POST /auth/refresh`.
  - A request whose token was already replaced by another request's refresh is retried with the newer token, without refreshing again.
  - The refresh goes through its own Axios instance without the interceptors, so it never sends the bearer token or triggers itself.
  - The API rejecting the refresh token (400, 401, 403, 422) ends the session. A refresh lost on the network keeps the session and the old refresh token, which the API's 30-second reuse window accepts on the next try.
  - Retrying a write after a refresh is safe: the API refused it at authentication, before any of it ran. Its body and `Idempotency-Key` are sent again unchanged.
- **Session endings.** `token_invalid` and `account_suspended` end the session (SECURITY §15); `426 client_upgrade_required` calls the app's upgrade handler.
- **`ApiError`.** Every failure becomes one: `kind` (`response`, `network`, `timeout`, `cancelled`, `unexpected`), `status`, `code`, the field `details`, `requestId`, and `retryAfterSeconds`.
  - The error envelope is checked with Zod. An answer without one, such as a proxy's error page, gets the generic code for its status.
- **Messages.** The app shows the API's `message` when there is one: the API writes it in the request's language and has text for every module's codes, which the app can't know in advance. The app's own text (`errors.*`) covers failures that never reached the API or got no envelope. This amends API_CONVENTIONS §7's "maps `code` to `errors.<code>`": screens still branch on `code`, never on the message.
- **TanStack Query.** Reads retry twice, only after network, timeout, or 5xx failures. Writes never retry on their own (Rule §9); a write hook with an idempotency key may opt in. Stale reads refetch when the app returns to the foreground. Offline detection comes with the shared offline state (P1-21).
- **Query keys** come from `createQueryKeys(resource)`: `all`, `lists`, `list(params)`, `details`, `detail(id)`. They don't carry the organization: signing out and switching organization clear the whole cache (P1-20).
- **The contract.** The API's OpenAPI document is kept in `contracts/openapi.json`. A backend test fails when the code and the file differ, and checks that the document is the same in every environment. `npm run api:types` generates the app's types from the file with `openapi-typescript`, and `mobile-checks.sh` fails when they are out of date (`api:types:check`).
  - The paging schema had come out as an untyped object, because `PageInfo` dropped an absent `total` with a wrapping serializer. It now uses `exclude_if`, so lists are fully typed, and a test checks that `total` is still left out unless asked for.
- **New dependencies:**
  - `axios`, `@tanstack/react-query`, and `zod` (Rule §1);
  - `expo-crypto` (`npx expo install`), for request ids and idempotency keys: Hermes has no `crypto.randomUUID`;
  - `openapi-typescript` (development only), named by API_CONVENTIONS §16. Its 7.13 release declares a peer of TypeScript 5. TypeScript 6 keeps the compiler API it uses, so a scoped `overrides` entry lets it use the project's TypeScript, and `api:types:check` proves the output. Remove the override when a release supports TypeScript 6.

**Why:** Rules §7–§9 and §16. One client keeps the headers, the refresh, and the error shape the same for every feature. A contract file in the repository makes an API change visible in review and stops the app's types from drifting.

### D-080 · 2026-12-15 · Accepted — The session, permissions, and the app shell (P1-20)

**Decision:**

- **Session state.** `useAuthStore` (Zustand) holds the status (`restoring`, `signedOut`, `signedIn`, `unreachable`), the access token (in memory only, D-005), the active organization, why the last session ended, a pending MFA challenge, and whether the API refused this app version. Server data, the bootstrap included, stays in TanStack Query (Rule §7).
- **On the device.** SecureStore keeps one item, `ems.session`: the refresh token, the session id, and the active organization, readable only while the device is unlocked and never backed up or moved (`WHEN_UNLOCKED_THIS_DEVICE_ONLY`). It is checked with Zod both ways: an unreadable value is wiped rather than trusted, and only the schema's fields are ever written.
- **Start.** The saved session is renewed with one refresh. A rejected refresh sends the user to sign-in with a reason. When the API can't be reached, the session is kept and the startup screen offers Retry.
- **Ending a session** (SECURITY §15).
  - Sign-out calls `POST /auth/logout` (5 s, best effort), then the device forgets everything: the state, the whole query cache, and the saved session.
  - The API ending it says why on the sign-in screen: a rejected refresh "expired", `token_invalid` "revoked", `account_suspended` "suspended".
  - Every session start and end bumps a generation counter. A refresh or an organization change still in flight when the session ends is not saved, so it can't put the session back on the device.
- **Active organization.** A new session adopts the bootstrap's `active_organization_id` and saves it. A saved organization the API now refuses (`403 permission_denied` on the bootstrap) falls back to the API's default. Switching organization resets every cached answer.
- **Permissions** come from the bootstrap. `hasPermission` only counts the payload's own keys, so a name like `constructor` is never granted. `usePermissions`, `CanAccess`, and `PermissionGuard` (loading, error, and access-denied states) are the only ways screens check them; the API still checks every request.
- **Module registry.** `src/config/modules.ts` has the four-condition rule of MODULE_REGISTRY §1 and no entries yet: an entry is added with its module's first screen, so nothing ever leads to a missing screen.
- **Navigation.**
  - `app/(protected)/_layout.tsx` is the `ProtectedRoute`: no session goes to `/login`, a refused version shows the update screen, and nothing renders until the bootstrap has the permissions. `app/(auth)/_layout.tsx` sends a signed-in user to `/home`.
  - The tabs are Home, Work, and More. Work is hidden while the user can open no Work module, which is all of Phase 1. Requests and Notifications join in Phase 2 with their screens, since a tab is never a placeholder (D-027). This amends P1-20's "five-tab shell".
- **Typed routes.** Expo's typed-routes experiment is off. Its types exist only after a development server has run, so the type check differed between CI and a developer's machine. `ROUTES` in `src/config/routes.ts` names every route the app opens, and a test checks that each one has a file in `app/`.
- **Re-slice of P1-20 and P1-22.** P1-20 also builds the sign-in and MFA screens, so the shell can be checked end to end against the API. P1-22 keeps forgot and reset password, verify email, forced password change, and the sign-in refinements (employee-code flag, language switch). Home and More are their first versions; P1-23 brings the dashboard system, profile, preferences, and security.
- **Provider order** (ARCHITECTURE §5): `QueryClientProvider → I18nProvider → ThemeProvider → AuthProvider`. The query client is the app's one instance, so the session can clear it, and it sits outermost so the theme can take the organization's branding from the bootstrap.
- **Shared components** built on demand for these screens (D-002): `AppText`, `AppIcon`, `AppButton`, `AppTextInput`, `FormTextField`, `FormErrorMessage`, `AppCard`, `ScreenContainer`, and the state components. `LtrText` now builds on `AppText`, so it takes the theme's colours. New token: `layout.borderWidth` (`thin` 1, `focus` 2).
- **Lint.** `@typescript-eslint/no-floating-promises` now runs with type information on every file. React Native Testing Library 14 makes `fireEvent`, `rerender`, and `unmount` asynchronous: an unawaited one overlapped `act()` and stalled the tests that followed. A full lint takes about 6 s.
- **New dependencies:**
  - `expo-secure-store` (Rule §1, D-005) and `react-hook-form` with `@hookform/resolvers` (Rule §1);
  - `@expo/vector-icons`, the icon set DESIGN_SYSTEM §5 names. It ships with the SDK but must be a direct dependency to be imported;
  - `expo-asset` (`npx expo install`): `expo-font` needs it to load the icon font, and it was only nested under `expo`, where the bundler can't resolve it.

**Why:** Rules §7, §9, §15, and §16, and SECURITY §3.4 and §15. The session's rules sit in one module that the API client and the screens share, so a revoked session ends the same way wherever it is noticed.

### D-081 · 2026-12-15 · Accepted — The Phase-1 shared components and offline behaviour (P1-21)

**Decision:**

- **Scope.** P1-21 builds the generic part of SCREEN_INVENTORY §5 that the rest of Phase 1 needs:
  - lists: `DataList`, `ListItem`, `SectionHeader`, `ListSeparator`, `SearchBar`, and the `ListSkeleton`, `EmptyState`, and `OfflineState` states;
  - details: `DetailRow`, `StatusBadge`, `AppAvatar`;
  - forms: `SelectField` and `FormSelect`, `AppSwitch` and `FormSwitch`, `FormSection`, and the focus ring on `AppTextInput`;
  - layout and feedback: `ActionBar` (`ScreenContainer`'s new `footer`), `BottomSheet`, `OfflineBanner`, the toast, and `useConfirm`;
  - hooks: `useInfiniteListQuery`, `useDebouncedValue`, `useDelayed`, `useNetworkStatus`, and `useIsOnline`.

  The headers, dashboard widgets, employee and organization selectors, date and file fields, charts, and approval components wait for their first screens (D-002).
- **One list.** `DataList` covers what DESIGN_SYSTEM §9 split into `DataList`, `InfiniteList`, and `RefreshableList`: every list is server-paged, refreshable, and shows the same states, so three components would repeat one another.
  - It asks for the next page only when there is one, none is loading, and the last attempt didn't fail; after a failure the footer offers Retry instead of asking again on every scroll.
- **Offline** (Rule §19).
  - `expo-network` reports the device's network to TanStack Query's `onlineManager`. Unknown reachability counts as online: only a known loss is offline.
  - Every screen shows the `OfflineBanner` (in `ScreenContainer`).
  - Reads pause offline and resume on reconnecting. A screen with nothing loaded yet shows `OfflineState`; this applies to `DataList`, `PermissionGuard`, and `ProtectedRoute`. A screen that has data keeps showing it under the banner.
  - Writes fail at once offline (`networkMode: 'always'`), with the network error, instead of being held. A held write could be sent long after the user left the screen, and Phase 1 has no sync queue (Rule §21 starts with Phase 3's offline features). This completes D-079's "offline detection comes with P1-21".
- **Confirmation dialog.** `useConfirm()` asks with the platform's own alert and resolves `true` only on confirm. Cancel or tapping outside resolves `false`. The alert is accessible and familiar on both systems, and needs no new component. A confirmation that needs input, such as a rejection reason, is a sheet or a screen.
- **Toast.** One message at a time at the top of the screen, for 3.5 s, announced to screen readers. The top keeps it clear of the tab bar, the keyboard, and the action bar. A new message replaces the old and gets its full time. Undo comes with the first action that can be undone.
- **Bottom sheet** on React Native's `Modal`, without a library. It has a heading and a Close button, and the screen reader's escape gesture also closes it. A gesture-driven sheet can replace it later behind the same props. This settles the "bottom sheet" and "list virtualization" rows of the open technical decisions.
- **Accessible names.** An icon is a character of the icon font, and iOS reads every character inside an accessible row into its name. So:
  - `ListItem` names a pressable row explicitly: its title, subtitle, and value, joined with a translated separator (`, ` or `، `);
  - P1-20's `ModuleTile` is named by its title;
  - the toast is one accessibility element named by its message;
  - `AppSwitch` and `FormSelect` hide their visible label from screen readers, as `FormTextField` does, so it isn't heard twice.
- **Tokens.**
  - `layout.rowHeight` (`default` 56, `twoLine` 72, `compact` 44) and `layout.opacity` (`pressed` 0.8, `disabled` 0.5), from DESIGN_SYSTEM §9.
  - `AppCard` and `BottomSheet` follow the elevation rule (DESIGN_SYSTEM §5): a shadow in light mode; in dark mode the `surfaceElevated` colour and a border.
- **New dependency:** `expo-network` (`npx expo install`), the SDK's own reachability events. It replaces a third-party NetInfo package.

**Why:** Rules §3, §19, and §20. Every Phase-1 list, detail, and settings screen (P1-22 to P1-24) is composed from these parts. The offline rules are set once here, so no screen decides them on its own.

### D-082 · 2026-12-15 · Accepted — The remaining authentication screens (P1-22)

**Decision:**

- **Routes.**
  - Forgot password (`/forgot-password`) sits with sign-in in the signed-out `(auth)` group.
  - Reset password (`/reset-password`) and verify email (`/verify-email`) sit outside both groups. The emails' links (`emserp://…?token=`) must open whether or not someone is signed in on the device, and `(auth)` sends a signed-in user to Home.
  - The forced password change (`/change-password-required`) is behind sign-in. `ProtectedRoute` sends the user there while the bootstrap says `password_change_required`, and back to Home once it doesn't. Nothing else in the app opens until then. Home's notice about it is gone, since Home can no longer show while a change is required.
- **Reset password.**
  - A successful reset also wipes this device's session: the API has ended every session of the account.
  - The API answers an unknown, expired, or used link the same way (`auth.reset_token_invalid`), and the screen says so and offers a new link. A link without a token says the same without asking the API.
- **Verify email.**
  - The link is confirmed once, as the screen opens. A ref keeps React from sending it twice when it runs the effect twice in development.
  - A link that no longer works offers a new one to a signed-in user (`POST /me/email-verification`). A signed-out user is told to sign in for one.
  - Confirming refreshes the bootstrap.
- **Forgot password** shows the same answer whatever the API knows (SECURITY §3.6). Only a refusal such as the rate limit shows as an error.
- **Passwords in the app.**
  - The app checks only the API's floor and ceiling (10 to 128 characters) and that the two new passwords match.
  - The organization's policy (length, character classes, common words, reuse) stays the API's, and its messages appear on the field.
  - New-password fields use the system's `newPassword` content type, so iOS can offer a strong password.
- **Employee codes.** The sign-in field stays "Email or employee code". Whether codes work is an organization's setting (`auth.employee_id_login`), and before sign-in the app has no organization. The API resolves the code to its organization and refuses it there like an unknown account (D-074). A public endpoint for sign-in options would tell anyone which organizations accept codes, for little gain.
- **The language on sign-in** is a button with the other language's own name ("العربية", "English"). A change of direction asks first and restarts (D-078), through `useConfirm` now.
- **Shared pieces.**
  - `useApiForm` (`src/validation/`) is the form engine for screens that send to the API (Rule §14). It provides the Zod resolver, validation on blur and then on every change, and the API's field errors on their fields. Other errors appear above the button, and a hook can take one first, such as an expired link. Sign-in and MFA use it too.
  - `useConfirmSignOut` (`src/hooks/`) is shared by More and the forced change. Its texts moved from `more.signOut` to `signOut`.
  - In the auth feature:
    - `AuthFrame` is the frame of every screen around sign-in;
    - `NewPasswordFields` holds the new password typed twice;
    - `ChangePasswordForm` with `useChangePasswordForm` is exported for P1-23's security screen;
    - `useLinkToken` reads a link's token.
- **Tests.** `tests/utils/appRouter` renders the real routes from any URL, shared by the shell and the auth tests.

**Why:** SECURITY §3.5–§3.6 and Rules §14–§15. The links, the reset, and the forced change follow the API's rules exactly, so the app adds no path around them. One form engine keeps validation timing and error placement the same on every form.

---

### D-083 · 2026-12-15 · Accepted — Home's dashboard, the account's own screens, and step-up (P1-23)

**Decision:**

- **The account changes itself with `PATCH /me`.**
  - A user changes their phone, `preferred_locale`, `timezone`, and `theme_preference` (a new column: `light`, `dark`, or `system`, with a check constraint).
  - The name, the email, and the account's flags stay the administrator's: sending them is `unknown_field`.
  - The change carries the account's `version` (D-030) and is audited as `users.user.updated`.
  - Null clears a value, so the device's time zone or theme applies again.
  - The answer replaces the account in the cached bootstrap, so the next change carries the new version. A version conflict reloads the bootstrap.
- **Where each preference applies.**
  - **Appearance** is saved on the account and on the device. While someone is signed in, the account's value wins; before sign-in, the device's applies.
  - **Time zone:** the account's applies through `I18nProvider`'s `timeZone`, else the device's. The choices come from `GET /time-zones`: the canonical IANA names, UTC first, for any signed-in user. The app searches them on the device, since the list is short and fixed. Names are shown as IANA writes them, in Latin script, with underscores as spaces.
  - **Language:** the interface language stays per device, because changing direction restarts the app (D-008). Choosing it on Preferences first saves `preferred_locale`, which the API uses for emails; if saving fails, nothing changes. The button on sign-in changes only the device.
  - **Digits** stay on the device and are offered only in Arabic (Q-010).
- **Step-up.** One `StepUpProvider`, between `ToastProvider` and `AuthProvider`, runs every protected action.
  - On `403 reauthentication_required` it shows `StepUpSheet`: the password, or a code from the app when MFA is on.
  - It confirms through `POST /auth/reauthenticate`, then runs the action once more.
  - Closing the sheet rejects with `StepUpCancelledError`, which screens leave unsaid.
  - It guards new recovery codes, turning MFA off, and signing out every other device.
- **Setting up MFA.**
  - Steps: the password; then the key, opened in an authenticator app on the device by its `otpauth://` link, or typed by hand from groups of four; then a first code.
  - **No QR code.** The phone that would scan it is usually this one, and drawing one would add a dependency for little gain.
  - **Recovery codes** appear once. They can be saved through the system share sheet, and leave memory (`gcTime: 0`) when the user says they have saved them.
  - An account whose role needs MFA sees a notice on Home and on the setup screen.
- **Signed-in devices:** this device first, then the others by last activity. Signing out one other device asks first; signing out all the others also needs step-up.
- **Home is the dashboard system (Rule §4).**
  - **What decides what shows:** in Phase 1, Home renders an allowlist of widgets kept in app code (`features/home/constants/homeWidgets.ts`). Each shows when the user meets its requirement of permissions, a module, or a flag (`canShowWidget`). Those come from the bootstrap, so the server still decides who sees what. Server-defined widgets (`dashboard_widgets`) and choosing and ordering them come with Phase 10's `dashboard` module. Until then no administrator edits the set, so it is presentation.
  - **The widgets:**
    - my profile;
    - security: MFA, the email's verification, and the signed-in devices;
    - the organization's active users, departments, and employees, each counted only for those who may see that list (`limit=1&include_total=true&status=active`).
  - **No pending-invite count:** SCREEN_INVENTORY planned one, but Phase 1 has no invitations. Administrators create accounts with an initial password that must be changed, so the active employees take that place.
  - **States and layout:** each widget shows its own loading, and its error with Retry; one failing leaves the rest. The grid has one, two, or three columns by window size.
- **Navigation and More.**
  - Screens pushed over the tabs use the native stack header (`useStackHeader`): a back button and the title from `ScreenContainer`'s `title`.
  - More lists, in order:
    - the account;
    - the organization, as a switcher when there is more than one;
    - Settings (Preferences, Security);
    - the workspace and administration modules;
    - About;
    - sign-out.
  - The profile shows the account; only the phone is edited there.
- **Shared additions:**
  - components: `ListGroup`, `NoticeCard`, `DashboardGrid`, `DashboardWidget`, `StatCard`, `StepUpSheet`, and `SelectField`'s `row` variant, a settings row with its label;
  - `wholeListQuery`, for a list the API returns whole, shown in a `DataList`;
  - hooks: `useUpdateMeMutation` and `useStepUp`.
- **Tests:** `resetApp` also resets the device's preferences, so one test's language or theme never leaks into the next.

**Why:** SCREEN_INVENTORY §2, SECURITY §3.2 and §3.7, and Rules §4, §7, and §16. Each preference lives where it has an effect: the account for what the server sends, the device for what only this phone shows. One step-up provider gives every sensitive action the same confirmation, and the API stays the one that asks for it. Widgets filtered on the server's permissions satisfy Rule §4 now, without building a configuration surface no one can use yet.

---

### D-084 · 2026-12-15 · Accepted — The administration screens (P1-24)

**Decision:**

- **Where administration lives.**
  - More's Administration group is the administration home. It lists the modules the user may open, in registry order: users, access, organizations, audit, settings. There is no separate `/admin` screen.
  - Employees sit on Work (placement `work`, behind the `module.employees` flag): HR's record is everyday work, not administration.
- **Screen gating.**
  - Each screen hook works out `allowed` from the user's grant, and its queries run only when allowed (`enabled: allowed`).
  - A screen without the grant shows `AccessDeniedScreen` and sends nothing.
  - Actions appear only with their own grant. The API still decides every request (Rule §16).
- **Hubs and routes.**
  - The organization structure (`/admin/structure`), the audit trail (`/admin/audit`), and the organization's settings (`/admin/settings`) open on a hub (`HubScreen` with `useHubSections`) that lists only the sections the user may open.
  - Audit events are at `/admin/audit/events`.
  - Branches are at `/admin/branches`, not under an organization, because the API scopes them to the active organization.
  - Teams are under their department.
- **Members have no screen of their own.** Membership is derived (D-064): an account belongs to an organization through an employee record or a live role assignment. The users list shows the organization's members; a user's Roles screen and the employee form create memberships.
- **Shared layers, built once:**
  - **Data:** `resourceApi`, `resourceQueries`, `fetchAllPages`, and `RecordSource`.
  - **Screen shells:** `ListScreen`; `FormScreen`, whose `readOnly` option shows fields without Save; and `HubScreen`.
  - **Hooks:**
    - `useRecordForm`: a record's create-or-edit form, sent with its `version`;
    - `useStepUpMutation`: every administrator change goes through step-up, then refreshes the queries it touches;
    - `useLocalizedName`;
    - `useModuleTitle`, now in the shared hooks;
    - `useHubSections`.
  - **Theme:** `ThemePreview`.
- **Translations.** Each administration module keeps its own file (`locales/<lang>/<module>.json`), merged under the module's key in the one `common` namespace. A test keeps Arabic and English in step.
- **Access.**
  - **The permission editor:** permissions are grouped by module, with search. A newly granted permission starts at the narrowest reach, `own`. Saving sends the whole set with the role's version.
  - **Assignments:** granted at the organization, a branch, or a department; the project scope stays hidden until Phase 4.
  - **No validity dates yet.** The mobile app doesn't offer an assignment's `valid_from` or `valid_until`: assignments start now and last until revoked. The API accepts the dates, so a later screen can add them.
  - **Place names:** each assignment row looks up its place's name. The lists are short and cached.
- **Organization structure.**
  - Organizations are activated and deactivated, never deleted. Branches, departments, teams, and positions are also deleted; the API refuses a record still in use (409).
  - **Codes typed by hand:** an organization's country, currency, and time zone are typed as codes. The form checks their length and the API checks their values, because the API offers no list of countries or currencies yet. A picker comes with such a list (see IMPLEMENTATION_STATUS, Known Issues).
- **Employees.**
  - **Who sees what:** the directory needs `employees.directory.view`, the HR list `employees.view`.
  - **Actions:** suspend, reinstate, end employment (a date sheet), and delete (`employees.delete`).
  - **The form:** changing the department clears the team. The account link shows only with `users.view`.
- **Dates: `@react-native-community/datetimepicker` 9.2.1**, installed with `npx expo install`, the version SDK 58 pins.
  - **What it gives:** native date picking, with Android's dialog and iOS's inline calendar in a sheet (`DateField`, `FormDateField`).
  - **Why not build one:** a custom calendar would be a large widget, and hard to make accessible.
  - **Format:** calendar dates are `YYYY-MM-DD` and formatted in UTC, so they never shift by a day.
- **Audit (read-only).**
  - Lists run newest first.
  - **An event:** its changes appear field by field as before → after, and `[REDACTED]` stays as recorded.
  - **Verifying the chains** is offered only with an organization-wide or `all` grant, as the API requires. The result appears as a notice: intact, or where a chain breaks.
  - Security events carry a severity badge.
- **Settings.**
  - **Reading and changing:** `settings.view` reads each setting. Without the setting's own `manage` grant its fields are read-only and there is no Save.
  - **Effect:** every change refreshes the bootstrap, so navigation, flags, and colours follow at once.
  - **Modules:**
    - platform modules are always on;
    - a module whose flag is off is unavailable;
    - switching a module off is confirmed first.
  - **Feature flags:**
    - **Choices:** each flag has three for the organization: follow every organization's, on, or off. An `all` grant also sets the deployment's choice, or restores the built-in default.
    - **Names:** a flag is named by `settings.flags.names.<key>`. A module's flag is named after the module; an unknown flag shows its key.
  - **The password policy:**
    - it is saved whole, with step-up;
    - the form checks the API's ranges, copied from `account_policy`, so mistakes show sooner; the API checks them again;
    - Arabic-Indic digits are accepted.
  - **Branding:**
    - each colour is `#RRGGBB`, or empty for the app's own;
    - the preview draws samples in both appearances through `ThemePreview`, the theme the app itself would build;
    - the screen says which colour the theme would drop for low contrast, and in which appearance.

**Why:** SCREEN_INVENTORY §2, PERMISSIONS §4, MODULE_REGISTRY §3 and §4, and DESIGN_SYSTEM §6, together with Rules §3, §4, §5, §14, and §16. Some screens repeat a shape: lists, record forms, and hubs. Shared shells and a shared data layer keep those screens under the line limit and consistent. Gating queries on the grant means a user never triggers a request the API would refuse. The bootstrap stays the one source of what the app shows. The datetime picker is the one new dependency; Expo maintains it and pins its version.

---

### D-085 · 2026-12-15 · Accepted, owner review requested — Opt-in biometric unlock (P1-25)

**Decision:** SECURITY §3.8 is built with an **unlock item**: a small SecureStore item kept with `requireAuthentication`, bound to the device's enrolled biometrics. The refresh token stays in its own device-only item (D-005).

- **Why not the refresh token itself:**
  - The refresh token rotates at every renewal (D-025), at least every 15 minutes while the app is in use. Each rotation must be written to the device, or the next start reuses an old token and the API revokes the session.
  - On Android, writing an item with `requireAuthentication` shows the biometric prompt every time. It fails when the app isn't in the foreground. A protected refresh token would prompt at every renewal, and a renewal in the background would lose the new token.
  - On iOS, a protected item can be replaced without a prompt (delete, then add). One design for both platforms was chosen, so Android isn't a weaker variant.
- **What the unlock item gives:**
  - **At start**, the saved session is marked `biometricLock`. The app reads the unlock item (one prompt) before it uses the refresh token.
  - **An enrollment change** (a face or finger added or removed) makes the item unreadable on both platforms. The app then ends the session, and only a password sign-in can start another.
  - **Nothing else changes:** the API still checks every renewal and request. Biometrics are not a server factor.
  - **What it doesn't give:** on a jailbroken or rooted device, the refresh token at rest is protected by the device-only keychain class, not by the biometrics. **The owner is asked to confirm this trade-off**, or to choose protecting the token itself on iOS only.
- **Turning it on and off:**
  - It is offered on Security when the `auth.biometric_unlock` flag is on and the device has strong biometrics enrolled (`BIOMETRIC_STRONG`), which an authentication-bound key needs.
  - Turning it on is confirmed with the biometrics (`authenticateAsync`, no passcode fallback). Then the item is written, and the session marked.
  - Turning it off asks for nothing: the person already has the open app.
  - It belongs to the saved session. Signing out, a session that ends, and a new sign-in all remove the item.
- **At start:**
  - `/unlock` asks once as it opens, then on each press.
  - A cancelled or failed prompt keeps the session locked.
  - "Sign in with your password instead" forgets the saved session without using its token. The API ends that session when it goes idle, or it can be signed out from another device's session list.
  - Links to signed-in screens and to sign-in wait behind the lock.
  - Retrying after the API was out of reach doesn't ask for the biometrics again.
- **The organization's switch:** the flag can't be read before the session is unlocked. With the flag off, a device that turned unlock on drops it once the bootstrap says so.
- **Dependency:** `expo-local-authentication` ~58.0.3 (Expo SDK 58's version, installed with `npx expo install`). The ERP's stack has no other way to check enrolled biometrics or to confirm them. `NSFaceIDUsageDescription` is set through both plugins, in English and Arabic (`app.json` `locales`).

**Why:** SECURITY §3.8 and D-025, with a design that works on both platforms without prompting at every token rotation.

### D-086 · 2026-12-15 · Accepted — Mobile end-to-end tests at the Phase 1 gate (P1-26)

**Decision:** Maestro stays the choice for mobile end-to-end tests, run against an Expo development build. It is adopted when CI runs on GitHub, not at the Phase 1 gate. The gate's simulator walk-through was driven by temporary code that was never committed.

- **Why not now:**
  - Maestro's CLI is a third-party download that installs outside the repository. Its usage analytics, on by default, would send data from the development machine unless they are turned off. Both are the owner's call (CLAUDE.md: external data transfer).
  - Its flows earn their keep in CI on a macOS runner, and there is no GitHub repository yet.
- **The gate's walk-through:**
  - A small in-app poller took commands from a helper on `127.0.0.1`. It filled a screen's fields through the screen's own form, ran its submit, opened routes, and changed the language and theme through the preferences store.
  - The secrets came from files outside the repository, through the helper: the synthetic administrator's password, and the TOTP code computed when it was sent.
  - The code was added for the walk-through and removed before committing, as in P1-20 to P1-25.
  - It doesn't tap. The buttons, gestures, and dialogs on the path are covered by the Jest tests through the real routes.
- **When adopted:**
  - The flows go in `mobile/e2e/`, with credentials from CI secrets.
  - The app gets an end-to-end build profile.

**Why:** the gate needs evidence on the simulator now. A tool that taps needs the owner's approval to install, and CI to run in.

## Phase 2 Decisions (2026-12-15)

### D-087 · 2026-12-15 · Accepted — Outbox, worker, idempotency keys, and state machines (P2-01)

**Decision:**

- **State machines (D-034):** `StateMachine` in `shared/services/state_machine.py` declares each status column's transitions as (action, source statuses, target). `target(action, status)` returns the new status or raises `409 invalid_state_transition`. An undeclared action is a programming error. The employment statuses use it. A record with two statuses toggled by a pair of actions keeps `records.change_status`.
- **Outbox (ARCHITECTURE §6.4):**
  - A module declares its event types, each with a Pydantic payload model, on `registry.events`. Names are `<module>.<aggregate>.<verb>`. Another module registers handlers for a declared type.
  - `emit()` adds the event to the caller's transaction, with the request id. Payloads carry ids and minimal facts, never restricted data.
  - The dispatcher locks one due event at a time (`FOR UPDATE SKIP LOCKED`), runs all of its handlers in one savepoint, and marks it dispatched in the same commit. Handlers must be idempotent and must not commit.
  - A failing handler rolls back every handler's changes. The event is retried after 30 s, doubling up to an hour, and left `failed` after `OUTBOX_MAX_ATTEMPTS` (10). Only the exception's type is stored and logged.
  - An event type no installed module declares fails at once; a declared type without handlers is marked dispatched. Delivery is at least once, in no guaranteed order.
- **Worker:**
  - Celery 5.7.0 with Redis as the broker, on the `default` queue.
  - Beat polls the outbox every `OUTBOX_POLL_SECONDS` (5). A poll dispatches up to `OUTBOX_BATCH_SIZE` (100) events and starts another poll while batches come back full. The API never calls Celery to dispatch.
  - Beat also deletes dispatched events after `OUTBOX_RETENTION_DAYS` (7), daily, and expired idempotency keys, hourly.
  - Tasks keep no results.
  - Each task runs the same async services as the API, in its own event loop with its own engine (`asyncio.run`). This supersedes D-038's "sync in Celery": one code path, and no second, synchronous database driver.
- **Idempotency keys (D-030, API_CONVENTIONS §9):**
  - A POST under `/api/v1` that carries an `Idempotency-Key` runs in one transaction that its middleware opens and commits. The request's session joins it in savepoint mode, so a service's commit only releases a savepoint.
  - The middleware takes a transaction-scoped advisory lock on the key without waiting. Another request with the same key gets `409 request_in_progress` with `Retry-After: 1`.
  - Once the access rule has authorized the caller, it claims the key. A stored request with the same scope (user, method, route template, key) is replayed, with `Idempotent-Replayed: true`. If the new request differs from it, the answer is `409 idempotency_conflict`.
  - A 2xx response is stored in the same transaction as the route's changes. The client receives it only after that commit: the change and its stored response are kept together or not at all. Kept: the status, the JSON body, and `Location`. A failure stores nothing, so the client may retry with the same key.
  - The route's background tasks run as its response comes out, inside the transaction. Emails therefore wait on `IdempotencyContext.after_commit` and are sent once the client has the response, as without a key. A failed request or a replay sends none.
  - The transaction commits whatever the status, as a request without a key does. A route may still keep a record of a failure, such as a failed sign-in. Only an unhandled exception rolls it back.
  - The request hash is SHA-256 over the method, the concrete path, the sorted query, `X-Organization-ID`, and the exact body bytes, each length-prefixed. The client resends the same bytes on a retry.
  - Each POST route publishes `x-idempotency`:
    - `optional` is the default.
    - `required` is for routes that add `require_idempotency_key`; a request without a key gets `400 malformed_request`.
    - `unsupported` is for public routes, and for routes whose request or response carries credentials, which add `idempotency_unsupported`. These are user creation (initial password), password change, TOTP enrollment and confirmation, recovery-code replacement, and re-authentication.
  - A test finds credential fields in every POST route's OpenAPI schema and fails when such a route takes a key.
- **New dependencies:** `celery[redis]==5.7.0`, with kombu 5.7.0, whose Redis transport accepts redis-py 6.4 to 8.x; it is the stack's Celery (Rule §1). Also `celery-types==0.26.0`, a development-only type-stub package, so mypy stays strict.

**Why:** Phase 2's approvals, notifications, and numbering need events that are stored with the change that causes them, and retries that never repeat a posting. Running the claim, the route, and the stored response in one transaction is what makes a key safe across a crash. Storing the claim separately, after the commit, would leave a window in which a retry runs twice.

### D-088 · 2026-12-15 · Accepted — Document numbering as built (P2-02)

**Decision:**

- **Types in code:** each module declares the documents it numbers on `registry.numbering`: a code such as `approvals.request`, a default format, and whether it is **gapless** (legally numbered, such as invoices and journal entries).
- **Format:** a prefix, then the counter zero-padded to 1–12 digits. The prefix holds letters, digits, `-`, `/`, `_`, `.`, and the date tokens `{YYYY}`, `{YY}`, `{MM}`, and `{FY}`, at most 30 characters.
- **Periods:** the counter restarts never, each calendar year, or each fiscal year. The fiscal year comes from the organization's first fiscal month and is named by the year it starts in: with a July start, 30 June 2026 falls in `FY2025`. A restarting counter needs its period in the prefix, or numbers would repeat. Finance's fiscal-year table (P2-09) may later take over this calculation.
- **Organizations:** each may replace a type's format with its own (`document_sequences`). Without one, the type's default applies. The reset policy is fixed once a number has been issued. A new prefix or padding is safe, because the counter keeps rising within its period.
- **Allocation:** `settings.interface.allocate_number(session, type, organization_id, on)` runs one upsert on `document_sequence_counters` in the document's own transaction. The row stays locked until that transaction ends, so documents of the same type wait for each other, and a rollback gives the number back. No sequence skips numbers because of a failure, gapless or not. Services take the number as late as they can, just before writing the document.
- **Gapless types** also refuse a skipped number when an administrator sets the next one, except before the period's first number, to continue a series begun elsewhere. The module that owns a gapless document never deletes one that has a number; it voids or reverses it.
- **Next number:** an administrator may move the counter of today's period forward, never back to an issued number.
- **API:** `GET /document-sequences`, `GET` and `PUT /document-sequences/{document_type}`, and `POST /document-sequences/{document_type}/actions/set-next-number`. Reading needs `settings.view`, changing needs `settings.sequences.manage`, and both need organization-wide grants. The migration grants the new permission to `super_admin` (`all`) and `it_admin` (`organization`).
- **Audit:** format changes and an administrator's change of the next number are audited. Taking a number is not, because the numbered document is.
- `fiscal_year_id` from the Phase 0 sketch is replaced by the period key, because fiscal years arrive only in P2-09.
- Journal entries are numbered per journal (ACCOUNTING_RULES I-10), and journals are data, not code. P2-09 adds a series key under the type for that, such as the journal's code.

**Why:** One shared, gapless way to number documents, as Requirements §6 and ACCOUNTING_RULES I-10 ask. Allocating in the document's own transaction is what makes numbers gapless. A separate, already-committed counter would skip a number whenever a document failed. The cost is that documents of one type are created one at a time, which suits EMS's volumes.

### D-089 · 2026-12-15 · Accepted — The approval engine as built (P2-03)

**Decision:**

- **Registrations in code:** a module declares the records it sends for approval on `registry.approvals`: an entity type such as `procurement.purchase_request`, the hook that hears every outcome, and the **facts** that conditions may test (decimal, string, choice, id, or boolean). Every type also has the built-in facts `amount` (with `currency_code`), `requester_branch_id`, and `requester_department_id`. Resolvers are registered the same way. The engine's own have no prefix: `direct_manager`, `manager_level`, `department_head`, `role_in_scope`, and `specific_user`. Other modules prefix theirs, as in `projects.project_manager`.
- **Versions:** a workflow has at most one draft and one published version. Publishing freezes the draft and retires the published one. A request stays on the version it was submitted under, through returns and resubmissions.
- **Stages:** steps that share `step_order` form a stage and run side by side, all `all` or all `any`. Phase 0's `parallel_group` column is not used. Each applicable step gets one task per eligible approver, and one approval settles the step. An `all` stage moves on when every step is settled. An `any` stage moves on at its first approval. A rejection or a return ends the review, and the other open tasks are cancelled.
- **Conditions** are JSON data, never code: a comparison of one fact with a constant, or `all`, `any`, or `not` of conditions. They are limited to 4 levels, 20 comparisons, 10 branches, and 50 list values, and checked against the entity type's facts when saved. Evaluation uses three-valued logic. A missing fact, or an amount in another currency than the condition's, is **unknown**, and a step whose condition is unknown still applies: missing data never skips an approval.
- **Eligibility (SoD-01):** an approver is an active internal account that belongs to the organization and is neither the requester nor the preparer. This holds for every task, delegation, reassignment, and escalation, and the requester is refused even when acting as a delegate (`403 self_approval_forbidden`). A step that finds nobody gets one **unassigned task**, which a workflow administrator assigns (`reassign`). No one holds two open tasks of one request.
- **Delegation:** a standing delegation (`approval_delegations`) lets the delegate act on the delegator's tasks while it runs. Both people are recorded, and a delegation is not passed on to the delegate's own delegate. A single task can also be handed over with `delegate`. Anyone may delegate their own tasks, and `approvals.delegations.manage` covers other people's.
- **Escalation:** beat runs `approvals.escalate_overdue` every 15 minutes. It uses a new kernel registry, `registry.scheduled_jobs`, through one generic worker task, `jobs.run`. An overdue task escalates once: `notify` emits `approvals.task.overdue`, and `reassign_to_manager` hands the task to the approver's line manager with a new deadline, or notifies when there is no eligible manager. The job skips requests that an approver holds at that moment (`SKIP LOCKED`), and commits in batches of 100.
- **Atomicity:** every transition locks the instance row, then its tasks, so two approvers never both decide a stage. Submissions take an advisory lock per record, and a partial unique index allows one review at a time per record. The owning module's hook runs in the same transaction.
- **API:**
  - Decisions are made only at `/approval-tasks/{id}/actions/{approve|reject|return|delegate|comment}` (`approvals.tasks.act`, which the `employee` template grants). Reject and return need a reason.
  - Task actions take no `version`: the task's own state machine refuses a second decision (`409`). An `Idempotency-Key` stays optional.
  - Someone else's task looks missing (`404`).
  - Oversight is `/workflow-instances` (`approvals.requests.view`, scoped by the requester's reach).
  - Administration is `/workflow-definitions`, `/workflow-versions`, and `/approval-catalog` (`approvals.workflows.view` and `.manage`). Changes need organization-wide grants.
  - Delegations are `/approval-delegations`.
  - A request's amount is sent as the new shared `Money` object, `{"amount": "1250.5000", "currency": "EGP"}` (API_CONVENTIONS §10), which later money fields reuse.
- **Events** carry ids only: `approvals.task.assigned`, `approvals.task.overdue`, and `approvals.instance.{approved,rejected,returned,cancelled}`. Every table is audited.
- **Module flag:** `module.approvals` is off until the Phase 2 gate, like every Phase 1–2 module flag (MODULE_REGISTRY §5).
- **Deferred to P2-04:** request types, dynamic forms, generic requests, and `approval_delegations.request_type_id`. Until then, the owning module names the workflow when it submits. **As built:** D-090.
- **Bootstrap** now lists only the permissions of installed modules, as well as leaving out those of switched-off ones.

**Why:** Requirements §20, D-021, PERMISSIONS SoD-01, and Rule §12. Data-only conditions and code-registered resolvers keep administrators from running code (Rule §4). Treating unknown as "applies" fails safe. Locking the instance makes every decision atomic, as CLAUDE.md requires for approval transitions.

### D-090 · 2026-12-15 · Accepted — Request types, dynamic forms, and generic requests as built (P2-04)

**Decision:**

- **Forms** are `form_definitions` with `form_versions`, versioned like workflows: at most one draft and one published version; publishing retires the published one. A version's `schema` (JSONB) holds `{"sections": [...]}`: up to 10 sections of up to 50 fields. A published version has at least one section.
- **Allowlisted field types:** `text` (`max_length`, `multiline`), `email`, `phone`, `number` (`min`, `max`, `decimals`), `currency` (`currencies`, `min`, `max`, `is_amount`), `date`, `time`, `date_range`, `select` (`searchable`), `multi_select` (`max_items`), `radio` (up to 10 options), `checkbox`, `switch`, `employee`, and `department`. Every field has a key and an English or Arabic label. Any other type or setting is refused when saved. `file` came with documents (P2-06, D-092); `project` comes with projects (Phase 5). There is never a password field.
- **Form rules:** `visible_when` and `required_when` use the step-condition language (D-089) over **earlier** fields only. Text, email and phone are tested as strings, numbers as decimals, select and radio as choices, checkboxes and switches as booleans, and people and departments as ids. Other types can't be tested. Unlike a step, a form treats **unknown** as no: an unknown condition neither shows nor requires a field. A hidden field's value is dropped, never stored. The keys `amount` and `currency_code` are reserved, and one field at most may be the request's amount.
- **Values** are checked by the server on every save (`422` at `values.<key>[.part]`): a draft may be partial, and a submission must be complete. A required checkbox or switch must be on. Decimals travel as strings, and floats are refused. An amount is never negative and has at most its currency's minor units. People and departments must be active in the organization.
- **Request types** (`request_types`) name the entity type they raise, the workflow that routes it, and, for the generic request `approvals.generic_request`, the form. A module's own record type has no form here. The workflow must route the same entity type. The **catalog** (`/request-catalog`) lists the active types whose workflow is active and published and, for a generic type, whose form is active and published.
- **Generic requests** (`generic_requests`) keep the form version they were drafted under. The first submission numbers them (`REQ-{YYYY}-00001`, yearly, through `allocate_number`, D-088). Their statuses are `draft`, `in_review`, `returned`, `approved`, `rejected`, and `cancelled`. Editing is allowed while a draft or returned, and deleting only while a draft. They are the requester's own: someone else's looks missing (`404`). Approvers see a request's values and form on the task (`TaskRead.generic_request`) and overseers on the instance.
- **Routing:** the generic request's facts add `request_type`, the request type's code, so **one workflow can route several request types** differently. Its amount is the form's amount field.
- **Delegation by request type:** `approval_delegations.request_type_id` limits a standing delegation to one request type's tasks. `workflow_instances.request_type_id` records each request's type, from `ApprovalSubject.request_type_id`.
- **Availability:** a draft can't be submitted once its type is unavailable (`409 approvals.request_type_unavailable`). A returned request may still be resubmitted, because its approval is under way.
- **Locking:** a request is locked after its open approval instance, in the same order as an approver's decision, so the two never deadlock.
- **Permissions** (all unscoped): `approvals.requests.create` (the `employee` template), `approvals.request_types.manage`, and `approvals.forms.manage`. Reading forms and request types uses `approvals.workflows.view`. Changes need organization-wide grants, like workflow changes.
- **Contract:** form models have one JSON schema for reading and writing, and a form condition reads back as stored, like a step's. The recursive condition schemas are now named `Condition-Input` and `Condition-Output` (with `AllOf`, `AnyOf`, and `NotOf`), because forms return conditions too. The JSON on the wire is unchanged, and the app used none of the old names.
- **Mobile:** `DynamicForm` renders a published version with the shared form controls. The app checks the definition with Zod first and leaves out a field of a type it doesn't know. It evaluates conditions as the server does, with exact decimal comparisons, and validates values before sending. The server's checks remain the authority.
- **Deferred:** names for chosen people and departments in a request's values (P2-10); limiting a request type to an audience; a module's own record types reading their request type (Phase 3); and `file` and `project` fields.

**Why:** Rule §14 (one dynamic-form engine with allowlisted types), Rule §4 (configuration is data the server validates, never code), D-026 (JSONB only for configurable forms), and the Phase 2 acceptance criterion that one workflow routes three request types. Treating unknown as no in forms is safe, because the server still decides what a submission needs; treating it as "applies" in steps stays safe for approvals.

### D-091 · 2026-12-15 · Accepted — Notifications and live updates as built (P2-05)

**Decision:**

- **Types are declared in code.** A module declares which of its events tell whom with `registry.add_notification_types`. The type's `describe` names the recipients, the record, and the values its text shows. The `notifications` module sets the sink that records them, so modules raise notifications without importing it, and the approvals module works without it.
- **Texts** live in the declaring module's catalogs, under `notifications.<module>.<name>`. `title` and `body` may use the values and are shown only in the app, after sign-in. `preview` never uses them and is all that email and push carry, so no record content leaves the app (requirements §22, SECURITY §7). A notification stores its type and values, not its text, so the app shows it in the reader's current language.
- **Links** are app routes fixed in code (`app_links.py`), with at most the record's id in them: never user input, a host, or a query. A record type can have its own route (`ApprovableType.link`), so a decision about another module's record opens that module's screen, or none.
- **Recording** happens in the outbox handler, at most once per event, type, and recipient. Recipients must be active accounts that belong to the event's organization. Nothing is recorded while the module is off there, or for a type the organization turned off.
- **Channels.** The app always keeps the notification. Email and push each need the organization's flag (`notifications.email`, `notifications.push`), the organization's setting for the type, and the user's choice, which is on by default and applies in every organization. A `mandatory` type ignores the user's choice, and neither it nor its email can be turned off.
- **Push is off (Q-018).** `notifications.push` defaults to off and no gateway is built in: devices can be registered, and a push delivery without a gateway is `suppressed`. Nothing is sent to an outside service until the owner chooses a gateway.
- **Delivery** is a job that runs every minute. It sends one delivery per transaction (`SKIP LOCKED`), with the outbox's backoff and 8 attempts. It is at least once: a crash between sending and committing sends again. A delivery with nowhere to go, such as to a suspended account, is `suppressed`. Only an error's type is stored and logged, never an address.
- **Devices** belong to the sign-in session that registered them. Push goes only to devices whose session is live, so signing out stops it. A token registered again by another account moves to that account. Registration takes no `Idempotency-Key`, because its stored response would hold the token.
- **Own records need no permission.** `require_membership("<module>")` is a new access rule for a user's own records in a module: any member of the active organization, while the module is on there, once any required password change is done. OpenAPI shows it as `x-access: member`. Required MFA that isn't set up yet doesn't block it, because these are self-service rights (PERMISSIONS §3).
- **`notifications.types.manage`** replaces the planned `settings.notification_types.manage`, because the settings belong to this module. It is unscoped and needs an organization-wide grant. `super_admin` and `it_admin` hold it.
- **Live updates (D-033).** A handler leaves live messages on the session (`publish_after_commit`), and the dispatcher publishes them on Redis after the commit, one channel per user. The socket at `/api/v1/ws` authenticates with its first message, checks the token again every minute and when it expires, and closes when the session ends, the account is suspended, or a password change is required. It sends ids and codes only. Today the only message is `notification.created`.
- **Approval notifications** (six types):

  | Type | Tells | Opens |
  |---|---|---|
  | `approvals.task_assigned` | the approver, and those who act for them through a running delegation | the task |
  | `approvals.task_overdue` (high) | the same people | the task |
  | `approvals.task_unassigned` (high) | whoever may administer workflows in the whole organization, when an overdue task has no approver | the unassigned tasks |
  | `approvals.request_approved`, `…_rejected`, `…_returned` | the requester | the record |

  A notice that is out of date when it is dispatched, such as about a task already decided or handed over, tells nobody. The requester and the preparer are never told to approve their own request.
- **Account emails stay where they are** (password reset, email verification, password changed), on the request's background tasks, without retries. Their links carry one-time tokens, which must never be stored, and the outbox would store them. This closes D-067's "Later" item.
- **Retention:** a notification is deleted a year after it was read. Unread ones stay.
- **Deferred:**
  - notifications about an account rather than an organization's record: temporary locks, refresh-token reuse (D-063), and alerts to administrators about high-severity security events (D-073). They need a notification without an organization. The owner is asked at the Phase 2 gate whether they come before it.
  - telling an administrator as soon as a task is created without an approver. Today they hear once it is overdue.
  - live messages from HTTP routes, and a limit on socket connections (`4429`)
  - the screens, the app's live client, and its push token (P2-10)

**Why:** Requirements §22 (de-duplication, preferences, no confidential previews), Rule §12 (one notification system for every module), D-033, and Q-018. Keeping the type and values instead of rendered text lets one notification be read in either language. Recording inside the outbox's transaction means a notification exists exactly when its event was handled.

### D-092 · 2026-12-15 · Accepted — Files and documents as built (P2-06)

**Decision:**

*Files (kernel, for every module):*

- **The API never carries a file's bytes to or from the app.** It signs URLs that last 5 minutes. An upload URL takes exactly one type and size. A download is always an attachment.
- **Quarantine, inspect, keep.** Completing an upload reads the bytes back from the quarantine, inspects them, and writes the inspected bytes to their permanent key. So a later `PUT` on a URL that is still valid changes nothing. Storage itself clears the quarantine after a day.
- **The content decides the type**, not the name or the declared type. An Office file must be what it says and carry no macros. An image is decoded and encoded again, which drops its metadata, such as where a photo was taken. The answer to a refused file is `422 file_rejected` with the reason, and it is a security event.
- **A module declares what uploads are for** (`registry.files.add_purposes`, with the allowed types) and **who may read its records' files** (`add_owner`, with a `MayRead`). A file belongs to at most one record. Only the person who uploaded it can give it to one. Until then only they can read it.
- **Every download URL handed out is recorded** in `file_downloads`, for every file, not only confidential ones.
- **The malware scan** is optional per organization (`documents.malware_scan`, off) and **fails closed**: without a working scanner, files stay `pending_scan` and can't be downloaded. An infected file is refused first and its bytes deleted then, so a storage failure can't stop the scan for everyone else.
- **Cleanup:** a file its record gives up, and an upload no record took within a day, are deleted by a daily job: the bytes first, then the row.
- **Storage** is reached only through the S3 API, with `boto3` in threads. The production server stays an open deployment choice (R-019). When storage is down, the answer is `503 service_unavailable`.

*Documents:*

- **Numbers:** every document gets one when it is created (`DOC-{YYYY}-00001`, yearly). Approvals and notifications show the number, never a title, which may be confidential.
- **Levels:** `internal`, `confidential`, `restricted`. A document is as strict as the stricter of its own level and its folder's. A folder is never less strict than its parent. Raising a folder raises those inside it; lowering one opens only itself.
- **Who reads a document:** its owner, always. Anyone else needs its owner in reach of their `documents.view` and of the permission for its level (`documents.confidential.view`, or `documents.restricted.view`, which covers both). Whoever is asked to approve it may read it while the approval is in progress, whatever its level and without any documents permission: the routing chose them.
- **Folders, categories, and retention policies are the organization's setup,** so changing them needs an organization-wide grant. A narrow grant of `documents.update` or `documents.delete` does allow changes, to the documents it reaches.
- **Owner:** whoever creates the document. It can be changed only to an active member whom the caller's `documents.update` covers.
- **Versions** are only added. A new version of an approved or rejected document makes it a draft again, because the decision was about the version before.
- **Approval** uses the one engine. The organization sets up a request type for documents. Steps can test `confidentiality` and `category`. Neither the person who submits a document nor the one who uploaded the current version can approve it.
- **Retention:** each organization writes its own policies; none is built in (Q-007). The period counts from the upload of the current version, and until it ends the document can't be deleted. Then, once: `review` tells the owner, `archive` archives it, and `delete` archives it and deletes it for good 30 days later. Restoring it, giving it a new version, or changing its policy in between stops the deletion. Changing a policy's period or action starts over for its documents, so nothing is deleted on an old notice. Documents in approval wait.
- **Expiry:** the owner is reminded `remind_days_before` the date, once per date.
- **Notices** go to the owner, or, once the owner has left, to whoever manages retention in the whole organization.
- **No `Idempotency-Key` on upload sessions:** the stored response would hold the signed URL.

*Forms (D-090):*

- **`file` is an allowlisted field type**, with `max_files` (1 to 10, by default 1). Its value is a list of file ids, uploaded for `approvals.attachment`. Conditions can't test it.
- Saving a request makes the named files its files, and gives up those it no longer names. Deleting a draft gives them all up.
- A request's files can be read by its requester, by whoever has a task of its approval (also after deciding), and by those who oversee the requester's approvals once it is sent.
- The request's detail lists its files with their names, so an approver sees what is attached.

**Deviations from the Phase 0 plan:** `document_links` waits for the first module that attaches library documents to its records (Phase 3). Folders have no type or owner, and tags are an array on the document. `documents.approve` is not a permission, because the workflow decides who approves. `documents.export` waits for the shared export service.

**Deferred:** the organization's logo (P1-14's branding), HEIC photos (the app converts them), searching inside a folder and its subfolders, previews (P2-10), and the module's screens (P2-10).

**Extra dependencies:** `boto3` (the S3 API, with `types-boto3-s3` for type checking), and `Pillow` (decoding and encoding images).

**Why:** SECURITY §11, requirements §19, Rule §12 (one upload service for every module), and Rule §16 (private buckets, safe uploads). Writing the inspected bytes ourselves closes the gap between checking a file and keeping it. Failing closed is the only safe answer when a scan was asked for.

### D-093 · 2026-12-15 · Accepted — The calendar as built (P2-07)

*Work calendars:*

- **A work calendar** says which weekdays an organization works, and from when to when. A weekday without hours is a day off. Nothing is built in: each organization enters its own week and holidays (A-003).
- **The first calendar is the default,** and applies to every branch without one of its own. Another can be made the default. The default can't be deleted (`409 calendar.default_calendar`).
- **A branch uses one calendar at most.** `work_calendar_branches` links them, in place of the sketch's `branch_id`, so one calendar can serve several branches.
- **Time zone:** a calendar can have its own. Without one, the organization's applies.
- **Holidays** belong to a calendar, run up to 31 days, and may overlap. A half day is a single day. Two can't start on the same day in one calendar.
- **Changes** to calendars and holidays need an organization-wide grant, and run one at a time in each organization, under an advisory lock.
- **Working time** is one calculation for every module: `calendar.interface.work_schedule` for a branch and a range of days, and `GET /calendar-days` (up to 366 days). It gives each day's hours, holidays, and how much of it is worked (1, a half, or 0). A day covered by several holidays is off once. Without a calendar there is no answer, rather than a guess.

*Events:*

- **Types:** `company`, `department`, `meeting`, `deadline`. **Audience** (`visibility`): the organization, one department with those under it, or only the people invited.
- **Who sees an event:** its audience, its organizer, and whoever is invited, also after declining. A holder of `calendar.events.manage` also sees the departments' events in reach. A meeting that only its invitees see stays theirs: no permission opens it.
- **Who changes one:** its organizer, while they hold `calendar.events.create`, and holders of `calendar.events.manage` for the audience in reach. A manager never changes a private meeting.
- **The scope of `calendar.events.create` is the audience somebody may address.** With `own`, they can invite people, but not post to a department or to everyone.
- **All-day events are dates.** Their `starts_at` and `ends_at` are midnights in the organization's time zone, worked out when the event is saved, so one query finds both kinds. If the organization changes its time zone later, the dates stay and the midnights don't move.
- **Invitations:** up to 200 active members. A new time asks everyone again. A new place is announced but keeps the answers. An answer doesn't change the event's version.
- **Events are cancelled, never deleted,** so whoever planned for one still finds it. A past event can't be cancelled or answered (`409 calendar.event_over`).
- **Notifications:** invited, no longer invited, moved, cancelled, and coming up. Only people who haven't declined hear of changes. Email and push name no event. The reminder sends no email by default, because it is due within minutes.
- **The reminder job** runs every minute and reminds once per start, so an event that moves is reminded of again.

**Deferred:** linking an event to another module's record (`entity_type`, `entity_id`: Phase 4, with tender deadlines), repeating events, rooms, outside calendars (Q-032), and the module's screens (P2-10).

**Why:** attendance, leave, and service levels all need the same working-day arithmetic, so it lives below them. Requirements §22 ask for company events, meetings, and reminders.

### D-094 · 2026-12-15 · Accepted — Global search as built (P2-08)

- **No index table.** The Phase 0 sketch had a `search_index` filled through the outbox. It would have been a second copy of every title, late by a few seconds, with permissions of its own to keep in step. Instead, each searchable table has a generated `search_text` column with a trigram index, and search runs each module's own list query. **What search finds is exactly what the caller may open.**
- **A module registers a source** (`registry.search.add_sources`): the record type, the app's route to one, the statement of its own list for this caller, and how a record shows. Sources so far:

| Source | Found by | Who finds it |
|---|---|---|
| `employees.employee` | Names, work email | `employees.directory.view`. Current employees only, as in the directory. |
| `documents.document` | Number, title | Whoever may read the document, with its confidentiality level |
| `approvals.generic_request` | Number | Its requester |
| `calendar.event` | Title, place | Whoever sees the event |

- **An employee code is never searched,** because people also sign in with it (D-063), and the directory doesn't show it.
- **`GET /search`** takes 2 to 100 characters. Every word, up to eight, must be somewhere in the record, in any order. `entity_type` narrows the types, and `limit` is at most 50 (20 by default).
- **Order:** whole words before the starts of words, and those before their middles; then the record the query covers more of; then the newest. Similarity is comparable between modules, so the results mix.
- **No next page.** `has_more` says whether some were left out. Paging through a ranking that changes with each edit would repeat and skip records, and each module's list has the rest.
- **A module that is off finds nothing,** and so does a missing permission. Neither is an error.
- **Normalization is PostgreSQL's `normalize_search`** (DATABASE_SCHEMA §13), on both sides of every comparison. The `q` of every list uses it too, which settles API_CONVENTIONS §6. A list's `q` still matches as one piece.
- **Results come in the caller's language,** or the other one where a record has only that.
- **`module.search`** stays off until the Phase 2 gate. The module has no table and no permission.

**Deferred:** the text inside documents; synonyms and spelling mistakes; the codes and names of organization structures, which have their own lists; and the screen (P2-10).

**Considered:** PostgreSQL full-text search. It has no Arabic stemming worth relying on for names and numbers, and it matches only from the start of a word, while people search for the middle of a document number.

### D-095 · 2026-12-15 · Accepted — Finance structures and the ledger as built (P2-09)

*Around the ledger:*

- **Cost centers** belong to `organizations`, as a tree like the departments. Each department can name its usual one. The tree code moved to the kernel (`app/shared/services/tree.py`), which departments, cost centers, and accounts share.
- **Number series:** a document type may have a counter per series, with `{SERIES}` in its format. Each journal is a series, so its entries are numbered without gaps on their own (I-10): `GEN-2027-00001`. This replaces the per-journal numbering that D-088 left for later.
- **Currencies:** the list now holds the 153 that are legal tender, and only the first five are on. `GET /currencies` is open to everyone signed in. Switching one on or off needs `settings.currencies.manage` at `all`, because every organization shares the list. An organization's base currency can't be switched off.
- **Minor units come from ISO 4217** (the `iso4217` package, at development time only), not from CLDR as D-055 had it. CLDR gives the digits people usually write, which for some currencies differs from the digits they have.
- **Decimals in requests are strings** (`DecimalText`). A JSON number is refused, because it has already been through a binary float (I-3).

*Structures:*

- **Every grant of finance is organization-wide,** for reading too: a ledger makes no sense in part. A narrower grant is refused.
- **Accounts:** one type for a whole branch of the tree, fixed at creation. Only leaves are postable, and a postable account has a subtype that fits its type. Once a line uses an account, drafts included, whether it is postable and its currency are fixed. An account that a role stands for, or with active accounts under it, can't be deactivated.
- **Account roles** (ACCOUNTING_RULES §2) are mapped one by one. A posting that names a role without an account is refused; the others go through. Requiring all 31 first would have kept an organization without inventory from posting a salary.
- **Journals:** the first of a type is its default, where other modules' postings of that type go. A default can't be deactivated or deleted: make another one the default first. A journal's code is fixed once an entry is numbered with it.
- **Fiscal years** have twelve monthly periods, from the organization's start month, and the name document numbers use (`FY2027`). A year can be deleted while nothing was posted into it and no period is locked. Locking and unlocking a period need step-up.
- **Exchange rates:** one per currency and day, as what one unit is worth in the base currency. Entered by hand.

*The ledger:*

- **One way in:** manual entries and other modules' postings end in the same service, which follows ACCOUNTING_RULES §3 step by step.
- **The database holds the rules too.** Triggers refuse an entry that doesn't start as a draft, posting one that doesn't balance or whose period isn't open, any change of a posted entry but to `reversed`, any change of its lines, and emptying the tables. They stop the application's own role, so a defect in the code can't damage the ledger.
- **Rounding:** each line is rounded on its own, half up. Where the lines of one currency balance, their converted amounts must as well, so the last line of that currency that can take the difference does. A line may convert to zero and still says which side it is on.
- **Dual control (SoD-02):** whoever prepared an entry can't post it above the organization's amount. **Until an organization sets an amount, they can't post it at all.** The amount itself is the owner's to choose (Q-006).
- **Only its preparer edits a draft.** Otherwise one person could put figures into a colleague's draft and post it, which is what SoD-02 keeps apart. Anyone who may create entries may delete a draft.
- **Reversals** need a permission of their own, which the accountant doesn't hold. A reversal swaps the sides at the rates of the original. It takes the original's date while that period is open, today's otherwise, or a later date that is asked for. It works after an account or a journal went out of use. A reversal isn't itself reversed: post the entry again.
- **Other modules' entries are corrected where they come from** (`409 finance.has_source`). Reversed by hand, their document would still say it is posted.
- **Other modules** declare what they post on `registry.postings`, under the name in ACCOUNTING_RULES §5; a test compares the two. `finance.interface.post` gives one entry per document and kind, however often and from however many transactions it is asked. It never commits.
- **Analytic accounts and partners** are other modules' records as the ledger knows them. Their modules keep them up to date through the interface; people only read them here.
- **`module.finance`** stays off until the Phase 2 gate.

**The synthetic seed** has a labelled chart of accounts with every role mapped, a journal of each type, this year's periods, cost centers, and an accountant, since posting takes two people. It has no exchange rate and no tax rate.

**Deferred to Phase 7:** tax codes, closing a year for good, reconciliation, receivable and payable accounts per partner, importing rates, opening balances, and reports. **To P2-10:** the screens.

**Considered:**

- *A deferred constraint trigger for the balance* (the Phase 0 sketch). An ordinary trigger at the moment of posting is enough, since no line can change after it. It also reports the fault where it happens.
- *Keeping the currency and the rate on the entry.* One entry can then hold only one currency, and a transfer between two bank accounts needs two.

### D-096 · 2026-12-15 · Accepted — The Phase 2 screens as built (P2-10)

**Decision:** every Phase 2 module has its screens, over the shared shells (D-084), and the API tells them what they need to show.

*What the API adds:*

- **People in an approval read it** with its whole history: the requester, whoever prepared the record, and its approvers, past ones included. Before, `GET /workflow-instances/{id}` needed `approvals.requests.view`, so a requester couldn't see why a request was returned. The list stays for oversight.
- **Names beside ids:** actions, tasks, delegations, and a workflow's `specific_user` steps name their people (`actor`, `on_behalf_of`, `target`, `delegated_from`, `delegator`, `delegate`, `approver`) instead of giving ids. A request has `names` for the people and departments its values choose. An approver who can't open those records still reads who and what was chosen.
- **`cancellable_in_review`** on an approval, so the app offers Withdraw only where the workflow allows it.
- **`GET /approval-tasks/pending-count`** for the Requests tab's badge.
- **The approval catalogue lists the organization's roles,** for a `role_in_scope` step. Whoever sets up workflows needn't hold `access.roles.view`.
- **The staff directory** can be filtered to people with an account, because only they can be given a task or a delegation.

*The app, in general:*

- **An action keeps its `Idempotency-Key` until it works** (`useActionKey`). Sending the same thing again after a timeout carries the same key, so the API runs it once; anything else gets a new one.
- **The API's first detail is shown** in toasts and form errors (`apiProblemMessage`), not only its general message: "Debits are 10 EGP and credits are 9 EGP" says more than "The entry doesn't balance".
- **Links from the API open only allowlisted screens** (`appLinks.ts`), with a record's id and nothing else. A notification or search result whose link the app doesn't know is shown, but opens nothing.
- **The live connection** runs while the app is in the foreground, online, and signed in. A message only refetches the lists it may have changed. A lost connection returns by itself after growing, randomized waits, and one that was closed, such as in the background, refetches those lists once it is back; a revoked session or a refused message ends it.
- **Tabs:** Requests and Notifications show while their module is on and the user may open it, with the number waiting. Notifications and search need no permission.
- **Lists of set-up records** (branches, cost centers, categories, accounts, …) share one list, one outline, one row, and one set of status actions.

*Files:*

- **Three Expo packages,** each the platform's own way: `expo-document-picker` (the device's files), `expo-image-picker` (photos and the camera), and `expo-file-system` (uploads with progress, and the copy that is opened). React Native has none of these built in.
- **Files upload when they are chosen,** straight to storage, and the form sends their ids. One still on its way or failed stops the form.
- **A file opens in the system's own viewer.** There is no preview screen: it would need a renderer for each type. The app keeps one opened file at a time, in its cache, and wipes it at sign-out and at the next file (SECURITY §15).

*Module by module:*

- **Requests:** saving a draft always comes before submitting it, so a refused submission leaves the draft. Delegations are for whole days in the user's time zone.
- **Documents:** the browser shows one folder at a time. A search or a status looks through every document the user may read, wherever it is.
- **Calendar:** weeks start on Sunday. The audiences offered follow the reach of the user's grant. An event's empty end date means the same day. A new work calendar has no working days, hours, or holidays filled in, because they are the organization's to give (A-003); switching a day on copies the hours of the one before.
- **Search:** from two characters, as the API asks.
- **Settings** is one hub in groups, and opens for whoever may open any of its sections.

*Workflows and forms* (constrained on the phone, SCREEN_INVENTORY §6):

- **A step's place is chosen by its neighbours** ("after Finance", "beside Finance"). The app numbers the stages itself.
- **Conditions are rows** of a fact, a comparison, and a value, joined by all or any. A stored condition the rows can't show, such as a nested one, is kept as it is and said to be there.
- **Keys of fields, sections, and options come from their English label,** and never change afterwards, because stored values use them. A field's type is fixed too.
- **Move earlier and Move later,** instead of dragging, which screen readers and long lists make hard.
- **A form's preview** uses the real `DynamicForm`, without sending files or anything else.
- **The last save wins on a draft,** as in the API (D-089).

*Finance:*

- **An entry's lines are edited one at a time;** the others are rows, marked when something is missing. A new line takes the last one's currency.
- **Totals are added up exactly** (`BigInt` in ten-thousandths), never as floats. A difference shows only when all lines share one currency: in several, only their worth in the base currency must agree, and the API works that out when the entry is posted.
- **Saving makes a draft; posting is a separate, confirmed action** on the entry. While the organization has no dual-control amount, the preparer sees that somebody else must post it, instead of a button that would fail.
- **Analytic accounts and partners** on a line are kept but not offered, because no module records any yet.
- **Nothing is filled in on a finance record** but today's date on an entry or a rate, and the base currency on a first line.

**Considered:**

- *A preview screen for documents* (planned in Phase 0). The system's viewer opens PDFs, images, and Office files already, with zoom and sharing.
- *Dragging steps and fields into order.* It needs a gesture library and a second way for screen readers; the two buttons serve both.
- *A typed stage number for a workflow's step.* Two steps on one number run side by side, which nothing on a form would say.

**Deferred:** integrations have no API yet, so no screen; tax codes come with their records (Phase 7); registering the device for push waits for a gateway (Q-018); choosing analytic accounts and partners comes with the first module that records them.

### D-097 · 2026-12-16 · Accepted — The app on a device, as the Phase 2 gate found it (P2-11)

**Decision:** the gate's walk-through looked at more than 60 screens on the simulator, in both languages. What it showed is now a rule of the shared layer, so no screen has to remember it.

- **A row's facts in one line go through `joinDetails`** (`@/localization`). Intl's Arabic dates carry direction marks, so a date next to a Latin name or a number was read in pieces ("152026/12/"). Each part is isolated, and the line runs the way the app does. All 42 lines that were joined by hand now use it.
- **`AppTextInput` sets the side its text starts on.** iOS keeps `textAlign: 'auto'` on the left in a right-to-left app. Codes, emails, and numbers still read left to right, and start under their label like the rest.
- **`FilterBar` opens at its first chip** right to left, and is as high as its chips.
- **iOS is told the language the user chose** (`useNativeLanguage`, the `AppleLanguages` setting that iOS's own per-app language uses). The system's own parts take their direction and words from it, not from React Native's layout flags: on a phone in another language, the date picker's month ran left to right in the Arabic app.
  - It counts from the app's next start, which a change of direction needs anyway (D-078). Once a build can reload itself, the pickers will still wait for the app to be closed and opened.
  - Somebody who never chose a language goes on following the device.
- **Money always shows the decimals of its currency.** The API sends four; a typed amount may have none.
- **The button that does more than save says so** (`FormScreen`'s `saveLabel`), such as "Reverse", which posts an entry.
- **An empty file is refused on the device,** with a reason.

**The wrong amount:** the journal entry's screen took a line's base debit, or else its base credit. The API sends zero for the side a line isn't on, so a credit in another currency read "EGP 0.00". The ledger, the API, and the totals were right. The app's test data had left that zero out, which is why no test saw it; the fixtures now send what the API sends.

**How the walk-through was driven:** by temporary code in a copy of the app, as in D-086, never committed. This time it pressed the screens' own buttons and typed into their own fields, found by their accessibility labels, so it also showed that those labels are there.

### D-098 · 2026-12-16 · Accepted — What Phase 1 left for Phase 2 (P2-11)

Four technical points were set aside for Phase 2 and were in none of its items.

- **The nightly check of the audit chains (D-073): built.** The job `audit.verify_chains` recomputes every organization's chain, and the deployment's, once a day.
  - A break is a critical security event, as in the check on demand. It is also logged to `ems.security` as soon as it is found: some tampering, such as a chain's head moved back, leaves a chain that takes no further event, the alarm's own included.
  - Each chain has a transaction of its own. One that can't be checked is logged, and hides no other.
  - **Fixed with it:** the chain's head was read in a statement before its events. An event written in between made an intact chain look broken. They are now read in one statement.
- **`on_behalf_of_user_id` and `workflow_instance_id` on audit events: not added.** Every approval action is a record of its own, and its audit event already holds both in `changes`. Two columns that are empty on every other event would say nothing more.
- **PostgreSQL row-level security: not now; looked at again before the portals (Phase 9).**
  - *What it would add:* a query that forgot its organization would return nothing, instead of another organization's rows.
  - *What guards that today:* the repositories' scopes, composite foreign keys that keep links inside one organization, and tests that try every endpoint from another organization.
  - *What it costs:* the organization must be set again in every transaction, also after a commit in the middle of a request. And much of the system rightly reads several organizations: permission grants, memberships, group-wide roles, the outbox, and every scheduled job. Each needs a way around the policies, chosen by the same code the policies are there to check.
  - *Why Phase 9:* outsiders then read the same tables for the first time. Policies can be added by a migration at any time, without changing a table.
- **Detecting bursts of permission denials: waits for security alerts.** Denials are logged. An alarm needs somebody to tell, and notifications that belong to no organization are a question for the owner at this gate (D-091).

### D-099 · 2026-12-16 · Accepted — The Phase 3 plan and the defaults it uses (P3-01)

- **Order.** Each module gets its API, then its screens, instead of every screen at the end as in Phase 2. People can try attendance before leave is built. The employee profile comes first because attendance, leave, and timesheets read it; the offline store comes just before check-in, the first screen that needs it.
- **Open questions, answered with their written defaults** (PROJECT_CONTEXT §6) until the owner says otherwise:
  - **Q-013:** EMS's employees come in through an import with validation (P3-13).
  - **Q-015:** timesheets use activity codes and cost centers until projects exist.
  - **Q-019:** location at check-in is off by default, and biometric devices come later.
  - **Q-029:** national IDs and bank account numbers are encrypted by the application. This closes SECURITY's open decision on field-level encryption.
- **Nothing statutory is built in.** Leave days, notice periods, probation, and overtime rates are each organization's to enter. The app suggests none, and claims no compliance.
- **Salaries stay in payroll.** `employee_compensations` (Phase 7) holds them, effective-dated. A salary on the contract now would be a second copy to keep right. `employees.salary.view` is therefore dropped from the catalogue in favour of `payroll.compensation.view`.
- **The new modules' flags** (`attendance`, `leave`, `timesheets`, `employee_services`, `communication`) start off until the owner signs Phase 3 off. `employees` has been on since Phase 1, so its new parts are protected by their permissions.

### D-100 · 2026-12-16 · Accepted — Contracts, personal details, and onboarding (P3-01)

**Contracts**

- **The type of employment is the contract's,** not the employee's: it changes when the terms do. The types are each organization's own list (`employment_types`), and a type can require a contract to name its last day.
- **Two last days.** `ends_on` is the day agreed, and `ended_on` the day it ended if that was sooner. Both are kept, because "ended early" is a fact of its own.
- **An employee's contracts never overlap,** so on any day there is at most one. New terms start the day after the old ones end. The service says so in the user's language, and an exclusion constraint holds it in the database.
- **None outlasts the employment.** Ending the employment ends the contract in force the same day. A contract that would start later is in the way: HR deletes it first. Somebody reinstated gets a new contract.
- **Changes to one employee's contracts wait for each other** and for the end of the employment, on the employee's row.
- **No salary** (D-099), and no suggested probation or notice period.

**Personal details and emergency contacts**

- **Kept apart from the employee's record,** in tables and permissions of their own. The audit trail records that they changed and never their values.
- **The national ID is sealed** with `DATA_ENCRYPTION_KEYS` (D-069) and bound to its employee. This is the owner's question Q-029 with its written default.
  - The details only say whether there is one. Not even its last digits are shown: beside a date of birth they leave few numbers to guess from.
  - `GET /employees/{id}/national-id` gives it out, under a permission of its own, and each time is in the audit trail.
  - *What it costs:* it can't be searched, and two employees with the same number aren't noticed. A keyed hash beside it could do both, if HR needs it.
  - If its key is lost, the number answers `409` and can be typed in again. Nothing else is affected.
- **Who reads what** follows the role matrix (PERMISSIONS §6.2): `hr_officer` manages contracts and gets no restricted permission, and neither does `department_manager`. Both are for the owner to confirm at the gate.

**What is kept of a request is now a keyed hash** (changes D-087). `idempotency_keys` held a plain SHA-256 of the request's body for a day. Onboarding's body has a national ID in it, and everything else in that body can be read in the database, so whoever had a copy of it could try numbers until the hash matched. The hash is now an HMAC with a key derived from `DATA_ENCRYPTION_KEYS`; every key in the ring is tried, so a rotation doesn't break a retry.

**Onboarding** (`POST /employee-onboardings`) adds the employee, the first contract, the personal details, and the contacts in one transaction.

- It needs every permission those steps need one by one: `employees.create`, `employees.contracts.manage`, and, only when the request has them, `employees.personal_details.manage` for the details and contacts.
- An error names the field as it was sent, such as `contract.ends_on`.
- The event `employees.employee.onboarded` carries the employee's id and nothing else.

**Files of the HR record** (P3-02) will belong to it through the kernel's file service (D-092), so `document_links` goes on waiting for a module that attaches library documents.

**Shared code it added:** `CatalogService`, for any list an organization keeps with a code, names, and a status (leave types and activity codes are next); `RecordRepository`, moved out of `finance`; `AccessContext.acting_under`; and `errors_under`.

### D-101 · 2026-12-16 · Accepted — Bank accounts, certificates, skills, files, and one's own profile (P3-02)

**Bank accounts**

- **The number is sealed like the national ID** (D-100) and bound to its row. Lists show its last four characters, and nothing of a number under eight characters. `GET …/bank-accounts/{id}/number` gives it out under `employees.bank_accounts.view`, and each time is in the audit trail. The audit trail has no values of the others either: not the bank, not the holder.
- **A number never changes.** Another number is another account, so payroll can always name the one it paid (Phase 7).
- **One account is primary as long as there are any:** the first, until another is made so. It can't be removed while there are others. A partial unique index holds it in the database.
- **An IBAN is checked by its own check digits** (ISO 13616), so a mistyped one is refused. Any other number is taken as typed. No bank is asked, and no country's format is assumed.
- *Not built:* telling anyone that an account was added or changed. A second person's approval is planned for suppliers' bank details (SoD-09), not for employees'. Both are worth deciding before payroll pays anybody (Phase 7).

**Qualifications, certificates, experience, and skills**

- **They are part of the everyday record:** `employees.view` reads them and `employees.update` changes them. A permission of their own would have had the same holders.
- **Specializations and skills are one list** the organization keeps (`skills`, with a kind), under `employees.skills.manage`. An employee has each one once, with a level if somebody rated it.

**Files**

- **They belong to the record through the file service** (D-092), not through `document_links`: a contract's, a qualification's, and a certificate's papers (up to ten; images and PDFs), and the employee's photo.
- **A file is as open as its record.** The papers of a contract need `employees.contracts.view`, and the others `employees.view`. Whoever sees a person in the directory sees their photo. So `employees.documents.view` is dropped from the proposed catalogue.
- **Nothing medical is kept,** so `employees.medical.view` is dropped too. A module that needs it, such as sick leave, will bring its own permission.
- **`file_ids` is a column of the record,** so a change of its papers has a version and is audited. The files themselves stay the file service's.

**One's own profile** (`/me/employee-profile`)

- **It needs no permission.** Everyone reads what HR keeps about them, and changes their private contact details and emergency contacts. The rest is HR's to change.
- **The national ID and the account numbers stay covered here too,** and there is no way to uncover one's own: whoever picks up an unlocked phone can't copy them.
- It is there while the person is employed. A member of the organization who is no employee gets `404`.

**Reminders** before a contract, a probation, or a certificate ends

- **Each record says how many days before** (30 unless changed, at most 365). It is a default of the app and no statutory period.
- **Once per last day,** by a daily job. A new last day is a new reminder. Nobody is reminded of a day that is past, of somebody who has left, or of a contract that was ended early or that another one follows.
- **The end of a contract or a probation tells whoever manages contracts,** and neither the employee nor their manager, who sees no contracts. Whether they should hear of it is for the owner to confirm at the gate.
- **A certificate tells the employee and whoever keeps the records.**
- The app's text names the person and the day. Email and push name neither.

**Shared code it added:** `PartService`, for what an employee has a few of. The error `employees.too_many_emergency_contacts` became `employees.list_full`, for every such list; no released client knows the old one.

### D-102 · 2026-12-16 · Accepted — The screens of the HR profile (P3-03)

**One page, in tabs**

- **Record, Contracts, Personal, Career.** A tab is there only for whoever may open something in it, and its part is read when the tab is opened, not before. So opening an employee never loads their private details on the way.
- **A link can name the tab** (`?tab=contracts`). The reminders use it: HR's open the employee's contracts or certificates, and one's own certificate opens one's own record. Their paths (`/directory/{id}/contracts`, `/directory/{id}/career`, `/profile/employment/career`) are in the app's allowlist. An older app doesn't know them and opens nothing.
- **One's own record uses the same tabs and cards,** from one request, with only the contact details and the emergency contacts to change.
- **Every part has the same kind of form** (`usePartForm`). The API has no page for a single part, so the form takes it from the list it stands in.

**The numbers the profile keeps back**

- **The national ID and an account number are shown only when asked for.** The app says first that each time is recorded, then shows the number in a sheet. It is in no cache. Closing the sheet forgets it, and so does leaving the app, because the app switcher keeps a picture of the screen.
- **One's own record has no such button** (D-101).
- **The form never shows a recorded national ID.** It says that there is one. Left empty, the number stays; typing replaces it; a switch removes it.
- *Not built:* blocking screenshots. SECURITY §15 leaves it to an organization's setting, which comes with the payslips (Phase 7).

**Onboarding in steps**

- **The employee, the contract, the personal details, the emergency contacts.** Each step is the form that part has anyway, and Next checks it. Nothing is sent until the last step sends it all as one request (D-100).
- **What the API finds wrong goes to its own step:** the app opens the first step with an error, and the errors stand on their fields.
- **Without `employees.personal_details.manage`** there are two steps, and nothing personal is asked or sent. Without `employees.contracts.manage`, "New employee" opens the plain employee form, as before.
- **Nothing is kept on the device.** A half-filled form holds a national ID, and restricted data is never stored there (SECURITY §7). Leaving with something entered asks first, whichever way one leaves.

**Photos**

- **Only on the person's own page.** Lists keep the initials: each photo would need a signed URL of its own, and the API records every URL it hands out.
- **Kept by no cache.** Storage now answers every signed download with `Cache-Control: private, no-store`, and the app asks for the photo afresh. React Native's own `Image` does this, so no image library was added.
- **A photo that can't be shown gives way to the initials:** one still being checked, refused, or expired.
- **Saving an employee doesn't send an unchanged photo again.** Otherwise one the virus check refused since would stop every other change. Papers that were refused are left out on the next save for the same reason.

**Codes people copy have no invisible marks.** `LtrText` wraps a value in Unicode isolates, and copying it copied those too: an authenticator's key, the recovery codes, and now an IBAN would have been pasted with characters other apps refuse. A `selectable` value is shown without them.

**What the simulator showed, and every form now has**

- **The first field found wrong comes into view,** as DESIGN_SYSTEM §9 asks. Only text inputs can take the focus, so when a choice or a date further down was missing, Save and Next did nothing anybody could see. Each field's frame now registers with React Hook Form and asks the screen to scroll to it. The API's error that names no field does the same. The scroll jumps, with no animation, so there is nothing to turn off for reduced motion.
- **Done on the date sheet takes the day it shows.** The calendar on iOS marks today while nothing is chosen, and tapping a marked day reports nothing. So "joined today" couldn't be entered without picking another day first. Close still leaves the field empty.
- **A long value in a field ends in an ellipsis.** iOS broke an email at its hyphen and showed the first half as if it were all of it.

**Shared code it added:** `FormFieldAnchor`, `FormProblem`, and `useBringIntoView`; `StepsScreen` with `ProgressIndicator`; `useDiscardGuard`; `useDeleteAction`, for a record that can only be deleted; `goBack` with a fallback; `useFileUrl`; `photoId` on `AppAvatar` and `IdentityHeader`; and the form checks several features had each written for themselves (`@/validation/choices`, `codes`, `uploads`).

### D-103 · 2026-12-16 · Accepted — Work schedules, shifts, and business locations (P3-04)

Nothing here is statutory: no working time, break, or rest period is built in or checked (D-099). Each organization enters its own.

**What decides a day, in this order**

1. **What somebody was given for that day:** another shift, or a day off. It also comes before a holiday, because somebody asked for it.
2. **Their schedule,** if they have one on that day.
3. **The work calendar of their branch.** So an office that works the same week needs no schedules at all.

Without any of them the day's `kind` is null, and nothing is guessed. Only days of their employment are answered. A holiday of the work calendar is always shown, also to whoever works through it.

**Shifts and schedules**

- **A shift is hours on one day,** and belongs to the day it begins on. An end that isn't later than the start is the next day's, so 20:00 to 08:00 is one night and 08:00 to 08:00 is 24 hours.
- **A schedule is a cycle that repeats:** a week, or 1 to 112 days from a day 1 that it names. Each day of it has a shift and a work mode (`office`, `remote`, `site`), or is off.
- **Crews share one rota.** Each person's `cycle_offset` says how many days ahead of it they are, so four crews need one schedule and not four.
- **Shifts of neighbouring days never overlap.** This is checked when a schedule changes and when a shift's hours do, also from the cycle's last day to its first.
- **Holidays are off unless the schedule says otherwise** (`follows_holidays`). A plant that works around the clock turns it off.
- **Times are local.** The hours are in the schedule's time zone, or the work calendar's, or the organization's. A night in which the clocks change has 11 or 13 hours.
- **Changing a shift or a schedule changes it for everybody who has it,** for past days too. P3-05 therefore keeps the expected hours with each day's attendance. For new hours from a given day, there is a new shift or schedule.

**Who works what**

- **A new schedule takes the place of the one before,** on its days only. The earlier one ends the day before, and goes on afterwards if the new one is for some days. Up to 200 people get it at once, all of them or nobody.
- **One given for good never ends what is planned for later:** `409 attendance.later_assignment` names the people. Giving it until that day works.
- **A correction (`PATCH`) moves nothing else:** `409 attendance.assignment_overlap`.
- **A shift given for some days** lasts at most 31, so that a lasting change is a schedule. There is no `PATCH`: to change one, give another.
- **Not checked:** whether a shift given for a day overlaps the one of the day before or after, or the last shift of one schedule the first of the next. Whoever plans it may be about to change that day too. So two planned days can share an hour, and P3-05 must decide which of them a check-in belongs to.
- **Two exclusion constraints** hold in the database that nobody has two schedules, or two given shifts, on one day. Changes to the setup of one organization wait for each other on one advisory lock, taken before any row is locked.

**Business locations** belong to `organizations`, because they are part of its structure: an office of a branch, or a client's site of no branch.

- The coordinates have six decimals and travel as decimal strings. They come with a radius of 20 to 5000 meters, all three or none.
- **Nothing compares anybody's position with them yet.** That is P3-05, behind `attendance.location_check`, and only at check-in and check-out.
- A branch stays active while it has active locations, and a location while somebody who is still employed is to work there.
- Whoever has `organizations.view` sees them. A narrow grant shows those of its branches and those of no branch.

**Access** (PERMISSIONS §5.1). `attendance.view` shows the days of the employees its scope reaches. `attendance.schedules.manage` needs an organization-wide grant, like every change (D-072), and by default only `hr_manager` has it. One's own days need no permission (`GET /me/work-days`).

**For the owner at the gate:** whether `hr_officer` should assign schedules too, whether department managers should plan their own people's shifts, and whether somebody should be told when their schedule changes. Nobody is told today.

**Shared code it added:** `CatalogService` has one place to override for entries with rules or parts of their own (`_write`); `Period` and `period_of`, for a range of days in a query; `ClockTime`, `ClockTimeRead`, and `Day` field types; and `employees_in`, `of_employees_in`, and `employed_from` in the interface of `employees`, for any module that keeps records about employees.

### D-104 · 2026-12-16 · Accepted — Checking in and out, corrections, and overtime (P3-05)

**Context:** P3-05 records what people worked. The plan it is compared with is D-103's. What it is worth is payroll's, and no rate or legal limit is built in (D-099).

**Records and stays**

- **A record** (`attendance_records`) is one employee's day. It keeps the plan as it was when the day was recorded, so a shift changed later makes nobody late afterwards.
- **A stay** (`attendance_stays`) runs from a check-in to its check-out. There can be several a day.
- **Nothing recorded is edited or deleted.** A correction gives the day stays of its own, and the ones before name the correction that took their place.
- An exclusion constraint keeps anybody from being in two places at once.

**Which day a check-in belongs to**

1. The shift under way. Of two at once, the one that began later.
2. Or else the shift that begins within the next four hours.
3. Or else the date it is there.

So somebody on nights who checks in at 01:00 is late for yesterday's shift, and not early for tonight's. A day stays open until the latest of: the end of its date, 12 hours after the planned end, and 16 hours after the last check-in. After that only a correction completes it.

**Checking in and out**

- Nobody needs a permission for it, and nobody does it for somebody else.
- Both need an `Idempotency-Key`, because a phone that was offline sends them until it hears they arrived.
- A phone may say when it happened (`occurred_at`): up to two minutes ahead counts as now, and nothing older than `offline_hours` is taken. When the server heard of it is kept beside it.
- Coming again without having checked out closes the earlier day as `incomplete`.
- A check-out may still arrive for a day that was closed meanwhile, if it happened in time.

**What a day comes to**

| Figure | Rule |
|---|---|
| Worked | Every stay, less the shift's break for whoever was there for more than half of the shift. Time out during the shift counts towards the break first. |
| Late, left early | Against the planned hours, only on a whole working day. Within the grace it counts as nothing; beyond it, all of it counts. |
| Extra | Worked beyond the planned time, so staying on first makes up for being late. On a day off or a holiday, all of it. |
| Status | `open`, `present`, `incomplete` (never checked out), `absent`, or `off` |

**Absences** are recorded only once the organization chooses the day they count from (`absences_from`). An hourly job records one when somebody was to work, the day is over, and nothing was recorded. It looks back three days and skips whoever is suspended. The system doesn't keep since when somebody is suspended, so looking further back could make a reinstated employee absent for those days. Days it didn't see show in the report as *not recorded*, and never as absences.

**The location check** (`attendance.location_check`, off by default; R-010)

- Off, whatever a phone sends is ignored. On, `GET /me/attendance` tells the app whether the location is `asked` for or `required`, and it is asked for at check-in and check-out only.
- **The position is compared and thrown away.** Kept are whether it was inside a business location, which one, and how far from the nearest one it was otherwise.
- A phone's own doubt, up to 100 meters, is given to the person. One that doubts more is `unknown`, not outside.
- With `location_required`, nobody checks in elsewhere, except on a day planned as remote. **Nobody is ever kept from checking out.**

**Corrections and overtime** go through the approval engine (D-089) as `attendance.correction` and `attendance.overtime_request`. Without a request type for them, nobody can ask: `409 attendance.approval_unavailable`.

- A correction names all the stays the day should have, only once the day is over, and at most `correction_days` back. One day has one open request.
- `attendance.records.manage` enters attendance directly, such as for somebody without a phone. It counts at once and is kept as a correction, with its reason. **Never for oneself.**
- Overtime is asked for up to 31 days ahead, or afterwards. What counts is what was approved, as far as it was worked beyond the plan. Once the day is closed, nobody asks for more than that.

**Reading.** `attendance.view` shows the days, the board of a date, and the report of at most 31 days, all for the employees in reach. `POST /attendance-days/actions/recalculate` reads the plan of recorded days again, such as after a holiday that was declared late.

**Told:** the employee who didn't check out, once the day is closed. Their manager isn't told and sees it on the board.

**For the owner at the gate:** who needn't check in at all (such as the chief executive: today their schedule decides), and whether the break should be deducted the way it is. Nothing here claims to follow a labour law.

**Shared code it added:** `available_types` and `chosen_type` in the interface of `approvals`, with `RecordApproval`, which documents use too; `employed_page`, `employed_during`, and `employee_account` in that of `employees`; `mapped_locations` in that of `organizations`; `checked_period`, for a range of days in a body; and `ListQueryDependency(besides=…)`, for a list whose route reads parameters of its own, such as the date of the board. A cursor belongs to those too.

### D-105 · 2026-12-16 · Accepted — Working without a network (P3-06)

**Context:** Rule §21 allows offline work for approved workflows only. In Phase 3 these are checking in and out (P3-07) and draft timesheets (P3-11). P3-06 builds what they stand on, in `src/offline`.

**The store**

- `expo-sqlite` with SQLCipher, switched on in `app.json`. It is part of the native app, so a development build has to be made again. A build without SQLCipher stores nothing, and the app works online only.
- The key is 256 random bits, made on the device and kept in SecureStore with `WHEN_UNLOCKED_THIS_DEVICE_ONLY`. A backup holds the file, and not the key.
- **The store opens only for a session.** Every end of a session deletes the key, then the file, and so does a start that finds no session. A new session wipes first, so nothing of an earlier one is left.
- If the key is lost or the file is damaged, nobody can read what is in it any more, and an empty store takes its place. For any other reason the store can't be opened, nothing is deleted.

**Answers kept for later**

- A query is kept only if its options say so (`KEPT_OFFLINE`). Restricted data is never marked: salaries, national IDs, bank accounts (SECURITY §7).
- They come back when the app opens, as old as they are, so they are asked for again as soon as there is a network.
- They belong to one organization and one version of the app, and last **7 days**. Whether somebody may still read a record can't be checked without a network, so it isn't assumed for longer. One that the API refuses (`403`, `404`) is forgotten at once.

**Opening the app without a network**

- The bootstrap is kept. With it, the app opens although the session can't be renewed. Without it, it says that it can't reach the server, as before.
- If the API is slow, the app waits 5 seconds and then opens with what it kept.
- The first request that gets through renews the session. If the API rejects it, the session ends and everything is wiped. A suspended person can therefore read what their device kept until it reaches the API again, and nothing new.
- Biometric unlock still comes first.

**The queue of changes**

- `sendOrKeep` stores a change, then sends it. It has an `Idempotency-Key` and is sent byte for byte the same until the API answers. The API remembers a key for 24 hours; a workflow that may send later needs a rule of its own against doubles, as checking in has (D-104).
- **In order:** changes of one kind (`lane`) go one after the other. One that waits holds its lane, not the others.
- **When:** at once, on reconnecting, when the app returns to the foreground, and after 30 seconds, then twice as long each time, up to 15 minutes. `Retry-After` is respected. Nothing is sent while the app is closed.

| The API's answer | What happens |
|---|---|
| None, or a timeout | It waits, and nothing else is tried now |
| `5xx`, `429`, `401`, `426`, `request_in_progress`, a password change or second step required | It waits, and so does its lane |
| `409 version_conflict` | The user chooses: keep what is there now, or send theirs based on the latest version |
| Any other refusal | While the user is still on the form, it is an error like any other. Otherwise the change stays, with the API's reason, to be sent again or removed |

**What the user sees.** `ConnectionBanner` takes the place of `OfflineBanner` at the top of every screen. It says how many changes wait or weren't accepted, and opens the list of them (`/sync`). A change on its way for the first time isn't counted, so a good connection shows nothing.

**Signing out with changes that weren't sent:** the app tries once more, then says how many would be lost. A session that ends by itself loses them too, because SECURITY §15 wipes the device; the sign-in screen then says how many.

**Changing the organization** now stops the requests under way first. An answer for the old one could otherwise have been kept for the new one.

*Not built until a workflow needs them:* drafts (P3-11), and files waiting to be uploaded.

### D-106 · 2026-12-17 · Accepted — The attendance screens (P3-07)

**Context.** The screens for D-103 and D-104, on the offline foundation of D-105: checking in and out, one's own days, corrections, overtime, the team's board and report, and the set-up.

**Checking in and out**

- The check-in is sent with the phone's own time at the moment the button was pressed, not when it arrives. Without a network it is kept and sent later (`sendOrKeep`, lane `attendance`), so a check-in and its check-out arrive in their order. Until then the card shows where the user stands, and says that this is only on the device.
- Without a network and without any earlier answer, both buttons are offered, and the API decides once it is reached.
- **The location** is asked for only when the API says that the organization compares it. The card says so before the button is pressed. It is read once, waits 15 seconds at most, and is never kept or logged. A check-in that waits for the network holds its position in the encrypted queue until it is sent.
- Where the location is required and can't be read, a check-in stops with the reason, and the way to the phone's settings if it isn't allowed. A check-out always goes through.
- `expo-location` reads it, with the foreground permission only. The Android and iOS background permissions are switched off in `app.json`. It is part of the native app, so a development build has to be made again.
- Somebody still checked in from a day before can check out, or check in for today.

**Corrections and overtime**

- One form serves a correction, a returned correction, and HR's own entry for somebody else.
- **Times are never filled in from the plan.** A correction starts from what was recorded, or else empty, because it says when somebody was really there.
- Only clock times are entered. The dates follow from them: a time that isn't later than the one before it is on the next day, and a night shift decides the date of the first one, as in the API. The form shows a date where it isn't the day itself.
- "New correction" leads to one's own days, as a correction is always of one day. A day is corrected once it is over.
- Whoever may not see the organization's structure isn't asked for a place of work.

**The team**

- The board shows one day, and the report one month. Both can be narrowed to a department by whoever may see the departments.
- A planned day that is over with nothing recorded says "Not recorded", and not "Absent": only the organization's own rule records absences (D-104).

**The set-up**

- A work schedule is entered as a week, or as a cycle of runs of days that are alike, such as four on and four off. The API's numbered days are made from those.
- A weekday that is switched on takes the shift of the day before it.
- Another shift for some days isn't changed: it is taken away, or another one given.
- A place of work takes its coordinates in one field, as a map app copies them.
- The settings say something about the location only where the organization asks for it.

**Everyone has the module.** `attendance` needs no permission to open (MODULE_REGISTRY), because everyone checks in. An account without an employee sees only what its permissions open.

### D-107 · 2026-12-17 · Accepted — Leave: rules, a ledger, and requests (P3-08)

**Context.** Requirements §9 ask for leave types, balances, accrual, requests, approval, and a team calendar. Nothing statutory is built in (D-099): every number below is an organization's own, and the app suggests none.

**Types**

- A type says whether it is paid (for payroll, later), whether it has a balance, whether it counts working days or calendar days, and whether half days are allowed.
- A type may be taken off another type's balance as well, such as casual leave that counts against annual leave. The other type must have a balance and stand alone, so nothing is passed on twice.
- Whether it has a balance, what it counts, and what it is taken off are set once, as it is created. Changing them later would make the ledger wrong. Another way of counting is another type.

**Policies**

- A policy holds a type's rules from one day to another: how many days by length of service, when they are given, what carries over, how long carried days last, notice, backdating, the longest leave, the waiting period, and when a document is needed.
- It is the organization's, or one branch's. A branch's own comes first. The employee's current branch decides.
- A new policy ends the one before it the day before. Two never share a day (an exclusion constraint).
- **The past stays.** A policy can't begin before the current leave year. One that was in force before it can only be given a last day. Anything from this year on can still change, and the balances follow.

**The leave year** begins in a month the organization chooses, January unless it says otherwise. The month is fixed once the ledger has an entry.

**The ledger**

- A balance is the sum of its entries up to the end of the current leave year, and is kept nowhere else. Entries are only added. A database trigger refuses to change or delete one.
- There are four kinds: accrual, usage, expiry, and adjustment.
- **Accrual.** A month is worth a twelfth of the year's days, by the rule and the length of service at the month's end, and in proportion for a month partly worked. Days are given monthly, as the month ends, or yearly, as the leave year begins. They are rounded to the hundredth on the running total, so twelve months come to exactly the year's days.
- **Expiry.** On the first day of a leave year, whatever is left over the carryover expires. Days that were carried can lapse some months later. Leave uses carried days first.
- **Settling.** A job compares the ledger with what it should say, and adds the difference. Running it twice adds nothing, and a day it missed is made up for. A changed policy does the same at once, through the outbox, some employees at a time.
- **Closing.** The last leave year stays open until the job has completed it for everyone. Then it is never rated again, whatever becomes of its policies or of somebody's branch.
- Nothing expires once somebody has left. What becomes of their days is for payroll (Phase 7).

**Requests**

- They go through the approval engine, with the facts `days`, `leave_type_id`, `is_paid`, and `notice_days` for its conditions.
- Days are counted by the employee's own schedule or work calendar, holidays included, through `attendance`. A half day is a morning or an afternoon.
- **A balance must hold until the end.** A request is refused if its days, with everything approved or still to be decided, would take the balance below nothing on any later day. Days that will have been given by then count.
- The same is checked again as it is approved, under the employee's lock. Notice, backdating, the waiting period, and the document aren't asked again: they were about asking.
- A leave that lasts into the next leave year is taken from both, each for its own days.
- The preview runs the same assessment and returns the same refusal, so the screen never works anything out itself.
- Approval takes the days off the balance and tells attendance (D-104), in one transaction. Attendance then expects nobody.

**Cancelling**

- Before the decision, as the workflow allows. Once approved, by the employee until it begins. From then on only by HR, with a reason, and no further back than the last leave year.
- The ledger gets an entry with the opposite sign, and attendance expects the employee again.

**HR**

- HR can enter leave for somebody else, such as after a call in the morning. It counts at once, and the employee is told. The balance and the overlap still count; the policy's conditions on asking don't.
- HR can adjust a balance, within the current leave year and up to today, with a reason that the employee sees. It may go below nothing. This is also how balances from before the system are entered.
- Nobody enters or adjusts their own (`403 leave.own_leave`, PERMISSIONS §8).

**What leave is for** may be medical. The reason, the reason it was cancelled, and the documents are only for the employee, whoever is asked to approve it while they are, and holders of `leave.documents.view`. Lists leave them out, nobody can search by them, the audit trail says only that they changed, and no notification mentions the type. The calendar shows who is away, and never the type.

**Counting again.** The job counts approved leave again where a schedule or a holiday changed, until a week after it is over. A leave can come to 0 days and stays approved.

**Order of locks:** the approval, then the employee's leave, then the employee's attendance.

**Permissions:** PERMISSIONS §4.3 and §5. `leave.requests.manage` and `leave.documents.view` are new. Exports come with the reports (Phase 10).

**Why:** a ledger that is settled rather than incremented can't drift: a job that runs twice, late, or after a change comes to the same balance. Simulating the whole course of a balance is the only check that stays right with expiry, carryover, and leave already approved for later.

**Shared code it added:** `PapersMixin` and the file helpers, for a record of any module with documents (`shared/services/files/papers`); `EmployeeRequestService` in `approvals`, for whatever an employee asks for; `excuse` in `attendance`.

### D-108 · 2026-12-17 · Accepted — The leave screens (P3-09)

**Context.** The screens for D-107: one's own balances, asking for leave, the team's balances and calendar, HR's entries and adjustments, and the set-up.

**Asking for leave**

- **The app works out no balance and counts no days.** The form sends what was entered to the API's preview, half a second after the last change, and shows its answer: how many days it takes, what would be left, and why it would be refused. What the API refuses on sending is shown the same way.
- A leave over the first day of a leave year takes days from two balances of one type. The second one says from which day it counts.
- Only types with a policy in force are offered. Half days are offered only for a type that allows them.
- Choosing the first day fills in the last one when it would otherwise be before it.
- One form serves a request, a returned request, and HR's entry for somebody else.

**Working without a network.** Leave can't be asked for offline, and balances aren't kept on the device. Both depend on what else was approved meanwhile, so an old number would mislead. Rule §21 allows offline work for approved workflows only, and leave isn't one of them.

**Who sees what**

- **The calendar** shows who is away and whether it is decided yet. It never shows the type, as the API doesn't send it.
- The reason and the documents are on a request's page only if the API sent them.
- Nobody is offered an adjustment of their own balance, or an entry for themselves (PERMISSIONS §8). The API refuses both anyway.

**The set-up**

- A policy's form says nothing about which number is usual, and fills in none.
- A policy that began before this leave year shows its rules and takes a last day, nothing else, because past balances were counted by it.
- The rules about balances are asked for only for a type that has one.
- The month the leave year begins with can be changed only until the first days are given. The screen says so.

**Shared code.** The calendar's month grid is now a shared component (`MonthGrid`, `MonthList`). What records sent for approval have in common, such as their list, their progress, and withdrawing, is in `approvals` (`SentRecordList`, `useSentRecord`), and corrections, overtime, and leave all use it.

**Everyone has the module,** as with attendance (D-106): `leave` needs no permission to open.

### D-109 · 2026-12-17 · Accepted — Timesheets: one sheet a week (P3-10)

**Context.** Requirements §10 ask for weekly timesheets that record time against activities, cost centers, projects, and tasks, with approval. Projects come in Phase 5, so for now an entry has an activity code and, if it matters, a cost center (Q-015).

**The week**

- An employee has one sheet for each week. It begins when they save their first entry, and it stays the only one, whatever becomes of it.
- The organization chooses the day its weeks begin, Sunday until it does. The day is fixed once there is a sheet, because another one would cut through its week.
- A week is asked for by any of its days, so the app never has to work out where a week begins.

**The entries**

- An entry is a day, an activity, some minutes, and optionally a cost center and a note. No cost center means the employee's own department's.
- Minutes are whole. A day has at most 24 hours over all its entries, and a week at most 100 entries.
- Time can be entered up to today, by the organization's clock, and only for days the person works here. There is no limit on how late a week can be filled in. The workflow and the approver see how late it is instead.
- Activity codes are the organization's own, and everybody can read them. One that a sheet uses can't be deleted, only deactivated. Sheets that have it keep it.

**Saving**

- A save replaces the whole week. It names the version it was based on, and a week that changed elsewhere since gives `409 version_conflict`.
- **Saving the same entries again changes nothing and is never a conflict,** whatever the version. A draft kept on a device may arrive late, or twice when the answer was lost.
- Only entries that changed are written, so the audit trail says what did.

**Approval**

- A sheet goes through the approval engine with the facts `minutes` and `days_late`. It gets its number, `TSH-2026-00001`, the first time it is sent, and keeps it.
- A returned sheet goes back to whoever returned it. A rejected one can be corrected and sent as well, in a new approval: the week still needs a sheet, and has no other. A withdrawn one is a draft again.
- **An approved sheet is opened again only by somebody else,** who holds `timesheets.reopen`, and with a reason. It becomes a draft, and needs a new approval. The employee is told, without the reason, which is in the app. Payroll will read approved sheets only (Phase 7).

**Who sees what**

- **A draft is its employee's alone.** Nobody else can open it or see that it exists. The team's board says only that the week wasn't sent.
- A sheet that was sent is read by its employee, by holders of `timesheets.view` in reach, and by whoever is asked to approve it while they are.

**Order of locks:** the approval, then the employee's sheets, then the week's first day.

**Not built, and why**

- **Comparing hours with attendance.** The API doesn't. Somebody can work at a client's without checking in, so a difference isn't an error. The app can show both.
- **Filling in somebody else's sheet,** for workers without an account. Who does it is for the owner to decide (asked at the Phase 3 gate).
- **Reminders** for weeks that weren't sent. The board shows who they are.
- **`timesheets.export`** comes with the export service (Phase 10).

**Why:** one sheet a week, replaced as a whole, is what a person fills in and what an approver reads. It also makes offline drafts simple: the last one saved is the whole truth.

**Shared code it added:** an employee's request of any module may have statuses of its own (`decided_request`, `EmployeeRequestService`), and the list of employees can leave some out (`employed_page`).

### D-110 · 2026-12-17 · Accepted — The timesheet screens (P3-11)

**Context.** The screens for D-109: one's own week and its entries, what was sent before, the team's board, and the set-up. Draft timesheets are one of the two workflows that Phase 3 approves for work without a network (Rule §21, D-105).

**One's own week**

- A week is shown by its days, each with its entries. Days to come aren't shown until they begin, because nothing can be entered for them.
- An entry opens by its place in the week. If the week changed meanwhile and the entry isn't in it any more, the app says so and changes nothing.
- **How long somebody was at work is shown under each day,** where attendance is switched on. It is there to compare with, and nothing depends on it (D-109). On somebody else's sheet it needs `attendance.view`.
- A day's 24 hours are checked on the device, so a mistake shows before the week is sent. The API checks them again.
- Only whoever sees the organization's structure is asked for a cost center.

**Without a network**

- **Each change sends the whole week, and a later draft takes the place of one that still waits.** Only the last one goes out. An earlier draft is dropped once the later one is stored, so nothing is lost in between.
- A draft made while an earlier one was on its way is based on the version that came of it, so one's own two changes are never a conflict.
- The weeks that were opened, and the activities, are kept on the device for 7 days. A week that was never opened begins on the same weekday as those that were, and is taken as empty. If it wasn't, the API answers with a conflict, and nothing is overwritten.
- **If the week was changed elsewhere, the user decides first,** under "Changes to send". Until then the week shows what the API has and can't be changed.
- A week can't be sent for approval while it is only on the device. The approver must see what the employee sees.

**Sending.** Before the week is over, the app asks first, because nothing can be added while somebody decides. The button waits until it is known whether there is a kind of request to choose.

**The team.** The board opens on the week that has just ended, the one that is due. The app offers to open an approved sheet again only to whoever may, and never for their own.

**The set-up.** The first day of the week can be changed only until there is a timesheet. The screen says so.

**Everyone has the module,** as with attendance and leave: `timesheets` needs no permission to open.

**Shared code it added:** `FormDuration` with its schema, which overtime uses too; a day's title; `useAttendedMinutes` of attendance; and in the queue, changes that replace each other, answers that update the screen, and reading a record again when the API says that it changed (COMPONENT_LIBRARY).

### D-111 · 2026-12-17 · Accepted — Employee services and announcements (P3-12)

**Context.** Employees ask HR and IT for things: a letter, a laptop, an account. They should ask in one place, see what became of it, and read what the organization tells them. The approval engine and its forms exist already (D-089, D-090).

**Who may ask for what**

- **A request type can be for one department and those under it.** Without one it is for everyone. Whoever is outside doesn't see it and can't create or send a request of that type. A request that was returned can always be sent again, even if its requester has moved since.
- **Some requests need nobody's approval.** A workflow for requests with a form can be published without steps, but only when whoever publishes it says so (`without_approval`). Otherwise the API refuses an empty version, as before, and other kinds of record always need a step. Such a request is approved the moment it is sent, and its requester isn't told what they can see already.

**Services and orders** (`employee_services`)

- **A service is a request type and what happens after approval:** a category, the department that does it, and optionally within how many days. So asking is the request flow that exists, with no second one.
- **An approved request becomes an order** for that department. The outbox does it, so it happens once, and nothing is lost if the server stops in between. It keeps the request's number.
- The days count from the day of the approval, in the organization's time zone. They are calendar days, and the organization's own promise. The app suggests none.
- An order is waiting, in progress, then done or declined. Anybody of the department who may do it can take it, also from a colleague. Declining needs a reason. Something can be handed over with it, such as the letter.
- **Nobody does what they asked for themselves.** A colleague does, or somebody with the permission for the whole organization.
- Whoever sees an order can open the files that came with its request. They need them to do it.
- A new order is told to those of the department who may do it. If there is nobody, it goes to those who may for the whole organization. The notification never contains the note.
- `employee_services.view` and `employee_services.requests.fulfil` reach one's own department for `hr_officer` and `it_admin`, so IT doesn't read what people asked HR for. The HR manager sees all of them.

**Announcements** (`communication`)

- An announcement has a title and a text in English, in Arabic, or in both. It is for the whole organization, or for a department and those under it.
- It is a draft, published, or withdrawn. It can have a last day. A draft can be deleted. **A published one is kept:** it can be corrected, but not given to somebody else, because its readers were already told.
- Its readers get a notification with the title only. Email is off unless the organization switches it on.
- **Who has read it isn't recorded.** Nobody asked for it, and it is about people's behaviour.

**The app**

- The employee services page shows what is being done for the user, what they can ask for, and the way to their own record, attendance, leave, and timesheets.
- **An order is shown on the page of its request,** so there is one place to look. Nothing is shown for a request that only had to be approved.
- **Home** shows announcements, one's attendance today, this week's time, one's leave, the orders waiting for one's department, and who is away. Each shows only to whoever has it: an account that is no employee's has no widgets about their own work, and no empty places for them.
- Everyone has the employee services module. The entry needs no permission, as with attendance, leave, and timesheets.

**Not built, and why**

- **IT tickets with response times.** An order with a day to be done by is enough until maintenance brings tickets (Phase 8).
- **Comments on announcements, discussions, and messages** come in Phase 9.

**Shared code it added:** `permission_holders_among` and `accounts_in`, for telling those of a department who may do something; more than one module can let people open a record's files (`add_reader`); `department_path_of`; on mobile `FormAnswers`, `DashboardRow`, the `query` of `DashboardWidget`, `knownIcon`, and `filesAs` (COMPONENT_LIBRARY).

### D-112 · 2026-12-17 · Accepted — Importing employees from a file (P3-13)

**Context.** EMS has employees already (Q-013), and entering each of them by hand invites mistakes. What the existing data looks like, and where it is, is still open with the owner. So the import takes a plain file that any system or spreadsheet can write, and checks it before anything is written.

**The file**

- **A CSV file in UTF-8,** one row for each employee, up to 500. The separator is whichever the heading row uses: comma, semicolon, or tab. Headings may be in any order. A heading the import doesn't know is refused, rather than ignored.
- **Records are named by their codes:** the branch, department, team, position, employment type, and manager. They must exist first. The import never creates a department because of a spelling mistake.
- **A manager may be in the same file,** above or below whoever reports to them.
- **A contract comes in the same row** (type, dates, probation, notice, reference). It starts on the day of joining unless the row says otherwise.
- Dates have the year first. `3/4/2026` is one day in one country and another in the next, so it is refused, not guessed. Arabic digits are read.

**The check is the import, taken back**

- It adds every row through the same services as the form, inside a savepoint, and rolls that back. So the file can't bring in what the form would refuse, and a file that passes can be imported. There are no second rules to keep in step.
- Each problem names its row, its column, and what is wrong, in the user's language. All unreadable cells of a row are found at once. The first hundred problems are listed.
- **All or nothing.** If anything changed since the check, such as a department that was closed, the import writes nothing, and the app checks again.
- Everybody imported has the audit events of somebody entered by hand. Nobody is welcomed as a new hire: they have worked here already.

**Who may.** Whoever may add employees one by one: `employees.create`, and `employees.contracts.manage` for a file with contracts. There is no permission of its own, because it allows nothing more.

**What isn't in the file, and why**

- **National IDs, birth dates, private contacts, and bank accounts.** A spreadsheet with everybody's lies around on computers and in mailboxes. They are entered on the employee's page, by those who may (D-101).
- **Accounts to sign in with.** An administrator creates each one, and HR links it to the employee (D-072).
- **Opening leave balances.** HR enters them as adjustments with a reason (D-107).
- **People who left.** Nothing needs them yet. If history must come along, that is a question for the owner.
- **Changes to employees who are here already.** A code that exists is a problem in that row.

**The file doesn't stay.** Only whoever uploaded it can open it. It is released with the import, and the cleanup job deletes it. Without an import it goes within a day (D-092).

**While the app waits.** 500 employees took about 10 seconds on a busy development computer, so this isn't a background job: it needs no job status, and the answer is on the screen. The app waits up to two minutes. Sending the import again with the same key is one import. API_CONVENTIONS §12 says when an import should be a job.

**Excel files aren't read.** Every spreadsheet writes CSV, and reading `.xlsx` needs another dependency.

**Shared code it added:** `reading.py` in the files service, for an upload that the API reads itself; `schema_details`; `find_codes` of `organizations`; on mobile `filesOnly` of `FormFileUpload`, and `usePickFiles` (COMPONENT_LIBRARY).

### D-113 · 2026-12-17 · Accepted — The Phase 3 gate (P3-14)

**Context.** The gate checks the phase as a whole. Each module has its own tests, but no test followed one employee through all of them.

- **Workflows have tests of their own,** in `backend/tests/workflows/`, one file for each workflow of BUSINESS_WORKFLOWS. They act over the API as the people would, and belong to no module. The first is Workflow D up to what payroll will read. Payroll continues it in Phase 7.
- **An example date or pair of coordinates in an Arabic text is isolated** with the characters U+2066 and U+2069. Without them the year, month, and day trade places: `2026-01-31` was shown as `31-01-2026`, so people were told to write what the API refuses. A test on each side reads every Arabic text and fails on an example that isn't isolated. The server does the same with a date it puts into an Arabic message, in `translate`, for every notification and error. Dates that the app formats itself have slashes and weren't affected.
- **P3-12, P3-13, and the gate share one full run of the checks,** on the gate's last commit, and were merged together. The owner asked for less load on the computer. Every item had its own targeted tests, lint, and type checks before that.

## The Redesign (2026-12-17)

The owner asked for a complete redesign of the app's look and feel: the quality of a commercial product, with glass surfaces, and without touching the API, the permissions, or any function. D-114 to D-119 record how.

### D-114 · 2026-12-17 · Accepted — The palette, the type, and the icons

**Context.** The brief suggested colors, fonts, and icon sets. All of them were measured or tried first.

- **The suggested colors are the base,** with two steps for each status: the vivid one fills shapes, and a darker one carries text. Emerald, amber, and red as suggested miss 4.5:1 as text on white. Tests check every pair, gradients included, with the default brand and two others.
- **Each mode has its own chart colors.** The light ones are too dark on the dark surface. The series were checked for color blindness.
- **Two tokens are new: `track` and `thumb`,** for what a moving part runs in and the part itself. With the muted surface, the tabs' track couldn't be seen on the background.
- **Inter replaces IBM Plex Sans** for Latin text, as the brief asked. IBM Plex Sans Arabic stays: Inter has no Arabic letters.
- **MaterialCommunityIcons stays,** although the brief preferred Lucide or SF Symbols. Lucide has no glyphs for valves, transmission towers, and pumps, which Phases 5 to 8 need, SF Symbols may not be used on Android, and two sets side by side would show.
- **Large text:** everything grows to 1.6 times. Only the two titles that share Activity's header don't, as they are larger than other text already.

### D-115 · 2026-12-17 · Accepted — Glass

- **One component draws it,** `GlassSurface`: Liquid Glass on iOS 26 and later, a blur on older iOS and on Android 12 and later, and a nearly opaque surface elsewhere, or when the user asked for less transparency. A layer of the surface's own color lies over each, so text reads whatever is behind.
- **Glass only where something floats:** the navigation, headers, sheets, and toasts. Figures, forms, and lists stand on solid surfaces. That is what the brief asks, and it keeps the number of live blurs to a few in a frame.
- **Bars from edge to edge take a plain blur, on iOS 26 too.** Liquid Glass bends light at its edges, which looks wrong on a shape that ends outside the screen.
- **On Android a blur needs to be told which view to blur.** The tabs and the screens name theirs. Where there is none, the surface is opaque.
- **The light behind the screens is a background image of the view,** not a view of its own, so it costs no layer.

### D-116 · 2026-12-17 · Accepted — The navigation (amends D-027)

- **Four destinations and the quick actions:** Home, Modules, Activity, and Profile, with a plus in the middle. Five tabs with words and a plus don't fit on a small phone.
- **Activity joins Notifications and Requests.** Both are what waits for somebody. They stand side by side in its header, and the badge counts both.
- **Modules shows administration and the workspace too,** which were under More. An administrator looks for them where the modules are.
- **The routes didn't change,** so the links in notifications and emails, and the tests that open them, still work.
- **Quick actions** are an allowlist with the same permissions as the buttons on their own screens. Whoever may start nothing sees no plus.
- **"New …" floats over a list, and has its words.** A plus alone would mean something else on every screen, and there would be two of them with the navigation's.

### D-117 · 2026-12-17 · Accepted — The app draws its own headers (amends D-083)

- **Context.** On iOS 27 the platform's navigation bar paints a strip behind itself that can't be switched off, over the app's background. It also looks different on the two platforms.
- `ScreenContainer` draws the header: the way back, the title, and glass once something scrolls under it. The native stack still moves the screens, and the swipe back stays.
- **Opened from a link, with no screen before it, "back" goes Home.** Before, such a screen had no way back.
- A record's screen starts with its name on a card, and the header shows it only once that has scrolled away, so it isn't said twice.

### D-118 · 2026-12-17 · Accepted — Home, lists, and charts show only what the API has

- **Charts only where there are figures over time or parts of a whole:** one's hours and week, leave that is left, and where the team stands today. Revenue, cash flow, and projects, which the brief names as examples, have no data until Phases 4 to 7. They aren't drawn with sample data (Rule §19).
- **Hours are shown until yesterday,** because today isn't over. They are compared with the days before only when one request has both periods.
- **The team's chart shows only while one request has everybody** (100 people). A part of them would pass for all.
- **No charting library.** Bars and rings are views and a little `react-native-svg`. A library would bring its own look, and nothing needs more yet. Phase 10 looks at this again for the reports.
- **How many records there are is said only where the API counts them** (API_CONVENTIONS §5).
- **Lists sort on the API,** by what its allowlist has: users, employees, documents, journal entries, and the approval inbox. The first choice is the API's own order and sends nothing. The employee directory and the other lists have no other order to offer.
- **A ledger's amounts stand in a column at the end edge,** with the side over them, and an approval's steps and history are timelines.
- **Home asks only for what its cards show,** through the endpoints that the screens behind them use, and only what the user's permissions allow.

### D-119 · 2026-12-17 · Accepted — The packages, and what was not replaced

| Package | Why |
|---|---|
| `react-native-reanimated`, `react-native-worklets` | Motion off the JavaScript thread. Part of the stack already (Rule §1), and now used |
| `react-native-gesture-handler` | Pulling a sheet down, and swiping a row |
| `expo-blur`, `expo-glass-effect` | The two kinds of glass |
| `expo-linear-gradient` | The overview card, the edge of glass, the light over skeletons |
| `react-native-svg` | The progress ring |
| `expo-haptics` | The short vibration that answers a choice |
| `@expo-google-fonts/inter` | The typeface, in place of `@expo-google-fonts/ibm-plex-sans` |

- All of them come from `npx expo install`, so their versions fit the SDK, and all run in Expo Go.
- **The app's own `BottomSheet` stays,** now with a drag, instead of `@gorhom/bottom-sheet`. Every picker is built on it and tested, and it already handles the keyboard, the screen reader's escape, and right to left.
- **Nothing else was replaced:** the router, the forms, the queries, and the stores are as they were.
- **A password can be shown while it is typed,** on every field that hides it. People type it on small keyboards, and a wrong password counts towards the lock (SECURITY §3).
- **Every form asks before it is left with unsaved entries.** `useApiForm` knows whether there are any, and `FormScreen` requires to be told, so a new form can't forget it. The sign-in screens and the short forms on sheets don't ask.
- **The sign-in screens show a mark drawn from the theme,** because the project has no logo: its icon is still Expo's template artwork.
- **In tests,** Reanimated's mock gets a shared value that React sees (`tests/utils/sharedValue.ts`), because the mock's own doesn't (TESTING).

## Phase 4 Decisions (2026-12-17)

### D-120 · 2026-12-17 · Accepted — In development, the app finds the API where Expo serves it from (amends D-079)

**Context.** A phone needs the development machine's address to reach the API. It was written in `mobile/.env`, so it stopped being right whenever the Wi-Fi gave the machine another one, and the phone said that the server can't be reached.

**Decision:**

- Without `EXPO_PUBLIC_API_URL`, a development build calls port 8000 of the machine that Expo serves the app from (`expoConfig.hostUri`). The phone has just loaded the app from that address, so it can reach it.
- `EXPO_PUBLIC_API_URL` still comes first, for an API elsewhere.
- A tunnel's name carries only Metro's port, so behind one the app falls back to `localhost`, as before.
- Other builds don't change: they need an HTTPS URL, or they don't start.

### D-121 · 2026-12-17 · Accepted — Customers (P4-01)

**Context.** Quotations, tenders, contracts, projects, invoices, and service tickets will all name a customer, so each must be in the system once, whoever entered it.

**Whose a customer is**

- **A customer belongs to its account manager.** A grant reaches the customers of the people in it, as with documents (D-092): a sales engineer sees their own, a department manager those of the department, a sales manager all.
- Whoever sees a lead or an opportunity of a customer sees the customer too, and can't change it.
- A customer out of the caller's sight is `404`. One that they see and may not change is `403`. The same rule, `covers`, now serves documents and the CRM from the shared layer.
- Somebody can be put in charge only by a person who may change that somebody's records, and they are told.

**One customer, once**

- **The same tax number is the same customer**, so the second is refused (`409 duplicate_record`).
- **The same name is asked about** (`409 crm.customer_exists`), with letters that a search takes for each other counted as the same. The answer gives the number of the customer that has the name, also when the caller can't see that one: otherwise they would enter it again. It says nothing else about it. Whoever is sure that they are two sends `allow_same_name`.

**Details**

- A customer is a company or an individual, with a name in at least one language, a segment from the organization's own list, and the currency it is usually quoted in. Registration numbers are kept as the customer states them. Nothing here checks them with an authority.
- **Contacts** are the customer's, one of them the primary one. Somebody who left becomes inactive and stays on what names them.
- **Satisfaction** is what the customer answered on a day, from 1 to 5, with a comment. The customer shows the average and how many answers it comes from.
- **The ledger knows every customer as a partner** (D-095), which follows its name and status. There is no second list of customers in finance.
- **No soft delete** (DATABASE_SCHEMA §17 had planned one). One entered by mistake is deleted while nothing names it. Any other is deactivated, and one with an open lead or opportunity stays in use until that is over.
- `crm.export` comes with the export service, as for the other modules.

### D-122 · 2026-12-17 · Accepted — Leads, the pipeline, and activities (P4-02)

**The pipeline**

- **The organization names its stages, orders them, and takes them out of use.** Each is open, won, or lost for good (D-034): that is what the system goes by, never the name. The database keeps an opportunity's outcome equal to its stage's.
- One stage of each outcome stays in use, and so does an open stage with opportunities in it.
- A stage says how likely an opportunity is won once it gets there. An opportunity takes that on every move, and somebody who knows better can change it. Won is 100 and lost is 0.
- **Every organization starts with the pipeline of requirements §11**, some lead sources, and some reasons for losing. The probabilities (10, 20, 40, 50, 60, and 80 percent) are a starting point of ours, not EMS's figures. The migration gives them to the organizations there are, and a new kernel hook (`add_organization_setup`) to a new one.

**Leads and opportunities**

- A lead names a company, a person, or a customer, and what they need. It is new, contacted, then qualified or given up with a reason. One that was given up can be taken up again.
- **Qualifying a lead** makes the customer, its contact, and the opportunity in one transaction, and once. It can also be for a customer that is kept already. What was said with the lead becomes the customer's history. Whoever may add records for the one who follows the lead up may do it (BUSINESS_WORKFLOWS A1).
- **An opportunity** has a value with its currency, a probability, and an expected closing date. Losing it needs one of the organization's reasons. It moves forward and back, and every move is kept with who made it, when, and a note. One that is won or lost changes no more until it is moved back.
- **The pipeline's summary** counts and adds up each stage in the database, over whatever the list's filters leave. Each currency has a sum of its own, and nothing converts them.

**Activities**

- Calls, meetings, visits, emails, follow-ups, and notes, with a lead, a customer, or an opportunity. One is planned or done, and keeps what came of it.
- Whoever sees what it is about reads it, and so does whoever does it. Planning and changing one needs `crm.activities.manage` over that person.
- **A reminder** comes up to two weeks before, in the app and by push but not by email, once for each time. It names the activity in the app only (requirements §22).
- They are not calendar events (D-093): they belong to a customer and to who sees it, not to invited people. The app shows both by date.

### D-123 · 2026-12-17 · Accepted — The CRM's screens (P4-04)

- **The pipeline is one screen with three views:** a board by stage, a list, and a calendar by the day that each is expected to close. "Mine" holds over all three. Whoever sees only their own records isn't offered it.
- **The board asks for each stage's first ten cards**, and only for stages that hold any. Of an open stage they are those that close the soonest. "Show all" opens the list with that stage chosen. The counts and the sums in the headings are the API's, over everything in the stage.
- **A card moves by a button that offers the other stages,** not by dragging. Dragging between columns that scroll doesn't work with a screen reader, and easily drops a card in the wrong stage, which then stays in the history. Losing one opens its form, as it takes a reason.
- **The sums over all open stages come from the API** (`open` in the pipeline's summary). The app never adds amounts up, and no currency is converted.
- **The satisfaction, the stage's likelihood, and the bars** are figures of the API's. Nothing is drawn that it doesn't say.
- **The three short lists** (segments, sources, reasons for losing) share one list screen and one form. A stage changes places with the one before or after it, among those that mean the same.
- **A new shared component, `Board`,** as projects need one too (Phase 5).
- The calendar's reminder choices are offered through its interface, so an activity reminds in the same words.

### D-124 · 2026-12-17 · Accepted — The synthetic sales team (the seed)

- **Two accounts more,** a sales manager and a sales engineer, with the roles of those names, so that the CRM can be seen as a manager and as somebody who sees only their own.
- **Four customers, three leads, seven opportunities, and five activities.** Between them they show every state: several open stages, one won, one lost, two currencies, and a follow-up that is late. Amounts are round numbers, and every name says "Synthetic".
- **Days count from the day of the run,** as a pipeline whose days are all past shows nothing. A second run adds only what is missing, found by its name.
- **Each record is made as its owner,** so that nobody is notified of what the seed gives them.
- The module stays off until somebody switches it on, like every module of a phase that isn't signed off.

### D-125 · 2026-12-18 · Accepted — The documents of a record (P4-03)

**Context.** A customer's company profile, a signed offer, or a tender's papers belong in the library (D-092), with their versions, approval, and confidentiality, and also on the record they concern. Files that only one record has, such as an employee's contract, stay with it through the file service.

**How a document belongs to a record**

- **One table for every module,** `document_links`: a document, a record type such as `crm.customer`, and the record's id. A record may have many documents, and a document many records, each once.
- **The table has no foreign key to the record,** as it serves many modules' tables. A module registers its record types with the kernel (`registry.document_links`), saying for each who sees a record and who may change it. A type that nobody registered, or whose module is off, opens nothing.
- **A record with documents is not deleted** (`409 record_in_use`): it is deactivated, as before. Deleting a document takes it off its records.
- The CRM registers customers and opportunities. Tenders and contracts come with their modules.

**Who reads and who links**

- **Whoever sees a record reads its internal documents** there, with their versions and files: those marked internal, in no folder or in an internal one. A sales engineer reads the profile of their own customer without a grant over the library. Above internal, the library's own rules hold, record or no record. Reading through a record changes nothing in the library: there, they still see only what their grants reach.
- **Linking** needs a document that the caller reads in the library, and a record that they may change. In the CRM that is `crm.update` over the record's owner. A record the caller doesn't see is `422` (`404` in a list of its documents). One they see and may not change is `403`. A document there already is `409`.
- **Taking one off** needs the same right over the record. The document stays in the library, for whoever reads it there.
- **A new document can start on a record** (`link` with `POST /documents`), after the same check, in one transaction.

**The app.** A customer's details and an opportunity's page list their documents. Whoever may change the record adds one of the library or a new one, and takes one off with a swipe, after confirming. Nothing shows while the organization keeps no documents. `RelatedGroup` moved to the shared components.

**Deviation from the Phase 0 plan:** no `link_role`. The document's category says what it is. Plans that name a role (expense receipts, a ticket's signature and site photos) decide with their module whether those are library documents at all: files that only one record has go through the file service.

**For the owner to confirm:** that whoever sees a record reads its internal documents, without a grant over the library. The alternative is that they read only what the library's grants already give them, so a sales engineer would need `documents.view`.

### D-126 · 2026-12-18 · Accepted — Quotations and their bill of quantities (P4-05)

**Context.** Requirements §11 asks for quotations with a bill of quantities, costs, margin, discount, revisions, an internal approval, and the customer's answer. BUSINESS_WORKFLOWS A2 to A5 and SoD-07 say how. The module is `sales`, after `crm` (ARCHITECTURE §7).

**A quotation and its revisions**

- **A quotation** (`QUO-{YYYY}-#####`, numbered yearly) is for a customer, and may be for one of its open opportunities. It has an owner. What the customer is offered belongs to its revisions: the title, the contact it is addressed to, the currency, the validity, a discount (a percentage or an amount, not both), a tax percentage, the payment and delivery terms, notes, and the bill of quantities.
- **No tax rate is proposed** (Q-004): whoever prepares the quotation enters one, or none.
- **One revision is current.** Its terms and bill of quantities change while it is a draft or returned (`409 sales.revision_locked`).
- **Revising** copies the current revision into a new draft. It works from approved, rejected, sent, declined, or expired. An approved or sent revision becomes `superseded`. A rejected, declined, or expired one keeps its status. Only one revision at a time is worked on: the database allows one draft, in-review, or returned revision per quotation.
- **One version for everything.** The quotation shows its current revision's title and status. Any change to the revision or its bill of quantities moves the quotation's `version` on, so whoever sends it for approval has read the latest. Sections and lines also have their own versions.

**The bill of quantities**

- **Sections** (at most 50) **hold lines** (at most 500). A line has a kind (equipment, labor, installation, engineering, subcontractor, shipping and customs, other), a description, a unit, a quantity, a unit price, and a unit cost.
- **Each line's amount is rounded** half up to the currency's minor units (ACCOUNTING_RULES §9), and so is its cost. Then:
  - the subtotal adds the lines;
  - the discount is rounded the same way;
  - tax is charged on what is left after the discount;
  - the total is the subtotal less the discount plus the tax;
  - the margin is the value before tax less the costs, also as a percentage of that value. Lines without a cost are left out of the margin, and counted.
- **The revision stores its totals**, counted again at every change.

**Approval (SoD-07)**

- **Through the engine,** with the organization's request type for quotations and its workflow. Without one, submitting is `409 sales.approval_unavailable`.
- **Submitting needs:** something offered (`sales.nothing_offered`), every line costed (`sales.costs_missing`), and a validity date that hasn't passed (`sales.validity_passed`, or `422` without one).
- **A workflow can route** by the value before tax with its currency (`amount`), and by the facts `margin_percent` and `discount_percent`.
- **Neither whoever sends it nor its owner approves it.** The owner is the preparer. When the owner sends it, the preparer is whoever opened the revision, if that is somebody else. The engine excludes both (SoD-01).
- **What the outcome does:**
  - An approved revision changes no more.
  - A returned revision is changed and goes back into the same approval.
  - Withdrawing makes it a draft again: from returned, or from in review where the workflow allows it.
- **Approvers read the quotation** while they decide, without `sales.view`. They see costs only with `sales.quotations.cost_view`.

**Sending and the customer's answer**

- **Send** an approved revision. `sent_on` is today by default. It can't be in the future, before the approval, or after the validity.
- **Accept or decline.** `answered_on` is today by default, between `sent_on` and today. An acceptance also falls within the validity. Accepting needs an `Idempotency-Key` (BUSINESS_WORKFLOWS A5).
- **A daily job expires** sent revisions whose validity passed, by the UTC date. An answer given in time can still be written down after that.
- **Accepting doesn't move the opportunity:** its owner does that in the CRM. Turning an accepted revision into a contract (A6) is Phase 5.

**Access and costs**

- **A quotation is its owner's.** The scopes of `sales.view`, `sales.create`, `sales.update`, and `sales.delete` reach owners. Another owner must be somebody the caller's grant covers (`422 owner_user_id`). That person is notified (`sales.quotation_assigned`).
- **Costs and margins need `sales.quotations.cost_view`** (sensitive) over the owner. Without it, they are left out of responses, not sent as null, and a request that sends a cost is `403`.
- **The audit trail never holds a cost or a margin.** It is read under `audit.view`, which reaches people `sales.quotations.cost_view` doesn't, such as `hr_manager`. A line's `unit_cost` and `cost_amount`, and a revision's `cost_total`, are recorded as `"[REDACTED]"`: the trail shows that they changed, not what they are. An approval instance's `facts` are redacted in the engine's trail for every entity type, because they copy values of the record (here the margin), and the record's own trail records those as its module decides.
- **The customer is one the caller sees in the CRM** (`crm.view`). The contact is one of that customer's, and the opportunity is an open one of theirs. The `crm` module offers these checks through its interface.
- **Only a quotation never sent for approval is deleted** (`409 sales.quotation_submitted`).

**Deviations from PERMISSIONS §4.3:**

- No `sales.quotations.submit`: sending for approval is part of `sales.update`.
- No `sales.quotations.approve`: the workflow decides who approves. An **A** in the role matrix is a capability, routed by the resolver (PERMISSIONS §6).
- No `sales.boq.manage`: the bill of quantities is part of the quotation.
- `sales.export` waits for the shared export service.

**Later:** the PDF (P4-06), and the screens and the seed (P4-07). A quotation keeps no documents of the library yet (D-125): that comes with the screens if the owner wants it.

**For the owner to confirm:**

- Every line needs its cost before approval.
- Accepting doesn't move the opportunity to won.
- An answer given in time is written down after the quotation expired.

### D-127 · 2026-12-18 · Accepted — Documents as PDFs, and the quotation's (P4-06)

**Context.** Requirements §11, §12, and §29 ask for branded quotations in Arabic and English. D-042 proposed WeasyPrint, to be verified for Arabic first (R-006).

**The engine (D-042 is now Accepted)**

- **WeasyPrint 70 makes the PDF** from HTML and CSS, with Pango and HarfBuzz shaping the text. Arabic was checked by eye on rendered pages: the letters join, lam-alef ligatures form, tables and page margins mirror, and numbers, dates, and codes keep their order.
- **Pango and HarfBuzz are system libraries:** Homebrew on a Mac (`brew install pango`), apt in CI (`libpango-1.0-0`, `libpangoft2-1.0-0`, `libharfbuzz-subset0`), and the server image in Phase 11. They load only when a document is made, so the API starts without them.
- **Jinja2 3.1 fills the templates.** It and WeasyPrint are the only new dependencies, both BSD-licensed: no other library lays out Arabic correctly from HTML.
- **The fonts are the app's own** (DESIGN_SYSTEM §4), bundled with the backend under the SIL Open Font License: Inter for Latin text and IBM Plex Sans Arabic for Arabic. An Arabic document sets its Latin text in Plex too.
- **A document fetches nothing.** It loads its bundled fonts and `data:` images only: no other file, and no network.
- **A template is code,** never something a user writes. Every value is escaped, and a missing one is an error. Text in the page margins is escaped for CSS.
- **Direction is in the text,** because WeasyPrint supports neither `unicode-bidi: isolate` nor `dir="auto"`. A number, a date, or a code is isolated left to right (U+2066 … U+2069). What a user wrote is isolated line by line in the direction of its first letter (U+2068 … U+2069), so an English address keeps its order in an Arabic document.
- **Digits are Western in both languages**, Q-010's default. Dates name the month (18 December 2026, 18 ديسمبر 2026). Amounts have the currency's minor units.
- **Every document has the same frame:**
  - the organization's brand colour, as a band, or the app's;
  - its logo;
  - its letterhead: the trade name in the document's language, else the legal name; the head office's address, phone, and email; and the tax and commercial registration numbers;
  - the document's reference and "Page N of M" at the foot of each page;
  - and, on a draft, a watermark.
- **A page takes a few hundred milliseconds,** in a thread, so the API goes on answering others.

**The organization's logo** (with D-074)

- `PUT /branding/logo` takes the caller's upload for `settings.logo`: a JPEG, PNG, or WebP, under `settings.branding.manage`. `DELETE /branding/logo` removes it.
- Any member downloads it. `BrandingRead`, in the bootstrap too, gives its `logo_file_id`.
- A logo waiting for its malware scan isn't used.

**The quotation's PDF**

- **`POST /quotations/{id}/revisions/{no}/pdf`,** with `{"language": "en"}` or `"ar"`, returns the file. The language is the customer's, which may not be the user's; left out, it is the request's (`Accept-Language`, API_CONVENTIONS §15). The app downloads it with `/files/{id}/download-url`. Whoever reads the quotation may ask, its approvers among them (D-126).
- **An approved revision's PDF is kept.** It is made the first time somebody asks in a language. After that, the same file is given every time (`quotation_pdfs`: one per revision and language), so what the customer received stays as it was, even when the letterhead changes. It is the revision's file: whoever reads the quotation downloads it. Its date is the day of the approval, where the organization is.
- **Before approval, a preview.** It is marked as a draft on every page, and made again at every request. It is the caller's own: nobody else downloads it, and the cleanup job deletes it within a day.
- **It never holds a cost or a margin.** The document is built from what the revision offers, and none of its fields can hold a cost. This is tested in both languages.
- **It shows:**
  - the customer, and the contact it is for;
  - the number, the revision, the date, the validity, and the currency;
  - the subject;
  - the bill of quantities, numbered by section (1, then 1.1), with each section's total;
  - the subtotal, the discount and the tax with their percentages, and the total;
  - the payment terms, delivery, and notes.
- **The file is named** like `QUO-2026-00001-R2-en.pdf`, or `QUO-2026-00001-R2-draft-en.pdf` for a preview.

**Later:** the screens for the PDF and the logo (P4-07). Invoices, purchase orders, and payslips use the same frame when they come.

### D-128 · 2026-12-20 · Accepted — The quotation screens, the logo, and the seed's quotations (P4-07)

- **Quotations are under Work,** after the CRM, at `/sales`. A quotation also opens from an approval and from a search.
- **A quotation is one page:** whom it is for, its totals, its bill of quantities section by section, and its terms. While the current revision may change (a draft, or one returned), a press on a section or a line opens its form, and "Add a section" and "Add a line" are on the page. The bill is never edited in place: each change is a request, answered with the whole quotation and its totals counted by the API. The app never adds amounts up.
- **A new quotation opens on its page,** to build its bill. Its customer is chosen once, then kept. A contact and an opportunity are the customer's, so choosing another customer clears them. Whoever sees no pipeline isn't offered an opportunity.
- **Costs show only when the API sends them** (`sales.quotations.cost_view`). Then a line's form has its unit cost, the page shows the cost and the margin, and lines still without a cost are pointed out, as approval needs them. Without the grant the form has no cost field, and no cost is ever sent.
- **What happens with the customer is one form,** `/sales/[id]/customer` with the step `send`, `accept`, or `decline`. The day is today unless another is given, and never later than today, nor before the approval or the sending. Accepting sends an `Idempotency-Key`, as every action does.
- **Whoever may change a quotation may take it back** out of its approval, not only whoever sent it (D-126). Approvals' `useSentRecord` takes `changer` for that.
- **Revisions:** a list, newest first; each opens read-only, as it was kept. Two are compared side by side: the totals, each section with its lines, and the terms. A new revision copies its parts with new ids, so sections are matched by title and lines by description, and each difference is marked as changed, added, or removed.
- **The PDF opens in the system's viewer,** in the language chosen for the customer. Before approval it is a draft, and the language sheet says so. An approved revision's comes back the same each time (D-127).
- **The logo is on the Branding screen,** under "On documents". It is uploaded for `settings.logo` like any file, then given to the branding on Save. Taking it off deletes it. Without `settings.branding.manage` it is shown, not changed.
- **The seed** adds a request type and workflow for quotations, with the direct manager to approve, and three quotations: one in draft, one with the general manager to approve, and one approved by them, sent, and accepted, ready to become a contract (P4-09). Each is made and answered as its owner. No tax is proposed (Q-004).

### D-129 · 2026-12-21 · Accepted — Tenders (P4-08)

**Context.** Requirements §12 asks for RFQs, RFPs, and public and private tenders, with their deadlines and reminders, documents, technical and commercial offers, submission, and award. The module is `tenders`, after `sales` (ARCHITECTURE §7). It is off until the owner switches `module.tenders` on, as `crm` and `sales` are.

**A tender**

- **A tender** (`TND-{YYYY}-#####`, numbered yearly) is a customer's request for an offer: an RFQ, an RFP, a public tender, or a private one. It is from a customer the caller sees in the CRM, and may be part of one of that customer's open opportunities. It has an owner, the issuer's own reference, a description, a currency with an estimated value, and a submission deadline.
- **It asks for a technical offer, a commercial offer, or both.** The commercial offer is a quotation to the same customer (sales). The technical offer is one of the library documents linked to the tender (D-125). Unlinking that document clears it, in the database. A quotation is the offer of one tender at most.
- **Its lifecycle:** `open → submitted → awarded / lost`; `open → declined` (the organization doesn't bid); `open` or `submitted → cancelled` (the issuer called it off). Its terms, deadlines, and offers change while it is open (`409 tenders.tender_closed`). The owner changes at any time.
- **Submitting** needs `tenders.submit`, the offers it asks for (`409 tenders.offer_missing`), and a quotation whose current revision is approved, sent, or accepted (`409 tenders.offer_unapproved`). The tender keeps the number of the revision handed in. `submitted_at` is now by default; it can't be in the future or after the submission deadline (`409 tenders.deadline_passed`).
- **The outcome** has a day, today by default, never in the future nor before it was handed in, and an optional note. Award and loss need `tenders.submit`; the award records `awarded_value` and needs an `Idempotency-Key`. Declining needs a reason. Declining and cancelling need `tenders.update`.
- **An award changes nothing else:** not the opportunity, not the quotation. A contract may be made from it in P4-09.
- **Only an open tender without documents is deleted** (`409 tenders.tender_kept`), with its deadlines.

**Deadlines and reminders**

- **A tender has dates it is held to:** its submission, a site visit, the last day for clarifications, the opening of the bids, or another one, named. The submission deadline is made with the tender and moves with its `submission_due_at`, only while it is open. It is never deleted (`409 tenders.deadline_required`).
- **Deadlines change while the tender is pending** (open or submitted): a bid opening is often set after the tender was handed in. Each change moves the tender's `version` on.
- **Reminders:** a deadline may be reminded of up to four weeks ahead. A job runs every minute and tells the owner once for each time (`tenders.deadline_due`, high priority, no email: it would arrive late). A deadline that moves is reminded of again. The submission deadline is reminded of only while the tender is open, and nothing is reminded of once it closed.
- **`/tender-deadlines`** lists the deadlines of every tender the caller sees, the soonest first, filtered by time, kind, tender, and the tender's status.

**Access**

- **A tender is its owner's.** The scopes of `tenders.view`, `tenders.create`, `tenders.update`, `tenders.delete`, and `tenders.submit` reach owners. What the caller can't see is `404`; what they see but may not change is `403`. Another owner must be somebody the caller's grant covers (`422 owner_user_id`). That person is told (`tenders.tender_assigned`).
- **`tenders.documents.manage`** over the owner links documents and takes them off. Whoever sees the tender reads its documents, as the documents module decides (D-125).
- **The commercial offer shows** only to whoever sees the quotation in sales.
- **Default grants** (PERMISSIONS §6.3): the sales manager has all of them for the organization; a sales engineer prepares the team's tenders but doesn't hand them in; the general manager and the CEO see them and hand them in; the finance manager, a department manager, and the auditor see them.
- **Tenders are in the global search** for whoever sees them (D-094).

**In the app**

- **Tenders are under Work,** after quotations, at `/tenders`. A tender also opens from a notification and from a search.
- **The list** shows the soonest submission first. It filters by mine, open, submitted, awarded, and closed, and sorts by deadline, newest, number, and title. A button opens every coming deadline.
- **A tender is one page:** whom it is for and what it is worth, what may be done next, its offers, its deadlines, and its documents. The offers screen chooses the quotation and the technical document. The outcome screen writes down an award, a loss, no bid, or a cancellation.
- **Every action sends an `Idempotency-Key`,** as the award must.

**Deviations from PERMISSIONS §4.3:** `tenders.delete` is added, for a tender opened by mistake.

**The seed** adds three tenders: a public tender being prepared, with a site visit and a clarifications deadline; an RFQ whose quotation is still with its approver; and an RFP handed in with the accepted quotation, waiting for the issuer.

**For the owner to confirm:**

- A tender can't be handed in after its submission deadline.
- An award doesn't move the opportunity or the quotation.
- A sales engineer prepares tenders but doesn't hand them in; the general manager and the CEO may.

### D-130 · 2026-12-21 · Accepted — Contracts (P4-09)

**Context.** Requirements §13 and Workflow A, steps 6 and 7, ask for a contract made from what the customer agreed to, with its approval, payment milestones, advance payment, retention, guarantees, and warranty; Workflow G asks for variation orders that amend it. The module is `contracts`, after `tenders` (ARCHITECTURE §7). It is off until the owner switches `module.contracts` on. This item is the API; the screens are P4-10.

**A contract**

- **A contract** (`CON-{YYYY}-#####`, numbered yearly) is converted once from a quotation whose current revision the customer accepted, or from a tender that was awarded (`409 contracts.already_converted`). The caller must see the source (`422` naming `quotation_id` or `tender_id`). A tender's contract also takes the tender's commercial offer, which isn't converted again.
- **It copies what was agreed:** the customer, the opportunity, the owner (unless another is named), the currency, the value before tax, the tax percentage, the expected cost, and the payment terms. The value is the revision's subtotal less its discount, or the value the tender was awarded for. The other figures come from the revision, the one the tender handed in for a tender's.
- **Its terms:** the start and end days, the advance and the retention as percentages of the value, and the warranty in months from completion, with an optional reminder before it ends. The advance and the retention are shown as amounts, rounded to the currency; they are not milestones, and nothing is posted to the ledger before Phase 7.
- **Milestones** (up to 50) split the value into parts billed on a day or on an event. Before it goes for approval they must add up to the value, and it needs its days (`409 contracts.milestones_unbalanced`, `422 starts_on`).
- **Its lifecycle:** `draft → in_review → approved / rejected / returned`; `returned → in_review`; `in_review` or `returned → draft` (withdrawn); `approved → active` (signed by both); `active → completed`, from which the warranty runs; `approved` or `active → terminated`, with a reason. Its terms and milestones change while it is a draft or returned (`409 contracts.contract_locked`); the owner changes at any time. Days are never in the future nor before what they follow.
- **Only one never approved, without documents, is deleted** (`409 contracts.contract_kept`), with its milestones and guarantees. Its source may then be converted again.

**Approval**

- **Through the engine** (D-089), with a request type for contracts (`409 contracts.approval_unavailable` without one). A workflow may route by the value (`amount`), the margin, the advance, and the retention. Neither whoever sends it nor its owner approves it (SoD-07). Its approvers read it while they decide, without any permission of the module.

**Guarantees and the warranty**

- **Bank guarantees** (advance payment, performance, retention, warranty, other) are added while the contract matters: neither rejected nor terminated. Each has its bank, reference, amount and currency (the contract's by default), issue and expiry days, and an optional reminder before it expires (which needs the expiry). It is released when the customer gives it back; then it changes no more (`409 contracts.guarantee_released`). One entered by mistake is deleted.
- **Reminders:** a job runs every hour and tells the owner once for each day: before an active guarantee expires (`contracts.guarantee_expiring`, high priority), and before a completed contract's warranty ends (`contracts.warranty_ending`). One that moves is reminded of again.

**Variation orders (Workflow G, steps 1 to 5 and 7)**

- **Raised while the contract is active** (`409 contracts.contract_inactive`), numbered per contract. A variation changes the value (`amount`, negative to reduce it), the end (`extension_days`), or both. Its text and figures change while it is a draft or returned (`409 contracts.variation_locked`); only a draft is deleted.
- **Internal approval** goes through the engine, with a request type for variations, and needs the cost estimate (`409 contracts.estimate_missing`) and a reduction no larger than the value (`409 contracts.value_too_low`). A workflow may route by the size of the change (`amount`), the change itself, the days it adds, and its margin. SoD-07 applies as for the contract.
- **The customer's answer** to an approved variation is recorded with `contracts.amendments.manage`; accepting needs an `Idempotency-Key`. Accepted, it amends the contract at once and an amendment keeps the value and the end before and after. **G7:** more value adds a milestone, due when the variation says; less value reduces the milestones from the last one back and deletes those it uses up. The amendment is announced (`contracts.contract.amended`) for engineering projects to adjust their budgets (G6, Phase 5).

**Access**

- **A contract is its owner's.** The scopes of the module's permissions reach owners, as for tenders. `contracts.update` also links documents (D-125). `contracts.financials.view` (sensitive) shows the expected cost, the margin, and the cost estimates of variations, and is needed to write a cost estimate; where it doesn't reach they are left out of responses, not sent as null, and the cost estimates are redacted from the audit log.
- **Default grants** (PERMISSIONS §6.3): the sales manager has all of them for the organization, until engineering projects carry contracts out (Phase 5); a sales engineer sees their own; the CEO, the auditor, the general manager, and the finance manager see them with their figures; the accountant, the project manager, the procurement manager, and a department manager see them.
- **Contracts are in the global search** for whoever sees them (D-094).

**Deviations from PERMISSIONS §4.3:** `contracts.delete` and `contracts.amendments.manage` are added; `contracts.financials.view` is the module's figure permission.

**Shared code:** rounding to a currency (`shared/services/rounding.py`) moved out of sales, and adding months (`shared/services/dates.py`) out of leave, so contracts reuse both. The API's schemas of a customer's contract are `CustomerContract*`, beside the employment contracts' `Contract*` (D-100): OpenAPI component names are global, and a shared name would rename the other module's.

**The seed** converts the accepted quotation into a contract, approved by the owner's manager and signed, with two milestones, a performance bond, and a variation being drafted. It adds request types for contracts and variations, approved by the direct manager.

**For the owner to confirm:**

- A contract's value is before tax; tax is added on invoices (Phase 7).
- A reduction takes off the last milestones first.
- The sales manager manages contracts and their variations until engineering projects take them over.

### D-131 · 2026-12-23 · Accepted — Contract screens (P4-10)

**Context.** P4-10 puts the contracts of D-130 in the app, under Work, after tenders (SCREEN_INVENTORY §4).

**Decisions**

- **A contract's page** follows the quotation's: its card, its approval with what may be done next, its terms, and, with `contracts.financials.view`, its cost and margin. Then its milestones (changed while it is a draft or returned, with a notice while they don't come to the value), its guarantees, its variations and amendments, and its documents. Signing, completing, and terminating open one form, whose `step` says which, as the quotation's customer steps do (D-128).
- **The API now says which approval a contract and a variation are in** (`approval`, the `RecordApproval` of D-104), as quotations and leave do, so the page shows the approval's progress and whoever sent it may withdraw it. A variation read on its own is a `VariationDetail`: its contract's title and currency, its approval, and whether the caller may change it (`can_manage`) and answer for the customer (`can_answer`), as a contract has `can_manage_variations`. The list of a contract's variations stays `VariationRead`, so it reads no approvals.
- **A variation has a page of its own** (`/contracts/variations/[variationId]`), as its approvers open it from `/contract-variations/{id}`. The approvals engine opens contracts and variations through `recordRoute`, and notifications and the search through the allowlist of links (D-091).
- **A contract is made from the quotation's or the tender's page**, which offers "Make a contract" once it is accepted or won, with `contracts.create` and the module on; or from the list, choosing an accepted quotation or a won tender. The form asks the list whether one was made from it already (`?quotation_id=`, `?tender_id=`): if so it says which and opens it, instead of sending what the API would refuse (`409 contracts.already_converted`). Sales and tenders don't import contracts, which imports them for their pickers, so no feature depends on another in a circle.
- **Only the conversion's essentials are asked when making one**: the source, the title, the owner, and the days. The advance, retention, warranty, value, and payment terms are changed in the contract's own form, as the API copies them from the source.
- **Whether a percentage is right** (`isPercent`) moved to `validation/decimals.ts`; CRM and sales had their own copies, and contracts would have been the third.
- **"Make a contract" is one shared hook** (`useContractOffer`, `@/hooks`), which the quotation's and the tender's actions use, as the two pages would otherwise build the same item. A contract's page links back to its quotation or tender only for whoever may open it (`sales.view`, `tenders.view`).
- **A milestone's or a guarantee's form** takes the part it saved from the contract the API answers with (`changedPart`): the one of its id, or the one the contract didn't have before.
- **The `brandingLogo` route is gone.** P4-07 left it in the registry without a screen, as the logo went on the Branding screen (D-128); the route registry's test found it.

**Not in this item:** the sales figures on Home (P4-11).

### D-132 · 2026-12-23 · Accepted — Importing customers, the shared import, and the sales figures on Home (P4-11)

**Context.** P4-11 imports customers and their contacts from a file (Q-013), the second import after the employees' (D-112), and puts sales figures on Home.

**Decisions**

- **What two imports have in common is in the shared layer.** In the API, `shared/services/imports/`: reading a CSV file (UTF-8, the headings, the rows, their limits), reading a cell (a day, yes or no, a whole number, a code, a word), the problems and their first hundred, reading a part of a row into a module's schema, taking the caller's upload, and rehearsing the import in a savepoint for the check. In the app, `ImportColumnsCard`, `ImportCheckCard`, and `useFileImport`. The employee import is rewritten on them and behaves as before.
- **The generic problems have codes of their own, `imports.*`** (such as `imports.not_a_date` and `imports.unknown_code`), with their messages in the core catalog; a module keeps only its own, such as `employees.import.repeated_code` and `crm.import.no_name`. The employee import's generic codes were `employees.import.*` until now; the app never read them.
- **A file of customers has a row for each contact.** Rows with the same `customer_ref`, the file's own name for a customer, are one customer: its details are on its first row, and a later row with details is a problem (`crm.import.details_on_later_row`). A customer with nobody to talk to yet has a row of its own. The first contact of each customer is the primary one. At most 500 rows.
- **The segment is named, in English or in Arabic,** as segments have no code (`imports.unknown_name` otherwise). The kind, the country, and the currency are as the API takes them; `allow_same_name` is as the customer form's confirmation.
- **Whoever imports is the customers' account manager,** as with a customer made on the form. It takes `crm.create`, at any scope. Each customer and contact goes through the same service as the form, so its rules, duplicates by name included, and its audit apply. All or nothing: `409 crm.import_has_problems` when something changed since the check.
- **The screen is in the CRM's set-up** (`/crm/customers/import`), for whoever has `crm.create`.
- **`GET /quotations/summary`** counts the quotations in each status and sums their current revisions' totals by currency, over what the caller's list would show, with the list's filters. The money is never added across currencies.
- **Home shows the quotations awaiting the customer's answer** (`sent`): how many, and what they come to, for whoever has `sales.view` while sales is on. It opens the quotations. The open pipeline was already there (P4-04).

**Not in this item:** the file EMS has is still to be seen (Q-013); suppliers, products, and opening balances come with their modules.

### D-133 · 2026-12-23 · Accepted — The Phase 4 gate (P4-12)

**Context.** The gate checks the phase as a whole ([report](gates/PHASE_4_GATE.md)). Each module has its own tests; no test followed one sale from a lead to a signed contract.

- **Workflow A has its test,** `backend/tests/workflows/test_sales_to_contract.py`, beside Workflow D's (D-113): steps 1 to 7 over the API, as the sales engineer, the sales manager, and the general manager would. Phase 5 continues it with the project.
- **Contracts have a race test** (`contracts/tests/test_concurrency.py`): the same quotation converted twice at once becomes one contract. The database's unique index decides, and the service turns its refusal into `409 duplicate_record`.
- **A missing record says "Not found"** (`ErrorState`, for any `404`), with the API's message and the reference, but without Retry, which can't bring it back. The API doesn't say whether the record doesn't exist or is kept from the caller (SECURITY §4), and the app doesn't either.
- **The walk-through's general manager signs in with a synthetic authenticator,** as the role requires two-step verification. Its secret was kept only for the walk-through and deleted with its database.
- **The role templates' test knows tenders and contracts.** P4-08 and P4-09 seeded their grants as in PERMISSIONS §6.3, but `access/tests/test_templates.py` wasn't told, and only the gate's full run reaches it. Its table now holds both columns, written out from §6.3. The project engineer's `V·proj` waits for projects (Phase 5), like the project manager's narrower scope (D-130).
- **One Pillow advisory is accepted until Pillow fixes it:** CVE-2026-137940 (GHSA-rr9w-vmjp-9cg9). `ImageMath`'s integer divide and modulo crash on a crafted 32-bit TIFF. Pillow 13.0.0 is the latest release and lists no fix. Nothing in the app or WeasyPrint calls `ImageMath`, and uploads open only JPEG, PNG, and WebP (D-092). `scripts/ci/backend-checks.sh` ignores that advisory by its id, and only it: any other one still fails the build. Remove the exception when a fixed Pillow is released.
- **Three npm advisories are accepted by id, as out of the app's reach.** All three are high, published after the lock last changed, and fixed only by a downgrade to Expo 52 or react-native-svg 10. GHSA-rwwr-mcmf-whxp is in `plist`, which Expo's config plugins use to read the project's own files at build time; it isn't in the app. GHSA-42h4-gpjh-8xhf is in `domutils`, under react-native-svg's CSS entry, which the app never imports (it draws with `Svg` and `Circle` alone). GHSA-67qx-9g9r-35qr is `domutils`' feed parser, which nothing calls. `npm audit` can't leave out one advisory, so `scripts/ci/npm-audit-gate.mjs` reads its report: any other high or critical advisory still fails the build, and an accepted one that npm stops reporting is named, to be taken off the list. It amends the audit step of D-076; the script has self-tests beside the file-length check's.
- **The web admin app stays deferred (Q-017).** Nothing in Phases 1 to 4 needed a wider screen. The finance back-office is where a phone is weakest, so the question comes back at the Phase 6 gate, before Phase 7. Starting a web app remains the owner's decision.

*Amended 2026-12-23:* the owner signed Phase 4 off and kept the four accepted advisories. The Phase 4 modules are on by default since then.

### D-134 · 2026-12-23 · Accepted — Claude's folder, so every session starts the same

**Context.** The owner asked for one folder with everything related to Claude, so that every session is the same. How the owner drives the work, what they asked for, and what was learned were kept in memory notes on one computer, and the walk-through scripts in a cache folder beside them, with paths into that computer's home folder.

- **`.claude/` in the repository** ([README](../.claude/README.md)), committed and pushed at the owner's choice. Claude Code reads it in every session on any computer.
- **`.claude/rules/working-agreement.md`** holds the owner's standing instructions: what their words authorize, what is always asked first, keeping the computer light, reports, privacy, and the lessons of the gates. CLAUDE.md imports it, so it is loaded with the rules. A standing instruction from the owner goes there, not into one computer's memory.
- **Slash commands** (`.claude/commands/`) for the usual steps: `/resume`, `/next-item`, `/item-checks`, `/phase-gate`, `/sign-off`.
- **The walk-through kit** (`.claude/walk/`): the Phase 4 scripts, cleaned up, with paths worked out from where they live. A run's passwords, authenticator secrets, pictures, and logs stay in `~/.cache/ems-erp-gate`, readable by the owner only; nothing secret is in the repository. `phase4/` is the example a later gate copies.
- **Where the work stands** stays in IMPLEMENTATION_STATUS and the git history, never in the folder or in memory.
- Nothing here is part of the product, and no check or limit applies to it beyond the secret scan.

### D-135 · 2026-12-27 · Accepted — Projects, and the `project` data scope (P5-01)

**Context.** Workflow A8 starts a project from a signed contract. PERMISSIONS §3 has had a `project` scope since Phase 1, which reached nothing without projects.

- **A project starts from an active contract that the caller sees,** and takes its customer, and by default its title and dates. A contract has one project: the service says `409 projects.contract_has_project`, and a unique constraint decides a race (Q-025's default). A project without a contract came with D-138.
- **What it is worth is read from the contract, not copied,** since amendments change it. `projects.costs.view` shows it; without that, the field is left out.
- **Its analytic account** is made with it, follows its name, and goes out of use when the project is closed, cancelled, or deleted.
- **States:** `planning → active ⇄ on_hold`, `active → completed → closed`, and `cancelled` from the first three. On hold and cancelled say why. Completing makes the progress 100. Closed and cancelled are final: neither the project nor its members change (`409 projects.project_over`).
- **Deleting** is for one still in planning without documents, a mistake. Its contract can then start another.
- **Members are employees,** not accounts: somebody without an account can work on a project. At most 200.
- **The `project` scope** reaches the caller's own records, and the projects they manage or are a member of. `projects` registers the query (`project_reach`), as `employees` registers placements, so `access` doesn't import it. It adds `project_ids` to `Reach`, which other modules can match (P6-15).
- **Role assignments over one project** stay refused until P5-04: until then, members say who works on a project.
- **A narrower grant** reaches a project by its members, its manager, its department, or its branch. Whoever looks after the contract also sees its project, but doesn't change it by that.
- **Handing a project over** follows the rule of D-122: a project manager, whose grant is their own projects', can't give one to somebody else. An organization-wide grant can.
- **The role matrix is followed carefully:** the engineers get to see projects now, and to change tasks when there are tasks (P5-02). Only `super_admin` deletes projects and sets up their types by default. `projects.categories.manage` is new.
- **An organization starts with** the eleven types of requirements §13, also the organizations there were before.
- **The module is off by default** until Phase 5 is signed off. Migration `6c7c59af59f8`.

### D-136 · 2026-12-27 · Accepted — The plan of a project (P5-02)

**Context.** Requirements §13 ask for a work breakdown structure, tasks with dependencies, and milestones. Workflow A10 already gives the contract its billing milestones (P4-09).

- **The structure (WBS)** is a tree of named parts. Their codes, such as `1.2.1`, are worked out from where each stands, not kept, so a move never leaves a wrong one. At most 500 parts, 6 deep. Only an empty part is removed.
- **Tasks** are numbered within their project, at most 2,000. A task may have **subtasks, one level**, which stand in the structure where their task does.
- **Dependencies** say what has to be finished before a task starts. **They never form a loop** (`409 projects.task_loop`). The check counts subtasks too, because a task is done only after them.
- **Every change to a plan locks the project,** so two changes at once, each fine alone, can't close a loop together or take one number twice.
- **States:** `todo → in_progress ⇄ blocked`, `in_progress → done`, `done → in_progress` (reopened), and `cancelled` from the first three. Blocked and cancelled say why. A task starts only in an active project and once what it depends on is done or cancelled. It is done or cancelled only after its subtasks are.
- **Who plans, and who works:** `projects.tasks.manage` plans, and is given to the project manager and the project engineer over their projects. Whoever a task is given to moves it on with `projects.view` alone; they can't change its plan or cancel it.
- **Only members get tasks,** at most 20 for each task, and they are told. A member with unfinished tasks stays a member (`409 projects.member_has_tasks`).
- **Milestones are the project's own.** One may stand for a payment of the contract, and a payment for one milestone at most. **Reaching it bills nothing:** invoices come with Phase 7. If an amendment takes the payment off the contract, the milestone stays without it. The payments' amounts need `projects.costs.view`.
- **The project's progress** was what its manager entered until D-138, which works it out from the tasks. Actual hours come from timesheets (P5-06).
- **Names in the API:** the schemas are `ProjectTask…`, since `approvals` has `Task…`, and two of one name would rename the app's types.
- Migration `fef38186b837`.

### D-137 · 2026-12-27 · Accepted — The budget of a project (P5-03)

**Context.** Workflow A9 approves a project's budget. ACCOUNTING_RULES §6 asks for budget, committed, and actual without counting anything twice, and purchases ask a `budget_provider` (B2, D-167).

**The budget**

- **By cost type:** material, labor, transport, subcontractor, and miscellaneous (requirements §13). A budget has 1 to 200 lines, each with a type, an amount, and a description if wanted.
- **In the organization's base currency,** as the ledger is, whatever the contract's.
- **It is approved in revisions.** One stands and one at most is being prepared, which the database enforces too. An approved one never changes: the next takes its place in the transaction that approves it, and says why. Earlier ones are kept.
- **States:** `draft → in_review → approved, rejected, or returned`; `returned → in_review`; `in_review` or `returned → draft` (withdrawn); `approved → superseded`.
- **A project whose budget was sent for approval isn't deleted.** A draft goes with its project.

**Its approval**

- Through the engine, with a request type that the organization sets up. **No amount comes with the system: the owner sets them.** A step may test the total, how much the budget changes, and whether it is a revision.
- Neither whoever sends it nor whoever wrote it approves it (SoD-01). Its approvers read it while they decide, without a permission.
- **No `projects.budgets.approve`:** approving is the workflow's, as for contracts (D-130). The new permissions are `projects.budgets.view` (sensitive), for those who see costs, and `projects.budgets.manage`, for the project manager.
- **The resolver `projects.project_manager`** finds the manager of a budget's project. Timesheets (P5-06) and purchase requests (P6-15) are added to it with their items.

**What was spent**

- **Committed:** approved orders for the project, for what is still to come. **Actual:** the costs that the ledger posted on the project's analytic account, which are expenses and work in progress.
- **Received** is a third figure, for what came and isn't in the ledger. Postings from purchases come with Phase 7: until then a delivery would leave `committed` and appear nowhere, and money already spent would look free. **Phase 7 has to take out of it what it posts.**
- `remaining = budget − committed − received − actual`. It may be below zero.
- **No exchange rate is guessed.** While an order's currency has no rate today, committed, received, and remaining are unknown, and the answer names the currency.
- **Only totals are compared, not cost types:** neither an order nor a ledger account says which cost type it is. Matching them needs a rule from the accountant.
- **The budget provider** (`services/spending.py`) answers within, over, or not known, without the orders of the request that asks. It is registered when projects become a source of purchases (P6-15). Until then no order is for a project, and the figures from orders stay zero.
- `procurement` gets an `interface.py` with `ordered_for`, and `finance` offers `analytic_costs`.
- Migration `37a6806f7c42`.

**Not in this item:** reservations and issues of stock for a project (P6-15, which also decides how they and `received` avoid counting the same goods twice), the budget after a variation (P5-08), and the screens (P5-12).

### D-138 · 2026-12-27 · Accepted — Projects without a contract, one project for each contract, and progress from tasks

**Context.** The owner answered the three questions that P5-01 and P5-02 left open (Q-025 among them): a project may exist without a contract; a contract doesn't have several projects; and the progress is worked out from the finished tasks.

- **Without a contract:** such as internal work. It needs a name, may name a customer that the caller sees, and has no value and no payments for its milestones. Everything else is the same: its plan, members, budget, and analytic account. `projects.create` is enough to start one, as for the others.
- **With a contract** nothing changes: the customer is the contract's, and naming one is refused. The database keeps a contract with its customer.
- **One project for each contract is final,** no longer a default: there is no setting for several.
- **The progress is the share of the tasks that are done.** The owner gave no weights, so each task counts the same. A cancelled task doesn't count. A task with subtasks counts by them, so no work counts twice. It is rounded down, so 100 means that everything is done, and it is 0 without tasks. A completed project is 100, whatever its tasks say.
- **Nobody enters it any more,** and it isn't stored: it is counted when a project is read, with one query for each page, so it can't differ from the tasks. The column goes with what managers had entered.
- **Not possible yet:** giving a project its contract after it was started. If work often starts before the contract is signed, that is a small addition.
- Migration `60799572a8c6`.

### D-139 · 2026-12-28 · Accepted — The project screens, and roles over one project

**Context.** P5-04 brings projects into the app: the list, a project with its members and documents, starting one, and the types of projects. It also ends what D-072 left refused, a role given over one project.

- **A role over one project reaches that project alone:** not the others its holder manages or works on, nor their own records. The `access` module asks the projects module whether a project is there and still goes on: an unknown one is refused with `invalid_reference`, and a closed or cancelled one with `inactive_reference`. Without the projects module it stays `422 access.scope_not_supported`.
- **What such a role doesn't do:** its holder starts no projects by it, and can't put somebody else in charge of theirs. For the app, though, they hold the grant, so "New project" shows and the API refuses it. That is accepted for now: roles over one project are meant for running or reading it.
- **In the app** the place "One project" is offered to whoever sees projects, while the organization uses them.
- **Starting a project** is one form with a choice: from a signed contract, or without one (D-138). A contract that already has a project says so and opens it. An active contract offers "Start its project", through a shared hook, as `contracts` may not reach `projects` (Rule §7).
- **Moving a project on** is one form with the day, the reason, or both, as for contracts (D-131). Resuming asks for nothing, so it is a plain action. The progress is shown, never entered.
- **The types of projects** are in the organization's settings, under "Projects".
- **Links to a task or a budget** in notifications open nothing in the app until their screens come (P5-05, P5-12).
- **The seed** has two projects, one from its signed contract and one without, with members, tasks, and a milestone. One engineer holds a role over the first.
- No migration.

### D-140 · 2026-12-28 · Accepted — The planning screens

**Context.** P5-05 brings a project's plan (D-136) into the app: its tasks in a list and on a board, one's own tasks, the milestones, the timeline, and the parts of the work. The API has all of it, so nothing changes there.

- **One page for the plan,** with four tabs: tasks, board, timeline, and milestones. The parts of the work have a page of their own, as an outline.
- **The board** has a column for each status except cancelled, with the first ten tasks and the way to the rest, which the list shows. A card moves by a button, not by dragging, as opportunities do. Only whoever plans the project has the button there: the list doesn't say which tasks are the reader's own, so they move those from the task's page.
- **The timeline** is read only, one level of the work at a time (SCREEN_INVENTORY §6). A part spans the tasks in it. Everything shares one width, from the first day to the last of what shows, with a line for today. Subtasks and cancelled tasks are left out, and what has no days says so. Each row also has its days in words, so nothing is told by the bar alone.
- **A task has a page of its own,** `/projects/tasks/[taskId]`, not under its project, as a notification opens it.
- **The steps of a project and of a task** share one form for the day or the reason. Going on after a block and reopening ask for nothing, so they are plain actions.
- **Whoever left the project keeps their tasks,** as the API has it. The task's form still lists them, so that a change to the others doesn't drop them unseen.
- **Reaching a milestone** is recorded for today, and changes nothing in the contract: billing comes with Phase 7.
- **Assigned tasks offline** come with the offline work of P5-07, not here.
- No migration.

### D-160 · 2026-12-24 · Accepted — Phase 6 is built beside Phase 5

**Context.** The gate rule says that no phase starts before the one before it is signed off (DEVELOPMENT_ROADMAP, requirements §38 rule 22). The owner asked to start Phase 6 while a teammate starts Phase 5. That is the owner's explicit change of the rule (Rule §0), for these two phases only.

- **Why it can work:** `projects` depends on `procurement` and `inventory`, never the other way round (ARCHITECTURE §7). Purchase requests, reservations, and issues name their source by type and id, and the budget check asks a registered provider. Two backlog items wait for Phase 5: projects as a source (P6-15), and the gate (P6-16).
- **What doesn't change:** Phase 6's gate comes after Phase 5's sign-off, and the modules `inventory` and `procurement` are off by default until Phase 6 is signed off.
- **Decision numbers:** D-135 to D-159 are kept for Phase 5, and Phase 6 starts at D-160, so that two branches never give one number to two decisions. The numbers in between that stay unused are left out.
- **Migrations:** the two phases start from the same head. Whoever merges second points their first migration at the other's last one; no merge migration is needed.
- **The rest of the rules for working side by side** are in DEVELOPMENT_ROADMAP §7a, with the backlog.

### D-161 · 2026-12-24 · Accepted — The product catalogue (P6-01)

**Context.** Requirements §15 ask for equipment, spare parts, and consumables with their categories, manufacturers, brands, model and part numbers, barcodes, units, and specifications. Stock (P6-02), purchasing, and later a quotation's lines all name a product.

- **The catalogue is the whole organization's,** whichever branch keeps a product in stock. `inventory.view` at any scope reads all of it, and `inventory.products.manage` changes it only with an organization-wide grant. So the warehouse manager, whose other grants are their branch's, holds that one for the organization. From P6-02 on, a branch's grant limits the warehouses and the stock.
- **One permission for the catalogue and its lists:** products, categories, manufacturers, and units.
- **A product is entered once.** A barcode is unique in the organization, and so is a manufacturer's part number. Both are database constraints, so two people adding the same one at once get one product and one `409 duplicate_record`. A part number without a manufacturer isn't compared.
- **The scanner has a lookup of its own,** `GET /products/by-barcode?code=`, which matches exactly, case included. A list filter would split a QR code at its commas. It also finds a product out of use, with its status, so whoever scans it is told.
- **Tracking** is none, by lot, or by serial number. A service has none. What has serial numbers is counted in whole units: `409 inventory.serial_needs_whole_unit`.
- **A unit's decimal places never change** once it is made, because quantities rely on them. Another precision is another unit.
- **Specifications are typed rows,** not free JSON: a label and exactly one value, which is a text, a number with its own unit, or yes or no. At most 50, in order. A change sends all of them; rows are changed in place, so the audit trail shows only what changed, and the product's version moves with them.
- **The category tree** uses the shared tree service (`shared/services/tree.py`). Its changes run one at a time under an advisory lock, since two moves that are each fine could make a loop together.
- **Every organization starts with** ten usual units and the twelve equipment categories that the requirements name, also the organizations there were before. All of them can be renamed and taken out of use.
- **Datasheets** are library documents linked to the product (D-125). A product that keeps documents isn't deleted.
- **The project roles** (project manager, project engineer, site engineer) get inventory with the `project` scope (P6-15), as the role matrix gives it to them only for their projects.
- **The module is off by default** until Phase 6 is signed off.

**Not in this item:** the screens and the scanner (P6-04), what is in stock (P6-02), reorder points (P6-03), prices, which are a supplier's (P6-06), and pictures of products. What a product may still change once it has stock, such as its unit and its tracking, is decided with the stock in P6-02.

### D-162 · 2026-12-24 · Accepted — Warehouses, stock, and what it cost (P6-02)

**Context.** The owner chose the **weighted average** as the valuation method (Q-002, 2026-12-24). The accountant still validates it before Phase 7 posts it (ACCOUNTING_RULES §12). D-023 had settled an immutable ledger of moves with running totals beside it.

**Warehouses**

- A warehouse belongs to one branch, for good, and its bins to it. Otherwise the history that a branch sees would change with it. A new warehouse gets a first bin, `MAIN`, so a small one needs no thought about bins.
- **A branch's grant reaches the branch's warehouses,** their stock, and the operations from or to them. An organization-wide grant reaches all of them. A department's, or one's own, reaches none: the department manager and the maintenance engineer read the catalogue, and their requests come with later items.
- Neither a warehouse nor a bin goes out of use while something is in it, and a branch stays active while one of its warehouses is.

**Moving stock**

- An **operation** is a receipt, an issue, a transfer, or a return, with its moves and one number (`STK-2026-00001`). It is recorded whole or not at all, and needs an `Idempotency-Key`. PostgreSQL refuses to change or delete an operation or a move. A mistake is put right by another operation.
- **One service writes stock** (`services/ledger.py`): the move, what is in the bin, and the cost, in one transaction. Each operation locks the products' cost rows first, in one order, so two moves of one product run one after the other, and two operations never wait for each other. The database also refuses a quantity below zero, and an item with a serial number in two bins.
- **A serial number is received once.** After an issue it comes back by a return, never by a second receipt. A lot keeps its expiry date.
- **A return names the issue's move,** and no more comes back than went out. It may come back to another warehouse.
- **A transfer is one step,** by somebody whose grant reaches both warehouses. Stock on its way isn't followed.
- An expired lot can still be issued, and its date shows. Refusing it would be a rule for the owner to give.
- **Once a product has moved,** its unit and its tracking never change, and it can't become a service: the ledger counts by them. This is what D-161 left open. A product out of use receives nothing new, and what is left of it can go out.

**Costs**

- One average for a product **in the whole organization**, in its base currency. A receipt moves it. An issue and a transfer don't.
- **A move's value is rounded to the currency's minor units,** as it will be posted, and the value in stock is exactly what came in less what went out. An issue takes its share of that value, and the last one takes all that is left, so no value stays behind without stock.
- **A return comes back at what it was issued for,** not at today's average. Once all of an issue came back, so did all of its value.
- **A cost is never guessed.** A receipt that states none comes in at the average, and the first receipt of a product must state one (`409 inventory.cost_unknown`). Zero is a cost, for what was free.
- **Costs need `inventory.valuation.view`:** without it they are left out of every response, and a receipt can't state one (`403`). So a warehouse keeper can receive what already has an average, and the warehouse manager enters the first receipt of a new product. The audit trail records costs as redacted.

**Not in this item:** where an issue goes to. `source_type` and `source_id` come with the first source: reservations (P6-03), purchase receipts (P6-10), and projects (P6-15). Until then, an operation has a note. Reservations, counts, adjustments, damaged stock, and the approved exception to negative stock are P6-03, the screens are P6-05, and posting to the ledger of accounts is Phase 7.

### D-163 · 2026-12-24 · Accepted — Stock that is reserved, counted, and put right (P6-03)

**Context.** SoD-08 wants somebody else than the requester to approve an adjustment, the owner's requirements allow negative stock only by an audited, approved exception, and D-162 left reservations, counts, and damaged stock to this item.

**Approval**

- **By permission, not by the workflow engine.** Whoever moves stock (`inventory.moves.create`) asks for an adjustment or an exception, and somebody else with `inventory.adjustments.approve` or `inventory.negative_stock.approve` decides. The service refuses the requester (`403 inventory.own_request`), whatever permissions they hold, and so does a check in the database. PERMISSIONS §8 gives SoD-08 to the inventory service. An approval by several levels, or by value, would be a rule for the owner to give, and would then use the engine.
- Only whoever asked withdraws a request that nobody decided on. Rejecting needs a note.
- Nobody is notified yet: those waiting are listed with `status=pending`.

**Reservations**

- A reservation is of one place: a product in one bin, with its lot or serial number. Only an issue that names it takes that stock. Everything else takes what is free: on hand less reserved.
- It is for a record of another module (`source_type`, `source_id`) or for what its note says. `inventory` is below those modules, so each registers its types in `registry.stock_sources`, with a check of who may take stock for a record. **None is registered yet:** projects come with P6-15, and work orders with Phase 8.
- It is `consumed` once all of it is issued. Releasing it frees the rest. It never expires by itself.

**Damaged stock**

- A bin may be for damaged stock (`holds_damaged`, set when it is made, for good). Moving stock into it says that it is damaged. From there it is neither issued nor reserved, and it counts as on hand and not as available. Repaired, it is moved back. Past repair, an adjustment takes it out.

**Adjustments**

- Lines say how much more or less there is. **Nothing moves until the approval,** which carries all of them out in its own transaction, as one operation of the kind `adjustment`, on the stock as it is by then. What the ledger couldn't take is refused when it is asked for, and again when it is approved.
- What is missing goes out first and what was found comes in after it, so an item that lies in another bin than the ledger says is put right by one adjustment. A serial number that was taken out is `scrapped`, and may be found again.
- What was found comes in at the average, or at a cost that somebody with `inventory.valuation.view` states. As before, a cost is never guessed.

**Counts**

- A count is blind: what the ledger expects shows only once the count isn't open any more.
- **The warehouse goes on working.** Each line keeps what the ledger said when it was counted, and the difference is between those two, so what moves later is no difference.
- Completing a count makes one adjustment of its differences, asked for by whoever completes it. A warehouse has one count at a time, and none while the last one's differences wait: they would be adjusted twice.
- What a phone counts offline reaches the ledger later than it was seen. P6-05 settles that: a line says when it was seen (D-165).
- Missing stock that is reserved, or a product that never had a cost, stops the count from being completed, and the error names the line. The reservation is released, or a find with its cost is approved, and the line is counted again.

**Negative stock**

- Off by default (`inventory.negative_stock_exceptions`). An exception is for one product in one bin, up to a quantity, from its approval until it is closed, which waits until the bin is back at zero. Turning the flag off stops those already approved too.
- **Only issues use it,** never transfers, reservations, or adjustments, and never items with serial numbers, damaged stock, or a product that never had a cost.
- **What goes out below zero goes out at the average.** What comes in next covers it first. The difference between the two costs is kept on the move (`cost_variance`), and is no part of the stock's value: otherwise a few items left would carry all of it. So the value on hand is what came in, less what went out, less the variances. **For the accountant to validate,** with Q-002: Phase 7 posts the variance, and ACCOUNTING_RULES has no posting for it yet.

**Reorder points**

- A rule for a product in a warehouse: a minimum, a reorder point at or above it, and how much to order. `/reorder-rules/due` lists what to order: the available quantity is at the point, or below. What is already ordered isn't counted until purchase orders exist (P6-09).

### D-164 · 2026-12-24 · Accepted — The catalogue's screens, and reading barcodes (P6-04)

**Context.** The catalogue has had its API since P6-01 (D-161). Whoever stands in a warehouse has the product in their hand and not its number, so the app must find it by its barcode.

**The camera**

- **New dependency: `expo-camera`,** Expo's own package, which ARCHITECTURE §5 already named. It reads the codes on the device: nothing is sent anywhere, and no picture is taken or kept. Its microphone permission is switched off, as nothing records sound. Expo Go includes it; **a development build must be made again.**
- **Opening a scanner is asking for the camera,** so the system's question comes at once, the first time only. Once it was refused, the screen says why it is needed and offers to allow it, or opens the settings when the system no longer asks.
- **The barcode can always be typed,** also without a camera or its permission.
- It reads EAN-13, EAN-8, UPC-A, UPC-E, ITF-14, Code 128, Code 39, Code 93, QR, and Data Matrix. What can't be a product's barcode (1 to 200 printable characters, as in the API) is said to be unreadable, and isn't sent.
- `BarcodeCamera` is shared, since goods receipts (P6-13) scan too. Within a form it opens in `AppModal`, built now, so that what was entered stays.

**Finding a product**

- The product found opens over the scanner, which is ready for the next one on the way back. The camera is off while another screen is on top.
- A barcode that no product has is said to be missing. Whoever manages the catalogue is offered a new product with it filled in.

**The catalogue**

- **A category in the filter covers the categories under it.** The app sends the ids of the whole branch, and the API takes at most 50 values in a filter. No organization is near that with the usual twelve categories; one with a branch of more than 50 needs a filter in the API that knows the tree.
- The lists of categories, manufacturers, and units show only to whoever has `inventory.products.manage`. Everyone else sees them on the products.
- A unit's decimal places can be chosen only when it is made (D-161).
- Specifications are edited one at a time, up to 50, and saved with the product.
- Products are read online only. Drafts of counts are the only offline work planned for this module (P6-05).

**The seed** adds nine synthetic products of every kind and tracking, with two manufacturers and two categories. Their barcodes start with 2, the range GS1 leaves to each shop, so they are no real product's.

**Not in this item:** what is in stock (P6-05), and pictures of products.

### D-165 · 2026-12-24 · Accepted — The stock screens, and counting without a network (P6-05)

**Context.** Stock has had its API since P6-02 and P6-03 (D-162, D-163). A warehouse often has no network between its shelves, so a count has to go on without one, and D-163 left open what a count that arrives late is compared with.

**A count that arrives late**

- **A counted line says when it was seen** (`counted_at`; left out, it is now). The API compares it with what the ledger held at that moment, so what moved since is no difference.
- That moment lies between the opening of the count and now, give or take two minutes for the phone's clock. Anything else is refused as `out_of_range`, and the app says that the device's clock seems to be wrong.
- **Whoever looked last at a place is right,** whatever arrives last. So sending a line again does no harm, and several people may count at once.

**Counting without a network**

- The open counts, a count, and all of its lines are kept on the device, encrypted (D-105), once they were opened while connected. An open count holds no expected quantities and no costs, so none are kept. Lines are searched and scanned on the device.
- Each counted line is a change of its own in the queue, and only a later count of the same place takes its place. For that, a queued `PUT` may be one `part` of a record, is `named` for the list of changes, and `merges` what was accepted into the kept list. All the lines are asked for again once, after the last one has arrived, and not after each.
- **Completing a count needs every line counted and sent,** and a network. So does adding something that isn't on the count.

**The forms**

- **What goes out is chosen from the stock on hand:** product, bin, and lot or serial number at once, with how much is free. What comes in names its product and bin.
- A correction is asked for as "more" or "fewer" than recorded, so nobody types a sign. One adjustment therefore doesn't mix the two.
- A return goes into one bin. What belongs in several is returned in several documents.
- Costs show only with `inventory.valuation.view`.
- Whoever asked for an adjustment sees that somebody else has to decide, and may withdraw it (SoD-08).

**The seed** has two warehouses with their bins, an opening receipt, an issue, a transfer, a reservation, an adjustment that waits, and an open count of the main store. The synthetic automation lead is the warehouse keeper, and the engineering manager the warehouse manager.

**Not in this item:** screens for reorder points and for the exceptions to negative stock. Both have their API (D-163), but neither the backlog nor SCREEN_INVENTORY lists a screen for them, so they need a place in the backlog. *(Reorder points got theirs with P6-14, D-174.)* A real source for a reservation or an issue comes with projects (P6-15).

### D-166 · 2026-12-24 · Accepted — Suppliers, their prices, and bank accounts a second person confirms (P6-06)

**Context.** Purchasing needs to know whom it buys from, at what price, and where the money goes. SoD-09 wants a second person behind every change of a supplier's bank details, as a changed account number is a common way to steal a payment.

**Suppliers**

- They belong to the whole organization. `procurement.view` at any scope reads them with their categories, contacts, and evaluations. Everything else needs an organization-wide grant.
- Each is a partner of the ledger from the start (D-095), and has a number (`SUP-00001`), categories the organization chooses (none come with the system), payment terms in days with a note, and a usual lead time. Documents of the library can be linked to it, and search finds it.
- Its tax and commercial registration numbers are kept as stated. Nothing checks them with an authority.

**The approved list**

- A supplier is `unreviewed`, `approved`, or `refused`, with who decided, when, and why. A refusal needs its reason, and an inactive supplier can't be approved.
- **For the owner to decide:** whoever entered a supplier may also approve it. No SoD rule says otherwise, so none was invented. Whether a purchase order needs an approved supplier is settled with P6-09.

**Prices**

- **One flat list, `supplier_prices`,** in place of the planned `supplier_price_lists`: a price is of one supplier, product, and currency, from a quantity on, for a time. Two for the same never overlap in time, which the database holds too.
- They are Confidential (SECURITY §7), so they have a permission of their own, and the audit trail says that a price changed and not to what.

**Bank accounts (SoD-09)**

- **By permission, not by the workflow engine,** as with adjustments (D-163): one person with `procurement.bank_details.manage` asks, and another one approves or rejects. The service refuses the requester (`403 procurement.own_request`), and so does a check in the database.
- **An account's details never change,** and a trigger enforces it. Other details are another account, which may name the one it replaces. The old one is paid to until the new one is approved, and is closed in that moment.
- Only an `approved` account may be paid to. Payments (Phase 7) must read that status.
- Closing takes one person, as it only stops payments. Only the requester withdraws a request.
- The number is sealed (AES-GCM), and lists show its ending. Reading it in full is a request of its own, and is recorded.

**Evaluations** score quality, delivery, price, and service from 1 to 5, and the overall score is their plain average. One is removed, never edited.

**Permissions**

- **Two are new to the catalogue:** `procurement.suppliers.approve` and `procurement.prices.view`.
- **One is renamed:** `procurement.suppliers.bank_details.manage` is `procurement.bank_details.manage`, since an identifier has at most three parts.
- The purchasing officer sees prices, although the matrix gives that role no star: it can't compare or order without them.

**Shared by it**

- The two-person rule, sealed numbers, and bank details were in `inventory` and `employees`. They are in `app/shared` now, and so are the check of a currency and the website field.
- `inventory` has an interface: `check_product` and `named_products`.

**Not in this item:** the screens (P6-12), an import from a file (P6-14), the seed's suppliers (proposed with P6-12), and a notice to those who can approve an account.

### D-167 · 2026-12-24 · Accepted — Purchase requests, their budget check, and their approval (P6-07)

**Context.** Workflow B starts with somebody asking for something to be purchased (B1 to B3). Projects come with Phase 5, so what a request is for, and whose budget it uses, can't be built into `procurement`.

**What a request is for**

- Exactly one of three: a department, a warehouse, or a record of another module. It never changes: one for something else is another request.
- **A source is registered,** as for stock (D-163): `registry.purchase_sources` takes a record type, who may ask for it, and its budget provider. The two registries share their code (`record_sources.py`). Projects register theirs with P6-15.
- Whoever may ask at all may ask for the department they work in, and beyond it for what their grant reaches.

**What it asks for**

- Up to 100 lines. Each names a product of the catalogue, or describes something and names its unit, as for a service or a one-off part.
- A line may say what one is expected to cost, before tax. **A supplier's price is never filled in,** since those are confidential and the requester may not see them.
- The expected total is kept only when every line has a price: a part of it would pass for the whole.

**Who sees it**

- A narrow grant reaches a request through whoever asked for it, its department, or its warehouse. Its approvers read it while they decide, without a grant.

**The budget (B2)**

- It is asked when the request is sent, in the same transaction, and the answer is kept: `within_budget`, `over_budget`, or `not_checked`. The last is said when there is no budget, no total, or no way to compare them. Nothing is guessed.
- Being over budget doesn't refuse a request: it is a fact that the workflow can add a step for.

**The approval (B3)**

- Through the engine, with a request type that the organization sets up. **Thresholds are conditions of its steps, and none come with the system:** the owner sets them. A step may test the expected total with its currency, the budget's answer, what the request is for, the department, and the warehouse.
- **An unknown total passes every step that an amount decides** (D-089).
- Neither whoever sends it nor whoever asked for it approves it (SoD-01).
- An approved request that isn't needed any more is cancelled, with a reason. Orders (P6-09) will say which approved requests can't be cancelled any more.

**Not in this item:** the screens (P6-12), projects as a source (P6-15), and a notice to the buyers that a request was approved. The requester hears it from the engine, and buyers see it in the list of approved ones.

### D-168 · 2026-12-24 · Accepted — Requests for quotation, suppliers' quotations, and the one selected (P6-08)

**Context.** An approved purchase request goes to suppliers, their quotations are compared, and one is selected, with who chose it and why (B4 and B5). Suppliers' quotations are Confidential, and no supplier may ever see another's.

**Asking**

- A request for quotation (`RFQ-2026-00001`) is for **one approved purchase request**, with all of its lines or some of them. An approved request doesn't change, so its lines are read there and not copied. The price that the requester expected isn't repeated: a supplier shouldn't hear it.
- A request may have several, for different lines or asked again. While it isn't approved any more, nothing is sent, written down, or selected for it.
- Up to 20 suppliers, each with one of its contacts. An inactive supplier isn't asked, nor one that was refused for the approved list. An unreviewed one is: whether an order needs an approved supplier is settled with P6-09.
- **"Sent" says that whoever buys has asked. The system transmits nothing to a supplier:** the portal and email come in Phase 9. After it, only the last day to answer changes, and more suppliers may be added. A supplier may decline.

**What they quote**

- Whoever asks writes it down: one quotation for each supplier that was asked, with a price before tax for each line quoted, the delivery, the currency, the last day it holds, and its lead time and payment terms. It is corrected until one is selected. The database holds that it is from a supplier that was asked.
- A quotation that comes after the last day to answer is written down too, and shown as late.
- The paper itself is a document linked to the quotation, for whoever may see its prices.

**The comparison**

- In one currency: the one that all quote in, or the base currency at **the day's rates**. While a currency has no rate that day, its total isn't compared and **nobody is called the lowest**: none is guessed.
- The lowest total is among the complete quotations only. Each line names its lowest too. Late, expired, and incomplete ones are marked, beside the supplier's score and its place on the approved list.
- **`quotation_comparisons` isn't a table:** the comparison is worked out when it is read. Once one is selected the quotations are locked, and the day compared stays the day of the selection. A rate that finance corrects for that day later does show.

**The selection**

- `supplier_selections` has the quotation, who selected it, when, and why. **The reason is always asked for,** also for the lowest. The audit trail has `procurement.supplier_selected`.
- An expired quotation can't be selected, nor one of a supplier that was put out of use or refused since.
- **Nobody selects from a comparison that has changed:** writing down a quotation moves the version of its request for quotation on, and the selection names the version compared. Both lock the same rows.
- **Another one may be selected in place of the first,** as when the supplier withdraws. The audit trail has both. Orders (P6-09) will say from when on that isn't possible.
- **For the owner to decide:** whoever wrote the quotations down may also select one, if they hold both permissions. By default the purchasing officer holds only the first, and the procurement manager holds both. No SoD rule covers it, so none was invented.

**Who sees what**

- A request for quotation is seen by whoever sees its purchase request: which suppliers were asked, what became of it, and who was selected. The prices, the comparison, and the reason need `procurement.prices.view` for the whole organization.
- The audit trail says that a quotation changed, and not its prices.

**Shared by it:** the interface of `finance` has `rates_to_base`, a day's rates for comparing amounts without posting them.

**Not in this item:** the screens (P6-12), a printed request to hand to a supplier, taking a quoted price over into the supplier's price list, and a notice to the requester that a supplier was selected.

### D-169 · 2026-12-24 · Accepted — Purchase orders (P6-09)

**Context.** What was approved for purchase is ordered from a supplier, for a price that somebody other than the buyer agrees to (B6, SoD-05). From then on it is committed. Orders change after they are approved, and what a supplier may still deliver has to stay known.

**What an order is for**

- An order (`PO-2026-00001`) is always for **one approved purchase request**: from the selected quotation of a request for quotation, or directly, with a supplier, a currency, and prices given by whoever makes it.
- Its lines name the request's lines, with a quantity and a price. A quotation fills both in, and either may be changed.
- **Never more than was approved:** a line's quantity, with that of the request's other orders, stays within the request. Drafts count, so two buyers don't order the same goods. While an approved order is being changed, the greater of the old and the new quantity counts, since the supplier may still deliver the old one.
- Approvers are told what the prices rest on (`price_basis`): `quoted`, `above_quotation`, or `unquoted`. A workflow may add a step for the last two.

**Approval**

- Through the approval engine, with a request type that the organization sets up. The `procurement.orders.approve` first planned **isn't a permission**: the workflow names the approvers, as with contracts (D-130).
- **Neither whoever made it nor whoever sends it approves it (SoD-05).** The engine leaves both out, and a database check holds that the maker is never the approver.
- **An order that no step applies to isn't sent** (`409 procurement.order_needs_approver`). The engine approves such a record at once, in the name of whoever sent it. For an order, that would be the buyer approving their own.
- **The supplier must be on the approved list** (`409 procurement.supplier_not_approved`), which D-166 left open. An order for an unreviewed supplier can be drafted, and waits until the supplier is approved. This is the careful choice, and **the owner may relax it**.
- The purchase request must still be approved, and the quotation still the selected one.

**After approval**

- "Sent" says that the supplier has it. **The system transmits nothing to a supplier** (Phase 9).
- Only the contact, the expected day, the shipping method, and the tracking reference change freely. Anything else is a **revision**: with a reason, the order is a draft again, and is approved anew. `purchase_order_revisions` keeps what it was.
- An order is cancelled with a reason, before anything is received (P6-10 adds that limit). A first draft is deleted instead, as nobody has decided on it.
- **While an order stands, its purchase request can't be cancelled and no other quotation is selected** (`409 procurement.already_ordered`). This settles what D-167 and D-168 left open.

**What is committed**

- The total of the last approved revision, with its delivery, before tax. It holds while a further revision is prepared or was rejected, and ends when the order is cancelled. It is never posted (ACCOUNTING_RULES §6). Receipts lower it (P6-10).
- `GET /purchase-orders/commitments` sums it for each currency, by supplier, request, department, warehouse, or source. Currencies aren't added together.

**Who sees what**

- Whoever sees a purchase request sees its orders, without amounts. The amounts, the earlier revisions, and the documents need `procurement.prices.view` or `procurement.orders.create` for the whole organization. An order's approvers see them while they decide.
- The audit trail says that an order changed, and not its amounts.

**Known limits:** somebody else with `procurement.orders.create` may change a draft that they don't send, and approve it if the workflow names them. The engine leaves out two people: the requester, and the maker or whoever sends a returned order again.

**Shared by it:** `services/approval_flow` in the module, for purchase requests and orders.

**Not in this item:** the screens and the seed's purchases (P6-13), a printed order to hand to a supplier, receipts and the statuses that follow them (P6-10, P6-11), taxes on an order (P6-11), and the commitments of a project with its budget (P6-15).

### D-170 · 2026-12-24 · Accepted — Goods receipts, inspections, and returns to the supplier (P6-10)

**Context.** Suppliers deliver in parts, sometimes too much, sometimes damaged. Stock, what an order still expects, and what it commits to have to agree after every delivery (B7, B8), and one correction must not undo another.

**A receipt**

- A goods receipt (`GRN-2026-00001`) is for one order that the supplier has: `sent` or `partially_received`. Its lines name the order's lines, several for one of them when the goods come in different lots or go to different bins.
- **Never more than is still to come** (`409 procurement.exceeds_order`, which says how much is left). No tolerance is invented: when a supplier delivers more and it is kept, the order is revised first or a second one is made. **The owner may set a tolerance.**
- **The stock comes in with the same transaction,** through the ledger of `inventory` like every other move (D-162). What is kept in stock needs its bin, and its lot or serial numbers when it is tracked. Services and described items have none, and are only marked as received.
- **Its cost** is the order's price at that day's exchange rate. Without a rate the receipt is refused (`409 procurement.rate_unknown`), as a cost isn't guessed. Delivery and landed costs join it with P6-11.
- A receipt is never changed or deleted. A mistake is put right by a return with the reason `correction`, and a new receipt.
- `Idempotency-Key` is required for receipts, inspections, and returns.

**What becomes of the order**

- A line keeps `received_quantity`: what came and didn't go back. The order becomes `partially_received`, and `received` once all of it came.
- **What is committed** falls by exactly the price of what came. The order's delivery cost stays committed until all of it came. A received or closed order commits to nothing (ACCOUNTING_RULES §6).
- After the first receipt an order can be neither cancelled nor revised, also when everything went back. `close`, with a reason, ends an order whose rest won't come, and the rest may be ordered again.
- What goes back is expected again, unless the order is closed.

**Inspection**

- `procurement.inspections.record` says how much of a receipt's line is accepted and how much is rejected, in one go or several. A rejection says what was found.
- **What is rejected goes back at once:** the same transaction makes the purchase return and takes the goods out of stock.
- Inspecting is optional, and goods can be used before it: the requirements name no goods that must wait. **The owner may ask for a rule,** such as a bin for goods not yet inspected.

**Returns**

- A purchase return (`PRT-2026-00001`) names lines of one receipt, up to what came with them and didn't go back, with a reason: `damaged`, `wrong_item`, `not_needed`, or `correction`. `rejected` comes only from an inspection.
- The goods leave from the bin they are in now, in any warehouse that the grant reaches. A serial number has to be one of that receipt's. It is then `sent_back`, and may be received again once it is repaired.
- **They leave at the average cost,** like everything that goes out (D-162). The receipt keeps what they cost when they came. The difference between the two belongs to the posting of Phase 7, and **the accountant decides** on it.

**Who does and sees what**

- `procurement.receipts.create` writes receipts and returns, and `procurement.inspections.record` inspections, both within the grant's reach: the order, or the warehouse it is delivered to. A keeper receives for their branch's warehouse what another department ordered. For that, orders are now seen through their warehouse too.
- Costs need `procurement.prices.view` or `procurement.orders.create`, as with orders. The audit trail doesn't show them.
- The requirements set no rule that keeps the buyer, the receiver, and the inspector apart. **For the owner to decide.**

**In `inventory`:** its interface gets `PurchasedStock`, which receives and sends back for the module that purchases. An operation says what record it came from (`source_type`, `source_id`). There is a new kind of move, `supplier_return`.

**Not in this item:** the screens and the seed's receipts (P6-13); invoices, matching, and landed costs (P6-11); posting to the ledger of accounts (Phase 7); the event for assets that are delivered, which comes with the module that listens to it (Phase 8); goods delivered straight to a project (P6-15).

### D-171 · 2026-12-24 · Accepted — Suppliers' invoices, the three-way match, and landed costs (P6-11)

**Context.** What a supplier bills is owed only if it was ordered and came, and never twice (B9). Somebody has to decide on what doesn't match, and not one of those who ordered it (SoD-05). Freight and customs are part of what goods cost, but are known only after the goods came in.

**An invoice**

- It is the supplier's paper, entered once (`SI-2026-00001`) with the supplier's own number. There is no draft and no edit: a mistake is cancelled, with a reason, and entered anew.
- **The same one can't be entered twice** (`409 duplicate_record`): the supplier's number is unique for the supplier, whatever its spaces, its capitals, or the script of its digits. A rejected invoice keeps its number, and only a cancelled one gives it up. This is a database rule. Entering also needs an `Idempotency-Key`.
- It is for one order that the supplier has or had, in the order's currency, with goods of its lines and charges (`delivery`, `customs`, `insurance`, `handling`, `other`). Without an order it bills charges alone, such as a customs broker's.
- **Its tax and its total are the paper's.** No tax rate is known, worked out, or matched. The total has to be the sum of the lines and the tax, but for the paper's own rounding: one smallest unit of the currency for each line and one for the tax. The difference is kept as `rounding`.
- It is due as it says, or else as the order's payment terms say.

**The match** is made when an invoice is entered, and again when asked (`match`), such as once the goods came. These are problems:

| Problem | When |
|---|---|
| `quantity_over_received` | With the order's other invoices, it bills more than came and didn't go back |
| `price_over_order` | A price is above the order's |
| `delivery_over_order` | With the other invoices, the delivery costs more than the order says |
| `charge_not_ordered` | A charge that the order says nothing of |
| `no_order` | It is for no order, so nobody approved the purchase |

- Less, or cheaper, is no problem.
- **The tolerances** are the organization's (`/procurement-settings`): a percentage for quantities, and one for prices and the delivery. **Both are zero until it chooses:** none is invented. **For the owner to set.**
- Without a problem the invoice is `matched` and may be paid. With one it is an `exception`, and says what it billed and what was expected.

**An exception** is accepted (`approved`), or `rejected` with a note, by a holder of `procurement.match_exceptions.approve` **with no part in it** (`403 procurement.involved`): not who entered the invoice, made or approved the order, took any step in the order's approval or acted for somebody there, or revised it. Who sent the order to the supplier, selected its quotation, asked for the goods, or received them isn't counted: the requirements name the order alone. **The owner may widen it.** The database also refuses a decision by whoever entered the invoice. The same permission changes the tolerances.

**What becomes of the order**

- Each line says how much accepted invoices bill. An order that came in full and is billed in full is `billed`, and `received` again when an invoice is cancelled.
- An order with an invoice that stands (`matched`, `exception`, or `approved`) is neither revised nor cancelled (`409 procurement.already_invoiced`), as the invoice was compared with it.

**Landed costs**

- `spread-charges` puts all the charges of an invoice that may be paid over the goods of receipts, by their value or their quantity: the order's own receipts, or any for an invoice without an order. The shares add up to exactly the charges, at the exchange rate of the invoice's day. Without a rate it is refused.
- What went back to the supplier takes no share. What is kept in stock is worth that much more. **What has left the stock already takes its part with it:** the weighted average doesn't know which receipt an item came with, so a share goes to as much of the product as is still there, up to what the receipt brought. The rest is a variance outside the stock's value, as is the share of goods that aren't kept in stock. **The accountant decides** how it is posted.
- It is done once for an invoice. `undo-spread` takes it back from what is still in stock, and cancelling the invoice does so by itself.
- An order's delivery isn't added to its goods by itself: it is spread from the invoice that bills it.

**Who sees it.** Everything about an invoice is an amount, so every permission here needs an organization-wide grant. `procurement.supplier_invoices.view` is new to the catalogue: the matrix lets the accountant see suppliers' invoices, and nothing else let them without the suppliers' prices. The audit trail keeps no amount.

**In other modules:** `inventory` gets `StockCosts`, which adds a later cost to what is in stock and takes it back, in a ledger that is only added to (`stock_revaluations`). `approvals` gets `acted_on`: who took a step in a record's approval, and for whom.

**Not in this item:** the screens and the seed's invoices (P6-13); posting to the ledger of accounts, payments, and suppliers' credit notes (Phase 7); goods delivered straight to a project (P6-15).

### D-172 · 2026-12-24 · Accepted — The first procurement screens: suppliers, purchase requests, requests for quotation, and the comparison (P6-12)

**Context.** The APIs are P6-06 to P6-08 (D-166 to D-168). The screens follow their rules, and hide what the API would refuse.

**Suppliers**

- The bank accounts open on those that wait for a decision, since nobody is told that one waits (D-166). A number is shown in full only when asked for, for as long as the sheet is open.
- Prices, the comparison, and suppliers' quotations are left out, not shown empty, for whoever doesn't see prices.

**Purchase requests**

- A line is a product of the catalogue, or something described with its unit. Whoever doesn't see the catalogue, such as the default IT administrator, describes everything, and asks for a department only.
- **Units of measure can be read by every member.** They were behind `inventory.view`, so that role could be allowed to ask for a purchase and had no way to say how much. A unit's name and decimals say nothing about the stock. Changing them still takes `inventory.products.manage`.
- What a request is for (a department or a warehouse) is chosen once: the API doesn't change it.

**Requests for quotation**

- A new one starts with everything the purchase request needs, and lines can be left out.
- Once suppliers have it, only the last day to answer changes, as in the API, and the form shows only that.
- "Mark as sent" says what it does: the ERP sends nothing to suppliers.
- What a supplier didn't quote stays empty. It isn't a price of zero.

**The comparison**

- One card for each quotation, not a wide table, which a phone can't show. Complete quotations come first, then the lowest total. One whose currency has no exchange rate has no compared total, and says so.
- Selecting sends the version that was read, so that a quotation written down meanwhile isn't missed. The reason is required, and the sheet says when it isn't the lowest.
- An expired quotation or a refused supplier's can't be selected, as in the API.

**Shared parts.** A form's lines, the people to reach, bank details, and revealing a number existed in the CRM, employees, or inventory. They moved to the shared layer now that a second feature needs them (Rule §3).

**Not in this item:** purchase orders, receipts, and invoices, and the seed's suppliers and purchases, which come together (P6-13); taking a quoted price over into the price list; a notice that a bank account waits.

### D-173 · 2026-12-25 · Accepted — The other procurement screens: orders, receipts, inspections, returns, and suppliers' invoices, with the seed's purchases (P6-13)

**Context.** The APIs are P6-09 to P6-11 (D-169 to D-171). The screens follow their rules, and hide what the API would refuse.

**Purchase orders**

- An order from a selected quotation is made on its request for quotation, as a draft with all that isn't ordered yet, and then changed or sent for approval. One without a quotation is made for an approved purchase request. Its prices start empty: what a request expected isn't what a supplier agreed to.
- Making and changing an order needs `procurement.prices.view` in the app: nobody orders without prices.
- Once an order is approved, the form shows only how it comes. Anything else takes "Open for changes", with why, and a new approval.
- "Mark as sent" says that the ERP sends nothing to the supplier.

**Receiving**

- **Quantities start empty.** Whoever receives counts what is there, and doesn't confirm what was ordered. "All of it" fills one line at a time.
- Scanning a product opens its line; its serial numbers are scanned one by one. A product that isn't expected on the order says so.
- One bin is chosen for the whole delivery, and a line may name another. The same thing can be on several lines, for another lot or bin.
- An inspection and a return share one form. Both say how much of what came goes back, and from which bin.
- The cost of what came isn't shown: it is in the organization's currency, and the API gives it without its code.

**Suppliers' invoices**

- The form starts with what came and isn't billed yet, at the order's prices, to be corrected to what the paper says. **The total is typed, not calculated,** so that a line read wrongly shows.
- The tax is typed too. None is proposed (ACCOUNTING_RULES).
- What doesn't match is told in sentences. Whoever had a part in the purchase is told why they can't decide.
- The tolerances are read by whoever sees invoices, and set by whoever decides on exceptions.

**The API** changed in one place: a named product says how it is tracked, so that receiving asks for a lot or serial numbers without `inventory.view`. Choosing the warehouse and the bin still needs it, which the default roles that receive have.

**The seed's purchases.** Three suppliers, three purchase requests, two quotations and a selection, an order received in part with a broken piece sent back, an invoice that matches, and one that waits for the finance manager. A second order and a request wait for approval. A procurement manager and a purchasing officer were added, so that nobody approves their own. No tax is made up. The seed also gives purchase requests and orders an approval by the direct manager, in the synthetic organization only.

**Not in this item:** a printed order; a reminder of orders that are late; suppliers' credit notes and payments (Phase 7).

### D-174 · 2026-12-25 · Accepted — Importing products and suppliers, the catalogue on a quotation, reorder points, and the stock and purchasing figures on Home (P6-14)

**Context.** The last item of Phase 6 that doesn't wait for Phase 5. EMS has products and suppliers already (Q-013), a quotation's lines were described by hand until there was a catalogue, and Home said nothing of stock or purchasing.

**Importing products and suppliers**

- **Both use the shared import** (D-112, D-132): a CSV file, checked before anything is written, all of it or nothing, at most 500 rows. What a file of parties with their contacts needs (rows with the same reference, the first contact as the primary one) moved from the CRM's import into the shared one, which suppliers use too.
- **A product has a row.** Its category, unit, and manufacturer are named by their codes, and have to be there already. Specifications aren't in the file: they are typed values that belong on the form.
- **A barcode or part number that a spreadsheet rounded is refused** (`6.22E+12`), as it would be the wrong number for good.
- **Suppliers come in unreviewed.** The approved list stays a decision made one by one. Several categories go in one cell, by their codes.
- **There is no column for a bank account.** Somebody else has to approve each one (SoD-09), and a file would go around that.
- They take `inventory.products.manage` and `procurement.suppliers.manage`, each organization-wide, as on the forms. Every record goes through the same service as the form, with its rules and its audit.
- **In the app the four imports share one screen** (`FileImportScreen`, `useImportScreen`, `fileImportApi`). Each module gives only its columns and words.

**A quotation's line may name a product**

- `quotation_lines.product_id` is optional: labor, engineering, and special work are still described by hand.
- Choosing a product fills in the description and the unit, and never over something that was typed. **The price and the cost are never filled in:** what the stock cost or a supplier asked isn't what this customer is quoted, and not everybody who quotes may see it.
- The line keeps its own words. A product renamed later doesn't change what a customer was offered. A new revision keeps the product.
- The customer's PDF doesn't show the product's number.
- The picker shows to whoever has `inventory.view` with the module on. Somebody else may still change the line, and it keeps its product.

**Reorder points have screens.** D-165 left them without a place. The figure on Home counts them, and would always have been zero if nobody could enter one. So the list and the form are here, on the API of D-163. Reading takes `inventory.view`, and changing `inventory.warehouses.manage`. Nothing is ordered by itself. The exceptions to negative stock still have no screen.

**Home** gets three figures, each counted by the API and opening its list on the same records:

- **Products to order again,** for whoever sees at least a branch's stock. A narrower grant reaches no warehouse, so it would always say none, and the figure is left out (`reachesBranch` in the widget's requirement).
- **Orders on the way** (sent, or received in part), with what is still committed for whoever has `procurement.prices.view`. The amount is of every approved order, so it also has those that aren't sent yet.
- **Invoices that don't match,** for whoever decides on them.

**The seed** has three reorder points in the main store, two of which have run low.

**Not in this item:** opening stock from a file (a receipt does it today), prices from a file, and making a purchase request out of what is to order again. EMS's own files are still to be seen (Q-013).

## Open — Technical (decide when first needed; no owner input needed)

| Topic | Proposal | When |
|---|---|---|
| Mobile end-to-end tests | Maestro with a development build, in CI (D-086) | When CI runs on GitHub |
| Charts in reports | The app's own charts (D-118) until a report needs more; then an SVG-based library that works with Expo | Phase 10 |
| Database-level tenant isolation (PostgreSQL RLS) | Evaluated in Phase 2 and not adopted yet (D-098). The application-level filter is mandatory either way. | Before Phase 9 (portals) |
| Layer contracts between modules | An AST test already enforces interface-only imports (D-061). `import-linter` could add layer-direction contracts (ARCHITECTURE §7). | When the module count makes it worthwhile |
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
