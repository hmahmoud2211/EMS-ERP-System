# API Conventions

> **Status:** **Approved** (Phase 0 signed off 2026-12-14). These conventions are binding for every endpoint from Phase 1 onward.
> **Built at the Phase 1 gate (P1-26):** §1–§8; optimistic locking (§9); §10; §15–§17; §19; and the authentication rate-limit classes (§18). **Built in Phase 2:** `Idempotency-Key` (§9, D-087), WebSockets (§14, D-091), and files (§11, D-092). **Still to come:** bulk operations (§12) and asynchronous jobs (§13) with their first endpoints, and the `read`, `write`, `export`, and `ai` rate-limit classes.
> **Applies to:** the FastAPI backend (`backend/app/`) and every client that calls it. The first client is the mobile app; a future web app will follow.
> **Related:** [DEVELOPMENT_RULES.md](DEVELOPMENT_RULES.md) §9–§12 and Appendix A, [DECISIONS.md](DECISIONS.md) (D-004, D-017, D-030, D-033), [SECURITY.md](SECURITY.md), [PERMISSIONS.md](PERMISSIONS.md).

---

## 1. Base Path and Versioning

- Every business endpoint lives under **`/api/v1`**. Health endpoints are the only exception (§19).
- **These changes are allowed within v1:**
  - new endpoints
  - new optional request fields
  - new response fields
  - new enum values
- Clients must therefore tolerate unknown response fields. They must treat an unknown enum value as "unknown" and must not crash on it.
- **These changes are breaking:**
  - removing or renaming a field
  - changing a field's type or meaning
  - making an optional request field required
  - changing an error code

  Breaking changes are never made in place. The affected endpoint gets a new version (`/api/v2/...`), and the v1 endpoint keeps working until its sunset date.
- **A deprecated endpoint returns these headers:**
  - `Deprecation: true`
  - `Sunset: <HTTP-date>` (RFC 8594)
  - `Link: <successor>; rel="successor-version"`

  Every deprecation is also recorded in [CHANGELOG.md](CHANGELOG.md).
- Installed mobile apps cannot be updated instantly. The mobile app sends `X-Client-Version` (semver) and `X-Client-Platform` (`ios` or `android`). When a client is below the minimum supported version, the server returns `426 client_upgrade_required`. Clients without the header are allowed during development only.

  *As built (P1-14, D-074):* the minimums are `CLIENT_MIN_VERSION_IOS` and `CLIENT_MIN_VERSION_ANDROID` (unset: no minimum). Every `/api/` request is checked except `/api/v1/docs` and `/api/v1/openapi.json`. The platform is case-insensitive, and a pre-release counts as its release. A malformed version or an unknown platform is `400 malformed_request`. A request without both headers is served in development and tests and gets `426` in staging and production.
- The bootstrap response (`GET /api/v1/me/bootstrap`) is a contract with the app, kept in `contracts/bootstrap.schema.json`. Fields may be added, never removed or changed; a test fails when the schema and the file differ (D-074).

## 2. Resource Naming

| Rule | Example |
|---|---|
| Plural, kebab-case resource paths | `/api/v1/purchase-orders`, `/api/v1/leave-requests` |
| Path parameters are `<entity>_id` | `/api/v1/purchase-orders/{purchase_order_id}` |
| Nest only for true ownership (the child cannot exist without the parent) | `/api/v1/purchase-orders/{purchase_order_id}/lines` |
| Relationships that aren't ownership use filters, not nesting | `/api/v1/projects?customer_id=…`, not `/customers/{id}/projects` |
| State transitions are action endpoints, `POST /{resource}/{id}/actions/{action}` | `POST /api/v1/purchase-orders/{id}/actions/submit` |
| Action names are kebab-case verbs | `submit`, `cancel`, `post`, `reverse`, `request-changes`, `issue`, `receive` |
| Approval decisions go through the **shared approvals endpoints**, never per-module "approve" routes | `POST /api/v1/approval-tasks/{approval_task_id}/actions/approve` |
| The current user's own resources sit under `/me` | `/api/v1/me`, `/api/v1/me/bootstrap`, `/api/v1/me/sessions`, `/api/v1/me/employee-profile` |
| Authentication flows sit under `/auth` | `/api/v1/auth/login`, `/api/v1/auth/refresh`, `/api/v1/auth/logout` |
| External (portal) users only call `/portal` routes, plus `/auth` and `/me` | `/api/v1/portal/quotations` |

A status field is **never** changed through `PATCH`. Status changes only happen through action endpoints, so the service layer can enforce valid transitions, permissions, approvals, and audit logging.

## 3. HTTP Methods and Status Codes

| Method | Use | Success |
|---|---|---|
| `GET` | Read a resource or a list. Never has side effects. | `200` |
| `POST` (collection) | Create | `201`, with the created resource and a `Location` header |
| `POST` (action) | State transition or command | `200` with the updated resource, or `202` for async jobs |
| `PATCH` | Partial update. An omitted field is unchanged; `null` clears a nullable field. `null` for a field that can't be cleared is `422`, field code `required` (D-056). | `200` with the updated resource |
| `PUT` | Replace a singleton settings document, such as user preferences, or all of one's own week (`PUT /me/timesheet-weeks/{day}`, D-109). The week carries its `version`, as a `PATCH` does, and the same content again changes nothing. | `200` |
| `DELETE` | Delete or soft-delete, where business rules allow it | `204` |

