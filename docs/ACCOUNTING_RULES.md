# Accounting Rules

> **Status:** **Approved as the engineering baseline** (Phase 0 signed off 2026-12-14). **EMS's accountant must still review this** before Phase 7 (see the Q-list in [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md)).
> **Principle:** This is a real double-entry subsystem, not dashboards (requirements §16). We make **no statutory or regulatory compliance claims** until the rules have been validated by qualified specialists (requirements §10, §16).
> **Related:** [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) §14 · [BUSINESS_WORKFLOWS.md](BUSINESS_WORKFLOWS.md) · [PERMISSIONS.md](PERMISSIONS.md) §8 (separation of duties)

---

## 1. Invariants (enforced in code and in the database)

| # | Invariant | Enforcement |
|---|---|---|
| I-1 | Every posted entry is **balanced**: Σ debit = Σ credit, in the base currency | `PostingService` check, plus a trigger at the moment of posting, which also needs at least two lines |
| I-2 | Each line has exactly one side: debit or credit, never negative | `ck_journal_lines_one_side`. A tiny amount may convert to zero in the base currency; `amount_currency` is never zero, and its sign says the side. |
| I-3 | Amounts are `Decimal` / `numeric(19,4)`. **No floats anywhere**, from the mobile app (decimal strings, D-004) through to the database. | Types, lint rule, tests |
| I-4 | **Posted entries are immutable.** Corrections are made only through a linked reversal entry. | Triggers on the entries and their lines: update, delete, and truncate |
| I-5 | No posting into a `locked` or `closed` period | `PostingService` reads the period `FOR SHARE`, so locking it waits; the trigger checks it again |
| I-6 | **Posting is idempotent**: one posted entry per `(organization_id, source_type, source_id, posting_kind)` | A lock on the posting key, plus a unique partial index over `posted` entries. A reversed one makes room for its correction. |
| I-7 | A source document and its posting commit **atomically** | One transaction (ARCHITECTURE §6.5) |
| I-8 | Only postable (leaf) accounts receive lines. Each account's currency restriction is respected. | `PostingService` validation |
| I-9 | Every posting carries its dimensions: cost center, analytic account, finance partner where applicable | Required by each posting kind (§5) |
| I-10 | Journal and invoice numbers are **gapless** per organization and journal | Gapless document types, numbered by `settings.interface.allocate_number` in the posting transaction (DATABASE_SCHEMA §7, D-088) |

## 2. Chart of Accounts

The chart of accounts is **configurable per organization**.

- Accounts form a tree. Only leaf accounts are postable.
- Each account has a type (asset, liability, equity, income, or expense) and a subtype.
- The owner's accountant supplies the actual account codes, or approves a proposed template, during Phase 2 (Q-list).

### Required control accounts

Posting providers look accounts up by **role**, never by a hardcoded code. An organization maps an account to each role its postings use. A posting that names a role without an account fails with `finance.account_role_unmapped`, which lists what is missing (D-095).

| Role key | Purpose |
|---|---|
| `receivable` | Customer receivables (AR) |
| `retention_receivable` | Retention held by customers |
| `customer_advances` | Advance payments received |
| `payable` | Supplier payables (AP) |
| `grni` | Goods received not invoiced |
| `inventory` | Inventory asset (it may vary by product category) |
| `project_cost` / `wip` | Project costs or work in progress (Q-list: recognition method) |
| `revenue_projects`, `revenue_services`, `revenue_products` | Revenue streams |
| `input_tax`, `output_tax` | Tax recoverable and payable (rates configured per §8) |
| `salary_expense`, `net_pay_payable`, `payroll_tax_payable`, `social_insurance_payable`, `employee_loans` | Payroll |
| `employee_payable` | Expense reimbursements owed to employees |
| `bank`, `cash`, `petty_cash` | Liquidity (one account per bank account) |
| `fx_gain`, `fx_loss`, `rounding` | Currency differences and rounding |
| `price_variance` | Differences between purchase price and invoice price |
| `inventory_adjustment` | Stock count gains and losses |
| `depreciation_expense`, `accumulated_depreciation`, `fixed_assets` | Fixed assets (Phase 7) |
| `opening_balance_equity` | Opening balance import |

## 3. The Posting Interface

