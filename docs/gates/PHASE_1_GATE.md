# Phase 1 Gate Report: Core Foundation

> **Status:** **Signed off by the owner on 2026-12-15.** Every acceptance criterion in DEVELOPMENT_ROADMAP §4 is met, with the evidence below. Phase 2 has started. The open items in §6 stay open.
> **Date:** 2026-12-15 · **Item:** P1-26, on branch `chore/phase-1-gate`
> **Related:** [DEVELOPMENT_ROADMAP.md](../DEVELOPMENT_ROADMAP.md) §4 · [IMPLEMENTATION_STATUS.md](../IMPLEMENTATION_STATUS.md) · [SECURITY.md](../SECURITY.md) §22 · [TESTING.md](../TESTING.md) · [DECISIONS.md](../DECISIONS.md) D-086
> **Data:** every record and account shown here is synthetic and labelled as such.

---

## 1. What Phase 1 Delivered

All 27 Phase 1 backlog items (P1-01 to P1-26) are done.

- **Platform:** the repository, Docker Compose, CI scripts, and the FastAPI modular monolith, with PostgreSQL, Alembic, and the test harness.
- **Backend modules:**
  - `organizations` and `employees`
  - `users` and `auth`: sign-in, rotating refresh tokens, lockout, rate limits, password reset, email verification, TOTP MFA, step-up
  - `access`: the permission registry, 23 role templates, scoped assignments, data scopes
  - `audit`: append-only, hash-chained
  - `settings`: flags, module switches, policies, branding, the bootstrap
  - the command-line tools
- **Mobile app:**
  - the foundation, theme, Arabic and English with RTL, the API layer, the session, and the shared components
  - the authentication screens; Home, More, the profile, preferences, and security
  - the administration screens
  - opt-in biometric unlock

## 2. Acceptance Criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Every Phase-1 endpoint enforces permissions, and each has a permission-denied test and a cross-organization isolation test | **Met** | See §2.1. |
| 2 | The auth security suite passes | **Met** | See §2.2. |
| 3 | Audit events can't be updated or deleted at the database level, and the chain verifies | **Met** | See §2.3. |
| 4 | `alembic upgrade head` works on an empty database, there is one head, and `alembic check` shows no drift | **Met** | `tests/db/test_migrations.py`: on a freshly created scratch database it upgrades from empty, runs `alembic check`, downgrades to base, and upgrades again, and it asserts one head. `scripts/ci/backend-checks.sh` also checks the head count and runs `alembic upgrade head` and `alembic check` on the development database. |
| 5 | On the iOS simulator against the real API: login → bootstrap → permission-driven navigation → an admin CRUD action, in EN/LTR and AR/RTL, light and dark, with screenshots | **Met** | §3. It was driven by temporary code, not by taps (D-086). |
| 6 | No screen is over 150 lines. Lint, type checks, and tests are green for backend and mobile. | **Met** | §5 |
| 7 | Docs are updated, and the owner has signed off | Docs: **met**. Sign-off: **pending** | §6 and §7 |

The tests named in §2.1 to §2.3 and criterion 4 were run together on 2026-12-15: **917 passed**.

### 2.1 Permissions on Every Endpoint

Each module has a `test_access_matrix.py`: `organizations`, `employees`, `users`, `access`, `audit`, and `settings`.

- Each matrix asserts that it covers **every route** the module declares, with the permission the route declares. A new route without a matrix entry fails the test.
- For every endpoint, the matrix tests:
  - authentication;
  - denial without the endpoint's permission;
  - that grants in another organization count for nothing;
  - that narrower data scopes reach only their records.
- Some routes need only a signed-in user (`/me…`), and some are public: sign-in, refresh, and email links. Tests check that exactly those routes are open (`test_me_routes_need_only_a_signed_in_user`, `auth/tests/test_routes.py`), and they act only on the caller's own account.
- At startup, the API refuses any route that declares neither a permission nor an explicit marker (P1-08).

### 2.2 The Auth Security Suite

| Requirement | Test |
|---|---|
| Lockout | `auth/tests/test_lockout_api.py::test_locks_after_ten_failures_and_an_admin_can_unlock` |
| Rate limits | `auth/tests/test_rate_limits_api.py`: per identifier, per address, refreshes per session |
| Refresh rotation | `auth/tests/test_refresh_api.py::test_rotates_the_refresh_token` |
| Reuse revocation | `test_refresh_api.py::test_replaying_a_used_token_revokes_the_whole_session` and `::test_a_replay_after_thirty_seconds_revokes_the_session` |
| Suspension revokes sessions | `auth/tests/test_sessions_api.py::test_suspension_ends_every_session_and_blocks_sign_in` |
| MFA replay rejected | `auth/tests/test_mfa_sign_in_api.py::test_a_totp_code_is_never_accepted_twice` |
| Step-up expiry | `auth/tests/test_step_up_api.py::test_the_password_renews_an_expired_step_up` |
| Identical answer for unknown accounts | `auth/tests/test_login_api.py::test_every_failure_looks_the_same` and `test_password_reset_api.py::test_answers_the_same_for_unknown_and_suspended_accounts_and_sends_nothing` |

