# CLAUDE.md — EMS ERP

**Read this file before every task.** It summarizes the project's permanent, mandatory engineering rules. The full rules are in [docs/DEVELOPMENT_RULES.md](docs/DEVELOPMENT_RULES.md), referred to below as **Rule §N**. If this file and DEVELOPMENT_RULES.md disagree, DEVELOPMENT_RULES.md wins. Update the two together.

## How Claude Works Here

[.claude/](.claude/README.md) holds everything Claude uses on this project, so every session starts the same: the working agreement below, slash commands for the usual steps (`/resume`, `/next-item`, `/item-checks`, `/phase-gate`, `/sign-off`), and the simulator walk-through kit. Where the work stands is in [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md) and the git history, never in memory.

@.claude/rules/working-agreement.md

## Project Purpose

EMS ERP is the enterprise resource planning system for **Engineering Management Systems (EMS)**. EMS is an engineering company working in BMS, SCADA, water and wastewater automation, industrial automation, IoT, AI, digital twins, data centers, electrical and control systems, software, and maintenance. Egypt is the first market; the system must also support international operations.

**Shape of the system**

- A **mobile app for Android and iOS**, backed by a **FastAPI modular-monolith API**.
- **Single-tenant per deployment** (D-013): `organizations` are the EMS group's companies and legal entities, each with branches. It can be deployed in the cloud or on-premises.
- Bilingual: Arabic (RTL) and English (LTR).

**38 modules** (canonical ids in [docs/MODULE_REGISTRY.md](docs/MODULE_REGISTRY.md)):

- **Platform:** auth, users, access, organizations, audit, settings
- **Shared services:** approvals, notifications, documents, search, calendar
- **People:** employees, attendance, leave, timesheets, payroll, recruitment, performance, employee services
- **Commercial and projects:** CRM, sales and quotations, tenders, contracts, engineering projects
- **Operations:** procurement, inventory, maintenance and field service, assets, QHSE
- **Finance:** a real double-entry ledger
- **Optional:** reporting, dashboard, AI assistant, customer and supplier portals, restaurant

**Where to find things**

- **Business requirements:** [docs/PRODUCT_REQUIREMENTS.md](docs/PRODUCT_REQUIREMENTS.md) (verbatim, from the owner) and [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md) (scope, assumptions, open questions Q-xxx, risks R-xxx).
- **Current phase and next task:** [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md). Phases are in [docs/DEVELOPMENT_ROADMAP.md](docs/DEVELOPMENT_ROADMAP.md), and **no phase starts without the previous phase's acceptance criteria being met and the owner signing off**. One exception, made by the owner: Phase 6 is built beside Phase 5 (D-160).

## Business Constraints (from the requirements; never bypass)

- **Tax, payroll, and compliance:**
  - Never invent tax, social-insurance, or payroll rates.
  - Never claim statutory or regulatory compliance.
  - Payroll and tax rules are effective-dated and validated by a specialist (ACCOUNTING_RULES).
  - Egyptian e-invoicing never transmits until it has been configured, tested, and authorized.
- **Accounting:** double entry, `Decimal` only, posted entries immutable (corrected by reversal), idempotent posting, period locks, separation of duties (PERMISSIONS §8).
- **Inventory:** no negative stock without an audited, approved exception; the stock-move ledger is immutable.
- **AI assistant:** read-only and permission-aware. It never takes autonomous state-changing actions. External providers are off unless an admin authorizes them. The ERP works fully with the AI disabled (D-031).
- **Industrial systems:** no inbound access to OT networks and no control commands; data comes only through read-only gateways (D-032).
- **Portals:** external users see only their own party's records. Never margins, salaries, internal costs, or other parties' data.
- **Attendance location:** captured only at check-in and check-out, only when the flag is on, and transparently. No continuous tracking.
- **Data:** development and demo data is synthetic and labelled as such. Never use real personal data.
- **Paid services, external data transfer, destructive operations, and production deployment** need the owner's explicit authorization.

## Precedence (Rule §0)

