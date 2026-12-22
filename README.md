# BaddyIQ Backend

Phase 1 establishes the service foundation for the BaddyIQ badminton analytics platform. It is a versioned FastAPI application structured as a modular monolith; feature domains will be added incrementally.

## Proposed architecture

```text
app/
  api/v1/              Versioned HTTP routes and router composition
  core/                Settings, logging, and cross-cutting API errors
  db/                  SQLAlchemy base, engine/session, and Alembic migrations
  models/              SQLAlchemy persistence models, organized by domain
  schemas/              Pydantic request/response contracts, organized by domain
  repositories/         Database queries and persistence operations
  services/             Business workflows and domain rules
  integrations/
    storage/            S3-compatible signed upload/download operations
    ai/                 Coach/LLM provider adapters
  workers/
    tasks/              Asynchronous processing jobs
    vision/             Replaceable computer-vision pipeline
tests/
```

Routes should validate HTTP inputs and delegate to services; services own business workflows; repositories own database access. Schemas define the public API independently of persistence models. Integrations and workers isolate external providers and long-running video processing. Phase 1 creates only the modules needed for the running service, database foundation, and tests; the rest will be introduced with their product phases.

## Phase 1 scope

- FastAPI application with OpenAPI at `/docs` and `/redoc`.
- Environment-based settings and a PostgreSQL SQLAlchemy connection.
- Alembic migration configuration and a clean baseline revision (no product tables yet).
- Liveness and database-readiness health endpoints.
- JSON structured request/application logs and consistent JSON error responses.
- Docker development setup for the API and PostgreSQL.
- Automated tests for health checks and error response contracts.

## Phase 2 scope

- Supabase Auth integration for registration, login, refresh, password recovery, email verification and logout.
- Provider-issued bearer JWT verification using a configured Supabase JWT secret or JWKS endpoint.
- PostgreSQL-backed user identity and profile records keyed by the provider subject UUID.
- Profile fields for name, age, country, image, playing hand, skill level, goals and onboarding status.
- Persisted app settings for theme, notifications, language and video preferences.
- Current-user profile and settings endpoints in `app/api/v1/endpoints/users.py`.
- No locally stored passwords or homemade credential verification.

## Phase 3 foundation

- Authenticated `GET /api/v1/venues/nearby` accepts `lat`, `lng`, `radius_km`, and `limit`; it returns active venues sorted by distance and their active court counts.
- Authenticated `GET /api/v1/venues/{venue_id}` returns an active venue and its active courts.
- `PUT /api/v1/devices/me`, `GET /api/v1/devices`, and `DELETE /api/v1/devices/{device_id}` manage the signed-in user's app installations. Register a profile with `/users/me` first.
- Venues and courts need to be provisioned separately. The Expo app uses these endpoints for signed-in venue and court selection; guest mode remains a demo. Court booking/availability, court-side camera or processing-device registration, and real recording are not implemented.
- PostgreSQL access to the new tables is restricted to the backend database role as with profile tables.

### Recording design direction

The current product design assumes BaddyIQ-managed equipment, with one overhead camera per court and typically three or four courts per venue. A player starts a session from the app, selects a nearby court, and identifies themselves in a camera preview or by presenting a QR code to the camera. The session can span multiple games and stops manually or after 10 minutes of court inactivity. Singles and doubles are in scope; scores are intended to be available after the session.

Multiple subscribers may join the same session and appear unmasked with their consent. The proposed edge-processing approach masks other players locally before upload while tracking their positions. Camera preview, identification, tracking, masking, automatic scoring, inactivity detection, and score delivery are not implemented or validated yet. Unmasked video must not be sent to the cloud, including for preview. Hardware capacity and the reliability of these vision features must be tested with actual court footage.

### Court session state

The backend exposes state-only APIs for signed-in users with an existing `/users/me` profile:

- `POST /api/v1/court-sessions/join` with `{"court_id": "<uuid>"}` creates or joins the court's open session. Repeating the request while joined returns the same participation.
- `GET /api/v1/court-sessions/participations/me` lists the caller's active participations. `GET /api/v1/court-sessions/participations/{participation_id}` returns one of the caller's participations.
- `POST /api/v1/court-sessions/participations/{participation_id}/leave` ends only that participation. A retry is safe, including after rejoining. The session closes when its last participant leaves; a subsequent join creates a new session.

Responses contain only the caller's participation and session/court identifiers, timestamps, and open/closed state; they do not disclose other participants. PostgreSQL serializes joins and leaves per court, and partial unique indexes enforce one open session per court and one active participation per user in that session. SQLite uses a write transaction for the same operations.

This is not recording or tracking: there is no camera connection, consent, identity or presence verification, subscription enforcement, inactivity timeout, or access to footage. Anyone with an authenticated account and profile can request to join an active court; do not use this state as authorization for camera operations. Session records restrict deletion of referenced users and courts until a retention/deletion policy is implemented. Migration `0005_sessions` must be applied before using these endpoints.

### Responsibilities

- `app/main.py`: application factory, middleware, and OpenAPI setup.
- `app/api/v1/router.py`: versioned endpoint composition.
- `app/api/v1/endpoints/health.py`: service liveness and database readiness.
- `app/core/config.py`: validated environment configuration.
- `app/core/logging.py`: JSON log formatting and request logging.
- `app/core/errors.py`: consistent HTTP, validation, and unexpected-error responses.
- `app/db/`: SQLAlchemy engine/session/base and Alembic migrations.
- `tests/`: API-level tests using an isolated SQLite database.

