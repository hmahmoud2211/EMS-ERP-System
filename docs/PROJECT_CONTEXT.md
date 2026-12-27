# Project Context

> **Status:** Phase 0 (2026-12-14). This is the condensed business context. The full owner requirements are in [PRODUCT_REQUIREMENTS.md](PRODUCT_REQUIREMENTS.md).
> **Owner action needed:** please answer the **open questions (§6)**, especially those marked *Phase 1* or *Phase 2*, and confirm the **assumptions (§5)**.

---

## 1. Company

Engineering Management Systems (**EMS**) is an engineering and technology company. Its business areas are:

- **Control and automation:** Building Management Systems (BMS), SCADA, water and wastewater automation, industrial automation, electrical and control systems
- **Digital:** IoT, AI, Digital Twins, data centers, software and mobile applications
- **Services:** engineering maintenance and technical support

The ERP must serve:

- engineering projects and field engineers
- technical teams and warehouses
- procurement of equipment
- customers and suppliers
- the finance departments and executive management

**Egypt is the first market.** The design must also allow international operations, several currencies, branches, and legal entities without being redesigned.

## 2. Objectives (requirements §3)

| # | Objective | Main modules |
|---|---|---|
| 1 | Manage every department in one system | All, through the module registry |
| 2 | Remove duplicate data entry and spreadsheets | Shared master data, conversions with no re-entry (lead → contract → project, candidate → employee) |
| 3 | Digitize internal processes | approvals, employee_services |
| 4 | Follow projects from opportunity to delivery | crm → sales → contracts → projects (Workflow A) |
| 5 | Track revenue, expenses, budgets, profitability | finance, projects, reporting |
| 6 | Automate approvals | approvals (one engine) |
| 7 | Manage employees, salaries, attendance, performance | employees, attendance, leave, payroll, performance |
| 8 | Track equipment, suppliers, purchasing, inventory | procurement, inventory, assets, maintenance |
| 9 | Improve communication between departments | notifications, communication, calendar |
| 10 | Real-time executive dashboards | dashboard, reporting |
| 11 | Reliable operational and financial reports | reporting, finance |
| 12 | AI-powered decision support | ai_assistant (optional, read-only) |
| 13 | Full mobile self-service for employees | employee_services and the Requests tab |
| 14 | Secure, auditable history | audit, security events |

## 3. Scope

| Status | Items |
|---|---|
| **In scope** (mobile client + FastAPI backend) | Every module in [MODULE_REGISTRY.md](MODULE_REGISTRY.md), delivered in the phases of [DEVELOPMENT_ROADMAP.md](DEVELOPMENT_ROADMAP.md) |
| **Deferred** (needs explicit approval) | The React web administration platform and web portals (D-012). Android device verification until Android Studio is installed (D-020). |
| **Out of scope** | Microservices · multi-tenant SaaS (D-013) · any industrial control commands or inbound access to OT networks (D-032) · autonomous AI actions (D-031) · statutory or regulatory certification claims · live e-invoice transmission before authorized testing and approval |

## 4. Owner Decisions on Record

| Date | Decision | Ref |
|---|---|---|
| 2026-12-14 | The engineering rules take precedence over technical recommendations in the requirements | D-001 |
| 2026-12-14 | Stop after Phase 0 for owner review before Phase 1 | Plan |
| 2026-12-14 | The owner renames the project folder to `ems-erp` before Phase 1 | Plan, R-013 |
| 2026-12-14 | iOS-simulator verification now; Android once Android Studio is installed; no EAS | D-020 |
| 2026-12-14 | EMS's own system, single-tenant per deployment | D-013 |
| 2026-12-14 | **Phase 0 signed off.** Phase 1 approved to start. The folder was renamed to `ERP system`. | DEVELOPMENT_ROADMAP §3 |
| 2026-12-14 | The HR module owns each employee's department, team and direct manager; the basic employee record moves into Phase 1 | D-036 |
| 2026-12-14 | Proposed defaults accepted for every Phase-1 question (Q-009, Q-010, Q-011, Q-012, Q-014, Q-027) | D-043 |

