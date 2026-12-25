# Security Design

> **Status:** **Approved** (Phase 0 signed off 2026-12-14). Binding from Phase 1 onward. Revisit it at every phase gate and in the Phase 11 security review.
> **Related:** [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md) §16 and §21, [API_CONVENTIONS.md](API_CONVENTIONS.md), [PERMISSIONS.md](PERMISSIONS.md), [ARCHITECTURE.md](ARCHITECTURE.md), [DECISIONS.md](DECISIONS.md) (D-005, D-013, D-019, D-024, D-025, D-031, D-032, D-033).
> **No compliance claims.** This document describes engineering controls. It does not certify compliance with any law or standard. Legal and regulatory points are flagged for specialist review (§20).

---

## 1. Principles and Scope

- **Deny by default.** Every endpoint needs an explicit permission or an explicit public/authenticated-only marker. Every record is scoped.
- **The backend is the authority.** Frontend checks exist only for usability (Rule §16).
- **Least privilege.** Roles, data scopes, field-level permissions, and read-only integrations each grant only what is needed.
- **Defense in depth.** Protection is layered across the router, service, repository, database constraints, and audit.
- **Minimize sensitive data.** Collect, cache, log, notify, and send to AI only what is needed.
- **Design for evidence.** Security-relevant actions are audited in a tamper-evident log.
- **Scope:** the FastAPI backend, PostgreSQL, Redis, object storage, Celery workers, the mobile app, the AI assistant, external integrations, and the deployment (cloud or on-prem, single-tenant per D-013).

## 2. Threat Model Summary (STRIDE)

| Asset | Main threats | Key controls |
|---|---|---|
| Credentials and tokens | **S**poofing through credential stuffing or phishing; token theft from a device or logs | Argon2id; rate limits and backoff; MFA for privileged roles; short-lived access JWT; rotating refresh tokens with reuse detection; SecureStore; log redaction |
| Payroll and HR personal data | **I**nformation disclosure to colleagues, managers outside scope, or portal users; leaks through notifications | Field-level permissions (`employees.national_id.view`, `payroll.compensation.view`); data scopes; restricted classification; no restricted data in push, logs, or caches; access audit |
| Financial records | **T**ampering with posted entries; **R**epudiation of approvals; duplicate postings | Immutable posted entries with reversal only; separation of duties; idempotent posting; period locks; audit hash chain |
| Documents and drawings | **I**nformation disclosure through guessable URLs or public buckets; malicious uploads | Private buckets; 5-minute presigned URLs after a permission check; random keys; type sniffing; optional ClamAV; no inline HTML or SVG |
| Audit log | **T**ampering or deletion by an admin or an attacker | Append-only trigger; restricted database grants; hash chain with a nightly verification job |
| AI assistant | **E**levation of privilege through prompt injection; **I**nformation disclosure to external providers | Read-only typed tools under the user's principal; permission-filtered retrieval; external providers off by default; no autonomous state changes (D-031) |
| Integrations and OT | **E**levation into control networks; **D**enial of service; untrusted telemetry | Read-only gateways; no inbound path to OT; no command APIs; telemetry treated as untrusted (D-032) |
| Availability of the platform | **D**enial of service through API floods, expensive reports, or upload abuse | Rate-limit classes; pagination caps; async jobs for heavy work; size limits; Nginx limits (Phase 11) |

## 3. Authentication and Token Lifecycle (D-025)

### 3.1 Identifiers and Passwords

**Login identifier**

- Users log in with a single `identifier` field, which accepts either an **email** or an **employee ID**. It is normalized (trimmed, emails lowercased).
- An organization can turn employee-ID sign-in off with the `auth.employee_id_login` flag. A code from such an organization then fails like an unknown account, for sign-in and password reset alike; the email always works (P1-14, D-074).
- Users are global. Organization membership is resolved after login.
- **The first super admin (P1-15, D-075)** is made by `python -m app.cli bootstrap-admin`, from environment variables or prompts. Its password must meet the policy and is never accepted as an argument. The account must turn on MFA before any permission is granted. Once a live super admin exists, the command changes nothing, and further super admins are assigned in the app by a super admin (SoD-06).

**Password hashing**

- Passwords are hashed with **Argon2id**.
- Parameters are tuned to roughly 250–500 ms on production hardware, and never weaker than the OWASP baseline (m = 19 MiB, t = 2, p = 1).
- A password is rehashed transparently at the next login whenever the parameters change.

**Password policy** (configured per organization; these are the defaults)

| Rule | Default |
|---|---|
| Minimum length | 12. Can never be set below 10. |
| Common or breached passwords | Rejected against a local list. No external calls without admin authorization. *As built (P1-10, D-068):* a bundled list of common stems (also with `@`→`a`-style swaps undone), sequences, fewer than 4 distinct characters, and words from the account's own email or name. |
| Reuse | The last 5 passwords cannot be reused. |
| Forced composition rules | None |
| Periodic expiry | Off, unless the organization enables it |

*As built (P1-14, D-074):*

- An organization saves its own policy with `PUT /api/v1/password-policy` (`settings.password_policy.manage`, step-up). The hard limits: minimum length 10–128, history 1–24, expiry 30–730 days, lockout after 3–10 failures for 15–1440 minutes. It can also require upper-case letters, lower-case letters, digits, or symbols.
- An account belongs to every organization it works in, but has one password. Its password rules, history, expiry, and lockout follow the **strictest** policy among those organizations, rule by rule. An organization without its own policy counts with these defaults.
- An expired password must be changed after the next sign-in (`password_change_required`, D-063).

### 3.2 Login Flow

1. `POST /api/v1/auth/login` with the `identifier` and password.
2. **Failure:** always `401 invalid_credentials`, with the same response time whether or not the user exists. A dummy hash is verified for unknown users so timing gives nothing away.
3. **Success without MFA:** the response contains the access token, the refresh token, and the session info.
4. **Success with MFA required:** `200 {"mfa_required": true, "challenge_token": "…"}`. The challenge token is valid for 5 minutes, can be used once, and allows at most 5 attempts.
5. `POST /api/v1/auth/mfa/verify` with a TOTP code or a recovery code issues the tokens.
   - *As built (P1-11, D-070):* a wrong code answers `401 invalid_credentials`; a dead challenge answers `401 auth.mfa_challenge_invalid`. A new sign-in replaces the user's earlier challenge. Codes are also limited to 5 per 5 minutes per user, so even with the password a 6-digit code can't be guessed in practice.
