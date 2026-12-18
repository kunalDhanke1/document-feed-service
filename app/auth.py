import hashlib
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from .db import connection

bearer = HTTPBearer(auto_error=False)

def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def authenticated_identity(creds: HTTPAuthorizationCredentials | None = Depends(bearer)):
    if creds is None or creds.scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Bearer token required", headers={"WWW-Authenticate": "Bearer"})
    with connection() as conn:
        row = conn.execute(
            """SELECT fi.id AS identity_id, fi.label, fi.role, c.id AS company_id, c.name AS company_name
               FROM feed_identities fi JOIN companies c ON c.id=fi.company_id
               WHERE fi.token_hash=%s AND fi.active=true""",
            (token_hash(creds.credentials),),
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return row

def ingest_identity(identity=Depends(authenticated_identity)):
    if identity["role"] != "ingest":
        raise HTTPException(status_code=403, detail="Reader credentials cannot ingest events")
    return identity


def reader_identity(identity=Depends(authenticated_identity)):
    if identity["role"] != "reader":
        raise HTTPException(status_code=403, detail="Feed credentials cannot access answers")
    return identity
