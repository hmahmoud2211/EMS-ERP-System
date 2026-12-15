# Implementation Status

> Update this file after every implementation session (Rule §26).

## Current Phase

**Phase 0 (Architecture and Planning) was signed off by the owner on 2026-12-14.**

**Phase 1 (Core Foundation) is in progress.** P1-01 to P1-21 are done and merged into `main`, the last on the branch `feature/shared-components`. The backend part of Phase 1 is complete. The mobile app has its foundation, theme, localization, API layer, session, tab shell, and the shared components for lists, details, forms, feedback, and offline, and it signs in against the API. Next is P1-22 (the remaining authentication screens).

## Completed

| Date | Item |
|---|---|
| 2026-12-14 | Engineering rules: `CLAUDE.md`, `docs/DEVELOPMENT_RULES.md`, `docs/DECISIONS.md` (D-001 to D-010) |
| 2026-12-14 | Phase 0 deliverables (requirements §40, items 1–12): |
| | **Architecture:** ARCHITECTURE (architecture, repository structure, module dependency graph), MODULE_REGISTRY |
| | **Data and access:** DATABASE_SCHEMA (proposed ERD), PERMISSIONS (role and permission matrix) |
| | **Business logic:** BUSINESS_WORKFLOWS (workflows A–G), ACCOUNTING_RULES |
| | **Design and interfaces:** SCREEN_INVENTORY, DESIGN_SYSTEM, API_CONVENTIONS, SECURITY |
| | **Planning:** PROJECT_CONTEXT (scope, assumptions, Q-001 to Q-034, R-001 to R-018), DEVELOPMENT_ROADMAP (phases, backlog, acceptance criteria) |
| | **Source and tracking:** PRODUCT_REQUIREMENTS (verbatim), CHANGELOG, an updated CLAUDE.md, DECISIONS D-011 to D-043 |
| 2026-12-14 | Revision: the HR module owns reporting lines, and the basic employee record moves into Phase 1 (D-036) |
| 2026-12-14 | Phase-1 question defaults accepted (D-043). **Phase 0 signed off.** D-016 to D-041 are now Accepted. |
| 2026-12-14 | **Phase 1, increment 1 (P1-01 to P1-07)**, on branch `feature/core-foundation`: |
| | **P1-01:** git repository, `.gitignore`, `.editorconfig`, `.gitattributes`, `.env.example`, README; `uv` installed |
| | **P1-02:** `docker-compose.yml` with PostgreSQL 18.7, Redis 8.12.2, MinIO (Chainguard build), Mailpit; healthchecks; the `ems_app` role created on first start (D-044, D-045) |
| | **P1-03:** `scripts/check-file-lengths.mjs` with 29 self-tests |
| | **P1-04:** `.github/workflows/ci.yml` and the shared scripts in `scripts/ci/`; gitleaks and pip-audit (D-047) |
| | **P1-05:** backend skeleton: app factory, settings, async database session, Redis client, base model mixins and naming convention, AR/EN error envelope, request-context middleware, JSON logging with redaction, health endpoints, module registry |
| | **P1-06:** Alembic (first migration: privileges for the app role) and the PostgreSQL test harness (D-046) |
| | **P1-07:** shared query helpers: allowlisted filters, sorting and search; keyset pagination with fingerprinted cursors; the `ListQueryDependency` with OpenAPI parameters (D-049) |
| | **Docs:** TESTING.md created; DECISIONS D-044 to D-050; API_CONVENTIONS, SECURITY §12, DATABASE_SCHEMA §1, PROJECT_CONTEXT (R-019) and CLAUDE.md commands updated |
| 2026-12-14 | Increment 1 fast-forward merged into `main` (owner request) |
| 2026-12-14 | **P1-08 `organizations`**, on branch `feature/organizations`: |
| | **Kernel:** the authorization contract (authenticator and permission-resolver slots, `require_permission`, `require_authenticated`, `public_access`, `X-Organization-ID`), fail-closed defaults, and startup checks that every route declares one access rule (D-051) |
| | **Kernel:** tenant mixin, data scopes, `guarded_write` and `delete_unreferenced` (constraint violations become field errors), `ensure_version`, PATCH semantics with `non_nullable` fields, shared field types (codes, names, email, phone, country, currency, timezone), module message catalogs (D-056) |
| | **Reference data:** `currencies` and `countries`, seeded from CLDR and ISO 3166 (249 countries; EGP, SAR, OMR, USD, EUR active) (D-055) |
| | **Module:** organizations, branches, the department tree (materialized path, subtree moves), teams, and job positions. 34 endpoints with list, get, create, update, activate, deactivate, and delete (except organizations, which are only deactivated). 7 permissions. Composite foreign keys keep links inside one organization (D-052 to D-054). |
| | **Tests:** 408 module tests: the access matrix (every endpoint × no credentials, no organization, missing permission, foreign organization, each narrow scope; isolation of lists, record actions, and creates), API tests per resource, database-constraint tests |
| | **Docs:** DECISIONS D-051 to D-057; DATABASE_SCHEMA §2–§3 as built; API_CONVENTIONS §3, §7, §8, §9, §16, §17; PERMISSIONS §3–§4.1; TESTING |
| 2026-12-14 | P1-08 fast-forward merged into `main` (owner request) |
| 2026-12-14 | **P1-08b `employees`**, on branch `feature/employees`: |
| | **Module:** the HR-owned employee record: code (unique in the deployment), AR/EN names, work contacts, placement (branch, department, team, position), direct manager, head and lead flags, joining and leaving dates, status. 11 endpoints: list, get, create, update, delete; suspend, reinstate, end employment; the directory list, entry, and reporting line. 5 permissions (D-059). |
| | **Rules:** the placement must fit together; managers are active, in the same organization, and never form a loop; one active head per department and one active lead per team; managers can't leave while people report to them; reinstating needs an active placement and manager (D-059) |
| | **Interface:** `get_placement`, `manager_chain`, `report_ids`, for data scopes (P1-12) and approval routing (Phase 2) |
| | **Kernel:** usage checks across modules. A branch, department, team, position, or organization can't be deactivated while a current employee uses it, and `organizations` doesn't import `employees` (D-058). Advisory locks keep the reporting-line and usage rules true under concurrent requests (D-060). The shared record helpers moved out of `organizations`; a test enforces interface-only imports between modules (D-061). |
| | **Tests:** 207 module tests (the access matrix over all 11 endpoints, API tests, placement, reporting line, employment actions, directory, structure usage, interface, locks, database constraints), plus 10 new kernel tests (usage checks, locks, module boundaries). The tenant-table checks moved from `organizations` to the kernel and now load every installed module's models. 792 in total. |
| | **Docs:** DECISIONS D-058 to D-062; DATABASE_SCHEMA §3 as built; ARCHITECTURE §6.3–§6.6; API_CONVENTIONS §7; PERMISSIONS §4.1; TESTING; DEVELOPMENT_ROADMAP (P1-08b, P1-09, P1-12) |
| 2026-12-14 | P1-08b fast-forward merged into `main` (owner request) |
| 2026-12-14 | **P1-09 `users` and `auth`**, on branch `feature/auth`: |
| | **`users`:** accounts (Argon2id, five-password history, lockout state); `/users` administration with 8 endpoints and 6 permissions, all needing a group-wide grant (D-064); `GET /me` and `POST /me/password`; nobody can suspend themselves |
| | **`auth`:** sign-in by email or employee code; HS256 access tokens (15 minutes) with a key ring; rotating refresh tokens with a 30-second retry window and reuse detection that revokes the session; logout; `/me/sessions` list and end; login history; the real authenticator, which checks the session and account on every request (D-063) |
| | **Lockout and limits:** backoff from the 5th failure, 15-minute lock at the 10th, identical `401` for every failure with a dummy hash for unknown accounts; Redis limits for sign-in (5/min per identifier, 20/min per IP), refresh (30/min per session), and password change (5 per 15 minutes) |
| | **Forced password change:** `403 password_change_required` on every permission-checked route until the password changes (D-063) |
| | **Employees:** the login link `user_id` (internal accounts only, once per organization). **Authorship:** `created_by_id` / `updated_by_id` stamped at flush (D-066). Migration `afb165f57431`. |
| | **Tests:** 144 `users` and 65 `auth` tests (the SECURITY §22 auth suite: login, identical failures, lockout, rate limits, rotation, reuse revocation, revocation, suspension, forced change, forged and expired tokens), 4 employee account-link tests, 17 kernel tests; 1022 in total |
| | **Docs:** DECISIONS D-063 to D-066; DATABASE_SCHEMA §1, §3, §4; SECURITY §3; API_CONVENTIONS §7, §18; PERMISSIONS §4.1; ARCHITECTURE §6.3, §9; TESTING; `.env.example` |
| 2026-12-14 | P1-09 fast-forward merged into `main` (owner request: "continue till the end of phase 1") |
| 2026-12-14 | **P1-10 password reset and email verification**, on branch `feature/password-reset`: |
| | **Email:** AR/EN templates in the module catalogs (`emails.<module>`), plain text and right-to-left HTML, sent over SMTP after the response; Mailpit in development and CI (D-067) |
| | **Reset:** `POST /auth/password-reset/request` (always `202`, email or employee code) and `/confirm` (single-use 30-minute token stored hashed; the full password policy; clears a lock; ends every session; password-changed email) (D-068) |
| | **Verification:** `POST /me/email-verification` and `POST /auth/email-verification/confirm` (24-hour token tied to the address); `users.email_verified_at`, cleared when an administrator changes the address |
| | **Password policy:** guessable passwords refused (`too_common`), using a bundled common-stem list with character swaps undone, sequences, and the account's own words. Password-changed email after every change. |
| | **Limits:** `auth_sensitive` (3/hour per identifier or user, 20/hour per IP) and `auth_email_token` (10 per 15 minutes per IP); a rate-limit key namespace. Migration `723ff266cb65`. |
| | **Tests:** 57 new, for 1079 in total, including end-to-end flows through Mailpit's API |
| | **Docs:** DECISIONS D-067, D-068; SECURITY §3.1, §3.6; API_CONVENTIONS §7, §8, §18; DATABASE_SCHEMA §4; TESTING; `.env.example`; CI |
| 2026-12-14 | P1-10 fast-forward merged into `main` |
| 2026-12-14 | **P1-11 MFA and step-up**, on branch `feature/mfa`: |
| | **TOTP:** enrollment with the current password and a first code. Secrets are sealed with AES-256-GCM (`DATA_ENCRYPTION_KEYS`, D-069). Ten recovery codes are stored hashed and shown once. A code is never accepted twice. Changes and recovery-code use are emailed. |
| | **Sign-in:** password, then a challenge (5 minutes, 5 codes) finished at `POST /auth/mfa/verify`; codes limited per user (D-070) |
| | **Step-up:** the kernel's `require_recent_authentication` (`x-step-up`); `POST /auth/reauthenticate`; on turning MFA off, new recovery codes, `users.reset_mfa`, and `POST /me/sessions/actions/end-others` |
| | **Migration:** `fe8757a6db86`. **Dependency:** `cryptography==51.0.1`. |
| | **Tests:** 61 new, for 1140 in total. Mutation check: 17 of 17 deliberate bugs caught. |
| | **Docs:** DECISIONS D-069, D-070, D-071 (secret-scan allowlist for synthetic test passphrases); SECURITY §3.2, §3.7, §8; PERMISSIONS §4.1, §9; API_CONVENTIONS §7, §16, §18; DATABASE_SCHEMA §4; TESTING; `.env.example` |
| 2026-12-14 | P1-11 fast-forward merged into `main` |
| 2026-12-15 | **P1-12 `access`**, on branch `feature/access`: |
| | **Module:** the permission catalogue and its sync; the system role and 22 group-wide templates seeded with their Phase 1 grants; each organization's custom roles; role assignments to an organization, branch, or department, with validity dates and revocation. 10 endpoints, 7 permissions. Migration `43ac4b1313a4` (D-072). |
| | **Resolver:** registered with the kernel, so `require_permission` works in the running API. It combines live assignments, `all` grants from other organizations, and the implicit `employee` template, and gives narrow scopes a reach from the assignment's place or the caller's placement. Required MFA by role (`403 mfa_enrollment_required`). |
| | **Data scopes:** narrow grants now read their reach in `organizations`, `employees`, `users`, and `access`; changes need an organization-wide grant. Organization membership (employment or assignment) lets an organization administer its own accounts (amends D-064). |
| | **SoD-06:** no self-assignment, no widening a held role, administration roles only from a super admin, `all`-scope roles only from an `all` grant |
| | **Kernel:** `placement_provider` and `membership_queries` registries, `FieldMask`, `record_scope`, and the request body size limit deferred from P1-05 (`REQUEST_BODY_MAX_BYTES`) |
| | **Tests:** 192 `access` tests and 26 kernel tests; the matrices of `organizations`, `employees`, and `users` now check what narrow grants read. 1358 in total. Mutation check: 25 of 25 deliberate bugs caught. |
| | **Docs:** DECISIONS D-072 (and D-064 amended); PERMISSIONS §1, §3, §4.1, §5, §5.1, §8, §9; SECURITY §3.7, §4, §10; API_CONVENTIONS §7; DATABASE_SCHEMA §5; ARCHITECTURE §6.3; TESTING; `.env.example` |
| 2026-12-15 | P1-12 fast-forward merged into `main` |
| 2026-12-15 | **P1-13 `audit`**, on branch `feature/audit`: |
| | **Kernel writer:** `app/shared/services/audit/` captures inserts, changed columns, deletes, and delete-orphan cascades of models with an `AuditPolicy`, redacts secrets and hashes, and writes the events in the outermost commit (D-073) |
| | **Chains:** one per organization plus the deployment chain; the head row is locked per commit; SHA-256 over the canonical JSON; verification names the first sequence number in doubt |
| | **Append-only:** triggers and revoked privileges on `audit_events`, `login_events`, and `security_events` (only `alerted_at` may change). Migration `bdc562fc2c38`, with the 3 audit permissions and their template grants. |
| | **Security events:** locks, token reuse, password resets and changes, MFA changes, recovery codes, account actions, role changes, assignments, revocations; logged to `ems.security` after the commit |
| | **Module `audit`:** 7 endpoints to read the trail, the security events, and the login history, and to verify the chains (a break records a critical event) |
| | **Tests:** 60 kernel audit tests and 86 `audit` tests; the `auth`, `users`, and `access` tests assert their security events; the middleware tests cover the client context. 1511 in total. Mutation check: 21 of 22 caught, the 22nd hit dead code, which was removed. |
| | **Docs:** DECISIONS D-073; SECURITY §13, §14; DATABASE_SCHEMA §4, §6; PERMISSIONS §4.1, §5.1; ARCHITECTURE; TESTING; DEVELOPMENT_ROADMAP |
| 2026-12-15 | P1-13 fast-forward merged into `main` |
| 2026-12-15 | **P1-14 `settings`**, on branch `feature/settings`: |
| | **Flags and modules:** flags declared in code by each module with their defaults; the deployment's and each organization's choices in `feature_flags`; module switches in `module_settings`; a switched-off module answers `403 module_disabled` from `RequirePermission`. Each organization's configuration is cached in Redis for a minute and cleared after a change (D-074). |
| | **Security policy:** `password_policies` per organization (length, composition, history, expiry, lockout, required MFA) within hard limits; the strictest policy among an account's organizations applies to its password and lockout; MFA follows the organization being acted in |
| | **Branding:** `organization_brandings`, `#RRGGBB` colours; the app checks contrast |
| | **Bootstrap:** `GET /me/bootstrap` with the profile, organizations, the active one's permissions and scopes (`access`'s `effective_access`, kept equal to the resolver by a test), modules, flags, and branding; the contract `contracts/bootstrap.schema.json` |
| | **App version:** `426 client_upgrade_required` below `CLIENT_MIN_VERSION_IOS` or `CLIENT_MIN_VERSION_ANDROID`, deferred from P1-05; `auth.employee_id_login` gates sign-in by employee code |
| | **Module `settings`:** 5 permissions and 10 endpoints; migration `ed8691d0f36f`, with the template grants |
| | **Tests:** 144 `settings` tests, 7 parity tests in `access`, 3 in `auth`, 61 more kernel tests. 1726 in total. Mutation check: 22 of 22 caught, after one added test. |
| | **Docs:** DECISIONS D-074; DATABASE_SCHEMA §2, §3, §4, §7; MODULE_REGISTRY §1, §5, §6; PERMISSIONS §4.1, §5.1, §9; SECURITY §3.1, §3.7, §3.9, §15; API_CONVENTIONS §1; ARCHITECTURE §6, §7, §9; TESTING; DEVELOPMENT_ROADMAP; `.env.example` |
| 2026-12-15 | **P1-15 command-line tools**, on branch `feature/cli`: |
| | **`python -m app.cli bootstrap-admin`:** the first super admin (and the first organization if there is none), from environment variables or prompts; the `super_admin` role through `access/services/provisioning.py` with a `role_assigned` security event; refused once a live super admin exists, except for the same email, which is reported (D-075) |
| | **`sync-permissions`:** the catalogue follows the code; `super_admin` stays complete |
| | **`seed`:** the synthetic `SYN-DEMO` organization: 2 branches, 6 departments, 2 teams, 7 positions, 8 people with accounts and employee records, and 5 role assignments. Every code starts with `SYN-` and every name says "Synthetic"; accounts are at `@ems-demo.example`. Refused in production and without a super admin; a second run adds only what is missing. |
| | **Tests:** 34 in `tests/cli`, plus a boundary test (no module imports `app.cli`). Mutation check: 22 of 22 caught, after one added test. A smoke run on a throwaway database ran every command and every refusal, and the database was then dropped. |
| | **Docs:** DECISIONS D-075; ARCHITECTURE §4, §6; PERMISSIONS §5.1; SECURITY §3.1, §9; DATABASE_SCHEMA §5; TESTING; README; CLAUDE.md commands; `.env.example`; DEVELOPMENT_ROADMAP |
| 2026-12-15 | **P1-16 mobile foundation**, on branch `feature/mobile-foundation`: |
| | **App:** Expo SDK 58, React Native 0.88, React 19.3, TypeScript 6 (strict, plus stricter index and return checks), Expo Router with typed routes; routes in `mobile/app/`, code in `mobile/src/`, the `@/` alias (D-076) |
| | **Tooling:** ESLint (Expo's flat config with Prettier; rules against import cycles, deep imports into other features, and network calls in routes, screens, and components), Prettier, Jest with `jest-expo` and React Native Testing Library |
| | **First route:** `StartupScreen` (`features/startup`) with its screen hook and a test. The app bundles for iOS (`expo export`) and runs in Expo Go on the iOS 27.2 simulator (iPhone 17); `expo-doctor` passes 20 of 20 checks. |
| | **CI:** `scripts/ci/mobile-checks.sh` and the `mobile` job; `npm audit` gates high and critical runtime findings; the accepted moderate `minimatch` advisories in Expo's build tooling are recorded in D-076 |
| | **Docs:** DECISIONS D-076; CLAUDE.md commands; TESTING; README; DEVELOPMENT_ROADMAP |
| 2026-12-15 | **P1-17 theme system**, on branch `feature/theme`: |
| | **Tokens:** primitives, light and dark semantic colours, six status tones, chart series, the type scale for Latin and Arabic, spacing, radius, elevation (a border in dark mode), icon sizes, motion, layout and breakpoints (D-077) |
| | **Runtime:** `ThemeProvider`, `useTheme`, `createStyles`, `useBreakpoint`; light, dark, or system mode from `usePreferencesStore` (AsyncStorage); IBM Plex fonts held behind the splash screen; `SystemBars` for the status bar and root background |
| | **Branding:** the organization's colours, checked for contrast per mode, tinted in dark mode, and dropped with a value-free warning when they fail |
| | **Contrast:** every pair DESIGN_SYSTEM §3 requires is tested; three colours were adjusted to pass (light and dark `borderStrong`, `green700`) |
| | **Lint:** no raw colours or sizes, no physical left/right properties, no inline styles outside `src/theme/`, each proven by a test that lints sample code |
| | **Tests:** 67 mobile tests (contrast, branding, provider, tokens with snapshots, lint rules, the startup screen). Seen on the iOS simulator in light and dark mode. |
| | **Docs:** DECISIONS D-077; DESIGN_SYSTEM §2, §3, §4; TESTING; DEVELOPMENT_ROADMAP |
| 2026-12-15 | **P1-18 localization and RTL**, on branch `feature/i18n`: |
| | **i18n:** i18next with bundled English and Arabic resources, typed keys, and a test that keeps the languages in step; the language is a device preference, the device's language until the user chooses; the theme's fonts follow it (D-078) |
| | **Direction:** a switch of direction is confirmed, saved, and reloads in development; a release build asks the user to reopen the app. The `expo-localization` plugin declares RTL support and the locales. |
| | **Formatting:** numbers, decimal strings, money with its ISO code, dates, and date-times, in the user's digit style (Western by default, Q-010) and time zone; money is never a float; Arabic money sits in a right-to-left isolate |
| | **Components:** `LtrText`, the first shared component, and `docs/COMPONENT_LIBRARY.md`; `isolateLtr` and `isolateRtl` |
| | **Lint:** no hardcoded text in JSX or in text props, proven by tests |
| | **Tests:** 94 mobile tests. On the iOS simulator (iPhone 17, iOS 26.5): Arabic text in IBM Plex Sans Arabic, Arabic-Indic digits and separators, Gregorian Arabic dates in the device's time zone, the right-to-left layout, and the money order were checked with a temporary debug build, then reverted. |
| | **Docs:** DECISIONS D-078 (and D-076 amended: the accepted `glob` advisories); COMPONENT_LIBRARY (new); DESIGN_SYSTEM §7; TESTING; CLAUDE.md docs table; DEVELOPMENT_ROADMAP |
| 2026-12-15 | **P1-19 mobile API layer**, on branch `feature/api-layer`: |
| | **Client:** one Axios client with the language, request id, app version and platform, bearer token, and active organization; `EXPO_PUBLIC_API_URL`, HTTPS outside development (D-079) |
| | **Refresh:** requests failing with an expired token share one refresh and are retried once; a newer token is reused without refreshing; a rejected refresh, `token_invalid`, and `account_suspended` end the session; a lost refresh keeps it; `426` reaches an upgrade handler. The session plugs in through `ApiSession` (P1-20). |
| | **Errors:** `ApiError` from the Zod-checked envelope, with status fallbacks for answers without one; the API's localized message shown, the app's text for network failures and timeouts |
| | **Queries:** TanStack Query (reads retry only after network and server failures, writes never on their own, refetch on returning to the foreground), `createQueryKeys`, idempotency keys |
| | **Contract:** `contracts/openapi.json` kept equal to the API by a backend test; the app's types generated from it and checked in the mobile CI. The paging schema is now typed in OpenAPI (it was an untyped object). |
| | **Tests:** 122 mobile tests (28 for the API layer), 2 backend contract tests and a stronger paging test. Mutation check: 17 of 17 deliberate bugs caught. On the iOS simulator, against the local API: Arabic messages from the API for a missing token, wrong credentials, and invalid fields, with the app's request ids echoed. |
| | **Docs:** DECISIONS D-079; API_CONVENTIONS §7, §16; SECURITY §3.4; ARCHITECTURE §4, §5; TESTING; README; CLAUDE.md commands; DEVELOPMENT_ROADMAP |
| 2026-12-15 | **P1-20 session, permissions, and the app shell**, on branch `feature/session-shell`: |
| | **Session:** the access token in memory and the refresh token, session id, and organization in SecureStore (this device only, schema-checked both ways); restored at start with one refresh, with Retry when the API can't be reached; sign-out and every server ending wipe the state, the cache, and the device, and say why; a write in flight can't save a session back after sign-out (D-080) |
| | **Organization:** a new session adopts the API's choice; a saved one the API refuses falls back to the default; switching resets the cache |
| | **Permissions:** `usePermissions`, `CanAccess`, `PermissionGuard`, the module rule of MODULE_REGISTRY §1, and the registry (no entries until module screens exist) |
| | **Shell:** `(auth)` and `(protected)/(tabs)` groups; `ProtectedRoute` waits for the bootstrap; Home, Work (hidden without a Work module), More; the `ROUTES` registry with a test, replacing Expo's typed routes |
| | **Screens:** sign-in and MFA (moved from P1-22), Home and More (first versions), Work, and the startup screen following the session; 14 shared components; the theme takes the organization's branding from the bootstrap |
| | **Lint:** typed `no-floating-promises` on every file |
| | **Tests:** 195 mobile tests, including the real `app/` routes rendered against a mocked API. Mutation check: 33 of 33 caught after one test was tightened. On the iOS simulator, against the local API with a synthetic super admin: sign-in, Home with the MFA notice and no Work tab, More, the session restored after a relaunch, `/login` sending a signed-in user Home, and a session ended from the API returning to sign-in with a reason. |
| | **Docs:** DECISIONS D-080; COMPONENT_LIBRARY; ARCHITECTURE §5; DESIGN_SYSTEM §5; TESTING; DEVELOPMENT_ROADMAP (P1-20 and P1-22 re-sliced) |
| 2026-12-15 | **P1-21 the Phase-1 shared components**, on branch `feature/shared-components`: |
| | **Lists:** `DataList` (skeleton, offline, error with Retry, empty or no results with Clear filters, pull to refresh, next page with its own Retry), `useInfiniteListQuery` (cursor paging), `ListItem`, `SectionHeader`, `ListSeparator`, `SearchBar`, `useDebouncedValue` (D-081) |
| | **Details and forms:** `DetailRow`, `StatusBadge`, `AppAvatar`, `SelectField`/`FormSelect` (a sheet of options), `AppSwitch`/`FormSwitch`, `FormSection`; the focus ring on text fields; pressed and disabled opacity from tokens |
| | **Layout and feedback:** `ActionBar` in `ScreenContainer`'s new footer, `BottomSheet`, the toast (`useToast`), the confirmation dialog (`useConfirm`, used by sign-out) |
| | **Offline:** `expo-network` feeds TanStack Query; the banner on every screen; reads pause and resume, and `DataList`, `PermissionGuard`, and `ProtectedRoute` show `OfflineState` while their first request waits; writes fail at once (no sync queue yet) |
| | **Tokens and accessibility:** `layout.rowHeight`, `layout.opacity`; cards and sheets on the elevated surface in dark mode; rows and tiles with icons named explicitly, so icon glyphs are never read out (P1-20's module tiles fixed) |
| | **Tests:** 246 mobile tests (51 new). Mutation check: 54 of 54 caught, after one test was added and two tightened. |
| | **Docs:** DECISIONS D-081; COMPONENT_LIBRARY (every component); DESIGN_SYSTEM §5 and §9; SCREEN_INVENTORY §5; ARCHITECTURE §5; TESTING; DEVELOPMENT_ROADMAP |

## Modules

| Status | Modules |
|---|---|
| Completed | organizations (P1-08), employees (P1-08b, the basic HR record), users and auth (P1-09 to P1-11), access (P1-12), audit (P1-13), settings (P1-14, flags, module switches, policies, branding, bootstrap), and the command-line tools (P1-15); backend only, the mobile screens follow the mobile foundation (P1-16) |
| In progress | core (backend foundation; P1-01 to P1-07 done, the authorization contract added in P1-08, usage checks and advisory locks in P1-08b, session revocation, rate limits, and authorship in P1-09, data scopes, memberships, field masking, and the body size limit in P1-12, the audit writer in P1-13, flags, the module check, the account policy, and the app-version check in P1-14) |
| Pending | Every other module in MODULE_REGISTRY §4. The rest of Phase 1 is the mobile app (P1-22 to P1-25) and the phase gate (P1-26). |

## Known Issues and Blockers

| Item | Status / action |
|---|---|
| ~~No account to sign in with yet~~ | Resolved in P1-15: `python -m app.cli bootstrap-admin` creates the first super admin, and `seed` adds synthetic accounts (README, D-075). |
| Deferred from P1-12 (D-072) | `project` assignments and the `project` data scope (Phase 5); a cache for resolved grants, if measurements ask for it; the MFA rule for custom roles with payroll or payment permissions (Phase 6); restricted fields for `FieldMask` (with the first such field) |
| Deferred from P1-09 (D-063) | Notifications for locks and token reuse (Phase 2; the security events are recorded since P1-13); the `read`/`write`/`export` rate-limit classes; a Redis cache for the per-request session check, if profiling asks for it |
| Deferred from P1-10 (D-067, D-068) | Emails go through request background tasks, with no retry, until the notifications outbox and worker (Phase 2). Verify-before-change for a new email address waits for self-service email change. Whether an organization requires verification becomes a setting with the first self-service email change (D-074). The links open the app (`emserp://`); a web fallback page is a deployment choice (Phase 11). |
| Deferred from P1-11 (D-070) | Step-up on the other sensitive permissions arrives with their routes. Required MFA by role (P1-12) and by the organization's policy (P1-14) is built. |
| `DATA_ENCRYPTION_KEYS` in development | Without it, TOTP secrets sealed in one run of the API can't be opened after a restart; set it in `.env` to keep MFA working across restarts (D-069). |
| Deferred from P1-13 (D-073) | The nightly chain verification (Celery worker, Phase 2); alert notifications for high and critical security events (Phase 2; `alerted_at` stays null, they are logged); detecting bursts of permission denials (Phase 2); `audit.export` (the export service); `on_behalf_of_user_id` and `workflow_instance_id` (approvals, Phase 2); anchoring chain heads outside the database, retention, archiving, and partitioning (Phase 11). Bulk statements bypass capture: a bulk change to audited data must record its own event. |
| Deferred from P1-14 (D-074) | Whether an organization requires a verified email (with self-service email change); activating more currencies (with the first screen that needs them); the logo (`documents`, Phase 2); the theme preference in the bootstrap (its column comes with P1-23). The minimum app version is not in the bootstrap: an outdated app gets `426` on every call, including the bootstrap. |
| Until P1-22 and P1-23 (D-080) | An account that must change its password or set up MFA signs in to Home, which says so, but the screens to do it come with P1-22 (forced password change) and P1-23 (security). The API allows only self-service routes until then. |
| Deferred from P1-21 (D-081) | `ScreenHeader`, `AppModal`, `AppTabs`, `FormCheckbox`, `FilterBar`, `FilterSheet`, the dashboard and employee components: with their first screens. The toast's Undo: with the first action that can be undone. A gesture-driven bottom sheet, if the `Modal` one proves limiting. The new components were checked in Jest only; they are checked on the simulator as P1-22 to P1-24 put them on screens, and in the P1-26 screenshots. |
| Simulator input | Xcode here has no Simulator app, only the headless runtime, so the simulator can't be tapped or typed into. Sign-in was checked with a temporary patch that filled the form from environment variables, reverted before committing; sign-out and MFA are covered by the Jest shell tests. |
| Synthetic super admin in the development database | `admin@ems-demo.example` in organization `DEMO`, created with `bootstrap-admin` for the simulator checks. Its password is not stored in the repository; reset it with the CLI's prompt if needed. |
| Proxy headers | Per-IP sign-in limits see the peer address. A deployment behind a reverse proxy must run uvicorn with trusted proxy headers (SECURITY §3.9). |
| Not yet in `organizations` | Logo (Phase 2; the brand colours are in `settings` since P1-14); cost centers (Phase 2); endpoints to read currencies and countries (with the first screen that needs them) |
| Not yet in `employees` | `employees.export` (with the shared export service) (D-062). Structure changes (moving a team, limiting a department to a branch) don't move employees; HR updates the placement, and the next placement change is checked again (D-059). |
| No GitHub repository and no `gh` CLI | CI passes locally with the same scripts. Running it on GitHub needs a repository that the owner creates or authorizes. |
| The folder name still contains a space (R-013) | The backend is unaffected, and the app runs in Expo Go, which needs no native build. **Rename the folder to `ems-erp` before the first native (development) build.** Afterwards run `uv sync` in `backend/` and `npm ci` in `mobile/`. |
| Direction switch in release builds (D-078) | A release build can't reload itself without an update server, so switching between Arabic and English asks the user to reopen the app. It becomes an automatic reload when an update server exists (Phase 11). In Expo Go the direction resets each time a project opens; a development build keeps it. |
| Arabic text needs a native review | The Arabic strings were drafted by the developer. A native Arabic speaker at EMS should review them before the first release (D-078). |
| Time zone | Dates use the device's time zone until the user's profile has one (P1-23). |
| App icon and splash image | `mobile/assets/` holds Expo's template images until EMS supplies its brand assets (DESIGN_SYSTEM: the brand colours are placeholders too). |
| Object storage server for staging and production (R-019) | The MinIO community edition is archived. Development uses the Chainguard build. Choose the production server before P2-06. |
| Deferred from P1-05 | The request-body size limit was built in P1-12 and the `426` app-version check in P1-14. Rate limiting exists since P1-09 for the auth routes. The storage readiness check comes with P2-06. (The check that every route declares a permission or an explicit marker was built in P1-08, as a startup check.) |
| Deferred from P1-02 | The backend `Dockerfile` and the `api` and `worker` Compose services: added when the first background job or a deployment needs them. Until then the API runs with `uv run uvicorn`. |
| Arabic search normalization | `q` search is case-insensitive `ILIKE` only. Arabic normalization is decided with the search module (API_CONVENTIONS §6). |
| Local ports | A local Homebrew PostgreSQL uses 5432 and another project's container uses 9000, so Compose uses 5433 and 9010/9011 (D-044). |
| Android SDK not installed | Android verification is deferred (D-020) |
| ~~Docker daemon (R-017)~~ | Resolved: Docker Desktop runs; all Compose services are healthy |
| ~~Repository not under git; `uv` not installed~~ | Resolved in P1-01 |
| ~~Phase-1 open questions~~ | Resolved 2026-12-14: defaults accepted (D-043) |
| ~~Phase 0 sign-off~~ | Signed off 2026-12-14 |

## Test Status

Last run 2026-12-15, all locally (CI has not run on GitHub yet):

| Check | Result |
|---|---|
| `scripts/ci/repository-checks.sh` | Passes: 29/29 file-length self-tests; file-length check (637 files) with 0 errors and 0 warnings; gitleaks finds no leaks in the history |
| `scripts/ci/backend-checks.sh` | Passes: Ruff lint and format; mypy strict (app, tests, migrations); one migration head; `alembic upgrade head` and `alembic check`; pytest; pip-audit with no known vulnerabilities |
| pytest | 1763 passed (380 kernel, 34 command-line tools, 403 `organizations`, 211 `employees`, 202 `users`, 104 `auth`, 199 `access`, 86 `audit`, 144 `settings`), against PostgreSQL 18.7, Redis 8.12, and Mailpit 1.35 |
| Mutation check (P1-21) | 54 deliberate bugs, one at a time; all are caught, after one test was added and two tightened. Lists: the offline state, each of the three next-page conditions, Clear filters, the empty state's action, the footer's Retry, the header, `has_more` ignored, pages not joined. Rows: the chevron on options, no check, a fixed separator, the given name ignored, initials. Details: an empty string shown as a value, codes not isolated, a badge without "Status". Inputs: the focus ring under the error border or never removed, `onFocus` swallowed, the search not cleared or its clear button always shown, the switch's hint or hidden label, a sheet that stays open, marks nothing, or opens while disabled, "required" not read out, the form's value or error not wired, no Close. Feedback: the toast's timer not restarted, not announced, or silent without its provider; the banner never shown; the footer dropped; the skeleton without its delay; confirm, cancel, and dismiss answering wrongly; the debounce not restarted; reachability and the first network check ignored; writes held offline; the guards' offline states removed; the network never wired; a tile named by its glyphs; the card's dark surface. The three first-run misses are now caught: `has_more` ignored (the last page in the test carried no cursor), the iOS half of the switch's hidden label, and a switch that never shows on. One mutant was re-run after formatting changed its text, and the card's dark surface was added with that fix. |
| Mutation check (P1-20) | 33 deliberate bugs, one at a time; all were caught after one test was tightened. Permissions: built-in names granted, a disabled module or flag ignored, the guard letting everyone through, `scopeOf` reading built-ins. Navigation: no redirect to sign-in, the update screen skipped, a signed-in user kept on sign-in, Work never hidden, the organization not adopted or not given up after a `403`. Session: the cache or the device not wiped, `token_invalid` reported as expired, an unreachable API signing out, the generation guard removed, switching without a cache reset. Storage: unknown fields written, an unreadable value kept, a weaker keychain class. Screens: the MFA step skipped, the API's message not shown, an invalid challenge not stopping the form or not cleared, no Retry at start, sign-out not called, a module opening the wrong route. Components: no RTL mirroring, no alert role, a disabled button pressable, the bootstrap schema missing a field, a route without a file. The miss, the iOS-only half of hiding a field's label from screen readers, is now caught by a test of both props. |
| Mutation check (P1-19) | 17 deliberate bugs, one at a time, were each caught: the single-flight refresh removed; the newer-token shortcut removed; a rejected refresh keeping the session; a lost refresh ending it; `token_invalid` or `account_suspended` not ending it; the upgrade handler not called; the request's own organization overridden; the refresh sent through the interceptors; no `Accept-Language`; a disconnect ignored; 4xx reads retried; writes retried; timeouts reported as network failures; the envelope ignored; HTTP allowed in a release; the API's message not shown. |
| Mutation check (P1-15) | 22 deliberate bugs, one at a time; all were caught after one test was added. The refusals in production, without a super admin, once a super admin exists, and for an existing account; the same-email check; the organization code not upper-cased or several organizations accepted; the email not lower-cased; revoked super admins counting; the security event not recorded; revoked assignments counting as live; each of the idempotency lookups (structure, accounts, employees, assignments); the password asked eagerly; the secret confirmation, the non-interactive refusal; a refusal printing a field's message, exiting 0, or not caught. The miss, the password asked for each account, is now caught by a test that counts the prompts. |
| Mutation check (P1-14) | 22 deliberate bugs, one at a time; all were caught after one test was added. Kernel: the module check removed; the minimum version off by one; the platform case-sensitive; unversioned clients served in staging; the docs paths not exempt; the stricter lockout threshold or expiry reversed. Settings: an organization without a policy not counting with the defaults; the cache not cleared after a flag or module change; the deployment choice without `all`; platform modules switchable; branding not upper-cased; the bootstrap listing a switched-off module's permissions or accepting another organization. Enforcement: the lockout threshold, expiry, composition, and the organization's MFA rule ignored; the employee-code flag ignored; `effective_access` granting in a missing organization. The first miss, the cache bypassed on reads, is now caught by a test that changes the database behind the service's back. |
| Mutation check (P1-13) | 22 deliberate bugs, one at a time; 21 were caught. Writer: a savepoint release writing, a rolled-back savepoint or an ended session keeping its events, an event recorded outside a transaction, the chain head not locked, orphans not captured, redaction off, `*_hash` columns not redacted, ignored columns recorded, role grants in the deployment chain. Verification: hashes not recomputed, the head not compared, a break not recorded, verification with a narrow grant. Viewers: every account's events or security events shown, a narrow trail seeing the organization, the login history unfiltered. Call sites: lockout, token reuse, and revocation not recorded. The miss, equal values recorded, changed a branch that could never run (SQLAlchemy reports an equal value as unchanged); it was removed. |
| Mutation check (P1-12) | 25 deliberate bugs, one at a time, were each caught. Resolver: other organizations' assignments counting, a branch-scoped `all` grant crossing organizations, required MFA not enforced, the `employee` template without employment, a missing organization reached, revoked or expired assignments live, the assignment cap ignored, deprecated permissions granting, `team` widened. Services: narrow writes allowed, assignments not filtered by reach, self-assignment, administration roles or `all`-scope roles without the needed grant, revoking twice, the place check skipped, holders widening their role, custom roles granting `all`, templates editable without `all`, other organizations' roles visible. Users: shared accounts changeable by one organization, organization-wide grants seeing every account. Body limit: the declared-length and the streaming checks. |
| Mutation check (P1-11) | 17 deliberate bugs, one at a time, were each caught: TOTP replay allowed, a wider drift window, reusable recovery codes, unlimited or reusable challenges, MFA skipped at sign-in, a suspended user finishing MFA, no per-user code limit, step-up that never expires, step-up removed from turning MFA off and from the administrator reset, a reset that keeps sessions, enrollment without the password, recovery codes or a wrong password accepted for step-up, secrets not bound to their user, and the GCM tag unchecked. |
| Mutation check (P1-08) | Six deliberate bugs, one at a time, were each caught by the tests: the organization filter removed, the narrow-scope refusal removed, the subtree move broken, the cycle check removed, the group-scope check removed, the headquarters constraint mapping removed |
| Mutation check (P1-08b) | 21 deliberate bugs, one at a time, were each caught. The organization filter, the branch and team fit rules, the changed-only reference check, the manager cycle and active checks, the direct-reports rule, the reinstatement placement check, the transition table, the `left_on` check, the team-lead rule, the directory's active-only filter, the reporting-line stop, the interface's current-only placement, suspended employees counting as users, organizations asking the usage checks, delete of a referenced record, and each of the four locks were removed or broken. |
| Mutation check (P1-09) | 25 deliberate security bugs, one at a time, were each caught. Mutations covered: accepting revoked sessions, suspended accounts, or another user's session id; no reuse detection, revoked tokens rotating, no reuse window; idle sessions and expired refresh tokens accepted; the audience check removed; backoff, lock, or lock-at-ten removed; suspended accounts signing in; organization-wide grants managing accounts; self-suspension; suspension keeping sessions; password reuse, the current-password check, the forced-change gate, and the session handling of a password change removed or broken; external accounts linked to employees; former employees signing in by code; the sign-in limit removed; the history never pruned. |
| `scripts/ci/mobile-checks.sh` | Passes: ESLint (no warnings, typed `no-floating-promises`), Prettier, TypeScript strict, the API types against the contract, 246 Jest tests in 31 suites, and `npm audit` with no high or critical runtime findings (20 moderate, accepted in D-076) |
| actionlint, shellcheck | No findings on the workflow and the shell scripts |
| API smoke run | `uvicorn` started; `/health/live` and `/health/ready` return 200 with the database and Redis checks ok; Swagger UI at `/api/v1/docs`. P1-12: the access paths are in OpenAPI, `/api/v1/roles` answers `401` without a token, and a 2 MB body gets `413 payload_too_large`. P1-14: the settings and bootstrap paths are in OpenAPI, `/api/v1/me/bootstrap` answers `401` without a token, and a malformed `X-Client-Version` gets `400 malformed_request`. |

## Next Recommended Task

**P1-22 The remaining authentication screens** (SCREEN_INVENTORY §2, SECURITY §3, D-080):

1. Forgot password (`POST /auth/password-reset/request`): the same answer whether or not the account exists.
2. Reset password from the email link `emserp://reset-password?token=…` (`POST /auth/password-reset/confirm`), with the password policy's errors from the API.
3. Verify email from `emserp://verify-email?token=…` (`POST /auth/email-verification/confirm`), and a way to ask for a new link (`POST /me/email-verification`). The email links must open whether or not the user is signed in, so these routes sit outside the signed-out-only `(auth)` group.
4. The forced password change (`POST /me/password`) when the bootstrap says `password_change_required`, before anything else opens.
5. Sign-in refinements: the language switch on the sign-in screen; and the employee-code sign-in, whose label needs to know before sign-in whether the flag is on (decide how in P1-22).
6. Each screen ≤ 150 lines with every state; tests through the real routes against the mocked API.