6. Every attempt, successful or failed, is written to **login history**: user (if known), IP, user agent, device name, result, reason code, and timestamp.

### 3.3 Token Lifetimes

| Item | Format | Lifetime | Storage |
|---|---|---|---|
| Access token | JWT (HS256, signing key ring selected by `kid`) | **15 minutes** | Mobile: memory only (D-005) |
| Refresh token | Opaque 256-bit random value | 30 days from issue. Rotated on every use. | Mobile: SecureStore. Server: **SHA-256 hash only** |
| Session (refresh family) | Server record | 90 days absolute, or 30 days without use | `user_sessions` table |
| MFA challenge token | Opaque | 5 minutes, single use | Server: hashed |
| Password-reset token | Opaque, sent by email | **30 minutes, single use** | Server: hashed |
| Email-verification token | Opaque, sent by email | 24 hours, single use | Server: hashed |
| Step-up ("recent authentication") window | Session flag | 5 minutes | Server |

All lifetimes are configurable within safe bounds per organization policy.

**What the access token contains**

- **Claims:** `sub` (user id), `sid` (session id), `iat`, `exp`, `iss`, `aud`, `jti`.
- **Permissions are not included.** Effective permissions are resolved on the server and cached in Redis, keyed by user, organization, and an authorization version that changes whenever roles or assignments change. A permission change therefore takes effect immediately.

**Immediate revocation**

- Every request checks that the token's `sid` is still active, using a Redis cache that is invalidated on revoke. *As built (P1-09, D-063):* the check reads the session and the account from PostgreSQL on every request (one indexed join), so there is no cache to invalidate yet.
- Logging out, suspending a user, or revoking a session therefore takes effect immediately, without waiting for the access token to expire.

**Signing key**

- HS256 suits a single verifying service and adds no extra dependency.
- Keys rotate by `kid`, and the previous key stays valid for 15 minutes after a rotation.
- Moving to asymmetric signing (EdDSA) is reconsidered only if a second, independent verifier appears.

### 3.4 Refresh Rotation and Reuse Detection

```text
refresh(token T1) ──► valid & unused ──► issue T2 (same session), mark T1 used(at, successor=T2)
refresh(T1) again ──► within 30 s reuse interval ──► revoke T2, issue T3 (handles lost responses on mobile networks)
refresh(T1) again ──► after reuse interval ──► THEFT ASSUMED: revoke entire session (all tokens),
                                                security event `refresh_token_reuse`, notify user + it_admin
```

- The mobile client sends only one refresh request at a time (single-flight, Rule §9). The 30-second reuse interval exists only to recover when the network loses a refresh response.
- A refresh fails if the session has been revoked, the user is suspended, or the session's absolute lifetime has passed. The client then clears its local session (§15).
- *As built (P1-19, D-079):* the app's client sends one refresh at a time and retries each failed request once. A refresh the API rejects ends the session; a refresh lost on the network keeps the old token for the next try, within the reuse interval.
- *As built (P1-20, D-080):* the app keeps the refresh token, the session id, and the active organization in one SecureStore item, readable only while the device is unlocked and never backed up or moved (`WHEN_UNLOCKED_THIS_DEVICE_ONLY`). The access token stays in memory. Sign-out and every ending the API reports wipe the state, the query cache, and that item, and a refresh still in flight at that moment can't save the session again.
- *As built (P1-09):* a revoked token presented again is treated as reuse too. Reuse is recorded in the login history (`token_reuse`). The security event came with `audit` (P1-13). The notification is deferred (D-091).

### 3.5 Sessions, Logout, Suspension

| Event | Effect |
|---|---|
| `GET /api/v1/me/sessions` | Lists the user's sessions: device, platform, IP (truncated), created time, last used time, current-session flag |
| `DELETE /api/v1/me/sessions/{session_id}`, or "log out other devices" | Revokes the chosen session(s). Requires step-up when revoking all sessions. |
| `POST /api/v1/auth/logout` | Revokes the current session. The client wipes its local data (§15). |
| Password change or reset | Revokes **all other** sessions and emails a notification |
| Account suspension (`users.suspend`) | Revokes all sessions, blocks login and refresh, returns `403 account_suspended`, and is audit-logged with the reason. Nobody can suspend their own account. |
| Forced password change (`must_change_password`, D-063) | Every permission-checked route answers `403 password_change_required` until the user changes the password. `/me` routes keep working. |
| Role or assignment change | The authorization version changes and the permission cache is invalidated. Sessions stay valid. |

### 3.6 Password Reset and Email Verification

- `POST /api/v1/auth/password-reset/request` **always returns `202`**, whether or not the account exists. This prevents user enumeration.
- The reset link carries a single-use token that expires in 30 minutes. Confirming the reset sets the new password, revokes all sessions, and sends a notification email.
- Email verification is required where the organization's configuration demands it. Changing an email address requires verifying the new one before it takes effect.
- Emails contain no sensitive data apart from the link. They are sent in the recipient's language.
- *As built (P1-10, D-067, D-068):*
  - Tokens are 256-bit random values, stored as SHA-256 hashes; only the newest link of each kind works.
  - A reset request for an unknown or suspended account answers the same `202` and sends nothing.
  - A refused new password leaves the reset link usable. A successful reset clears a lock and a forced change, marks the email verified, and ends every session.
  - Verification: `POST /me/email-verification` sends a 24-hour link to the current address, and `POST /auth/email-verification/confirm` needs no sign-in. A link for an address that has since changed is refused.
  - An administrator's email change takes effect at once and clears the verification. Verify-before-change waits for self-service email change (D-068).
  - Emails go through SMTP after the response (FastAPI background tasks), not through the outbox, which would store their one-time tokens (D-091). Failures are logged without the address.
- *As built in the app (P1-22, D-082):*
  - The reset and verification links open their screens whether or not someone is signed in on the device.
  - A successful reset also wipes the device's saved session.
  - The forgot-password screen shows one answer for every request.
  - A verification link is sent to the API once.
  - A required password change holds the user on its screen until the bootstrap stops asking.
  - Link tokens live only in the open route, never in storage.

### 3.7 Multi-Factor Authentication

- **Method:** TOTP (RFC 6238), plus **10 single-use recovery codes**. The recovery codes are stored hashed and shown once.
- **Enrollment:** requires the current password, then a valid TOTP code to confirm.
- **Secret storage:** TOTP secrets are encrypted at the application level, with a key from the secret manager.
- **Required MFA (default policy):**
  - required for `super_admin`, `it_admin`, `ceo`, `general_manager`, `finance_manager`, `accountant`, `hr_manager`, `hr_officer`, and `auditor`, and for any custom role that holds a payroll or payment permission
  - optional for everyone else
  - configurable per organization, which may make it stricter, never looser
