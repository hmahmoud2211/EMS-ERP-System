# Implementation Status

> Update this file after every implementation session (Rule §26).

## Current Phase

**Phase 0 (Architecture and Planning) was signed off by the owner on 2026-12-14.**

**Phase 1 (Core Foundation) is in progress.** P1-01 to P1-08 are merged into `main`. P1-08b (`employees`) is complete on the branch `feature/employees`. Next is P1-09 (`users` and `auth`).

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
| 2026-12-14 | Increment 1 fast-forward merged into `main` (owner request) |
| 2026-12-14 | **P1-08 `organizations`**, on branch `feature/organizations`: |
| | **Kernel:** the authorization contract (authenticator and permission-resolver slots, `require_permission`, `require_authenticated`, `public_access`, `X-Organization-ID`), fail-closed defaults, and startup checks that every route declares one access rule (D-051) |
| | **Kernel:** tenant mixin, data scopes, `guarded_write` and `delete_unreferenced` (constraint violations become field errors), `ensure_version`, PATCH semantics with `non_nullable` fields, shared field types (codes, names, email, phone, country, currency, timezone), module message catalogs (D-056) |
| | **Reference data:** `currencies` and `countries`, seeded from CLDR and ISO 3166 (249 countries; EGP, SAR, OMR, USD, EUR active) (D-055) |
| | **Module:** organizations, branches, the department tree (materialized path, subtree moves), teams, and job positions. 34 endpoints with list, get, create, update, activate, deactivate, and delete (except organizations, which are only deactivated). 7 permissions. Composite foreign keys keep links inside one organization (D-052 to D-054). |
| | **Tests:** 408 module tests: the access matrix (every endpoint × no credentials, no organization, missing permission, foreign organization, each narrow scope; isolation of lists, record actions, and creates), API tests per resource, database-constraint tests |
| | **Docs:** DECISIONS D-051 to D-057; DATABASE_SCHEMA §2–§3 as built; API_CONVENTIONS §3, §7, §8, §9, §16, §17; PERMISSIONS §3–§4.1; TESTING |
| 2026-12-14 | P1-08 fast-forward merged into `main` (owner request) |
| 2026-12-14 | **P1-08b `employees`**, on branch `feature/employees`: |
| | **Module:** the HR-owned employee record: code (unique in the deployment), AR/EN names, work contacts, placement (branch, department, team, position), direct manager, head and lead flags, joining and leaving dates, status. 11 endpoints: list, get, create, update, delete; suspend, reinstate, end employment; the directory list, entry, and reporting line. 5 permissions (D-059). |
| | **Rules:** the placement must fit together; managers are active, in the same organization, and never form a loop; one active head per department and one active lead per team; managers can't leave while people report to them; reinstating needs an active placement and manager (D-059) |
| | **Interface:** `get_placement`, `manager_chain`, `report_ids`, for data scopes (P1-12) and approval routing (Phase 2) |
| | **Kernel:** usage checks across modules. A branch, department, team, position, or organization can't be deactivated while a current employee uses it, and `organizations` doesn't import `employees` (D-058). Advisory locks keep the reporting-line and usage rules true under concurrent requests (D-060). The shared record helpers moved out of `organizations`; a test enforces interface-only imports between modules (D-061). |
| | **Tests:** 207 module tests (the access matrix over all 11 endpoints, API tests, placement, reporting line, employment actions, directory, structure usage, interface, locks, database constraints), plus 10 new kernel tests (usage checks, locks, module boundaries). The tenant-table checks moved from `organizations` to the kernel and now load every installed module's models. 792 in total. |
| | **Docs:** DECISIONS D-058 to D-062; DATABASE_SCHEMA §3 as built; ARCHITECTURE §6.3–§6.6; API_CONVENTIONS §7; PERMISSIONS §4.1; TESTING; DEVELOPMENT_ROADMAP (P1-08b, P1-09, P1-12) |

## Modules

