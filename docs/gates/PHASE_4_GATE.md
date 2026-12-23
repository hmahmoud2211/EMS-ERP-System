# Phase 4 Gate Report: CRM, Sales, Tenders, and Contracts

> **Status:** **Signed off by the owner on 2026-12-23 (§7).** Every acceptance criterion in DEVELOPMENT_ROADMAP §7 is met, with the evidence below. The four Phase 4 modules are on by default, and Phase 5 may start. The owner kept the accepted advisories (§6); the other open items stay open.
> **Date:** 2026-12-23 · **Item:** P4-12, on branch `chore/phase-4-gate`
> **Related:** [DEVELOPMENT_ROADMAP.md](../DEVELOPMENT_ROADMAP.md) §7 · [IMPLEMENTATION_STATUS.md](../IMPLEMENTATION_STATUS.md) · [BUSINESS_WORKFLOWS.md](../BUSINESS_WORKFLOWS.md) §2 · [PERMISSIONS.md](../PERMISSIONS.md) · [DECISIONS.md](../DECISIONS.md) D-121 to D-133
> **Data:** every person, company, number, and account shown here is synthetic and labelled as such.

---

## 1. What Phase 4 Delivered

All twelve Phase 4 items (P4-01 to P4-12) are done.

- **Customers:** companies and individuals with their segment, account manager, contacts, and satisfaction ratings. A customer entered twice is asked about first. Many can be imported from a file that is checked before anything is written.
- **Leads and the pipeline:** lead sources, leads qualified into a customer, a contact, and an opportunity in one step; stages that the organization sets up, each mapped to open, won, or lost; the reasons for losing; and activities with reminders. In the app, the pipeline is a board, a list, and a calendar.
- **Documents of a record:** library documents linked to customers, opportunities, tenders, and contracts, with their versions and confidentiality.
- **Quotations:** a bill of quantities in sections, with costs, margin, and a discount; revisions that can't change once approved; approval through the engine, where whoever prepared it can't approve it; the customer's answer; and a branded PDF in Arabic and English.
- **Tenders:** RFQs, RFPs, and public and private tenders, with deadlines and reminders, technical and commercial offers, submission, and award.
- **Contracts:** made once from an accepted quotation or an awarded tender, approved through the engine, and signed; with milestones, the advance payment, retention, guarantees, warranty, amendments, and variation orders.
- **On Home:** the pipeline, follow-ups, and the quotations waiting for an answer.
- **Nothing statutory is built in.** No tax rate is proposed: whoever prepares a quotation enters it (Q-004).

## 2. Acceptance Criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Pipeline stages are configurable, and each is mapped to open, won, or lost | **Met** | §2.1 |
| 2 | An approved quotation revision can't change, and a new revision keeps the history | **Met** | §2.2 |
| 3 | The bilingual, branded quotation PDF renders Arabic correctly (R-006) | **Met** | §2.3 |
| 4 | A quotation becomes one contract at most, only once it is approved and accepted, and the contract is approved too (Workflow A, steps 1 to 7) | **Met** | §2.4 |
| 5 | Costs and margins are shown only with their permission, and never in a customer's document | **Met** | §2.5 |
| 6 | Whoever prepared a quotation can't approve it (SoD-07) | **Met** | §2.6 |
| 7 | The module definition of done holds for every module: permissions, isolation, green checks, the simulator, docs | **Met** | §2.7, §3, §5 |
| 8 | The owner has signed off | **Met** (2026-12-23) | §7 |

**The whole way through, as one test:** `tests/workflows/test_sales_to_contract.py` follows Workflow A, steps 1 to 7 (BUSINESS_WORKFLOWS §2), over the API, as the people would. A sales engineer qualifies a lead and prices a quotation, which can't become a contract yet. Their sales manager approves it; the engineer can't. The approved revision is locked, sent, and accepted, and the opportunity is moved to won. The quotation becomes a contract once, with the value it agreed. The general manager approves the contract, and it is signed and active.

