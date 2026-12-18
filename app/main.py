import re

from fastapi import FastAPI, Depends, HTTPException
from psycopg.types.json import Jsonb

from .auth import ingest_identity, reader_identity
from .db import connection
from .schemas import Event, AnswerRequest

app = FastAPI(title="Synq Procurement Document Feed", version="1.0.0")

@app.get("/health")
def health():
    with connection() as conn:
        conn.execute("SELECT 1")
    return {"status": "ok"}

@app.post("/events")
def ingest_event(event: Event, identity=Depends(ingest_identity)):
    company_id = identity["company_id"]
    payload = event.model_dump(exclude_none=True)
    business = {k: payload[k] for k in ("operation", "supplier", "visibility", "excerpt") if k in payload}

    try:
        with connection() as conn:
            with conn.transaction():
                # Serialize all events for this tenant/document. Hash collisions only reduce concurrency;
                # they do not weaken correctness. Transaction-scoped lock releases on commit/rollback.
                # Lock event ID first to serialize tenant-wide event-ID reuse across documents.
                conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"event:{company_id}:{event.event_id}",))
                # Then serialize revisions for this document. All requests take locks in this order.
                conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))", (f"document:{company_id}:{event.document_id}",))

                prior = conn.execute(
                    "SELECT payload, status FROM events WHERE company_id=%s AND event_id=%s",
                    (company_id, event.event_id),
                ).fetchone()
                if prior:
                    if prior["payload"] != payload:
                        raise HTTPException(status_code=409, detail="event_id already exists with different contents")
                    return {"status": "retry", "event_id": event.event_id}

                claim = conn.execute(
                    """SELECT operation, supplier, visibility, excerpt FROM revision_claims
                       WHERE company_id=%s AND document_id=%s AND revision=%s""",
                    (company_id, event.document_id, event.revision),
                ).fetchone()
                if claim:
                    claimed = {k: claim[k] for k in business.keys()}
                    if claimed != business:
                        raise HTTPException(status_code=409, detail="revision already claimed with different business fields")
                    conn.execute(
                        """INSERT INTO events(company_id,event_id,document_id,revision,operation,supplier,visibility,excerpt,payload,status)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,'duplicate_revision')""",
                        (company_id,event.event_id,event.document_id,event.revision,event.operation,event.supplier,event.visibility,event.excerpt,Jsonb(payload)),
                    )
                    return {"status": "duplicate_revision", "event_id": event.event_id}

                conn.execute(
                    """INSERT INTO revision_claims(company_id,document_id,revision,operation,supplier,visibility,excerpt)
                       VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                    (company_id,event.document_id,event.revision,event.operation,event.supplier,event.visibility,event.excerpt),
                )

                current = conn.execute(
                    "SELECT revision FROM documents WHERE company_id=%s AND document_id=%s FOR UPDATE",
                    (company_id,event.document_id),
                ).fetchone()
                status = "stale" if current and event.revision < current["revision"] else "applied"
                conn.execute(
                    """INSERT INTO events(company_id,event_id,document_id,revision,operation,supplier,visibility,excerpt,payload,status)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (company_id,event.event_id,event.document_id,event.revision,event.operation,event.supplier,event.visibility,event.excerpt,Jsonb(payload),status),
                )
                if status == "applied":
                    conn.execute(
                        """INSERT INTO documents(company_id,document_id,revision,operation,supplier,visibility,excerpt,is_withdrawn,source_event_id)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
                           ON CONFLICT(company_id,document_id) DO UPDATE SET
                             revision=EXCLUDED.revision, operation=EXCLUDED.operation,
                             supplier=EXCLUDED.supplier, visibility=EXCLUDED.visibility,
                             excerpt=EXCLUDED.excerpt, is_withdrawn=EXCLUDED.is_withdrawn,
                             source_event_id=EXCLUDED.source_event_id
                           WHERE EXCLUDED.revision > documents.revision""",
                        (company_id,event.document_id,event.revision,event.operation,event.supplier,event.visibility,event.excerpt,event.operation == "withdraw",event.event_id),
                    )
                return {"status": status, "event_id": event.event_id}
    except HTTPException:
        raise


@app.post("/answers")
def answer_question(
    request: AnswerRequest,
    identity=Depends(reader_identity)
):
    company_id = identity["company_id"]
    role = identity["label"]
    
    # Fetch the latest document records for this company.
    with connection() as conn:
        documents = conn.execute(
            """
            SELECT document_id, revision, operation,
                   supplier, visibility, excerpt, is_withdrawn
            FROM documents
            WHERE company_id = %s
              AND lower(btrim(supplier)) = lower(btrim(%s))
            ORDER BY document_id
            """,
            (company_id, request.supplier)
        ).fetchall()

    citations = []

    for document in documents:

        # A withdrawal must never provide evidence.
        if document["is_withdrawn"]:
            continue

        # Operations readers cannot see Finance documents.
        if role.endswith("_operations") and document["visibility"] != "operations":
            continue

        excerpt = document["excerpt"] or ""

        # Only an exact matching line supplies payment terms.
        for line in excerpt.splitlines():
            match = re.fullmatch(
                r"Payment terms: net ([1-9][0-9]*) days\.",
                line
            )

            if match:
                citations.append({
                    "document_id": document["document_id"],
                    "revision": document["revision"],
                    "line": line,
                    "net_days": int(match.group(1))
                })

    # No accessible supporting evidence.
    if not citations:
        return {
            "status": "insufficient_evidence",
            "citations": []
        }

    # Determine whether all visible documents agree.
    values = {item["net_days"] for item in citations}

    if len(values) > 1:
        return {
            "status": "conflicting_evidence",
            "citations": [
                {
                    "document_id": item["document_id"],
                    "revision": item["revision"],
                    "line": item["line"]
                }
                for item in citations
            ]
        }

    return {
        "status": "answered",
        "net_days": values.pop(),
        "citations": [
            {
                "document_id": item["document_id"],
                "revision": item["revision"],
                "line": item["line"]
            }
            for item in citations
        ]
    }
