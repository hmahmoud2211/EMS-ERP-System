#!/usr/bin/env bash
# Mobile checks (Rule §25, D-047, D-076): the same commands run locally and in GitHub Actions.
# Needs Node.js 24.
set -euo pipefail
cd "$(dirname "$0")/../../mobile"

echo "==> Install the locked dependencies"
npm ci --no-audit --no-fund

echo "==> ESLint"
npm run lint

echo "==> Prettier"
npm run format:check

echo "==> TypeScript (strict)"
npm run typecheck

# The API types are generated from contracts/openapi.json, which a backend test keeps current.
echo "==> API types match the contract"
npm run api:types:check

echo "==> Jest"
npm test -- --ci

# Expo's own build tooling carries moderate advisories with no fix in this SDK (D-076):
# the gate is high and critical findings in the app's runtime dependencies.
echo "==> Dependency audit (runtime dependencies, high and critical)"
npm audit --omit=dev --audit-level=high