- **Changes to MFA:** disabling MFA or regenerating recovery codes requires step-up, raises a security event, and sends an email notification.
- *As built (P1-11, D-069, D-070):*
  - **TOTP:** SHA-1, 6 digits, 30-second steps, ±1 step of drift. The last accepted step is stored, so a code never works twice.
  - **Secret:** sealed with AES-256-GCM using `DATA_ENCRYPTION_KEYS` and bound to the user.
  - **Recovery codes:** 16 characters (about 78 bits) from an alphabet without look-alikes, stored as SHA-256 hashes. A recovery code can't be used for step-up.
  - **Email notices:** turning MFA on or off, new recovery codes, using a recovery code, and an administrator's reset each email the user.
  - **Administrator reset:** `users.reset_mfa` also ends every session.
  - **Required by role (P1-12, D-072):** each role has `requires_mfa`, seeded as above. A user who holds any such role without MFA turned on is refused every permission check with `403 mfa_enrollment_required`. Self-service routes, enrollment included, keep working.
  - **Required by the organization (P1-14, D-074):** an organization's policy can require MFA. Everyone acting in that organization is then refused every permission check with `403 mfa_enrollment_required` until they turn MFA on. It applies only while acting there, not in the user's other organizations.
  - **Not built yet:** the rule for custom roles holding payroll or payment permissions, which comes with those permissions (Phase 6).
- **Step-up for sensitive actions:** these require a password or TOTP confirmation within the last 5 minutes, and return `403 reauthentication_required` otherwise:
  - payroll approval
  - payment authorization
  - role and permission changes
  - export of restricted data

### 3.8 Biometric Unlock (Local Only)

- This is an optional convenience, using `expo-local-authentication`. It is **not a server authentication factor.**
- Biometrics unlock access to the refresh token in SecureStore. **As built (D-085):**
  - The token stays in its own device-only item.
  - An unlock item, kept with `requireAuthentication`, must be read (the biometric prompt) before the token is used at start. It is not written again while the session's tokens rotate.
  - A change in biometric enrollment makes the unlock item unreadable, which ends the session and forces a password login.
- It is opt-in on Security, offered while the `auth.biometric_unlock` flag is on and the device has strong biometrics enrolled. Turning it on is confirmed with the biometrics. It belongs to the saved session: signing out, a session that ends, and a new sign-in remove it.
- Password login is always available as a fallback. Choosing it forgets the saved session without using its token. Biometric unlock never bypasses server-side session checks.

### 3.9 Rate Limits, Backoff, Lockout

**Rate limits** follow [API_CONVENTIONS.md](API_CONVENTIONS.md) §18: login is limited to 5/min per identifier and 20/min per IP.

**Progressive backoff** after consecutive failures on one account:

| Failures | Response |
|---|---|
| 5 | An increasing delay before the next attempt |
| 10 | **Temporary lock for 15 minutes** |

- A temporary lock raises a security event, notifies the user, and can be cleared early by an admin (`users.unlock`).
- *As built (P1-14, D-074):* the number of failures that locks (3–10) and the lock's length (15–1440 minutes) come from the strictest policy among the account's organizations (§3.1). The backoff stays as described.
- *As built (P1-09, D-063):* from the 5th consecutive failure the wait is `2^(n−5)` seconds, at most 60. The 10th failure locks for 15 minutes and resets the count. Attempts during a wait or a lock are not counted and still verify a dummy hash. The lock is recorded in the login history; the security event came with P1-13, and the notification is deferred (D-091).
- Per-IP limits see the address of the peer. Behind a reverse proxy, the API must be started with trusted proxy headers (`uvicorn --proxy-headers --forwarded-allow-ips=<proxy>`), or every client shares the proxy's limit (DEPLOYMENT, Phase 11).
- Locks are never permanent. This limits the damage an attacker can do by deliberately locking accounts.
- Credential-stuffing detection: a spike in failures across many accounts from one IP or ASN triggers an alert (§14).

## 4. Authorization Enforcement Points (D-019)

| Layer | Mechanism | What it enforces |
|---|---|---|
| Principal resolution | Middleware and a dependency | Valid token, active session, active user, active organization from `X-Organization-ID` checked against memberships, effective permissions with scopes |
| Router | `Depends(require_permission("<permission_id>"))` | The action permission exists in the active organization. The app refuses to start if a route declares no access rule, more than one, or an unregistered permission. With no authenticator or resolver registered, it denies (D-051). |
| Service | Policy functions in each module's `permissions.py` | Record data scope (own, team, department, branch, organization, all); state rules; separation of duties; amount-based limits |
| Repository | A scoped query base that every tenant repository **must** use | `organization_id`, plus branch, department, or project predicates **from the principal**, never from client input. Repositories without scope must be marked global explicitly. |
| Schema | Field masking | Restricted fields are left out of responses unless the field permission is held (e.g. `employees.salary.view`, `employees.bank_accounts.view`). Input schemas reject writes to fields the user can't write. *As built (P1-12):* `app/shared/services/masking.py` (`FieldMask`) unsets the hidden fields and the route declares `response_model_exclude_unset=True`. No Phase 1 field is restricted yet. Quotations are the first (P4-05, D-126): costs and margins leave the API only where `sales.quotations.cost_view` covers the quotation's owner, and a request that sends a cost without it is `403`. |
| Approval engine | Separation-of-duties checks | No self-approval (`403 self_approval_forbidden`). The preparer cannot authorize payments, payroll, or journal postings where the rules require separation. Delegation never passes approval to the requester. |
| Database | Constraints, an append-only audit trigger, and least-privilege grants | Last line of defense for integrity |

*As built (P1-12, D-072):* the `access` resolver turns role assignments, the `employee` template, and the caller's placement into a grant with a reach (PERMISSIONS §1, §3). Services take their scope from `record_scope`: reads are filtered to the reach, and every change needs an organization-wide grant.

**404 or 403?**

- A record **outside** the caller's data scope returns `404 not_found`. This hides whether the record exists.
- A record **inside** the scope, where the action isn't allowed, returns `403 permission_denied`.

**Background jobs**

