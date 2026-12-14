# Implementation Status

> Update this file after every implementation session (Rule §26).

## Current Phase

**Phase 0 (Architecture and Planning) was signed off by the owner on 2026-12-14.**

**Phase 1 (Core Foundation) is approved and next.** It starts in a new session opened in the renamed project folder, because a session's shell is tied to the folder it was opened in. No application code has been written yet.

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

## Modules

| Status | Modules |
|---|---|
| Completed | — |
| In progress | — |
| Pending | All 38 modules in MODULE_REGISTRY §4. Phase 1 covers core, auth, users, access, organizations, employees (basic HR-owned record and reporting lines, D-036), audit, settings, dashboard (system), and the mobile foundation. |

## Known Issues and Blockers

| Item | Status / action |
|---|---|
| Session location | The folder was renamed from `ERB system` to `ERP system`. **Open a new Claude Code session in the renamed folder to start Phase 1.** |
| The folder name still contains a space (R-013) | Backend and documentation work is unaffected. Native iOS and Android builds can fail on paths with spaces. **Recommended:** rename the folder to `ems-erp` (no space) before the first native iOS build in Phase 1 (P1-16 onward). Renaming later only requires recreating the Python virtual environment (`uv sync`). |
| The Docker daemon may not be running (R-017) | Start Docker Desktop. It is checked at the start of P1-02. |
| The repository is not under git | First task of Phase 1 (P1-01) |
| `uv` is not installed | Installed with Homebrew in P1-01 (D-038) |
| No GitHub repository and no `gh` CLI | CI is written in P1-04 and run locally. Running it on GitHub needs a repository that the owner creates or authorizes. |
| Android SDK not installed | Android verification is deferred (D-020) |
| ~~Phase-1 open questions~~ | Resolved 2026-12-14: defaults accepted (D-043) |
| ~~Phase 0 sign-off~~ | Signed off 2026-12-14 |

## Test Status

There is no code and there are no tests yet. Phase 0 verification was done on the documentation only:

- every link between the documents resolves
- module ids, permission codes, decision ids, Q- and R- ids, and posting kinds are consistent across documents (checked by script)

## Next Recommended Task

**Phase 1, in a new session opened in the project folder.** Work through DEVELOPMENT_ROADMAP §4 in order:

1. P1-01 to P1-07 (first increment):
   - repository and git
   - `uv`
   - `docker-compose.yml` (PostgreSQL, Redis, MinIO, Mailpit) with a fixed Compose project name, so renaming the folder doesn't orphan volumes
   - the file-length check
   - the CI workflow
   - the backend skeleton
   - the PostgreSQL test harness
   - the query helpers
2. P1-08 and P1-08b: the organizations structure and the HR-owned employee record.
3. Then P1-09 onward.

Each increment ends with the Rule §29 report.
