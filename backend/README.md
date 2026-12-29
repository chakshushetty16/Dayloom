# Dayloom backend

This directory contains Dayloom's modular FastAPI backend. The existing React
frontend in `../Front_end` currently uses static examples for My Journal and
does not yet have an API client; the stable Phase 3 API is documented here for
the next frontend integration pass.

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
- My Journal collections, memories, ordered media associations, contextual
  questions and answers, filtering, and chronological timeline APIs are
  implemented with per-user ownership checks.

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
- `memory_collections` support day, week, month, and trip groupings.
  `memory_items` belong to a user and optionally a collection. Deleting a
  collection leaves its memories standalone. Ordered `memory_item_media` links
  reference existing media rows only; detaching or deleting a memory never
  deletes its original Drive file. `memory_questions` and `memory_answers`
  cascade with their memory/question.
- `stories` optionally reference a collection and hold editable JSON content;
  revisions cascade from the story. If a collection is deleted, stories remain
  and their collection reference is cleared.
- `templates` are independent catalog records. User `designs` can reference a
  template; deleting a template clears the reference. Design revisions cascade.
- `generation_jobs` track future asynchronous work and JSON inputs/results.

UUIDs are used for record IDs; timestamps are timezone-aware. JSON columns use
JSONB on PostgreSQL. Check constraints restrict collection, question, media,
processing, story, design, and job values. All journal routes obtain the owner
from the authenticated session; caller-supplied user IDs are not accepted.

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
| Journal collections | `POST/GET /memories/collections`, `GET/PATCH/DELETE /memories/collections/{id}` | Create, list, filter, edit, and delete; collection deletion preserves memories as standalone items |
| Journal memories | `POST/GET /memories/items`, `GET/PATCH/DELETE /memories/items/{id}` | CRUD, search, date, collection, collection type, and media type filters |
| Journal media | `POST/GET /memories/items/{id}/media`, `PATCH /memories/items/{id}/media/reorder`, `DELETE /memories/items/{id}/media/{media_id}` | Attach, order, and detach owned uploads without duplicating or deleting Drive files |
| Journal questions | `POST/GET /memories/items/{id}/questions`, `PATCH/DELETE /memories/questions/{id}` | Custom typed prompts with order, required flag, and multiple-choice options |
| Journal answers | `PUT /memories/questions/{id}/answer`, `GET /memories/items/{id}/answers` | Create/update the current user's answer and list prompts with answers |
| Journal timeline | `GET /memories/timeline` | Oldest-to-newest memory page with collection, media metadata, and secure preview paths |
| Stories | `GET /stories/ai/status`, `GET /stories/context`, `POST /stories/draft`, `POST /stories/generate` | Provider status, context preview, manual drafts, and grounded story generation |
| Stories | `GET/PATCH/DELETE /stories`, `GET /stories/{id}`, `/revisions`, `/restore`, `/regenerate`, `/improve-section` | Full CRUD, immutable revision history, restoration, regeneration, and single-section improvement |
| Studio | `GET /studio/templates` | 501 |
| Jobs | `GET /jobs/{job_id}`, `GET /stories/jobs/{job_id}` | Owner-scoped generation job status |

Swagger UI is available at `/docs` when the API is running.

## Phase 3 — My Journal API

Phase 3 extends the original collection and media-link tables with standalone
memory fields, explicit ownership, optional collection covers, memory-level
questions, answer data, and ordering constraints. The new migration is
`0003_journal_memory_management`; it backfills existing memory rows from their
collection owner/date and keeps all Phase 2 media rows and binaries intact.

Memory dates are user-selected and remain separate from media `captured_at`.
Collections use a required start date: day collections cover one date, weeks
start Monday and cover seven days, months cover the calendar month, and trips
may span a user-selected range. Memory times must be ordered. Collection
deletion clears a memory's collection link; it does not delete the memory,
media, or Drive file. Deleting a memory removes its media links, questions, and
answers, while retaining media assets and their Drive files.

Mutating requests use the existing cookie session and double-submit CSRF
protection: send the `dayloom_access` and `dayloom_csrf` cookies, and copy the
CSRF cookie into `X-CSRF-Token`. Every query is scoped to the signed-in user.
Media responses include a relative `/api/v1/media/{id}/preview` URL; they never
include a public or permanent Google Drive URL. Timeline order is ascending by
`memory_date`, then creation time and UUID, so clients can group pages by date.

