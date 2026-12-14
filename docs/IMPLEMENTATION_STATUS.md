# Implementation Status

> Update this file after every implementation session (Rule §26).

## Current Phase

**Phase 0 (Architecture and Planning) was signed off by the owner on 2026-12-14.**

**Phase 1 (Core Foundation) is in progress.** The first increment, P1-01 to P1-07, is complete on the branch `feature/core-foundation` (not yet merged into `main`). Next is P1-08 and P1-08b.

## Completed

| Date | Item |
|---|---|
| 2026-12-14 | Engineering rules: `CLAUDE.md`, `docs/DEVELOPMENT_RULES.md`, `docs/DECISIONS.md` (D-001 to D-010) |
| 2026-12-14 | Phase 0 deliverables (requirements §40, items 1–12): |
| | **Architecture:** ARCHITECTURE (architecture, repository structure, module dependency graph), MODULE_REGISTRY |
| | **Data and access:** DATABASE_SCHEMA (proposed ERD), PERMISSIONS (role and permission matrix) |
| | **Business logic:** BUSINESS_WORKFLOWS (workflows A–G), ACCOUNTING_RULES |
| | **Design and interfaces:** SCREEN_INVENTORY, DESIGN_SYSTEM, API_CONVENTIONS, SECURITY |
| | **Planning:** PROJECT_CONTEXT (scope, assumptions, Q-001 to Q-034, R-001 to R-018), DEVELOPMENT_ROADMAP (phases, backlog, acceptance criteria) |
| | **Source and tracking:** PRODUCT_REQUIREMENTS (verbatim), CHANGELOG, an updated CLAUDE.md, DECISIONS D-011 to D-043 |
| 2026-12-14 | Revision: the HR module owns reporting lines, and the basic employee record moves into Phase 1 (D-036) |
| 2026-12-14 | Phase-1 question defaults accepted (D-043). **Phase 0 signed off.** D-016 to D-041 are now Accepted. |
| 2026-12-14 | **Phase 1, increment 1 (P1-01 to P1-07)**, on branch `feature/core-foundation`: |
| | **P1-01:** git repository, `.gitignore`, `.editorconfig`, `.gitattributes`, `.env.example`, README; `uv` installed |
| | **P1-02:** `docker-compose.yml` with PostgreSQL 18.7, Redis 8.12.2, MinIO (Chainguard build), Mailpit; healthchecks; the `ems_app` role created on first start (D-044, D-045) |
| | **P1-03:** `scripts/check-file-lengths.mjs` with 29 self-tests |
| | **P1-04:** `.github/workflows/ci.yml` and the shared scripts in `scripts/ci/`; gitleaks and pip-audit (D-047) |
| | **P1-05:** backend skeleton: app factory, settings, async database session, Redis client, base model mixins and naming convention, AR/EN error envelope, request-context middleware, JSON logging with redaction, health endpoints, module registry |
| | **P1-06:** Alembic (first migration: privileges for the app role) and the PostgreSQL test harness (D-046) |
| | **P1-07:** shared query helpers: allowlisted filters, sorting and search; keyset pagination with fingerprinted cursors; the `ListQueryDependency` with OpenAPI parameters (D-049) |
| | **Docs:** TESTING.md created; DECISIONS D-044 to D-050; API_CONVENTIONS, SECURITY §12, DATABASE_SCHEMA §1, PROJECT_CONTEXT (R-019) and CLAUDE.md commands updated |

## Modules

| Status | Modules |
|---|---|
| Completed | — |
| In progress | core (backend foundation; P1-01 to P1-07 done) |
| Pending | Every other module in MODULE_REGISTRY §4. The rest of Phase 1 covers auth, users, access, organizations, employees (basic HR-owned record and reporting lines, D-036), audit, settings, dashboard (system), and the mobile foundation. |

## Known Issues and Blockers

| Item | Status / action |
|---|---|
| Branch not merged | Increment 1 is on `feature/core-foundation`. **Owner decision:** merge it into `main`, or keep building Phase 1 on the branch. |
| No GitHub repository and no `gh` CLI | CI passes locally with the same scripts. Running it on GitHub needs a repository that the owner creates or authorizes. |
| The folder name still contains a space (R-013) | The backend is unaffected. **Rename the folder to `ems-erp` before the first native iOS build (P1-16).** Afterwards run `uv sync` in `backend/`. |
| Object storage server for staging and production (R-019) | The MinIO community edition is archived. Development uses the Chainguard build. Choose the production server before P2-06. |
| Deferred from P1-05 | Request-body size limit, rate limiting, the `426 client_upgrade_required` check, and the test that every route declares a permission or an explicit marker: added with auth and access (P1-09 to P1-12). The storage readiness check comes with P2-06. |
| Deferred from P1-02 | The backend `Dockerfile` and the `api` and `worker` Compose services: added when the first background job or a deployment needs them. Until then the API runs with `uv run uvicorn`. |
| Arabic search normalization | `q` search is case-insensitive `ILIKE` only. Arabic normalization is decided with the search module (API_CONVENTIONS §6). |
| Local ports | A local Homebrew PostgreSQL uses 5432 and another project's container uses 9000, so Compose uses 5433 and 9010/9011 (D-044). |
| Android SDK not installed | Android verification is deferred (D-020) |
| ~~Docker daemon (R-017)~~ | Resolved: Docker Desktop runs; all Compose services are healthy |
| ~~Repository not under git; `uv` not installed~~ | Resolved in P1-01 |
| ~~Phase-1 open questions~~ | Resolved 2026-12-14: defaults accepted (D-043) |
| ~~Phase 0 sign-off~~ | Signed off 2026-12-14 |

## Test Status

Last run 2026-12-14, all locally (CI has not run on GitHub yet):

| Check | Result |
|---|---|
| `scripts/ci/repository-checks.sh` | Passes: 29/29 file-length self-tests; file-length check with 0 errors and 0 warnings; gitleaks finds no leaks in the history |
| `scripts/ci/backend-checks.sh` | Passes: Ruff lint and format; mypy strict (app, tests, migrations); one migration head; `alembic upgrade head` and `alembic check`; pytest; pip-audit with no known vulnerabilities |
| pytest | 126 passed, against PostgreSQL 18.7 |
| actionlint, shellcheck | No findings on the workflow and the shell scripts |
| API smoke run | `uvicorn` started; `/health/live` and `/health/ready` return 200 with the database and Redis checks ok; Swagger UI at `/api/v1/docs` |

## Next Recommended Task

**Phase 1, increment 2: P1-08 and P1-08b** (DEVELOPMENT_ROADMAP §4).

1. **P1-08 `organizations`:** organizations, branches, the department tree, teams, and positions. This adds the tenant mixin (`organization_id`) and the `created_by_id` / `updated_by_id` columns to the shared base.
2. **P1-08b `employees`:** the HR-owned basic record and reporting lines, with loop-free manager chains and the placement provider for data scopes (D-036).
3. Then P1-09 onward (auth, users, access).

Increment 2 ends with the Rule §29 report.