## Dependencies and infrastructure

Python 3.11+, FastAPI, Pydantic Settings, SQLAlchemy 2.x, psycopg 3, Alembic, Uvicorn, pytest, and HTTPX are declared in `requirements.txt`. PostgreSQL is the development and production database; Docker Compose provides a local PostgreSQL instance. The current phase does not require Redis, object storage, an LLM, or computer-vision packages. Those will be added when their implementation phases begin.

## Run locally

### With Docker Compose

```bash
cp .env.example .env
docker compose up --build -d
docker compose exec api alembic upgrade head
```

API: <http://localhost:8000><br>
OpenAPI UI: <http://localhost:8000/docs><br>
Liveness: <http://localhost:8000/api/v1/health/live>
Database readiness: <http://localhost:8000/api/v1/health/ready>

The database readiness endpoint returns HTTP 503 with the standard error shape when PostgreSQL cannot be reached. The liveness endpoint does not depend on the database.

### Without Docker

Create a PostgreSQL database, copy `.env.example` to `.env`, and set `BADDYIQ_DATABASE_URL` to its SQLAlchemy psycopg URL. Then run:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

For local checks that do not need PostgreSQL, the app defaults to a SQLite file at `./baddyiq.db`.

### Render test deployment

The root `render.yaml` defines a free Docker web service in Singapore that uses the existing Supabase database; it does not create a Render database. Connect this repository to Render as a Blueprint and deploy the `main` branch. Before the first deploy, provide the Blueprint's prompted values in Render's dashboard:

- `BADDYIQ_DATABASE_URL`: the backend database role's SQLAlchemy psycopg connection URL. Use a Supabase connection method reachable from Render.
- `BADDYIQ_SUPABASE_URL`: the Supabase project URL.
- `BADDYIQ_SUPABASE_ANON_KEY`: the project's anon/public API key used for Supabase Auth requests; do not use the service-role key.
- `BADDYIQ_SUPABASE_JWT_SECRET`: set only when the project signs access tokens with HS256; otherwise leave empty so the API verifies via Supabase JWKS.
- `BADDYIQ_SUPABASE_JWT_ISSUER`: the expected issuer for the project's access tokens (typically `https://<project-ref>.supabase.co/auth/v1`).

Keep all connection credentials in Render's environment settings; do not commit them. The service health check verifies both the API and database at `/api/v1/health/ready`. No migrations run automatically; the existing Supabase database must already be migrated before deploying.

This Free service is for testing only: Render spins it down after 15 minutes without traffic, and waking it can take about a minute. It has no persistent local filesystem, so application state must remain in Supabase. See [Render's Free service limitations](https://render.com/docs/free#free-web-services).

## Migrations

With Docker Compose, run `docker compose exec api alembic upgrade head`. Locally, run `alembic upgrade head`. Once product models are introduced, generate a migration with `alembic revision --autogenerate -m "describe change"` and review it before applying.

On PostgreSQL, the profile security migration enables row-level security on `users` and `user_settings` without client policies and revokes direct access from `PUBLIC` and any `anon` and `authenticated` roles. The backend must connect as the table owner or a role with `BYPASSRLS`; keep that database credential server-side. The migration cannot be downgraded on PostgreSQL without first replacing these protections. SQLite is unaffected.

## Tests

```bash
python -m pip install -r requirements.txt
pytest
```

The PostgreSQL concurrency test is opt-in. Create a disposable local database named `baddyiq_session_test`, apply the migrations to it, and set `BADDYIQ_TEST_DATABASE_URL` to its local PostgreSQL URL when running pytest. The test writes data; never point it at a non-disposable database.

## Phase 1 implementation plan

1. Establish package layout, settings, and API application composition.
2. Add database engine/session configuration and Alembic's baseline migration.
3. Implement independent liveness and database readiness checks.
4. Add JSON request logging and stable error envelopes.
5. Add local container configuration, documentation, and focused tests.
6. Validate the tests, migration command, and application OpenAPI setup.

## Decisions before product API contracts

- Authentication provider and token/session model, including who owns user identity.
- Stable public ID format and account/profile fields (including age handling and consent).
- Venue/court/device administration, device authentication, and ownership boundaries.
- Session lifecycle semantics, match participant representation, and result/scoring format.
- Analytics coordinate conventions and versioning beyond the current normalized 0–1 frontend values.
- Video retention, signed URL expiry, storage provider, and upload authorization.
- Processing status vocabulary, retry behavior, and polling cadence.
- Pagination and filtering conventions shared across list endpoints.

These are intentionally not guessed in Phase 1. The backend can integrate with the Expo app through versioned REST JSON contracts under `/api/v1`; its existing Axios service layer can call these endpoints without replacing the Zustand stores or screens. Contract work should map and refine the frontend's existing types before each feature phase. Long-running video work will use background jobs, while the app initially polls processing status.

## Product phases

1. Backend foundation (this implementation).
2. Authentication and user profiles.
3. Venues, courts, and camera/processing devices.
4. Recording sessions.
5. Masked video ingestion and asynchronous processing.
6. Matches and analytics.
7. Highlights and AI Coach.
8. Social features, leaderboards, and reports.

Deferred follow-ups are tracked in [docs/OPEN_ITEMS.md](docs/OPEN_ITEMS.md).

Unmasked footage must remain local to the court-side processing device and must not be uploaded to cloud storage.
