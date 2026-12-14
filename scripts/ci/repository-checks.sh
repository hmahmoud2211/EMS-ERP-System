#!/usr/bin/env bash
# Repository-wide checks (Rule §25, D-047): file lengths and secret scanning.
# GitHub Actions runs this same script. Needs Node.js 24 and Docker.
set -euo pipefail
cd "$(dirname "$0")/../.."

GITLEAKS_IMAGE="ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f"

echo "==> File-length check: self-tests"
node --test 'scripts/**/*.test.mjs'

echo "==> File-length check"
node scripts/check-file-lengths.mjs

echo "==> Secret scan of the committed history (gitleaks)"
# The repository is mounted read-only; safe.directory lets git read a checkout owned by another user.
docker run --rm \
  -v "$PWD:/repo:ro" \
  -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/repo \
  "$GITLEAKS_IMAGE" git /repo --redact --no-banner