Unless a path is given, the tests below are in the module's own `tests/` folder under `backend/app/modules/`, and the app's under `mobile/src/`.

### 2.1 Pipeline Stages

| Requirement | Test |
|---|---|
| The organization starts with the default pipeline, and adds, orders, and retires stages | `crm/test_stages_api.py::test_starts_with_the_default_pipeline`, `::test_a_new_stage_goes_after_those_of_its_outcome`, and `::test_puts_the_stages_in_another_order` |
| Each stage is open, won, or lost, and its probability follows that | `test_stages_api.py::test_how_probable_a_stage_is_follows_its_outcome` |
| One stage of each outcome stays in use, and so does a stage that holds opportunities | `::test_one_stage_of_each_outcome_stays_in_use` and `::test_a_stage_with_open_opportunities_stays_in_use` |
| An opportunity moves through them and keeps every step; losing needs a reason | `crm/test_opportunities_api.py::test_moves_through_the_pipeline_and_keeps_every_step` and `::test_losing_one_needs_a_reason_and_nothing_else_has_one` |
| Nothing moves into a stage while it goes out of use | `crm/test_concurrency.py::test_nothing_moves_into_a_stage_that_goes_out_of_use` |
| In the app, the stages are set up, and the board shows them | `features/crm/tests/setUp.test.tsx`; `features/crm/tests/pipeline.test.tsx` |

### 2.2 Revisions

| Requirement | Test |
|---|---|
| An approved revision changes no more: `409 sales.revision_locked` | `sales/test_approval_api.py::test_an_approved_revision_changes_no_more`; in the workflow test, too |
| The bill changes only while the revision is a draft or returned | `sales/test_boq_api.py::test_the_bill_changes_only_while_the_revision_is_a_draft_or_returned` |
| A new revision copies the current one, which stays as it was | `sales/test_quotations_api.py::test_a_new_revision_copies_the_current_one_which_stays_as_it_was` |
| A revision that was turned down keeps its status; no new one while one is worked on or accepted | `::test_a_revision_that_was_turned_down_keeps_its_status` and `::test_no_new_revision_while_one_is_worked_on_or_accepted` |
| In the app, revisions are listed and compared with the latest, each difference marked | `features/sales/tests/revisions.test.tsx` |

### 2.3 The Quotation's PDF

| Requirement | Test |
|---|---|
| What the customer reads is in their language, and escaped | `sales/test_document.py::test_what_the_customer_reads_is_in_their_language_and_escaped` |
| An approved revision keeps one PDF in each language, and a draft is marked as one | `sales/test_pdf_api.py::test_an_approved_revision_keeps_one_pdf_in_each_language`; `test_document.py::test_a_revision_before_its_approval_says_it_is_a_draft` |
| The organization's logo is on it | `test_pdf_api.py::test_the_organizations_logo_is_on_it` |

The pages below are the walk-through's quotations (§3), made through the API by the sales manager and drawn as pictures: an English one in English, and an Arabic one in Arabic. The Arabic page reads from right to left, with its numbers, dates, and the quotation's number in the right order.

| English | Arabic |
|---|---|
| <img src="phase-4/quotation-en.jpg" width="380" alt="The quotation's PDF in English"> | <img src="phase-4/quotation-ar.jpg" width="380" alt="The quotation's PDF in Arabic"> |

### 2.4 From a Quotation to One Contract

| Requirement | Test |
|---|---|
| Only an accepted quotation, or an awarded tender, becomes a contract | `contracts/test_contracts_api.py::test_converts_only_what_was_agreed`; in the workflow test, before the approval |
| It copies what was agreed | `test_contracts_api.py::test_converts_an_accepted_quotation_with_what_it_agreed` and `::test_converts_an_awarded_tender_for_the_value_it_won` |
| Each becomes one contract: `409 contracts.already_converted` | `test_contracts_api.py::test_each_source_becomes_one_contract` |
| Twice at the same moment, it still becomes one; the database refuses the second | `contracts/test_concurrency.py::test_a_quotation_converted_twice_at_once_becomes_one_contract` (added by the gate) |
| The contract is approved through its workflow, by somebody other than its owner, and then signed | `contracts/test_approval_api.py::test_is_approved_through_its_workflow_by_somebody_else`, `::test_the_owner_does_not_approve_it`, and `::test_is_signed_completed_and_its_warranty_runs` |
| It goes for approval only with its days and milestones that come to its value | `test_approval_api.py::test_goes_for_approval_with_its_dates_and_balanced_milestones` |
| In the app, the contract is sent for approval and signed with a key | `features/contracts/tests/contracts.test.tsx` |

