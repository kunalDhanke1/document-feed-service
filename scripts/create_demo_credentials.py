
"""Create the six demo identities required by the Synq exercise.

Run after migrations. Tokens are printed once.
Never commit tokens or share terminal screenshots containing them.
"""

import os
import secrets
import hashlib
import psycopg


identities = [
    ("Alder", "alder_feed", "ingest"),
    ("Alder", "alder_operations", "reader"),
    ("Alder", "alder_finance", "reader"),
    ("Birch", "birch_feed", "ingest"),
    ("Birch", "birch_operations", "reader"),
    ("Birch", "birch_finance", "reader"),
]


with psycopg.connect(os.environ["DATABASE_URL"]) as conn:

    # Revoke previously generated credentials, including exposed tokens.
    conn.execute("UPDATE feed_identities SET active = false")

    for company_name, label, role in identities:

        # Find or create the company.
        company_id = conn.execute(
            """
            INSERT INTO companies (name)
            VALUES (%s)
            ON CONFLICT (name)
            DO UPDATE SET name = EXCLUDED.name
            RETURNING id
            """,
            (company_name,)
        ).fetchone()[0]

        # Generate a fresh, unpredictable credential.
        token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(token.encode()).hexdigest()

        # Store only the token hash in PostgreSQL.
        conn.execute(
            """
            INSERT INTO feed_identities
                (company_id, label, role, token_hash)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (company_id, label)
            DO UPDATE SET
                token_hash = EXCLUDED.token_hash,
                role = EXCLUDED.role,
                active = true
            """,
            (company_id, label, role, token_hash)
        )

        print(f"{label} ({role}) token: {token}")

print("Successfully created six demo identities.")
