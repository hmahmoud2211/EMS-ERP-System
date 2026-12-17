# Phase 3 Gate Report: HR and Employee Services

> **Status:** **Signed off by the owner on 2026-12-17 (§7).** Every acceptance criterion in DEVELOPMENT_ROADMAP §6 is met, with the evidence below. The five Phase 3 modules are on by default, and Phase 4 has started. The open items in §6 stay open.
> **Date:** 2026-12-17 · **Item:** P3-14, on branch `chore/phase-3-gate`
> **Related:** [DEVELOPMENT_ROADMAP.md](../DEVELOPMENT_ROADMAP.md) §6 · [IMPLEMENTATION_STATUS.md](../IMPLEMENTATION_STATUS.md) · [BUSINESS_WORKFLOWS.md](../BUSINESS_WORKFLOWS.md) §5 · [SECURITY.md](../SECURITY.md) · [DECISIONS.md](../DECISIONS.md) D-099 to D-113
> **Data:** every person, number, and account shown here is synthetic and labelled as such.

---

## 1. What Phase 3 Delivered

All fourteen Phase 3 items (P3-01 to P3-14) are done.

- **The employee's record:** contracts that never overlap, restricted personal details, emergency contacts, bank accounts, qualifications, skills, a photo, and files. HR takes somebody on in one go, or imports many from a spreadsheet that is checked before anything is written. Everyone sees their own record and keeps their own contact details.
- **Attendance:** schedules, shifts, and rotas; checking in and out, without a network too; lateness, absence, corrections, and overtime; the day's board and a report. The location is asked for only where the organization switches that on.
- **Leave:** types, policies by date, balances that come from a ledger, requests through approvals, cancelling, and a calendar of who is away.
- **Timesheets:** a week by activity and cost center, sent for approval, with a board of who has sent theirs.
- **Employee services:** letters, equipment, and IT help asked for in one place, each becoming a department's order with a day it is due.
- **Announcements** to everybody or to a department.
- **Offline work in the app:** an encrypted store on the phone, a queue that sends what waited, and a status that says so.
- **Nothing statutory is built in.** Leave days, overtime, and working hours are what EMS enters, for a specialist to check (D-099).

## 2. Acceptance Criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Onboarding completes the employee record, the restricted details, and the contract with no duplicate entry | **Met** | §2.1 |
| 2 | Check-in and check-out work offline: queued and idempotent | **Met** | §2.2 |
| 3 | The location is captured only at check-in and check-out, and only with the flag on | **Met** | §2.3 |
| 4 | The leave balance always equals the sum of its ledger; approval and cancellation update it atomically | **Met** | §2.4 |
| 5 | Timesheet approval runs through the engine | **Met** | §2.5 |
| 6 | Sensitive HR fields are masked without the permission | **Met** | §2.6 |
| 7 | The module definition of done holds for every module: permissions, isolation, green checks, the simulator, docs | **Met** | §2.7, §3, §5 |
| 8 | The owner has signed off | **Pending** | §7 |

**The whole way through, as one test:** `tests/workflows/test_employee_to_payroll.py` follows Workflow D, part 1 (BUSINESS_WORKFLOWS §5) over the API, as the people would. HR takes somebody on once. The newcomer checks in and out, asks for leave and overtime, and sends their week; their manager decides all of it. The report then holds what payroll will read in Phase 7.

Unless a path is given, the tests below are in the module's own `tests/` folder under `backend/app/modules/`, and the app's under `mobile/src/`.

### 2.1 Onboarding