### 2.5 Costs and Margins

| Requirement | Test |
|---|---|
| Costs come and go with `sales.quotations.cost_view` | `sales/test_boq_api.py::test_costs_come_and_go_with_cost_view`; `sales/test_scopes.py::test_costs_show_only_where_cost_view_reaches` |
| A contract's figures only for whoever may see them | `contracts/test_contracts_api.py::test_figures_show_only_to_those_who_may_see_them` |
| No cost or margin reaches the customer's document, in either language | `sales/test_document.py::test_costs_and_margins_never_reach_the_document` |
| In the app, costs are shown only where the API sent them, and never sent by whoever may not see them | `features/sales/tests/quotations.test.tsx`: "offers only what the API says the user may, and hides costs it left out"; `builder.test.tsx`: "never sends a cost from whoever may not see costs" |

### 2.6 Separation of Duties (SoD-07)

| Requirement | Test |
|---|---|
| Neither whoever sends a quotation nor its owner approves it | `sales/test_approval_api.py::test_neither_whoever_sends_it_nor_its_owner_approves_it` and `::test_an_owner_who_sends_their_own_does_not_approve_it` |
| The same for a contract | `contracts/test_approval_api.py::test_the_owner_does_not_approve_it` |
| In the workflow, the engineer who prepared it isn't among its approvers | `tests/workflows/test_sales_to_contract.py` |

### 2.7 Permissions and Isolation

- **Each module has its matrix:** `test_access_matrix.py` in `crm`, `sales`, `tenders`, and `contracts`. It covers every route the module declares; a route without an entry fails the test.
- **It tries each route** without signing in, without the permission, in an organization the caller doesn't belong to, with another organization's record, and with a grant that reaches only some people's records, which make somebody else's record look missing.
- **Narrow grants:** `test_scopes.py` in each of the four modules: a sales engineer works on their own records.
- **Records at the same moment:** `crm/test_concurrency.py`, and now `contracts/test_concurrency.py`.

## 3. Simulator Walk-Through

**Environment**

| Part | What ran |
|---|---|
| Device | iPhone 17 simulator, iOS 27.2 |
| App | Expo Go, with Metro |
| API | uvicorn, the Celery worker, and beat, on a database and a bucket made for the walk-through and dropped afterwards |
| Services | PostgreSQL, Redis, MinIO, and Mailpit from Docker Compose |
| Accounts | `sales.engineer@`, `sales.manager@`, and `general.manager@ems-demo.example`, the seed's synthetic sales team; the general manager with two-step verification, which the role requires |
| Organization | `SYN-DEMO`, with the four modules switched on and one synthetic lead for each pass |

It was driven as in the earlier gates (D-097): temporary code in a copy of the app, never committed, pressed the screens' own buttons and typed into their own fields, found by the labels a screen reader would use.

**Each pass**

1. The **sales engineer** sees Home, qualifies a lead into a customer and an opportunity, prices a quotation with a section and a line, sees its cost and margin, and sends it for approval.
2. The **sales manager**, who is the engineer's manager, finds it in the notifications and approves it. They send it, write down that the customer accepted it, and move the opportunity to won.
3. The sales manager makes a contract from it, in their own charge, adds two milestones that come to its value, and sends it for approval. A sales engineer can't make contracts (PERMISSIONS §6.3).
4. The **general manager** approves the contract.
5. The sales manager signs it, and it is active. The engineer, who isn't in charge of it, opens it and is told it isn't there; then their Home again.
6. The sales manager imports two customers with three contacts: first from a file with three problems, then from the corrected one.