Example collection and memory payloads:

```json
{
  "title": "A week together",
  "collection_type": "week",
  "description": "Small moments from the week",
  "start_date": "2026-12-07"
}
```

```json
{
  "title": "Coffee after the museum",
  "collection_id": "<collection-uuid>",
  "description": "A rainy afternoon downtown",
  "notes": "We stayed until closing.",
  "memory_date": "2026-12-08",
  "started_at": "2026-12-08T14:00:00Z",
  "ended_at": "2026-12-08T16:00:00Z",
  "location_name": "Central museum",
  "metadata": {"weather_note": "rainy"}
}
```

Example calls (replace the cookie placeholders and IDs locally):

```bash
curl -X POST http://localhost:8000/api/v1/memories/collections \\
  -b 'dayloom_access=<access>; dayloom_csrf=<csrf>' \\
  -H 'X-CSRF-Token: <csrf>' -H 'Content-Type: application/json' \\
  -d '{"title":"A week together","collection_type":"week","start_date":"2026-12-07"}'

curl -X POST http://localhost:8000/api/v1/memories/items \\
  -b 'dayloom_access=<access>; dayloom_csrf=<csrf>' \\
  -H 'X-CSRF-Token: <csrf>' -H 'Content-Type: application/json' \\
  -d '{"title":"Coffee after the museum","memory_date":"2026-12-08","notes":"We stayed until closing."}'

curl -X POST http://localhost:8000/api/v1/memories/items/<memory-id>/media \\
  -b 'dayloom_access=<access>; dayloom_csrf=<csrf>' \\
  -H 'X-CSRF-Token: <csrf>' -H 'Content-Type: application/json' \\
  -d '{"media_ids":["<existing-media-id>"]}'

curl 'http://localhost:8000/api/v1/memories/timeline?date_from=2026-12-01&date_to=2026-12-31&page=1&page_size=25' \\
  -b 'dayloom_access=<access>'
```

Create prompts at `POST /api/v1/memories/items/{memory_id}/questions` with
`question_text`, `question_type` (`text`, `long_text`, `date`, `location`, or
`multiple_choice`), `display_order`, `is_required`, and `options` for
multiple-choice prompts. Submit or update an answer with
`PUT /api/v1/memories/questions/{question_id}/answer` and
`{"answer_text":"The best part was seeing everyone."}`. Date answers must use
`YYYY-MM-DD`; multiple-choice answers must match a declared option.

The current `Front_end/src/pages/VaultPage.jsx`, `CreatePage.jsx`, and
`EditorPage.jsx` are visual mockups and contain no journal API calls. This phase
leaves their existing appearance intact and documents the backend contract;
connecting those screens is a separate frontend task.

### Migration and test commands

From `backend/`, with the local `.env` configured and PostgreSQL running:

```bash
docker compose up -d postgres
source .venv/bin/activate
alembic upgrade head
pytest -q
ruff check app tests alembic/versions
```

The Phase 3 tests use the same isolated test-database fixture as the existing
suite and do not require live Google credentials.

### PostgreSQL inspection queries

Run `docker compose exec postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'`
from `backend/`, then use the following queries. To inspect a particular
memory or upload, replace the UUID filter value.

```sql
-- 1. Existing media assets
SELECT id, user_id, original_filename, mime_type, category, file_size,
       captured_at, processing_status, created_at
FROM media_assets
ORDER BY created_at DESC;

-- 2. Media metadata (including image dimensions when extractable)
SELECT m.id, m.original_filename, m.captured_at, md.metadata
FROM media_assets AS m
LEFT JOIN media_metadata AS md ON md.media_id = m.id
WHERE m.id = '<media-uuid>';

-- 3. Memory collections
SELECT id, user_id, title, collection_type, start_date, end_date, cover_media_id
FROM memory_collections
ORDER BY start_date DESC NULLS LAST, created_at DESC;

-- 4. Memory items
SELECT id, user_id, collection_id, title, memory_date, started_at, ended_at,
       location_name, notes, metadata
FROM memory_items
ORDER BY memory_date, created_at;

-- 5. Memory-to-media relationships
SELECT link.memory_item_id, link.media_id, link.position, media.original_filename,
       media.captured_at
FROM memory_item_media AS link
JOIN media_assets AS media ON media.id = link.media_id
ORDER BY link.memory_item_id, link.position;

-- 6. Questions and answers
SELECT item.id AS memory_id, question.id AS question_id, question.question,
       question.question_type, question.display_order, answer.answer, answer.answer_data
FROM memory_questions AS question
LEFT JOIN memory_items AS item ON item.id = question.memory_item_id
LEFT JOIN memory_answers AS answer ON answer.question_id = question.id
ORDER BY item.memory_date, question.display_order;
```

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