```python
# backend/app/modules/finance/interface.py (as built, D-095)
async def post(
    session: AsyncSession,
    organization_id: UUID,
    source: SourceRef,             # SourceRef("procurement.goods_receipt", receipt.id)
    kind: PostingKind,             # declared on registry.postings, under its name in §5
    *,
    entry_date: date,
    lines: Sequence[PostingLine],  # debit(...) and credit(...): a role or an account id, a Decimal
                                   # amount, its currency, and the dimensions
    description: str,
    prepared_by: UUID | None,      # None: the system
) -> EntryRef: ...                 # id, number, entry_date

async def reverse(
    session, organization_id, source, kind, *, reason, reversed_by, on=None
) -> EntryRef | None: ...          # None when nothing of the source is posted
```

The interface does the following, in order. Any failure raises a typed error and rolls back the caller's transaction. It never commits (I-7).

1. If the document already has a posted entry of this kind, that entry is returned unchanged (**idempotent replay**). Two transactions asking at once take turns.
2. The default journal of the kind's type is found (`finance.journal_missing`), and account roles are resolved to accounts (`finance.account_role_unmapped`).
3. The kind's required dimensions are checked: at least one line names each (`finance.dimension_missing`).
4. The accounting period of `entry_date` must exist (`finance.no_period`) and be open (`period_locked`). It can't be locked until the transaction ends.
5. Each line is checked: its account is active, postable, and takes the currency; its currency is active, and its amount has no more decimals than that currency; its dimensions exist and are active.
6. Each line is converted to the base currency at the rate of `entry_date` (§7, `finance.exchange_rate_missing`), and rounded (§9).
7. Balance is checked: `finance.unbalanced_entry` if it fails.
8. A gapless number is taken from the journal's series, and the entry becomes `posted`.
9. The audit event `finance.journal_entry.posted` and the outbox event of the same name are written.

Manual journal entries use the same service. They follow `draft → posted`, and **SoD-02** applies above the dual-control amount, or to every entry while the organization has set none. Only whoever prepared a draft changes it.

## 4. Reversals and Corrections

- `reverse(entry_id, reason, reversal_date)` creates a new entry with the debits and credits swapped. It sets `reversal_of_id`, and moves the original to `reversed`, which is the only update allowed on a posted entry.
- The reversal uses the original's rates, so the two add up to nothing whatever the rates are by then.
- The reversal date must fall in an open period, and never before the original's. Without one, it is the original's date while that period is open, and today's otherwise.
- Reversal is idempotent per original entry. A reversal isn't reversed itself: the entry is posted again.
- An entry that another module posted is reversed through that module, so its document knows.
- Source documents are corrected by **reversing and re-posting**, never by editing: credit notes, purchase returns, payroll correction runs.

## 5. Posting Kinds Catalogue

These names are canonical and are referenced by [BUSINESS_WORKFLOWS.md](BUSINESS_WORKFLOWS.md). The debit and credit columns use account **roles** (§2).

| Posting kind | Source | Debit | Credit | Dimensions | Phase |
|---|---|---|---|---|---|
| `customer_invoice` | finance (milestone, service, product invoice) | `receivable` (net of retention); `retention_receivable` | `revenue_*`; `output_tax` | partner, analytic (project, contract, work order) | 7 |
| `customer_advance` | finance (advance payment received) | `bank` | `customer_advances` | partner, analytic | 7 |
| `advance_application` | finance (advance applied to an invoice) | `customer_advances` | `receivable` | partner, analytic | 7 |
| `customer_payment` | finance | `bank` / `cash` | `receivable` | partner | 7 |
| `credit_note` | finance | `revenue_*`; `output_tax` | `receivable` | partner, analytic | 7 |
| `goods_receipt` | procurement (receipt) | `inventory`, or `project_cost` for direct-to-project items | `grni` | analytic when direct-to-project | 6 / 7 |
| `goods_return` | procurement (purchase return) | `grni` | `inventory` / `project_cost` | as on receipt | 6 / 7 |
| `supplier_invoice` | procurement → finance | `grni`; `price_variance` (±); `input_tax`; landed-cost allocations | `payable` | partner, analytic | 7 |
| `supplier_payment` | finance | `payable` | `bank` / `cash` | partner | 7 |
| `material_issue` | inventory (issue to a project or work order) | `project_cost` / maintenance cost | `inventory` | analytic (project or work order) | 6 / 7 |
| `material_return` | inventory | `inventory` | `project_cost` / maintenance cost | analytic | 6 / 7 |
| `stock_adjustment` | inventory (count, damage) | `inventory_adjustment` or `inventory` | `inventory` or `inventory_adjustment` | cost center | 6 / 7 |
| `payroll` | payroll (approved run) | `salary_expense` (allocated by cost center or project from timesheets) | `net_pay_payable`, `payroll_tax_payable`, `social_insurance_payable`, `employee_loans` | cost center, analytic, partner (employee) | 7 |
| `payroll_payment` | payroll / finance | `net_pay_payable` | `bank` | — | 7 |
| `expense_claim` | finance (expense claims) | expense accounts by category; `input_tax` if eligible | `employee_payable` | cost center or analytic, partner (employee) | 7 |
| `expense_reimbursement` | finance | `employee_payable` | `bank` / `petty_cash` | partner (employee) | 7 |
| `depreciation` | finance (fixed assets) | `depreciation_expense` | `accumulated_depreciation` | cost center | 7 |
| `asset_disposal` | assets → finance | `accumulated_depreciation`; `bank`; loss | `fixed_assets`; gain | cost center | 8 |
| `fx_revaluation` | finance (period end) | `fx_loss` or the revalued account | the revalued account or `fx_gain` | partner | 7 |
| `restaurant_subsidy` | restaurant (only if `restaurant.finance_integration` is on) | staff welfare expense | `employee_payable` / payable to the restaurant | cost center | 9 |
| `opening_balance` | finance (import) | various | various, with `opening_balance_equity` as the balancing line | — | 7 |
| `manual` | finance (journal entry screen) | user-defined | user-defined | as entered | 2 / 7 |
| `reversal` | finance (§4), for any posted entry | what the original credited | what the original debited | as on the original | 2 / 7 |