- These rules override conflicting technical recommendations in later requirements, unless the owner explicitly authorizes a change. Record any authorized change in [docs/DECISIONS.md](docs/DECISIONS.md).
- If a requirement names Django, DRF, or any other backend framework, build it with this FastAPI architecture instead.
- A separate web admin app is a **future optional expansion**, not initial scope. Do not build any web app unless explicitly asked.
- The backend is a modular monolith. Do not introduce microservices.
- The size of the requirements never justifies weakening quality, modularity, reuse, security, or the screen limit.

## Mandatory Stack (Rule §1)

| Layer | Technology |
|---|---|
| Mobile | React Native + Expo, TypeScript (strict), Expo Router, TanStack Query (server state), Zustand (global client state), React Hook Form + Zod, Axios (one central client), Expo SecureStore (credentials), SQLite (approved offline only), Reanimated, centralized localization |
| Backend | Python, FastAPI, PostgreSQL, SQLAlchemy 2.0, Alembic, Pydantic, Redis, Celery and WebSockets (where required), JWT, Pytest, OpenAPI/Swagger |
| Infra | Docker, Docker Compose, Git, GitHub Actions, env-based config, S3-compatible storage / MinIO, dev / staging / production |

- Use stable, mutually compatible versions.
- Install Expo native packages with `npx expo install`.
- Never replace part of the stack without authorization.
- Justify any extra dependency in DECISIONS.md.

## File Size Limits (Rule §2)

Count physical lines, including imports, comments, and blank lines.

| File type | Limit | CI |
|---|---|---|
| **Screen files** | **150 max**. Aim for 40–100; refactor at 120. | fails build |
| Reusable UI components | 150 max | fails build |
| Custom hooks | prefer < 120 | warns |
| API services, backend routers, utilities | prefer < 150 | warns |
| Backend services | prefer < 200 | warns |
| Tests (when justified), generated files, migrations | exempt | — |

A **screen file** is any of:

- a `.tsx` file under `mobile/src/features/*/screens/`
- a route file under `mobile/app/`
- any file whose main export is a `*Screen` component

Never get under a limit by compressing code, stripping formatting, or moving unrelated code into arbitrary files. Split files by responsibility instead.

## Mobile Architecture (Rules §5–§9, §14–§15)

**Structure**

- Route files live in `mobile/app/`. Everything else lives in `mobile/src/`:
  - `components/`, `features/<name>/`
  - `hooks/`, `api/`, `stores/`, `config/`, `constants/`, `providers/`
  - `theme/`, `localization/`, `types/`, `utils/`, `validation/`, `storage/`, `permissions/`
- A feature creates only the subfolders it needs, from `components/`, `screens/`, `hooks/`, `api/`, `types/`, `schemas/`, `utils/`, `constants/`, `tests/`, plus `index.ts`.
- The import alias `@/` maps to `mobile/src/`.

**Routes and screens**

- A route file only imports and renders its feature screen.
- A screen composes components and calls one screen hook (`use<Name>Screen`).
- Screens never contain:
  - business logic
  - API calls
  - large inline styles
  - large static data
  - duplicated sections

**Feature boundaries**

- A feature imports another feature only through that feature's `index.ts`.
- Code used by two or more features moves to the shared layer.
- No circular dependencies.

**State**

- **TanStack Query:** server data.
- **Zustand:** session, theme, language, active organization and branch, global UI preferences.
- **React Hook Form:** form state.
- **Local state:** UI state that belongs to one component.
- Never copy server data into Zustand.

**API**

- All HTTP goes through the central Axios client in `src/api/`.
- Each feature has a typed service (`projectsApi`, …) used only through query and mutation hooks.
- Never call Axios or `fetch` in screens or components.
- Token refresh runs once even when several requests fail at the same time.
- Never auto-retry a non-idempotent operation unless it carries an idempotency key.

**Forms and navigation**

- Forms use the shared React Hook Form + Zod engine with allowlisted field types.
- Complex financial or engineering transactions get dedicated interfaces instead.
- Navigation is built from a typed module registry, filtered by permissions, enabled modules, and feature flags.
- Hiding things in the app is for usability only. The backend enforces access.