| Step | English, light | English, dark | Arabic, light | Arabic, dark |
|---|---|---|---|---|
| The engineer's Home: the pipeline and quotations | <img src="phase-4/en-light-01-home-figures.jpg" width="160" alt="The engineer's Home: the pipeline and quotations, English, light"> | <img src="phase-4/en-dark-01-home-figures.jpg" width="160" alt="The engineer's Home: the pipeline and quotations, English, dark"> | <img src="phase-4/ar-light-01-home-figures.jpg" width="160" alt="The engineer's Home: the pipeline and quotations, Arabic, light"> | <img src="phase-4/ar-dark-01-home-figures.jpg" width="160" alt="The engineer's Home: the pipeline and quotations, Arabic, dark"> |
| Qualifying a lead | <img src="phase-4/en-light-02-qualify.jpg" width="160" alt="Qualifying a lead, English, light"> | <img src="phase-4/en-dark-02-qualify.jpg" width="160" alt="Qualifying a lead, English, dark"> | <img src="phase-4/ar-light-02-qualify.jpg" width="160" alt="Qualifying a lead, Arabic, light"> | <img src="phase-4/ar-dark-02-qualify.jpg" width="160" alt="Qualifying a lead, Arabic, dark"> |
| A line of the bill of quantities | <img src="phase-4/en-light-03-line.jpg" width="160" alt="A line of the bill of quantities, English, light"> | <img src="phase-4/en-dark-03-line.jpg" width="160" alt="A line of the bill of quantities, English, dark"> | <img src="phase-4/ar-light-03-line.jpg" width="160" alt="A line of the bill of quantities, Arabic, light"> | <img src="phase-4/ar-dark-03-line.jpg" width="160" alt="A line of the bill of quantities, Arabic, dark"> |
| The quotation: cost and margin, for the engineer | <img src="phase-4/en-light-04-quotation-figures.jpg" width="160" alt="The quotation: cost and margin, for the engineer, English, light"> | <img src="phase-4/en-dark-04-quotation-figures.jpg" width="160" alt="The quotation: cost and margin, for the engineer, English, dark"> | <img src="phase-4/ar-light-04-quotation-figures.jpg" width="160" alt="The quotation: cost and margin, for the engineer, Arabic, light"> | <img src="phase-4/ar-dark-04-quotation-figures.jpg" width="160" alt="The quotation: cost and margin, for the engineer, Arabic, dark"> |
| The sales manager decides | <img src="phase-4/en-light-05-decide-quotation.jpg" width="160" alt="The sales manager decides, English, light"> | <img src="phase-4/en-dark-05-decide-quotation.jpg" width="160" alt="The sales manager decides, English, dark"> | <img src="phase-4/ar-light-05-decide-quotation.jpg" width="160" alt="The sales manager decides, Arabic, light"> | <img src="phase-4/ar-dark-05-decide-quotation.jpg" width="160" alt="The sales manager decides, Arabic, dark"> |
| The customer's answer | <img src="phase-4/en-light-06-record-accepted.jpg" width="160" alt="The customer's answer, English, light"> | <img src="phase-4/en-dark-06-record-accepted.jpg" width="160" alt="The customer's answer, English, dark"> | <img src="phase-4/ar-light-06-record-accepted.jpg" width="160" alt="The customer's answer, Arabic, light"> | <img src="phase-4/ar-dark-06-record-accepted.jpg" width="160" alt="The customer's answer, Arabic, dark"> |
| The opportunity, moved to won | <img src="phase-4/en-light-07-won.jpg" width="160" alt="The opportunity, moved to won, English, light"> | <img src="phase-4/en-dark-07-won.jpg" width="160" alt="The opportunity, moved to won, English, dark"> | <img src="phase-4/ar-light-07-won.jpg" width="160" alt="The opportunity, moved to won, Arabic, light"> | <img src="phase-4/ar-dark-07-won.jpg" width="160" alt="The opportunity, moved to won, Arabic, dark"> |
| Making the contract | <img src="phase-4/en-light-08-make-contract.jpg" width="160" alt="Making the contract, English, light"> | <img src="phase-4/en-dark-08-make-contract.jpg" width="160" alt="Making the contract, English, dark"> | <img src="phase-4/ar-light-08-make-contract.jpg" width="160" alt="Making the contract, Arabic, light"> | <img src="phase-4/ar-dark-08-make-contract.jpg" width="160" alt="Making the contract, Arabic, dark"> |
| Its milestones and margin | <img src="phase-4/en-light-09-contract-milestones.jpg" width="160" alt="Its milestones and margin, English, light"> | <img src="phase-4/en-dark-09-contract-milestones.jpg" width="160" alt="Its milestones and margin, English, dark"> | <img src="phase-4/ar-light-09-contract-milestones.jpg" width="160" alt="Its milestones and margin, Arabic, light"> | <img src="phase-4/ar-dark-09-contract-milestones.jpg" width="160" alt="Its milestones and margin, Arabic, dark"> |
| The general manager decides | <img src="phase-4/en-light-10-decide-contract.jpg" width="160" alt="The general manager decides, English, light"> | <img src="phase-4/en-dark-10-decide-contract.jpg" width="160" alt="The general manager decides, English, dark"> | <img src="phase-4/ar-light-10-decide-contract.jpg" width="160" alt="The general manager decides, Arabic, light"> | <img src="phase-4/ar-dark-10-decide-contract.jpg" width="160" alt="The general manager decides, Arabic, dark"> |
| Signed: active | <img src="phase-4/en-light-11-signed.jpg" width="160" alt="Signed: active, English, light"> | <img src="phase-4/en-dark-11-signed.jpg" width="160" alt="Signed: active, English, dark"> | <img src="phase-4/ar-light-11-signed.jpg" width="160" alt="Signed: active, Arabic, light"> | <img src="phase-4/ar-dark-11-signed.jpg" width="160" alt="Signed: active, Arabic, dark"> |
| Not the engineer's: not found | <img src="phase-4/en-light-12-engineer-sees-contract.jpg" width="160" alt="Not the engineer's: not found, English, light"> | <img src="phase-4/en-dark-12-engineer-sees-contract.jpg" width="160" alt="Not the engineer's: not found, English, dark"> | <img src="phase-4/ar-light-12-engineer-sees-contract.jpg" width="160" alt="Not the engineer's: not found, Arabic, light"> | <img src="phase-4/ar-dark-12-engineer-sees-contract.jpg" width="160" alt="Not the engineer's: not found, Arabic, dark"> |
| Importing customers: the file's problems | <img src="phase-4/en-light-13-import-problems.jpg" width="160" alt="Importing customers: the file's problems, English, light"> | <img src="phase-4/en-dark-13-import-problems.jpg" width="160" alt="Importing customers: the file's problems, English, dark"> | <img src="phase-4/ar-light-13-import-problems.jpg" width="160" alt="Importing customers: the file's problems, Arabic, light"> | <img src="phase-4/ar-dark-13-import-problems.jpg" width="160" alt="Importing customers: the file's problems, Arabic, dark"> |
| Imported | <img src="phase-4/en-light-14-imported.jpg" width="160" alt="Imported, English, light"> | <img src="phase-4/en-dark-14-imported.jpg" width="160" alt="Imported, English, dark"> | <img src="phase-4/ar-light-14-imported.jpg" width="160" alt="Imported, Arabic, light"> | <img src="phase-4/ar-dark-14-imported.jpg" width="160" alt="Imported, Arabic, dark"> |

