# Dayloom backend

This directory contains the first backend foundation for Dayloom as a modular
FastAPI application. It is intentionally independent of the existing static
HTML/CSS frontend. The frontend has no API client or finalized contract today;
comments in `create.html`, `login.html`, `customize.html`, and `templates.html`
describe tentative future routes. Those assumptions are recorded here rather
than treated as implemented behavior.

## What works today

- FastAPI application factory and `/api/v1/` router.
- `GET /api/v1/health`, including an async PostgreSQL connectivity check when
  `DATABASE_URL` is configured. Without a database setting it reports
  `database: not_configured`; with a configured but unreachable database it
  returns HTTP 503.
- Async SQLAlchemy 2.0 models and request-scoped session dependency.
- Initial Alembic migration, Pydantic settings, consistent API error responses,
  CORS configuration, conservative upload metadata validation, and encrypted
  credential helper.
- Explicit storage and AI provider interfaces, an unconnected Google Drive
  adapter, and optional Celery configuration.
- Domain route modules are registered. Unimplemented operations return 501 and
  never pretend that a feature succeeded.

Google sign-in, Drive authorization or uploads, user sessions, media processing,
AI calls, story generation, designs, and background jobs are **not operational**.
No user authentication has been implemented, so the API must not be exposed as
a production user-data service yet.

## Architecture

The backend is a modular monolith. HTTP endpoints are intentionally thin;
services express use cases; repositories accept an explicit SQLAlchemy session;
integrations isolate Google Drive and future AI vendors. Journal and Studio
have separate domain models and route namespaces, with reusable media references.
Long-running work is prepared for Celery but is not started by the API.

```text
backend/
├── app/
│   ├── api/v1/endpoints/   # health and explicit deferred route contracts
│   ├── core/               # settings, security, logging, errors
│   ├── db/                 # declarative base and async sessions
│   ├── integrations/       # Google, storage, and AI provider boundaries
│   ├── models/             # SQLAlchemy entities
│   ├── repositories/       # session-based, owner-filtered queries
│   ├── schemas/            # Pydantic request/response contracts
│   ├── services/           # implemented use-case boundaries
│   ├── utils/              # upload and datetime helpers
│   └── workers/             # optional Celery app and task modules
├── alembic/                # migrations
├── tests/                  # isolated API/config/model tests
├── Dockerfile
├── docker-compose.yml      # PostgreSQL and API; Redis is not required
└── pyproject.toml
```

## Technology

Python 3.12, FastAPI, Pydantic v2 and pydantic-settings, SQLAlchemy 2.0 async,
PostgreSQL 16, psycopg 3, Alembic, Celery/Redis (optional), Pytest, Ruff, and
Docker Compose. Versions are pinned in `pyproject.toml`.

## Data model

- `users` own OAuth identities, Drive connections, media assets, collections,
  stories, designs, and generation jobs. User deletion cascades to owned data.
- `oauth_accounts` link an external sign-in identity with uniqueness on
  `(provider, provider_account_id)`. This is separate from Drive consent.
- `drive_connections` stores a ciphertext-capable binary column; the code does
  not persist OAuth credentials. Credential encryption uses Fernet helpers and
  requires a separately managed key before persistence is enabled.
- `media_assets` hold file references and processing state; original binaries
  are never put in PostgreSQL. `media_metadata` stores JSON metadata.
- `memory_collections` support day, week, month, and trip groupings. Items,
  ordered media links, optional questions, and user answers cascade with their
  parent records.
- `stories` optionally reference a collection and hold editable JSON content;
  revisions cascade from the story. If a collection is deleted, stories remain
  and their collection reference is cleared.
- `templates` are independent catalog records. User `designs` can reference a
  template; deleting a template clears the reference. Design revisions cascade.
- `generation_jobs` track future asynchronous work and JSON inputs/results.

UUIDs are used for record IDs; timestamps are timezone-aware. JSON columns use
JSONB on PostgreSQL. Check constraints restrict collection, processing, story,
design, and job lifecycle values. Repositories demonstrate owner-filtered
lookups; endpoint authorization must be added before data operations are exposed.

## API organization

All routes are under the configurable `/api/v1` prefix:

| Area | Current route | Current behavior |
|---|---|---|
| Health | `GET /health` | Operational, checks configured database |
| Auth | `GET /auth/google` | 501; OAuth flow deferred |
| Users | `GET /users/me` | 501; sessions deferred |
| Media | `POST /media/uploads` | 501; upload/storage deferred |
| Journal | `GET /memories/collections` | 501 |
| Stories | `GET /stories` | 501; no fake generation |
| Studio | `GET /studio/templates` | 501 |
| Jobs | `GET /jobs/{job_id}` | 501 |

Swagger UI is available at `/docs` when the API is running.

## Local setup (Ubuntu/Linux)

From this directory:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e '.[dev]'
cp .env.example .env
```

Edit `.env` for local development. Set `POSTGRES_DB`, `POSTGRES_USER`, and
`POSTGRES_PASSWORD` to local-only values before starting Compose. Set
`DATABASE_URL` to the matching localhost connection, for example
`postgresql+psycopg://<user>:<password>@localhost:55432/<database>` (replace the
placeholders; do not commit credentials). `DATABASE_URL` is optional for starting the
API; no real `.env` is committed. Do not put fabricated or production secrets in
the example file. `SECRET_KEY` is reserved for future session signing. The
Google sign-in credentials and Drive authorization are separate settings.
`DRIVE_CREDENTIALS_ENCRYPTION_KEY` must be generated and managed securely before
any Drive token persistence; it is deliberately blank by default.

Start local PostgreSQL with the included Compose service (credentials here are
for local development only):

```bash
docker compose up -d postgres
```

The Compose volume `dayloom-postgres` persists local database files. Then run:

```bash
alembic upgrade head
uvicorn app.main:app --reload
```

The API Compose service builds a container-network database URL from the three
PostgreSQL variables. To run without PostgreSQL, leave `DATABASE_URL` unset; the API and health endpoint
still start and report `not_configured`.

## Migrations

```bash
alembic upgrade head
alembic current
alembic downgrade -1
```

The initial migration creates the complete current model metadata. Future
schema changes should use reviewed, explicit Alembic revisions and should not
rewrite this initial migration after it has been applied in shared environments.

## Docker

Build and run PostgreSQL plus the API:

```bash
docker compose up --build
```

Apply schema migrations from the host virtual environment using the configured
localhost `DATABASE_URL` before using database-backed behavior. Redis is not in
the default Compose services and is not needed by the API.

## Tests and lint

The test suite uses no developer database and does not issue writes to
PostgreSQL:

```bash
pytest
ruff check .
ruff format --check .
```

## Planned integrations

### Google sign-in and Drive

First finalize session/callback behavior, CSRF state validation, account linking,
and cookie policy. Keep Google sign-in consent separate from Drive consent.
Request the narrowest Drive permissions needed only when the user enables the
storage feature. Encrypt tokens at rest with an independently managed key, keep
refresh tokens server-side, and never return them to browser clients. Add token
revocation, reconnect, deletion, and temporary file retention behavior before
enabling uploads. `GoogleDriveStorage` currently raises an explicit
`NotImplementedError` for every operation.

### AI and story processing

Select providers only after defining privacy, data handling, and cost rules.
Implement structured outputs behind `AIProvider`, validate them against schemas,
and retain user edits as authoritative. No model provider is selected and no
fake AI output exists in this foundation.

### Background jobs

Redis is optional. After implementing a real task, configure `REDIS_URL`, start
Redis separately, then launch a worker from this directory:

```bash
celery -A app.workers.celery_app.celery_app worker --loglevel=INFO
```

The media and story task modules intentionally define no jobs yet. The API does
not import or start Celery automatically; task functions should be added with
real storage/AI providers and retry/idempotency behavior in place.

## Frontend assumptions and deferred contracts

The present frontend is plain HTML/CSS with navigation between static pages.
There is no frontend framework, auth SDK, API client, or established response
contract. Existing comments imply possible future magic-link/Google login,
upload signing/completion, stories, template filtering, designs, captions, and
usage routes. These remain proposals; the backend currently exposes only a
health check and explicit 501 route namespaces. Contract details, upload flow,
authentication, and product usage/billing behavior need product decisions
before implementing those operations.
