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

6. Run the mobile app (Node.js 24). Press `i` to open the iOS simulator in Expo Go:

   ```sh
   cd mobile
   npm ci
   npx expo start
   ```

   The app calls the API from step 5 at `http://localhost:8000/api/v1`. To use another address, set `EXPO_PUBLIC_API_URL` in `mobile/.env` (see `mobile/.env.example`).

## Checks

The same scripts run locally and in GitHub Actions:

```sh
scripts/ci/repository-checks.sh   # file-length check, its self-tests, secret scan
scripts/ci/backend-checks.sh      # ruff, mypy, migrations, pytest, dependency audit
scripts/ci/mobile-checks.sh       # eslint, prettier, tsc, API types, jest, dependency audit
```

Mailpit's inbox is at <http://localhost:8025>. Development data is always synthetic.
