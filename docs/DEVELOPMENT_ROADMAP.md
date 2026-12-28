# Development Roadmap

> **Status:** **Approved** (Phase 0 signed off 2026-12-14). Phase 1 signed off 2026-12-15 ([gate report](gates/PHASE_1_GATE.md)). Phase 2 signed off 2026-12-16 ([gate report](gates/PHASE_2_GATE.md)). Phase 3 signed off 2026-12-17 ([gate report](gates/PHASE_3_GATE.md)). Phase 4 signed off 2026-12-23 ([gate report](gates/PHASE_4_GATE.md)). Phases 5 and 6 are built at the same time, by two people (D-160, §7a).
> **Source:** Requirements §36, adjusted for the engineering rules: the web app is deferred (D-012) and the backend is FastAPI (D-011).
> **Gate rule:** No phase starts until the previous phase meets its acceptance criteria **and** the owner has signed it off (requirements §38 rule 22). Unfinished or unvalidated modules stay behind feature flags (MODULE_REGISTRY §5). The owner made one exception: Phase 6 is built beside Phase 5 (D-160). Phase 6's own gate still waits for Phase 5's sign-off.

---

## 1. Phase Overview

| Phase | Goal | Modules | Workflows delivered |
|---|---|---|---|
| **0** | Architecture and planning | — (docs) | — |
| **1** | Core foundation | core, auth, users, access, organizations, employees (basic record and reporting lines, maintained by HR), audit, settings (flags and modules), dashboard (system); mobile foundation | — |
| **2** | Shared business infrastructure | approvals, notifications, documents, search, calendar, settings (sequences), finance (structures and posting interface), integrations (SMTP, push, storage), cost centers | Generic request → approval |
| **3** | HR and employee services | employees (full HR profile), attendance, leave, timesheets, employee_services, communication (announcements) | D (part 1: onboarding → attendance → leave → timesheets) |
| **4** | CRM, sales, tendering | crm, sales, tenders, contracts | A (lead → contract) |
| **5** | Engineering projects | projects (including engineering documents and site reports), timesheets ↔ projects link | A (contract → project → budget → milestones), G |
| **6** | Procurement and inventory | procurement, inventory | B (up to the goods receipt and stock), C |
| **7** | Finance and payroll | finance (full ledger, AR/AP, payments, banks, budgets, reports, fixed assets), payroll | A (invoice → payment), B (invoice → payment), D (complete), F |
| **8** | Maintenance, assets, QHSE | maintenance, assets, qhse | E |
| **9** | Advanced services and portals | restaurant, communication (full), portals, recruitment, performance | Candidate → employee conversion |
| **10** | AI and business intelligence | dashboard (executive KPIs), reporting (center), ai_assistant | KPI drill-downs |
| **11** | Production readiness | Cross-cutting | All workflows re-verified end to end |

**Ordering notes**

- **Posting interface early:** finance *structures* and the posting interface arrive in Phase 2, because Phases 6–7 post through them. Business modules that come before Phase 7 record their source documents, and those documents are posted once the Phase-7 posting providers exist. Phase 6 inventory valuation postings are enabled together with Phase 7.
- **Timesheets:** Phase 3 timesheets use activity codes and cost centers. Project and task links are added in Phase 5 (Q-015).
- **Module reports:** each module ships its own operational reports in its own phase. Phase 10 adds the reporting *center*, schedules, and the executive layer.

## 2. Module Definition of Done

This follows requirements §35 and the rules. A module is **done** only when every item is true:

1. Models and Alembic migrations exist. A migration on an empty database succeeds.
2. The service layer implements the business rules and state machines.
3. API endpoints are implemented and documented in OpenAPI.
4. Permissions are enforced on every endpoint. Isolation and permission tests pass.
5. Mobile screens are connected to the real API. Every standard state is handled (Rule §19). AR/RTL and EN/LTR are both verified.
6. Validation and error handling work end to end, with localized messages.
7. Audit logging covers the actions SECURITY §13 requires.
8. Unit, API, and integration tests pass, run against PostgreSQL.
9. Docs are updated: PERMISSIONS, DATABASE_SCHEMA (column-level), COMPONENT_LIBRARY, TESTING, CHANGELOG, IMPLEMENTATION_STATUS.
10. Integration with related modules is verified through the workflow tests (BUSINESS_WORKFLOWS §10).
11. No screen is over 150 lines. Lint, type checks, and the file-length check are green.

## 3. Phase 0: Architecture and Planning

