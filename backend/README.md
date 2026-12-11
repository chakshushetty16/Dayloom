# Dayloom backend

This directory contains the backend foundation for Dayloom as a modular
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
- Alembic migrations, Pydantic settings, consistent API errors, CORS, and
  structured logging.
- Google sign-in with OAuth state, nonce, PKCE, verified ID tokens, short lived
  access tokens, rotating opaque refresh tokens, server side session revocation,
  and HttpOnly cookies.
- Separate Google Drive consent using `drive.file`, encrypted token storage,
  automatic credential refresh, token revocation on disconnect, and an
  owner-scoped Drive v3 adapter.
- Authenticated photo, video, and audio upload, signature and MIME validation,
  configurable size limits, safe filenames, SHA-256, EXIF/audio metadata,
  retryable/idempotent upload records, and authenticated preview streaming.
- Explicit storage and AI provider interfaces and optional Celery configuration.
- Domain route modules are registered. Unimplemented operations return 501 and
  never pretend that a feature succeeded.

AI calls, story generation, designs, and background jobs are still deferred.
The media processing retry route returns 503 until a processing dispatcher is
configured; uploads and previews do not claim that AI processing occurred.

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
- `drive_connections` stores encrypted Google credentials and folder IDs as
  JSON. Drive authorization is distinct from sign-in and requires its own
  encryption key.
- `auth_sessions` store only hashed refresh tokens. `oauth_states` hold expiring,
  one-time state records and encrypted PKCE verifiers.
- `media_assets` hold owner-scoped Drive references, category, SHA-256,
  idempotency key, and processing state; original binaries never enter
  PostgreSQL. `media_metadata` stores extracted JSON metadata.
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
| Auth | `GET /auth/google`, `GET /auth/google/callback` | Google sign-in and cookie session |
| Auth | `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me` | Refresh rotation, revoke, current user |
| Drive | `GET /integrations/google/drive/status`, `/connect`, `/callback`, `POST /disconnect` | Separate Drive grant |
| Media | `POST /media/upload`, `GET /media`, `GET /media/{id}`, `GET /media/{id}/preview`, `DELETE /media/{id}` | Owner checked upload/list/preview/delete |
| Media | `POST /media/{id}/retry` | 503 until processing dispatcher is configured |
| Journal | `GET /memories/collections` | 501 |
| Stories | `GET /stories` | 501; no fake generation |
| Studio | `GET /studio/templates` | 501 |
| Jobs | `GET /jobs/{job_id}` | 501 |

Swagger UI is available at `/docs` when the API is running.

## Google Cloud setup

1. Create or select a Google Cloud project and enable the **Google Drive API**.
2. Configure the OAuth consent screen. Choose the appropriate internal or
   external audience, add the app name and support email, and add test users
   while the app is in testing. Request `openid`, `email`, `profile`, and
   `https://www.googleapis.com/auth/drive.file`; Google may require additional
   consent-screen review before public use.
3. Create an OAuth client with application type **Web application**. Add the
   backend callback URI to Authorized redirect URIs. Add the frontend origin to
   Authorized JavaScript origins if the deployed Google configuration requires
   it. The local callback defaults are
   `http://localhost:8000/api/v1/auth/google/callback` and
   `http://localhost:8000/api/v1/integrations/google/drive/callback`.
4. Put the client ID and secret in the backend `.env`, then set both callback
   URIs there to the exact values registered with Google. Sign-in and Drive use
   separate callbacks and separate consent flows.
5. Generate two independent secrets locally, for example:

   ```bash
   openssl rand -hex 32
   python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
   ```

   Use the first value for `SECRET_KEY` and the Fernet value for
   `GOOGLE_TOKEN_ENCRYPTION_KEY`. Do not reuse one key for both purposes.

The API starts without Google credentials. `/auth/google` and Drive connection
routes return a clear 503 until their relevant settings are configured.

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
API; no real `.env` is committed. Do not put production secrets in the example
file. Set `SECRET_KEY` to a random value of at least 32 characters. Configure
`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, and `GOOGLE_REDIRECT_URI` from a
Google OAuth web client. Add the exact redirect URI to that client.
`GOOGLE_DRIVE_REDIRECT_URI` is a second callback for optional Drive consent.
Generate an independent Fernet key for `GOOGLE_TOKEN_ENCRYPTION_KEY`; the old
`DRIVE_CREDENTIALS_ENCRYPTION_KEY` remains a compatibility fallback. Keep both
keys out of source control and back them up securely because losing the active
key makes stored Drive grants unreadable. Set `FRONTEND_URL` and `BACKEND_URL`
to the deployed origins. HTTPS is required in production for secure cookies.

Google sign-in requests the `openid`, `email`, and `profile` identity scopes.
Drive access is requested only after the signed-in user chooses Connect Drive;
the default `drive.file` permission limits access to files created by or opened
with Dayloom. The adapter creates a `Dayloom/Original Media/{Photos,Videos,
Voice Notes}` folder tree and stores those IDs per user. Users must complete
Google's OAuth consent screen configuration and publish/verify scopes as
required by their deployment.

Start local PostgreSQL with the included Compose service (credentials here are
for local development only):

```bash
docker compose up -d postgres
```

The Compose volume `dayloom-postgres` persists local database files. Then run:

```bash
alembic upgrade head
uvicorn app.main:app --reload --no-access-log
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

The initial migration remains unchanged. Phase 2 changes are in
`0002_phase_2_auth_drive_media.py`; it adds session/state tables and media/Drive
fields, and backfills category using each existing media row's MIME type.
Future schema changes should use reviewed, explicit revisions and should not
rewrite an applied migration.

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

## Security and operations