## Reusable Components (Rule §3)

- Check `docs/COMPONENT_LIBRARY.md` and `src/components/` before creating anything. Never rebuild a UI element on several screens.
- The shared catalogue (`App*`, `Form*`, layout, data display, ERP cards and selectors, dashboard, charts) is **built on demand**: create a component when the first real feature needs it.
- Every shared component:
  - has typed props
  - supports light and dark themes
  - supports Arabic and English, and RTL and LTR
  - is accessible
  - uses design tokens only
  - is configurable
  - contains no hardcoded business data
- Document every new shared component in COMPONENT_LIBRARY.md.

## Dynamic Configuration (Rule §4)

- The backend is the source of truth for org-specific configuration and for permissions, including:
  - modules, navigation, roles, permissions
  - dashboard widgets, form fields, approval workflows, statuses
  - notification types, reports
  - departments, employee types, project categories, leave types, expense categories
  - currencies, company settings, feature flags
- Use local typed config only for presentation details that administrators never edit.
- Build **one dashboard system** that renders widgets based on permission, role, department, organization, enabled modules, and preferences. Never build a dashboard screen per role.
- Build **one request and approval flow**. Never build near-identical screens per request type.
- Server-sent config is schema-validated on both client and server, and may only reference allowlisted types.
- **Never execute JavaScript, SQL, or Python received in configuration.**

## Backend Rules (Rules §10–§13)

**Layout**

- `backend/app/` contains `core/`, `api/v1/`, `modules/<module>/`, `shared/`, `integrations/`, `workers/`.
- A module has only the layers it needs: `models`, `schemas`, `router`, `service`, `repository`, `permissions`, `dependencies`, `enums`, `exceptions`, `tests`.

**Layers: Router → Service → Repository → PostgreSQL**

- **Routers are thin.** They validate input, apply auth and permission dependencies, call a service, and return the response.
- **Services own** business rules, workflows, calculations, and transaction boundaries.
- **Repositories own** queries, filtering, and pagination. They never commit.
- Use separate Create, Update, List, and Detail schemas where appropriate. Keep HTTP logic out of models.

**Shared infrastructure** (build once, reuse in every module)

- pagination, filtering, sorting, search
- authentication, authorization, organization isolation
- audit logging, file uploads, notifications
- approval workflows, document numbering, status transitions
- background jobs, transactions, idempotency, standard error responses

Never build a per-module approval, notification, or permission engine.

**Database**

- **Migrations:** every schema change goes through an Alembic migration. Never edit a production schema by hand.
- **Keys and constraints:** UUID primary keys; foreign keys, unique and check constraints, and indexes.
- **Tenancy:** tenant data carries `organization_id`, plus `branch_id` where relevant.
- **Audit columns:** `created_at` and `updated_at` as UTC `timestamptz`; `created_by` and `updated_by` where appropriate.
- **Money:** use `Numeric` plus a currency code. **Never use floats for money.**
- **Atomic transactions** for financial posting, inventory movements, payroll, payments, approval transitions, and contract changes.
- **Duplicate prevention:** unique constraints plus idempotency keys.
- **Immutability:** posted accounting records are never edited; corrections are made by reversal.
- **ERD:** keep it in `docs/DATABASE_SCHEMA.md`.

## Security (Rule §16)

**Authorization**

- Central RBAC uses granular permission identifiers such as `projects.create` or `finance.invoices.approve`.
- Scopes: module, record, organization, branch, department, project, field, approval.
- **Every authoritative check happens in FastAPI.**
- In the app, use `PermissionGuard`, `ProtectedRoute`, `CanAccess`, `usePermissions`, and `hasPermission`. Never write `role === 'admin'`.

**Tokens and storage**

- Access tokens are short-lived JWTs held in memory.
- Refresh tokens are rotated and revocable. They are stored in SecureStore on the device and hashed on the server.

**Other protections**

