# Business Workflows

> **Status:** **Approved** (Phase 0 signed off 2026-12-14).
> **Scope:** The seven cross-module workflows in requirements §34, the core document lifecycles, and the guarantees every workflow must keep: authorization, valid state transitions, duplicate prevention, transactional consistency, and auditability.
> **Related:** [ARCHITECTURE.md](ARCHITECTURE.md) §6 and §10 · [ACCOUNTING_RULES.md](ACCOUNTING_RULES.md) (posting kinds) · [PERMISSIONS.md](PERMISSIONS.md) · [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md)

---

## 1. Conventions Used Below

| Concept | Meaning |
|---|---|
| **Transition** | A state-machine action `POST /…/{id}/actions/{action}` ([API_CONVENTIONS.md](API_CONVENTIONS.md) §2), declared in the owning module's service. Invalid transitions return `409 invalid_state_transition`. |
| **Approval** | Runs through the shared approval engine (ARCHITECTURE §10). The owning module's `approvable_handlers` apply the effect when the final approval lands, in the same transaction. |
| **Tx** | One database transaction: the business change, its audit event, and its outbox event commit together or not at all |
| **Idem** | The duplicate guard: an `Idempotency-Key`, a unique business key, or the posting key `(source_type, source_id, posting_kind)` |
| **Posting** | A call to `finance.interface.post(...)` with a posting kind from ACCOUNTING_RULES §5. **Idempotent and immutable.** |
| **Event** | An outbox event, e.g. `procurement.goods_received`, consumed asynchronously by registered handlers (notifications, search, assets, …) |
| **Audit** | An audit action code written in the same transaction (SECURITY §13) |

Every workflow below ships with an **end-to-end API test** that walks the happy path plus at least these negative cases:

- an unauthorized actor
- an invalid transition
- a duplicate submission (idempotency)
- an organization-isolation breach attempt
- the separation-of-duties rule for that workflow

## 2. Workflow A: Sales to Project

```mermaid
flowchart LR
  L[Lead] --> O[Opportunity] --> Q[Quotation revision] --> QA{Internal approval}
  QA -->|approved| QS[Sent to customer] --> QC{Customer accepts}
  QC -->|accepted| CV[Convert: contract] --> CA{Contract approval}
  CA -->|approved| P[Project + analytic account] --> B[Project budget approved] --> M[Billing milestones]
  M --> INV[Customer invoice posted] --> PAY[Customer payment posted] --> FR[Financial reports]
```