## 4. Found During the Gate

Looking at the app on a device found one defect, which is fixed with a test. The gate also added one test. The full runs (§5) found two tests that had fallen behind the phase, and four new advisories in dependencies, published since the packages were last locked.

1. **Fixed: a record one can't open.** A sales engineer who opened a contract in somebody else's charge was told "Something went wrong" and offered "Try again", which can't help: the API keeps such a record from them as if it weren't there (PERMISSIONS §6.3). Any record that isn't there now says "Not found", without the retry, in both languages (`6c20d1b`). The English pictures of that step and of Home were taken again afterwards.
2. **Added: a race.** Each quotation becomes one contract at most, and a test showed it one at a time. The database refuses a second one too, and a new test now converts the same quotation twice at the same moment: one contract, and a `409` for the other. Without the database's answer turned into that `409`, the test fails (`29f39f9`).
3. **Fixed: the role templates' test didn't know tenders or contracts.** P4-08 and P4-09 seeded their grants as the role matrix says (PERMISSIONS §6.3), but the test that holds every template's grants wasn't told, and each item ran only its own modules' tests. The table now has both columns, written out from §6.3 (`e58fb39`).
4. **Fixed: a search test used a tender as a record with no page.** Tenders got their page in P4-08. The test now uses a kind of record from a newer API, which no phase will give a page (`224a9d7`).
5. **Accepted for now: one Pillow advisory** (CVE-2026-137940), a crash in `ImageMath` on a crafted TIFF. There is no fixed Pillow yet, nothing here calls `ImageMath`, and uploads open only JPEG, PNG, and WebP. The backend's audit lets this one through by its id until a fix is released (`5e590e7`, D-133).
6. **Accepted for now: three high npm advisories,** in `plist` (Expo's build-time config tooling) and `domutils` (react-native-svg's CSS entry, which the app never imports). npm's only fix is a downgrade to Expo 52. `npm audit` can't leave out one advisory, so a small script with self-tests now reads its report and fails on any other high or critical one (`36067bb`, D-133). The owner kept both acceptances when signing off (§7).

