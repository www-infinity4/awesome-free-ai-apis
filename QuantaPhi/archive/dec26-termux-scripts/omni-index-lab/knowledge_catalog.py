import sqlite3
import hashlib
import json
import datetime

def connect():
    db = sqlite3.connect("logic.db")

    db.execute("""
    CREATE TABLE IF NOT EXISTS knowledge_catalog (
        finding_id TEXT PRIMARY KEY,
        source_url TEXT,
        source_type TEXT,
        extracted_concept TEXT,
        vector_keywords TEXT,
        summary_snippet TEXT,
        cataloged_by_bot TEXT,
        catalog_timestamp TEXT,
        verification_status TEXT
    )
    """)

    return db

def catalog(finding):

    concept = finding["extracted_concept"]
    summary = finding["summary_snippet"]
    source = finding["source_url"]

    digest = hashlib.sha256(
        json.dumps(
            [source,concept,summary],
            ensure_ascii=False
        ).encode()
    ).hexdigest()

    db = connect()

    with db:
        result = db.execute("""
            INSERT OR IGNORE INTO
            knowledge_catalog
            VALUES (?,?,?,?,?,?,?,?,?)
        """,(
            digest,
            source,
            finding["source_type"],
            concept,
            json.dumps(
                finding["vector_keywords"]
            ),
            summary,
            finding["cataloged_by_bot"],
            datetime.datetime.now(
                datetime.timezone.utc
            ).isoformat(),
            "unverified"
        ))

        added = result.rowcount

    db.close()

    return {
        "finding_id":digest,
        "new":bool(added)
    }

if __name__=="__main__":

    db = connect()

    rows = db.execute("""
        SELECT digest,subject,operation
        FROM jobs
    """).fetchall() if db.execute("""
        SELECT 1 FROM sqlite_master
        WHERE name='jobs'
    """).fetchone() else []

    print("CATALOG READY")

    print("FINDINGS:",db.execute("""
        SELECT COUNT(*)
        FROM knowledge_catalog
    """).fetchone()[0])

    print("INTEGRITY:",db.execute(
        "PRAGMA quick_check"
    ).fetchone()[0])

    db.close()
