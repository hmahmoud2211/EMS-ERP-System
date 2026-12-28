# Changelog

All notable changes to this project are recorded here. Dates are in ISO format. Newest entries come first.

## 2026-12-28: the planning screens

The fifth item of Phase 5 (P5-05, D-140), in the app only. The `projects` module is off by default until Phase 5 is signed off.

- **A project's plan:** its tasks in a list and on a board by status, a timeline, and the milestones beside the contract's payments.
- **A task** with its people, days, hours, subtasks, and what it waits for. Whoever it is given to starts it, says what is in its way, and records it as done.
- **My tasks,** over every project.
- **The parts of the work** as an outline.
- A notification about a task opens it.

## 2026-12-28: the project screens

The fourth item of Phase 5 (P5-04, D-139). The `projects` module is off by default until Phase 5 is signed off.

- **Projects in the app:** the list with its views and search, and a project with its progress, details, members, and documents.
- **Starting one** from a signed contract, whose page offers it, or without a contract. A contract that already has a project opens it.
- **Moving it on:** started, on hold, resumed, completed, closed, or cancelled, with the day and the reason.
- **The types of projects** in the organization's settings.
- **A role over one project,** in the API and in the app.
- **The seed** has two synthetic projects.

## 2026-12-27: projects without a contract, and progress from tasks

The owner's answers to the open questions of Phase 5 (D-138), API only.

- **A project can start without a contract,** such as internal work, with or without a customer.
- **A contract has one project,** for good.
- **A project's progress is worked out** from the tasks that are done. It is no longer entered.
- Migration `60799572a8c6`, which removes the progress that was entered.

## 2026-12-27: the budget of a project

The third item of Phase 5 (P5-03, D-137), API only: the screens come with P5-12. The `projects` module is off by default until Phase 5 is signed off.

- **A budget by cost type,** approved through the organization's own workflow, and changed only by another revision, which says why.
- **Budget against spending:** what was ordered, what came, what the ledger posted, and what is left. Each amount is counted once.
- **Workflows can name the project's manager** as an approver.
- **For purchases,** the answer whether a project's budget covers an amount. They ask it from P6-15 on.
- **Permissions:** `projects.budgets.view` and `projects.budgets.manage`. Migration `37a6806f7c42`.

## 2026-12-27: the plan of a project

The second item of Phase 5 (P5-02, D-136), API only: the screens come with later items. The `projects` module is off by default until Phase 5 is signed off.

- **The work breakdown structure:** the parts of a project's work, in order, with their codes.
- **Tasks and subtasks** with days, planned hours, a priority, and the members they are given to, who are told and move their own tasks on.
- **Dependencies** between tasks, which never form a loop. A task starts once what it depends on is finished.
- **Milestones** of the project, which can stand for a payment of the contract. Reaching one bills nothing yet.
- **Project managers and project engineers** plan the tasks of their projects. Migration `fef38186b837`.

## 2026-12-27: projects, the first item of Phase 5

The first item of Phase 5 (P5-01, D-135), API only: the screens come with P5-04. The `projects` module is off by default until Phase 5 is signed off.

- **Projects** start once from a signed contract, with a type, a manager, a department, a plan, progress, members, and documents. They go from planning to closed, on hold, or cancelled. Migration `6c7c59af59f8`.
- **The `project` data scope works:** somebody reaches the projects they manage or are a member of. Every employee sees theirs.
- **The ledger** gets an analytic account for each project.
- **Notices:** whoever is made a project's manager, or added to one, is told.
- **The backlog of Phase 5** is in DEVELOPMENT_ROADMAP §7b.

## 2026-12-25: importing products and suppliers, and the stock and purchasing figures

The fourteenth item of Phase 6 (P6-14, D-174). The `inventory` and `procurement` modules are off by default until Phase 6 is signed off.

- **Products and suppliers from a file:** a CSV file is checked first, row by row, and imported whole or not at all. Suppliers come in unreviewed, and bank accounts are never in the file.
- **A quotation's line may name a product of the catalogue,** which fills in its description and unit. The price and the cost stay with whoever quotes. Migration `95a2ec6f84b2`.
- **Reorder points** in the app: how little of a product a warehouse may have before it is ordered again, and what has run low.
- **Home** shows how many products to order again, the orders on the way with what is committed, and the invoices that don't match.
- **The synthetic organization** has reorder points. Run `uv run python -m app.cli seed` again to add them.
- **Shared:** the app's four imports use one screen.

## 2026-12-25: the other procurement screens

The thirteenth item of Phase 6 (P6-13, D-173). The `procurement` module is off by default until Phase 6 is signed off.

- **Purchase orders** in the app: from a selected quotation or an approved request, through approval, to the supplier, with what came and what was billed.
- **Goods receipts:** what came is counted or scanned, with its lots and serial numbers, and put into bins.
- **Inspections and returns:** what is rejected goes back to the supplier and leaves the stock at once.
- **Suppliers' invoices:** entered as the paper says and compared with the order and what came. One that doesn't match says why, and is accepted or rejected by somebody who had no part in the purchase. Freight and customs are spread over the goods.
- **Match tolerances** are set in the app.
- **The synthetic organization** has a procurement manager, a purchasing officer, and purchases at every step. Run `uv run python -m app.cli seed` again to add them.

## 2026-12-24: the first procurement screens

The twelfth item of Phase 6 (P6-12, D-172). The `procurement` module is off by default until Phase 6 is signed off.

- **Suppliers** in the app: their people, terms, categories, prices, evaluations, documents, and bank accounts, with approving and refusing.
- **Purchase requests:** products of the catalogue or things described, sent for approval, and followed to the quotations that were asked for them.
- **Requests for quotation:** made from an approved request, with the suppliers asked, what each answered, and the quotations written down.
- **The comparison:** every quotation in the organization's currency, line by line. One is selected with why.
- **Units of measure** are read by every member, so that whoever may ask for a purchase without seeing the catalogue can say how much.
- **Shared:** a form's lines, contacts, bank details, and numbers that are kept back are shared parts now, used by the CRM, employees, and inventory too.

## 2026-12-24: suppliers' invoices

The eleventh item of Phase 6 (P6-11, D-171), in the API. Their screens come with P6-13.

- **Suppliers' invoices,** entered once: the same number of a supplier is refused, however it is spelled.
- **Compared with the order and with what came.** One that says the same may be paid. One that bills more, costs more, or has no order waits for somebody who had no part in it.
- **How far an invoice may differ** is the organization's to choose, and nothing until it does.
- **Freight, customs, and other charges** are spread over the goods they were paid for, by value or by quantity. The stock is worth that much more, and it can be undone.
- **Orders** say what was billed, and become `billed`. One with an invoice is neither changed nor cancelled.
- **New permissions:** `procurement.supplier_invoices.view`, `procurement.supplier_invoices.manage`, and `procurement.match_exceptions.approve`.
- **After pulling:** `uv run alembic upgrade head`.

## 2026-12-24: goods receipts

The tenth item of Phase 6 (P6-10, D-170), in the API. Their screens come with P6-13.

- **Goods receipts,** whole or in part, and never for more than is still to come. The stock comes in with the same transaction, at the order's price and that day's exchange rate.
- **Quality inspections:** how much is accepted and how much is rejected. What is rejected goes back to the supplier at once.
- **Returns to the supplier,** with a reason. The goods leave the stock, and the order expects them again.
- **Orders** say what came for them, become partly or fully received, and commit only to what is still to come. One whose rest won't come is closed. Orders are now also seen by whoever sees the warehouse they are delivered to.
- **In the app,** the stock lists know returns to suppliers, and serial numbers that were sent back.
- **New permissions:** `procurement.receipts.create` and `procurement.inspections.record`.
- **After pulling:** `uv run alembic upgrade head`.

## 2026-12-24: purchase orders

The ninth item of Phase 6 (P6-09, D-169), in the API. The `procurement` module is off by default until Phase 6 is signed off, and the orders' screens come with P6-13.

- **Purchase orders,** from a selected quotation or directly for an approved purchase request, and never for more than was approved.
- **Approved by somebody else** than who made or sent them, through a request type that the organization sets up, and only for a supplier on the approved list.
- **Changes after approval** are revisions: the earlier one is kept, and the new one is approved again. The expected day and the shipping change freely.
- **What is committed,** for each currency, by supplier, request, department, warehouse, or source.
- **An order holds its request:** neither the purchase request is cancelled nor another quotation selected while it stands.
- **New permission:** `procurement.orders.create`.
- **After pulling:** `uv run alembic upgrade head`.

## 2026-12-24: requests for quotation

The eighth item of Phase 6 (P6-08, D-168), in the API. The `procurement` module is off by default until Phase 6 is signed off, and its screens come with P6-12.

- **Requests for quotation** for the lines of an approved purchase request, with the suppliers asked, their answers, and the last day to answer. The system transmits nothing to suppliers: sending one says that they were asked.
- **Suppliers' quotations,** written down with their prices, delivery, currency, and terms. They are confidential.
- **The comparison,** side by side and in one currency, at the day's rates. It names the lowest only when it can tell.
- **One is selected,** with who chose it and why. A quotation written down in the meantime makes the comparison out of date.
- **New permissions:** `procurement.rfqs.manage` and `procurement.quotations.compare`.
- **After pulling:** `uv run alembic upgrade head`.

## 2026-12-24: purchase requests

The seventh item of Phase 6 (P6-07, D-167), in the API. The `procurement` module is off by default until Phase 6 is signed off, and its screens come with P6-12.

- **Purchase requests** for a department, a warehouse, or a record of another module, such as a project once Phase 5 registers it. Lines name products of the catalogue, or describe what isn't in it.
- **The budget** of the record is asked when a request is sent.
- **Approval** through the organization's own workflow, whose steps may depend on the expected total, the budget, and what the request is for. No thresholds come with the system.
- **New permission:** `procurement.requests.create`.
- **After pulling:** `uv run alembic upgrade head`.

## 2026-12-24: suppliers

The sixth item of Phase 6 (P6-06, D-166), in the API. The `procurement` module is off by default until Phase 6 is signed off, and its screens come with P6-12.

- **Suppliers** with their categories, contacts, payment terms, lead times, documents, and evaluations. Search finds them, and the ledger knows each as a partner.
- **The approved list:** a supplier is approved or refused, with who decided and why.
- **Prices** for the products of the catalogue, by currency and quantity, for a time.
- **Bank accounts** are paid to once somebody else than the requester approves them (SoD-09). Their details never change: other details are another account.
- **New permissions:** `procurement.view`, `procurement.suppliers.manage`, `procurement.suppliers.approve`, `procurement.prices.view`, and `procurement.bank_details.manage`.
- **After pulling:** `uv run alembic upgrade head`.

## 2026-12-24: stock in the app, and counts without a network

The fifth item of Phase 6 (P6-05, D-165). The `inventory` module is off by default until Phase 6 is signed off.

- **Stock** in the app: what is on hand by warehouse and bin, the ledger, and where a serial number has been. A product's page shows its stock too.
- **Receipts, issues, transfers, and returns,** with what goes out chosen from what is there, or scanned.
- **Reservations and adjustments.** Somebody else than the requester approves an adjustment.
- **Counts** go on without a network. What was counted is kept on the phone and sent later, and is compared with what the ledger held when it was seen.
- **Warehouses and their bins.**
- **Changed in the API:** a counted line may say when it was seen (`counted_at`), and a count's lines name the product's barcode and tracking.
- **The seed** has synthetic stock in two warehouses.

## 2026-12-24: the catalogue in the app

The fourth item of Phase 6 (P6-04, D-164). The `inventory` module is off by default until Phase 6 is signed off.

- **Products** in the app: the list by kind and category, a product's page with its specifications and documents, and its form.
- **The barcode scanner** finds a product with the camera, or by typing the barcode, and offers to add one that is missing. It is a quick action too.
- **The catalogue's lists:** categories, manufacturers, and units of measure.
- **The seed** has nine synthetic products.
- **After pulling:** `npm ci`, and make a development build again, for the camera. Expo Go has it already.

