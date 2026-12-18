@'

# Operations Guide

## Architecture

The service uses FastAPI, Psycopg 3, PostgreSQL on Neon, and a connection pool.

Database tables:

- companies: tenant records
- feed_identities: hashed authentication tokens and roles
- events: accepted event history
- revision_claims: unique business claims per revision
- documents: latest document projection
- schema_migrations: applied migration history

## Running locally

1. Activate the Python virtual environment.
2. Set DATABASE_URL securely.
3. Run: python scripts/migrate.py
4. Start: uvicorn app.main:app --reload
5. Check: http://127.0.0.1:8000/health

## Authentication

Use Authorization: Bearer <token>.
Feed identities can ingest events.
Reader identities can query answers.
Never share or log bearer tokens.

## Event processing

POST /events accepts one event per request.
Company scope comes from the authenticated identity.
Identical retries are idempotent.
Conflicting event IDs or revision claims return 409.
Older revisions are stale.
Withdrawals remain as tombstones.

## Answer verification

POST /answers supports the payment-terms question.
Verify supplier matching, company isolation, reader visibility, latest revision selection, and evidence citations.
A withdrawn or inaccessible latest revision must not expose an older revision.

## Database connections

The application uses a Psycopg connection pool.
A direct Neon connection is appropriate for migrations and administration.
A pooled Neon connection is suitable for application traffic.
Use SSL and keep DATABASE_URL in environment secrets.

## Troubleshooting

- 401: Check the bearer token.
- 403: Check identity role and company permissions.
- 409: Inspect conflicting event or revision claims.
- 422: Check request validation.
- 500: Inspect application logs and database connectivity.
- SSL disconnect: Verify network connectivity and reconnect through the pool.

## Migrations

Run python scripts/migrate.py against the intended database.
The script skips recorded migration versions.
Use a disposable database or Neon branch for rehearsal.
Do not run multiple migration processes simultaneously.

## Deployment status

Dockerfile and docker-compose.yml are present.
Docker was unavailable, so container build and deployment were not verified.
Neon connectivity and local FastAPI health checks were verified.

## Known verification gaps

Seven schema tests passed.
Full integration coverage, concurrent ingestion testing, and disposable-database migration rehearsal remain unverified.
'@ | Set-Content .\OPERATIONS.md -Encoding utf8