- secure password hashing
- rate limiting
- input validation
- HTTPS everywhere except local development
- audit logs
- safe file uploads (private buckets, presigned URLs)
- sensitive-field protection
- organization isolation based on the logged-in user, never on client input

**Never**

- Hardcode secrets, API keys, or passwords, or commit `.env`.
- Leak confidential data through logs, notifications, caches, or unauthorized responses.

## UI, Localization, States, Performance, Offline (Rules §17–§21)

**Design system** (lives in `src/theme/`)

- Semantic tokens for colors, typography, spacing, radius, shadows, icon sizes, durations, and breakpoints.
- Light, dark, and system themes, plus organization branding.
- Raw hex and size values appear **only** in the theme token files.
- Build the theme and styling utilities before anything uses them.

**Localization**

- No hardcoded user-facing text. Use translation keys (`t('projects.create')`), organized by module, in Arabic and English.
- Full RTL and LTR support, using logical `start`/`end` styles.
- Localized dates, numbers, currency, validation errors, and notifications. Use Arabic-capable fonts.
- Store times in UTC and display them in the user's timezone.

**Screen states**

- Every data screen handles: loading and skeleton, empty, API error, offline, permission denied, refreshing, success, and failure.
- Use the shared state components for all of them.
- Never show a blank screen. Never show fake data when a request fails.

**Performance**

- Server-side pagination, filtering, and sorting.
- Debounced search and virtualized lists.
- No N+1 queries.
- Expensive reports run as background jobs.
- Memoize only when it is justified.

**Offline** (approved workflows only)

- Supported: cached authorized records, assigned tasks, drafts, timesheets, work orders, pending uploads.
- Needs a sync queue, conflict detection, retries, idempotency, encrypted local storage, and a visible sync status.
- No offline approval of sensitive financial transactions.
- No cached payroll or financial data without an approved security policy.

## Naming Conventions (full table: Rule Appendix A)

**TypeScript / React Native**

- Components and screens: PascalCase files with named exports (`AppButton.tsx`, `ProjectsScreen.tsx`).
- Expo Router route files: kebab-case, default export (`app/(protected)/projects/[projectId].tsx`).
- Hooks: `useX`. Query hooks: `useProjectsQuery`. Mutation hooks: `useCreateProjectMutation`.
- API services: `projectsApi.ts`. Stores: `authStore.ts` exporting `useAuthStore`.
- Schemas: `projectFormSchema`, with the inferred type `ProjectFormValues`.
- Feature folders: kebab-case. Types: PascalCase with no `I` prefix. Constants: `SCREAMING_SNAKE_CASE`.
- Translation keys: `module.section.key`. Permission identifiers: `module[.resource].action`.

**Python**

- Code: snake_case. Classes: PascalCase.
- Pydantic schemas: `ProjectCreate`, `ProjectUpdate`, `ProjectRead`, `ProjectListItem`.
- Models are singular (`Project`); tables are plural snake_case (`projects`).
- Foreign keys: `<entity>_id`. Timestamps: `*_at`.
- Constraint and index names (`pk_`, `fk_`, `uq_`, `ck_`, `ix_`) come from a SQLAlchemy naming convention.

**API**

- Paths: `/api/v1/<plural-kebab-resource>`.
- JSON fields are snake_case.
- Money is sent as a decimal string with an ISO 4217 code. Timestamps are ISO 8601 UTC.

**Git**

- Conventional Commits, e.g. `feat(projects): …`.
- Branch names: `<type>/<scope>-<summary>`.

## Commands

Run from the repository root unless a `cd` is shown. Details are in [docs/TESTING.md](docs/TESTING.md). Keep this table up to date.