Adding a posting kind requires a new entry here, the same name on `registry.postings`, and financial integrity tests.

## 6. Commitments vs Actuals (No Double Counting)

Requirements §13 asks for "budget, committed and actual" without counting anything twice.

| Measure | Source | GL impact |
|---|---|---|
| **Budget** | `project_budget_lines` (approved revisions) | None |
| **Committed** | Approved purchase-order lines **not yet received**, plus open reservations at cost. Tracked in procurement and projects. | **None.** Commitments are never posted. |
| **Actual** | Posted entries on the project's analytic account: receipts direct to the project, material issues, payroll allocation, expenses, subcontractor invoices | Posted |

When a purchase-order line is received, its committed amount drops by exactly the received value, and the actual cost rises by the same amount. Tests assert that `budget − committed − actual` reconciles to the remaining budget at every step of Workflow B.

**As built (P6-09, D-169):** an order commits to the total of its last approved revision, with its delivery and before tax, in its own currency, until it is cancelled. **With receipts (P6-10, D-170)** it falls by exactly the price of what came, and rises again by what goes back. The delivery stays committed until all of the order came, and an order that is received, billed, or closed commits to nothing.

**Projects, as built (P5-03, D-137):** a project's remaining budget is `budget − committed − received − actual`. *Received* is what came for the project and isn't posted yet. It is there because postings from purchases come with Phase 7; without it, a delivery would leave *committed* before it reaches *actual*. **When Phase 7 posts a receipt or a supplier's invoice to a project, it takes that amount out of *received* in the same transaction.** *Actual* counts expenses and work in progress on the project's analytic account.

## 7. Multi-Currency

- **Base currency:** each organization has one (default **EGP**). Transactions may be in any active currency (EGP, SAR, OMR, USD, EUR, plus configured ones).
- **What each line stores:** the transaction currency amount (`amount_currency`) and the base-currency debit or credit, converted at the `exchange_rates` rate for the entry date.
- **Missing rates:** if no rate exists for the date, posting fails with `finance.exchange_rate_missing`. The system **never** substitutes a guessed rate.
- **Realized FX differences:** when a payment settles an invoice at a different rate, the difference is posted to `fx_gain` / `fx_loss`.
- **Unrealized FX revaluation:** at period end, open foreign-currency receivables, payables, and bank balances are revalued through `fx_revaluation`, which the next period reverses. Whether to apply this policy is an accountant decision (Q-list).
- **Rate precision:** exchange rates are stored as `numeric(18,8)`.

## 8. Taxes and E-Invoicing

- Tax codes are **configured, effective-dated records** (`tax_codes`). **No tax rate is seeded or invented.** Rates are entered and approved by authorized finance users (`finance.tax_codes.manage`).
- Tax reports are built from posted tax lines only.
- **Egyptian e-invoicing** runs through a validated adapter behind `finance.e_invoicing`.
  - **No live transmission** happens until it has been configured, tested against the authority's test environment, and approved by an authorized person.
  - No certification claims are made.
  - Submission status is tracked per invoice, and failures never change a posted entry.