### 2.3 Audit Immutability and the Chain

- **Immutability:** `tests/shared/audit/test_immutability.py`
  - the application's database role can't change the trail;
  - the triggers stop even the table owner;
  - chain heads are never deleted.
- **The chain:** `tests/shared/audit/test_chain.py`
  - every field is in the hash;
  - each link depends on the previous one;
  - verification finds the first broken link.
- **Through the API:** `audit/tests/test_trail_api.py`
  - an organization's chain verifies;
  - a broken chain is recorded as a critical security event.

## 3. Simulator Walk-Through

**Environment**

| Part | What ran |
|---|---|
| Device | iPhone 17 simulator |
| App | The app's first iOS development build (`npx expo run:ios`), with Metro |
| API | Run with uvicorn |
| Services | PostgreSQL, Redis, and Mailpit from Docker Compose |
| Account | The synthetic administrator `admin@ems-demo.example`, with two-step verification on |
| Organization | `DEMO`, "Demo Engineering Co. (synthetic)" |

**How it was driven (D-086)**

- The simulator here can't be tapped or typed into.
- A temporary in-app driver did the steps, and it was removed before committing:
  - it filled each screen's fields through the screen's own form and ran the screen's own submit;
  - it opened routes;
  - it changed the language and theme through the preferences store.
- The password and the current two-step code were passed in from outside the repository.
- Taps, gestures, and dialogs on this path are covered by the Jest tests through the real routes.

**Each pass**

1. Save the language and theme on the account, then sign out.
2. Sign in, with the two-step code.
3. **Home:** the bootstrap gives the organization's name and the figures the account may see.
4. **More:** the Administration group, built from the account's permissions.
5. **New department:** the form, filled in.
6. **Created:** the department's page.
7. **Updated:** its names edited.

After each pass, the database showed the department with its edited names. The audit log lists every create and update.

| Step | English, light | English, dark | Arabic, light | Arabic, dark |
|---|---|---|---|---|
| Sign in | <img src="phase-1/en-light-01-sign-in.jpg" width="160" alt="Sign in, English, light"> | <img src="phase-1/en-dark-01-sign-in.jpg" width="160" alt="Sign in, English, dark"> | <img src="phase-1/ar-light-01-sign-in.jpg" width="160" alt="Sign in, Arabic, light"> | <img src="phase-1/ar-dark-01-sign-in.jpg" width="160" alt="Sign in, Arabic, dark"> |
| Two-step code | <img src="phase-1/en-light-02-two-step.jpg" width="160" alt="Two-step sign-in, English, light"> | <img src="phase-1/en-dark-02-two-step.jpg" width="160" alt="Two-step sign-in, English, dark"> | <img src="phase-1/ar-light-02-two-step.jpg" width="160" alt="Two-step sign-in, Arabic, light"> | <img src="phase-1/ar-dark-02-two-step.jpg" width="160" alt="Two-step sign-in, Arabic, dark"> |
| Home (bootstrap) | <img src="phase-1/en-light-03-home.jpg" width="160" alt="Home, English, light"> | <img src="phase-1/en-dark-03-home.jpg" width="160" alt="Home, English, dark"> | <img src="phase-1/ar-light-03-home.jpg" width="160" alt="Home, Arabic, light"> | <img src="phase-1/ar-dark-03-home.jpg" width="160" alt="Home, Arabic, dark"> |
| More (by permission) | <img src="phase-1/en-light-04-more.jpg" width="160" alt="More, English, light"> | <img src="phase-1/en-dark-04-more.jpg" width="160" alt="More, English, dark"> | <img src="phase-1/ar-light-04-more.jpg" width="160" alt="More, Arabic, light"> | <img src="phase-1/ar-dark-04-more.jpg" width="160" alt="More, Arabic, dark"> |
| New department | <img src="phase-1/en-light-05-new-department.jpg" width="160" alt="New department, English, light"> | <img src="phase-1/en-dark-05-new-department.jpg" width="160" alt="New department, English, dark"> | <img src="phase-1/ar-light-05-new-department.jpg" width="160" alt="New department, Arabic, light"> | <img src="phase-1/ar-dark-05-new-department.jpg" width="160" alt="New department, Arabic, dark"> |
| Created | <img src="phase-1/en-light-06-created.jpg" width="160" alt="Created, English, light"> | <img src="phase-1/en-dark-06-created.jpg" width="160" alt="Created, English, dark"> | <img src="phase-1/ar-light-06-created.jpg" width="160" alt="Created, Arabic, light"> | <img src="phase-1/ar-dark-06-created.jpg" width="160" alt="Created, Arabic, dark"> |
| Updated | <img src="phase-1/en-light-07-updated.jpg" width="160" alt="Updated, English, light"> | <img src="phase-1/en-dark-07-updated.jpg" width="160" alt="Updated, English, dark"> | <img src="phase-1/ar-light-07-updated.jpg" width="160" alt="Updated, Arabic, light"> | <img src="phase-1/ar-dark-07-updated.jpg" width="160" alt="Updated, Arabic, dark"> |