## 5. Assumptions (please confirm or correct)

| Id | Assumption |
|---|---|
| A-001 | The first organization is EMS's Egyptian company: base currency **EGP**, timezone **Africa/Cairo**, languages AR and EN (see Q-014). **Confirmed 2026-12-14.** |
| A-002 | The fiscal year runs January to December unless an organization is configured otherwise. **Confirmed 2026-12-14.** |
| A-003 | The default working week has a Friday–Saturday weekend in Egypt. It is configurable per branch and calendar. |
| A-004 | Data volume for planning: up to about 1,000 users, about 500 employees, and tens of thousands of documents per year. Performance tests use 10× these figures. |
| A-005 | Offices have reliable internet. Field sites may not, so the offline scope covers field work only (Rule §21). |
| A-006 | EMS provides an SMTP account for system email (Microsoft 365 or Google Workspace, Q-033). |
| A-007 | The app is distributed privately to staff. The distribution channel is decided before the first release (Q-022). |
| A-008 | No statutory calculation (tax, social insurance, e-invoicing) goes live without specialist validation. |
| A-009 | All development and demo data is synthetic and labelled as such. |
| A-010 | Employee codes are unique **across the whole deployment**, so login by employee ID needs no organization picker (see Q-011). **Confirmed 2026-12-14.** |

## 6. Open Business Questions

**Phase** is the first phase each answer blocks. Until a question is answered, the proposed default applies and is labelled as an assumption in the product.

