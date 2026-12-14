# Changelog

All notable changes to this project are recorded here. Dates are in ISO format. Newest entries come first.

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