| Deliverable | File |
|---|---|
| Requirements (verbatim) | PRODUCT_REQUIREMENTS.md |
| System architecture, repository structure, module dependency graph | ARCHITECTURE.md |
| Module registry and feature flags | MODULE_REGISTRY.md |
| Proposed ERD | DATABASE_SCHEMA.md |
| Role and permission matrix | PERMISSIONS.md |
| Cross-module workflows | BUSINESS_WORKFLOWS.md |
| Accounting rules | ACCOUNTING_RULES.md |
| Screen inventory | SCREEN_INVENTORY.md |
| Design-system proposal | DESIGN_SYSTEM.md |
| API conventions, security design | API_CONVENTIONS.md, SECURITY.md |
| Scope, assumptions, open questions, risks | PROJECT_CONTEXT.md |
| Roadmap and acceptance criteria | this file |
| Decisions | DECISIONS.md (D-011 onward) |

**Acceptance criteria**

- [x] Every document above exists, and every link between documents resolves.
- [x] Module ids, permission codes, entity names, and posting kinds are consistent across all documents (checked by script).
- [x] The owner has answered (or accepted the defaults for) every question marked *Phase 1* in PROJECT_CONTEXT §6: Q-009, Q-010, Q-011, Q-012, Q-014, Q-027. Defaults accepted 2026-12-14 (D-043).
- [x] The owner signed off Phase 0 on 2026-12-14.
- [x] The folder has been renamed, to `ERP system`. The name still contains a space; see R-013.
- [ ] Docker Desktop is running. This is checked at the start of the first Phase 1 session.

## 4. Phase 1: Core Foundation (prioritized backlog)