- Celery tasks run with an explicit principal: either the requesting user, or a named system actor with documented permissions. Tasks never run with implicit full access.
- Report and AI jobs always run as the requesting user.

## 5. Organization Isolation

**Strategy** (single-tenant deployment, several EMS organizations, D-013)

- Every tenant-scoped table has a non-null `organization_id`. Foreign keys to other scoped tables must point within the same organization. Services validate this, and composite foreign keys enforce it where practical.
- The active organization comes from the validated principal. `organization_id` is never accepted in request bodies or filters from internal users.
- Cache keys, object-storage prefixes, WebSocket channels, and job results all include the organization id. Global search has no index of its own to protect: it runs each module's isolated queries (D-094).
- A cross-organization view (for example, group-level executive dashboards) is a separate, explicit permission with scope `all`. It is never a side effect of having several memberships.

**Mandatory isolation tests**

- For every organization-scoped endpoint, a parametrized test seeds organizations A and B. It asserts that a user of A gets `404` or an empty result for B's records, and cannot create, update, or act on them.
- A meta-test lists every registered route. It fails unless the route is covered by an isolation test or is explicitly marked global.
- The same tests run against Celery tasks that read scoped data, and against the AI tools.

**PostgreSQL Row-Level Security** is not used. RLS, with `SET LOCAL app.organization_id` in each transaction, would add defense in depth. It was weighed in Phase 2 against what it costs wherever the system rightly reads several organizations, such as permission grants and background jobs, and is looked at again before the portals (Phase 9, D-098). The application-level scoping above is mandatory either way.

## 6. External Users (Customer and Supplier Portals)

- External users have the role `external_customer` or `external_supplier`, and are linked to **one** customer or supplier record (`external_party_id`).
- They may only call `/api/v1/portal/*`, `/api/v1/auth/*`, and `/api/v1/me/*`. A route guard rejects any internal route.
- Portal endpoints use **separate response schemas**, such as `PortalQuotationRead`, which structurally lack internal fields. Tests assert that the portal schemas contain none of the forbidden fields listed below.
- Records reach portal users only when they belong to the linked party **and** are explicitly shared: approved quotations, shared documents, and published project progress.
- **External users never see:**
  - internal costs, margins, profit, or BOQ cost breakdowns
  - salaries or any HR data
  - internal comments, approval chains, or approver identities beyond what is published
  - other customers' or suppliers' data, including competing supplier quotations
  - private project costs or budgets
  - audit logs
- MFA is optional for external users. Their rate limits are stricter, and the session lifetime may be shorter.

## 7. Data Classification and Handling

| Class | Examples | Logs | Push or notification preview | Server caches (Redis) | Mobile local storage | AI assistant | Exports |
|---|---|---|---|---|---|---|---|
| **Public** | Company name, published announcements | Allowed | Allowed | Allowed | Allowed | Allowed | Allowed |
| **Internal** | Org structure, project names, task titles, product catalogue | Allowed | Allowed | Allowed | Encrypted store | Allowed, with permissions | With `*.export` permission |
| **Confidential** | Contracts, quotations, project financials, supplier prices, financial reports, confidential documents | IDs only | **Generic text only** ("New item awaiting your approval") plus a deep link | Short time-to-live, scoped keys | Only for approved offline workflows (Rule §21) | Allowed, with permissions; external providers only by explicit admin authorization | `*.export`, audit-logged |
| **Restricted** | Salaries, payslips, bank accounts, national IDs, medical documents, incidents and disciplinary records, credentials, MFA secrets, audit log | **Never** | **Never.** Generic text only. | Not cached | **Never** (no offline payroll or finance without an approved policy) | Only for authorized users; **never sent to external providers** unless an admin explicitly authorizes it for that class | Step-up required, audit-logged, watermarked user and timestamp where possible |

A library document's level also says who reads it on another module's record, such as a customer: an internal one opens to whoever sees the record, and a confidential or restricted one only to whoever the library's permissions already let read it (D-125).

## 8. Encryption

**In transit**

- TLS 1.2 or newer (1.3 preferred) is terminated at Nginx, with HSTS. HTTPS is required everywhere except local development (Rule §16).
- In staging and production, connections from the app to PostgreSQL, Redis, and object storage use TLS, or a private network segment where TLS isn't available. This is documented per deployment.

**At rest**

| Data | Protection |
|---|---|
| PostgreSQL and object storage hosts | Disk or volume encryption: the cloud provider's, or LUKS on-prem |
| Object storage | Server-side encryption (S3 SSE, or MinIO SSE with KMS) |
| Backups | Encrypted, with keys held separately from the backups (§19) |
| Specific application secrets: TOTP secrets, integration credentials, AI provider keys | Application-level encryption with a key from the secret manager. *As built (D-069):* AES-256-GCM with the `DATA_ENCRYPTION_KEYS` key ring (rotation by `kid`), each value bound to its owner. |
| National IDs | *As built (P3-01, D-100):* sealed as above, and bound to the employee. The personal details only say whether there is one. The number is given out by a request of its own, with its own permission, and each time is audited. It can't be searched. |
| Bank account numbers | *As built (P3-02, D-101):* sealed in the same way, and bound to the account. Lists show the last four characters, and none of a number under eight. The whole number is a request of its own, and each time is audited. *Suppliers' (P6-06, D-166):* the same. Somebody else than the requester approves an account before it may be paid to, and its details never change (SoD-09). |
| Mobile device | Offline SQLite encrypted with SQLCipher; key and refresh token in SecureStore (Keychain / Keystore) |

## 9. Secrets Management

- Secrets come from environment variables at runtime. In staging and production they are injected by a secret manager. Which product (Docker secrets, Vault, or a cloud secret manager) is an **open decision** that depends on the deployment target.
- `.env` is **never committed**. `.env.example` holds placeholders only. CI scans every commit for secrets (§18).
- The command-line tools read passwords from the environment or a hidden prompt, never from arguments, and never print them (D-075).
- The mobile app bundle contains **no secrets**. Anything shipped in the app is treated as public.
- **Rotation:**
  - JWT signing keys by `kid`
  - database and service passwords per the operations runbook
  - integration and AI keys immediately on suspected exposure

  Every rotation is recorded in the audit log, without the secret values.

## 10. Application Security Controls

