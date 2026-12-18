# EMS ERP

Enterprise resource planning for **Engineering Management Systems (EMS)**: a React Native (Expo) mobile app for Android and iOS, backed by a FastAPI modular-monolith API on PostgreSQL. Arabic (RTL) and English (LTR).

- **Engineering rules:** [CLAUDE.md](CLAUDE.md) and [docs/DEVELOPMENT_RULES.md](docs/DEVELOPMENT_RULES.md)
- **Architecture:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- **Where the project stands:** [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md)
- **Testing:** [docs/TESTING.md](docs/TESTING.md)

## Repository Layout

| Folder | Contents |
|---|---|
| `backend/` | FastAPI API, Alembic migrations, backend tests |
| `mobile/` | Expo app (SDK 58, Expo Router, TypeScript strict) |
| `infrastructure/` | Docker support files, later Nginx and monitoring |
| `scripts/` | Repository tooling: the file-length check and the CI scripts |
| `contracts/` | The API's contracts with the app: the OpenAPI document and the bootstrap schema |
| `docs/` | Requirements, architecture, and decisions |

## Prerequisites

- Docker Desktop (running)
- [uv](https://docs.astral.sh/uv/) for Python. It installs the pinned Python version itself.
- Node.js 24
- Pango, with which the API lays out PDFs (D-127): `brew install pango` on a Mac, or `libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0` on Debian and Ubuntu. The API starts without it; making a PDF needs it.

## Local Setup

1. Create your environment file and replace every `change-me` value:

   ```sh
   cp .env.example .env
   ```

2. Start PostgreSQL, Redis, MinIO, and Mailpit:

   ```sh
   docker compose up -d
   docker compose ps        # every service should be "healthy"
   ```

3. Install the backend and apply the migrations:

   ```sh
   cd backend
   uv sync
   uv run alembic upgrade head
   ```

   Then create the private bucket for files (D-092). Set `STORAGE_ACCESS_KEY_ID` and
   `STORAGE_SECRET_ACCESS_KEY` in `.env` first; in development they are the MinIO root user's.

   ```sh
   uv run python -m app.cli create-bucket
   ```

4. Create the first super admin. Run it in a terminal to be asked for each value, or set the
   `EMS_ADMIN_*` and `EMS_ORGANIZATION_*` variables (see `.env.example`). The password is never
   passed as an argument. Then sign in and turn on MFA: until then the account is refused every
   permission.

   ```sh
   uv run python -m app.cli bootstrap-admin
   ```

   Optionally add the synthetic demo organization (`SYN-DEMO`, never in production):

   ```sh
   uv run python -m app.cli seed
   ```

   After every migration, run `uv run python -m app.cli sync-permissions`. Each command is safe to
   run again.

5. Run the API on <http://localhost:8000> (Swagger UI at `/api/v1/docs` outside production):

   ```sh
   uv run uvicorn app.main:create_app --factory --reload --no-access-log
   ```

   Domain events are dispatched by the worker, which beat starts every few seconds (D-087). Run
   both beside the API, each in its own terminal in `backend/`:

   ```sh
   uv run celery -A app.workers.celery_app worker --queues default
   uv run celery -A app.workers.celery_app beat --schedule /tmp/ems-erp-beat
   ```

   Set `DATA_ENCRYPTION_KEYS` in `.env` (see `.env.example`) to keep two-step sign-in working
   and national IDs and bank account numbers readable across API restarts. Without it, each API
   process seals them with a random key, and `seed` leaves the national IDs and accounts out.

6. Run the mobile app (Node.js 24). Press `i` to open the iOS simulator in Expo Go. There is no web version, so `w` does nothing:

   ```sh
   cd mobile
   npm ci
   npx expo start
   ```

   Expo Go can't encrypt the offline store, so the app keeps nothing there and works online
   only. Biometric unlock needs a development build too: `npx expo run:ios`
   (docs/TESTING.md §5).

   The app calls the API from step 5 at port 8000 of the machine that Expo serves it from. A phone on the same Wi-Fi works too when the API listens on the network (`--host 0.0.0.0`). To use an API elsewhere, set `EXPO_PUBLIC_API_URL` in `mobile/.env` (see `mobile/.env.example`).

## Checks

The same scripts run locally and in GitHub Actions:

```sh
scripts/ci/repository-checks.sh   # file-length check, its self-tests, secret scan
scripts/ci/backend-checks.sh      # ruff, mypy, migrations, pytest, dependency audit
scripts/ci/mobile-checks.sh       # eslint, prettier, tsc, API types, jest, dependency audit
```

Mailpit's inbox is at <http://localhost:8025>. Development data is always synthetic.