## 2026-12-24: reservations, counts, and adjustments

The third item of Phase 6 (P6-03, D-163), in the API. The `inventory` module is off by default until Phase 6 is signed off, and the stock screens come with P6-05.

- **Reservations** keep stock for something. Only an issue that names the reservation takes it.
- **Adjustments** put the ledger right after damage, a loss, or a find. Stock moves once somebody else than the requester approves (SoD-08).
- **Counts** of a warehouse, or of some of its bins, while it goes on working. What differs becomes an adjustment.
- **Damaged stock** goes into a bin of its own, from which nothing is issued or reserved.
- **The exception to negative stock,** off by default: one product in one bin, up to a quantity, asked for by one person and approved by another.
- **Reorder points** for a product in a warehouse, and the list of what to order now.
- **Changed:** what a warehouse has of a product also says how much is reserved, damaged, and available.

## 2026-12-24: warehouses and stock

The second item of Phase 6 (P6-02, D-162), in the API. The `inventory` module is off by default until Phase 6 is signed off, and the stock screens come with P6-05.

- **Warehouses** of a branch, with their bins. Neither goes out of use while something is in it.
- **Receipts, issues, transfers, and returns,** each recorded whole or not at all, numbered, and never changed afterwards. Stock never goes below zero, also when two people move it at the same moment.
- **What is on hand** in each bin, by lot and by serial number, and the ledger of every move, which is also the history of a serial number.
- **What stock costs** is the weighted average, as the owner chose (Q-002): one for each product in the whole organization. Only whoever may see costs sees them, or states one on a receipt.
- **Changed:** a product that has moved keeps its unit and its tracking.

## 2026-12-24: the product catalogue

The first item of Phase 6 (P6-01, D-161), in the API. The `inventory` module is off by default until Phase 6 is signed off, and its screens come with P6-04.

- **Products,** spare parts, consumables, and services: number, category, manufacturer, brand, model and part numbers, barcode, unit, how they are tracked, and typed specifications. A barcode, and a manufacturer's part number, are never given to two products.
- **What the scanner reads** is found by `GET /products/by-barcode`.
- **The lists an organization sets up:** units of measure, manufacturers, and a tree of product categories. Each organization starts with usual units and the equipment categories of the requirements.
- **Datasheets** from the library are linked to a product, and the search finds a product by anything written on it.

## 2026-12-24: Phase 6 starts beside Phase 5

The owner asked for Phase 6 (procurement and inventory) to be built while a teammate builds Phase 5 (D-160). DEVELOPMENT_ROADMAP §7a has its backlog, its acceptance criteria, and how the two phases share the repository.

## 2026-12-23: Claude's folder

`.claude/` holds everything Claude uses on this project, so every session starts the same (D-134): the working agreement, which CLAUDE.md loads; the slash commands `/resume`, `/next-item`, `/item-checks`, `/phase-gate`, and `/sign-off`; and the simulator walk-through kit for phase gates. Nothing in the product changed.

## 2026-12-23: Phase 4 signed off

The owner signed Phase 4 off and kept the four accepted advisories (D-133). The CRM, sales, tenders, and contracts are on by default, unless an organization switches them off.

## 2026-12-23: the Phase 4 gate

The gate of Phase 4 (P4-12, D-133): [the report](gates/PHASE_4_GATE.md) waits for the owner's sign-off. The CRM, sales, tenders, and contracts stay off by default until then.

- **Added: Workflow A as one test,** from a lead to a signed contract, over the API.
- **Added: a race test:** one quotation converted twice at the same moment becomes one contract, and the other request gets `409`.
- **Fixed: a record that isn't there says "Not found",** with the API's message and the reference, and without a Retry that can't bring it back. The API doesn't say whether it doesn't exist or is kept from the user, and neither does the app.
- **Fixed: two tests that had fallen behind the phase:** the role templates' grants now include tenders and contracts, and a search test no longer counts a tender as a record with no page.
- **Changed: the dependency audits accept four advisories by id,** each out of the app's reach and with no fix yet but a downgrade: one in Pillow, three in npm packages under Expo and react-native-svg. Any other high or critical advisory still fails. The app's audit is read by `scripts/ci/npm-audit-gate.mjs`, which has self-tests.

## 2026-12-23: importing customers, and quotations on Home

Customers and their contacts from a file, and the sales figures on Home (P4-11, D-132). The CRM and sales are off by default until Phase 4 is signed off.

- **Importing customers:** a CSV file with a row for each contact, where rows with the same `customer_ref` are one customer, whose details are on its first row. The file is checked as soon as it is added, with each problem's row and column, and nothing is imported while it has one. Whoever imports becomes the account manager. The screen is in the CRM's set-up.
- **Home** shows how many quotations wait for the customer's answer and what they come to, in each currency, for whoever sees quotations. The API counts the quotations by status (`GET /quotations/summary`).
- **One import for every module:** reading the file, its cells, its problems, and the check are now shared, in the API and the app; the employee import uses them. Its generic problems now have `imports.*` codes.

## 2026-12-23: contract screens

The contracts of P4-09 in the app, under Work (P4-10, D-131). The module is off by default until Phase 4 is signed off.

- **The list** shows each contract with its customer, value, and days: mine, being prepared, in review, approved or active, completed, and closed.
- **A contract's page** has its approval and what may be done next, its terms, its cost and margin for whoever may see them, its milestones (with a notice while they don't come to the value), its guarantees, its variations and amendments, and its documents.
- **A contract is made** from an accepted quotation's or a won tender's page ("Make a contract"), or from the list. One already made from it is opened instead.
- **Signing, completing, and terminating** each take a day, and terminating takes the reason why.
- **Milestones and guarantees** are added and changed on forms of their own; a guarantee given back is recorded as such.
- **A variation order** has a page of its own, with its approval. Raising it asks for a cost estimate only from whoever sees figures; the customer's answer is recorded on its own form, and accepting amends the contract.
- **The API** now says which approval a contract and a variation are in, and what the caller may do with a variation.

## 2026-12-21: contracts in the API

Contracts in the API (P4-09, D-130); their screens are next (P4-10). The module is off by default until Phase 4 is signed off.

- **A contract is converted once** from a quotation the customer accepted, or from a tender that was awarded. It copies the customer, the value before tax, the expected cost, the tax, and the payment terms, so nothing is typed twice.
- **Its terms:** start and end days, the advance and the retention as percentages, and a warranty in months from completion. Payment milestones split its value and must add up to it before approval.
- **Approval** goes through the organization's workflow for contracts; neither whoever sends it nor its owner approves it. Then it is signed, carried out to completion, or terminated with a reason.
- **Bank guarantees** (advance payment, performance, retention, warranty) are kept with the contract and released when given back. The owner is reminded before one expires and before the warranty ends.
- **Variation orders** are raised on an active contract with a cost estimate, approved internally, then accepted or declined by the customer. Acceptance amends the contract: its value and end move, a record of the amendment is kept, and its milestones follow.
- **Figures** (the expected cost, the margin, and the cost estimates) show only to those who may see them.
- **The synthetic seed** converts the accepted quotation into a signed contract, with two milestones, a performance bond, and a variation being drafted.

## 2026-12-21: tenders

Tenders in the API and the app, under Work (P4-08, D-129). The module is off by default until Phase 4 is signed off.

- **RFQs, RFPs, and public and private tenders** from a customer, each with its owner, the issuer's reference, an estimated value, and a submission deadline. A tender may be part of one of the customer's opportunities.
- **Deadlines:** the submission, site visits, the last day for clarifications, the opening of the bids, and others. The owner is reminded of each one ahead of time, once, and again if it moves. Every coming deadline is in one list.
- **Offers:** the technical offer is one of the tender's documents, the commercial offer a quotation to the same customer.
- **Handing in** needs the offers the tender asks for, an approved quotation, and the deadline not passed. The revision of the quotation handed in is kept.
- **The outcome:** awarded for a value, lost, not bid for (with a reason), or cancelled by the issuer, on the day it happened.
- **The documents** of the tender: the issuer's documents, clarifications, and offers, from the library.
- **Who may do what:** the sales manager everything; a sales engineer prepares the team's tenders but doesn't hand them in; the general manager and the CEO hand them in and record the outcome.
- **The synthetic seed** has three tenders: one being prepared with its site visit, one whose quotation waits for approval, and one handed in, waiting for the issuer.
- A notification about a quotation now opens it in the app.

## 2026-12-20: the quotation screens

Quotations in the app, under Work (P4-07, D-128). The module is off by default until Phase 4 is signed off.

- **The list** shows each quotation's customer, total, and revision, and what is being prepared, in review, approved, sent, or answered.
- **A quotation's page** shows its totals, its bill of quantities section by section, and its terms. While it may change, sections and lines are added and changed from there, and the API counts the totals again at each change.
- **Costs and the margin** show only to whoever may see them, with the lines still missing a cost. Nobody else sees a cost field.
- **Approval, then the customer:** it goes for approval from its page; once approved it is recorded as sent, then as accepted or declined, on the day the customer gave, with what they said.
- **Revisions:** a new one starts as a copy; earlier ones open as they were kept, and two are compared side by side with every difference marked.
- **The PDF** opens in English or Arabic, as a draft until it is approved.
- **The organization's logo** is set on the Branding screen, and appears on its documents.
- **The synthetic seed** has three quotations: one being prepared, one with the general manager to approve, and one the customer accepted.

## 2026-12-18: the quotation as a PDF

A quotation's revision as a PDF, in English or Arabic, with the organization's letterhead, logo, and brand colour (P4-06, D-127). The app's screens for it come next.

- **An approved revision's PDF is kept.** It is made the first time somebody asks for it in a language, and the same file is given every time after, so what the customer received stays as it was. Whoever reads the quotation downloads it.
- **Before approval, a preview.** It says on every page that it is a draft, only whoever asked for it can download it, and it is deleted within a day.
- **It never shows a cost or a margin,** whoever asks for it.
- **Arabic reads correctly:** the letters join, the tables and page margins mirror, and numbers, dates, codes, and English names keep their order. The fonts are the app's own.
- **The organization's logo** can be set in the API, under `settings.branding.manage`, and appears on its documents. Every later document, such as invoices and purchase orders, uses the same frame.
- The API needs Pango on the machine to make a PDF (`brew install pango` on a Mac). It starts without it.

## 2026-12-18: quotations in the API

Quotations with their bill of quantities, in the API (P4-05, D-126). The module is off by default until Phase 4 is signed off. The screens and the PDF come next.

- **A quotation is for a customer,** and may be for one of its open opportunities. What it offers is in revisions: whom it is addressed to, the currency, the validity, a discount, the tax that whoever prepares it enters, the terms, and the bill of quantities.
- **The bill of quantities** is in sections and lines: equipment, labor, installation, engineering, subcontractors, shipping and customs, and others. Each line is rounded to the currency, and the totals are counted again at every change.
- **Costs and the margin** show only to whoever has `sales.quotations.cost_view` for the quotation's owner. Without it they are left out, and a cost sent is refused. The audit trail shows that a cost changed, never what it is.
- **A revision goes for approval** through the organization's workflow for quotations, once every line has its cost. Neither whoever sends it nor its owner approves it (SoD-07). An approved revision changes no more: a new revision is a copy, and the earlier one stays as it was.
- **The customer's answer:** an approved revision is sent, then accepted or declined, on the days the customer gave. One not answered in time expires.
- Global search finds quotations. Whoever is put in charge of one by somebody else is told.

## 2026-12-18: the documents of a customer and an opportunity

A document of the library can belong to other modules' records, starting with customers and opportunities (P4-03, D-125).

- **A customer's details and an opportunity's page list their documents.** Whoever may change the record adds one of the library or uploads a new one for it, and takes one off with a swipe. The document stays in the library.
- **Whoever sees the record reads its internal documents,** with their versions. Confidential and restricted ones still need the library's permissions.
- A customer or an opportunity with documents is not deleted: it is deactivated, as before.
- Later modules, such as tenders and contracts, register their records the same way.

