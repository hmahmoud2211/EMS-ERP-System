# Testing

> **Related:** [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md) §24 · [DECISIONS.md](DECISIONS.md) D-009, D-046, D-047, D-051, D-057 · [ARCHITECTURE.md](ARCHITECTURE.md)

This file describes how the project is tested and how to run the checks. Update it when a new kind of test or a new check is added.

## 1. Rules

- **Never claim a test passed unless it ran and passed.** Never disable or skip a failing test to get a green run.
- **Synthetic data only.** Fixtures and factories produce made-up values that are labelled as synthetic, such as `Synthetic item 001`. Never use real names, phone numbers, national IDs, salaries, or bank details.
- **Backend integration tests run on PostgreSQL** (D-009), never SQLite.
- **Tests are exempt from line limits** (Rule §2), but they are split by responsibility like any other code.
- **Never cut coverage to meet a limit.**
- **Warnings are errors.** A deprecation warning fails the run, so it is fixed before an upgrade breaks something.

## 2. Commands

Run these from the repository root. Docker Desktop must be running, with `docker compose up -d` started (PostgreSQL, Redis, and Mailpit are needed) and a filled-in `.env` (see the README). The PDF tests also need Pango on the machine (`brew install pango`, D-127).

| Purpose | Command |
|---|---|
| Every repository check (file lengths, their self-tests, secret scan) | `scripts/ci/repository-checks.sh` |
| Every backend check (the same steps as CI) | `scripts/ci/backend-checks.sh` |
| Backend tests only | `cd backend && uv run pytest` |
| One test file or test | `cd backend && uv run pytest tests/shared/query/test_pagination.py -k walking` |
| One module's tests | `cd backend && uv run pytest app/modules/organizations` |
| Lint, format, and types | `cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy app tests migrations` |
| The command-line tools' tests | `cd backend && uv run pytest tests/cli` |
| Rewrite the API contract after an intended API change (D-079) | `cd backend && UPDATE_CONTRACTS=1 uv run pytest tests/core/test_openapi_contract.py`, then `cd mobile && npm run api:types` |
| File-length check | `node scripts/check-file-lengths.mjs` |
| File-length self-tests | `node --test 'scripts/**/*.test.mjs'` |
| The worker's tests (outbox dispatch and cleanup tasks, D-087) | `cd backend && uv run pytest tests/workers` |
| Run a worker and beat locally, beside the API | `cd backend && uv run celery -A app.workers.celery_app worker --queues default` and `uv run celery -A app.workers.celery_app beat --schedule /tmp/ems-erp-beat` |

`backend-checks.sh` runs, in order:

1. `uv sync --locked`
2. Ruff lint and format check
3. mypy (strict)
4. the single-migration-head check
5. `alembic upgrade head` and `alembic check` (no drift between the models and the migrations)
6. pytest
7. `pip-audit` on the locked dependencies

Mobile (needs Node.js 24; run from `mobile/`):

| Purpose | Command |
|---|---|
| Every mobile check (the same steps as CI) | `scripts/ci/mobile-checks.sh` (from the repository root) |
| Tests | `npm test` |
| One test file | `npm test -- src/features/startup/tests/StartupScreen.test.tsx` |
| Lint, format, and types | `npm run lint && npm run format:check && npm run typecheck` |
| The API types match `contracts/openapi.json` | `npm run api:types:check` |