| Status | Modules |
|---|---|
| Completed | organizations (P1-08) and employees (P1-08b, the basic HR record); backend only, the mobile screens follow the mobile foundation (P1-16) |
| In progress | core (backend foundation; P1-01 to P1-07 done, the authorization contract added in P1-08, usage checks and advisory locks in P1-08b) |
| Pending | Every other module in MODULE_REGISTRY §4. The rest of Phase 1 covers auth, users, access, audit, settings, dashboard (system), and the mobile foundation. |

## Known Issues and Blockers

| Item | Status / action |
|---|---|
| Branch not merged | P1-08b is on `feature/employees`. **Owner decision:** merge it into `main`. |
| No real sign-in or roles yet | Every protected route answers `401` in the running API until `auth` registers an authenticator (P1-09), and `403` until `access` registers a permission resolver (P1-12). Only the tests can call the organizations and employees endpoints today, through test doubles (D-051). |
| Narrow scopes refused | `department`, `branch`, `team`, `project`, and `own` grants get `403` on the organization structure and on employees until P1-12 resolves the caller's placement. The placement functions exist (`employees.interface`); P1-12 registers them as the placement provider and defines what `department_manager` (V·dept) and the warehouse roles (V·br) see (D-052, D-062). |
| Not yet in `organizations` | Audit events (P1-13); `created_by_id` / `updated_by_id` (P1-09); brand colours (P1-14); logo (Phase 2); cost centers (Phase 2); endpoints to read currencies and countries (with the first screen that needs them) |
| Not yet in `employees` | The login link `user_id` (P1-09); registering the placement provider (P1-12); audit events (P1-13); `employees.export` (with the shared export service); `created_by_id` / `updated_by_id` (P1-09) (D-062). Structure changes (moving a team, limiting a department to a branch) don't move employees; HR updates the placement, and the next placement change is checked again (D-059). |
| No GitHub repository and no `gh` CLI | CI passes locally with the same scripts. Running it on GitHub needs a repository that the owner creates or authorizes. |
| The folder name still contains a space (R-013) | The backend is unaffected. **Rename the folder to `ems-erp` before the first native iOS build (P1-16).** Afterwards run `uv sync` in `backend/`. |
| Object storage server for staging and production (R-019) | The MinIO community edition is archived. Development uses the Chainguard build. Choose the production server before P2-06. |
| Deferred from P1-05 | Request-body size limit, rate limiting, and the `426 client_upgrade_required` check: added with auth and access (P1-09 to P1-12). The storage readiness check comes with P2-06. (The check that every route declares a permission or an explicit marker was built in P1-08, as a startup check.) |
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
| pytest | 792 passed (182 kernel, 403 `organizations`, 207 `employees`), against PostgreSQL 18.7 |
| Mutation check (P1-08) | Six deliberate bugs, one at a time, were each caught by the tests: the organization filter removed, the narrow-scope refusal removed, the subtree move broken, the cycle check removed, the group-scope check removed, the headquarters constraint mapping removed |
| Mutation check (P1-08b) | 21 deliberate bugs, one at a time, were each caught. The organization filter, the branch and team fit rules, the changed-only reference check, the manager cycle and active checks, the direct-reports rule, the reinstatement placement check, the transition table, the `left_on` check, the team-lead rule, the directory's active-only filter, the reporting-line stop, the interface's current-only placement, suspended employees counting as users, organizations asking the usage checks, delete of a referenced record, and each of the four locks were removed or broken. |
| actionlint, shellcheck | No findings on the workflow and the shell scripts |
| API smoke run | `uvicorn` started; `/health/live` and `/health/ready` return 200 with the database and Redis checks ok; Swagger UI at `/api/v1/docs` |

## Next Recommended Task

**P1-09 `users` and `auth`** (DEVELOPMENT_ROADMAP §4), after the owner merges `feature/employees`:

1. Users, login by email or employee code (A-010), Argon2id, short-lived access tokens with rotated, revocable refresh tokens, sessions, logout, suspension, lockout, and rate limits (SECURITY §22).
2. Register the real authenticator, which replaces the test double in the running API.
3. Add the employee login link (`employees.user_id`, unique per organization) and `created_by_id` / `updated_by_id` on the structure and employee tables (D-062).