| # | Step | Module | Who (permission) | State change | Tx / Idem | Posting / Event |
|---|---|---|---|---|---|---|
| A1 | Capture a lead; qualify it into an opportunity | crm | `crm.create` | Lead `new → … → qualified`. Opportunity created at stage *New Lead* | Tx. Unique on `(organization_id, lead_id)` for the conversion | **Built (P4-02, D-122).** Its customer, contact, and opportunity are made together; who is put in charge is told (`crm.opportunity.assigned`) |
| A2 | Build the quotation: BOQ, costs, margin | sales | `sales.create`, `sales.update`, `sales.quotations.cost_view` for costs | Revision `draft` | Tx | **Built (P4-05, D-126).** Lines in sections, each rounded to the currency; the totals counted again at every change. Whoever is put in charge is told (`sales.quotation.assigned`) |
| A3 | Submit for internal approval | sales → approvals | `sales.update` | `draft → in_review` (a returned revision goes back into its own approval) | Tx. One active workflow instance per record | **Built (P4-05).** Needs lines with their costs, and a validity that hasn't passed. The workflow may route by value, margin, and discount |
| A4 | Approve | approvals | Resolver routing (e.g. sales manager, then GM above a threshold). **SoD-07** | `approved`, `rejected`, or `returned`. **The revision is locked**, and later changes need a new revision. | Tx | **Built (P4-05).** Neither the sender nor the owner approves it. The engine tells the requester the outcome |
| A5 | Send; the customer accepts (internally, or in the portal in Phase 9) | sales | `sales.update` / `portals.customer.access` | `approved → sent → accepted` or `declined`; `sent → expired` after the validity | Tx. Idem key on the acceptance | **Built internally (P4-05).** The days sent and answered are the customer's. An answer given in time is written down after it expired. The opportunity is moved in the CRM |
| A6 | Convert to a contract | contracts | `contracts.create` | Contract `draft`, copying the accepted revision, or the awarded tender with the revision it handed in, once (no re-entry) | Tx. **Unique**: one contract per quotation and per tender | **Built (P4-09, D-130).** The value is before tax; the cost, tax, and payment terms are copied. Whoever is put in charge is told (`contracts.contract.assigned`) |
| A7 | Approve the contract, and sign it | contracts → approvals | `contracts.update` sends it; resolver routing approves (e.g. GM, finance manager for the financial terms). **SoD-07** | `draft → in_review → approved / rejected / returned`; `approved → active` when signed | Tx. One active workflow instance per record | **Built (P4-09).** Needs its days and milestones that come to its value. The workflow may route by value, margin, advance, and retention. Neither the sender nor the owner approves it |
| A8 | Create the project from the contract (**built, P5-01, D-135**: from an active contract; or without one, such as internal work, D-138) | projects | `projects.create` | Project `planning`. The finance interface creates its analytic account. | Tx. **Unique**: one project per contract (Q-025, D-138) | Event `projects.project.created` |
| A9 | Approve the project budget | projects → approvals | `projects.budgets.manage`, then the workflow's approvers (SoD-01) | Budget `draft → in_review → approved`; the one before it becomes `superseded` | Tx | **Built (P5-03, D-137).** No posting |
| A10 | Generate billing milestones from the contract terms | contracts | `contracts.update` | Milestones `planned` | Tx | **Milestones built (P4-09):** entered with the contract before its approval; the advance and the retention are percentages of the value, not milestones. **Beside them (P5-02):** the project's own milestones, which may each stand for one of the contract's payments; reaching one bills nothing until Phase 7 (D-136) |
| A11 | Invoice a milestone | finance | `finance.invoices.create` → `finance.invoices.post` | Invoice `draft → posted`. Milestone `invoiced`. | Tx. Gapless invoice number. Posting key. | Posting `customer_invoice` (retention split out). Event `finance.invoice_posted`. E-invoicing adapter only when `finance.e_invoicing` is on. |
| A12 | Record the customer payment and allocate it | finance | `finance.payments.prepare` → `finance.payments.authorize` (**SoD-03**) | Payment `posted`. Invoice `partially_paid` or `paid` | Tx. Idem key | Posting `customer_payment` |
| A13 | Reports | finance, reporting | `finance.reports.view` | — | Read-only | Project profitability shows revenue and cost by analytic account |

## 3. Workflow B: Procurement to Payment

```mermaid
flowchart LR
  MR[Material request from project] --> PR[Purchase requisition] --> BV{Budget check} --> AP{Approval}
  AP --> RFQ[Supplier RFQ] --> SQ[Supplier quotations] --> CMP[Comparison + selection] --> PO[Purchase order approved]
  PO --> GRN[Goods receipt] --> QI[Quality inspection] --> MV[Stock moves]
  MV --> SI[Supplier invoice + 3-way match] --> PST[AP posting] --> PA{Payment authorization} --> PM[Payment]
```

