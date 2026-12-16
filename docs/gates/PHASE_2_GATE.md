# Phase 2 Gate Report: Shared Business Infrastructure

> **Status:** **Signed off by the owner on 2026-12-16.** Every acceptance criterion in DEVELOPMENT_ROADMAP §5 is met, with the evidence below. The six Phase 2 modules are on by default, and Phase 3 has started. The open items in §6 stay open.
> **Date:** 2026-12-16 · **Item:** P2-11, on branch `chore/phase-2-gate`
> **Related:** [DEVELOPMENT_ROADMAP.md](../DEVELOPMENT_ROADMAP.md) §5 · [IMPLEMENTATION_STATUS.md](../IMPLEMENTATION_STATUS.md) · [ACCOUNTING_RULES.md](../ACCOUNTING_RULES.md) §1 · [SECURITY.md](../SECURITY.md) · [DECISIONS.md](../DECISIONS.md) D-087 to D-098
> **Data:** every record and account shown here is synthetic and labelled as such.

---

## 1. What Phase 2 Delivered

All eleven Phase 2 items (P2-01 to P2-11) are done.

- **Behind the scenes:** events that are never lost (the outbox), a background worker with scheduled jobs, requests that can be repeated safely, and document numbers without gaps.
- **Approvals:** workflows that administrators set up: one step after another, side by side, or only when a condition holds; delegation, escalation, returns. One engine serves every module to come.
- **Requests:** request types with forms that administrators design, files included.
- **Notifications:** in the app, at once while it is open, and by email. Push is built and stays off until a gateway is chosen (Q-018).
- **Documents:** folders, versions, approval, confidentiality, expiry, and retention.
- **Calendar:** events with invitations and reminders, work calendars, and public holidays.
- **Search** through everything the user may open, in Arabic and English.
- **Finance structures:** the chart of accounts, journals, fiscal years with periods that lock, exchange rates, and a double-entry ledger that other modules will post to.
- **Mobile app:** the screens for all of it, for everyone and for administrators.

## 2. Acceptance Criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | One configurable workflow routes at least 3 request types: sequential, parallel, conditional on amount, with delegation, escalation, and returns. Each request keeps the version it was sent under. | **Met** | §2.1 |
| 2 | Self-approval is rejected, and every approval action is audited | **Met** | §2.2 |
| 3 | Notifications are de-duplicated per event and recipient. Push and email previews hold no restricted data. | **Met** | §2.3 |
| 4 | Uploaded files are type-sniffed and size-limited. Access goes only through short-lived URLs, and is logged. | **Met** | §2.4 |
| 5 | Posting invariants I-1 to I-10 are tested, including concurrent duplicate posting | **Met** | §2.5 |
| 6 | Permissions on every endpoint, with a permission-denied test and a cross-organization isolation test | **Met** | §2.6 |
| 7 | The migrations: from an empty database to one head, without drift | **Met** | `tests/db/test_migrations.py`; `scripts/ci/backend-checks.sh` |
| 8 | On the iOS simulator against the real API, in English and Arabic, light and dark, with screenshots | **Met** | §3. Driven by temporary code, not by taps (D-097). |
| 9 | No screen is over 150 lines. Lint, type checks, and tests are green for backend and mobile. | **Met** | §5 |
| 10 | Docs are updated, and the owner has signed off | Docs: **met**. Sign-off: **pending** | §6 and §7 |

The tests named in §2.1 to §2.6, with the rest of their modules, are 3,737 of the 5,086 that passed in the full run of §5.

### 2.1 One Workflow, Three Request Types

`approvals/tests/test_request_routing.py` is written as this criterion, and acts over HTTP as the people would.

| Requirement | Test |
|---|---|
| Three types through one workflow: the manager; then two approvers side by side, for purchases only; then the director, above EGP 10,000; a deputy who decides purchases, and only purchases, on the manager's behalf; a request returned, changed, and sent again | `test_one_workflow_routes_three_request_types` |
| An overdue step goes to the manager's own manager | `test_an_overdue_first_step_escalates_to_the_managers_manager` |
| A workflow published meanwhile doesn't change a request already sent | `test_each_request_keeps_the_workflow_version_it_was_submitted_under` |