## 9. Rounding

- Calculations use Python `Decimal` with enough precision (a context of at least 28 digits).
- Amounts are rounded to the currency's minor units (`currencies.minor_units`) **at line level**, using **ROUND_HALF_UP**, unless the accountant specifies otherwise (Q-list).
- Any residual difference from multi-line allocation (payroll allocation, landed cost, FX) goes to the last line or to the `rounding` account, so that I-1 holds.
- **Converting an entry (D-095):** where the lines of one currency balance, the difference that rounding leaves goes to the last line of that currency that can take it and stay on its side. Where they don't balance on their own, as in an exchange between two currencies, the difference is real: it needs a line of its own (`fx_gain`, `fx_loss`, or `rounding`).
- The mobile app never computes posted amounts. It shows server values, sent as decimal strings.

## 10. Periods and Year-End

- A fiscal year is divided into accounting periods, usually 12 monthly periods, with the start month set per organization.
- Period states: `open → locked → closed`.
  - **Locked** blocks posting, but an authorized user (`finance.periods.lock`, step-up) can unlock it again. This is audited.
  - **Closed** is permanent, after the year-end close.
- **Year-end close:** income and expense balances are moved to retained earnings by a system entry (posting kind `manual`, source `year_end_close`). This is idempotent per fiscal year.

## 11. Opening Balances

- Imported as one or more `opening_balance` entries dated the day before the go-live period, with `opening_balance_equity` as the balancing line.
- Open receivables and payables are imported as individual open items, so aging works from day one.
- The opening period is locked once the accountant has reconciled the trial balance.

## 12. Methods Requiring Accountant Decisions (see the Q-list in PROJECT_CONTEXT)

| Topic | Proposed default (to be validated) |
|---|---|
| Project revenue recognition | **Billing-based.** Revenue is recognized when a milestone is invoiced. Percentage-of-completion is only added if the accountant requires it. |
| Inventory valuation | **Weighted average cost** per product and organization, chosen by the owner on 2026-12-24 (Q-002) and built in P6-02 (D-162). Where an approved exception let stock go below zero, what comes in next covers it, and the difference between the two costs is a variance outside the stock's value (P6-03, D-163); it has no posting here yet. All of it still needs the accountant's validation before Phase 7 posts it. FIFO is configurable later if required. |
| Goods returned to a supplier | They leave stock at the average cost, and the receipt keeps what they cost when they came (P6-10, D-170). How the difference is posted is **the accountant's decision**, before Phase 7 posts returns |
| Freight, customs, and other landed costs | They are spread over what a receipt brought, by value or quantity, and raise the average cost of what is still in stock. The share of what had left the stock, or never was in it, is a variance outside the stock's value (P6-11, D-171). How it is posted is **the accountant's decision**, before Phase 7 posts suppliers' invoices |
| Depreciation | Straight-line per asset category, with a configurable useful life |
| Retention | A separate `retention_receivable` account, released by a later invoice or adjustment |
| Unrealized FX revaluation | Monthly, with automatic reversal |
| Dual-control threshold for manual journals (SoD-02) | A configurable amount per organization |

## 13. Financial Reports (sources)

Every report is computed **from posted ledger lines only**, filtered by permission and dimensions, and reproducible for any past date:

- trial balance
- balance sheet
- income statement
- cash flow statement (indirect method, using account-role mapping)
- general ledger
- account statements
- receivables and payables aging (from open items)
- budget vs actual
- department, project, and revenue/expense profitability analysis
- tax reports

KPI formulas used on dashboards are documented next to their widget definitions and link back to these reports for drill-down (requirements §8).

## 14. Required Financial Integrity Tests

These follow Rule §24 and requirements §35:

- An unbalanced entry is rejected. Every posting kind produces balanced entries across rounding edge cases.
- Posting the same source twice gives one entry, including under concurrent requests (a parallel test).
- A posted entry cannot be updated or deleted, at both the API and the database level.
- A posting into a locked or closed period is rejected, and a reversal crossing into a locked period lands in the current open period.
- FX conversion and realized gain or loss are correct for the sample scenarios supplied by the accountant.
- The trial balance always sums to zero after each workflow A–G test.
- The commitment and actual reconciliation (§6) holds at every step.