| Status | Meaning |
|---|---|
| `400` | Malformed request, invalid query parameter, invalid cursor, or missing organization context |
| `401` | Not authenticated, or the token is invalid or expired |
| `403` | Authenticated, and the record is visible, but the action isn't permitted (this includes separation-of-duties blocks) |
| `404` | The resource doesn't exist **or is outside the caller's data scope**, so its existence isn't revealed (see [SECURITY.md](SECURITY.md) §4) |
| `409` | Conflict with the current state: version conflict, invalid transition, duplicate, idempotency conflict, locked period, insufficient stock |
| `413` / `415` | Payload too large / unsupported media type |
| `422` | Well-formed input that fails validation or a business rule |
| `426` | The client app version is below the supported minimum |
| `429` | Rate limit exceeded. Includes `Retry-After`. |
| `500` / `503` | Unexpected server error / dependency unavailable. Never includes internal details. |

## 4. Request and Response Shapes

- JSON only (`application/json; charset=utf-8`). Field names are **snake_case** (D-004).
- Single resources are returned **without an envelope**: the object itself.
- Lists always use this shape:

  ```json
  {
    "items": [ ... ],
    "page": { "limit": 25, "next_cursor": "…", "has_more": true }
  }
  ```

  `page.total` appears only when the endpoint allows `include_total=true`, because counting is expensive.
- Every resource includes `id`, `created_at`, and `updated_at`. Mutable resources also include `version` (§9).
- IDs are UUIDv7 strings (D-017), and clients treat them as opaque. Human-facing document numbers are separate fields, such as `project_number` or `po_number`.
- Missing values are returned as `null`, not omitted. The one exception is fields hidden by field-level permissions. Those are **omitted**, and they are declared optional in the schema.
- Booleans use `is_` or `has_` prefixes: `is_active`, `has_attachments`.
- Related records are embedded as small summaries, never as full objects. For example, `"customer": {"id": "…", "name_en": "…", "name_ar": "…"}`. The repository loads them eagerly, so there are no N+1 queries.
- Requests containing unknown fields are rejected (`extra="forbid"`).
- Fields the server controls are never accepted from clients:
  - `id`, `organization_id`
  - `status`, `version`
  - `created_by`, `approved_by`
  - document numbers
- Partial responses through a `fields=` parameter and expansion through `expand=` are **not supported initially**. Endpoints use separate List and Detail schemas instead.

## 5. Pagination

**Cursor (keyset) pagination is the default** for every list endpoint.

| Parameter | Rule |
|---|---|
| `limit` | Default `25`, maximum `100`. A larger value gets `400 invalid_query_parameter`. |
| `cursor` | The opaque value from the previous response's `page.next_cursor`. Omit it for the first page. |

- The cursor is base64url-encoded JSON. It holds the last row's sort-key values, its `id`, and a fingerprint of the sort, the filters, and whatever else the endpoint reads, such as the date of the attendance board (`ListQueryDependency(besides=…)`, D-104). Clients must not build or parse cursors.
- `id` is always added as the final sort key, so ordering is stable even when sort values tie.
- Changing the sort or filters while passing an old cursor returns `400 invalid_cursor`.
- The server re-applies organization and data-scope filters to every page. Tampering with a cursor can therefore never widen access.
- Offset pagination (`page`, `page_size`) may be added **only** for small, bounded admin tables, and only if a future web data table genuinely needs page numbers. Each use needs an entry in DECISIONS.md.

## 6. Filtering, Search, and Sorting

**Filters**

- Each endpoint has its own **allowlist** of filter fields, documented in OpenAPI.
- An unknown filter field returns `400 invalid_query_parameter`. Unknown filters are never silently ignored.

| Syntax | Meaning | Example |
|---|---|---|
| `field=value` | Equals | `status=approved` |
| `field=a&field=b` | Any of (IN). The app's client repeats a filter's name for each value of a list. | `status=approved&status=pending_approval` |
| `field__ne=` | Not equal | `status__ne=cancelled` |
| `field__gt=` `__gte=` `__lt=` `__lte=` | Range (dates, numbers, decimal strings) | `created_at__gte=2026-12-01T00:00:00Z` |
| `field__isnull=true/false` | Null check | `closed_at__isnull=true` |
| `tag=a&tag=b` (a list field) | The list holds any of the values | `tag=hvac&tag=bms` |
| `q=` | Free-text search across the endpoint's documented search fields | `q=chiller` |

**Search (`q`)**

- Searches are server-side and case-insensitive, with a minimum of 2 characters.
- Text is normalized on both sides (D-094): case, the forms of alef, yaa, hamza, and taa marbuta, diacritics, tatweel, and Arabic or Persian digits make no difference. `احمد` finds `أَحمد`.
- The term matches as one piece, anywhere in one of the fields. `%` and `_` are ordinary characters.
- A list of employees' records (leave, attendance corrections, timesheets) is searched by the number and by the employee's names and code. The `employees` interface has the column for it (`employee_text`).
- **Global search** (`GET /search`) differs in three ways: each word is matched on its own, the best matches come first, and there is no next page. `has_more` says whether some were left out, and each module's own list has them all.
- Clients debounce search input (Rule §20).

**Sorting**

- Format: `sort=-created_at,name_en`. A leading `-` means descending.
- Each endpoint has an allowlist of sort fields and a documented default sort. An unknown sort field returns `400 invalid_query_parameter`.

**Scope**

- Filters can only narrow results inside the caller's data scope. They can never widen it.
- `organization_id` is never a client filter for internal users. The organization comes from the context described in §8.

## 7. Errors

Every error response, at every status code, uses this envelope:

```json
{
  "error": {
    "code": "validation_error",
    "message": "Some fields are invalid.",
    "details": [
      { "field": "email", "code": "invalid_format", "message": "Enter a valid email address.", "params": {} }
    ],
    "request_id": "0193b1e2-7c4a-7d10-8a2b-3c4d5e6f7a80"
  }
}
```

### Rules

- `code` is a **stable** machine identifier, and clients rely on it.
  - The mobile app maps `code` to the translation key `errors.<code>`.
  - If the code is unknown, the app falls back to a generic message for the HTTP status.
  - `message` is localized from `Accept-Language`, but it is for display and logs only. Never branch on it.
  - *As built (P1-19, D-079):* the app shows `message` when the response has the envelope, since the API's catalogs already cover every module's codes in both languages, and uses its own text only for failures without an envelope (no connection, a timeout, a proxy's error page). Screens branch on `code`.
- `details` lists field-level problems.
  - `field` is a dotted path, such as `lines.2.quantity`.
  - Field codes are: `required`, `invalid_format`, `too_short`, `too_long`, `out_of_range`, `invalid_choice`, `not_unique`, `invalid_reference`, `inactive_reference`, `unknown_field` (D-049, D-056), plus `incorrect` (for example a wrong current password), `password_reused` (D-063), and `too_common` (a guessable password, D-068).
  - `invalid_reference` means the referenced record doesn't exist or is outside the caller's scope. `inactive_reference` means it exists but is inactive, so new links to it are refused.
  - `params` carries values for the message template, such as `{"max_length": 100}`. When one of a bilingual pair is required, both fields get `required` with `params.any_of`, for example `{"any_of": ["name_en", "name_ar"]}`.
- Module-specific codes are namespaced as `<module>.<code>`, for example `finance.unbalanced_entry` or `leave.insufficient_balance`. Generic codes have no prefix.
  - A module's messages live in `app/modules/<module>/locales/<locale>.json`, under `errors.<module>` (and its email templates under `emails.<module>`, D-067). A module catalog can't define anything outside its own namespace, so it can never replace a core message (D-056).
  - The codes in use are listed in the module's `exceptions.py`. For example, `organizations` has `organizations.hierarchy_cycle` and `organizations.department_branch_mismatch` (422), and `organizations.parent_inactive` and `organizations.active_dependents` (409). `employees` has `employees.reporting_cycle` and `employees.placement_mismatch` (422), and `employees.placement_inactive` and `employees.has_direct_reports` (409) (D-059). `users` has `users.self_suspension`, `users.mfa_already_enabled`, `users.mfa_not_enabled`, and `users.mfa_enrollment_not_started` (409). `auth` has `auth.reset_token_invalid` and `auth.verification_token_invalid` (400; unknown, used, and expired tokens look the same) and `auth.email_already_verified` (409) (D-068), and `auth.mfa_challenge_invalid` (401: the sign-in challenge is unknown, expired, used, or out of attempts; sign in again) (D-070). `access` has `access.self_grant`, `access.super_admin_required`, and `access.group_scope_required` (403), `access.system_role` and `access.template_role` (409), and `access.user_type_mismatch` and `access.scope_not_supported` (422) (D-072).
- **Never expose internal details:** no SQL, stack traces, constraint names, file paths, or library messages. Those go to the server logs under the same `request_id`.
- FastAPI's default validation response is replaced with this envelope.

### Generic Error Codes

| Code | HTTP | When |
|---|---|---|
| `malformed_request` | 400 | Invalid JSON, wrong content type, or an invalid path or header parameter (D-049) |
| `invalid_query_parameter` | 400 | Unknown or invalid filter, sort, or limit |
| `invalid_cursor` | 400 | The cursor is malformed or doesn't match the current sort and filters |
| `organization_context_required` | 400 | An organization-scoped endpoint was called without `X-Organization-ID` |
| `authentication_required` | 401 | No credentials |
| `invalid_credentials` | 401 | Login failed. Deliberately non-specific. |
| `token_expired` | 401 | The access token expired. The client refreshes once and retries. |
| `token_invalid` | 401 | Bad signature, revoked session, or malformed token. `401` token errors carry `WWW-Authenticate: Bearer error="invalid_token"`. |
| `account_suspended` | 403 | The user is suspended. Reported on sign-in only after the right password. |
| `permission_denied` | 403 | Missing permission for an action on a visible record |
| `module_disabled` | 403 | The module, or its feature flag, is disabled for the active organization ([MODULE_REGISTRY.md](MODULE_REGISTRY.md) §1) |
| `reauthentication_required` | 403 | A sensitive action needs a recent password or MFA confirmation (step-up) |
| `password_change_required` | 403 | The user must change their password first. Only `/me` routes and sign-in work until then (D-063). |
| `mfa_enrollment_required` | 403 | The user holds a role that requires MFA and hasn't turned it on. Every permission check answers this until they enroll; `/me` routes keep working (D-072). |
| `self_approval_forbidden` | 403 | Separation of duties: approving your own request |
| `not_found` | 404 | Missing, or outside the caller's scope |
| `method_not_allowed` | 405 | The path exists but not for this HTTP method. The `Allow` header lists the methods. |
| `conflict` | 409 | Generic state conflict |
| `duplicate_record` | 409 | A unique business key already exists |
| `record_in_use` | 409 | A delete was refused because other records refer to this one. Deactivate it instead (D-056). |
| `version_conflict` | 409 | Optimistic-lock mismatch (§9) |
| `invalid_state_transition` | 409 | The action isn't allowed from the current status |
| `idempotency_conflict` | 409 | The same `Idempotency-Key` was used with a different payload |
| `request_in_progress` | 409 | The same `Idempotency-Key` is still being processed. Includes `Retry-After`. |
| `period_locked` | 409 | The accounting period is closed or locked |
| `insufficient_stock` | 409 | A stock move would go negative |
| `payload_too_large` | 413 | Body or file over the size limit. Request bodies stop at `REQUEST_BODY_MAX_BYTES` (default 1 MiB). |
| `unsupported_media_type` | 415 | Content type not allowed |
| `validation_error` | 422 | Field validation failed (see `details`) |
| `business_rule_violation` | 422 | Valid input that a domain rule rejects. A namespaced code is used when one exists. |
| `file_rejected` | 422 | Upload failed type sniffing or the malware scan |
| `client_upgrade_required` | 426 | The app version is too old |
| `rate_limited` | 429 | Rate limit exceeded |
| `internal_error` | 500 | Unexpected failure |
| `service_unavailable` | 503 | A dependency is down or maintenance is under way |

## 8. Standard Headers

| Header | Direction | Rule |
|---|---|---|
| `Authorization: Bearer <access_token>` | Request | Required on everything except `/auth/login`, `/auth/refresh`, the password-reset endpoints, the email-verification confirmation, and health. |
| `Accept-Language: ar` or `en` | Request | Sets the language of messages, emails, and generated documents. Fallback order: user preference, then the organization default, then `en`. The response echoes it in `Content-Language`. |
| `X-Organization-ID: <uuid>` | Request | The **active organization** for organization-scoped endpoints. It is validated against the user's memberships: a caller with no grant in that organization gets `403 permission_denied`, a missing header gets `400 organization_context_required`, and a value that isn't a UUID gets `400 malformed_request`. It is not needed for `/auth`, `/me`, or `/me/bootstrap`. |
| `X-Request-ID: <uuid>` | Both | Optional on requests. The server generates one if it is missing or invalid. It is always echoed in the response, in error bodies, in logs, and in audit events. |
| `Idempotency-Key: <uuid>` | Request | See §9. Generated by the client. |
| `X-Client-Version`, `X-Client-Platform` | Request | Sent by the mobile app (§1). |
| `RateLimit-Limit`, `RateLimit-Remaining`, `RateLimit-Reset` | Response | Sent on rate-limited routes. `Retry-After` is added on `429`. |
| `Cache-Control: no-store` | Response | On every `/api/` response (D-049) |

The branch is not a header. Users act at the organization level, and the branch scope comes from the user's role assignments and from the record's own `branch_id`.

## 9. Idempotency and Optimistic Locking (D-030)

### Idempotency-Key

- **Required** for:
  - financial postings, payments, and reversals
  - stock moves: issue, receive, transfer, adjust
  - payroll runs
  - creates submitted from the offline sync queue
  - state-transition actions that create downstream records

  Each such endpoint is marked `x-idempotency: required` in OpenAPI. A request without a key gets `400 malformed_request`, with the detail `{"field": "Idempotency-Key", "code": "required"}`.
- **Accepted but optional** on any other `POST` (`x-idempotency: optional`). Not used on `GET`, `PATCH`, or `DELETE`, where the header is ignored.
- **Not supported** (`x-idempotency: unsupported`: nothing is stored or replayed, and the request runs each time) on:
  - public routes
  - routes whose request or response carries credentials: passwords, codes, tokens, TOTP secrets, recovery codes. None of these may be stored, even as a hash.
- **Scope:** user + HTTP method + route template + key. The key is a client-generated UUID; anything else gets `400 malformed_request` (`"code": "invalid_format"`). Keys are kept for **24 hours**.
- **What is stored:**
  - a keyed hash of the request (HMAC-SHA256, D-100): method, concrete path, sorted query string, `X-Organization-ID`, and the exact body bytes. A retry must resend the same bytes.
  - the response status, its JSON body, and its `Location` header.
- **Only a 2xx is stored.** It is written in the same transaction as the request's changes, and the client receives it only after that commit. Emails the request sends go out after it too. A failed request stores nothing, so the client may retry it with the same key. Whatever the request changed before it failed is kept, as without a key.
- **The key is claimed after authorization**, so a replay still needs the permission.
- **Checked before routing:** on every `POST` under `/api/v1`, `unsupported` routes included, a malformed key gets `400` and the key is locked while its request runs. The lock is on the key alone, so two requests with one key never run at the same time, even on different routes or for different users.

| Situation | Result |
|---|---|
| Same key, same payload, already finished | The **stored response is replayed**, with the same status, the same JSON value, and `Location`, plus `Idempotent-Replayed: true`. Nothing runs again. |
| Same key, different payload | `409 idempotency_conflict` |
| Same key, first request still running | `409 request_in_progress` with `Retry-After: 1` |
| Same key on another route, or by another user | A separate scope: the request runs (after the first has finished, as above). |

Idempotency keys work alongside database unique constraints; they do not replace them. Duplicate prevention is enforced at both layers (Rule §13).

### Optimistic Locking

**Decision:** the client sends `version` in the request **body**. ETag / `If-Match` is not used.

**Why:**

- Offline queue entries already store their payloads (Rule §21), so the base version travels with the payload naturally.
- The version is typed in OpenAPI and in the generated TypeScript types.
- No custom header handling is needed in Axios.

**How it works:**

- Every mutable resource returns an integer `version`.
- `PATCH` and every action endpoint **require** `version` in the body.
- The server updates `… WHERE id = :id AND version = :version`, which SQLAlchemy does through `version_id_col`.
- A mismatch returns `409 version_conflict`. The `details` include the current version, as `{"field": "version", "code": "out_of_range", "params": {"current_version": 4}}`, and the client refetches and shows the conflict to the user.
- A version conflict is never resolved by silently retrying with the newer version.
- **Exception, approval tasks (D-089):** `/approval-tasks/{id}/actions/*` take no `version`. A task is decided once, and its state machine refuses a second decision (`409 invalid_state_transition`). A version would only make two approvers of one stage race over the request, which the engine already serializes.

## 10. Data Formats (D-004)

| Type | Wire format | Example |
|---|---|---|
| Money | Object holding a decimal string and an ISO 4217 code (`app/shared/schemas/money.py`, built in P2-03) | `{"amount": "1250.50", "currency": "EGP"}` |
| Decimal / quantity / percentage / rate | Plain decimal string: no exponent, no thousands separators | `"12.500"`, `"42.50"` (percent), `"48.25000000"` (exchange rate) |
| Coordinates | Decimal degrees (WGS 84) as decimal strings, six decimals at most (D-103) | `"30.044420"` |
| Integer counts | JSON number | `"quantity_lines": 3` |
| Timestamp | ISO 8601 UTC with `Z` | `"2026-12-14T09:30:00Z"` |
| Calendar date | `YYYY-MM-DD`, no timezone | `"2027-03-31"` |
| Time of day | `HH:MM` in 24-hour format, interpreted in the timezone its record or calendar names. An end that isn't later than the start is the next day's where a record allows it, as a shift does (D-103) | `"08:30"` |
| Range of days | `start_date` and `end_date`, both included, with a limit each endpoint states (`GET /calendar-days`, `GET /work-days`, `GET /attendance-report`, `GET /leave-calendar`; `period_of` and, for a body, `checked_period` in `app/shared/schemas/period.py`) | `start_date=2027-03-01&end_date=2027-03-31` |
| Timezone | IANA name | `"Africa/Cairo"` |
| Duration | Integer minutes, with the unit in the name | `"labor_minutes": 450` |
| Enums | Lowercase snake_case strings | `"pending_approval"` |
| Bilingual text | Paired `*_en` and `*_ar` fields | `"name_en": "Pump", "name_ar": "مضخة"` |

**Money rules**

- Clients never do arithmetic on money values with JavaScript numbers. Totals come from the server.
- Rounding to a currency's minor units happens in the service layer, according to [ACCOUNTING_RULES.md](ACCOUNTING_RULES.md).
- Supported currencies are configuration data. EGP, SAR, OMR, USD, and EUR are seeded.

**Bilingual text**

- Both language fields are always returned.
- Clients show the user's language and fall back to the other field if it is empty.
- Which language fields are required is defined for each entity in [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md).

**Dynamic form values (D-090)**

- A generic request's `values` is an object keyed by the form's field keys. Each value uses the format above for its type: a decimal string for a number (an integer is accepted too, a float never), the money object for an amount, `{"start": "<date>", "end": "<date>"}` for a date range, an option's value or a list of them for choices, `true` or `false` for a checkbox or switch, and an id for a person or a department.
- An error on a value names its path, such as `values.trip.end` or `values.budget.amount`, so the app can put it on the field.

**Enums**

- Built-in enum labels are translated in the client with the key `enums.<enum_name>.<value>`.
- Statuses that administrators configure (Rule §4) are returned with their own `name_en` and `name_ar`.

## 11. Files (Upload and Download)

Files never pass through the API as base64 or multipart in normal flows. The API hands out **presigned URLs** for private object storage (S3 or MinIO).

```text
1. POST /api/v1/files/upload-sessions
     { "purpose": "documents.version", "file_name": "site-photo.jpg", "content_type": "image/jpeg", "size_bytes": 2483021 }
   → 201 { "upload_session_id": "…", "upload_url": "…", "required_headers": {…}, "expires_at": "…" }
2. Client PUTs the bytes directly to upload_url, with exactly required_headers (valid 5 minutes; exact size and content type enforced).
3. POST /api/v1/files/upload-sessions/{upload_session_id}/actions/complete
   → 200 { "id": "…", "file_name": "…", "content_type": "…", "size_bytes": …, "status": "available" | "pending_scan", … }
   → 409 conflict while the bytes have not arrived
   → 422 file_rejected, with the reason in details[0].params.reason: size, type, macros, image, or malware
4. The file's id, the same as the upload session's, is given to the owning resource (a document version, a form's `file` field).
```

- Completing twice is harmless: the second call gives the first one's answer.
- Upload sessions refuse an `Idempotency-Key`, because the stored response would hold the signed URL.
- A file nobody attaches is deleted after a day.

- A record with several files takes them as `file_ids`, the whole list: the caller's new uploads, and those it has that stay. It gives up the others. It answers with `files` (D-101).

**Downloads**

- `GET /api/v1/files/{file_id}/download-url` returns `{"url": "…", "expires_at": "…"}`. The URL is valid for 5 minutes.
- The URL is issued only after the permission check on the owning record. A file that belongs to no record yet is its uploader's only. Anyone else gets `404`.
- `GET /api/v1/files/{file_id}` describes the file. A `pending_scan` file can't be downloaded yet (`409 conflict`).
- Every URL handed out is recorded in the download history.

**Validation**

- Each `purpose` has its own allowlist of types and its own size limit. The defaults are configurable:
  - images: 10 MB
  - documents: 25 MB
  - drawings: 100 MB
- Type sniffing, the malware scan, and metadata stripping are described in [SECURITY.md](SECURITY.md) §11.

## 12. Bulk Operations

- There is **no generic bulk update or bulk delete.**
- A bulk endpoint is added only when a workflow needs it. It takes the form `POST /api/v1/<resource>/actions/bulk-<action>` and accepts at most **100 IDs**.

| Operation type | Behaviour |
|---|---|
| Independent operations (e.g. mark notifications read) | Per-item results: `{"results": [{"id": "…", "status": "succeeded"}, {"id": "…", "status": "failed", "error": {…}}]}` |
| Financial or inventory operations | **All-or-nothing** in one transaction. An `Idempotency-Key` is required. |

Every item is still permission-checked and audit-logged individually.

**Importing records from a file** (D-112, D-132, D-174: `POST /api/v1/employee-imports`, `/customer-imports`, `/product-imports`, `/supplier-imports`)

- The file is uploaded first, for a purpose of its own (§11), and the body has its `file_id`. Only the caller's own upload is taken.
- `POST …/actions/check` answers `200` with what the file has, `issue_count`, and the first hundred `issues`. Each has `line` (the row of the sheet), `column`, `code`, and a localized `message`. A problem any import may have has an `imports.*` code, such as `imports.not_a_date`; the rest are the module's. Nothing is written.
- `POST …` writes everything or nothing. With any problem it answers `409 <module>.import_has_problems`, and the client checks again.
- It is synchronous while the largest file it takes is done in seconds. One that isn't becomes a job (§13).

## 13. Asynchronous Jobs

Expensive work runs as a Celery job: large reports, exports, payroll calculation previews, and imports too large to wait for (§12).

- **Start:** the endpoint returns `202 Accepted`, `Location: /api/v1/jobs/{job_id}`, and a body of `{"job": {"id": "…", "kind": "report_export", "status": "queued"}}`.
- **Status:** `GET /api/v1/jobs/{job_id}` returns `status` (`queued`, `running`, `succeeded`, `failed`, `cancelled`), `progress_percent`, and `result` (for example `{"file_id": "…"}`), or an `error` in the standard error shape.
- **Notification:** when the job finishes, a notification is sent over WebSocket and in-app, so clients don't need to poll aggressively.
- **Ownership:** only the job's creator can see it. Results expire after 7 days.

## 14. WebSockets (D-033)

**Connection**

- Endpoint: `wss://<host>/api/v1/ws`. Plain `ws://` is allowed in local development only.
- Authentication:
  - Within 5 seconds of connecting, the client must send `{"type": "auth", "data": {"access_token": "…"}}`. The **token is never put in the URL**, because URLs end up in logs.
  - On success, the server replies `auth.ok`.
  - After a token refresh, the client sends `auth` again, with a token of the same user.
  - The server checks the token again every minute and when it expires, so a revoked session or a suspended account is closed within a minute.

**Messages**

- Every message uses this envelope:

  ```json
  { "id": "<uuidv7>", "type": "notification.created", "data": { … }, "sent_at": "2026-12-14T09:30:00Z" }
  ```
- **Server to client:** server push only. Built so far (P2-05): `auth.ok` and `notification.created`, whose data is `organization_id`, `notification_id`, and `type_code`. Later modules add their own types; the client ignores a type it doesn't know.
- **Client to server:** only `auth` and `ping`. A `ping` keeps the connection open and gets no answer. Anything else closes the socket (`1008`).
- Each user has one channel, worked out from the principal. Clients cannot subscribe to other channels. Messages from every organization the user belongs to arrive on it, so the client checks `organization_id`.
- **Payloads are minimal:** IDs, entity type, `version`, and a non-confidential title key. Clients invalidate the affected TanStack Query keys and refetch over REST.
- **The app** (P2-10, D-096) keeps one connection while it is in the foreground, online, and signed in, and pings every 30 seconds. After `1008` or `4403` it stays closed. After `4401` it renews the token first. Otherwise it tries again after 1 second, then longer each time, up to a minute, at a random point in the second half of the wait.

**Reliability**

- Delivery is at most once. **REST is the source of truth.**
- After a reconnect, the client resynchronizes over REST (unread count, `GET /notifications?created_at__gt=…`).

**Close codes**

| Code | Meaning |
|---|---|
| `1008` | A message that is neither `auth` nor `ping` |
| `1011` | The server failed, for example because Redis went away. The client reconnects. |
| `4401` | The first message isn't a valid `auth`, its token is refused, or a token expired |
| `4403` | The session was revoked, the account was suspended or must change its password, or a new token belongs to another user |
| `4408` | Authentication timeout |
| `4429` | Rate limited (not built yet) |

## 15. Localization

- `Accept-Language` sets the language of `message` strings, emails, push notification text, and generated PDFs.
- Push notifications and emails sent in the background, outside any request, use the recipient's stored language preference.
- The client never depends on server message text. It always maps `code` (§7).

## 16. OpenAPI

- **Tags:** one per backend module id (`organizations`, `auth`, `procurement`, …).
- **operationId:** `<module>_<verb>_<resource>`, for example `projects_list_projects`, `projects_get_project`, `procurement_submit_purchase_order`, `auth_refresh_token`. The verbs are `list`, `get`, `create`, `update`, `delete`, or the action name. Operation IDs are unique and stable, because the generated TypeScript depends on them.
- **Schema names:** PascalCase and unique across the API, such as `ProjectRead`, `ProjectListItem`, `PurchaseOrderCreate`. Add a module prefix only when two names collide.
- **Every operation documents:**
  - a summary
  - its permission(s)
  - its error responses, using the shared `ErrorResponse` schema
  - at least one example per request and per success response
  - its filter and sort allowlists
- **Extensions:**
  - `x-permissions: ["procurement.purchase_orders.submit"]`, generated automatically from the route's `require_permission` dependency
  - `x-access: public | authenticated | member`, for routes that need no permission (§17). `member` also names the module, in `x-module`.
  - `x-step-up: true`, for routes that also need a recent authentication (PERMISSIONS §9, D-070)
  - `x-idempotency: required | optional | unsupported`, on every `POST` (§9, D-087)
  - `x-data-scoped: true`
- **TypeScript generation:** `openapi-typescript` writes `mobile/src/api/generated/`. That folder is generated, never hand-edited, and exempt from line limits.
  - *As built (P1-19, D-079):* the document is kept in `contracts/openapi.json`. A backend test fails when it differs from the code (`UPDATE_CONTRACTS=1 uv run pytest tests/core/test_openapi_contract.py` rewrites it), and the mobile checks fail when `src/api/generated/schema.ts` differs from it (`npm run api:types` regenerates it).
- **Swagger UI:** served at `/api/v1/docs`, with the schema at `/api/v1/openapi.json`. Both are enabled in development, test, and staging, and disabled in production (D-049). Restricting them to administrators in production remains a later option.

## 17. Permissions per Endpoint

- Every route declares its permission through `Depends(require_permission("<permission_id>"))`.
- Routes that have no permission (`/auth/*`, `/me/*`) are explicitly marked with `Depends(public_access)` or `Depends(require_authenticated)`. Health endpoints sit outside `/api/v1`.
- A user's own records inside a module, such as their notifications, use `Depends(require_membership("<module>"))`: any member of the active organization, while the module is on there (D-091). The same rule serves a record read by the people in it, such as one approval, where the service decides who they are and anyone else gets `404` (D-096). The WebSocket declares no rule, because it authenticates with its first message (§14).
- **The app refuses to start** if a route under `/api/v1` declares no access rule, more than one, or a permission that no module registered (D-051). Each module also has a test matrix that calls every one of its endpoints without the permission and from another organization.
- Without an authenticator the API answers `401` on every protected route, and without a permission resolver it answers `403`. Nothing is open by default (D-051).
- Permission IDs follow [PERMISSIONS.md](PERMISSIONS.md): `<module>.<action>` or `<module>.<resource>.<action>`.
- Each permission check also applies the data scope that comes from the matched role assignment (own, team, department, branch, organization, all). See [SECURITY.md](SECURITY.md) §4.

## 18. Rate-Limit Classes

These are the defaults. They are configurable, and Redis counts them using a sliding window.

- Responses to limited routes carry `RateLimit-Limit`, `RateLimit-Remaining`, and `RateLimit-Reset`; a `429` adds `Retry-After`.
- Subjects (identifiers, addresses) are hashed before they become Redis keys.
- If Redis is unreachable, limited routes answer `503 service_unavailable` rather than run without a limit.
- Built so far: `auth_login`, `auth_refresh`, and `me_password` (P1-09); `auth_sensitive` and `auth_email_token` (P1-10); the MFA code limit, `auth_reauthenticate`, and `me_mfa` (P1-11). `read`, `write`, and `export` arrive with the middleware that applies them to every route.
- `RATE_LIMIT_NAMESPACE` prefixes the keys when deployments share one Redis (D-067).

| Class | Applies to | Default limit |
|---|---|---|
| `auth_login` | `POST /auth/login`, `/auth/mfa/verify` | 5/min per identifier, plus 20/min per IP; MFA codes also 5 per 5 minutes per user |
| `auth_reauthenticate` | `POST /auth/reauthenticate` | 10 per 15 minutes per user |
| `me_mfa` | `POST /me/mfa/totp`, `/me/mfa/totp/confirm` | 10 per 15 minutes per user |
| `auth_sensitive` | `POST /auth/password-reset/request`; `POST /me/email-verification` | 3/hour per identifier, plus 20/hour per IP; 3/hour per user |
| `auth_email_token` | `POST /auth/password-reset/confirm`, `POST /auth/email-verification/confirm` | 10 per 15 minutes per IP |
| `auth_refresh` | `POST /auth/refresh` | 30/min per session |
| `me_password` | `POST /me/password` | 5 per 15 minutes per user |
| `read` | `GET` | 600/min per user |
| `write` | `POST`, `PATCH`, `PUT`, `DELETE` | 120/min per user |
| `export` | Exports, report generation | 10/min per user |
| `ai` | AI assistant queries | 20/min per user |

## 19. Health Endpoints

| Endpoint | Auth | Checks |
|---|---|---|
| `GET /health/live` | None | The process is up. No dependencies are checked. |
| `GET /health/ready` | None | PostgreSQL, Redis, and object storage are reachable. Returns `200` or `503`. In production the body contains only `{"status": "ok"}` or `{"status": "unavailable"}`. |

Health endpoints are not under `/api/v1`, are excluded from rate limiting, and are not logged at info level. Outside production, the readiness body also lists each check (`"checks": {"database": "ok", …}`). Object storage is checked since P2-06.

---

## 20. Worked Examples

### Example 1 — List with Cursor Pagination

```http
GET /api/v1/projects?status=active&status=on_hold&sort=-planned_end_date&limit=2 HTTP/1.1
Authorization: Bearer eyJhbGciOi…
Accept-Language: en
X-Organization-ID: 0193b1d0-1111-7a00-8000-000000000001
X-Request-ID: 0193b1e2-7c4a-7d10-8a2b-3c4d5e6f7a80
X-Client-Version: 1.0.0
X-Client-Platform: ios
```

```http
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
Content-Language: en
X-Request-ID: 0193b1e2-7c4a-7d10-8a2b-3c4d5e6f7a80
Cache-Control: no-store
```

```json
{
  "items": [
    {
      "id": "0193b1f0-2222-7b00-8000-00000000a001",
      "project_number": "PRJ-2026-0042",
      "name_en": "Synthetic WTP SCADA Upgrade",
      "name_ar": "تحديث سكادا محطة معالجة (بيانات تجريبية)",
      "status": "active",
      "category": { "id": "0193b1f0-3333-7c00-8000-00000000c001", "name_en": "SCADA", "name_ar": "سكادا" },
      "customer": { "id": "0193b1f0-4444-7d00-8000-00000000d001", "name_en": "Synthetic Water Co.", "name_ar": "شركة مياه تجريبية" },
      "planned_end_date": "2027-03-31",
      "contract_value": { "amount": "4850000.00", "currency": "EGP" },
      "completion_percent": "42.50",
      "version": 7,
      "created_at": "2026-06-02T07:00:00Z",
      "updated_at": "2026-12-10T08:15:22Z"
    },
    {
      "id": "0193b1f0-2222-7b00-8000-00000000a002",
      "project_number": "PRJ-2026-0031",
      "name_en": "Synthetic Hospital BMS",
      "name_ar": "نظام إدارة مبنى مستشفى (بيانات تجريبية)",
      "status": "on_hold",
      "category": { "id": "0193b1f0-3333-7c00-8000-00000000c002", "name_en": "BMS", "name_ar": "إدارة المباني" },
      "customer": { "id": "0193b1f0-4444-7d00-8000-00000000d002", "name_en": "Synthetic Health Group", "name_ar": "مجموعة صحية تجريبية" },
      "planned_end_date": "2027-02-15",
      "contract_value": { "amount": "1200000.00", "currency": "USD" },
      "completion_percent": "18.00",
      "version": 3,
      "created_at": "2026-04-18T10:30:00Z",
      "updated_at": "2026-11-28T13:02:41Z"
    }
  ],
  "page": {
    "limit": 2,
    "next_cursor": "eyJrIjpbIjIwMjctMDItMTUiXSwiaWQiOiIwMTkzYjFmMC0yMjIyLTdiMDAtODAwMC0wMDAwMDAwMGEwMDIiLCJmIjoiOWMxZiJ9",
    "has_more": true
  }
}
```

### Example 2 — Validation Error

```http
POST /api/v1/employees HTTP/1.1
Authorization: Bearer eyJhbGciOi…
Accept-Language: en
X-Organization-ID: 0193b1d0-1111-7a00-8000-000000000001
Content-Type: application/json

{ "employee_code": "EMP-0107", "full_name_en": "Synthetic Engineer", "full_name_ar": "", "work_email": "not-an-email",
  "department_id": "0193b1f0-5555-7e00-8000-00000000e001", "employment_start_date": "2026-13-01" }
```

```http
HTTP/1.1 422 Unprocessable Content
Content-Type: application/json; charset=utf-8
X-Request-ID: 0193b1e3-0000-7000-8000-000000000042
```

```json
{
  "error": {
    "code": "validation_error",
    "message": "Some fields are invalid.",
    "details": [
      { "field": "full_name_ar", "code": "required", "message": "Arabic full name is required.", "params": {} },
      { "field": "work_email", "code": "invalid_format", "message": "Enter a valid email address.", "params": {} },
      { "field": "employment_start_date", "code": "invalid_format", "message": "Enter a valid date (YYYY-MM-DD).", "params": {} }
    ],
    "request_id": "0193b1e3-0000-7000-8000-000000000042"
  }
}
```

### Example 3 — State-Transition Action and a Version Conflict

```http
POST /api/v1/purchase-orders/0193b200-6666-7f00-8000-00000000f001/actions/submit HTTP/1.1
Authorization: Bearer eyJhbGciOi…
Accept-Language: en
X-Organization-ID: 0193b1d0-1111-7a00-8000-000000000001
Idempotency-Key: 0193b205-9a7e-7c3b-b1d2-77e0c0a1f001
Content-Type: application/json

{ "version": 3, "comment": "Prices confirmed with the supplier." }
```

```http
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
```

```json
{
  "id": "0193b200-6666-7f00-8000-00000000f001",
  "po_number": "PO-2026-0318",
  "status": "pending_approval",
  "supplier": { "id": "0193b1f0-7777-7a00-8000-00000000b001", "name_en": "Synthetic Controls Ltd.", "name_ar": "شركة تحكم تجريبية" },
  "total": { "amount": "286500.00", "currency": "EGP" },
  "approval": { "workflow_instance_id": "0193b205-aaaa-7b00-8000-000000000001", "current_step_name_en": "Procurement Manager", "current_step_name_ar": "مدير المشتريات" },
  "version": 4,
  "created_at": "2026-12-11T09:12:00Z",
  "updated_at": "2026-12-14T09:31:05Z"
}
```

If another user changed the purchase order first, the same request returns this instead:

```http
HTTP/1.1 409 Conflict
```

```json
{
  "error": {
    "code": "version_conflict",
    "message": "This record was changed by someone else. Reload it and try again.",
    "details": [ { "field": "version", "code": "out_of_range", "message": "Current version is 4.", "params": { "current_version": 4 } } ],
    "request_id": "0193b205-bbbb-7c00-8000-000000000002"
  }
}
```