## Phase 4 — Memory Intelligence & Story Generation

Phase 4 adds a provider-independent, truthfulness-grounded story generation system
for My Journal while keeping all Phase 1–3 data and APIs intact. No paid provider,
external API key, or running Redis instance is required to start the API.

### Migration

`0004_phase_4_story_generation` extends the existing tables (no duplicate tables):

- `stories`: adds `memory_item_id`, `story_type`, `plain_text`, `tone`,
  `narration_style`, `length`, `language`, `provider`, `model`, and
  `generation_metadata`, plus check constraints and `(user_id, created_at)` index.
- `story_revisions`: adds `plain_text`, `change_type`, `provider`, `model`, and a
  unique `(story_id, version)` constraint.
- `generation_jobs`: adds `provider`, `model`, `idempotency_key` (unique per user),
  `started_at`, and `completed_at`.

### AI provider architecture

- `app/integrations/ai/base.py`: `AIProvider` protocol (`generate_text`,
  `generate_structured_output`, `health_check`) and sanitized error hierarchy.
- `app/integrations/ai/providers/`:
  - `local_provider.py` — **Ollama** (recommended local/self-hosted default).
  - `openai_provider.py` — OpenAI-compatible Chat Completions API.
  - `gemini_provider.py` — Google Gemini REST API.
- `app/integrations/ai/registry.py`: resolves the configured provider with no
  silent fallback to another provider and enforces explicit consent before sending
  personal memories to external providers.
- `app/integrations/ai/prompts/memory_story.py`: truthfulness rules preventing
  invented events, dialogue, names, locations, or fake visual inspection.

### Local Ollama setup

```bash
# Install Ollama from https://ollama.com, then pull a local model you choose:
ollama pull <your-model>
```

Set in `backend/.env`:

```env
AI_PROVIDER=ollama
AI_MODEL=<your-model>
AI_BASE_URL=http://localhost:11434
AI_API_KEY=
AI_EXTERNAL_CONSENT_REQUIRED=true
STORY_JOB_EXECUTION_MODE=inline
```

Supported `STORY_JOB_EXECUTION_MODE` values:

- `inline` (default): runs generation inside the request and marks the job
  `completed` only after the provider returns valid structured JSON.
- `celery`: dispatches `dayloom.stories.generate_story` to Celery/Redis and
  returns immediately with `job_status: "queued"`.
- `manual`: persists the queued job and story without running a worker.

### Story API examples

```bash
# Check configured provider status (no secrets exposed)
curl http://localhost:8000/api/v1/stories/ai/status -b 'dayloom_access=<access>'

# Preview exact context that will be sent to the AI
curl 'http://localhost:8000/api/v1/stories/context?memory_item_id=<memory-uuid>' \
  -b 'dayloom_access=<access>'

# Generate a personal memory story
curl -X POST http://localhost:8000/api/v1/stories/generate \
  -b 'dayloom_access=<access>; dayloom_csrf=<csrf>' \
  -H 'X-CSRF-Token: <csrf>' -H 'Content-Type: application/json' \
  -d '{
    "memory_item_id": "<memory-uuid>",
    "story_type": "personal_memory",
    "tone": "natural",
    "narration_style": "first_person",
    "length": "medium",
    "language": "en",
    "external_processing_consent": false
  }'
```

### Privacy & integrity

- All story, revision, context, and job endpoints require authentication and are
  strictly scoped to the owner.
- Raw media binaries, Google Drive file IDs, and tokens are never included in AI
  context.
- Full memory context and generated story text are never written to application
  logs.
- Manual drafts (`POST /api/v1/stories/draft`) and editing (`PATCH /api/v1/stories/{id}`)
  work without any AI provider configured.
- Regeneration requires `confirm_overwrite: true` when existing content is present.

### Running Phase 4 migrations and tests

```bash
cd backend
source .venv/bin/activate
alembic upgrade head
pytest -q tests/test_phase4_stories.py
pytest -q
ruff check app tests alembic/versions
```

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