| Topic | Control |
|---|---|
| Input validation | Pydantic schemas with `extra="forbid"`, length and range limits, enum validation, decimal-string parsing. A JSON body size limit (default 1 MB). *As built (P1-12):* `BodySizeLimitMiddleware` refuses a declared `Content-Length` over `REQUEST_BODY_MAX_BYTES` before reading, and stops a chunked body at the limit (`413 payload_too_large`). |
| Mass assignment | Separate Create and Update schemas. Fields the server controls (`organization_id`, `status`, `version`, `created_by`, `approved_by`, numbers) are never accepted. |
| SQL injection | Only the SQLAlchemy ORM or Core with bound parameters. No SQL built from strings. Any `text()` must use bound parameters and be reviewed. Configuration never supplies SQL (Rule §4). |
| XSS and template injection | No user-supplied HTML is rendered. PDF and email templates use autoescaping (Jinja2). Rich text is not supported at first; if it is added later, it goes through a sanitizing allowlist. Uploaded HTML and SVG are rejected. *As built (P4-06, D-127):* a PDF template is code, never something a user writes. Every value is escaped, a missing one is an error (`StrictUndefined`), and text in the page margins is escaped as a CSS string. While it is laid out, a document loads only the bundled fonts and `data:` images: any other file and every network address are refused, so a value can't make the server fetch anything. |
| CSRF | Not applicable to the bearer-token mobile API. **Required** (SameSite cookies plus CSRF tokens) if a future web client ever uses cookie authentication. |
| CORS | **Off by default**, because mobile doesn't need it. If the web app arrives, only explicit origins are allowed, never `*` with credentials. |
| Security headers (Nginx) | HSTS, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Content-Security-Policy: frame-ancestors 'none'`. `Cache-Control: no-store` on authenticated API responses. |
| Error handling | Standard error envelope with generic messages. Internals are logged with the `request_id` and never returned (API_CONVENTIONS §7). |
| Deserialization and code execution | No `eval` or `pickle` on untrusted data. Configuration is schema-validated and allowlisted (Rule §4). |
| Static analysis | Ruff security rules (`S`, bandit-equivalent) are enabled in CI. |
| Retries and duplicates | *As built (P2-01, D-087):* a POST may carry an `Idempotency-Key` (API_CONVENTIONS §9). The completed 2xx response is kept for 24 hours in `idempotency_keys`, for the same user only, and is replayed only after the route's access rule has authorized the caller again. A route whose request or response carries credentials is marked `x-idempotency: unsupported` and never stores anything, not even a hash: user creation, password change, TOTP enrollment and confirmation, recovery codes, and re-authentication. A test fails when a POST route with a credential field takes a key. *P3-01 (D-100):* what is stored of the request itself is a keyed hash (HMAC-SHA256, its key derived from `DATA_ENCRYPTION_KEYS`), so a copy of the database can't be used to guess the one part of a body that isn't stored readable, such as a national ID. |

## 11. File Upload Pipeline

1. **Request a session.** The declared file name, content type, size, and `purpose` are checked against the allowlist for that purpose (API_CONVENTIONS §11).
2. **Presigned PUT.** Valid for 5 minutes, it enforces the exact content type and size, and writes to a **quarantine** prefix under a random UUIDv7 key. The user's file name is never used as a storage key.
3. **Complete.** The server checks the object's size, **sniffs the magic bytes** against the allowlist, and runs the optional **ClamAV** scan (configurable; files wait in `pending_scan` until it finishes). Accepted files move to a private permanent prefix. Rejected files are deleted, and the rejection is logged as a security event.
4. **Images** are re-encoded and their **EXIF and GPS metadata stripped**. Site photos keep only the capture time and location the business needs, stored as explicit fields.
5. **Rejected outright:** HTML, SVG, scripts, executables, and archives (archives at least initially).
6. **Downloads.** A 5-minute presigned URL is issued only after the permission check on the owning record. It always uses `Content-Disposition: attachment`, so nothing is served inline, and `Cache-Control: private, no-store`, so no cache on the way or on the device keeps it. Downloads of confidential and restricted files are recorded in the download history.
7. The original file name is stored sanitized, as metadata only.

**As built (P2-06, D-092)**

- **Inspected bytes are the kept bytes.** The API reads the upload back from the quarantine and writes what it inspected to the permanent key, so a later `PUT` on a URL that is still valid changes nothing. Storage clears the quarantine after a day.
- **Allowed types:** JPEG, PNG, WebP, PDF, DOCX, XLSX, PPTX, plain text, CSV, DWG, and DXF. Each purpose allows some of them. The old Office formats are refused, because their macros can't be told apart safely. So are Office files with macros, text that a browser would run (HTML, SVG, scripts), and images over 50 megapixels.
- **The type comes from the content.** Text and CSV have no signature: they must hold no control characters and not start like a page or a script.
- **PDFs are not cleaned.** A PDF can carry scripts. Downloads are always attachments, and an organization that receives files from outside should turn the malware scan on.
- **The scan fails closed** (`documents.malware_scan`, off by default): while the scanner is missing or can't be reached, files stay `pending_scan` and nobody can download them. `CLAMAV_HOST` names the scanner, which the deployment provides.
- **Who may download** is decided by the record the file belongs to, at each request. A file in no record is its uploader's only. Every URL handed out is recorded, for every file.
- **A URL works for whoever holds it**, for 5 minutes. It is never logged, and a storage error names only its kind.
- **Credentials:** the API needs a key limited to its bucket. The bucket is private, and `create-bucket` makes it.
- **Files the API makes** (P4-06, D-127), such as a quotation's PDF, are not inspected: the API wrote every byte. A kept one belongs to its record from the start. A preview belongs to no record, so only whoever asked for it downloads it, and the cleanup job deletes it within a day.
- **A quotation's PDF never holds a cost or a margin:** it is built from what the revision offers, and none of its fields can hold one.

## 12. Logging and Redaction

- Logs are structured JSON on stdout. Each entry carries: timestamp, level, `request_id`, `user_id`, `organization_id`, the endpoint's operationId (instead of the route template, D-049), status, latency, and client version.
- **Never logged:**
  - passwords, tokens, the `Authorization` header, OTP codes, recovery codes, presigned URLs
  - salaries, bank details, national IDs, medical data, payslip contents
- A redaction filter masks these keys automatically:
  - credentials: `password`, `token`, `authorization`, `secret`, `otp`
  - personal and financial data: `salary`, `iban`, `account_number`, `national_id`, and others
- Request and response bodies are **not** logged by default. The access log records no path or query values, only the operationId.
- *As built (P2-01):* the worker logs through the same formatter. An outbox event's payload is never logged; a failed event's log line and its `last_error` carry only the exception's type, never its message, which could include data.
- Implemented in P1-05 (`backend/app/core/logging.py`). Key matching is case-insensitive and applies to nested values.
- Crash reports from the mobile app follow the same rules. Any crash-reporting service is an external data transfer and needs owner authorization.
- Log retention is an **open owner question**. The proposed default is 90 days for application logs.

## 13. Audit Logging (D-024)

**What is captured** (requirements §32)

- **Fields:** actor user, organization, action, entity type, entity id, timestamp, before and after values (diff, redacted), `request_id`, IP, user agent, and an approval reference where relevant.
- **Always audited:**
  - authentication events
  - permission and role changes
  - financial postings and reversals
  - payroll changes
  - inventory movements
  - document changes and downloads of confidential or restricted files
  - administrative actions
  - exports
  - AI tool invocations

**Redaction**

- Restricted fields are recorded as `"[REDACTED]"`: the trail shows that they changed, never their values.
- Every entity defines its own redaction list. Columns named `*_hash` or `*secret*` are always redacted. Personal details and emergency contacts are redacted in every field (P3-01), and so is everything of a bank account that says whose or where it is (P3-02). A quotation's costs are redacted, because the trail reaches people who don't see costs. So are an approval's facts, which copy values of the record, such as its margin (P4-05, D-126). So is what a supplier asks for a product (P6-06, D-166), every amount of a supplier's quotation (P6-08, D-168), every amount of a purchase order (P6-09, D-169), what the goods of a receipt cost (P6-10, D-170), and every amount of a supplier's invoice and of the charges spread over goods (P6-11, D-171).

**As built (P1-13, D-073)**

- The kernel captures every insert, update, and delete of an audited model in the same transaction as the change. Updates record only the changed fields, before and after.
- Reading a national ID or a bank account's number is audited too (`employees.personal_details.national_id_viewed`, P3-01; `employees.bank_account.number_viewed`, P3-02; `procurement.supplier_bank_account.number_viewed`, P6-06).
- Audited in Phase 1: organizations, branches, departments, teams, job positions, employees, accounts, roles, role grants, and role assignments.
- Each event records the actor (`user`, `anonymous`, or `system`), the request id, the client IP, and the user agent.
- Account events, and events about group-wide roles, are in a deployment-level chain. Each organization's records are in its own chain.

**Tamper evidence**

- **Append-only:** the `audit_events` table has a trigger that rejects `UPDATE` and `DELETE`. The application's database role has only `INSERT` and `SELECT` on it.
- **Hash chain:** for each organization, every row stores `prev_hash` and `hash = SHA-256(prev_hash ‖ canonical_json(row))`.
- **Append-only, as built:** triggers refuse `UPDATE`, `DELETE`, and `TRUNCATE` on `audit_events` and on the login history (`login_events`), even for the owner role, and the application role has no such privileges.
- **Verification:** `POST /audit-events/actions/verify-chain` recomputes the organization's chain (every chain with `all`). Any break raises a **critical** `hash_chain_break` security event. The job `audit.verify_chains` does the same for every chain each night (D-098). It also logs a break as soon as it finds one, because some tampering leaves a chain that can't take the event.
- **Limit:** someone with the owner role could rewrite a whole chain. Anchoring the chain heads outside the database (Phase 11) closes that gap.

**Access**

- Reading the audit log requires `audit.view` (sensitive). The templates grant it to `ceo` and `auditor` (`all`), and to `general_manager`, `hr_manager`, and `finance_manager` (organization). `super_admin` holds every permission.
- An organization-wide reader sees the organization's events and the account events of its members. A narrower one sees what the accounts in its reach did. `all` sees every organization's events.
- Nobody, including `super_admin`, can modify or delete audit records through the application.

**Retention**

- Retention is configurable. The minimum depends on legal advice (an open owner question).
- Expired records are archived, not deleted. Any purge is a documented job that is itself audited, and it anchors the hash chain so verification still works afterwards.

## 14. Security Events and Alerting

**Events logged** (to a `security_events` stream, linked to the audit log)

- **Logins and accounts:** login success and failure, temporary locks, suspensions
- **MFA:** enrollment, disabling, failures
- **Tokens and sessions:** refresh-token reuse, session revocation
- **Passwords:** changes and resets
- **Authorization:** permission denials (aggregated per user and route), role and permission changes
- **Data handling:** exports of restricted data, file rejections or malware detections
- **AI:** denied AI tool calls
- **Integrity:** hash-chain verification failures, rate-limit spikes

**Alerting**

- **High-severity events** notify `it_admin` and `super_admin` in the app and by email. These are:
  - refresh-token reuse
  - a hash-chain break
  - a malware detection
  - a credential-stuffing pattern
  - a mass-export burst
- Thresholds are configurable.
- Monitoring and alerting use open-source tooling, chosen in Phase 11. There are no paid services without approval.

**As built (P1-13, D-073)**

- `security_events` rows are written with their audit event (`security.<type>`) in the same commit. Only `alerted_at` may change afterwards.
- **Recorded:** temporary locks, refresh-token reuse (high), password changes and resets, MFA turned on, off, or reset, recovery codes regenerated or used, suspension and reactivation, unlocking, sessions ended by an administrator, role changes, role assignments and revocations, hash-chain breaks (critical), and, since P2-06, refused files and malware found in one (high).
- Each event is logged to `ems.security` after the commit, at a level that follows its severity, without its details.
- **Reading:** `audit.security_events.view` (`it_admin` for the organization; `auditor` with `all`) and `audit.login_history.view` (the same roles). Organization-wide readers see the organization's events and those about its members' accounts. Sign-in attempts that matched no account need `all`.
- **Deferred:** in-app and email alerts, which need notifications that don't belong to an organization (D-091), and detecting bursts of permission denials.

## 15. Mobile App Security

| Control | Rule |
|---|---|
| Token storage | Access token in memory; refresh token in SecureStore (D-005). Never in AsyncStorage or the SQLite key-value store. *As built (P1-20, D-080):* the refresh token is kept with `WHEN_UNLOCKED_THIS_DEVICE_ONLY`, and an unreadable saved session is deleted. With biometric unlock on, a separate item bound to the biometrics guards it (§3.8, D-085). |
| Offline data | SQLCipher-encrypted SQLite, with its key in SecureStore. Only approved workflows (Rule §21). No restricted data. *As built (P3-06, D-105):* a random 256-bit key with `WHEN_UNLOCKED_THIS_DEVICE_ONLY`, so a backup has the file and not the key. The store opens only for a session; without SQLCipher in the build, nothing is stored. Answers are kept for at most 7 days, for one organization, and only where a query is marked for it. *P6-05 (D-165):* of the stock, only open counts and their lines are kept, which hold no costs and no expected quantities. |
| Logout, revocation, suspension | Wipe SecureStore entries, the SQLite database, the TanStack Query cache, cached files, and pending drafts. Drafts are synced first when possible, after the user confirms. A server response of `token_invalid` or `account_suspended` triggers the same wipe. *As built (P1-20, P1-25, P2-10):* the saved session, the unlock item, the query cache, and the file opened last are wiped. *As built (P3-06, D-105):* the store's key is deleted first, then its file. With changes that weren't sent, the app tries once more, then says how many would be lost before it signs out. A device without a network can't hear of a suspension: it can read what it kept until it reaches the API again, and is wiped then. |
| Files | *As built (P2-10, D-096):* a file is downloaded through its short-lived URL into the app's own cache and opened in the system's viewer. Only the last one opened is kept, until the next one or sign-out. The URL is never shown, logged, or kept. What the user then shares or saves from the viewer is outside the app's reach. *As built (P3-03, D-102):* a photo is drawn straight from its short-lived URL, which is held in memory only while the photo is on the screen, and no cache keeps it. A picker's copy of a photo or file is deleted once it is uploaded; the API removes a photo's location (§11). |
| Camera and photos | *As built (P2-10):* the camera is asked for only when the user chooses to take a photo. The system's own pickers give the app only what the user chose, so it has no access to the photo library or the device's files. The microphone isn't asked for. *P6-04 (D-164):* the barcode scanner asks for the camera as it opens. Codes are read on the device, no picture is taken or kept, and the camera is off while another screen is on top. |
| Push notifications | No sensitive content: a generic title plus a deep link. The content loads only after authentication (§7). *As built (P2-05, D-091):* email and push carry the type's fixed preview, never a value of the record, and push stays off until a gateway is chosen (Q-018). |
| Sensitive screens | Payslip, salary, and bank screens can optionally block screenshots (an organization setting) and blur the app-switcher snapshot. *As built (P3-03, D-102):* a national ID or an account number is shown only after the user asks and confirms. It is never cached, and is forgotten when its sheet closes or the app leaves the foreground. Blocking screenshots comes with the payslips (Phase 7). |
| Deep links | Validated against the typed route registry (Rule §15). Parameters are parsed and type-checked. Permissions are checked on arrival. *As built (P2-10, D-096):* links from notifications and search results open only the allowlisted screens in `navigation/appLinks.ts`, with a record's id. |
| App bundle | No secrets. Environment URLs only. Production builds have debugging disabled. |
| Minimum version | The server returns `426 client_upgrade_required` to clients below the minimum version (API_CONVENTIONS §1). *As built (P1-14, D-074):* minimums per platform from `CLIENT_MIN_VERSION_IOS` and `CLIENT_MIN_VERSION_ANDROID`; requests without the version headers are refused the same way in staging and production. |
| Certificate pinning | **Open decision.** It adds operational risk around certificate rotation. |
| Jailbreak and root detection | **Open decision.** It can be bypassed, and is useful only as a risk signal. |

## 16. AI Assistant Security (D-031)

- **Runs as the user.** Every AI tool runs under the requesting user's principal, with the same permissions, data scopes, field masking, and organization isolation as the REST API.
- **Typed, read-only tools only.** Tools are allowlisted and call existing service-layer read functions. The assistant **never runs raw SQL** and never gets direct database access.
- **Retrieval-augmented generation (RAG)** searches only documents the user can access. Permission filtering happens **during the search**, not after results come back.
- **Prompt-injection defenses:**
  - Document text, emails, and external content are wrapped as untrusted data and kept separate from system instructions.
  - Instructions found inside content are ignored.
  - Tool outputs can never trigger tool calls that change state.
- **No autonomous changes.** The assistant can at most produce a **draft**, such as a draft purchase request. The user must explicitly confirm it through the normal API, with normal permissions, idempotency, and audit. The assistant never makes payments, approvals, postings, or changes to financial records.
- **External providers are off by default.** An administrator must authorize sending data to an external provider, per data class (§7). Restricted data is excluded unless explicitly authorized. Locally hosted providers are supported.
- **Citations.** Every answer cites the ERP records it used (entity type, id, number). Uncertain estimates and forecasts are labelled as such.
- **Audit.** Every query and tool call is audit-logged: user, tools, record references, the provider used. Prompt text is redacted. Per-user rate limits apply (`ai` class).
- **AI is optional.** The ERP is fully functional when AI is disabled or unavailable, and a feature flag can turn it off instantly.

## 17. Industrial and OT Integration Security (D-032)

- The ERP **never** connects directly to PLCs, RTUs, SCADA servers, or control networks. **No industrial control commands exist** in the codebase, including in the AI assistant.
- Telemetry, equipment status, maintenance events, and alarms come in through **approved read-only gateways**. These include a historian, an MQTT or OPC UA broker, or a platform such as ThingsBoard, deployed in a DMZ or integration zone.
- Connections flow **from the gateway or DMZ toward the ERP**. Nothing provides an inbound path from the ERP or the internet into OT networks, and nothing exposes a control system publicly.
- Gateway credentials are read-only and scoped to each integration. They are stored encrypted (§8) and can be revoked.
- Incoming telemetry is **untrusted input**. It is schema-validated, rate-limited, and size-limited, and it can never trigger business transactions without a human workflow.
- Network segmentation follows the zones-and-conduits approach as design guidance (the IEC 62443 concept). This is not a compliance claim, and each customer site's OT owner approves the integration design.

## 18. Dependencies and Supply Chain

- Lockfiles are committed: `uv.lock` and `package-lock.json`. Versions are pinned. Expo native packages are installed through `npx expo install`.
- **CI checks:**
  - `pip-audit`, failing on known vulnerabilities above the agreed severity
  - `npm audit --audit-level=high`
  - secret scanning with an open-source scanner, such as the gitleaks binary or TruffleHog OSS
  - Ruff `S` rules
- Every new dependency needs a DECISIONS.md entry covering its purpose, license, and maintenance status (Rule §1).
- Container images:
  - base images pinned by digest
  - minimal images
  - run as a non-root user with a read-only filesystem where practical
  - no build tools in runtime images
- Automated dependency update PRs (Dependabot or Renovate, both free) are proposed once the repository is on GitHub.

## 19. Backup and Recovery

**PostgreSQL**

- An automated nightly full backup, plus **WAL archiving for point-in-time recovery**.
- The tool (pgBackRest or `pg_basebackup` with WAL-G) is chosen in Phase 11.

**Object storage**

- Bucket versioning, plus replication or a scheduled sync to separate storage.

**All backups**

- Encrypted, stored off-host in a separate location or account, and access-controlled separately from production.
- Proposed retention: 30 daily, 12 monthly. **This is an owner question.**

**Restore procedure**

- Documented step by step in `DEPLOYMENT.md` (Phase 11).
- **Tested** at least quarterly and before production go-live. A restore test passes only if all of these hold in an isolated environment:
  1. The latest backup restores.
  2. `alembic current` matches the expected head.
  3. The audit hash chain verifies.
  4. The trial balance balances.
  5. Smoke tests pass.

  Every restore test is recorded.

**Targets**

- **RPO and RTO are open owner questions.** For example, RPO ≤ 15 minutes and RTO ≤ 4 hours would need to be confirmed against the hosting budget.

## 20. Privacy and Compliance Considerations

- **Egypt's Personal Data Protection Law (Law No. 151 of 2020)** and its executive regulations may apply to employee, customer, and supplier personal data, including consent, purpose limitation, cross-border transfer, and breach notification. **This is flagged for legal review.** The system makes **no compliance claims.**
- **Data residency.**
  - The choice of cloud region and any external AI or SaaS provider can mean a cross-border transfer, so each needs legal review and owner authorization.
  - An on-premises deployment keeps the data local.
- **Attendance location data.** Location is collected **only at the moment of check-in or check-out**, only when the organization has enabled location-based attendance, and only after the employee is told in the app what is collected and why.
  - **No background or continuous location tracking.**
  - **The coordinates are never kept** (P3-05, D-104): not in the records, the audit trail, or the log. They are compared with the business locations in memory. What is kept is whether the person was inside one, which one, and how far from the nearest one otherwise.
  - Nobody is kept from checking out over a location.
  - *In the app (P3-07, D-106):* the check-in card says what is compared and why before anything is read. The phone is asked once, as the button is pressed, with the foreground permission only. A check-in made without a network holds its position in the encrypted queue until it is sent, and nowhere else.
- **Leave.** What it is for may be medical (P3-08, D-107).
  - The reason and the documents are only for the employee, for whoever is asked to approve the leave while they are, and for holders of `leave.documents.view`.
  - Everyone else who sees leave gets the kind and the days, without them. Lists never carry them, and nobody can search by them.
  - The audit trail records that a reason changed, and never its text. Notifications don't name the type of leave.
  - The team's calendar shows who is away, and neither the type nor the reason.
- **What an employee asked a department for** is read by the employee, by whoever was asked to approve it, and by those with `employee_services.view` over that department (P3-12, D-111). IT doesn't read what HR was asked for. The note about what came of it isn't in the notification.
- **Announcements** reach only their audience (P3-12, D-111). A draft, and one that was withdrawn or is over, is read only by those who could publish it. Who has read one isn't recorded.
- **A file of employees to import** has names, work contacts, and contracts (P3-13, D-112). Only whoever uploaded it can open it. It is deleted after the import, or within a day. It has no column for national IDs, birth dates, private contacts, or bank accounts, and one with such a heading is refused. The log never has its content or name.
- **A file of customers, suppliers, or products to import** (D-132, D-174) is kept the same way: only its uploader opens it, and it goes after the import, or within a day. A file of suppliers has no column for a bank account, which a second person approves (SoD-09).
- **Timesheets** that weren't sent are their employee's alone (P3-10, D-109). Nobody else can open a draft or learn that there is one. The notification that a sheet was opened again doesn't say why.
- **Minimization and access:**
  - Employees can view their own personal data.
  - Retention policies are configurable for each data class (Rule §13).
- **Development data.** Development and test environments use **synthetic data only**. Production data is never copied to non-production environments without owner authorization and proper anonymization.

## 21. Incident Response Basics

- **Severity levels:**
  - **SEV1:** active breach or data exposure
  - **SEV2:** confirmed vulnerability being exploited, or a hash-chain break
  - **SEV3:** suspicious activity
- **Steps:**
  1. **Detect:** alerts (§14).
  2. **Contain:** revoke sessions, rotate keys, suspend accounts, turn off the AI provider, integrations, or modules with feature flags.
  3. **Eradicate.**
  4. **Recover:** from verified backups if needed.
  5. **Post-incident review,** recorded in DECISIONS.md or a runbook.
- **Kill switches that must exist:**
  - global session revocation
  - signing-key rotation
  - a feature flag for each module, for AI, and for each integration
  - maintenance mode
- The owner names a security contact and legal counsel. **Breach-notification duties under the PDPL need legal review.**

## 22. Security Testing

- **Automated tests (Rule §24), required before each phase gate:**
  - authentication: login, MFA, lockout, rotation, reuse detection, revocation, suspension
  - authorization: permission checks, data scope, field masking, separation of duties
  - organization isolation, including the route meta-test
  - portal schema leakage
  - file-upload rejection
  - rate limits
  - audit immutability and the hash chain
  - idempotency and duplicate prevention
  - AI tool permission enforcement (Phase 10)
- **CI:** Ruff security rules, `pip-audit`, `npm audit`, secret scanning.
- **Phase gates:** the threat model in §2 is reviewed and updated whenever a module adds a new asset type.
- **Phase 11:**
  - a full security review and a tested backup restoration
  - an independent penetration test, which may be a paid service and **needs owner approval**

---

## Open Security Decisions

| Topic | Options | Decide by |
|---|---|---|
| PostgreSQL Row-Level Security as defense in depth | Enable for tenant tables, or rely on application scoping alone | Before Phase 9 (D-098) |
| Secret manager | Docker secrets, Vault, or a cloud provider's manager | Phase 11 (depends on hosting) |
| Certificate pinning (mobile) | Pin, or don't (rotation risk) | Before the first production release |
| Jailbreak and root detection | Use as a risk signal only, or skip | Before the first production release |
| JWT algorithm | Keep HS256, or move to EdDSA if a second verifier appears | When a second verifier is introduced |
| Backup tooling | pgBackRest, or `pg_basebackup` with WAL-G | Phase 11 |
| Default MFA-required roles | Confirm the §3.7 list | Owner review |