Google state is one time and expiring; identity claims require a verified ID
token, matching audience and nonce. Sign-in never asks for Drive access, and
accounts are matched by Google's stable subject rather than email-only linking.
Access and refresh tokens are written only to HttpOnly cookies and omitted from
redirect URLs. Cookie-authenticated mutations require the readable `dayloom_csrf`
double-submit token in `X-CSRF-Token`. The login redirect checks the OAuth state
cookie. Production cookies are Secure and SameSite Lax.

`GET /media/{id}/preview` streams from Drive through the authenticated API and
does not return a public Drive URL. Uploaded file content is validated by
signature as well as extension and declared type. HEIC is accepted, but EXIF
extraction depends on Pillow's installed codec support. Upload idempotency keys
are unique per user; failed records can reconcile a Drive upload on retry.
Google Drive API rate limiting and OAuth failures are returned as sanitized
errors. Auth rate limiting currently uses in-memory process-local counters, so
multi-worker deployments should use a shared limiter before scaling out.

Drive disconnect revokes the Google refresh token and removes Dayloom's stored
grant; it does not delete user files from Google Drive. Deleting an individual
media asset removes the corresponding remote file first. No background cleanup
or retention job is enabled.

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

## Authentication and media examples

Start sign-in by navigating the browser to `GET /api/v1/auth/google`. Google
returns to the configured backend callback; after verification, Dayloom sets
access, refresh, and CSRF cookies and redirects to `FRONTEND_URL`. No token is
included in the redirect URL. The frontend should make API calls with browser
credentials enabled. Use `GET /api/v1/auth/me` to retrieve the signed-in
profile. Cookie-authenticated POST and DELETE requests must copy the
`dayloom_csrf` cookie value into the `X-CSRF-Token` header.

After sign-in, initiate the separate Drive grant by navigating to
`GET /api/v1/integrations/google/drive/connect`. The callback redirects to the
frontend with `?drive=connected`; a failure redirects with a generic
`drive_error` code. `GET /api/v1/integrations/google/drive/status` reports the
connection state. Disconnect with `POST /api/v1/integrations/google/drive/disconnect`;
the request requires the CSRF header and does not delete Drive files.

Example multipart upload (replace the cookie and CSRF placeholders with values
from the signed-in browser session):

```bash
curl -X POST http://localhost:8000/api/v1/media/upload \
  -b 'dayloom_access=<access-cookie>; dayloom_csrf=<csrf-cookie>' \
  -H 'X-CSRF-Token: <dayloom_csrf-cookie>' \
  -H 'Idempotency-Key: 8fdbed31-photo-0001' \
  -F 'file=@./memory.jpg;type=image/jpeg'
```

Example response:

```json
{
  "media_id": "5e057a29-c93b-44a3-9b5a-1460a81650d2",
  "filename": "memory.jpg",
  "mime_type": "image/jpeg",
  "file_size": 183204,
  "category": "photo",
  "captured_at": null,
  "processing_status": "uploaded",
  "created_at": "2026-01-02T03:04:05Z"
}
```

List only the current user's media with `GET /api/v1/media?page=1&page_size=25`;
optional filters are `category`, `processing_status`, `captured_from`, and
`captured_to`. Use `GET /api/v1/media/{media_id}/preview` for an authenticated
stream. `DELETE /api/v1/media/{media_id}` removes the Drive file before its
database record. `POST /api/v1/media/{media_id}/retry` validates the retry
state, then returns 503 until a real processing dispatcher is configured.
Open `/docs` for the full OpenAPI contract.

## Troubleshooting

- **Google returns `redirect_uri_mismatch`:** make the callback URI in the
  Google Web OAuth client exactly match `GOOGLE_REDIRECT_URI` or
  `GOOGLE_DRIVE_REDIRECT_URI`, including scheme, port, path, and trailing slash.
- **Auth or Drive returns 503:** verify the relevant client ID/secret, callback
  URI, `SECRET_KEY`, and (for Drive) `GOOGLE_TOKEN_ENCRYPTION_KEY`. Restart the
  API after changing `.env`.
- **Drive says reconnect required:** the user may have revoked the grant or the
  stored refresh token may no longer work. Connect Drive again. If the
  encryption key was rotated or lost, the old ciphertext cannot be recovered;
  reconnect after setting the correct key.
- **Upload returns 409:** connect Drive or reconnect the current Google grant.
  A pending idempotent upload can be retried with the same file and
  `Idempotency-Key`.
- **Upload returns 413 or 415:** check `MAX_UPLOAD_SIZE_MB`,
  `ALLOWED_MEDIA_TYPES`, filename extension, and whether file bytes match the
  declared media type.
- **Browser request fails before reaching the API:** add the exact frontend
  origin to `CORS_ORIGINS`, send credentials, and include `X-CSRF-Token` on
  cookie-authenticated mutations. The current cookie policy expects frontend
  and backend to be same-site; deployments on unrelated sites should use a
  same-site reverse proxy or explicitly revise the cookie design.
- **Database-backed route returns 503:** start the Compose PostgreSQL service,
  check that `.env` `DATABASE_URL` matches the database credentials, and run
  `alembic upgrade head`.

## Frontend assumptions and deferred contracts

The present frontend is plain HTML/CSS with navigation between static pages.
There is no frontend framework, auth SDK, API client, or established response
contract. Existing comments imply possible future magic-link/Google login,
upload signing/completion, stories, template filtering, designs, captions, and
usage routes. Google sign-in, Drive connection, and media upload are implemented
as described above; the unrelated story, template, design, caption, and billing
operations remain deferred. The frontend will need to use credentialed requests
to the configured API origin and send `X-CSRF-Token` from the `dayloom_csrf`
cookie on cookie-authenticated mutations. Product usage and billing behavior
still need product decisions before those operations are implemented.