- React Native Testing Library 14's `render`, `fireEvent`, `rerender`, and `unmount` return promises: await every one. ESLint's typed `no-floating-promises` fails on one that isn't (D-080).
- `renderRouter` turns on Jest's fake timers; the shell tests hand back real ones after each test.
- Icons are characters of the icon font and hidden from screen readers: find one with `getByText(glyphOf('check'), { includeHiddenElements: true })` (`@tests/utils/icons`). React Native Testing Library builds a button's name from every character inside it, as iOS does, so a glyph in a name shows up in a test (D-081).
- The network: `jest.setup.ts` mocks `expo-network` as connected. A test goes offline with `onlineManager.setOnline(false)` (TanStack Query) and sets it back afterwards, or calls the listener the app registered, `jest.mocked(addNetworkStateListener).mock.calls.at(-1)![0]`. TanStack Query runs the network check again whenever a first subscriber arrives, so a one-off mocked answer can be used up early; drive changes through the listener.
- Lists: a `FlatList` calls `onEndReached` only once it knows its content's size, so fire `contentSizeChange` before `fireEvent.scroll` (`src/components/tests/DataList.test.tsx`).
- Screens through the real routes: `startApp(url)` from `@tests/utils/appRouter` opens the app at any route, as a cold start or an email's link would (`/reset-password?token=…`). Use `resetApp` before and `settleApp` after each test. `apiWith(overrides)` answers as the API of a signed-in user. The file still needs its own `jest.mock('@/api/client', …)`.
  - `resetApp` also puts the device's preferences back to a fresh install's (no language chosen, the system theme, Western digits), so a test that sets one never changes the next (D-083).
  - `apiWith` matches the URL only. Where one URL has several methods, such as `GET` and `DELETE /me/mfa`, answer with a handler that reads `config.method` (`src/features/security/tests/twoStep.test.tsx`).
  - A screen behind a pushed one is frozen, so after going back, wait for what changed with `findBy…`.
  - The device's time zone in Jest is `America/New_York` (the `expo-localization` mock). Use midday UTC timestamps when a test reads a date, so the day doesn't change.
  - TanStack Query retries a failed read after a 5xx with a delay that fake timers don't reach. Test a read's error state with an answer it doesn't retry, such as `429`.
  - Step-up: answer the protected route with `403 reauthentication_required` until `/auth/reauthenticate` has been called, then type the password into the sheet ("Confirm it's you").
  - The window size: mock `Dimensions.get` (`src/components/tests/dashboard.test.tsx`); `useWindowDimensions` reads it.
  - `apiRoutes(routes, overrides)` answers by method and URL (`'put /branding'`); a route may be a handler, such as one that echoes the body it was sent. Read what a screen sent with `requestsTo('put', url)[0]?.data` (P1-24).
  - Date fields use `@react-native-community/datetimepicker`. To pick a day on iOS, fire `change` on `date-field-picker` with `{ nativeEvent: { timestamp, utcOffset: 0 } }` (`src/components/tests/dateField.test.tsx`).