| Id | Question | Proposed default | Phase |
|---|---|---|---|
| Q-001 | How is project revenue recognized: on billing, or by percentage of completion? | Billing-based (ACCOUNTING_RULES §12) | 7 |
| Q-002 | Which inventory valuation method: weighted average or FIFO? | **Answered by the owner on 2026-12-24: weighted average** (D-162). The accountant validates it before Phase 7 posts it | 6 |
| Q-003 | Will EMS provide its chart of accounts, or approve a proposed template? Who maps the control accounts? | EMS's accountant provides it | 2 |
| Q-004 | Who supplies and validates the Egyptian income-tax and social-insurance rules, and how are they reviewed? | Specialist-validated, effective-dated rule versions | 7 |
| Q-005 | E-invoicing and e-receipt scope: which legal entities are registered, credentials, timeline? | Adapter built but off (`finance.e_invoicing`) | 7 |
| Q-006 | Default approval chains and thresholds for purchase, payment, quotation, and the journal dual-control amount | To be configured by admins. Example templates are seeded. | 2 |
| Q-007 | Retention periods for audit, logs, attendance location, documents, and backups, and legal review under Egypt's data-protection law (Law 151/2020) | DATABASE_SCHEMA §27 proposals, pending legal review | 2 |
| Q-008 | Hosting: cloud or on-prem first? Region and data residency? Recovery targets (RPO/RTO) and backup budget? | Decide before staging (Phase 11 at the latest) | 11 |
| Q-009 | Confirm the roles that require MFA (PERMISSIONS §5) | **Accepted:** as listed. MFA is required for super_admin, ceo, general_manager, hr_manager, hr_officer, finance_manager, accountant, it_admin, auditor, and any custom role holding a payroll or payment permission. | 1 · **default accepted 2026-12-14** |
| Q-010 | Arabic digits: Western (0–9) or Arabic-Indic (٠–٩)? Set per organization, per user, or both? | **Accepted:** a per-user setting, defaulting to Western digits (0–9) | 1 · **default accepted 2026-12-14** |
| Q-011 | Employee code format, uniqueness (deployment-wide or per company), and any existing IDs to import | **Accepted:** unique across the whole deployment (A-010), entered by HR. Importing existing IDs is covered by Q-013. | 1 · **default accepted 2026-12-14** |
| Q-012 | EMS brand assets: colors, logo files, any required font | **Accepted:** the DESIGN_SYSTEM placeholder palette and fonts until EMS supplies brand assets. These can be changed later in Branding settings without code changes. | 1 · **default accepted 2026-12-14** |
| Q-013 | Existing data to migrate (employees, customers, suppliers, products, opening balances)? Sources and formats? | Import tools built per module with validation. **Employees: built (P3-13, D-112),** from a CSV file with their contracts. **Customers and their contacts: built (P4-11, D-132),** from a CSV file with a row for each contact. **Products, and suppliers with their contacts: built (P6-14, D-174),** in the same way. The files EMS has are still to be seen; a sample of their headings would show what is missing. Opening balances come with Phase 7. | 3 |
| Q-014 | Legal entities and branches at go-live; base currency and fiscal-year start for each | **Accepted:** one organization at go-live, EMS Egypt (EGP, Africa/Cairo, January–December fiscal year; A-001, A-002). More companies and branches can be added later. | 1 · **default accepted 2026-12-14** |
| Q-015 | Timesheets arrive in Phase 3, projects in Phase 5. Is it acceptable for Phase-3 timesheets to use activity codes and cost centers, with project and task links added in Phase 5? | Yes | 3 |
| Q-016 | Customer and supplier portals: is the mobile app acceptable for external users, or is a web portal required (the deferred web app)? | Mobile first | 9 |
| Q-017 | When should the deferred web admin app be considered? See SCREEN_INVENTORY §6. | Reviewed at the Phase 4 gate (D-133): stays deferred, as nothing in Phases 1 to 4 needed a wider screen. Review again at the Phase 6 gate, before the finance back-office. Starting one is the owner's decision. | 6 |
| Q-018 | Push gateway: Expo's push service (free, a third-party relay) or direct APNs and FCM? | Generic payloads only, either way. Decide in Phase 2. Built without a gateway and switched off until then (D-091). | 2 |
| Q-019 | Attendance: is location-based check-in wanted? Which biometric device vendors and models are in use? | Location off by default; devices later | 3 |
| Q-020 | Is the restaurant module wanted? What are the subsidy rules? Should it integrate with finance? | Optional, isolated, no finance integration | 9 |
| Q-021 | AI assistant: local or cloud provider, budget, and data-authorization policy | Disabled. Local provider preferred. | 10 |
| Q-022 | App distribution channel (private App Store / Managed Google Play), minimum supported app version, company or personal devices (MDM) | Decide before the first release | 11 |
| Q-023 | Certificate pinning and jailbreak/root detection? | Evaluate in Phase 11 | 11 |
| Q-024 | Budget for an independent penetration test before production? | Recommended | 11 |
| Q-025 | Can one contract produce several projects? | **Answered by the owner (2026-12-27, D-138): no.** One project per contract. A project may also have no contract | 4 |
| Q-026 | Hijri dates needed? In Arabic customer documents, show the ISO currency code or a local symbol (ج.م)? | Gregorian only; ISO code | 4 |
| Q-027 | Tablet support priority? Should charts mirror in RTL? | **Accepted:** phone first, layouts that still work on tablets; charts are not mirrored in RTL | 1 · **default accepted 2026-12-14** |
| Q-028 | Is an external crash-reporting or monitoring service acceptable, or self-hosted only? | Self-hosted only | 11 |
| Q-029 | Confirm application-level encryption of bank-account and national-ID fields | Yes (SECURITY). Built with this default (D-100, D-101). | 3 |
| Q-030 | Secret manager for each deployment target (cloud and on-prem) | Environment variables plus the platform's secret store | 11 |
| Q-031 | Accounting policies: unrealized FX revaluation, rounding mode | Monthly revaluation; ROUND_HALF_UP | 7 |
| Q-032 | Does EMS use Microsoft 365 / Outlook or Google Workspace? Which accounting software and BI tools are in use today, to integrate or replace? | Ask before Phase 2 (email and calendar adapters) | 2 |
| Q-033 | Who provides the SMTP sender and domain (SPF/DKIM) for system email? | EMS IT | 2 |
| Q-034 | Payslips: in the app only, or also emailed as PDF? (Emailing restricted data is a risk.) | In the app only | 7 |