**Recorded, not changed**

- **A new quotation's currency is chosen each time.** A customer has the currency it is usually quoted in, but the form doesn't take it, nor the organization's own currency when the customer has none. Defaulting to them would need the API to say the organization's currency, so it is left as a question (§6).
- **An approval's page is titled by its request type** ("Synthetic quotation", the seed's name for it), not by the quotation's own title. The number and a link to the quotation are on it.
- **A person's name on a record is the account's name,** such as who is in charge, and is the same in both languages, while the pickers show the employee's name in the user's language ("Synthetic Sales Manager" on the contract, "مدير مبيعات تجريبي" when choosing).
- **The sales engineer doesn't see a contract that somebody else is in charge of,** even one made from their own quotation. That is the role matrix (contracts: their own only, PERMISSIONS §6.3). In the walk-through the sales manager put themselves in charge when making it. Left as it comes, the quotation's owner stays in charge, and sees it.

## 5. Checks

Run on 2026-12-23 on branch `chore/phase-4-gate`. The backend suite ran on commit `6c20d1b`, after the corrections of the walk-through; the app and repository checks on `36067bb`, after those of the full runs. Only documents have changed since.

| Check | Result |
|---|---|
| `scripts/ci/backend-checks.sh` | Ruff lint and format, mypy strict (1,623 files), one migration head, `alembic upgrade head` and `alembic check` pass. **pytest ran 9,404 tests against PostgreSQL, Redis, Mailpit, and MinIO: 9,403 passed and one failed,** the role templates' test (§4, item 3). After it was corrected, its file passed (3 tests); the whole suite, 72 minutes, wasn't run again, as nothing else changed. pytest hung at the interpreter's exit after its summary, as it has before, and was stopped. `pip-audit` then ran by itself: no known vulnerabilities, one ignored (§4, item 5). |
| The steps of `scripts/ci/mobile-checks.sh` | Pass: ESLint with no warnings, Prettier, TypeScript strict, the API types against the contract, **2,111 Jest tests in 184 suites** (the first run failed one, §4 item 4), and the audit gate: no blocking findings, three accepted (§4, item 6). They ran on the packages already installed, with two Jest workers, to spare the computer. |
| `scripts/ci/repository-checks.sh` | Passes: the scripts' **35 self-tests**; **3,571 files checked, 0 errors and 0 warnings**, so no screen is over 150 lines; gitleaks finds no leaks in 443 commits |
| Deliberate bugs | Put into each item's code one at a time, before its branch was finished; the numbers are in IMPLEMENTATION_STATUS. The gate's race test failed three times out of three with the service's check and the database's answer taken out. |