## 2026-12-17: Phase 4 starts: customers, leads, and the pipeline

The CRM, in the API and in the app (P4-01, P4-02, and P4-04; D-121 to D-124). The module is off by default until Phase 4 is signed off.

- **Customers** with their account manager, segment, contacts, and how satisfied they are. One that is entered twice is refused. The ledger knows each as a partner.
- **Leads** from the first word to a customer with an opportunity, in one step.
- **The pipeline:** the organization's own stages, opportunities with their value and probability, the reasons for losing, every move kept, and what each stage holds in each currency.
- **Calls, meetings, and follow-ups** with reminders. Whoever is put in charge of something by somebody else is told.
- Global search finds customers, leads, and opportunities.
- A new organization starts with the default pipeline.
- **In the app:** customers with their contacts, business, and history in tabs; leads, and qualifying one; the pipeline as a board, a list, and a calendar; activities; and the set-up of stages, segments, sources, and reasons. Home shows the open pipeline and one's follow-ups, and the quick actions start a lead or an activity.
- **The synthetic organization** has a sales manager, a sales engineer, and a pipeline to look at.
- **Everywhere in the app:** an amount is never on another line than its currency, and the initials of an Arabic name skip the article.

## 2026-12-17: Phase 3 signed off

- The owner signed off Phase 3 ([gates/PHASE_3_GATE.md](gates/PHASE_3_GATE.md) §7). The gate report's open items (§6) stay open.
- **Switched on by default:** attendance, leave, timesheets, employee services, and announcements. An organization can still switch each one off, and a choice already stored for a flag stays. The location at check-in stays off.
- **Fixed:** a phone in development no longer loses the API when the Wi-Fi gives the Mac another address (D-120).

## 2026-12-17: the redesign of the app

On branch `feature/premium-redesign` (D-114 to D-119). Only the app changed: no API, no permission, and no database.

### Added

- **A floating glass navigation** with Home, Modules, Activity, and Profile, and quick actions in its middle: whatever the user may start, from anywhere.
- **Home** has an overview card, checking in and out, and widgets with charts: hours at work, the week, leave that is left, and where the team stands today.
- **Sorting** on users, employees, documents, journal entries, and the approval inbox, and how many records a list has.
- **Modules** can be searched, and each says what is in it.
- A notification can be marked as read by swiping it, and a sheet closed by pulling it down.
- A password can be shown while it is typed.
- "Back" from a screen that a link opened goes Home.
- Every form asks before it is left with changes that weren't saved. Until now only onboarding did.
- Pulling down refreshes Home too, not only lists.

### Changed

- **Every screen** has the new colors, type, cards, headers, and loading shapes, in light and dark, English and Arabic.
- Notifications and Requests share one destination, Activity. The workspace and administration moved from More, now Profile, to Modules.
- An approval's steps and history are timelines, and a journal entry's amounts stand in a column.
- Feature flags and modules have names instead of their ids.
- Latin text is set in Inter.

### Dependencies

- Added: `react-native-reanimated`, `react-native-worklets`, `react-native-gesture-handler`, `react-native-svg`, `expo-blur`, `expo-glass-effect`, `expo-linear-gradient`, `expo-haptics`, and `@expo-google-fonts/inter`. Removed: `@expo-google-fonts/ibm-plex-sans`. A development build must be made again.

## 2026-12-17: the app is for phones only

### Fixed

- Pressing `w` in Expo tried to build a web version, which is deferred (D-012), and ended in "Unable to resolve react-native-web". `app.json` now names iOS and Android as the only platforms, and Expo says so.

## 2026-12-17: P3-14, the Phase 3 gate

On branch `chore/phase-3-gate`. The [gate report](gates/PHASE_3_GATE.md) waits for the owner's sign-off. Until then the modules of Phase 3 stay off by default.

### Added

- A test of the whole way from joining to what payroll will read, over the API.

### Fixed

- A week without time says "Nothing yet" instead of "0 min in all".
- The day an order is to be done by is said once.
- One's own lists offer to search by number only.
- Numbers of days take the right form in Arabic.
- Example dates and coordinates keep their order in Arabic texts.
- So do the dates in Arabic notifications and error messages.

## 2026-12-17: P3-13, importing employees from a file

On branch `feature/employee-import` (D-112), API and screen. No change of the database.

### Added

- **Importing employees** from a CSV file of up to 500, with their contracts, under Settings.
- **The file is checked first,** as soon as it is added. Every problem is listed with its row, its column, and what to do about it. Nothing is added while there is one.
- The headings can be shared to a computer, and the app explains what each column holds.
- The file is deleted after the import, or within a day.

## 2026-12-17: P3-12, employee services and announcements

On branch `feature/employee-services` (D-111), API and screens. Both modules stay off until they are switched on for an organization.

### Added

- **Employee services:** one page with what an employee can ask for, what is being done for them, and their own record, attendance, leave, and timesheets.
- **Services** that the organization sets up: a form, its approval if it needs one, the department that does it, and within how many days.
- **Orders:** an approved request goes to that department. They take it, hand over the result with files, or decline it with a reason. The employee sees all of it on their request.
- **Announcements** to the whole organization or to a department, in English, Arabic, or both, with files and a last day.
- **Home** shows announcements, attendance today, this week's time, leave, the orders waiting for one's department, and who is away.
- **Request types for one department** and those under it.
- **Requests that nobody has to approve,** when whoever publishes the workflow says so.

### Changed

- What somebody filled in is shown by a shared component, for requests, approvals, and orders.
- Widgets on Home say when they wait for a network.

## 2026-12-17: P3-11, the timesheet screens

On branch `feature/timesheet-screens` (D-110). No change of the API. Timesheets stay off until they are switched on for an organization.

### Added

- **My week:** what each day's time went into, beside how long one was at work. Entries are added, changed, and removed.
- **Without a network,** the week is kept on the device and sent later. Only the last draft goes out. If the week was changed elsewhere, the user decides which one stays.
- **Sending a week** for approval, withdrawing it, and correcting one that was returned or rejected.
- **What was sent before,** one's own and the team's.
- **The team:** who has sent a week and who hasn't, and opening an approved sheet again.
- **Set-up:** the activities, and the day a week begins.

### Changed

- When the API says that a record was changed elsewhere, the app reads it again by itself, for every offline change.
- Typing a length of time is a shared field, which overtime uses as well.
- Notifications and requests about timesheets open them.

## 2026-12-17: P3-10, timesheets (API)

On branch `feature/timesheets` (D-109). The API only: the screens come with P3-11. Timesheets stay off until they are switched on for an organization.

### Added

- **Activity codes,** the organization's own words for what time is spent on.
- **A sheet for each week,** saved as a whole: which day, on what, how long, and for which cost center. The organization chooses the day its weeks begin.
- **Approval** through the approval engine. A returned or rejected sheet can be corrected and sent again, and one can be withdrawn.
- **Opening an approved sheet again,** by somebody else and with a reason. The employee is told.
- **The board** of who sent a week and who didn't. Drafts stay private.
- Saving the same week twice changes nothing, so drafts kept on a device can arrive late.

### Changed

- An employee's request of any module can have statuses of its own.

### Fixed

- The lists of leave, attendance corrections, and timesheets are searched by the employee's name and code too, not only by the number of the request.

## 2026-12-17: P3-09, the leave screens

On branch `feature/leave-screens` (D-108). No change of the API. Leave stays off until it is switched on for an organization.

### Added

- **My leave:** one's balances, how each came about, and one's requests.
- **Asking for leave,** with how many days it takes and what would be left, or why it can't be asked for, before it is sent. Changing one that was returned, withdrawing it, cancelling approved leave, and adding a certificate later.
- **The team:** who is away on each day of a month, and everybody's balances.
- **HR:** entering leave for somebody else, and adjusting a balance.
- **Set-up:** the types of leave, their policies, and the leave settings.

### Changed

- The calendar's month, and what employees send for approval, are shared components.
- Notifications and requests about leave open it.

## 2026-12-17: P3-08, leave (API)

On branch `feature/leave` (D-107). The API only: the screens come with P3-09. Leave stays off until it is switched on for an organization, and has no types or policies until somebody enters them. The app suggests no number of days.

### Added

- **Types of leave,** each with or without a balance, counting working days or every day. A type can also be taken off another one's balance.
- **Policies,** from one day to another: days by length of service, given yearly or monthly, what carries over and for how long, notice, and the other limits. A branch can have its own.
- **Balances** that are the sum of a ledger. Entries are only ever added. A job gives the days and lets carried ones lapse, every six hours; running it twice changes nothing.
- **Leave requests** through the approval engine, with a preview of what a leave would come to. Approving one takes its days off the balance and tells attendance, at once.
- **Cancelling,** which gives the days back.
- **HR** can enter leave for somebody else, and adjust a balance, always with a reason.
- **The calendar** of who is away, without the type.
- **Documents,** such as a certificate. What a leave is for is shown only to whoever decides and to HR.

### Changed

- Attendance knows leave: nobody is expected on those days, and the report counts them. The app shows it on a day.
- What employees send for approval, and the documents of a record, are shared by every module.

## 2026-12-17: P3-07, the attendance screens

On branch `feature/attendance-screens` (D-106). No change of the API. Attendance stays off until it is switched on for an organization.

### Added

- **Checking in and out,** with or without a network. What wasn't sent yet says so.
- **My days:** what was recorded, month by month, and what is planned for the next 31 days.
- **Corrections and overtime:** asking, following the approval, changing one that was returned, and withdrawing it.
- **The team:** the board of a day, the report of a month, and each employee's days. HR enters attendance for somebody else.
- **Set-up:** shifts, work schedules by the week or as a rota, who works them, other shifts and days off for some days, and the attendance settings.
- **Places of work** in the organization's structure, with their coordinates and how far around them counts.
- **The location,** only at check-in and check-out, only if the organization asks for it, and said beforehand.

### Changed

- Notifications and requests about a correction or overtime open it.
- A development build has to be made again, for the location.

## 2026-12-16: P3-06, working without a network

On branch `feature/offline-foundation` (D-105). What the offline parts of attendance (P3-07) and timesheets (P3-11) stand on. No change of the API.

### Added

- **An encrypted store on the device,** with its key in the system's keychain. It keeps what approved screens were answered, for 7 days, and the changes that haven't been sent.
- **Changes made offline** are sent when the network is back, in order, each counted once. One that isn't accepted says why, and is sent again or removed. Of two versions of the same record, the user chooses.
- **A strip at the top of every screen** says how many changes wait, and opens the list of them.
- **The app opens without a network,** with what it kept, and behind the biometric lock if it is on.

### Changed

- Signing out with changes that weren't sent tries once more, then says how many would be lost.
- The end of a session also deletes the store and its key.
- A development build has to be made again. In Expo Go the app keeps nothing and works online only.

## 2026-12-16: P3-05, checking in and out, corrections, and overtime

On branch `feature/attendance` (D-104). The API only; the screens come with P3-07. Attendance stays off until it is switched on for an organization.

### Added

- **Checking in and out,** as often as somebody comes and goes, also over midnight and from a phone that had no connection then. Sending the same one twice counts once.
- **What a day comes to:** worked, late, left early, and worked beyond the plan, against the plan as it was that day. No rate is built in.
- **Corrections** that an employee asks for and their approver decides. What was recorded before is kept.
- **Overtime** asked for before or afterwards. What was approved counts, as far as it was worked.
- **Attendance that HR enters** for somebody else, with a reason, never for oneself.
- **The board** of a day, **the report** of up to 31 days, and everyone's own history.
- **An hourly job** that closes the days that are over, records absences from the day the organization chooses, and tells whoever forgot to check out.
- **The location check,** off by default: the position is compared with the business locations at check-in and check-out, and never kept. Nobody is kept from checking out.
- **Settings:** the grace for coming late and leaving early, the day absences count from, how far back corrections go, and how long a phone may be offline.
- **Permissions:** `attendance.records.manage` for `hr_manager` and `hr_officer`, and `attendance.policies.manage` for `hr_manager`.
- **Demo data:** approvals by the direct manager for corrections and overtime, all synthetic.

