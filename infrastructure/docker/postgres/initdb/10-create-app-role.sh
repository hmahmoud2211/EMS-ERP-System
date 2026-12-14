#!/bin/sh
# Creates the application database role (D-045). Idempotent.
#
# The owner role (POSTGRES_USER) owns the schema and runs migrations. The application role
# can log in but cannot create databases, roles, or schema objects. Table privileges are
# granted by the first Alembic migration through ALTER DEFAULT PRIVILEGES.
#
# Runs automatically from /docker-entrypoint-initdb.d when the PostgreSQL volume is empty.
# CI runs it directly, with PGHOST and PGPASSWORD pointing at the service container.
set -eu

: "${POSTGRES_USER:?POSTGRES_USER is required}"
: "${POSTGRES_DB:?POSTGRES_DB is required}"
: "${POSTGRES_APP_USER:?POSTGRES_APP_USER is required}"
: "${POSTGRES_APP_PASSWORD:?POSTGRES_APP_PASSWORD is required}"

psql -v ON_ERROR_STOP=1 --quiet \
  --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  --set=app_user="$POSTGRES_APP_USER" \
  --set=app_password="$POSTGRES_APP_PASSWORD" <<'SQL'
SELECT format(
  'CREATE ROLE %I LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD %L',
  :'app_user', :'app_password'
)
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = :'app_user')
\gexec
SQL
