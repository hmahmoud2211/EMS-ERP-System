# Changelog

All notable changes to this project are recorded here. Dates are in ISO format. Newest entries come first.

## 2026-12-14: P1-08, the `organizations` module

On branch `feature/organizations`.

### Added

- **Authorization contract (kernel):** authenticator and permission-resolver slots, the `require_permission`, `require_authenticated`, and `public_access` rules, and the `X-Organization-ID` active organization. With no authenticator or resolver registered, protected routes answer `401` or `403`. The app refuses to start if a route declares no access rule, more than one, or an unregistered permission. OpenAPI shows `x-permissions` or `x-access` (D-051).
- **Shared building blocks:** tenant mixin, data scopes, constraint-to-error mapping (`guarded_write`, `delete_unreferenced`), optimistic-lock check with the current version in the error, PATCH semantics (`non_nullable` fields), shared field types, and per-module message catalogs (D-056).
- **Reference data:** `currencies` and `countries` tables, seeded with 249 countries and five active currencies from CLDR and ISO 3166, with the CLDR license notice (D-055). Generator script: `backend/scripts/generate_reference_data.py`.
- **`organizations` module:** organizations, branches, the department tree, teams, and job positions. 34 endpoints, 7 permissions, and composite foreign keys that keep links inside one organization (D-052 to D-054).
- **Tests:** 447 new tests, for 573 in total. Module tests in `app/modules/organizations/tests/`, including an access matrix over every endpoint; test doubles for authentication and authorization in `tests/support/access.py` (D-057).
- DECISIONS D-051 to D-057.

### Changed

- Error contract: new code `record_in_use` (409) and field code `inactive_reference`. `null` for a field that can't be cleared is field code `required`. Bilingual pairs report `params.any_of`.
- Foreign-key constraint names now include every column (D-054).
- Shared fixtures moved from `tests/conftest.py` to `tests/support/fixtures.py`, loaded by a root `backend/conftest.py`. Test routers declare `public_access`.
- Ruff ignores `PLR0917` in tests.
- `API_CONVENTIONS.md` §3, §7, §8, §9, §16, §17; `DATABASE_SCHEMA.md` §2–§3 as built; `PERMISSIONS.md` §3–§4.1; `TESTING.md`; `IMPLEMENTATION_STATUS.md`; `CLAUDE.md` commands.

## 2026-12-14: Phase 1, Increment 1 (P1-01 to P1-07)

On branch `feature/core-foundation`.

### Added

- **Repository (P1-01):** git, `.gitignore`, `.editorconfig`, `.gitattributes`, `.env.example` with placeholders only, and `README.md` with the local setup.
- **Local stack (P1-02):** `docker-compose.yml` with PostgreSQL 18.7, Redis 8.12.2, MinIO and Mailpit. Every service has a healthcheck and every port is bound to localhost. A first-start script creates the least-privilege `ems_app` role (D-044, D-045).
- **File-length check (P1-03):** `scripts/check-file-lengths.mjs` enforces the Rule §2 limits (errors for screens and UI components, warnings for the soft limits). It has 29 self-tests.
- **CI (P1-04):** `.github/workflows/ci.yml` calls `scripts/ci/repository-checks.sh` and `scripts/ci/backend-checks.sh`, which also run locally. Actions are pinned by SHA. The checks include gitleaks with a narrow allowlist in `.gitleaks.toml`, and pip-audit (D-047).
- **Backend skeleton (P1-05):**
  - FastAPI app factory, typed settings, async SQLAlchemy session, Redis client
  - base model with UUIDv7 keys, timestamps, optimistic-lock version, and the constraint naming convention
  - the AR/EN error envelope with stable codes
  - request-ID and locale middleware
  - JSON logging with redaction of sensitive keys
  - `/health/live` and `/health/ready`
  - the module registry
- **Migrations and tests (P1-06):** Alembic, with a first migration that grants table rights to the app role. A PostgreSQL test harness: a per-session test database, rolled-back transactions, factories, and HTTP test helpers (D-046).
- **Query helpers (P1-07):** allowlisted filters, sorting and search, keyset pagination with fingerprinted cursors, and a reusable list-query dependency that documents its parameters in OpenAPI.
- `docs/TESTING.md`.
- DECISIONS D-044 to D-050, and risk R-019 (choosing an S3-compatible server).

### Changed