### Changed

- A list's cursor now also belongs to what its endpoint reads besides filters, such as the date of the board.

## 2026-12-16: P3-04, work schedules, shifts, and business locations

On branch `feature/attendance-setup` (D-103). The API only; the screens come with P3-07. Attendance is off until it is switched on for an organization; business locations are part of its structure, and always there.

### Added

- **Shifts:** the hours of one day with their break, also overnight.
- **Work schedules:** a week, or a cycle of up to 112 days, with a shift and a way of working (office, remote, or site) for each day of it. Shifts of neighbouring days never overlap.
- **Who works what:** a schedule for up to 200 people at once, for good or for some days, with an offset so that several crews share one rota.
- **A shift for some days:** another shift than the schedule's, or days off, for up to 31 days.
- **Work days:** what somebody is expected to work, day by day, with holidays. Everyone reads their own; managers read their people's.
- **Business locations:** offices and clients' sites, with coordinates and a radius. Nobody's position is compared with them yet.
- **Demo data:** a site, three shifts, two schedules, and two people who work them, all synthetic.

### Changed

- A branch can't be deactivated while it has active business locations.

## 2026-12-16: P3-03, the screens of the HR profile

On branch `feature/hr-profile-screens` (D-102).

### Added

- **An employee's page in tabs:** the record, contracts, personal details with emergency contacts and bank accounts, and the career (qualifications, certificates, experience, and skills). Each tab shows only to whoever may open it.
- **A form for each part,** to add, change, and delete. Contracts, qualifications, and certificates take papers. A contract says whether it is running, upcoming, ending soon, or ended; a certificate says when it has expired or soon will.
- **The photo** on the employee's page and in their form.
- **The national ID and account numbers in full,** only when asked for. The sheet forgets the number when it closes or when the app leaves the foreground.
- **Onboarding in steps:** the employee, the first contract, the personal details, and the emergency contacts, sent as one. Leaving a half-filled form asks first.
- **My employee record,** in the profile: what HR keeps about one, with one's own contact details and emergency contacts to change.
- **Employment types and skills** in the organization's settings, under "People".

### Changed

- **Reminders** open the tab they are about.
- **Files opened from storage** are kept by no cache (`Cache-Control: private, no-store`).
- A file that the virus check refused says so, instead of "being checked".

### Fixed

- Copying the authenticator key or a recovery code also copied invisible characters around it, which other apps can refuse.
- **In every form,** Save did nothing visible when a choice or a date further down was missing or wrong. The form now scrolls to the first wrong field, or to the reason it wasn't saved.
- **In every date field on iPhone,** Done left the field empty while the calendar showed today as chosen. It now takes the day shown.
- A long email in a form field was cut at its hyphen on iPhone. It now ends in "…".
- Files on a request or a contract sit in a rounded list on their card, not as a square, darker box in dark mode.

## 2026-12-16: P3-02, bank accounts, certificates, skills, files, and one's own profile

On branch `feature/hr-profile-records` (D-101). The API only; the screens come with P3-03.

### Added

- **Bank accounts:** up to five for an employee, one of them primary. The number is encrypted and shown by its last four characters; the whole of it is a separate, recorded request. An IBAN's check digits are checked.
- **Qualifications, certificates, and experience** on the employee's record.
- **Specializations and skills:** one list the organization keeps, and a level for each skill an employee has.
- **The photo,** which the directory shows, and papers on contracts, qualifications, and certificates. A file is as open as its record.
- **One's own profile:** everyone reads what HR keeps about them, and changes their private contact details and emergency contacts.
- **Reminders** before a contract, a probation, or a certificate ends, 30 days ahead unless the record says otherwise. The end of a contract or probation tells whoever manages contracts; a certificate tells its holder and whoever keeps the records.
- **Demo data:** skills, qualifications, certificates, experience, and, when encryption keys are set, bank accounts.

### Changed

- The error for a full list of emergency contacts is now `employees.list_full`, shared with the new lists. No released app knew the old one.

## 2026-12-16: P3-01, contracts, personal details, and onboarding

On branch `feature/hr-profile` (D-099, D-100). The API only; the screens come with P3-03.

### Added

- **Employment types:** each organization's own list. A type can require a contract to name its last day.
- **Contracts:** start, agreed end, actual end, probation, and notice period. An employee's contracts never overlap, and none outlasts the employment.
- **Personal details:** date of birth, gender, marital status, nationality, private contact details, and the national ID, with permissions of their own. The national ID is encrypted, and reading it is a separate, recorded request.
- **Emergency contacts:** up to five for each employee.
- **Onboarding:** the employee, the first contract, the personal details, and the contacts in one request, or none of them.
- **Demo data:** employment types, contracts, personal details, and contacts, all synthetic.

### Changed

- **Ending an employment** also ends the contract in force. It is refused while a later contract waits.
- **Repeated requests** (`Idempotency-Key`) are recognized by a keyed hash, so a copy of the database can't be used to guess what a request contained.

## 2026-12-16: Phase 2 signed off

- The owner signed off Phase 2 ([gates/PHASE_2_GATE.md](gates/PHASE_2_GATE.md) §7). The gate report's open items (§6) stay open.
- **Switched on by default:** approvals, notifications, documents, the calendar, search, and finance. An organization can still switch each one off, and a choice already stored for a flag stays. Push notifications and the malware scan stay off.

## 2026-12-16: P2-11, the Phase 2 gate

On branch `chore/phase-2-gate` (D-097, D-098). The [gate report](gates/PHASE_2_GATE.md) has the evidence and the screenshots.

### Added

- **The audit trail is checked every night:** every organization's hash chain, and the deployment's (`audit.verify_chains`). A break is a critical security event and is logged at once.

### Fixed

- **Journal entries:** a credit in another currency showed "EGP 0.00" as its worth in the base currency. What was posted was right; only the screen was wrong.
- **Checking the audit trail** while something is being written no longer reports an intact chain as broken.
- **Arabic:** dates, numbers, and names in one line keep their order; typed text starts on the right; a row of filters opens at its first one; the date picker's month runs right to left, and the system's photo picker is in the app's language.
- **Amounts** always show the decimals of their currency: "EGP 18,500.00", not "EGP 18,500".
- **Uploads:** an empty file is refused at once, with a reason.
- **Buttons and fields that say what they do:** "Reverse" instead of "Save" for reversing an entry, "From" and "To" in a range of dates, and one short "Add a file".
- **Layout:** the filters on the Search screen no longer take a third of it; switches and badges are centred on their rows; a long value no longer pushes its title out, and an organization's long name stands under its title in More; a form's footer reaches the bottom edge in one colour.

## 2026-12-15: P2-10, the Phase 2 screens

On branch `feature/shared-screens` (D-096).

### Added

- **Requests tab:** raising a request from a published form, with files; drafts, submitting, and withdrawing; the approvals inbox with approve, reject, send back, comment, and hand over; delegations; every approval for oversight; and tasks without an approver.
- **Notifications tab:** unread and all, with links to what they are about, and each person's choices by email and push.
- **Live updates:** while the app is open, new notifications and decisions show at once, and the tabs count what waits.
- **Documents:** folders, uploading from the device's files, its photos, or the camera, versions, approval, archiving, retention, and the download history. Files open in the system's viewer.
- **Calendar:** a month and its days, events with invitations and reminders, work calendars, and public holidays.
- **Search** through everything the user may open, from every tab.
- **Administration:** workflows with their versions and steps, request types, forms with a field editor and a preview, document numbering, notification types, document categories, retention policies, currencies, and cost centers.
- **Finance:** the chart of accounts, account roles, journals, fiscal years and locking their periods, exchange rates, the settings, and journal entries: written line by line with exact totals, posted, and reversed.
- **API:** `GET /approval-tasks/pending-count`; `cancellable_in_review` on approvals; `names` on requests; the roles in `GET /approval-catalog`; `user_id__isnull` in the staff directory (`GET /employee-directory`).
- **Packages:** `expo-document-picker`, `expo-image-picker`, and `expo-file-system`.

### Changed