The audit log after the four passes:

<img src="phase-1/en-light-08-audit-log.jpg" width="200" alt="The audit log listing each department created and updated">

## 4. Found During the Gate

1. **Fixed: the status bar in the dark theme.**
   - **What happened:** with the app dark and the device light, the clock and icons were dark on a dark background.
   - **Why:** in development and release builds, iOS lets each screen set the status bar, and a screen's default follows the device, not the app. Expo Go hid this.
   - **Fix:** every stack now sets the bar from the theme (commit `936ab5f`).
   - **Tests:** 6 tests, which catch each of 4 deliberate breakages.
   - **Evidence:** the "English, dark" column is the run after the fix. The first run, before the fix:

   <img src="phase-1/before-fix-en-dark-03-home.jpg" width="160" alt="Home before the fix: a dark status bar on the dark theme">

2. **Recorded: a mirrored back arrow after a language switch in development.**
   - **What happens:** after switching from Arabic to English, the header's back arrow pointed the Arabic way until the app was restarted.
   - **Why:** a development build reloads only the JavaScript (D-078), and native state is left over from Arabic.
   - **Not affected:** a cold start, and release builds, which ask the user to reopen the app.
3. **Recorded: the audit log is hard to read.** It names each event by its action id (`organizations.department.created`) and its actor as "An account". Readable names need the API to send them. This is a follow-up for the audit screens.
4. **Not checked: an email link opened while the app is closed (D-082).** iOS asks "Open in EMS ERP?" before following a link opened from the simulator's command line, and that dialog can't be answered here. It is checked on a device.

## 5. Checks

Run on 2026-12-15 on branch `chore/phase-1-gate`, after the fix in §4:

| Check | Result |
|---|---|
| `scripts/ci/backend-checks.sh` | Passes: Ruff lint and format; mypy strict (452 files); one migration head; `alembic upgrade head` and `alembic check`; **1776 pytest tests passed** against PostgreSQL; `pip-audit` finds no known vulnerabilities |
| `scripts/ci/mobile-checks.sh` | Passes: ESLint with no warnings, Prettier, TypeScript strict, the API types against the contract, **537 Jest tests in 68 suites**, and `npm audit` with no high or critical runtime findings (20 moderate, in Expo's build tooling, accepted in D-076) |
| `scripts/ci/repository-checks.sh` | Passes: 29 of 29 file-length self-tests; **983 files checked, 0 errors and 0 warnings**, so no screen is over 150 lines; gitleaks finds no leaks in the history |

## 6. Open Items for the Owner

These don't block the gate's criteria, but each needs the owner, a device, or both.

| Item | What is needed |
|---|---|
| Phase 1 sign-off | This gate (§7) |
| D-085, biometric unlock | Confirm the trade-off: the saved refresh token is guarded by a separate biometric item, not protected itself. Or choose protecting the token on iOS only. |
| App identifiers | EMS's iOS bundle identifier and Android package (reverse DNS), before a build leaves this machine |
| D-086, end-to-end tests | The GitHub repository for CI, and approval to install the Maestro CLI with its analytics off |
| Real-device checks | The biometric prompt at start and changed biometrics ending the session (the simulator's keychain doesn't enforce either); email links on a cold start; Android as a whole (no Android SDK here, D-020) |
| Arabic text | A review by a native Arabic speaker before the first release (D-078) |
| Folder name (R-013) | Rename the folder to `ems-erp` before the first Android or release build |
| MFA-required roles | Confirm the default list (SECURITY, Open Security Decisions) |

## 7. Sign-Off

| Role | Name | Date | Decision |
|---|---|---|---|
| Owner | The owner | 2026-12-15 | Signed off; Phase 2 may start |