- `API_CONVENTIONS.md`:
  - new generic code `method_not_allowed` and field code `unknown_field`
  - path and header validation errors return `400 malformed_request`
  - `Cache-Control: no-store` on every `/api/` response
  - the Swagger UI and OpenAPI paths are set
  - the readiness check list is documented
- `SECURITY.md` §12: access logs record the operationId, not the route template. Redaction is implemented.
- `DATABASE_SCHEMA.md` §1: PostgreSQL 18 pinned; the two database roles.
- `PROJECT_CONTEXT.md`: R-013 and R-017 updated.
- `CLAUDE.md`: real commands in the commands table; TESTING.md marked as existing.
- `IMPLEMENTATION_STATUS.md`: Phase 1 in progress.

## 2026-12-14: Phase 0 Signed Off

### Changed

- The owner signed off Phase 0 and approved the start of Phase 1. D-016 to D-041 moved from Proposed to Accepted. D-042 (PDF engine) stays Proposed until its Phase 4 verification.
- The project folder was renamed from `ERB system` to `ERP system`. The remaining space in the name is noted under R-013.
- Updated DECISIONS, DEVELOPMENT_ROADMAP (Phase 0 criteria), PROJECT_CONTEXT, and IMPLEMENTATION_STATUS.

## 2026-12-14: Phase 1 Question Defaults Accepted

### Changed

- The owner accepted the proposed defaults for Q-009, Q-010, Q-011, Q-012, Q-014 and Q-027 (D-043). Assumptions A-001, A-002 and A-010 are confirmed. Updated PROJECT_CONTEXT, DECISIONS, DEVELOPMENT_ROADMAP (Phase 0 criterion ticked) and IMPLEMENTATION_STATUS.

## 2026-12-14: Phase 0 Revision: HR Owns Reporting Lines

### Changed

- Reporting lines (branch, department, team, position, direct manager, head and lead flags) moved from an `organization_members` table in `organizations` to the `employees` record in the HR module. HR maintains them directly (D-036, owner decision).
- The basic employee record moved from Phase 3 to Phase 1, and `employees` moved to architecture layer L1.
- Updated ARCHITECTURE, DATABASE_SCHEMA (§3 and §15), PERMISSIONS (new Phase 1 `employees.*` permissions; `organizations.members.*` removed), MODULE_REGISTRY, SCREEN_INVENTORY, BUSINESS_WORKFLOWS (D1), DEVELOPMENT_ROADMAP (new P1-08b), DECISIONS, PROJECT_CONTEXT, and IMPLEMENTATION_STATUS.

## 2026-12-14: Phase 0 (Architecture and Planning)

### Added

- `docs/PRODUCT_REQUIREMENTS.md`: the owner's ERP requirements, reproduced verbatim, with a preface listing which technical parts are superseded.
- **Architecture:** `docs/ARCHITECTURE.md` (system context, containers, repository structure, layering, extension registries, module dependency graph, approval engine, financial and inventory ledgers, AI and integration boundaries).
- **Data and access:** `docs/MODULE_REGISTRY.md` (38 canonical modules, five-tab navigation, feature flags), `docs/DATABASE_SCHEMA.md` (proposed ERD), `docs/PERMISSIONS.md` (permission catalogue, data scopes, 23 role templates × modules, separation of duties, step-up).
- **Business logic:** `docs/BUSINESS_WORKFLOWS.md` (workflows A–G, lifecycles, acceptance checklist), `docs/ACCOUNTING_RULES.md` (invariants, posting interface, posting kinds, commitments vs actuals, multi-currency).
- **Interfaces and design:** `docs/API_CONVENTIONS.md`, `docs/SECURITY.md`, `docs/DESIGN_SYSTEM.md`, `docs/SCREEN_INVENTORY.md`.
- **Planning:** `docs/PROJECT_CONTEXT.md` (scope, assumptions, 34 open questions, 18 risks), `docs/DEVELOPMENT_ROADMAP.md` (phases 0–11, Phase 1–2 backlog, acceptance criteria, module definition of done).

### Changed

- `CLAUDE.md`: added the EMS context, business constraints, and the full documentation index.
- `docs/DECISIONS.md`: added D-011 to D-042 and reorganized the open decisions.
- `docs/IMPLEMENTATION_STATUS.md`: Phase 0 complete, awaiting owner review.

## 2026-12-14: Engineering Rules

### Added

- `CLAUDE.md`, `docs/DEVELOPMENT_RULES.md`, `docs/DECISIONS.md` (D-001 to D-010), `docs/IMPLEMENTATION_STATUS.md`.
