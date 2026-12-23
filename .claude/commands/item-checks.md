---
description: The light checks at the end of an item, at low priority, one job at a time
---

Run the end-of-item checks of `.claude/rules/working-agreement.md` ("Keep the owner's computer light"), one at a time, and keep each result for the report.

1. **What changed:** `git diff --stat main...HEAD`, to know which modules, app features, and dependencies the branch touched.
2. **Backend, if it changed:** `cd backend && uv run ruff check . && uv run ruff format --check . && uv run mypy app tests migrations`, then `uv run alembic heads` (one head) and `uv run alembic check`. After an API change: `UPDATE_CONTRACTS=1 uv run pytest tests/core/test_openapi_contract.py`, then `cd mobile && npm run api:types`.
3. **Backend tests:** `taskpolicy -c utility uv run pytest <the touched modules> tests/core tests/shared tests/db -q -p no:cacheprovider > ~/.cache/ems-erp-gate/item-tests.log 2>&1`, in the background. Add the tests that light runs miss (the working agreement lists them). If it hangs after its summary line, stop that pytest by its process id.
4. **App, if it changed:** `cd mobile && npm run lint && npm run format:check && npm run typecheck && npm run api:types:check`, then `taskpolicy -c utility npx jest --ci --maxWorkers=2 <the touched features and shared folders>`.
5. **Always:** `node scripts/check-file-lengths.mjs`.
6. **If a dependency changed:** the backend's pip-audit step of `scripts/ci/backend-checks.sh`, or `cd mobile && node ../scripts/ci/npm-audit-gate.mjs`.
7. A failure is fixed and rerun, never skipped. Report what ran with its numbers, and which full runs were skipped.