The engine's own rules are in `test_engine.py`, `test_routing.py`, `test_conditions.py`, `test_escalation.py`, and `test_concurrency.py` beside it.

### 2.2 Self-Approval and the Audit Trail

| Requirement | Test |
|---|---|
| A requester never decides their own request, not even as somebody's deputy | `approvals/tests/test_tasks_api.py::test_the_requester_never_decides_even_as_a_delegate` |
| Nor whoever prepared the record, however the step finds its approvers | `approvals/tests/test_routing.py::test_the_requester_and_the_preparer_never_approve` |
| Nor whoever uploaded the version of a document, or its correction | `documents/tests/test_approval_api.py::test_whoever_uploaded_the_version_cannot_approve_it` and `::test_whoever_uploads_the_correction_cannot_approve_it` |
| Whoever prepared a journal entry doesn't post it above the organization's amount | `finance/tests/test_posting_api.py::test_whoever_prepared_an_entry_posts_it_only_up_to_the_amount` |
| All ten kinds of approval action leave one audit event each, naming who acted | `approvals/tests/test_audit.py::test_every_approval_action_is_audited` (new at this gate) |

The trail itself can't be changed (Phase 1 gate, §2.3). Since this gate, every chain is also checked each night: `audit/tests/test_verification.py`.

### 2.3 Notifications

| Requirement | Test |
|---|---|
| One notification per event and person | `notifications/tests/test_recorder.py::test_each_recipient_gets_one_notification` |
| The same event delivered again adds nothing | `test_recorder.py::test_delivering_an_event_again_adds_nothing` |
| The database refuses a second one | `test_schema.py::test_one_notification_per_event_type_and_recipient` |
| A preview never holds a value, for every type that is installed, in both languages | `test_messages.py::test_every_installed_type_has_texts_and_its_preview_names_nothing` |
| An email holds the preview and a link only; a push, the preview only | `test_delivery.py::test_an_email_shows_the_preview_and_a_link_only` and `::test_push_reaches_the_users_live_devices_with_the_preview_only` |

### 2.4 Files