| Id | Priority | Item | Done when |
|---|---|---|---|
| P1-01 | Must | Repository and tooling: `git init`, `.gitignore`, `.editorconfig`, `.env.example`, README | Clean `git status`. No secrets tracked. |
| P1-02 | Must | `docker-compose.yml`: postgres, redis, minio, mailpit; healthchecks | `docker compose up` reports every service healthy |
| P1-03 | Must | `scripts/check-file-lengths.mjs` (D-003) with self-tests | It fails on a fixture screen over 150 lines and warns on the soft limits |
| P1-04 | Must | CI workflow (`.github/workflows/ci.yml`) | Runs locally with the same commands. The workflow file is ready for when the GitHub repository exists. |
| P1-05 | Must | Backend skeleton (ARCHITECTURE §6): app factory, config, DB session, base model mixins, naming convention, error envelope, request id, JSON logging, health endpoints | Health endpoints are green. Ruff and mypy are clean. |
| P1-06 | Must | Alembic plus the test harness: PostgreSQL test database, transactional fixtures, factories | `pytest` runs against PostgreSQL. Migrations upgrade from an empty database. |
| P1-07 | Must | Shared query helpers: keyset pagination, allowlisted filters and sorting (API_CONVENTIONS §5–§6) | Unit-tested |
| P1-08 | Must | `organizations` module: organizations, branches, departments (tree), teams, positions | CRUD, permission, and isolation tests pass |
| P1-08b | Must | `employees` module (HR-owned basic record): employee code, names (AR/EN), branch, department, team, position, direct manager, head/lead flags, status; loop-free manager chains; placement provider for data scopes. The login link moves to P1-09 (D-062). | CRUD, permission, isolation, and manager-chain tests pass |
| P1-09 | Must | `users` and `auth`: login (email or employee ID), Argon2id, access and refresh tokens with rotation and reuse detection, sessions, logout, suspension, lockout, rate limits; the employee login link (`employees.user_id`, D-062); authorship columns (D-066). **Done** (D-063 to D-066). | The SECURITY §22 auth tests pass |
| P1-10 | Must | Password reset and email verification (AR/EN emails through Mailpit); the guessable-password check and the password-changed email deferred from P1-09. **Done** (D-067, D-068). | End-to-end test through Mailpit |
| P1-11 | Must | TOTP MFA and recovery codes, step-up re-authentication. **Done** (D-069, D-070). | Tests cover enrollment, challenge, replay, recovery, and step-up expiry |
| P1-12 | Must | `access`: permission registry and sync, roles, 23 templates (data migration), scoped assignments, `require_permission`, data-scope resolver (with the `employees` placement provider, D-062), field masking, SoD-06; organization membership and required MFA by role; the request body size limit deferred from P1-05. **Done** (D-072). | Permission-matrix tests for the Phase 1 permissions |
| P1-13 | Must | `audit`: writer, append-only trigger, per-organization hash chain, redaction, viewer API, security events, login history. **Done** (D-073). | Immutability and chain-verification tests |
| P1-14 | Must | `settings`: module settings and feature flags (cached); `GET /me/bootstrap`; the per-organization password and MFA policy, branding, and the `426` app-version check deferred to it. **Done** (D-074). | Bootstrap contract test |
| P1-15 | Must | CLIs: super-admin bootstrap (credentials from env or a prompt), permission sync, **synthetic** seed (labelled). **Done** (D-075). | Idempotent re-runs |
| P1-16 | Must | Mobile foundation: Expo app (pinned SDK), TypeScript strict, ESLint/Prettier/import rules, Jest with React Native Testing Library, path alias. **Done** (D-076). | `lint`, `typecheck`, and `test` are green |
| P1-17 | Must | Theme system (DESIGN_SYSTEM): tokens, `createStyles`, light/dark/system, branding override, fonts. **Done** (D-077). | Tokens are snapshot-tested. No colour literals (ESLint). |
| P1-18 | Must | i18n: AR/EN resources per module, RTL switching with the reload flow (D-008), number and date formatting (Q-010). **Done** (D-078). | RTL tests |
| P1-19 | Must | API layer: Axios client, interceptors, single-flight refresh, `ApiError`, generated OpenAPI types, query-key factories. **Done** (D-079). | Hook tests with a mocked transport cover refresh concurrency |
| P1-20 | Must | Session and permissions: SecureStore, Zustand stores, `ProtectedRoute`, `CanAccess`, `usePermissions`, module registry, the tab shell (Home, Work, More; Requests and Notifications join in Phase 2), and the sign-in and MFA screens. **Done** (D-080). | Navigation and permission tests |
| P1-21 | Must | Phase-1 shared components (SCREEN_INVENTORY §5) plus COMPONENT_LIBRARY.md: lists, details, form choices, feedback, and the offline state; headers, dashboard, and employee components wait for their screens. **Done** (D-081). | Component tests: themes, RTL, accessibility labels |
| P1-22 | Must | Auth screens: forgot and reset password, verify email, forced password change, and the sign-in refinements (employee-code flag, language switch). Sign-in and MFA were built in P1-20 (D-080). **Done** (D-082). | Each screen is ≤ 150 lines and covers every state |
| P1-23 | Must | Home (dashboard system and Phase-1 widgets), Work grid, More, profile, preferences, security (password, MFA, sessions). The Work grid came with P1-20. **Done** (D-083). | Verified on the iOS simulator |
| P1-24 | Must | Administration: users, roles and permission editor, assignments, organization structure, members, audit, login history, security events, modules and flags, password policy, branding. Employees (HR's basic record) joined Work; members are the users list, as membership is derived (D-064). **Done** (D-084). | Verified on the iOS simulator against the real API |
| P1-25 | Should | Opt-in biometric unlock (`expo-local-authentication`) | Device test on the simulator, where biometrics can be simulated. **Done** (D-085). |
| P1-26 | Must | Phase gate: the full suite, simulator screenshots (EN/AR × light/dark), docs (SECURITY, API_CONVENTIONS, TESTING, CHANGELOG, IMPLEMENTATION_STATUS) | Acceptance criteria below are met. **Done**; signed off 2026-12-15 ([gate report](gates/PHASE_1_GATE.md), D-086). |

**Phase 1 acceptance criteria**

- [x] Every Phase-1 endpoint enforces permissions, and **each** has a permission-denied test and a cross-organization isolation test.
- [x] The auth security suite passes: lockout, rate limit, refresh rotation, reuse revocation, suspension revoking sessions, MFA replay rejection, step-up expiry, an identical response for unknown accounts.
- [x] Audit events cannot be updated or deleted at the database level, and the chain verifies.
- [x] `alembic upgrade head` works on an empty database, there is one head, and `alembic check` shows no drift.
- [x] On the iOS simulator against the real API: login → bootstrap → permission-driven navigation → an admin CRUD action, in EN/LTR and AR/RTL, light and dark (screenshots stored with the gate report).
- [x] No screen is over 150 lines. Lint, type checks, and tests are green for backend and mobile.
- [x] Docs are updated, and the owner has signed off. *The owner signed off Phase 1 on 2026-12-15.*

## 5. Phase 2: Shared Business Infrastructure (prioritized backlog)

| Id | Priority | Item |
|---|---|---|
| P2-01 | Must | Transactional outbox, the event dispatcher worker, the idempotency-key service, the state-machine helper. **Done** (D-087). |
| P2-02 | Must | Document sequences (gapless allocation). **Done** (D-088). |
| P2-03 | Must | Approval engine: definitions, versions, steps, resolvers (`direct_manager`, `department_head`, `role_in_scope`, `specific_user`, registered), conditions, parallel groups, delegation, escalation (beat), SoD-01, the inbox. **Done** (D-089). |
| P2-04 | Must | Request types and dynamic forms (`form_versions`, `generic_requests`), with `DynamicForm` on mobile. **Done** (D-090). |
| P2-05 | Must | Notifications: in-app, push (Q-018), email (SMTP adapter), preferences, de-duplication, WebSocket push. **Done** (D-091); push is built without a gateway and stays off until Q-018 is answered. |
| P2-06 | Must | Documents: folders, versions, presigned upload and download, MIME sniffing, size limits, optional ClamAV, access logs, retention policies. **Done** (D-092), with `file` fields in forms. The production storage server stays a deployment choice (R-019). |
| P2-07 | Must | Calendar: work calendars, holidays, company events. **Done** (D-093) |
| P2-08 | Should | Global search across modules, showing only what the caller may open, with Arabic-aware matching that list searches share. **Done** (D-094) |
| P2-09 | Must | Finance structures: currencies, exchange rates, fiscal years and periods (locking), chart of accounts and control-account roles, journals, manual journal entries, `finance.interface.post` with I-1 to I-10 tests, analytic accounts, finance partners, cost centers. **Done** (D-095) |
| P2-10 | Must | Mobile: Requests tab, Notifications tab, documents, calendar, search; admin screens for workflows, request types, forms, sequences, notification types, calendars, cost centers, and finance setup, with journal entries. **Done** (D-096) |
| P2-11 | Must | Phase gate: all workflow-engine tests, posting invariant tests, screenshots, docs. **Done** (D-097, D-098); signed off 2026-12-16. |

**Phase 2 acceptance criteria**

- [x] One configurable workflow routes at least 3 different request types: sequential, parallel, conditional on amount, with delegation, escalation, and returns. The version used is pinned per request.
- [x] Self-approval is rejected, and every approval action is audited.
- [x] Notifications are de-duplicated per event and recipient. Push and email previews contain no restricted data (tested).
- [x] Uploaded files are type-sniffed and size-limited. Access goes only through short-lived URLs. Access is logged.
- [x] Posting invariants I-1 to I-10 are tested, including concurrent duplicate posting (P2-09).
- [x] Everything else matches the Phase 1 criteria pattern (permissions, isolation, CI green, simulator verification, docs). The evidence is in the [gate report](gates/PHASE_2_GATE.md).
- [x] The owner has signed off. *The owner signed off Phase 2 on 2026-12-16.*

## 6. Phase 3: HR and Employee Services (prioritized backlog)

Each module gets its API first and its screens next, so it can be tried before the following one starts (D-099).

| Id | Priority | Item |
|---|---|---|
| P3-01 | Must | HR profile, API part 1: employment types, contracts that never overlap, restricted personal details with the national ID encrypted, emergency contacts, and onboarding in one step (`employees.employee.onboarded`). **Done** (D-100) |
| P3-02 | Must | HR profile, API part 2: bank accounts (encrypted), qualifications, certifications, skills and experience, the photo, files on contracts and certificates; everyone's own profile, with their own contact details to update; reminders before a contract, probation, or certificate ends. **Done** (D-101) |
| P3-03 | Must | Screens: the employee's HR profile, contracts, onboarding in steps, and one's own profile. **Done** (D-102) |
| P3-04 | Must | Attendance setup, API: work schedules, shifts and their assignment, and business locations. **Done** (D-103) |
| P3-05 | Must | Attendance, API: check-in and check-out (idempotent, `attendance.location_check` off by default), lateness, early departures, absence, corrections and overtime through the approval engine, and the attendance report. **Done** (D-104) |
| P3-06 | Must | Offline foundation in the app: an encrypted local store, its key in SecureStore, the sync queue with retries and conflicts, a visible sync status, and a wipe at sign-out. **Done** (D-105) |
| P3-07 | Must | Attendance screens: check-in and check-out (offline too), one's history, corrections, the team's board, schedules and shifts, who works them, and business locations. **Done** (D-106) |
| P3-08 | Must | Leave, API: types, effective-dated policies, accrual, carryover, and the ledger the balances come from; requests through the approval engine, counted in working days; the team's leave calendar. **Done** (D-107) |
| P3-09 | Must | Leave screens: balances, a request with its balance preview, the team's calendar, types and policies. **Done** (D-108) |
| P3-10 | Must | Timesheets, API: activity codes, weekly sheets with cost centers, and approval through the engine (Q-015). **Done** (D-109) |
| P3-11 | Must | Timesheet screens: the week, a day's entries, history, and drafts offline. **Done** (D-110) |
| P3-12 | Should | Employee services and announcements, API and screens: the self-service hub, document, equipment, and IT requests with their fulfilment, request types for an audience, announcements to the organization or a department, and the HR widgets on Home. **Done** (D-111) |
| P3-13 | Should | Importing employees from a file, checked before anything is written (Q-013). **Done** (D-112) |
| P3-14 | Must | Phase gate: Workflow D part 1 end to end, the full suites, screenshots (EN/AR × light/dark), docs. **Done** ([gate report](gates/PHASE_3_GATE.md)); signed off 2026-12-17. |

**Phase 3 acceptance criteria**

- [x] Employee onboarding completes the employee record, restricted personal details, and contract with no duplicate entry.
- [x] Check-in/out works offline (queued, idempotent).
- [x] Location is captured only at check-in and check-out, and only with the flag on.
- [x] The leave balance always equals the sum of its ledger, and approval and cancellation update it atomically.
- [x] Timesheet approval runs through the engine.
- [x] Sensitive HR fields are masked without the permission (tested).
- [x] The module definition of done (§2) holds for every module: permissions, isolation, checks green, simulator verification, docs.
- [x] The owner has signed off. *The owner signed off Phase 3 on 2026-12-17.*

**Not in this phase:** salaries and payslips (payroll, Phase 7), assigned assets (Phase 8), project and task links on timesheets (Phase 5), expenses and salary advances (Phase 7), biometric attendance devices (Q-019), and direct messages and discussions (Phase 9).

## 7. Phase 4: CRM, Sales, Tenders, and Contracts (prioritized backlog)

| # | Priority | Item |
|---|---|---|
| P4-01 | Must | Customers, API: companies and individuals with their segment and account manager, contacts, how satisfied they are, and the partner the ledger knows them by. A customer entered twice is refused. A narrow grant reaches the customers of the people in it. **Done** (2026-12-17) |
| P4-02 | Must | Leads and opportunities, API: lead sources, leads and their qualification, configurable stages that are mapped to won or lost, probability, value, and expected closing, the reasons for losing, and activities (calls, meetings, follow-ups) with reminders. **Done** (2026-12-17) |
| P4-03 | Must | Documents of a record: library documents linked to customers and opportunities, and later to tenders and contracts, with their versions, approval, and confidentiality (`document_links`, deferred from P2-06). **Done** (2026-12-18) |
| P4-04 | Must | CRM screens: customers with their contacts and history, leads, the pipeline as a board, a list, and a calendar, activities, and the setup of stages, sources, reasons, and segments. **Done** (2026-12-17) |
| P4-05 | Must | Quotations, API: the bill of quantities in sections, cost kinds, margin, and discount, immutable revisions, approval through the engine (SoD-07), and the customer's answer. **Done** (2026-12-18) |
| P4-06 | Must | The quotation as a PDF: branded, in Arabic and English (WeasyPrint, R-006), and kept with its revision. **Done** (2026-12-18) |
| P4-07 | Must | Quotation screens: the list, the builder section by section, revisions side by side, the PDF, and the approval. With them, the logo on the Branding screen, and the seed's quotations. **Done** (2026-12-20) |
| P4-08 | Must | Tenders, API and screens: RFQs, RFPs, and public and private tenders, deadlines with reminders, documents, technical and commercial offers, submission, and award. With them, the seed's tenders. **Done** (2026-12-21) |
| P4-09 | Must | Contracts, API: conversion of an accepted quotation or an awarded tender, once; approval; milestones, advance payment, retention, guarantees and warranty with reminders; amendments and variation orders (Workflow G, steps 1 to 5 and 7). With them, the seed's contract. **Done** (2026-12-21) |
| P4-10 | Must | Contract screens. **Done** (2026-12-23) |
| P4-11 | Should | Importing customers and their contacts from a file (Q-013), and the sales figures on Home. **Done** (2026-12-23) |
| P4-12 | Must | Phase gate: Workflow A, steps 1 to 7, end to end, the full suites, screenshots (EN/AR × light/dark), docs, and the review of the web admin app (Q-017). **Done** ([gate report](gates/PHASE_4_GATE.md)); signed off 2026-12-23. |

**Phase 4 acceptance criteria**

- [x] Pipeline stages are configurable, and each is mapped to open, won, or lost. *P4-02 and P4-04 (D-122, D-123).*
- [x] An approved quotation revision can't change, and a new revision keeps the history. *P4-05 (D-126): `409 sales.revision_locked`, tested.*
- [x] The bilingual, branded quotation PDF renders Arabic correctly (R-006). *P4-06 (D-127): rendered pages checked by eye in both languages, and the fonts, direction marks, and layout tested. Its pages are in the [Phase 4 gate report](gates/PHASE_4_GATE.md), §2.3.*
- [x] A quotation becomes one contract at most, only once it is approved and accepted, and the contract is approved too (Workflow A, steps 1 to 7). *P4-09 (D-130) and the gate (D-133): `tests/workflows/test_sales_to_contract.py`, and a race test of two conversions at once.*
- [x] Costs and margins are shown only with their permission (tested), and never in a customer's document. *The API in P4-05 (D-126); the PDF in P4-06 (D-127), which no field of can hold a cost, tested in both languages.*
- [x] Whoever prepared a quotation can't approve it (SoD-07, tested). *P4-05 (D-126): neither its sender nor its owner, through the engine.*
- [x] The module definition of done (§2) holds for every module: permissions, isolation, checks green, simulator verification, docs. *The [gate report](gates/PHASE_4_GATE.md), §2.7, §3, and §5.*
- [x] The owner has signed off. *The owner signed off Phase 4 on 2026-12-23.*

**Not in this phase:** projects and their budgets (Phase 5), the product catalogue behind a bill of quantities (Phase 6; until then a line is described by hand), customer invoices and payments (Phase 7), installed assets, service tickets, and maintenance history of a customer (Phase 8), and the customer portal (Phase 9). No tax rate is proposed: whoever prepares a quotation enters it (Q-004).

## 7a. Phase 6: Procurement and Inventory (prioritized backlog)

Built at the same time as Phase 5, by somebody else (D-160). Its number stays 7a so that §8 and §9 keep theirs, which other documents name.

**What makes it possible:** `projects` depends on `procurement` and `inventory`, never the other way round (ARCHITECTURE §7). A purchase request, a reservation, or an issue names where it came from by `source_type` and `source_id`, and the budget check asks whichever `budget_provider` is registered. So only the items marked **needs Phase 5** wait for it.

| # | Priority | Item |
|---|---|---|
| P6-01 | Must | The product catalogue, API: products, spare parts, consumables, and services, with their number, category, manufacturer, brand, model and part numbers, barcode, unit, tracking (none, by lot, or by serial number), and typed specifications; the category tree, manufacturers, and units that an organization sets up; datasheets from the library; search. **Done** (2026-12-24) |
| P6-02 | Must | Warehouses and stock, API: warehouses of a branch with their bins, the immutable ledger of moves, what is on hand in each bin, by lot and serial number, receipts, issues, transfers, and returns. Never below zero, also when two people move the same stock at once. **Done** (2026-12-24) |
| P6-03 | Must | Reservations, counts, and adjustments, API: stock kept for a source document, counts with their differences, damaged stock, adjustments approved by somebody else (SoD-08), the audited exception to negative stock, and reorder points. **Done** (2026-12-24) |
| P6-04 | Must | Catalogue screens: products, their page and form, the set-up of categories, manufacturers, and units, and the barcode scanner with the camera. With them, the seed's products. **Done** (2026-12-24) |
| P6-05 | Must | Stock screens: on hand by warehouse and bin, the ledger, receipts, issues, transfers, reservations, counts with drafts kept offline, adjustments, and the trace of a serial number. With them, the seed's stock. **Done** (2026-12-24) |
| P6-06 | Must | Suppliers, API: suppliers with their contacts, categories, approved list, price lists, lead times, and payment terms, the partner the ledger knows them by, bank details that a second person confirms (SoD-09), and evaluations. **Done** (2026-12-24) |
| P6-07 | Must | Purchase requests, API: from a department, a warehouse, or a registered source, with the budget check through the `budget_provider`, and approval through the engine with thresholds. **Done** (2026-12-24) |
| P6-08 | Must | Requests for quotation, API: sent to suppliers, their quotations written down, compared side by side, and one selected, with who chose it and why. **Done** (2026-12-24) |
| P6-09 | Must | Purchase orders, API: from a selected quotation or an approved request, approved by somebody other than who made them (SoD-05), with shipping, delivery dates, changes, cancellation before any receipt, and what is committed. **Done** (2026-12-24) |
| P6-10 | Must | Goods receipts, API: partial deliveries, stock moves in the same transaction, quality inspection, and returns to the supplier. **Done** (2026-12-24) |
| P6-11 | Must | Supplier invoices, API: entered once, matched against the order and the receipts within tolerances, exceptions approved by somebody not involved in the order (SoD-05), and import, customs, and other landed costs. **Done** (2026-12-24) |
| P6-12 | Must | Procurement screens, first part: suppliers, purchase requests, requests for quotation, and the comparison. **Done** (2026-12-24) |
| P6-13 | Must | Procurement screens, second part: purchase orders, goods receipts with the scanner, inspections, supplier invoices, and match exceptions. With them, the seed's purchases. **Done** (2026-12-25) |
| P6-14 | Should | Importing products and suppliers from a file (Q-013), a quotation's lines chosen from the catalogue, and the stock and purchasing figures on Home, with the reorder points' screens. **Done** (2026-12-25) |
| P6-15 | Must | **Needs Phase 5.** Projects as a source: material requests, reservations, issues, and returns for a project, the project's budget provider and commitments, and the `project` scope of the project roles. |
| P6-16 | Must | **Needs Phase 5 signed off.** Phase gate: Workflow B through the goods receipt and Workflow C, end to end, the full suites, screenshots (EN/AR × light/dark), docs, and the review of the web admin app (Q-017). |

**Phase 6 acceptance criteria**

- [ ] Workflow B through the goods receipt (B1 to B8), with the supplier invoice and its match (B9, without its posting), and Workflow C, pass.
- [ ] The same supplier invoice can't be entered twice.
- [ ] Stock never goes below zero, unless an audited exception was approved.
- [ ] What is on hand equals the sum of the moves, also after concurrent tests.
- [ ] Barcode scanning works on a device.
- [ ] Whoever made a purchase order, a stock adjustment, or a change of bank details can't approve it (SoD-05, SoD-08, SoD-09, tested).
- [ ] The module definition of done (§2) holds for both modules.
- [ ] The owner has signed off.

**Needs the owner's answer:** the approval thresholds and match tolerances, which are configured and never invented. The valuation method is answered: the weighted average (Q-002, 2026-12-24).

**Not in this phase:** posting to the ledger (the providers come with Phase 7; the documents are kept for it), supplier payments (Phase 7), requests from maintenance tickets and issues for work orders (Phase 8), and the supplier portal (Phase 9).

**How the two phases stay out of each other's way (D-160)**

| Shared thing | Rule |
|---|---|
| Branches | Each item on its own branch, from an up-to-date `main`. Merge often, one item at a time. |
| Migrations | Both start from `2aef96ce20f3`. Whoever merges second rebases and points their first migration's `down_revision` at the new head: `alembic heads` must show one. |
| Decision numbers | Phase 5 uses D-135 to D-159, and Phase 6 uses D-160 onward. |
| `contracts/openapi.json` and the app's generated types | Never merged by hand: take either side, then regenerate both. |
| `INSTALLED_MODULES`, the role templates' test, the flags' test, the seed, the app's registries | Both sides add lines. Keep both. |
| IMPLEMENTATION_STATUS, CHANGELOG | Each phase writes its own entries. Keep both. |
| Changes to a shared service or component | Small, on a branch of their own, merged first. |

## 7b. Phase 5: Engineering Projects (prioritized backlog)

Started on 2026-12-27, beside Phase 6 (D-160): the rules for working side by side are in §7a. Its number stays 7b so that §8 and §9 keep theirs.

| # | Priority | Item |
|---|---|---|
| P5-01 | Must | Projects, API: a project started once from a signed contract (A8), with its type, manager, department and branch, plan, progress, members, documents, and analytic account; its states from planning to closed; who sees which through the `project` scope. **Done** (2026-12-27) |
| P5-02 | Must | Planning, API: the work breakdown structure, tasks and subtasks with their assignees and planned hours, dependencies that never form a loop, and the project's milestones beside the contract's (A10). **Done** (2026-12-27) |
| P5-03 | Must | Budgets, API: a budget by cost type, its revisions, approval through the engine (A9) with the resolver `projects.project_manager`, and budget against committed and actual without double counting (ACCOUNTING_RULES §6). With it, the `budget_provider` that P6-15 needs. **Done** (2026-12-27) |
| P5-04 | Must | Project screens: the list, the project with its members and documents, starting one from its contract, and the types of projects. With them, role assignments over one project, and the seed's projects. **Done** (2026-12-28) |
| P5-05 | Must | Planning screens: the task list and board, one's own tasks, milestones, and the timeline. **Done** (2026-12-28) |
| P5-06 | Must | Timesheets and projects: project and task on a timesheet's line, checked against the member's projects, and the hours spent (Q-015). |
| P5-07 | Must | Site reports, API and screens: the day's work, people, equipment, and photos, written offline and sent later, with conflicts handled. |
| P5-08 | Must | Risks, issues, and change requests, and Workflow G: an accepted variation (`contracts.contract.amended`) revises the project's budget once. Meetings with their actions. |
| P5-09 | Must | Engineering documents, API: submittals, material approvals, shop and as-built drawings, RFIs, and site instructions, each version with its own approval. |
| P5-10 | Must | Completion, API: inspections, FAT and SAT, commissioning, punch lists, handover, and the warranty. |
| P5-11 | Must | The screens of P5-08 to P5-10. |
| P5-12 | Should | Budget screens, who is planned where, and the projects' figures on Home. |
| P5-13 | Must | Phase gate: Workflow A from the contract to the milestones (A8 to A10) and Workflow G, end to end, the full suites, screenshots (EN/AR × light/dark), docs. |

**Phase 5 acceptance criteria**

- [ ] Contract → project → budget → milestones works (A8 to A10).
- [ ] An accepted variation revises the budget once, also when its event arrives twice (Workflow G).
- [ ] Budget, committed, and actual reconcile (ACCOUNTING_RULES §6).
- [ ] Site reports with photos are written offline and sync, with conflicts handled.
- [ ] Approvals of engineering documents are versioned.
- [ ] The module definition of done (§2) holds.
- [ ] The owner has signed off.

**Answered by the owner (2026-12-27, D-138):** a project may exist without a contract, a contract has one project, and progress is worked out from finished tasks. Who approves a budget, and above which amount, is configured and never invented.

**Not in this phase:** purchases, reservations, and issues for a project (P6-15), customer invoices for the milestones (Phase 7), maintenance after the handover (Phase 8), and what a customer sees in the portal (Phase 9).

## 8. Phases 5–11: Scope and Acceptance Criteria

| Phase | Acceptance criteria (in addition to the module definition of done for every module) |
|---|---|
| **5 Projects** | Contract → project → budget → milestones works (A8–A10). Variations follow Workflow G. Budget vs committed vs actual reconciles (ACCOUNTING_RULES §6). Offline site reports with photos sync, with conflict handling. Engineering-document approvals are versioned. |
| **6 Procurement / inventory** | Workflow B through goods receipt, and Workflow C, pass. Duplicate supplier invoices are blocked. Negative stock is blocked unless an audited exception exists. Quants equal the sum of moves after concurrent tests. Barcode scanning works on the device. |
| **7 Finance / payroll** | Workflows A, B, D, and F complete through payment. The trial balance is always zero. Period locks and reversals work. Payroll SoD-04 is enforced. Payroll and tax rules are **validated by a specialist** before any non-test use (Q-004). E-invoicing stays off until it is authorized. The accountant signs off on the reports. |
| **8 Maintenance / assets / QHSE** | Workflow E works end to end, including offline work orders with signatures and the service report PDF. SLA timers and escalation work. Custody acknowledgment and return at offboarding work. Restricted incidents are hidden without the permission. |
| **9 Portals and advanced** | Portal users see **only** their own party's records (an attempted cross-party access test). Margins, salaries, and internal costs never appear in portal responses (schema tests). Candidate → employee conversion has no re-entry. The restaurant module is isolated unless its flag is on. |
| **10 AI and BI** | Every KPI has a documented formula and a drill-down to its records. Reports respect permissions. The AI assistant answers only through permission-aware read-only tools, cites its records, makes no external calls unless authorized, and the ERP works fully with AI disabled. Forecasts are shown only when enough data exists, and are labelled. |
| **11 Production readiness** | Workflows A–G are re-verified end to end. Performance tests at 10× A-004 pass. The security review is done (the owner may commission a penetration test, Q-024). The backup → restore procedure has been **executed and timed** against the RPO/RTO targets (Q-008). DEPLOYMENT.md, the user guide, and the admin guide are written. Android has been verified (D-020). User acceptance testing has been signed off. |

## 9. Ongoing Work in Every Phase

| Area | What happens each phase |
|---|---|
| Testing | Tests are written with the code. Coverage of critical modules never goes down (Rule §24). |
| Security | New endpoints have threat-model notes. Dependency audit and secret scan run in CI. |
| Localization | Every new string goes into both AR and EN. An RTL screenshot pass at each gate. |
| Docs | IMPLEMENTATION_STATUS is updated after every session. DECISIONS records every non-trivial choice. |
| Upgrades | Expo SDK and dependency upgrades only at phase gates, with the full suite (R-010) |