| # | Step | Module | Who | State change | Tx / Idem | Posting / Event |
|---|---|---|---|---|---|---|
| B1 | Project raises a material request | projects → procurement | `procurement.requests.create` (scope `proj`) | Purchase request `draft` with `source_type = project` | Tx | — |
| B2 | Budget verification | procurement → projects (`budget_provider`) | System | The request is flagged `within_budget`, `over_budget`, or `not_checked` when it is sent. Over budget routes to an extra approval step, if the workflow has one (as built, D-167). | Read inside Tx | — |
| B3 | Approve the requisition | approvals | Resolver: project manager, then the procurement manager above a threshold | `approved` | Tx | The engine's event of an approved instance, with the request's type (as built, D-167) |
| B4 | RFQ to suppliers; collect quotations | procurement | `procurement.rfqs.manage` | RFQ `draft → sent → closed`, or `sent → cancelled` with a reason. The buyer writes the quotations down (as built, D-168) | Tx | The system transmits nothing to suppliers yet (portal and email in Phase 9) |
| B5 | Compare and select | procurement | `procurement.quotations.compare` | The RFQ is `closed` with one quotation selected, by whom, and why. Another may be selected in its place (as built, D-168) | Tx. The version compared must still hold | Audit `procurement.supplier_selected` |
| B6 | Create the purchase order and approve it | procurement → approvals | `procurement.orders.create`, then the approver (**SoD-05**) | Purchase order `draft → in_review → approved → sent`; a change is a revision, approved anew (as built, D-169) | Tx. The purchase request is locked, so orders never exceed it | What is **committed** is recorded. This is *not* a GL posting (ACCOUNTING_RULES §6). The system transmits nothing to the supplier yet (Phase 9) |
| B7 | Goods receipt (partial deliveries allowed) | procurement + inventory | `procurement.receipts.create` | Receipt, never changed afterwards. Purchase order `partially_received` or `received` (as built, D-170: never more than is still to come) | Tx. Idem key per receipt. **Stock moves are written in the same Tx.** | Posting `goods_receipt` (Dr Inventory or project cost, Cr GRNI). Event `procurement.goods_received` (assets listens for capitalizable items). |
| B8 | Quality inspection | procurement | `procurement.inspections.record` | Accepted or rejected quantity. Rejections create a `purchase_return` in the same transaction, and other returns name their reason (as built, D-170). What goes back is expected again | Tx | Return reverses the stock moves and the posting through `goods_return` |
| B9 | Supplier invoice + three-way match | procurement → finance | `procurement.supplier_invoices.manage` | Invoice `matched`, or `exception`, which somebody with `procurement.match_exceptions.approve` and no part in it or its order accepts or rejects (**SoD-05**). An order that came and is billed in full is `billed`. Freight and customs are spread over what came (as built, D-171) | Tx. Idem key. **Unique** `(supplier_id, supplier_invoice_no)`. The order is locked, so its invoices count together | Posting `supplier_invoice` (Dr GRNI ± price variance, Dr input tax, Cr AP) |
| B10 | Payment approval and payment | finance → approvals | `finance.payments.prepare` → `finance.payments.authorize` (step-up, **SoD-03**, **SoD-09**) | Payment `authorized → posted` | Tx. Idem key | Posting `supplier_payment` (Dr AP, Cr Bank) |

## 4. Workflow C: Inventory to Project

| # | Step | Module | Who | State change | Tx / Idem | Posting / Event |
|---|---|---|---|---|---|---|
| C1 | Reserve stock for a project | inventory | `inventory.reservations.manage` (scope `proj`) | Reservation `active`. Available stock drops. | Tx. Quant row locked `FOR UPDATE`. Idem key. | — |
| C2 | Issue the material (scan barcodes on mobile) | inventory | `inventory.moves.create` | Reservation `consumed`. Move `done`. Serials become `issued`. | Tx. `CHECK quantity >= 0`. Idem key per issue line. | Posting `material_issue` (Dr project cost via the analytic account, Cr Inventory) |
| C3 | Project cost allocation | projects (reads finance) | — | The project's actual material cost updates through its analytic account | — | Event `inventory.material_issued` |
| C4 | Return unused material | inventory | `inventory.moves.create` | Return move | Tx. Idem key | Posting `material_return` (the reverse of C2) |