| Requirement | Test |
|---|---|
| The content must be what it says it is | `tests/shared/files/test_inspection.py::test_refuses_a_file_of_another_type`, with macros, scripts, and oversized archives and images refused in the same file; over the API, `documents/tests/test_files_api.py::test_refuses_content_that_is_not_what_was_declared` |
| A size limit for each kind of file | `tests/shared/files/test_registry.py::test_the_size_limit_follows_the_category`; `test_uploads.py::test_what_may_not_be_uploaded_gets_no_url` and `::test_bytes_of_another_size_are_refused` |
| Links last five minutes | `tests/integrations/test_object_storage.py` (the signed URL's own expiry) and `tests/shared/files/test_downloads.py` |
| Who may open a file is decided by the record it belongs to | `test_downloads.py::test_a_records_rules_decide_even_for_the_uploader`; `test_files_api.py::test_a_confidential_documents_file_is_closed_with_it` |
| Every link handed out is recorded | `test_downloads.py::test_every_url_handed_out_is_recorded` |

### 2.5 Posting Invariants

All in `finance/tests/` unless a path is given. The numbers are those of ACCOUNTING_RULES §1.

| Invariant | Tests |
|---|---|
| I-1 Balanced | `test_posting_api.py::test_an_entry_must_balance` and `::test_every_posted_line_adds_up_to_nothing`; in the database, `test_ledger_guards.py::test_a_posted_entry_balances` |
| I-2 One side per line | `test_schema.py::test_what_a_line_may_say`; `test_interface.py::test_a_side_is_never_negative` |
| I-3 No floats | `tests/shared/test_money.py::test_a_number_that_went_through_a_float_is_refused`; `test_drafts_api.py::test_refuses_a_line_that_makes_no_sense` (an amount sent as a number); `test_conversion.py::test_large_amounts_lose_nothing` |
| I-4 Posted entries never change | `test_ledger_guards.py::test_a_posted_entry_never_changes`, `::test_the_lines_of_a_posted_entry_never_change`, and `::test_not_even_the_owner_empties_the_ledger`; corrections in `test_reversal_api.py` |
| I-5 No posting into a locked period | `test_posting_api.py::test_nothing_is_posted_into_a_period_that_is_not_open`; `test_concurrency.py::test_locking_a_period_waits_for_an_entry_being_posted_into_it` and `::test_an_entry_waits_for_a_period_being_locked` |
| I-6 A document is posted once | `test_interface.py::test_the_same_document_is_posted_once`; at the same moment, `test_concurrency.py::test_a_document_posted_twice_at_once_has_one_entry` |
| I-7 The document and its posting together or not at all | `test_interface.py::test_posting_never_commits` |
| I-8 Only accounts that take entries, in their currency | `test_drafts_api.py::test_a_line_uses_an_account_that_takes_it`; again when posting, `test_posting_api.py::test_what_the_lines_name_is_checked_again` |
| I-9 The dimensions a posting needs | `test_interface.py::test_a_kind_names_the_dimensions_it_needs` |
| I-10 Numbers without gaps | `test_posting_api.py::test_each_journal_counts_without_gaps`; `test_concurrency.py::test_entries_posted_at_once_are_numbered_without_a_gap` |

### 2.6 Permissions and Isolation

- **Each module has its matrix:** `test_access_matrix.py` in `approvals`, `notifications`, `documents`, `calendar`, and `finance`, as in the Phase 1 modules, which were extended with their new routes.
  - Each asserts that it covers every route the module declares. A route without an entry fails the test.
  - It tries each one without signing in, without the permission, with a grant in another organization only, and with another organization's record.
- **Search** has no permission of its own: `search/tests/test_visibility.py` checks that each kind of result needs the permission of the module it comes from, and that nothing of another organization is found.
- **Live updates:** `notifications/tests/test_live_socket.py` and `test_live_api.py` check that a socket says nothing before signing in, and closes when the session ends.

## 3. Simulator Walk-Through

**Environment**

| Part | What ran |
|---|---|
| Device | iPhone 17 simulator, iOS 26.5 |
| App | An iOS development build with the new native modules (files, photos, the date picker), with Metro |
| API | uvicorn, the Celery worker, and beat, on a database and a bucket made for the walk-through and dropped afterwards |
| Services | PostgreSQL, Redis, MinIO, and Mailpit from Docker Compose |
| Accounts | `automation.engineer@`, `automation.lead@`, and `gate-admin@ems-demo.example`, the last with two-step verification |
| Organization | `SYN-DEMO`, "Synthetic Demo Engineering Co. (synthetic data)" |

**How it was driven (D-097)**

- The simulator here can't be tapped. Temporary code, in a copy of the app and never committed, pressed the screens' own buttons and typed into their own fields, found by the labels a screen reader would use.
- Where the system's own file picker would open, the code handed the app a file. The upload itself was real: signed, sent by the native module, and inspected by the API.
- Passwords and the two-step code came from outside the repository.

**Each pass**

1. The **engineer** signs in and raises a business trip for EGP 18,500 with a quotation attached, sends it, and looks at the calendar, the documents, and the search.
2. The **lead**, who is the engineer's manager, signs in, finds the notification, and approves with a comment. The count on the Requests tab goes down by one at once.
3. The engineer signs in again and reads who decided, and what comes next: the department head and Finance, side by side.
4. The **administrator** signs in with the two-step code and opens the workflow, the form, the chart of accounts, and a posted entry in two currencies.

| Step | English, light | English, dark | Arabic, light | Arabic, dark |
|---|---|---|---|---|
| Home | <img src="phase-2/en-light-01-home.jpg" width="160" alt="Home, English, light"> | <img src="phase-2/en-dark-01-home.jpg" width="160" alt="Home, English, dark"> | <img src="phase-2/ar-light-01-home.jpg" width="160" alt="Home, Arabic, light"> | <img src="phase-2/ar-dark-01-home.jpg" width="160" alt="Home, Arabic, dark"> |
| New request, with a file | <img src="phase-2/en-light-02-new-request.jpg" width="160" alt="New request, with a file, English, light"> | <img src="phase-2/en-dark-02-new-request.jpg" width="160" alt="New request, with a file, English, dark"> | <img src="phase-2/ar-light-02-new-request.jpg" width="160" alt="New request, with a file, Arabic, light"> | <img src="phase-2/ar-dark-02-new-request.jpg" width="160" alt="New request, with a file, Arabic, dark"> |
| Sent: in review | <img src="phase-2/en-light-03-in-review.jpg" width="160" alt="Sent: in review, English, light"> | <img src="phase-2/en-dark-03-in-review.jpg" width="160" alt="Sent: in review, English, dark"> | <img src="phase-2/ar-light-03-in-review.jpg" width="160" alt="Sent: in review, Arabic, light"> | <img src="phase-2/ar-dark-03-in-review.jpg" width="160" alt="Sent: in review, Arabic, dark"> |
| Calendar | <img src="phase-2/en-light-04-calendar.jpg" width="160" alt="Calendar, English, light"> | <img src="phase-2/en-dark-04-calendar.jpg" width="160" alt="Calendar, English, dark"> | <img src="phase-2/ar-light-04-calendar.jpg" width="160" alt="Calendar, Arabic, light"> | <img src="phase-2/ar-dark-04-calendar.jpg" width="160" alt="Calendar, Arabic, dark"> |
| Documents | <img src="phase-2/en-light-05-documents.jpg" width="160" alt="Documents, English, light"> | <img src="phase-2/en-dark-05-documents.jpg" width="160" alt="Documents, English, dark"> | <img src="phase-2/ar-light-05-documents.jpg" width="160" alt="Documents, Arabic, light"> | <img src="phase-2/ar-dark-05-documents.jpg" width="160" alt="Documents, Arabic, dark"> |
| Search | <img src="phase-2/en-light-06-search.jpg" width="160" alt="Search, English, light"> | <img src="phase-2/en-dark-06-search.jpg" width="160" alt="Search, English, dark"> | <img src="phase-2/ar-light-06-search.jpg" width="160" alt="Search, Arabic, light"> | <img src="phase-2/ar-dark-06-search.jpg" width="160" alt="Search, Arabic, dark"> |
| The approver's notifications | <img src="phase-2/en-light-07-notifications.jpg" width="160" alt="The approver's notifications, English, light"> | <img src="phase-2/en-dark-07-notifications.jpg" width="160" alt="The approver's notifications, English, dark"> | <img src="phase-2/ar-light-07-notifications.jpg" width="160" alt="The approver's notifications, Arabic, light"> | <img src="phase-2/ar-dark-07-notifications.jpg" width="160" alt="The approver's notifications, Arabic, dark"> |
| Deciding | <img src="phase-2/en-light-08-decide.jpg" width="160" alt="Deciding, English, light"> | <img src="phase-2/en-dark-08-decide.jpg" width="160" alt="Deciding, English, dark"> | <img src="phase-2/ar-light-08-decide.jpg" width="160" alt="Deciding, Arabic, light"> | <img src="phase-2/ar-dark-08-decide.jpg" width="160" alt="Deciding, Arabic, dark"> |
| Decided: one task fewer | <img src="phase-2/en-light-09-approved.jpg" width="160" alt="Decided: one task fewer, English, light"> | <img src="phase-2/en-dark-09-approved.jpg" width="160" alt="Decided: one task fewer, English, dark"> | <img src="phase-2/ar-light-09-approved.jpg" width="160" alt="Decided: one task fewer, Arabic, light"> | <img src="phase-2/ar-dark-09-approved.jpg" width="160" alt="Decided: one task fewer, Arabic, dark"> |
| The requester sees who decided | <img src="phase-2/en-light-10-history.jpg" width="160" alt="The requester sees who decided, English, light"> | <img src="phase-2/en-dark-10-history.jpg" width="160" alt="The requester sees who decided, English, dark"> | <img src="phase-2/ar-light-10-history.jpg" width="160" alt="The requester sees who decided, Arabic, light"> | <img src="phase-2/ar-dark-10-history.jpg" width="160" alt="The requester sees who decided, Arabic, dark"> |
| More (by permission) | <img src="phase-2/en-light-11-more.jpg" width="160" alt="More (by permission), English, light"> | <img src="phase-2/en-dark-11-more.jpg" width="160" alt="More (by permission), English, dark"> | <img src="phase-2/ar-light-11-more.jpg" width="160" alt="More (by permission), Arabic, light"> | <img src="phase-2/ar-dark-11-more.jpg" width="160" alt="More (by permission), Arabic, dark"> |
| A workflow's steps | <img src="phase-2/en-light-12-workflow.jpg" width="160" alt="A workflow's steps, English, light"> | <img src="phase-2/en-dark-12-workflow.jpg" width="160" alt="A workflow's steps, English, dark"> | <img src="phase-2/ar-light-12-workflow.jpg" width="160" alt="A workflow's steps, Arabic, light"> | <img src="phase-2/ar-dark-12-workflow.jpg" width="160" alt="A workflow's steps, Arabic, dark"> |
| A form's fields | <img src="phase-2/en-light-13-form.jpg" width="160" alt="A form's fields, English, light"> | <img src="phase-2/en-dark-13-form.jpg" width="160" alt="A form's fields, English, dark"> | <img src="phase-2/ar-light-13-form.jpg" width="160" alt="A form's fields, Arabic, light"> | <img src="phase-2/ar-dark-13-form.jpg" width="160" alt="A form's fields, Arabic, dark"> |
| Chart of accounts | <img src="phase-2/en-light-14-accounts.jpg" width="160" alt="Chart of accounts, English, light"> | <img src="phase-2/en-dark-14-accounts.jpg" width="160" alt="Chart of accounts, English, dark"> | <img src="phase-2/ar-light-14-accounts.jpg" width="160" alt="Chart of accounts, Arabic, light"> | <img src="phase-2/ar-dark-14-accounts.jpg" width="160" alt="Chart of accounts, Arabic, dark"> |
| A posted entry in two currencies | <img src="phase-2/en-light-15-journal-entry.jpg" width="160" alt="A posted entry in two currencies, English, light"> | <img src="phase-2/en-dark-15-journal-entry.jpg" width="160" alt="A posted entry in two currencies, English, dark"> | <img src="phase-2/ar-light-15-journal-entry.jpg" width="160" alt="A posted entry in two currencies, Arabic, light"> | <img src="phase-2/ar-dark-15-journal-entry.jpg" width="160" alt="A posted entry in two currencies, Arabic, dark"> |
| Its lines, and what they are worth | <img src="phase-2/en-light-16-journal-lines.jpg" width="160" alt="Its lines, and what they are worth, English, light"> | <img src="phase-2/en-dark-16-journal-lines.jpg" width="160" alt="Its lines, and what they are worth, English, dark"> | <img src="phase-2/ar-light-16-journal-lines.jpg" width="160" alt="Its lines, and what they are worth, Arabic, light"> | <img src="phase-2/ar-dark-16-journal-lines.jpg" width="160" alt="Its lines, and what they are worth, Arabic, dark"> |

Besides these passes, 54 more screens were opened once in English and once in Arabic, which is where most of §4 was found.

**Checked once, outside the passes**

| What | What was seen |
|---|---|
| Live updates | With the Requests tab open and nothing pressed, another person's request raised "To approve" from 2 to 3, and the notifications from 9 to 10 |
| Date picker | The system's month opens in the sheet, in English, and in Arabic from right to left |
| Files and photos | The system's own pickers open; the photo picker was also seen in Arabic. Choosing something in them needs a tap, so it wasn't tried (§6). |
| A photo's location | iOS says that a photo's location is included. The API stores every photo without it: `tests/shared/files/test_inspection.py::test_an_image_loses_where_and_with_what_it_was_taken`. |
| Opening a document | Its file is downloaded and opens in the system's viewer |
| Camera | Not checked: the simulator has none |

| Requests, before | The same screen a moment later | The date picker in Arabic | A document's file |
|---|---|---|---|
| <img src="phase-2/live-before.jpg" width="160" alt="The Requests tab with two approvals waiting"> | <img src="phase-2/live-after.jpg" width="160" alt="The Requests tab with three approvals waiting"> | <img src="phase-2/ar-light-date-picker.jpg" width="160" alt="The system's month in Arabic, right to left"> | <img src="phase-2/open-document.jpg" width="160" alt="A synthetic PDF in the system's viewer"> |

## 4. Found During the Gate

Looking at the app on a device, instead of at test output, found seventeen defects in it (points 1 to 7). Two more turned up outside it (8 and 9). All are fixed, and each has a test where a test can see it.

1. **Fixed: a wrong amount on a journal entry.**
   - **What happened:** a credit in another currency showed "EGP 0.00" as its worth in the base currency.
   - **Not affected:** what was posted, the totals, and the API. Only the screen was wrong.
   - **Why no test saw it:** the app's test data left out a zero that the API sends. The test data now matches the API (commit `67d7fda`).
2. **Fixed: Arabic lines in the wrong order.** A date next to a number or a Latin name was read in pieces, as in "152026/12/". One shared function now builds all 42 such lines (`00d4d2d`).
3. **Fixed: Arabic fields and filters.** Typed text started on the left, and a row of filters opened at its last one (`80e127b`).
4. **Fixed: amounts without their decimals.** "EGP 18,500" in one place was "EGP 18,500.00" in another (`e510111`).
5. **Fixed: words.** Reversing an entry was confirmed with "Save"; both halves of a date range looked the same; the button for adding a file repeated the field's name; an empty file only said "failed" (`5a89a3f`, `8933d6e`); and an Arabic phrase about a manager's level was wrong.
6. **Fixed: layout.** The filters took a third of the Search screen; the search field was narrower than the rest; a form's footer ended in another colour; switches and badges weren't centred; a long value pushed its title out (`80e127b`); and "Organization" broke in the middle of the word beside a long name (`e84bd83`).
7. **Fixed: the date picker in Arabic.** On a phone set to another language, the system's month ran left to right, at one side of its sheet. iOS is now told which language the user chose; its photo picker speaks Arabic since then, too (`4f5c5aa`).
8. **Fixed: a false alarm about the audit trail.** An event written while a chain was being checked could make an intact chain look broken (`fc0062e`). It was found while scheduling the nightly check, which three documents had promised for this phase and no item had listed. The check now runs (`e19418d`, D-098).
9. **Fixed: the secret scan.** In a linked Git worktree it read no history and still reported "no leaks". It now reads the history, and fails if it reads none (`88dce91`, with P2-10).
10. **Recorded: a notification outlives its task.** "Approval needed" stays unread after the request was decided from the Requests tab. The count on that tab is right. Marking it as read then is a small change to the notifications module; see §6.

Before and after, in Arabic:

| Before | After |
|---|---|
| <img src="phase-2/before-ar-dark-journal-entries.jpg" width="240" alt="Journal entries in Arabic, with the date in pieces"> | <img src="phase-2/after-ar-dark-journal-entries.jpg" width="240" alt="Journal entries in Arabic, with the date whole"> |

## 5. Checks

Run on 2026-12-16 on branch `chore/phase-2-gate`, after the fixes in §4:

| Check | Result |
|---|---|
| `scripts/ci/backend-checks.sh` | Passes: Ruff lint and format; mypy strict (896 files); one migration head; `alembic upgrade head` and `alembic check`; **5,086 pytest tests passed** against PostgreSQL, Redis, Mailpit, and MinIO; `pip-audit` finds no known vulnerabilities. Run on commit `4d46591`; since then only the app and one test's comment have changed. |
| `scripts/ci/mobile-checks.sh` | Passes: ESLint with no warnings, Prettier, TypeScript strict, the API types against the contract, **963 Jest tests in 105 suites**, and `npm audit` with no high or critical runtime findings (20 moderate, accepted in D-076). The first run stopped when a Node worker crashed, as Node 24.13.0 does here now and then (TESTING §2), with no test failed; this is the complete second run. |
| `scripts/ci/repository-checks.sh` | Passes: 29 of 29 file-length self-tests; **1,898 files checked, 0 errors and 0 warnings**, so no screen is over 150 lines; gitleaks finds no leaks in the history |
| Deliberate bugs | Each of the six put into the audit check, one at a time, made a test fail |

## 6. Open Items for the Owner

None of these blocks the gate's criteria. The first group needs an answer before or early in Phase 3; the rest can wait for the phase named.

**Answers that Phase 2 waits for**

| Item | What is needed |
|---|---|
| ~~Phase 2 sign-off~~ | Signed off 2026-12-16 (§7) |
| Q-018, push notifications | Which gateway: Expo's relay (free, a third party) or Apple's and Google's services directly. Until then push stays off, and phones hear nothing while the app is closed. Previews never hold details, either way. |
| Q-003, the chart of accounts | EMS's own, from its accountant. The one in the demo data is synthetic and not a proposal. |
| Q-006, the second person | The amount above which a journal entry must be posted by somebody other than its preparer. Until it is set, every entry needs two people. |
| Q-007, retention | How long documents, logs, and the audit trail are kept, after a legal review (Law 151/2020). No document is deleted until a policy says so. |
| Q-032, calendar and email | Whether EMS uses Microsoft 365 or Google, and wants its calendar connected |
| Who manages what | Only `super_admin` may manage folders, categories, retention, work calendars, currencies, and the finance settings. Should other roles, such as HR for calendars and the finance manager for currencies? |
| Security notifications | Whether people should be told about a locked account or a reused sign-in, and administrators about serious security events. Today these are recorded and logged, and nobody is told. |
| A notification after its task is decided | Whether it should count as read then (§4) |

**Carried over from Phase 1**

| Item | What is needed |
|---|---|
| D-085, biometric unlock | Confirm the trade-off, or choose protecting the token itself on iOS only |
| App identifiers | EMS's iOS bundle identifier and Android package, before a build leaves this machine |
| D-086, end-to-end tests | The GitHub repository for CI, and approval to install the Maestro CLI with its analytics off |
| Real devices | Choosing a file or a photo by hand, the camera, the biometric prompt, email links on a cold start, and Android as a whole (no Android SDK here, D-020) |
| Arabic text | A review by a native speaker before the first release. Phase 2 added most of it. |
| Folder name (R-013) | Rename the folder to `ems-erp` before the first Android or release build |

**Later, and only noted here**

- The production server for files (R-019), with the first deployment.
- Row-level security in the database, looked at again before the portals (Phase 9), and detecting bursts of refused requests, with security alerts (D-098).
- Node 24.13.0 on this Mac has crashed a test worker a few times (TESTING §2). Updating it is the owner's choice.

## 7. Sign-Off

| Role | Name | Date | Decision |
|---|---|---|---|
| Owner | The owner | 2026-12-16 | Signed off; Phase 3 may start |

Signing off meant three things: Phase 2 is accepted, the six Phase 2 modules are switched on by default (they were off until their phase passed, MODULE_REGISTRY §5), and Phase 3 (human resources) may start.