| Requirement | Test |
|---|---|
| One request makes the record, the details, the contacts, and the contract | `tests/workflows/test_employee_to_payroll.py::test_hr_enters_somebody_once`; `employees/test_onboarding_api.py::test_adds_the_whole_profile` |
| A mistake anywhere saves nothing, and names its part | `test_onboarding_api.py::test_a_mistake_names_its_part_and_saves_nothing` |
| It needs the permission of every step | `test_onboarding_api.py::test_it_needs_the_permission_of_every_step` |
| In the app, the steps are sent as one at the end | `features/employees/tests/onboarding.test.tsx`: "sends everything at the end, as one, and opens the new employee" |
| An imported file is all or nothing, and the check writes nothing | `test_imports_api.py::test_one_problem_stops_the_whole_import` and `::test_the_check_writes_nothing` |

### 2.2 Offline Check-In

| Requirement | Test |
|---|---|
| The check-in is kept on the phone, shown, and sent with the time it happened | `features/attendance/tests/checking.test.tsx`: "keeps the check-in, shows it, and sends it as it happened" |
| The API takes what a phone kept, for as long as the organization allows | `attendance/test_checks_api.py::test_what_the_phone_kept_while_offline` and `::test_how_long_it_may_wait` |
| The same request twice counts once, and a key is required | `test_checks_api.py::test_the_same_request_twice_counts_once` and `::test_a_key_is_required` |
| Two phones at once | `attendance/test_record_races.py::test_checking_in_on_two_phones_at_once` |
| An absence recorded meanwhile is taken back | `attendance/test_closing.py::test_an_offline_check_in_takes_an_absence_back` |
| What waits is sent on reconnecting, and is wiped at sign-out after a warning | `features/sync/tests/sync.test.tsx` |
| On the simulator: checked in without a network, the app closed and opened again, and the API had it | §3, in all four passes |

### 2.3 Location

| Requirement | Test |
|---|---|
| It starts off, and whatever is sent while it is off is ignored | `attendance/test_location_check_api.py::test_it_starts_off` and `::test_while_it_is_off_whatever_is_sent_is_ignored` |
| The position itself is kept nowhere: only whether it was at the place | `test_location_check_api.py::test_the_position_is_kept_nowhere` |
| Remote work has no place | `test_location_check_api.py::test_remote_work_has_no_place` |
| The app says so first, reads the position once as they check in, and never logs it | `features/attendance/tests/checking.test.tsx`: "is announced, and read once as they check in"; `position.test.ts`: "gives up after a while, and never logs where it is" |
| Nobody is kept from checking out by it | `checking.test.tsx`: "never keeps anybody from checking out" |

The app has no code that reads a position at any other time, and asks the phone for it only "while using the app".

### 2.4 The Leave Ledger

| Requirement | Test |
|---|---|
| The balance is the sum of its ledger | `leave/test_balances_api.py::test_a_balance_is_the_sum_of_its_ledger`; at each step of the workflow test, too |
| The ledger is only ever added to, in the database itself | `leave/test_schema.py::test_the_ledger_is_only_ever_added_to` |
| Approval takes the days off | `leave/test_requests_api.py::test_approved_leave_is_taken_off_the_balance` |
| Cancelling gives them back | `leave/test_cancellation_api.py::test_approved_leave_is_given_back_before_it_begins` |
| The last days can't be asked for twice at the same moment | `leave/test_concurrency.py::test_the_last_days_are_only_asked_for_once` |
| The job that gives days never gives them twice | `test_concurrency.py::test_two_jobs_give_the_days_once` |

### 2.5 Timesheets

| Requirement | Test |
|---|---|
| A week is sent, and approved through the engine | `timesheets/test_timesheets_api.py::test_a_week_is_sent_and_approved` |
| Nothing is sent where nobody approves | `test_timesheets_api.py::test_nothing_is_sent_where_nobody_approves` |
| Returned, rejected, and withdrawn | `::test_a_returned_sheet_goes_back_to_whoever_returned_it`, `::test_a_rejected_sheet_can_still_be_corrected`, `::test_a_withdrawn_sheet_is_a_draft_again` |
| What was sent doesn't change | `timesheets/test_own_weeks_api.py::test_nothing_changes_while_it_is_decided_or_once_it_is_approved` |
| An approved one is opened again by somebody else only, with a reason | `test_timesheets_api.py::test_an_approved_sheet_is_opened_again_by_somebody_else` and `::test_nobody_opens_their_own_sheet_again` |