- **The people in an approval read it** without `approvals.requests.view`.
- **Approvals name people** (`actor`, `on_behalf_of`, `target`, `delegated_from`, `delegator`, `delegate`, a step's `approver`) where they gave ids.
- **Actions carry an `Idempotency-Key`,** and messages show the API's first detail.
- The settings hub is grouped, and opens for whoever may open any of its sections.

### Fixed

- Deleting a record that was opened by a link no longer tries to go back from the first screen.
- The secret scan also reads the history when it runs in a linked Git worktree, and fails when it reads no commits. It reported "no leaks" after scanning nothing.

## 2026-12-15: P2-09, finance structures and the ledger

On branch `feature/finance` (D-095).

### Added

- **The ledger:** journal entries in several currencies, balanced in the organization's own, numbered without gaps per journal and fiscal year, and posted into open periods only. A posted entry never changes: the database refuses it too. It is reversed by another entry.
- **Two people for an entry:** whoever prepared one can't post it above the organization's dual-control amount, or at all while none is set (SoD-02).
- **Structures:** the chart of accounts as a tree, which account each role stands for, journals, fiscal years with periods that can be locked, and exchange rates by day.
- **Posting for other modules:** `finance.interface` posts and reverses a document's entry, once per document, and keeps analytic accounts and partners. Modules declare what they post on `registry.postings`.
- **Cost centers,** as a tree, and each department's usual one.
- **Currencies:** every currency that is legal tender, and which of them are in use.
- **Document numbers by series,** such as each journal's.
- **API:** `/accounts`, `/account-roles`, `/journals`, `/fiscal-years`, `/accounting-periods`, `/exchange-rates`, `/journal-entries`, `/analytic-accounts`, `/finance-partners`, `/finance-settings` (40 endpoints), `/cost-centers`, and `/currencies`.
- **Permissions:** twelve for `finance`, `organizations.cost_centers.manage`, and `settings.currencies.manage`, granted to the role templates (PERMISSIONS §5.1).
- **Flag:** `module.finance` (off until the Phase 2 gate).
- **Tables:** `accounts`, `account_roles`, `journals`, `fiscal_years`, `accounting_periods`, `exchange_rates`, `finance_settings`, `analytic_accounts`, `finance_partners`, `journal_entries`, and `journal_lines` (migration `4711bdc13a19`, which adds the `btree_gist` extension), and `cost_centers` (`cd11181f30e2`).

### Changed

- Departments have a `cost_center`.
- The synthetic seed adds cost centers, a labelled chart of accounts with every role mapped, the journals, this year's periods, and an accountant.

## 2026-12-15: P2-08, global search

On branch `feature/search` (D-094).

### Added

- **Global search:** `GET /search` finds employees, documents, one's own requests, and calendar events by any part of their words, the best matches first. It finds only what the caller may open in each module.
- **Flag:** `module.search` (off until the Phase 2 gate).
- **For modules:** `registry.search` and `search_column`, with which a module makes its records searchable.

### Changed

- **List searches (`q`) understand Arabic:** diacritics, the forms of alef, yaa, hamza, and taa marbuta, and Arabic or Persian digits make no difference.
- `employees`, `documents`, `generic_requests`, and `calendar_events` have a generated `search_text` column with a trigram index (migration `6f0c2d7be914`, which adds the `pg_trgm` extension).

## 2026-12-15: P2-07, the calendar

On branch `feature/calendar` (D-093).

### Added

- **Work calendars:** the working week with its hours, the branches that use it, and its public holidays, each organization's own. The first calendar is the default for every branch without another.
- **Working days:** one calculation for every module, and `GET /calendar-days` for a range of days: the hours, the holidays, and how much of each day is worked.
- **Events:** company, department, meeting, and deadline, timed or all day, for everyone, for a department, or only for the people invited. Invitees accept or decline.
- **Reminders** up to two weeks before an event starts.
- **API:** `/work-calendars`, their holidays, `/calendar-days`, and `/calendar-events` (17 endpoints).
- **Permissions:** five `calendar` permissions, granted to the role templates (PERMISSIONS §5.1).
- **Flag:** `module.calendar` (off until the Phase 2 gate).
- **Notification types:** invited, no longer invited, moved, cancelled, and coming up.
- **Job:** event reminders, every minute.
- **Tables:** `work_calendars`, `work_calendar_days`, `work_calendar_branches`, `public_holidays`, `calendar_events`, and `event_attendees` (migration `21ca0019b658`).

### Changed

- The employee directory's entries include `user_id`, so that somebody can be invited from it. It is null for people without an account.
- The synthetic seed adds a working week, Sunday to Thursday.

## 2026-12-15: P2-06, files and documents

On branch `feature/documents` (D-092).

### Added

- **Files for every module:** uploads and downloads through URLs that last 5 minutes. An upload waits in a quarantine until its content has been checked; then the checked bytes are kept. Images lose their metadata, such as where a photo was taken. A refused file answers `422 file_rejected` with the reason.
- **Download history:** every download URL handed out is recorded with who asked for it.
- **Malware scan** with ClamAV, optional per organization. While the scanner doesn't work, files wait and can't be downloaded.
- **Documents:** a number each (`DOC-2026-00001`), versions, folders, categories, tags, an owner, and three levels of confidentiality. A folder's level applies to everything inside it.
- **Approval of documents** through the approval engine, with conditions on the level and category. Approvers can read the document while they decide.
- **Retention policies,** each organization's own: when the period ends, tell the owner, archive, or archive and delete 30 days later. A document can't be deleted before.
- **Expiry reminders** to a document's owner.
- **`file` fields in request forms:** a requester attaches up to 10 files, and the approvers see and download them.
- **API:** `/files`, `/documents`, `/document-folders`, `/document-categories`, and `/retention-policies` (30 endpoints). Requests and approval tasks list their files.
- **Permissions:** eight `documents` permissions, granted to the role templates (PERMISSIONS §5.1).
- **Flags:** `module.documents` (off until the Phase 2 gate) and `documents.malware_scan` (off).
- **Notification types:** a document expiring, and what retention did: review, archived, or to be deleted.
- **Jobs:** the scan (every minute), and daily the cleanup of files, retention, and expiry reminders.
- **Command:** `python -m app.cli create-bucket` creates the private bucket.
- **Tables:** `stored_files` and `file_downloads` (migration `b49902b0040a`), and `document_folders`, `document_categories`, `retention_policies`, `documents`, and `document_versions` (migration `38991f04d1f6`).

### Changed

- `/health/ready` also checks object storage.
- List endpoints can filter by the values of a list field, such as `tag=hvac&tag=bms`.
- The employee template can view internal documents.
- `STORAGE_*` variables are needed in `.env` (see `.env.example`).

### Fixed (before release, found while building it)

- A crash at the wrong moment could leave an infected file that stopped the malware scan for every later file.
- Someone whose role covers one department could have changed every folder, category, and retention policy of the organization.
- Documents could have been deleted on a notice given under a policy's old terms. Changing a policy now starts over.

## 2026-12-15: P2-05, notifications and live updates

On branch `feature/notifications` (D-091).

### Added

- **Notification types:** a module declares which of its events tell whom, with the app route each opens. The texts live in its catalogs: a title and body for the app, and a preview without values for email and push.
- **In-app notifications:** at most one per event, type, and recipient, shown in the reader's language: the list, the unread count, and marking one or all as read.
- **Email** to the recipient's address in their language, sent by the worker every minute, with backoff and 8 attempts. It carries the preview and a link into the app.
- **Push devices** are registered per sign-in session, and push delivery is built, but no gateway is. Push stays off until the owner chooses one (Q-018).
- **Choices:** each user turns email and push on or off per type. Each organization turns a type, its email, or its push on or off. Mandatory types can't be silenced.
- **Live updates:** the WebSocket `/ws` tells the app about new notifications. It authenticates with its first message, checks the session every minute, and sends ids only.
- **Approval notifications:** a task to decide, an overdue task, an overdue task without an approver (to the workflow administrators), and a request approved, rejected, or returned (to the requester). Delegates are told too.
- **API:** `/notifications` (list, unread count, read, read all), `/me/notification-preferences`, `/notification-types`, `/push-devices`, and the WebSocket `/ws`.
- **Access rule `require_membership`:** a member's own records in a module, with no permission needed. OpenAPI shows `x-access: member`.
- **Permission:** `notifications.types.manage`, granted to `super_admin` and `it_admin`.
- **Flags:** `module.notifications` (off until the Phase 2 gate), `notifications.email` (on), and `notifications.push` (off).
- **Retention:** notifications are deleted a year after they were read.
- **Tables:** `notifications`, `notification_deliveries`, `notification_preferences`, `notification_type_settings`, and `push_devices` (migration `2d903e021f52`).

### Changed

- Scheduled jobs receive a `JobContext` (sessions, registry, settings) instead of two arguments.
- An approvable type can name the app route of its records (`ApprovableType.link`).
- `notifications.types.manage` replaces the planned `settings.notification_types.manage`.
- The emails about passwords and email addresses stay on request background tasks: the outbox would store their one-time tokens (D-091, closing D-067).
- The OpenAPI contract and the app's types gain the new endpoints. Nothing existing changed.
- Docs: DECISIONS D-091 (and notes on D-033, D-067); ARCHITECTURE §6.3, §6.6, §15, §16; DATABASE_SCHEMA §10, §27; PERMISSIONS §3, §4.1, §4.2, §5.1; API_CONVENTIONS §14, §16, §17; SECURITY §3, §14, §15; MODULE_REGISTRY §5; SCREEN_INVENTORY; TESTING.

## 2026-12-15: P2-04, request types and dynamic forms

On branch `feature/request-types` (D-090).

### Added

- **Forms:** form definitions with versioned schemas, a draft and a published version at most, like workflows. A schema is sections of fields of 15 allowlisted types: text, email, phone, number, currency, date, time, date range, select, multi-select, radio, checkbox, switch, employee, and department. Fields may show (`visible_when`) or be required (`required_when`) under declarative conditions over earlier fields; a condition that can't be decided neither shows nor requires a field.
- **Values:** checked on the server against the version on every save. A draft may be partial; a submission must be complete. Hidden values are dropped, floats are refused, amounts keep their currency's minor units, and chosen people and departments must be active in the organization. The amount field gives the steps their `amount` and `currency_code` facts.
- **Request types:** a type names its workflow, which must route the same entity type, and, for a generic request, its form. The catalog offers the active types whose workflow, and form, is published.
- **Generic requests:** drafts keep their form version; the first submission numbers them `REQ-{YYYY}-00001` (a yearly series) and starts the type's workflow, with a `request_type` fact so one workflow can route several types. Returned requests are edited and resubmitted on the same workflow version. Requests are their requester's alone; approvers and overseers see them with the approval.
- **Delegations** can be limited to one request type.
- **API:** `/form-definitions`, `/form-versions` (sections, publish), `/request-types`, `/request-catalog`, and `/generic-requests` (draft, edit, delete a draft, submit, cancel): 14 paths.
- **Permissions:** `approvals.requests.create` (every employee, through the `employee` template), `approvals.request_types.manage`, and `approvals.forms.manage`. `approvals.workflows.view` now covers request types and forms.
- **Tables:** `form_definitions`, `form_versions`, `request_types`, `generic_requests`, and `request_type_id` on `workflow_instances` and `approval_delegations` (migration `70dfac3c174f`).
- **Mobile:** `DynamicForm`, which renders a published form version with the shared controls and checks it with the same rules as the server (`dynamicFormSchema`, `toRequestValues`). New shared controls: `ChoiceRow`, `FormCheckbox`, `FormRadioGroup`, `MultiSelectField` and `FormMultiSelect`, `FormCurrencyField`, and `FormDateRangeField`.

### Changed

- `DateField` and `FormDateField` take `mode="time"`; `SelectField` can be `searchable`; `FormSection`'s title is optional; `FormSwitch` shows its error.
- The approvals models are a package (`models/`), and `job_sessions` moved into the approvals test support.
- The OpenAPI contract and the app's types gain the new endpoints, `generic_request` on instances and tasks, and `request_type_id` on delegations. The recursive condition schemas are now named `Condition-Input` and `Condition-Output` (and the same for `AllOf`, `AnyOf`, `NotOf`); the wire format is unchanged (D-090).
- Docs: DECISIONS D-090 (and D-089's deferral); ARCHITECTURE §6.2, §6.6, §10; DATABASE_SCHEMA §9; PERMISSIONS §4.2, §5.1; API_CONVENTIONS §10; MODULE_REGISTRY §5 (the Requests tab's permission); COMPONENT_LIBRARY; TESTING.

## 2026-12-15: P2-03, the approval engine

On branch `feature/approvals` (D-089).

### Added

- **The `approvals` module:** one engine for every record that needs approval. A module registers its entity type, the facts that conditions may test, and a hook on `registry.approvals`, then calls `approvals.interface.submit`.
- **Workflows:**
  - A workflow has at most one draft and one published version. A request stays on the version it was submitted under.
  - Steps that share an order form a stage, `all` or `any`. Each step finds its approvers through a resolver: `direct_manager`, `manager_level`, `department_head`, `role_in_scope`, or `specific_user`.
  - Steps may carry a condition, stored as JSON data with limits on depth and size. A condition that can't be decided, such as one on a missing fact or on an amount in another currency, still applies the step.
- **Separation of duties:** the requester and the preparer never approve, including as a delegate. A step that finds no eligible approver gets an unassigned task for an administrator to assign. No one holds two open tasks of one request.
- **Delegation:** standing delegations for a period, and handing over a single task.
- **Escalation:**
  - Overdue tasks escalate once: a notification event, or reassignment to the approver's line manager.
  - Beat runs the escalation every 15 minutes through the new kernel registry `registry.scheduled_jobs` and the generic worker task `jobs.run`.
- **Locking:** every transition locks the request, then its tasks. Each record has one review at a time.
- **API:**
  - `/approval-tasks`: the inbox, the unassigned queue, and the actions `approve`, `reject`, `return`, `delegate`, `comment`, and `reassign`.
  - `/workflow-instances`: oversight.
  - `/workflow-definitions`, `/workflow-versions` (steps, publish), and `/approval-catalog`.
  - `/approval-delegations`, with `revoke`.
- **Permissions:** `approvals.tasks.act` (every employee, through the `employee` template), `approvals.requests.view`, `approvals.workflows.view`, `approvals.workflows.manage`, and `approvals.delegations.manage`, seeded per PERMISSIONS §5.1.
- **Events:** `approvals.task.assigned`, `approvals.task.overdue`, and `approvals.instance.{approved,rejected,returned,cancelled}`.
- **Tables:** `workflow_definitions`, `workflow_versions`, `workflow_steps`, `workflow_instances`, `workflow_tasks`, `workflow_actions`, and `approval_delegations` (migration `ae26094b66ff`).
- **Shared `Money` schema:** `{"amount": "<decimal string>", "currency": "<ISO 4217>"}`, for money in responses.
- **Feature flag:** `module.approvals`, off until the Phase 2 gate.

### Changed

- The settings bootstrap lists only the permissions of installed and enabled modules.
- The `users`, `employees`, and `access` interfaces, and the shared membership service, gain the lookups the resolvers need.
- The OpenAPI contract and the app's generated types gain the approval endpoints. Nothing existing changed.
- Docs: DECISIONS D-089 (and D-021's "as built" note); ARCHITECTURE §6.3, §6.6, §10, §16; DATABASE_SCHEMA §9; PERMISSIONS §4.2, §5.1; API_CONVENTIONS §9, §10; MODULE_REGISTRY §5; TESTING.

## 2026-12-15: P2-02, document sequences

On branch `feature/document-sequences` (D-088).

### Added

- **Numbered document types:** each module declares the documents it numbers on `registry.numbering`, with a default format and whether it is gapless.
- **Formats:** a prefix with the date tokens `{YYYY}`, `{YY}`, `{MM}`, and `{FY}`, then a counter zero-padded to 1–12 digits. The counter restarts never, yearly, or each fiscal year (from the organization's first fiscal month).
- **Allocation:** `settings.interface.allocate_number` takes the next number in the document's own transaction. Documents of one type wait for each other, and a rolled-back document gives its number back, so no number is skipped.
- **API:** `GET /document-sequences`, `GET` and `PUT /document-sequences/{document_type}`, and `POST /document-sequences/{document_type}/actions/set-next-number`. An organization replaces a type's format, and moves its next number forward. A gapless series can start anywhere but never skip a number.
- **Permission:** `settings.sequences.manage`, granted to `super_admin` and `it_admin`.
- Tables `document_sequences` and `document_sequence_counters` (migration `973ffce7d0f7`).

### Changed

- `settings.view` now also covers the document sequences.
- The OpenAPI contract and the app's generated types gain the sequence endpoints.
- Docs: DECISIONS D-088; ARCHITECTURE §6.3, §6.5, §6.6; DATABASE_SCHEMA §7; PERMISSIONS §4.1, §5.1; ACCOUNTING_RULES I-10; TESTING.

## 2026-12-15: P2-01, the outbox, the worker, idempotency keys, and state machines

On branch `feature/outbox-idempotency` (D-087).

### Added

- **State machines:** `StateMachine` declares which action moves a record from which statuses to which, and answers `409 invalid_state_transition` otherwise. The employment statuses use it.
- **The transactional outbox:**
  - Modules declare event types with payload models and register handlers on the module registry. `emit()` stores an event with the change it describes, in the same transaction.
  - The dispatcher runs an event's handlers in a savepoint and marks the event dispatched in the same commit. A failure keeps none of the handlers' changes and retries with backoff; after the last attempt the event is left `failed`.
- **The worker:**
  - Celery 5.7.0 with Redis, and beat. Beat polls the outbox every 5 seconds and deletes dispatched events after 7 days and expired idempotency keys hourly.
  - Run them beside the API (README).
- **`Idempotency-Key`** on POST routes (API_CONVENTIONS §9):
  - A keyed request runs in one transaction with its stored response, so a retry either replays the first response or runs as if for the first time.
  - Same key, different request: `409 idempotency_conflict`. Still running: `409 request_in_progress`.
  - OpenAPI marks every POST route `x-idempotency: optional`, `required`, or `unsupported`.
- Kernel tables `outbox_events` and `idempotency_keys` (migration `86ebabd59924`).

### Changed

- Six routes whose request or response carries credentials never store or replay a response (`unsupported`): user creation, password change, TOTP enrollment and confirmation, recovery codes, and re-authentication. Nor do public routes. A key sent to them is still checked for its format.
- Emails: a request with an `Idempotency-Key` sends its emails after its commit, as a request without one does.
- The OpenAPI contract gains `x-idempotency`; the app's generated types are unchanged.
- Dependencies: `celery[redis]` 5.7.0 and, for development, `celery-types` 0.26.0 (D-087).
- Settings: `OUTBOX_POLL_SECONDS`, `OUTBOX_BATCH_SIZE`, `OUTBOX_MAX_ATTEMPTS`, `OUTBOX_RETENTION_DAYS` (`.env.example`).
- Docs: DECISIONS D-087; ARCHITECTURE §6.3–§6.6, §16, §18; DATABASE_SCHEMA §8; API_CONVENTIONS §9, §16; SECURITY §10, §12; TESTING; README; CLAUDE.md.

## 2026-12-15: Phase 1 signed off

- The owner signed off Phase 1 ([gates/PHASE_1_GATE.md](gates/PHASE_1_GATE.md) §7). Phase 2 starts with P2-01. The gate report's open items (§6) stay open.

## 2026-12-15: P1-26, the Phase 1 gate

On branch `chore/phase-1-gate` (D-086). The gate report is [gates/PHASE_1_GATE.md](gates/PHASE_1_GATE.md).

### Added

- **The Phase 1 gate report:** each acceptance criterion with its evidence, and the simulator walk-through in English and Arabic, light and dark, with 30 screenshots. The owner's sign-off is pending.

### Fixed

- **The status bar in the dark theme:** with the app dark on a light device, iOS development and release builds drew the clock and icons dark on dark. Every navigation stack now sets the status bar from the app's theme.

### Changed

- SECURITY: as-built notes for the device's session storage and sign-out. Row-Level Security is decided in Phase 2, as DECISIONS says.
- API_CONVENTIONS: what is built at the Phase 1 gate, and what comes later.
- DEVELOPMENT_ROADMAP: the Phase 1 criteria are ticked, except the owner's sign-off.

## 2026-12-15: P1-25, opt-in biometric unlock

On branch `feature/biometric-unlock` (D-085).

### Added

- **Biometric unlock** on Security, where the organization's `auth.biometric_unlock` flag is on and the device has strong biometrics enrolled. Turning it on is confirmed with the biometrics; turning it off asks for nothing.
- **`/unlock`:** with it on, the app asks for the biometrics at start, before the saved session's token is used. Cancelling keeps it locked; the password is always the alternative.
  - Biometrics that changed since then end the session, so the next sign-in needs the password.
  - Sign-in and signed-in links wait behind the lock.
  - Retrying an out-of-reach API doesn't ask again.
- **The organization's switch:** with the flag turned off, a device drops its lock after its next unlock.
- **Dependency:** `expo-local-authentication` ~58.0.3. The Face ID usage text is in English and Arabic.

### Changed

- The session layer knows a `locked` state. A new sign-in, a sign-out, and a session that ends remove the unlock item.
- Startup's Try again renews the session without restoring it from the start, so an unlocked session isn't asked to unlock again.

## 2026-12-15: P1-24, the administration screens

On branch `feature/admin-screens` (D-084).

### Added

- **More → Administration** lists the modules the user may open: users, roles and permissions, organization structure, audit, and organization settings. **Work** opens Employees.
- **Users:** the list with search and a status filter; an account's details with suspend, reactivate, unlock, sign out everywhere, and reset two-step verification; create and edit.
- **Roles and permissions:** the roles; a role's details; the permission editor, grouped by module with search and a reach for each permission; create, edit, and delete. A user's roles: grant at the organization, a branch, or a department, and revoke.
- **Organization structure:** a hub for organizations, branches, the department tree, teams, and job positions, each with create, edit, activate, deactivate, and delete where the API allows.
- **Employees:** the directory and the HR list; a record with suspend, reinstate, end employment, and delete; create and edit (placement, manager, head and lead flags, the account link); the reporting line.
- **Audit:** the audit log, newest first, with an event's redacted changes and the hash-chain check; login history; security events with their severity.
- **Organization settings:** module switches; feature flags (this organization's choice, and every organization's for an `all` grant); the password policy (saved with step-up); branding, with a preview in both appearances and the contrast check. Readers see each setting without changing it.
- **Shared:**
  - the screen shells `ListScreen`, `FormScreen` (with `readOnly`), and `HubScreen`;
  - `RecordPicker` and `FormRecordPicker`; `DateField` and `FormDateField`; `ChoiceButton`, `FormFieldFrame`, `ActionList`, `IdentityHeader`, `QueryState`, and `AccessDeniedScreen`;
  - the resource layer (`resourceApi`, `resourceQueries`, `fetchAllPages`); the hooks `useRecordForm`, `useStepUpMutation`, `useHubSections`, `useModuleTitle`, and `useLocalizedName`;
  - `ThemePreview`.
- **Dependency:** `@react-native-community/datetimepicker` 9.2.1, for native date picking (D-084).
- **Translations:** each administration module has its own file in Arabic and English.

### Changed

- `useModuleTitle` moved from the access feature to the shared hooks.
- `toWesternDigits` is exported, for numbers typed on an Arabic keyboard.

## 2026-12-15: P1-23, Home, More, and the account screens

On branch `feature/home-account`.

### Added

- **Home is the dashboard system** (D-083). Widgets appear by permission, module, and flag: my profile; security (two-step verification, the email, signed-in devices); and the organization's active users, departments, and employees for those who may see each list. An account whose role needs MFA gets a notice that takes it to the setup.
- **Profile:** the account's details; editing the phone.
- **Preferences:** the language (also saved for emails), appearance, time zone (searchable list, or the device's), and the digits in Arabic.
- **Security:**
  - Change password.
  - Two-step verification: set up with an authenticator app by its link or the key, with the recovery codes shown once; replace the codes; turn it off.
  - Signed-in devices: sign out one, or all the others.
- **About:** the version, the build, and the server.
- **More** gains Settings (Preferences, Security), About, and an organization switcher when there are several.
- **Step-up:** one sheet confirms the password, or a code, for every protected action, then runs it.
- **API:**
  - `PATCH /me` for the phone and the preferences;
  - `GET /time-zones`;
  - the account's `theme_preference` (migration) and `version` in the bootstrap.
- **Shared components:** `ListGroup`, `NoticeCard`, `DashboardGrid`, `DashboardWidget`, `StatCard`, `StepUpSheet`, `SelectField`'s settings-row variant, and `ScreenContainer`'s `title` for pushed screens with the native header.

### Changed

- While signed in, the account's time zone and appearance apply.
- `DataList` also shows lists the API returns whole (`wholeListQuery`).

## 2026-12-15: P1-22, the remaining authentication screens

On branch `feature/auth-screens`.

### Added

- **Forgot password:** one answer whatever the API knows, and a link back to sign-in (D-082).
- **Reset password** from the email's link: the new password typed twice, the organization's policy errors on the field, the device's session wiped after a reset, and a new link offered when this one no longer works.
- **Verify email** from the email's link, signed in or not. A link that no longer works lets a signed-in user send a new one.
- **The forced password change:** the app holds the user on it until the administrator's request is met, then opens Home. Signing out stays possible.
- **Sign-in:** "Forgot password?" and the other language, by its own name.
- `useApiForm`, the form engine for screens that send to the API, and `useConfirmSignOut`.

### Changed

- Sign-in and MFA use `useApiForm` and the auth feature's shared frame.
- The language switch asks through `useConfirm`.
- Home no longer shows the password-change notice; the forced change screen replaces it.

## 2026-12-15: P1-21, the Phase-1 shared components

On branch `feature/shared-components`.

### Added

- **Lists** (D-081): `DataList`, one server-paged list with every state: skeleton, offline, error with Retry, empty or no results, pull to refresh, and the next page at the end with its own Retry. Also `useInfiniteListQuery` for the API's cursor paging, `ListItem`, `SectionHeader`, `ListSeparator`, `SearchBar`, and `useDebouncedValue`.
- **Details and forms:** `DetailRow`, `StatusBadge`, `AppAvatar`, `SelectField` and `FormSelect`, `AppSwitch` and `FormSwitch`, and `FormSection`.
- **Layout and feedback:** `ActionBar`, through `ScreenContainer`'s new `footer`; `BottomSheet`; the toast (`useToast`); and the confirmation dialog (`useConfirm`).
- **States:** `ListSkeleton` (after 300 ms), `EmptyState`, and `OfflineState`.
- **Offline:** every screen shows a banner while the device is offline. Reads wait and resume on reconnecting. Writes fail at once instead of being held, as there is no sync queue yet.
- The theme tokens `layout.rowHeight` and `layout.opacity`, and the icons `check`, `chevron-down`, `close-circle`, `inbox-outline`, and `magnify`.
- Dependency: `expo-network`.

### Changed

- Text fields show the focus ring. Buttons take their pressed and disabled opacity from tokens.
- `AppCard` uses the elevated surface colour in dark mode.
- The Work tab's module tiles and the new list rows are named explicitly for screen readers, so the icons' glyphs are not read out.
- `PermissionGuard` and `ProtectedRoute` say the app is offline when their first request waits for the network.
- Sign-out asks through `useConfirm`.

## 2026-12-15: P1-20, the session, permissions, and the app shell

On branch `feature/session-shell`.

### Added

- **The session** (D-080): the access token in memory, and the refresh token, session id, and active organization in SecureStore on this device only. The app restores it at start, offers Retry when the API can't be reached, and wipes the state, the cache, and the device on sign-out or when the API ends the session, saying why on the sign-in screen.
- **Permissions:** `usePermissions`, `CanAccess`, and `PermissionGuard` from the bootstrap, and the module rule of MODULE_REGISTRY §1. The registry has no entries until module screens exist.
- **The app shell:** the `(auth)` and `(protected)/(tabs)` route groups, `ProtectedRoute`, and the Home, Work, and More tabs. Work is hidden while the user can open no Work module. `ROUTES` names every route, and a test checks each has a file.
- **Screens:** sign-in, the MFA step, Home (who and where, and what the account still needs), More (the account, the organization, sign-out), and Work (modules by category).
- **Shared components:** `AppText`, `AppIcon`, `AppButton`, `AppTextInput`, `FormTextField`, `FormErrorMessage`, `AppCard`, `ScreenContainer`, `StateMessage`, `LoadingState`, `ErrorState`, `AccessDeniedState`, and `UpgradeRequiredState`, documented in COMPONENT_LIBRARY.
- The theme token `layout.borderWidth`.
- Dependencies: `expo-secure-store`, `@expo/vector-icons`, `expo-asset`, `react-hook-form`, and `@hookform/resolvers`.

### Changed

- The providers are now `QueryClientProvider → I18nProvider → ThemeProvider → AuthProvider`, and the theme takes the organization's branding from the bootstrap.
- Expo's typed routes are off (D-080).
- `LtrText` builds on `AppText`, so it takes the theme's colours.
- ESLint checks for unawaited promises with type information; the tests now await React Native Testing Library's asynchronous events.
- P1-22 no longer includes sign-in and MFA, which came with P1-20.

## 2026-12-15: P1-19, the mobile API layer

On branch `feature/api-layer`.

### Added

- **`mobile/src/api/`** (D-079): the one Axios client, with the language, request id, app version and platform, bearer token, and active organization on every request. Requests that fail with an expired token share one refresh and are retried once. A rejected refresh, `token_invalid`, and `account_suspended` end the session; a lost refresh keeps it.
- `ApiError` for every failure: the kind, status, code, field details, request id, and `Retry-After`. The user sees the API's localized message, or the app's own text when the API never answered.
- TanStack Query: reads retry only after network and server failures, writes never on their own, and stale reads refetch when the app returns to the foreground. `createQueryKeys` and idempotency keys.
- **`contracts/openapi.json`**, kept equal to the API by a backend test, and the app's types generated from it with `npm run api:types`. The mobile checks fail when the types are out of date.
- `mobile/.env.example` with `EXPO_PUBLIC_API_URL`. Builds other than development need an HTTPS URL.

### Changed

- The paging schema in OpenAPI is now typed: `limit`, `next_cursor`, `has_more`, and the optional `total`. `total` is still left out unless asked for, and a test now checks that.
- The app's providers include the query client.

## 2026-12-15: P1-18, localization and RTL

On branch `feature/i18n`.

### Added

- **`mobile/src/localization/`** (D-078): i18next with bundled, typed English and Arabic resources, `I18nProvider`, `useLanguage`, and `useLanguageSwitch`. A switch of direction is confirmed, saved, and then reloads the app, or asks the user to reopen it where it can't reload.
- The language and digit style (Western by default, Q-010) in `usePreferencesStore`.
- Formatters for numbers, decimal strings, money with its ISO code, dates, and date-times, in the user's digit style and time zone. Money is never turned into a float.
- `isolateLtr` and `isolateRtl`, and **`LtrText`**, the first shared component, documented in the new `docs/COMPONENT_LIBRARY.md`.
- ESLint rules against hardcoded text in JSX and in text props, with tests.
- The `expo-localization` plugin declares RTL support and the app's locales.

### Changed

- The theme picks the Arabic or Latin fonts from the interface language.
- The startup screen's loading label is translated.
- Tests render through `renderWithProviders`, which wraps the language and the theme.
- D-076 now also records the moderate `glob` advisories in Jest's test tooling, which the runtime audit counts through an optional peer.

## 2026-12-15: P1-17, the theme system

On branch `feature/theme`.

### Added

- **`mobile/src/theme/`** (D-077): the palette, light and dark tokens with status tones and chart series, typography for Latin and Arabic, spacing, radius, elevation, icon sizes, motion, layout, `ThemeProvider`, `useTheme`, `createStyles`, and `useBreakpoint`.
- IBM Plex Sans and IBM Plex Sans Arabic, weights 400–700. The splash screen stays up until they and the saved preferences are loaded.
- The theme preference (`light`, `dark`, `system`) in `usePreferencesStore`, kept in AsyncStorage.
- Organization branding with contrast checks, dark-mode tints, and a fallback to the defaults.
- ESLint rules against raw colours, raw sizes, physical left and right properties, and inline style objects, with tests that lint sample code.
- `SystemBars`, `AppProviders`, and `RootStack`.

### Changed

- Three colours now meet their contrast targets: `borderStrong` in both modes and `green700` (DESIGN_SYSTEM §3).

## 2026-12-15: P1-16, the mobile foundation

On branch `feature/mobile-foundation`.

### Added

- **`mobile/`**: Expo SDK 58, React Native 0.88, TypeScript 6 (strict), and Expo Router, with routes in `app/` and the code in `src/`, imported through `@/` (D-076).
- ESLint (Expo's flat config, Prettier-compatible, warnings fail) with the project's rules: no import cycles, other features only through their `index.ts`, and no `axios` or `fetch` in routes, screens, and components.
- Prettier, Jest with `jest-expo` and React Native Testing Library, and the `lint`, `format`, `format:check`, `typecheck`, and `test` scripts.
- The first route and `StartupScreen`, which shows the app name while the app gets ready.
- `scripts/ci/mobile-checks.sh` and the workflow's `mobile` job. The dependency audit fails on high and critical findings in the runtime dependencies.

## 2026-12-15: P1-15, the command-line tools

On branch `feature/cli`.

### Added

- **`uv run python -m app.cli <command>`** (`backend/app/cli/`, D-075). Values come from environment variables or prompts, and passwords never come from arguments. Exit codes: 0 done, 1 refused, 2 usage error.
  - `bootstrap-admin`: syncs the permissions, creates the first organization if there is none, and creates the first super admin with the `super_admin` role and a `role_assigned` security event. After that it changes nothing: the same email is reported, and another email is refused.
  - `sync-permissions`: brings the catalogue in line with the code and keeps `super_admin` complete.
  - `seed`: the synthetic demo organization `SYN-DEMO`. It holds 2 branches, 6 departments, 2 teams, 7 positions, and 8 people, each with an account and an employee record; 5 of them have roles. It refuses in production and without a super admin, and a second run adds only what is missing.
- `access/services/provisioning.py`: the system-role grant for the bootstrap, and lookups for the seed.
- A boundary test: no module imports `app.cli`.

### Changed

- `setup_logging` takes an optional stream. The command-line tools log to stderr and keep stdout for their result.
- ARCHITECTURE §4: the tools live in `backend/app/cli/`, and `backend/scripts/` keeps the dev-time tooling.

## 2026-12-15: P1-14, settings, flags, policies, and the bootstrap (`settings`)

On branch `feature/settings`.

### Added

- **Feature flags declared in code** (`app/shared/services/configuration.py`, D-074). Each module declares its flags with a default; `module.<id>` gates a whole module. Declared: `module.employees`, `auth.employee_id_login`, `auth.biometric_unlock`.
- **The module check in `RequirePermission`:** a permission of a module that is off in the organization answers `403 module_disabled`, after the grant is found.
- **The `settings` module:**
  - `GET /feature-flags`, `PUT /feature-flags/{key}` (the organization's choice), and `PUT /feature-flags/{key}/deployment-default` (needs `all`).
  - `GET /module-settings` and `PUT /module-settings/{id}`. Platform modules can't be switched off.
  - `GET` and `PUT /password-policy` (step-up) and `GET` and `PUT /branding`.
  - `GET /me/bootstrap`: the profile, the organizations, the active one's permissions with their scopes, its modules, the flags, and the branding.
  - 5 permissions and 10 endpoints. Each organization's configuration is cached in Redis for a minute and cleared after a change.
  - Tables `feature_flags`, `module_settings`, `password_policies`, and `organization_brandings`, all audited. Migration `ed8691d0f36f`, which also seeds the template grants.
- **Per-organization security policies** (`app/shared/services/account_policy.py`): minimum length, composition, history, expiry, lockout, and required MFA. Password rules follow the strictest policy among the account's organizations; MFA follows the organization being acted in.
- **The app-version check** in the middleware: `426 client_upgrade_required` below `CLIENT_MIN_VERSION_IOS` or `CLIENT_MIN_VERSION_ANDROID`, and without the version headers in staging and production.
- **`effective_access`** in `access`: every permission a user holds in an organization, by the resolver's own rules, for the bootstrap.
- **The bootstrap contract** `contracts/bootstrap.schema.json`.

### Changed

- Password rules, history, expiry, and lockout come from the account's policy instead of constants. A new field error, `missing_characters`, reports missing kinds of characters. The request schemas' minimum length is now 10, the lowest a policy may set.
- `employees.interface.login_account` replaces `login_user_id` and also returns the employee's organization, for the `auth.employee_id_login` check.
- The resolver's MFA rule also asks the organization's policy.

### Fixed

- A middleware test assumed every test peer address starts with `198.18.`; peers come from all of 198.18.0.0/15.

### Tests

- 144 `settings` tests: the endpoint matrix, flags (organization and deployment choices, the cache), module switches, the password policy, branding, the bootstrap, its contract, and the policies through real sign-in and the real resolver.
- `access`: `effective_access` matches the resolver over the whole catalogue in 7 layouts.
- `auth`: sign-in and reset by employee code with `auth.employee_id_login` off.
- Kernel: flag declarations, the configuration source, the account policy, the module check, and the app-version check. 1726 tests in total.
- Mutation check: 22 of 22 deliberate bugs caught, after adding a test for the one first missed (the cache being bypassed).

## 2026-12-15: P1-13, the audit trail and security events (`audit`)

On branch `feature/audit`.

### Added

- **The kernel audit writer** (`app/shared/services/audit/`, D-073):
  - A model opts in with `__audit__ = AuditPolicy(...)`. Inserts, updates (changed columns only, before and after), deletes, and delete-orphan cascades are captured from the ORM session, so no service can forget them.
  - Columns named `*_hash` or `*secret*`, and those a policy lists, are recorded as `"[REDACTED]"`. Bookkeeping columns are never recorded, and ignored columns (sign-in counters) make no event.
  - The events are written by the outermost commit, in the same transaction as the change. A savepoint or a transaction that rolls back drops its own events.
  - The actor, the request id, the client IP, and the user agent come from the request context (two new context variables, set by the middleware).
- **Hash chains:** one per organization, plus the deployment chain for accounts and group-wide roles. Each commit locks the chain head and appends `SHA-256(prev_hash ‖ canonical JSON)`. Verification reports the first sequence number in doubt.
- **Append-only storage:** triggers refuse `UPDATE`, `DELETE`, and `TRUNCATE` on `audit_events` and `login_events`, and the application role lost those privileges. On `security_events` only `alerted_at` may change. Migration `bdc562fc2c38`.
- **Security events** (`record_security_event`), with a fixed severity map, written with their audit event and logged to `ems.security` after the commit. Recorded by `auth` (locks, token reuse, password resets), `users` (password changes, MFA changes, recovery codes, suspension, reactivation, unlocking, sessions ended, MFA reset), and `access` (role changes, assignments, revocations).
- **Audited models:** organizations, branches, departments, teams, job positions, employees, accounts, roles, role grants, and role assignments.
- **The `audit` module:** `GET /audit-events` (and `/{id}`), `GET /security-events` (and `/{id}`), `GET /login-events` (and `/{id}`), and `POST /audit-events/actions/verify-chain`, which records a critical `hash_chain_break` when a chain is broken. 3 permissions and 7 endpoints. Readers see their organization's records and the deployment-level records about its members' accounts; narrow scopes see the accounts in reach.
- **Template grants:** `audit.view` for `ceo`, `general_manager`, `hr_manager`, and `finance_manager`; the security events and the login history for `it_admin`; all three for `auditor` and `super_admin`.

### Changed

- `auth` exposes `LoginEvent` and `LoginEventType` through its new `interface.py`.
- Role edits set `updated_at` instead of flagging the row as modified, so an edit that changes nothing records nothing.

### Tests

- 60 kernel audit tests: capture, redaction, savepoints and rollbacks, canonical hashing, seven tampering cases, append-only privileges and triggers (as `ems_app` and as the owner), and eight concurrent commits to one chain.
- 86 `audit` tests: the endpoint matrix, the trail, the chain verification, the security events, and the login history.
- The `auth`, `users`, and `access` tests now also assert the security events their actions record.
- 5 middleware tests for the client context: the address normalized, the user agent cut to 300 characters, both reset after the request. 1511 tests in total.
- Mutation check: 21 of 22 deliberate bugs caught. The 22nd changed dead code, which was then removed.

## 2026-12-15: P1-12, roles, assignments, and data scopes (`access`)

On branch `feature/access`.

### Added

- **The `access` module** (D-072):
  - The permission catalogue (`GET /permissions`), with EN/AR descriptions from each module's locale catalog. `sync_permissions` adds, refreshes, and deprecates rows, and gives `super_admin` every permission.
  - Roles (`/roles`): the group-wide system role and 22 templates, seeded with their Phase 1 grants (PERMISSIONS §5.1), plus each organization's custom roles.
  - Role assignments (`/role-assignments`), to the whole organization, a branch, or a department, with inclusive validity dates. Granting and revoking need step-up, and revoking keeps the record.
  - 7 permissions and 10 endpoints. Migration `43ac4b1313a4`.
- **The permission resolver**, registered with the kernel, so `require_permission` works in the running API. A grant comes from:
  - live assignments;
  - `all` grants from other organizations;
  - the implicit `employee` template for current employees.

  The widest scope wins, and narrow scopes carry a reach anchored to the assignment's place or the caller's own placement.
- **Data scopes in every module:** narrow grants now read their reach in `organizations`, `employees`, `users`, and `access`. Changes need an organization-wide grant (`record_scope`).
- **Organization membership:** current employment or a live assignment. An organization's administrator manages its members; accounts shared with another organization need `all` (amends D-064).
- **SoD-06:** no self-assignment, no widening a role you hold, administration roles only from a super admin, and `all`-scope roles only from an `all` grant.
- **Required MFA by role:** `403 mfa_enrollment_required` until the holder enrolls.
- **Kernel:**
  - `placement_provider` and `membership_queries` registries;
  - `FieldMask` for restricted fields;
  - the request body size limit (`REQUEST_BODY_MAX_BYTES`, default 1 MiB; `413 payload_too_large`).

### Changed

- Permission definitions are bare codes. Their descriptions moved to the module catalogs (`permissions.<code>`).
- Narrow grants used to be refused with `403` on the organization structure and on employees. They now see their reach.
- The test grant table replaces the real resolver when `access` is installed. `access_client` keeps the real one.

### Tests

- 192 `access` tests:
  - the endpoint matrix;
  - the seeded templates against an independent table;
  - the catalogue and sync;
  - the resolver and every data scope through the real resolver;
  - roles and assignments with SoD-06;
  - memberships.
- 26 kernel tests for scopes, masking, and the body size limit. 1358 tests in total.
- Mutation check: all 25 deliberate bugs caught.

## 2026-12-14: P1-11, MFA and step-up

On branch `feature/mfa`.

### Added

- **TOTP MFA** (D-070):
  - `/me/mfa`: status; enrollment with the current password and a first code; ten recovery codes, shown once; new codes; turning MFA off. The last two need step-up.
  - Every change, and every use of a recovery code, emails the user.
- **Sign-in with MFA:** the password step returns a challenge (5 minutes, 5 codes). `POST /auth/mfa/verify` finishes it with a TOTP code (never accepted twice) or a recovery code (used up). Codes are limited to 5 per 5 minutes per user.
- **Step-up** (PERMISSIONS §9):
  - The kernel's `require_recent_authentication`, published as `x-step-up` in OpenAPI.
  - `POST /auth/reauthenticate` with the password or a TOTP code.
  - `POST /me/sessions/actions/end-others`.
- **Administrator reset:** `POST /users/{id}/actions/reset-mfa` (`users.reset_mfa`, step-up) also ends every session.
- **Encryption** (D-069): AES-256-GCM sealing of stored secrets with the `DATA_ENCRYPTION_KEYS` key ring, values bound to their owner. New dependency `cryptography==51.0.1`.
- **Migration:** `fe8757a6db86`: `mfa_factors`, `mfa_recovery_codes`, `auth_mfa_challenges`, `users.mfa_enabled`, `auth_sessions.authenticated_at` and `mfa_verified_at`, and two login-event types.
- **Tests:** 61 new, for 1140 in total, including the RFC 6238 test vectors. A mutation check of 17 deliberate MFA and step-up bugs caught all of them.

### Changed

- Key-ring parsing moved from `config.py` to `app/core/keys.py`.
- `LoginResponse` now carries `mfa_required: false`.

### Fixed

- The secret scan of the history flagged the synthetic test passphrases that P1-10 committed. `.gitleaks.toml` now allowlists exactly those values, and only in module test files (D-071).
- The TOTP drift tests now use a fixed instant instead of the wall clock, and they check that the nearby codes are distinct.

## 2026-12-14: P1-10, password reset and email verification

On branch `feature/password-reset`.

### Added

- **Transactional email** (D-067): `app/shared/services/email.py` composes AR/EN emails from the module catalogs (`emails.<module>.*`), with a plain-text part and an HTML part (right to left in Arabic). It sends them over SMTP after the response. New settings: `SMTP_*`, `EMAIL_FROM_*`, and `EMAIL_LINK_BASE_URL`. Staging and production must use STARTTLS or TLS.
- **Password reset** (D-068):
  - `POST /auth/password-reset/request` (email or employee code) always answers `202`.
  - `POST /auth/password-reset/confirm` sets the password under the full policy, clears a lock and a forced change, ends every session, and sends the password-changed email.
  - The token is single use, lasts 30 minutes, and is stored hashed.
- **Email verification:** `POST /me/email-verification` and `POST /auth/email-verification/confirm`. The token lasts 24 hours, is tied to the address, and is stored hashed. `users.email_verified_at` is cleared when an administrator changes the address.
- **Guessable passwords are refused** (`too_common`) on account creation, change, and reset, using a bundled list, sequence checks, and words from the account's email and name (D-068).
- **Password-changed email** after every change or reset.
- **Login history:** `password_reset_requested` and `password_reset` events.
- **Rate limits:** `auth_sensitive` and `auth_email_token` classes. `RATE_LIMIT_NAMESPACE` separates deployments (or test runs) that share one Redis.
- **Migration:** `723ff266cb65`.
- **CI:** a Mailpit service container. **Tests:** end-to-end email tests through Mailpit's API (`tests/support/mailpit.py`), and 57 new tests for 1079 in total.

### Changed

- Test passwords no longer contain words from the synthetic names ("synthetic"), which the new check refuses.

## 2026-12-14: P1-09, the `users` and `auth` modules

On branch `feature/auth`.

### Added

- **`users` module:**
  - Accounts with Argon2id password hashes, a five-password history, and the lockout state.
  - Administration at `/users`: list, get, create, update; suspend, reactivate, unlock, end sessions. Every endpoint needs a group-wide grant (D-064).
  - Self-service: `GET /me` and `POST /me/password`.
  - 6 permissions.
- **`auth` module:**
  - Sign-in with an email or an employee code (`POST /auth/login`).
  - HS256 access tokens with a key ring.
  - Rotating refresh tokens with reuse detection (`POST /auth/refresh`).
  - Logout, and the user's session list and session ending (`/me/sessions`).
  - Login history.
  - The real authenticator, which every protected route now uses.
- **Lockout and rate limits:**
  - Backoff from the 5th failure and a 15-minute lock at the 10th.
  - Redis sliding-window limits for sign-in, refresh, and password change (D-063).
- **Employees:** `user_id` links an employee to an internal account, at most once per organization (D-062).
- **Authorship:** `created_by_id` and `updated_by_id` on accounts, the structure tables, and employees, stamped from the signed-in user (D-066).
- **Migration:** `afb165f57431`.
- **Kernel:** the session-revoker slot, `group_wide_scope`, the rate limiter, the `password_change_required` error code, and the `incorrect` and `password_reused` field codes.
- **Tests:** 230 new tests, for 1022 in total:
  - 144 `users` tests
  - 65 `auth` tests
  - 4 employee account-link tests
  - 17 kernel tests: rate limiter, authorship, signing-key settings
  - A mutation check of 25 deliberate security bugs, all caught.
- **Dependencies:** `argon2-cffi` 25.1.0 and `pyjwt` 2.15.1 (D-065).
- DECISIONS D-063 to D-066. `.env.example` documents `AUTH_JWT_KEYS`.

### Changed

- `INSTALLED_MODULES` is `users`, `organizations`, `employees`, `auth`.
- Settings validation errors never echo the input (`hide_input_in_errors`).
- The request middleware clears the user and organization context at the start of each request.
- Test support:
  - The header authenticator creates the caller's synthetic account.
  - Each test client has its own peer address.
  - New: `signed_in_client` and fixed synthetic signing keys.
- `DATABASE_SCHEMA.md` §1, §3, §4 (as built), `SECURITY.md` §3, `API_CONVENTIONS.md` §7 and §18, `PERMISSIONS.md` §4.1, `ARCHITECTURE.md` §6.3 and §9, `TESTING.md`, `DEVELOPMENT_ROADMAP.md`, `IMPLEMENTATION_STATUS.md`.

## 2026-12-14: P1-08b, the `employees` module

On branch `feature/employees`, fast-forward merged into `main`.

### Added

- **`employees` module:** the HR-owned basic employee record, with code, AR/EN names, work contacts, placement, direct manager, head and lead flags, dates, and status. 11 endpoints and 5 permissions: the record (list, get, create, update, delete), employment actions (suspend, reinstate, end employment), and the directory (list, entry, reporting line). Migration `2499a9f43182` (D-059).
- **Public interface:** `get_placement`, `manager_chain`, and `report_ids`, for data scopes and approval routing.
- **Usage checks (kernel):** a registry through which higher modules tell lower ones that a record is still in use. Organizations, branches, departments, teams, and positions can't be deactivated while current employees use them (D-058).
- **Advisory locks (kernel):** per-organization transaction locks keep the reporting-line and usage rules true under concurrent requests (D-060).
- **Module boundaries:** a test fails when a module imports another other than through `interface.py` (D-061).
- **Tests:** 207 employees tests and 10 kernel tests, for 792 in total. New helpers in `tests/support/`: `api.py`, `constraints.py`, `locks.py`, `http.module_client`, `access.caller_with`.
- DECISIONS D-058 to D-062.

### Changed

- The shared record helpers moved from `organizations` to `app/shared/services/records.py`, and `set_location` to `app/shared/http.py` (D-061).
- Structure status actions are `activate` and `deactivate` in the services; deactivation also asks the usage checks.
- `organizations` has a public interface (`interface.py`) and lists its usage targets in `usage.py`.
- The tenant-table index checks moved from the organizations tests to `tests/db/test_tenant_tables.py`.
- `DATABASE_SCHEMA.md` §3 (employees as built), `ARCHITECTURE.md` §6.3–§6.6, `API_CONVENTIONS.md` §7, `PERMISSIONS.md` §4.1, `TESTING.md`, `DEVELOPMENT_ROADMAP.md` (P1-08b, P1-09, P1-12), `IMPLEMENTATION_STATUS.md`.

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