Negative stock is rejected with `insufficient_stock` unless an audited exception is approved through `inventory.negative_stock.approve`, which requires the `inventory.negative_stock_exceptions` flag. **As built (P6-03, D-163):** the exception is asked for by somebody else than its approver, and only issues use it. C1 and C2 are built in the API; a project is named as the source of a reservation from P6-15 on.

## 5. Workflow D: Employee to Payroll

```mermaid
flowchart LR
  ON[Onboarding: member + employee profile + contract] --> AT[Attendance] --> TS[Timesheets] --> LV[Leave] --> OT[Overtime approved]
  OT --> PC[Payroll calculation] --> RV[Review] --> APR[Approval] --> PS[Payslips] --> JE[Payroll posting] --> PAYM[Payment authorization + payment]
```

| # | Step | Module | Who | State change | Tx / Idem | Posting / Event |
|---|---|---|---|---|---|---|
| D1 | Onboard (HR; those who work here already can come from a file, D-112): create the employee record with placement and direct manager, the restricted personal details, and the contract (from a candidate in Phase 9, with no re-entry) | employees | `employees.create`, `employees.contracts.manage`; `employees.personal_details.manage` for the details | Employee `active`, with a contract in force from its first day | Tx. Unique `employee_code`. Contracts never overlap. Idem key. | Event `employees.employee.onboarded` (asset custody, accounts, …) |
| D2 | Attendance, leave, overtime, and timesheets are approved over the period | attendance, leave, timesheets | Employee self-service plus the manager through workflows. HR can also enter attendance and leave for somebody else (`attendance.records.manage`, `leave.requests.manage`) | Records `approved`. Approved leave comes off the balance, and attendance no longer expects the employee (D-107). Payroll reads approved timesheets only (D-109) | Tx per record | — |
| D3 | Open the period and calculate | payroll | `payroll.runs.prepare` | Run `draft → calculated`. Inputs are **snapshotted**. | Tx. Unique run per `(organization, period, run_type)` | Uses only the **validated, effective-dated** rule versions (requirements §10, Q-004) |
| D4 | Review | payroll | `payroll.runs.review` (**SoD-04**) | `reviewed`, or `returned` back to the preparer | Tx | — |
| D5 | Approve | payroll → approvals | `payroll.runs.approve` (step-up, **SoD-04**) | `approved`. Payslips become **immutable**. | Tx | Employees notified that payslips are available (generic text only) |
| D6 | Post | payroll → finance | System on approval, or `finance.journal_entries.post` | `posted` | Tx. Posting key per run | Posting `payroll` (Dr salary expense by cost center and project, Cr net pay payable, tax payable, social-insurance payable, loan receivable) |
| D7 | Authorize payment and pay | finance | `payroll.payments.authorize` (step-up, **SoD-04**) | `payment_authorized → paid` | Tx. Idem key | Posting `payroll_payment` (Dr net pay payable, Cr Bank) |

## 6. Workflow E: Maintenance

| # | Step | Module | Who | State change | Tx / Idem | Posting / Event |
|---|---|---|---|---|---|---|
| E1 | Customer raises a ticket (staff, or the portal in Phase 9) | maintenance | `maintenance.tickets.create` / `portals.customer.access` | Ticket `open`. SLA clock starts. | Tx. Idem key | Event `maintenance.ticket_opened` |
| E2 | Assign a technician | maintenance | `maintenance.tickets.assign` | `assigned`. Work order created. | Tx | Technician notified |
| E3 | Site visit (offline-capable) | maintenance (mobile) | `maintenance.work_orders.execute` (scope `own`) | `in_progress`. Checklist, photos, and labor hours recorded. | Offline queue: idem key plus `version`; a conflict gets `409` | — |
| E4 | Spare-parts request | maintenance → inventory / procurement | `maintenance.work_orders.execute` | `waiting_for_parts`. Reservation (Workflow C) or purchase request (Workflow B) with `source_type = work_order` | Tx | — |
| E5 | Complete the work | maintenance | Technician | `resolved`. Parts issued. | Tx | Posting `material_issue` to the work order's analytic account |
| E6 | Customer verification and signature | maintenance | Technician (signature captured) / portal | `customer_verification → closed` | Tx | Service report PDF (bilingual) stored in documents |
| E7 | Invoice, if billable (outside warranty or a service contract) | finance | `finance.invoices.create` | Invoice `posted` | Tx. Posting key | Posting `customer_invoice` |