### 2.6 Sensitive Fields

| Requirement | Test |
|---|---|
| A field is hidden without its own permission | `tests/shared/test_masking.py::test_restricted_fields_are_left_out_without_their_permission` and `::test_each_field_permission_reveals_its_field_only` |
| Restricted details, contracts, and bank accounts are refused without their permission | `employees/test_access_matrix.py::test_denies_a_caller_without_the_endpoint_permission` |
| National IDs and account numbers stay covered, for their owner too | `employees/test_own_profile_api.py::test_the_national_id_and_the_account_numbers_stay_covered`; `test_bank_accounts_api.py::test_adds_one_and_shows_only_the_end_of_its_number` |
| They are encrypted in the database, for one employee each | `test_personal_details_api.py::test_the_database_has_it_sealed_for_this_employee_alone`; `test_bank_accounts_api.py::test_the_database_has_it_sealed_for_this_account_alone` |
| Every time one is shown in full is recorded | `::test_every_time_it_is_given_out_is_recorded`, in both files |
| The audit trail, the lists of leave, and refusals never repeat a value | `::test_the_audit_trail_has_no_values`; `leave/test_requests_api.py::test_lists_never_say_what_a_leave_is_for`; `test_personal_details_api.py::test_anything_else_is_refused_without_repeating_it` |
| In the app, a revealed number is gone once the app leaves the foreground | `features/employees/tests/profile.test.tsx`: "is gone once the app leaves the foreground" |

### 2.7 Permissions and Isolation

- **Each module has its matrix:** `test_access_matrix.py` in `employees`, `attendance`, `leave`, `timesheets`, `employee_services`, and `communication`. It covers every route the module declares; a route without an entry fails the test.
- **It tries each route** without signing in, without the permission, with a grant in another organization only, with another organization's record, and with a grant that reaches only some employees.
- **Records at the same moment:** `test_concurrency.py` in each module that people write to together.

## 3. Simulator Walk-Through

**Environment**

| Part | What ran |
|---|---|
| Device | iPhone 17 simulator, iOS 26.5 |
| App | The iOS development build, with the encrypted store and the location module, and Metro |
| API | uvicorn, the Celery worker, and beat, on a database and a bucket made for the walk-through and dropped afterwards |
| Services | PostgreSQL, Redis, MinIO, and Mailpit from Docker Compose |
| Accounts | `automation.engineer@`, `automation.lead@`, and `gate-admin@ems-demo.example`, the last with two-step verification, here in HR's place |
| Organization | `SYN-DEMO`, with the five modules switched on and synthetic leave policies, schedules, activities, and services |

The four passes come from three runs of the same scenario, because the computer restarted in between. The picture of the import's problems in Arabic and dark was taken again after the fifth correction in §4.

It was driven as in Phase 2 (D-097): temporary code in a copy of the app, never committed, pressed the screens' own buttons and typed into their own fields, found by the labels a screen reader would use. Being without a network was simulated inside the app, in the same way.

**Each pass**

1. **HR** takes somebody on in four steps, opens an employee's personal details, and imports five people: first from a file with three problems, then from the corrected one.
2. The **engineer** checks in without a network. The app is closed and opened again, and the API then has the check-in. They ask for three days of leave, fill in and send a week, ask for an employment letter, and read the announcements.
3. The **lead**, who is the engineer's manager, finds both in the notifications and approves them.
4. **HR** sees who is away, takes on the letter and hands it over, and opens the boards of attendance and timesheets.
5. The engineer signs in again: the leave is off the balance, and the letter is no longer waited for.