| Purpose | Command |
|---|---|
| Local stack (PostgreSQL, Redis, MinIO, Mailpit) | `docker compose up -d` (needs a filled-in `.env`; see README) |
| All repository checks, as in CI | `scripts/ci/repository-checks.sh` |
| All backend checks, as in CI | `scripts/ci/backend-checks.sh` |
| File-length check | `node scripts/check-file-lengths.mjs` (self-tests: `node --test 'scripts/**/*.test.mjs'`) |
| Backend lint, format, and types | `cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy app tests migrations` |
| Backend tests (real PostgreSQL) | `cd backend && uv run pytest` |
| Migrations | `cd backend && uv run alembic revision --autogenerate -m "<msg>"` then `uv run alembic upgrade head` |
| Regenerate reference data (countries, currencies; dev-time only, D-055, D-095) | `cd backend && uv run --no-project --with babel==2.19.0 --with pycountry==26.2.16 --with iso4217==1.16.20260101 python scripts/generate_reference_data.py` |
| Run the API | `cd backend && uv run uvicorn app.main:create_app --factory --reload --no-access-log` |
| Run the worker and beat (outbox dispatch, cleanups; D-087) | `cd backend && uv run celery -A app.workers.celery_app worker --queues default` and `uv run celery -A app.workers.celery_app beat --schedule /tmp/ems-erp-beat` |
| First super admin, permission sync, synthetic seed (D-075) | `cd backend && uv run python -m app.cli bootstrap-admin` (or `sync-permissions`, `seed`) |
| The private bucket for files (D-092) | `cd backend && uv run python -m app.cli create-bucket` (needs `STORAGE_*` in `.env`) |
| All mobile checks, as in CI | `scripts/ci/mobile-checks.sh` |
| Mobile lint, format, and types | `cd mobile && npm run lint && npm run format:check && npm run typecheck` |
| Mobile tests | `cd mobile && npm test` |
| Run the app (Expo dev server; `i` opens the iOS simulator) | `cd mobile && npx expo start` (the API URL: `mobile/.env.example`) |
| After an API change: the contract, then the app's types (D-079) | `cd backend && UPDATE_CONTRACTS=1 uv run pytest tests/core/test_openapi_contract.py`, then `cd mobile && npm run api:types` |
| Add an Expo or native package | `cd mobile && npx expo install <package>` |

## Workflow for Every Task (Rule §28)

1. Read CLAUDE.md and the relevant docs.
2. Inspect the existing components, hooks, APIs, and services, and identify what to reuse.
3. List the files to create or modify, then plan.
4. Database changes (migration), then backend logic and APIs, then the frontend from reusable components.
5. Verify permissions and security.
6. Check screen line counts.
7. Run tests, lint, and type checks.
8. Update the docs: always IMPLEMENTATION_STATUS.md, plus COMPONENT_LIBRARY.md, DECISIONS.md, and CHANGELOG.md as relevant.
9. Write the report.

Rules that apply throughout:

- Make minor technical decisions yourself and record them in DECISIONS.md. Do not ask unnecessary questions.
- **Ask first** before any destructive operation, major architecture change, production deployment, paid service, or consequential unresolved business rule.
- **Git:**
  - make small, focused commits with descriptive messages
  - never commit secrets or unnecessary generated files
  - never force-push or run destructive Git operations without authorization
  - never delete working functionality without justification
- **Tests:**
  - never claim a test passed unless it ran and passed
  - never disable a failing test
  - use synthetic data only

## End-of-Task Report (Rule §29)

Every task ends with these headings:

- **Completed**
- **Files Created**
- **Files Modified**
- **Reused Components**
- **New Reusable Components**
- **Screen Line Count**: the count for every created or modified screen, confirming that none exceeds 150
- **Testing**: only the tests, lint, and type checks that actually ran
- **Known Issues**
- **Next Task**

## Never (Rule §27)

**Code and architecture**

- Create a screen over 150 lines.
- Put a whole module in one file.
- Duplicate components or API logic.
- Put business logic in screens, or complex logic in routers.
- Add unnecessary microservices or dependencies.
- Rewrite working code without a reason.

**Hardcoding**

- Hardcode organization data, roles, colors, or text.

**Data and security**

- Disable security checks.
- Skip migrations.
- Use floating-point arithmetic for accounting.

**Honesty and completeness**

- Present fake functionality as done.
- Use mock data as a permanent substitute for the backend.
- Add buttons that do nothing.
- Leave out loading, empty, or error states.
- Claim success without verification.
- Cut test coverage to meet line limits.