Ticket lifecycle (requirements §17): `open → assigned → in_progress → waiting_for_parts → resolved → customer_verification → closed`.

`waiting_for_parts` returns to `in_progress` when the parts arrive. `customer_verification` may return to `in_progress` if the customer rejects the work.

## 7. Workflow F: Employee Expense

| # | Step | Module | Who | State change | Tx / Idem | Posting / Event |
|---|---|---|---|---|---|---|
| F1 | Employee submits an expense claim with receipts (photo upload) | finance (expense claims) | Self-service | `draft → submitted` | Tx. Idem key. Receipts stored as `document_links` with role `receipt` | — |
| F2 | Manager approval | approvals | `direct_manager` resolver (**SoD-01**) | `in_review → manager_approved` | Tx | — |
| F3 | Finance review | approvals / finance | `finance.expenses.review` | `approved`, or `returned` | Tx | Posting `expense_claim` (Dr expense by cost center or project, Dr input tax if eligible, Cr employee payable) |
| F4 | Reimburse | finance | `finance.payments.prepare` → `finance.payments.authorize` | `reimbursed` | Tx. Idem key | Posting `expense_reimbursement` (Dr employee payable, Cr Bank or petty cash) |

## 8. Workflow G: Project Variation

| # | Step | Module | Who | State change | Tx / Idem | Posting / Event |
|---|---|---|---|---|---|---|
| G1 | Raise a variation request | contracts | `contracts.variations.manage` (scope `proj`; the contract's owner until Phase 5) | Variation `draft`, on an active contract | Tx | **Built (P4-09, D-130).** It changes the value (a negative amount reduces it), the end, or both |
| G2 | Technical review and cost estimate | contracts, projects | Project manager, engineers | The cost estimate is written on the draft | Tx | **Built (P4-09).** The estimate needs `contracts.financials.view` |
| G3 | Internal approval | approvals | Resolver (PM → GM above a threshold). **SoD-07** | `draft → in_review → approved / rejected / returned` | Tx | **Built (P4-09).** Needs the estimate, and a reduction no larger than the value. The workflow may route by the size of the change, the change, the days, and the margin |
| G4 | Customer approval (signed document or portal) | contracts | `contracts.amendments.manage` / portal (Phase 9) | `approved → accepted` or `declined` | Tx. Idem key | **Built internally (P4-09).** The day answered is the customer's |
| G5 | Contract amendment | contracts | System on G4 | Amendment written, never changed. Contract value and end updated. | Same Tx as G4 | **Built (P4-09).** Event `contracts.contract.amended` |
| G6 | Budget adjustment | projects | Handler for `contracts.contract_amended` | Budget revision `approved` (automatic or through workflow, configurable) | Tx | — |
| G7 | Billing milestones updated | contracts | System | Milestones revised: more value adds a milestone; less reduces them from the last one back. Already-invoiced milestones never change (from Phase 7). | Same Tx as G4 | **Built (P4-09).** No posting until invoicing (Workflow A11) |

## 9. Core Document Lifecycles

| Document | Lifecycle |
|---|---|
| Generic approvable request | `draft → submitted → in_review → approved / rejected / returned / cancelled` (ARCHITECTURE §10) |
| CRM opportunity | Configurable stages. Default: New Lead → Contacted → Qualified → Technical Evaluation → Quotation → Negotiation → **Won / Lost** (requirements §11). Lost requires a reason. |
| Quotation revision | `draft → submitted → in_review → approved → sent → accepted / declined / expired`. A new revision supersedes the old one, which is kept read-only. |
| Tender (RFQ, RFP, public or private tender) | `open → submitted → awarded / lost`; `open → declined` (no bid, with a reason); `open` or `submitted → cancelled` (by the issuer). It is handed in by its submission deadline, with the offers it asks for: a technical document and a quotation whose current revision was approved. Its deadlines are reminded of while it is pending. An award may become a contract (A6) (D-129, D-130). |
| Contract | `draft → in_review → approved / rejected / returned`; `returned → in_review`; `in_review` or `returned → draft` (withdrawn); `approved → active` (signed) `→ completed`, from which the warranty runs; `approved` or `active → terminated`, with a reason. Its terms and milestones change only before approval; afterwards only accepted variations change it, each with its amendment. Guarantees are released when given back; their expiry and the warranty's end are reminded of (D-130). |
| Variation order | `draft → in_review → approved / rejected / returned`; `returned → in_review`; `in_review` or `returned → draft`; `approved → accepted` (amends the contract) or `declined` (D-130). |
| Project | `planning → active ⇄ on_hold → completed → closed`, plus `cancelled` |
| Project task | `todo → in_progress ⇄ blocked`; `in_progress → done → in_progress` (reopened); `todo`, `in_progress`, or `blocked → cancelled`. Blocked and cancelled need a reason. It starts in an active project after what it depends on, and is done after its subtasks (D-136). |
| Project budget | `draft → in_review → approved / rejected / returned`; `returned → in_review`; `in_review` or `returned → draft` (withdrawn); `approved → superseded` once the next revision is approved (D-137). |
| Purchase order | `draft → in_review → approved → sent → partially_received → received → billed → closed`, plus `returned`, `rejected`, and `cancelled` (only before any receipt). `revise` makes an approved, sent, or rejected one a draft again. `billed` is one that came and was billed in full, and a cancelled invoice makes it `received` again (D-169 to D-171). `closed` ends an order whose rest won't come. An order with an invoice is neither revised nor cancelled |
| Supplier's invoice | `matched`, or `exception → matched` (compared again), `approved`, or `rejected`; any of them `→ cancelled`, with a reason. There is no draft (D-171) |
| Journal entry | `draft → posted → reversed`. A reversal creates a new linked entry. |
| Payroll run | `draft → calculated → reviewed → approved → payment_authorized → paid → posted`. Any step may return to `draft` before approval. |
| Leave request | `in_review → approved / rejected / returned / cancelled`; a returned one is sent again. Leave that HR enters is `approved` at once. Approved leave becomes `cancelled` when the employee takes it back before it begins, or HR later on. The ledger gives the days back (D-107). |
| Timesheet | `draft → in_review → approved / returned / rejected`. One for each week, so it is never a dead end: a returned or rejected one is corrected and sent again, and a withdrawn one is a `draft` again. An approved one becomes a `draft` only when somebody else opens it again, with a reason (D-109). |
| Service order (what an employee asked a department for) | `open → in_progress → done / declined`, after the request is approved. It can be closed without being started, and a colleague can take it over. Whoever asked never does it themselves (D-111). |
| Announcement | `draft → published → withdrawn`. Past its last day a published one is no longer shown. Only a draft is deleted (D-111). |
| Service ticket | §6 |
| Document (DMS) | `draft → pending_approval → approved → archived`. A new version re-enters approval if its folder requires it. |

## 10. Workflow Acceptance Checklist

For each workflow A–G, the following must hold before its phase can exit:

1. The happy path passes end to end through the API, with real PostgreSQL.
2. Every step rejects an unauthorized actor and a request from another organization.
3. Every invalid transition returns `409 invalid_state_transition`.
4. Repeating each create, post, or payment step with the same idempotency key creates no duplicates.
5. The ledger and stock invariants hold after the workflow: the trial balance balances and quants equal the sum of moves.
6. The audit trail can rebuild who did what, and when, for every step.
7. The SoD rules named in the step tables are tested.