| Step | English, light | English, dark | Arabic, light | Arabic, dark |
|---|---|---|---|---|
| Taking somebody on: the contract | <img src="phase-3/en-light-01-onboard-contract.jpg" width="160" alt="Taking somebody on: the contract, English, light"> | <img src="phase-3/en-dark-01-onboard-contract.jpg" width="160" alt="Taking somebody on: the contract, English, dark"> | <img src="phase-3/ar-light-01-onboard-contract.jpg" width="160" alt="Taking somebody on: the contract, Arabic, light"> | <img src="phase-3/ar-dark-01-onboard-contract.jpg" width="160" alt="Taking somebody on: the contract, Arabic, dark"> |
| Personal details: the national ID stays covered | <img src="phase-3/en-light-02-personal-masked.jpg" width="160" alt="Personal details: the national ID stays covered, English, light"> | <img src="phase-3/en-dark-02-personal-masked.jpg" width="160" alt="Personal details: the national ID stays covered, English, dark"> | <img src="phase-3/ar-light-02-personal-masked.jpg" width="160" alt="Personal details: the national ID stays covered, Arabic, light"> | <img src="phase-3/ar-dark-02-personal-masked.jpg" width="160" alt="Personal details: the national ID stays covered, Arabic, dark"> |
| An import with problems | <img src="phase-3/en-light-03-import-problems.jpg" width="160" alt="An import with problems, English, light"> | <img src="phase-3/en-dark-03-import-problems.jpg" width="160" alt="An import with problems, English, dark"> | <img src="phase-3/ar-light-03-import-problems.jpg" width="160" alt="An import with problems, Arabic, light"> | <img src="phase-3/ar-dark-03-import-problems.jpg" width="160" alt="An import with problems, Arabic, dark"> |
| Checked in without a network | <img src="phase-3/en-light-04-offline-kept.jpg" width="160" alt="Checked in without a network, English, light"> | <img src="phase-3/en-dark-04-offline-kept.jpg" width="160" alt="Checked in without a network, English, dark"> | <img src="phase-3/ar-light-04-offline-kept.jpg" width="160" alt="Checked in without a network, Arabic, light"> | <img src="phase-3/ar-dark-04-offline-kept.jpg" width="160" alt="Checked in without a network, Arabic, dark"> |
| Home, once it was sent | <img src="phase-3/en-light-05-home.jpg" width="160" alt="Home, once it was sent, English, light"> | <img src="phase-3/en-dark-05-home.jpg" width="160" alt="Home, once it was sent, English, dark"> | <img src="phase-3/ar-light-05-home.jpg" width="160" alt="Home, once it was sent, Arabic, light"> | <img src="phase-3/ar-dark-05-home.jpg" width="160" alt="Home, once it was sent, Arabic, dark"> |
| Asking for leave: what it comes to | <img src="phase-3/en-light-06-leave-preview.jpg" width="160" alt="Asking for leave: what it comes to, English, light"> | <img src="phase-3/en-dark-06-leave-preview.jpg" width="160" alt="Asking for leave: what it comes to, English, dark"> | <img src="phase-3/ar-light-06-leave-preview.jpg" width="160" alt="Asking for leave: what it comes to, Arabic, light"> | <img src="phase-3/ar-dark-06-leave-preview.jpg" width="160" alt="Asking for leave: what it comes to, Arabic, dark"> |
| Sent: in review | <img src="phase-3/en-light-07-leave-sent.jpg" width="160" alt="Sent: in review, English, light"> | <img src="phase-3/en-dark-07-leave-sent.jpg" width="160" alt="Sent: in review, English, dark"> | <img src="phase-3/ar-light-07-leave-sent.jpg" width="160" alt="Sent: in review, Arabic, light"> | <img src="phase-3/ar-dark-07-leave-sent.jpg" width="160" alt="Sent: in review, Arabic, dark"> |
| Balances, with what waits | <img src="phase-3/en-light-08-leave-balances.jpg" width="160" alt="Balances, with what waits, English, light"> | <img src="phase-3/en-dark-08-leave-balances.jpg" width="160" alt="Balances, with what waits, English, dark"> | <img src="phase-3/ar-light-08-leave-balances.jpg" width="160" alt="Balances, with what waits, Arabic, light"> | <img src="phase-3/ar-dark-08-leave-balances.jpg" width="160" alt="Balances, with what waits, Arabic, dark"> |
| A week's time | <img src="phase-3/en-light-09-week.jpg" width="160" alt="A week's time, English, light"> | <img src="phase-3/en-dark-09-week.jpg" width="160" alt="A week's time, English, dark"> | <img src="phase-3/ar-light-09-week.jpg" width="160" alt="A week's time, Arabic, light"> | <img src="phase-3/ar-dark-09-week.jpg" width="160" alt="A week's time, Arabic, dark"> |
| Employee services | <img src="phase-3/en-light-10-services.jpg" width="160" alt="Employee services, English, light"> | <img src="phase-3/en-dark-10-services.jpg" width="160" alt="Employee services, English, dark"> | <img src="phase-3/ar-light-10-services.jpg" width="160" alt="Employee services, Arabic, light"> | <img src="phase-3/ar-dark-10-services.jpg" width="160" alt="Employee services, Arabic, dark"> |
| Asking for a letter | <img src="phase-3/en-light-11-service-request.jpg" width="160" alt="Asking for a letter, English, light"> | <img src="phase-3/en-dark-11-service-request.jpg" width="160" alt="Asking for a letter, English, dark"> | <img src="phase-3/ar-light-11-service-request.jpg" width="160" alt="Asking for a letter, Arabic, light"> | <img src="phase-3/ar-dark-11-service-request.jpg" width="160" alt="Asking for a letter, Arabic, dark"> |
| The manager's notifications | <img src="phase-3/en-light-12-notifications.jpg" width="160" alt="The manager's notifications, English, light"> | <img src="phase-3/en-dark-12-notifications.jpg" width="160" alt="The manager's notifications, English, dark"> | <img src="phase-3/ar-light-12-notifications.jpg" width="160" alt="The manager's notifications, Arabic, light"> | <img src="phase-3/ar-dark-12-notifications.jpg" width="160" alt="The manager's notifications, Arabic, dark"> |
| Deciding on leave | <img src="phase-3/en-light-13-decide-leave.jpg" width="160" alt="Deciding on leave, English, light"> | <img src="phase-3/en-dark-13-decide-leave.jpg" width="160" alt="Deciding on leave, English, dark"> | <img src="phase-3/ar-light-13-decide-leave.jpg" width="160" alt="Deciding on leave, Arabic, light"> | <img src="phase-3/ar-dark-13-decide-leave.jpg" width="160" alt="Deciding on leave, Arabic, dark"> |
| HR: who is away | <img src="phase-3/en-light-14-who-is-away.jpg" width="160" alt="HR: who is away, English, light"> | <img src="phase-3/en-dark-14-who-is-away.jpg" width="160" alt="HR: who is away, English, dark"> | <img src="phase-3/ar-light-14-who-is-away.jpg" width="160" alt="HR: who is away, Arabic, light"> | <img src="phase-3/ar-dark-14-who-is-away.jpg" width="160" alt="HR: who is away, Arabic, dark"> |
| HR: the letter, taken on | <img src="phase-3/en-light-15-order.jpg" width="160" alt="HR: the letter, taken on, English, light"> | <img src="phase-3/en-dark-15-order.jpg" width="160" alt="HR: the letter, taken on, English, dark"> | <img src="phase-3/ar-light-15-order.jpg" width="160" alt="HR: the letter, taken on, Arabic, light"> | <img src="phase-3/ar-dark-15-order.jpg" width="160" alt="HR: the letter, taken on, Arabic, dark"> |
| HR: attendance today | <img src="phase-3/en-light-16-attendance-board.jpg" width="160" alt="HR: attendance today, English, light"> | <img src="phase-3/en-dark-16-attendance-board.jpg" width="160" alt="HR: attendance today, English, dark"> | <img src="phase-3/ar-light-16-attendance-board.jpg" width="160" alt="HR: attendance today, Arabic, light"> | <img src="phase-3/ar-dark-16-attendance-board.jpg" width="160" alt="HR: attendance today, Arabic, dark"> |
| HR: who has sent their week | <img src="phase-3/en-light-17-timesheet-board.jpg" width="160" alt="HR: who has sent their week, English, light"> | <img src="phase-3/en-dark-17-timesheet-board.jpg" width="160" alt="HR: who has sent their week, English, dark"> | <img src="phase-3/ar-light-17-timesheet-board.jpg" width="160" alt="HR: who has sent their week, Arabic, light"> | <img src="phase-3/ar-dark-17-timesheet-board.jpg" width="160" alt="HR: who has sent their week, Arabic, dark"> |
| The balance after the approval | <img src="phase-3/en-light-18-leave-after.jpg" width="160" alt="The balance after the approval, English, light"> | <img src="phase-3/en-dark-18-leave-after.jpg" width="160" alt="The balance after the approval, English, dark"> | <img src="phase-3/ar-light-18-leave-after.jpg" width="160" alt="The balance after the approval, Arabic, light"> | <img src="phase-3/ar-dark-18-leave-after.jpg" width="160" alt="The balance after the approval, Arabic, dark"> |