## 7. Risk Register

| Id | Risk | Impact | Mitigation |
|---|---|---|---|
| R-001 | **Scope size.** About 38 modules could lead to shallow implementation. | High | Strict phase gates and acceptance criteria (ROADMAP). Feature flags hide unfinished modules. A module "definition of done" (requirements §35). |
| R-002 | **Regulatory correctness** of payroll, tax, and e-invoicing | High | Effective-dated, specialist-validated rules (Q-004, Q-005). No compliance claims. Adapters off by default. |
| R-003 | **Mobile-only administration** of complex configuration: workflow designer, permission grid, Gantt, reconciliation, wide reports | Medium | Simplified mobile versions (SCREEN_INVENTORY §6). Client-agnostic APIs. Web priority reviewed at the Phase 4 gate, and again at the Phase 6 gate (Q-017). |
| R-004 | Offline sync conflicts or data loss | High | Narrow offline scope, idempotency keys, `version` conflict detection, conflict UI, sync tests |
| R-005 | Sensitive HR and payroll data exposed on devices | High | No offline caching of restricted data, MFA and step-up, field masking, screenshot protection for payslips, generic push text |
| R-006 | Arabic RTL layout and PDF shaping defects | Medium | RTL tests in CI, RTL screenshots at every gate. **PDFs: mitigated in P4-06 (D-127).** WeasyPrint was verified on rendered Arabic pages and adopted; direction marks keep numbers, dates, and what users wrote in order, because WeasyPrint supports neither `unicode-bidi: isolate` nor `dir="auto"`. |
| R-007 | Android not verified until Android Studio is available (D-020) | Medium | Only cross-platform APIs, no platform forks without a test. Android verification is a release-candidate gate. |
| R-008 | Write contention on the audit hash chain | Low | One chain per organization. Monitored under performance tests. |
| R-009 | List and report performance on large datasets | Medium | Keyset pagination, indexes, async reports, performance tests at 10× A-004 |
| R-010 | Dependency churn (yearly Expo SDK and React Native upgrades) | Medium | Pinned versions, `npx expo install`, one SDK upgrade per phase gate with full tests |
| R-011 | The push relay leaks metadata | Low | Generic payloads (Q-018) |
| R-012 | Maintainability by a small team | Medium | The 150-line rules, the module boundaries, docs-as-code, tests per module |
| R-013 | The repository path contains a space (`ERP system`), which can break native builds | Medium | Rename the folder to `ems-erp` before the first Android or release build. The first iOS development build (P1-25) built and ran from this path. The backend is unaffected. Renaming only needs `uv sync` to recreate the virtual environment. |
| R-014 | Legacy data migration quality | Medium | Validated import tools for each module, dry-run reports (Q-013) |
| R-015 | Data leaking to an external AI provider | High | External providers disabled by default; admin authorization; restricted data never sent (D-031) |
| R-016 | Industrial integration becomes an attack path into OT networks | High | Read-only gateway that pushes into the ERP, no inbound path, no control commands (D-032) |
| R-017 | Environment not ready (Docker daemon stopped, missing tools) | Low | Resolved for the backend in P1-01 to P1-07: Docker runs, and `uv` and Python 3.14 are installed. The Android SDK is still missing (D-020). |
| R-018 | A misconfigured approval workflow blocks operations | Medium | Workflow validation on publish, versioning, escalation, an audited admin override (`approvals.workflows.manage`) |
| R-019 | The MinIO community edition is archived upstream, and its Docker Hub image was removed. The on-premises S3-compatible server is not yet chosen. | Medium | Development uses the Chainguard MinIO build, pinned by digest (D-044). The documents module was built (P2-06) and talks to storage only through the S3 API, so the server can still be chosen freely. Choose and record the staging and production server before the first deployment. It must support presigned URLs with a signed size and, ideally, bucket lifecycle rules. Candidates: a maintained MinIO build, SeaweedFS, Garage, or a cloud object store. |