## Documentation

Docs are created when they first have real content. There are no empty placeholders.

| File | Purpose | Status |
|---|---|---|
| [docs/DEVELOPMENT_RULES.md](docs/DEVELOPMENT_RULES.md) | Full mandatory engineering rules | exists |
| [docs/PRODUCT_REQUIREMENTS.md](docs/PRODUCT_REQUIREMENTS.md) | The owner's business requirements, verbatim | exists |
| [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md) | Scope, assumptions, open questions (Q-xxx), risks (R-xxx) | exists |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | System architecture, repository structure, module dependency graph | exists |
| [docs/MODULE_REGISTRY.md](docs/MODULE_REGISTRY.md) | Canonical module ids, navigation, feature flags | exists |
| [docs/DATABASE_SCHEMA.md](docs/DATABASE_SCHEMA.md) | Data model and ERD | exists (Phases 1–2 at column level) |
| [docs/PERMISSIONS.md](docs/PERMISSIONS.md) | Permission catalogue, data scopes, role matrix, SoD | exists |
| [docs/ROLES_AND_FEATURES.md](docs/ROLES_AND_FEATURES.md) | What each role can do, in plain words, as built | exists (through Phase 4) |
| [docs/BUSINESS_WORKFLOWS.md](docs/BUSINESS_WORKFLOWS.md) | Workflows A–G and document lifecycles | exists |
| [docs/ACCOUNTING_RULES.md](docs/ACCOUNTING_RULES.md) | Ledger invariants, posting kinds, multi-currency | exists |
| [docs/API_CONVENTIONS.md](docs/API_CONVENTIONS.md) | Endpoint, error, pagination, idempotency conventions | exists |
| [docs/SECURITY.md](docs/SECURITY.md) | Threat model, authentication, isolation, data classification | exists |
| [docs/DESIGN_SYSTEM.md](docs/DESIGN_SYSTEM.md) | Tokens, themes, typography, RTL, component patterns | exists |
| [docs/SCREEN_INVENTORY.md](docs/SCREEN_INVENTORY.md) | Mobile screens by phase (plus the future web inventory) | exists |
| [docs/DEVELOPMENT_ROADMAP.md](docs/DEVELOPMENT_ROADMAP.md) | Phases, backlog, acceptance criteria, module definition of done | exists |
| [docs/DECISIONS.md](docs/DECISIONS.md) | Decision log (D-001 onward) and open technical decisions | exists |
| [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md) | Phase, progress, known issues, next task. Update every session. | exists |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | Change history | exists |
| [docs/COMPONENT_LIBRARY.md](docs/COMPONENT_LIBRARY.md) | Shared components, props, usage | exists |
| [docs/TESTING.md](docs/TESTING.md) | Test strategy, commands, test-database lifecycle | exists |
| [docs/gates/PHASE_1_GATE.md](docs/gates/PHASE_1_GATE.md) | Phase 1 gate report: acceptance criteria, evidence, simulator screenshots | exists (signed off 2026-12-15) |
| [docs/gates/PHASE_2_GATE.md](docs/gates/PHASE_2_GATE.md) | Phase 2 gate report: the same for approvals, documents, calendar, search, and the ledger | exists (signed off 2026-12-16) |
| [docs/gates/PHASE_3_GATE.md](docs/gates/PHASE_3_GATE.md) | Phase 3 gate report: the same for HR, attendance, leave, timesheets, employee services, and announcements | exists (signed off 2026-12-17) |
| [docs/gates/PHASE_4_GATE.md](docs/gates/PHASE_4_GATE.md) | Phase 4 gate report: the same for the CRM, quotations, tenders, and contracts, with the quotation's PDF pages | exists (signed off 2026-12-23) |
| [.claude/README.md](.claude/README.md) | Claude's folder: the working agreement, the slash commands, and the walk-through kit | exists |
| docs/DEPLOYMENT.md | Deployment, backup and restore runbooks | Phase 11 |