**Besides these passes,** 72 more screens were opened once in English and light, and once in Arabic and dark: attendance and its set-up, leave and its policies, timesheets, the services' set-up, announcements, the forms of the employee's record, and one's own pages. That is where most of §4 was found.

## 4. Found During the Gate

Looking at the app on a device found six defects. All are fixed, each with a test.

1. **Fixed: words about a week without time.** It said "0 min in all". It now says "Nothing yet" (`32cc300`).
2. **Fixed: the day an order is due.** The label was "To be done by" and the value began with "Due" again. One that is late still says so (`32cc300`).
3. **Fixed: searching one's own lists.** The field offered to search by name, although every row is the user's own. It now offers the number only (`32cc300`).
4. **Fixed: numbers of days in Arabic.** The report, the schedules, and the assignments used one form of the word for every number. Arabic has several, and each number now has its own (`bba193f`).
5. **Fixed: dates that read backwards in Arabic.** The import says to write the year first, such as 2026-01-31, and showed "31-01-2026": beside Arabic letters the parts of such a date trade places. The example coordinates had the same fault. A test now looks for it in every Arabic text, of the app and of the API (`533c86c`).
6. **Fixed: the same in the API's own messages.** A date put into an Arabic notification or error was turned around too, such as the days of a leave that was cancelled. It came up in the last pass, after the Arabic ones, so a test shows the correction and no picture does (`e7ec097`).