- A component that sets its screen's title (`ScreenContainer`'s `title`, and so `ListScreen`, `FormScreen`, and `HubScreen`) needs a navigator: render it as the `index` route of a small `renderRouter` with a `Stack` layout inside the providers (`src/components/tests/screenShells.test.tsx`).
- On the simulator: after changing code while Expo runs, Expo Go may keep running the bundle it has cached even when relaunched. Restart Expo with `--clear` before checking a change (P1-23).
- Biometrics on the simulator (P1-25) need a development build: Expo Go carries no Face ID usage text, so `authenticateAsync` answers `missing_usage_description`. Build and install one with `cd mobile && npx expo run:ios --port 8082` (`ios/` is generated and ignored); later runs only need `npx expo start --dev-client`. Enroll Face ID with `xcrun simctl spawn booted notifyutil -s com.apple.BiometricKit.enrollmentChanged 1`, then `… notifyutil -p com.apple.BiometricKit.enrollmentChanged`; answer a prompt with a matching face with `… notifyutil -p com.apple.BiometricKit_Sim.pearl.match`. The simulator's keychain doesn't enforce `requireAuthentication`: reading a protected item asks for nothing, and an enrollment change doesn't invalidate it, so those two behaviours are checked on a real device.
- Metro started with `CI=1` doesn't watch files: restart it after changing code.
- **A Jest worker that dies with `SIGSEGV`** isn't a failing test. Jest reports "A jest worker process was terminated" and loses that worker's suite. It happened four times during P2-10 on Node 24.13.0, each time in V8's garbage collector (`ClearStaleLeftTrimmedPointerVisitor` in the crash report), never in the same suite. Run the suite again, and count the run only when every suite ran. CI uses the newest Node 24. This Mac's crash reports show it nine times between 2026-12-16 and 2026-12-17. A fault like it is described for V8 13.x, which Node 24 uses: compiled code that is used again in a new context, as Jest does for every test file, with V8 14.1 (Node 25) said to have the fix ([CVE-2026-129310](https://security-tracker.debian.org/tracker/CVE-2026-129310)). That it is the same one isn't shown.
- Files, live updates, and actions (P2-10, D-096):
  - `jest.setup.ts` mocks the pickers, and replaces `expo-file-system` and `WebSocket` with the fakes in `@tests/utils` (`fakeFileSystem`, `fakeWebSocket`). The connection itself is tested in `src/api/tests/live.test.ts` (the close codes, the growing waits, a renewed token), and what the app does with it in `src/features/notifications/tests/`.
  - `confirmWith(label)` (`@tests/utils/confirm`) presses a button of the platform's alert; undo it with `jest.restoreAllMocks()`. `requestsTo(method, url)` also shows the `Idempotency-Key` that was sent.
  - What a screen turns into the API's body is tested as plain functions beside it: a workflow's stages, a form's fields, conditions, an event's times, an entry's lines and totals.
- Working offline (P3-06, D-105):
  - `jest.setup.ts` replaces `expo-sqlite` with `fakeSqlite` (`@tests/utils`): real SQL over Node's own SQLite, in a file per test. `storedRows(table)` reads what is on the device; `sqlite.cipher = false` is a build without SQLCipher, and `sqlite.openFails` a file that can't be opened. It encrypts nothing: that the store is unreadable without its key is checked on a development build.
  - `signedInDevice()` opens the store as a session does, and `syntheticChange()` is a change to send (`@tests/utils/offline`).
- Where the device is (P3-07, D-106): `jest.setup.ts` mocks `expo-location` as allowed and at a synthetic place. `Location.requestForegroundPermissionsAsync` is a `jest.fn()`, so a test can refuse it once. `storedRows` and `onlineManager.setOnline(false)` show what waits without a network.
- On a device or simulator, the offline store needs a development build: Expo Go has no SQLCipher, so there the app keeps nothing and works online only. After pulling P3-06, make the build again (`npx expo run:ios --port 8082`).
- Motion and touch (D-119): `jest.setup.ts` replaces the worklets with plain functions, and animations jump to their end, so a test sees what the user sees once they finish.
  - Reanimated's own mock makes a new shared value on every render. `@tests/utils/sharedValue` gives one that stays, which a swiped row needs.
  - `expo-haptics` is a mock: `expect(Haptics.selectionAsync).toHaveBeenCalled()`.
  - How the device draws glass is tested in `src/components/tests/glass.test.tsx`, with the platform, its version, and the user's setting for transparency. That text on it can be read is tested in `src/theme/tests/contrast.test.ts`.
  - Expo Go for the SDK has every native package of the redesign. A development build must be made again after pulling it.
- That both platforms still build, without a device: `cd mobile && npx expo export --platform all --output-dir <a temporary folder>`.
- A navigator's screen options: replace `Stack` in a `jest.mock('expo-router', …)` and read `jest.mocked(Stack).mock.lastCall?.[0].screenOptions` (`src/navigation/tests/statusBar.test.tsx`).
- Phase gates: the evidence for each criterion, the walk-through on the simulator, and the screenshots are kept in `docs/gates/` ([Phase 1](gates/PHASE_1_GATE.md), [Phase 2](gates/PHASE_2_GATE.md), [Phase 3](gates/PHASE_3_GATE.md)). The Phase 1 walk-through was driven by temporary code until end-to-end tests run in CI (D-086).

`mobile-checks.sh` runs `npm ci`, ESLint (warnings fail), the Prettier check, TypeScript, the API-types check (D-079), Jest (`--ci`), and `npm audit` on the runtime dependencies at the `high` level (D-076).

## 3. Backend Test Layout

| Folder | What it covers |
|---|---|
| `backend/tests/core/` | Configuration, localization and module catalogs, logging and redaction, the error envelope, the request-context middleware, the app-version check (`426`), the authorization contract, the module check (`module_disabled`), `Idempotency-Key` through the HTTP stack and each POST route's policy (`test_idempotency_api.py`, `test_idempotency_policy.py`), and startup route checks, health endpoints, the app factory, and module boundaries (imports between modules go through `interface.py`, D-061) |
| `backend/tests/cli/` | The command-line tools (D-075): the bootstrap (organization, account, system role, security event, every refusal, recovery after revocation), the permission sync, and the synthetic seed (counts, labels, the refusal in production, re-runs that change nothing, a revoked role given back, the password asked once). They run on the test session, so their commits are savepoints. |
| `backend/tests/workers/` | The worker's tasks run as Celery runs them, on the test database: dispatch, a full batch starting another run, the cleanup of dispatched events and of expired idempotency keys, the Celery configuration, and the beat schedule (D-087) |
| `backend/tests/workflows/` | Whole business workflows over the API, across modules, as the people would act: Workflow D, part 1 (from joining to what payroll will read) since P3-14. Each step uses the modules' own test support, on one clock. A rule of a single module is tested in that module. |
| `backend/tests/db/` | Migrations (upgrade, drift check, downgrade, upgrade again on a scratch database), database roles and privileges, savepoint isolation, the base model mixins |
| `backend/tests/shared/` | Shared services and schemas: the query helpers (parsing, cursors, keyset pagination against PostgreSQL, an end-to-end list endpoint), constraint-to-error mapping, optimistic locking, PATCH semantics, the shared field types, the usage-check registry, advisory locks, feature-flag declarations and the account security policy, and the audit writer (`shared/audit/`: capture, redaction, savepoints, chains, tampering, append-only privileges and triggers, concurrent commits), the state machines, the outbox (declaring, emitting, dispatching, retries, giving up, skipping a locked event), and the idempotency-key service (the request hash, the key's lock, storing, expiry), and documents as PDFs (`shared/pdf/`: the bundled fonts only, a logo written into the page, the fetcher that refuses every other file and the network, escaped and strict templates, text direction, numbers, and days; D-127). `tests/support/pdf.py` reads a PDF's fonts and images without a PDF library |
| `backend/tests/support/` | Helpers only, not tests: the shared fixtures (`fixtures.py`, loaded by `backend/conftest.py`), test-database lifecycle, fixture models, factories, HTTP clients (`http.py`, including `module_client`), the authentication and authorization doubles (`access.py`), the endpoint table and request helpers (`api.py`; an endpoint that requires an `Idempotency-Key` is marked `keyed`), schema-test helpers (`constraints.py`), advisory-lock inspection, and `until_someone_waits`, with which a test of two changes at once makes one wait for the other instead of leaving it to timing (`locks.py`), and security-event queries (`audit.py`) |
| `mobile/src/**/tests/` | Mobile tests beside the code they cover: Jest with `jest-expo` and React Native Testing Library (`render` is asynchronous in version 14). `@/` resolves to `mobile/src/`. The theme's tests check every contrast pair of DESIGN_SYSTEM §3, branding and its fallbacks, the provider, and snapshots of every token (`src/theme/tests/`). The localization tests check that English and Arabic have the same keys and interpolation variables, the formatters in both digit styles, and every outcome of the language switch (`src/localization/tests/`). The API tests run the real client over a mocked transport (`mockTransport`): the headers, one refresh for requests failing together, a lost or rejected refresh, the session endings, and the retry policy (`src/api/tests/`). The session tests cover start, restore, every ending, organization changes, and writes in flight at sign-out (`src/providers/tests/`, `src/storage/tests/`). The permission tests cover the checks, the module rule, and the guards (`src/permissions/tests/`). The shell tests render the real `app/` routes with `renderRouter` from `expo-router/testing-library` against the mocked API, from a cold start to sign-in, MFA, Home, and sign-out, and going offline (`src/navigation/tests/`). The component tests cover each shared component's states, both themes where they differ, Arabic, and its accessible names (`src/components/tests/`); `DynamicForm`'s rules (conditions, decimals, the values sent, the Zod schema) are tested without rendering, and the form itself through its fields' accessible names; the shared hooks are in `src/hooks/tests/`. A feature's screens are tested through the real routes against its API, answered by a helper of the feature's own, such as `answerCrm` and `answerSales` (`src/features/*/tests/`). The quotation's tests cover what each status offers, costs shown and sent only with their grant, the customer's steps with the `Idempotency-Key`, two revisions compared, and the PDF opened in the language chosen (P4-07). |
| `mobile/tests/` | Shared test helpers (`tests/utils/`, imported as `@tests/...`: `renderWithProviders` renders with a language, a theme mode, branding, and a fresh query client; `mockTransport` answers Axios requests and records them; `mockApi` puts the app's real client on that transport, as `jest.mock('@/api/client', …)`; `bootstrap` builds a synthetic bootstrap and tokens; `icons` gives an icon's glyph). `jest.setup.ts` keeps SecureStore in memory and reports the network as connected. An item stored with `requireAuthentication` answers as the device's biometrics would, set by `setBiometrics` in `tests/utils/biometrics.ts`: they match, the prompt is cancelled, or the enrolled ones changed. `expo-local-authentication` reports strong biometrics and a confirmed prompt unless a test says otherwise. Also here are the tests of the ESLint design and hardcoded-text rules, which lint sample code (`tests/lint/`). |
| `backend/app/modules/<module>/tests/` | Each module's own tests (D-057). `organizations` and `employees` each have an access matrix over all of their endpoints, API tests per resource, and database-constraint tests. `employees` also tests its public interface, the structure usage checks, the locks its rules take, and races between real transactions over contracts, the end of an employment, personal details, the limit of contacts, and the primary bank account (`test_concurrency.py`). `tests/profiles.py` adds a colleague with one of everything the HR profile keeps (P3-01, P3-02). Its file tests install `documents` too, whose routes open the files (`test_files_api.py`). `access` compares `effective_access` with the resolver over the whole catalogue (`test_effective.py`). `settings` tests the policies through real sign-in and the real resolver (`test_policy_enforcement.py`), the bootstrap contract (`test_bootstrap_contract.py`), and document numbering with two synthetic document types (`numbering.py`), including two real transactions that take numbers from one counter (`test_numbering_allocation.py`). `attendance` builds on the calendar's `Agenda`: its `Workforce` adds shifts, schedules, and who has them, and `planned` asks what somebody works on some days (`tests/support.py`). It switches `module.attendance` on, which starts off until Phase 3 is signed off. Its `Timeclock` checks people in and out at chosen moments, and `test_record_races.py` runs two real transactions at once over one person's day, a correction, and the closing job (P3-05). `leave` builds on both: its `Desk` (`tests/desk.py`) sets up types, policies, and an approver, runs the settling job, and sets the module's time through `Desk.now`. The arithmetic is tested without a database (`test_accrual.py`, `test_account.py`, `test_counting.py`, `test_conditions.py`), and `test_concurrency.py` runs real transactions at once over one balance. Its ledger is append-only, so that test deletes its entries as the owner of the table (P3-08). `timesheets` has an `Office` (`tests/support.py`), which saves weeks, sends them, and decides on them, at `Office.now`. `test_concurrency.py` saves one week from two devices at once (P3-10). `employee_services` has a `Counter` (`tests/support.py`), which sets up services, sends requests, runs the outbox, and does the orders, at `Counter.now`; `communication` has a `Board`, whose `sees` checks that a page and the list agree on who reads an announcement (P3-12). `crm` has a `SalesOffice` (`tests/support.py`) with a manager and engineers who see only their own. `test_scopes.py` follows what a narrow grant reaches, and `test_concurrency.py` qualifies one lead twice at once, and takes a stage out of use while something moves into it (P4-01, P4-02). `documents` has `Shelves` (`tests/shelves.py`): a record type of the tests' own, `tests.shelf`, that documents are linked to, with who sees each shelf and who may change it, and a module switch of its own. `crm/tests/test_documents.py` links documents to real customers and opportunities (P4-03). `sales` builds on the CRM's `SalesOffice` with `Quoting` (`tests/support.py`), which makes quotations directly in any status, with a costed line, and sets up the organization's approval for quotations. `test_approval_api.py` runs the real engine, SoD-07 included; `test_boq_api.py` and `test_scopes.py` check that costs leave the API only with `sales.quotations.cost_view`, and `test_audit.py` that the audit trail keeps none (P4-05). The quotation's PDF is built and laid out without a database in `test_document.py`, which checks in both languages that no cost reaches it, and over the API, with the files in MinIO, in `test_pdf_api.py` (P4-06). Setting up an approver and deciding a task are shared: `approved_through` and `decide_latest` (`approvals/tests/requests.py`). `tenders` builds on the same office with `Tendering` (`tests/support.py`), which makes tenders directly in any status, as the services would leave them, with their submission deadline. `test_access_matrix.py` covers every endpoint; `test_tenders_api.py` the offers, handing in by the deadline, and the outcomes; `test_deadlines_api.py` the deadlines; and `test_notices.py` the reminder job, run with a fixed clock (P4-08). |

## 4. Test Database Lifecycle

1. The test settings derive a database named `<database>_test` from the configured database, for example `ems_erp_test`. The harness refuses to run with production settings, or when the derived name is not a plain identifier.
2. At the start of the session, the test database is dropped (if it exists) and created again, as `ems_owner`.
3. Alembic migrates it to `head`. Tables used only by tests (`tests/support/models.py`) are then created from their own metadata, so Alembic never sees them.
4. Tests connect as **`ems_app`**, the same least-privilege role the API uses (D-045). A missing grant therefore fails a test.
5. Each test that uses `db_session` runs in a transaction that is always rolled back. Commits in the code under test become savepoints, so tests never see each other's data.
6. At the end of the session, the test database is dropped.

The migration tests use a second scratch database, `<name>_migrations_test`, so a downgrade never disturbs the main test database.

## 5. Writing Tests

- **Async:** tests are `async def` and run on one session-wide event loop (pytest-asyncio, `asyncio_mode = auto`).
- **Database fixtures:** use `db_session` for repository and service tests. Use the factories in `tests/support/factories.py` and in each module's `tests/factories.py`, and add a factory per model as modules arrive.
- **HTTP tests:** build an app with `app_with_routers(settings, router)`, and call it through `running_client(app)`. That runs the app's lifespan and uses httpx's ASGI transport, so there is no network and no real server.
- **Errors:** assert on the stable `error.code` and the HTTP status, never on the localized message text.
- **Pagination and filters:** compare paged results against an ordering computed in Python, and walk every page. Ties and `NULL` values must be present in the fixture data.
- **Permissions and isolation** (from P1-08): every module tests the denied case and access from another organization, not only the allowed case.
  - Module tests install the doubles from `tests/support/access.py` with `install(registry, grants)`. A `Caller` sends `X-Test-User` and `X-Organization-ID`, and a `GrantTable` holds `(user, organization) → {permission: scope}`. The header authenticator creates the caller's synthetic account on first use, because records name their authors (D-066). The grant table replaces the `access` resolver. The `access` module's own tests also use `access_client`, which keeps the real resolver, so grants come from role assignments, templates, and placements in the database (P1-12).
  - The `auth` tests sign in for real: `signed_in_client(settings, db_session, grants)` installs every module, keeps the real authenticator, and takes only permissions from the grant table.
  - A module lists its endpoints in `tests/endpoints.py`, each with its permission and a valid request body. `test_access_matrix.py` runs every endpoint without credentials, without an active organization, without its permission, from an organization the caller has no role in, and with each scope narrower than allowed. It also checks lists, record actions, and creates against another organization's data. One test fails if the table and the module's routes differ, so a new endpoint can't skip the matrix.
  - Copy `app/modules/employees/tests/` as the pattern for the next module. A module's tests may reuse the factories and fixtures of the modules it depends on, through their `tests` packages: `employees` builds its structure with the `organizations` factories (D-061).
- **The test client** for a module is `module_client(settings, db_session, grants, *module_ids)` (`tests/support/http.py`). It uses the real app factory with only those modules installed, and overrides the session dependency with `db_session`. `extend=` adds test-only registrations, such as a numbered document type. Like the real dependency, the override rolls back whatever a request didn't commit, so tests store ids rather than ORM objects across requests.
- **Sign-in tests:**
  - The test settings use fixed synthetic signing keys (`TEST_JWT_KEYS` in `tests/support/fixtures.py`) and the minimum Argon2 cost, so signing in takes milliseconds.
  - Rate limits live in the shared Redis. Each test client gets its own peer address from 198.18.0.0/15 (RFC 2544), starting at a random offset. Synthetic emails carry a random suffix. Each run also gets its own key namespace (`rate_limit_namespace` in the test settings, D-067), so limits never carry over between tests or reruns, even for synthetic employee codes, which repeat.
  - Tests that need more attempts than a limit allows use an `unlimited_client` (settings with `rate_limits_enabled=False`). The limits themselves have their own tests.
  - Time-based rules (backoff, lock, reuse window, idle sessions) are tested by moving the stored timestamps into the past, never by sleeping.
- **Email** (from P1-10, D-067): emails are sent over SMTP to Mailpit, which is part of the Compose stack and of CI. `tests/support/mailpit.py` reads them back through Mailpit's API (`MAILPIT_API_URL`, by default `http://localhost:8025`):
  - `only_email_to(address)` waits for the email and returns its subject, text, HTML, language, and the app link and token in it.
  - `emails_to(address, expected=n)` returns every email to the address, newest first.
  - The test client returns after the request's background tasks, so the email has been sent by then. `expected=0` checks that nothing was sent.
  - Every test account has a unique address, so tests never see each other's emails. Mailpit's own limit prunes old messages.
  - The password-reset and email-verification tests (`app/modules/auth/tests/`) run each flow end to end: the request, the email, the link's token, and its use.
- **MFA and step-up** (from P1-11): `app/modules/users/tests/mfa.py` turns TOTP on directly (`enable_totp`) and makes codes like an authenticator app (`code(secret, steps_from_now)`).
  - A code is accepted once per 30-second step. A test that needs several uses the next step (`steps_from_now=1`), never a sleep.
  - The header authenticator treats callers as just signed in. Send `STALE_AUTHENTICATION` (`tests/support/access.py`) to test a `403 reauthentication_required`.
  - With real tokens, move `auth_sessions.authenticated_at` into the past instead.
  - Without `DATA_ENCRYPTION_KEYS`, tests seal TOTP secrets with one random key per process.
- **Audit** (from P1-13, D-073):
  - Audited models write their events when the outermost transaction commits. In `db_session` that is a savepoint release, which writes nothing, so a test that checks events calls `db_session.commit()` and reads `audit_events` before the rollback.
  - `tests/support/audit.py` returns the security events of an account (`security_events_of`) and the details of the latest event of a type (`security_details`). Module tests assert both the change and its event.
  - The fixture model `AuditedItem` (`tests/support/models.py`) has a redacted column, a `*_hash` column, and an ignored column, so the kernel tests need no module.
  - Tampering tests use `owner_session` (`tests/shared/audit/conftest.py`), a session as the owner role whose transaction is always rolled back. The chain tests switch the append-only trigger off inside it and then change, delete, or renumber events. The immutability tests run each change as `ems_app` (`permission denied`) and as the owner with the trigger on (refused by the trigger).
  - The concurrency test commits for real, on a chain of its own, so other tests never see its rows.
- **Settings** (from P1-14, D-074):
  - The configuration cache lives in the shared Redis and doesn't roll back with the test. The `settings` tests clear `{namespace}:settings:configuration:*` after each test. Other modules write a flag choice with `choose_flag` (`app/modules/settings/tests/configuration.py`) before the first request that reads the organization's configuration, and each test's organizations are new, so no stale value is read.
  - A policy row is written with every rule: `record_values(AccountPolicy(...))`.
  - Test passwords must not contain words from the account's email or name: the test emails contain `synthetic`, so a password with it is refused as `too_common`.
  - The bootstrap contract `contracts/bootstrap.schema.json` is generated from the response schema. After an intended change, regenerate it with `UPDATE_CONTRACTS=1 uv run pytest app/modules/settings/tests/test_bootstrap_contract.py` and commit it with the change.
- **Outbox and idempotency keys** (from P2-01, D-087):
  - Dispatcher tests give the dispatcher a session factory on the test's own connection (`join_transaction_mode="create_savepoint"`), so whatever it commits is rolled back with the test. A due event is made by moving `available_at` into the past, never by sleeping.
  - Two behaviours need real commits on two connections: that a worker skips an event another worker holds, and that a second request with the same key gets `409 request_in_progress`. Those tests commit to the test database and delete their rows afterwards. The keyed HTTP tests (`tests/core/test_idempotency_api.py`) commit for real too, because the middleware opens its own transaction. They therefore use the app's real session dependency, never `module_client`'s override, and an authenticator that writes nothing. Their audit events stay, on a chain of their own.
  - The worker's tests are synchronous: a task calls `asyncio.run`. They replace `runtime.worker_settings` and `runtime.worker_registry`, and they replace a task's `.delay` where it would enqueue another run.
- **Approvals** (from P2-03, D-089):
  - `app/modules/approvals/tests/support.py` registers synthetic approvable types (`approvals.test_request`, with a choice and a boolean fact) whose hook records every outcome (`HookLog`). Other modules' tests can reuse it through the `tests` package.
  - `Staff` makes people who can approve: an account with an employee record in the organization, with an optional manager, department, or head flag. `published_workflow` writes a published version directly; the HTTP tests build drafts through the API.
  - `Review` drives the engine as the owning module and the approvers do, in the test's session. API tests commit their setup first, because a refused request rolls back whatever wasn't committed.
  - A narrow `approvals.requests.view` grant needs a real reach, so that test uses `access_client(settings, db_session, extend)`, with the real resolver and role assignments.
  - The escalation job gets a session factory on the test's own connection (`job_sessions` in `tests/support/jobs.py`). Three races need real commits on separate connections, and delete their rows afterwards (`test_concurrency.py`): two approvers of an `any` stage, two submissions of one record, and the escalation job passing over a request an approver holds.
  - Request types and forms (from P2-04, D-090): `app/modules/approvals/tests/requests.py` builds a form schema (`form_schema`, `section`), a form version (`form_version`, published unless told otherwise), a request type (`request_type`), and generic requests as drafts (`draft_request`) or in review (`submitted_request`, which submits through the engine with the `request_type` fact). The form checks (`test_form_checks.py`) and value checks (`test_form_values.py`) call the services directly, one rule per case; `test_request_routing.py` runs the Phase 2 acceptance scenario: one workflow routes three request types, sequential, parallel, and conditional on the amount, with a delegation limited to one type, an escalation, a return, and a resubmission on the pinned version.
  - Restricted values (P3-01): test that the value is in no response that doesn't exist to give it out, not in the audit trail's `changes`, not in a log record, and not readable in the stored row. A sealed value is also copied to another record, where it must not open.
  - Other modules' records are reached only through their `interface` or their `tests` package (`tests/core/test_module_boundaries.py`): `switch_module` (`settings`) switches a module off for one organization, and `suspend` (`employees`) suspends an employee without the employment rules.
- **Notifications and live updates** (from P2-05, D-091):
  - `tests/support/events.py` finds the events a change emitted (`latest_event`), and `tests/support/jobs.py` dispatches them (`dispatch`) and collects the live messages instead of publishing them (`Published`), all on the test's own connection.
  - `app/modules/notifications/tests/support.py` registers synthetic types: a plain one, a mandatory one, one kept in the app only, one that tells nobody, and one that fails. Each module tests its own types' recipients beside its events (`approvals/tests/test_notices.py`).
  - The delivery tests send real email to Mailpit and check that only the preview is in it. The push tests use a fake gateway, because none is built in (Q-018).
  - The socket has two kinds of test. `test_live_socket.py` drives `LiveSocket` with a fake socket and short intervals, one rule per case, without sleeping for real time. `test_live_api.py` connects to the app over ASGI with real tokens and Redis (`tests/support/websocket.py`).
  - `test_messages.py` checks every installed type: its texts exist in both languages, and its preview uses no value.
- **Files and documents** (from P2-06, D-092):
  - File tests use the real MinIO of the Compose stack, never a fake. The `storage` fixture gives each test a bucket of its own and removes it with everything in it. They need `STORAGE_*` in `.env`, and fail with a message that says so.
  - `tests/support/files.py` makes synthetic files: PDFs, images with camera and GPS metadata, Office files, and drawings. `stored_file` writes the row of an inspected file without bytes, for tests that don't read them.
  - `tests/support/clamav.py` is a fake scanner that speaks ClamAV's protocol over a real socket.
  - `tests/shared/files/` tests the inspection, the uploads, the downloads, and the jobs with a synthetic module that owns files. `app/modules/documents/tests/support.py` (`Library`) makes an organization's folders, documents, versions, and policies directly.
  - Time is never waited for: the jobs take `now` or `today`.
- **Calendar** (from P2-07, D-093):
  - `app/modules/calendar/tests/support.py` (`Agenda`) makes an organization's people, work calendars, holidays, and events directly. `ahead(days, hour)` gives a time relative to today, and the reminder job takes `now`, so no test waits or depends on the date it runs.
  - `test_working_time.py` tests the working-day arithmetic as plain functions, one rule per case. `test_visibility.py` checks that an event's page, its place in the list, and `can_update` always agree.
  - Endpoints under another record's path, such as a calendar's holidays, name it as `parent` in the access-matrix table (`tests/support/api.py`).
- **Global search** (from P2-08, D-094):
  - `app/modules/search/tests/` installs every module with a source and switches all their flags on. `test_visibility.py` checks, source by source, that search finds exactly what the module's own list would show.
  - A module that adds a `SearchSource` adds its cases there, through the factories in its `tests` package. `tests/shared/test_search.py` covers the normalization, one form per case.
- **Finance** (from P2-09, D-095):
  - `app/modules/finance/tests/support.py` (`Books`, and `Ledger` for books that are ready to post to) makes accounts, journals, periods, rates, and entries directly. A `Line` is an account and a signed amount.
  - The invariants of ACCOUNTING_RULES §1 each have their tests: `test_posting_api.py` and `test_reversal_api.py` by hand, `test_interface.py` for other modules' documents, `test_conversion.py` for rounding as plain functions, and `test_schema.py` for the constraints.
  - `test_ledger_guards.py` writes to the tables directly, as code that skips the services would, and checks that the triggers refuse it.
  - `test_concurrency.py` posts the same document several times at once, and locks a period while an entry goes into it. It commits for real. Nobody can delete a posted entry, so its cleanup connects as the owner of the tables and switches their triggers off for one transaction.
  - A module that posts adds its kinds to ACCOUNTING_RULES §5: `tests/shared/test_postings.py` compares the two.
- **Never run pytest beside another pytest run:** every session drops and recreates the same `<database>_test`, so a second run breaks the first one's database partway through.
- **Keep the machine awake during a full run** (on macOS, `caffeinate -is scripts/ci/backend-checks.sh`). If it sleeps for longer than an access token lasts (15 minutes), the test that was running gets a correct `401` and fails.
- **Concurrency rules** that use advisory locks (D-060): the transactional test session can't run two transactions at once, so a test checks that the change holds the right lock when it commits (`tests/support/locks.py`). PostgreSQL then makes a concurrent change wait.

## 6. Continuous Integration

`.github/workflows/ci.yml` runs the same two scripts on every push to `main` and every pull request (D-047). The backend job uses PostgreSQL 18.7, Redis 8.12.2, and Mailpit 1.35.1 service containers, and starts the MinIO image of `docker-compose.yml` in a step. A one-off step creates `ems_app` with the same script Docker Compose uses. Another installs Pango and HarfBuzz with apt, for the PDF tests (D-127). There is no GitHub repository yet, so CI has only run locally so far.