## 6. Open Items for the Owner

None of these blocks the gate's criteria. Each has an answer built in today, named below; an answer that differs is a small change unless it says otherwise.

**Who sees and does what**

| Question | What happens today |
|---|---|
| Does whoever sees a record read its internal documents, without a grant over the library? (D-125) | Yes. Otherwise a sales engineer would need `documents.view`. |
| Does a sales engineer prepare tenders without handing them in? (D-129) | Yes. The general manager and the chief executive hand them in. |
| Does the sales manager manage contracts and their variations until engineering projects take them over? (D-130) | Yes. A sales engineer sees their own contracts only. |

**The checks**

| Question | What happens today |
|---|---|
| May the dependency audits accept advisories that are out of the app's reach and have no fix but a downgrade? (§4, items 5 and 6; D-133) | Yes, four, each by its id: one in Pillow, three in npm packages under Expo and react-native-svg. Any other high or critical advisory fails the checks, and an accepted one that is fixed is named for removal. **Answered by the owner at sign-off: keep them.** |

**How a sale moves**

| Question | What happens today |
|---|---|
| Does every line need its cost before approval? (D-126) | Yes |
| Should accepting a quotation, or winning a tender, move the opportunity to won? (D-126, D-129) | No. It is moved in the CRM, as in the walk-through. |
| May an answer given in time be written down after the quotation expired? (D-126) | Yes |
| May a tender be handed in after its submission deadline? (D-129) | No |
| Is a contract's value before tax, with tax added on invoices? (D-130) | Yes, in Phase 7 |
| Does a reduction take off the last milestones first? (D-130) | Yes |
| Should a new quotation's currency default to the customer's, or else the organization's? (§4) | It is chosen each time |

**Data**

| Question | What happens today |
|---|---|
| Q-013: what form is EMS's customer list in? (D-132) | A CSV file with a row for each contact, which the app explains and checks |

**The web admin app (Q-017)**

The review the roadmap asked for at this gate. Four phases in, every screen built works on a phone, including the bill of quantities (section by section, with its totals pinned), the role permission editor, the form designer, and the approval workflows' step editor (SCREEN_INVENTORY §6). Nothing in Phases 1 to 4 needed a wider screen to be usable.

**Recommendation:** keep the web app deferred (D-012), and review again at the Phase 6 gate, before the finance phase. Journals, bank reconciliation, period close, and wide financial reports are where a phone is weakest (R-003). The API stays client-agnostic, so a web app can be added then without changing it. Starting one is the owner's decision, and isn't part of this gate.

**Carried over**

| Item | What is needed |
|---|---|
| From Phase 3 | The answers in [its report](PHASE_3_GATE.md), §6 |
| From Phase 2 | The answers in [its report](PHASE_2_GATE.md), §6: Q-018 (push), Q-003 (chart of accounts), Q-006, Q-007, Q-032, and the rest listed there |
| From Phase 1 | D-085 (biometric unlock), the app identifiers, the GitHub repository for CI, a review of the Arabic by a native speaker, and the folder's name (R-013) |
| Real devices | As before; and the quotation's PDF opened on a phone in each language |

## 7. Sign-Off

| Role | Name | Date | Decision |
|---|---|---|---|
| Owner | The owner | 2026-12-23 | Signed off; the advisories kept |

The owner's words: "Phase 4 signed off, keep the advisories".

Signing off meant three things: Phase 4 is accepted, its four modules (`crm`, `sales`, `tenders`, and `contracts`) are switched on by default (they were off until their phase passed, MODULE_REGISTRY §5), and Phase 5 may start. Of the questions in §6, only the advisories were answered: they stay accepted. The others keep today's answers.