One more turned up in the tests: a list of what the employee role may do hadn't been updated when that role was given the announcements (P3-12). The role was right, and the test now says so (`38338cc`).

**Recorded, not changed**

- A team lead approves leave but has no access to the calendar of who is away. Who should see it is a question for the owner (§6).
- An administrator who is no employee still finds "My records" on the employee services page, although there are none.

## 5. Checks

Run on 2026-12-17 on branch `chore/phase-3-gate`, on commit `e7ec097`, after the corrections in §4. Only documents have changed since. This is one run for P3-12, P3-13, and the gate together (D-113).

| Check | Result |
|---|---|
| `scripts/ci/backend-checks.sh` | Passes: Ruff lint and format; mypy strict (1,318 files); one migration head; `alembic upgrade head` and `alembic check`; **8,095 pytest tests passed** against PostgreSQL, Redis, Mailpit, and MinIO; `pip-audit` finds no known vulnerabilities |
| The steps of `scripts/ci/mobile-checks.sh` | Pass: ESLint with no warnings, Prettier, TypeScript strict, the API types against the contract, **1,764 Jest tests in 157 suites**, and `npm audit` with no high or critical runtime findings. They ran on the packages already installed, with two Jest workers and a longer time limit for each test, to spare the computer. |
| `scripts/ci/repository-checks.sh` | Passes: **2,863 files checked, 0 errors and 0 warnings**, so no screen is over 150 lines; gitleaks finds no leaks in the history |
| Deliberate bugs | Put into each item's code one at a time, before its branch was finished; the numbers are in IMPLEMENTATION_STATUS. The gate's own corrections were tested the other way round: the tests of the dates failed before the corrections. |

