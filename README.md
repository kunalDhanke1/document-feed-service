# Synq AI — Document Feed Service (Section 1)

A tenant-scoped, revision-aware ingestion API built with FastAPI and PostgreSQL. It separates immutable event history, revision claims, and the current document projection.

## Run locally

Requirements: Docker Compose and Python 3.12+.

```bash
docker compose up --build -d db
export DATABASE_URL='postgresql://synq:local-only-change-me@localhost:5432/synq'
python scripts/migrate.py
python scripts/create_demo_credentials.py   # copy tokens to a password manager; output is secret
# In another terminal, run the API with DATABASE_URL set:
uvicorn app.main:app --reload
```

For a one-command container stack, after migrations and credentials are provisioned, run `docker compose up --build`. The compose file is for disposable local testing only; replace its database password for any shared environment.

## Deploy to Neon

1. Create a Neon project and database; copy its pooled or direct connection string.
2. Set `DATABASE_URL` as a deployment secret (include `sslmode=require`). Never put it in the image, repository, logs, or screenshots.
3. Build and deploy the container from this directory. Expose port 8000 and configure a health check against `/health`.
4. Run `python scripts/migrate.py` as a one-off release job against the same `DATABASE_URL`.
5. Run `python scripts/create_demo_credentials.py` once. It provisions two companies, one ingest identity and one reader identity per company, and prints one-time bearer tokens. Store them in a secret manager; do not paste them into source control.
6. Send the appropriate ingest token in `Authorization: Bearer <token>`.

## API

`POST /events` accepts one event per request. Company scope is resolved exclusively from the authenticated identity. Unknown JSON fields are rejected. A reader token receives `403`.

Example upsert:

```json
{
  "event_id": "evt-001",
  "document_id": "doc-17",
  "revision": 1,
  "operation": "upsert",
  "supplier": "Acme Components",
  "visibility": "operations",
  "excerpt": "Payment due within 30 days."
}
```

Example withdrawal:

```json
{
  "event_id": "evt-002",
  "document_id": "doc-17",
  "revision": 2,
  "operation": "withdraw"
}
```

Successful response statuses: `applied`, `stale`, `retry`, `duplicate_revision`. Validation errors are `422`; authentication errors are `401`; reader ingestion is `403`; conflicting event IDs or revision claims are `409`.

## Consistency model

- `events` stores accepted event IDs and canonical JSONB payloads. JSONB equality ignores object key order.
- `revision_claims` reserves each `(company, document, revision)` for exactly one business-field set, including claims for stale revisions.
- `documents` is the current projection. Withdrawals remain as `is_withdrawn=true` tombstones at their revision.
- A transaction-scoped PostgreSQL advisory lock serializes writes per tenant/document. Event insertion, revision claim, and projection update commit or roll back together.
- A repeated event ID with an identical payload returns `retry` without applying it again. Changed payload returns `409`.

## Answer API

`POST /answers` supports the question "What are the payment terms?" for an exact supplier match. Reader authentication determines company and visibility access. The response includes evidence citations when payment terms are found, and distinguishes insufficient evidence from conflicting evidence.
