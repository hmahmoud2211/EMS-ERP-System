#!/usr/bin/env bash
# Backend checks (Rule §25, D-047): lint, format, types, migrations, tests, dependency audit.
# GitHub Actions runs this same script. Needs uv, plus PostgreSQL, Redis, Mailpit, and MinIO:
# `docker compose up -d` locally, containers in CI.
set -euo pipefail
cd "$(dirname "$0")/../../backend"

echo "==> Install the locked dependencies"
uv sync --locked

echo "==> Ruff lint"
uv run ruff check .

echo "==> Ruff format"
uv run ruff format --check .

echo "==> Mypy (strict)"
uv run mypy app tests migrations

echo "==> Migrations: a single head"
heads=$(uv run alembic heads | grep -c '(head)' || true)
if [ "$heads" -gt 1 ]; then
  echo "Expected one Alembic head, found $heads. Merge the branches with: alembic merge heads" >&2
  exit 1
fi

echo "==> Migrations: upgrade to head, then check that the models match"
uv run alembic upgrade head
uv run alembic check

echo "==> Tests (PostgreSQL)"
uv run pytest

echo "==> Dependency audit (pip-audit, every locked package with its hashes)"
requirements="$(mktemp)"
trap 'rm -f "$requirements"' EXIT
uv export --locked --format requirements-txt --no-emit-project --output-file "$requirements" >/dev/null
# CVE-2026-137940 (Pillow ImageMath, no fixed release yet) is unreachable here: D-133. Drop the
# exception when Pillow ships a fix.
uv run pip-audit --strict --disable-pip --require-hashes --requirement "$requirements" \
  --ignore-vuln CVE-2026-137940