## 6. Open Items for the Owner

None of these blocks the gate's criteria. Each has an answer built in today, named below; an answer that differs is a small change unless it says otherwise.

**Who sees and does what**

| Question | What happens today |
|---|---|
| May HR officers see personal details? (D-100) | No. HR managers and auditors do. |
| May department managers see their people's contracts? (D-100) | No |
| Should HR officers assign work schedules, and department managers plan their own people's shifts? (D-103) | No. The HR manager does both. |
| Who sees who is away? (D-107) | HR, department managers, and the management. Neither a team lead, who may approve leave, nor an employee sees the calendar. |
| Who fills in timesheets for workers without an account? (D-109) | Nobody can |
| Should `hr_officer` and `it_admin` see the orders of other departments? (D-111) | No, only their own department's. `hr_manager` sees all of them. |

**Who is told**

| Question | What happens today |
|---|---|
| Should an employee or their manager hear that a contract or a probation is ending? (D-101) | Only whoever manages contracts does |
| Should people be told that their schedule changed? (D-103) | Nobody is |
| Should people be reminded of a week they didn't send? (D-109) | No. The team's board shows who hasn't. |

**Rules of EMS's own**

| Question | What happens today |
|---|---|
| Who needn't check in at all, such as the chief executive? (D-104) | Whoever has a schedule is expected to |
| Is the break deducted rightly? (D-104) | From whoever was there for more than half of the shift |
| Q-013: what form is EMS's existing employee data in, and must the history of those who left come along? (D-112) | A CSV file of current employees, with a contract each |

**Before payroll (Phase 7)**

| Question | What happens today |
|---|---|
| Should a change of an employee's bank account tell them, or need a second person? (D-101) | Neither. It is in the audit trail. |
| What becomes of the days left when somebody leaves, and what does unpaid leave cost? (D-107) | Nothing is calculated |
| What is a minute of overtime, lateness, or absence worth? (D-104) | Minutes are counted, never priced |

**Carried over**

| Item | What is needed |
|---|---|
| From Phase 2 | The answers in [its report](PHASE_2_GATE.md), §6: Q-018 (push), Q-003 (chart of accounts), Q-006, Q-007, Q-032, who manages what, security notifications, and a notification whose task is decided |
| From Phase 1 | D-085 (biometric unlock), the app identifiers, the GitHub repository for CI, a review of the Arabic by a native speaker, and the folder's name (R-013) |
| Real devices | As before, and now also the location at check-in, and the encrypted store on Android |
| Attendance devices (Q-019) | Whether EMS has biometric devices whose records should be imported. Not in this phase. |

## 7. Sign-Off

| Role | Name | Date | Decision |
|---|---|---|---|
| Owner | The owner | 2026-12-17 | Signed off; Phase 4 may start |

The owner had been told that Phase 4 can't start until they approve Phase 3, and answered "and continue in phase 4".

Signing off meant three things: Phase 3 is accepted, its five modules (`attendance`, `leave`, `timesheets`, `employee_services`, and `communication`) are switched on by default (they were off until their phase passed, MODULE_REGISTRY §5), and Phase 4 may start. None of the questions in §6 was answered with it, so today's answers stay.
