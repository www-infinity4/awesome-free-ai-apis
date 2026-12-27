import sqlite3
import hashlib
import uuid
import time

DATABASE = "elemental_memory.db"

def connect():
    db = sqlite3.connect(DATABASE,timeout=10)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS bubbles(
        id TEXT PRIMARY KEY,
        sector TEXT NOT NULL,
        state TEXT NOT NULL CHECK(
            state IN ('NITROGEN','FLUORINE','RED_NEON')
        ),
        content TEXT NOT NULL,
        digest TEXT,
        created REAL NOT NULL
    );

    CREATE INDEX IF NOT EXISTS master_red_neon
    ON bubbles(sector,state,digest);

    CREATE TRIGGER IF NOT EXISTS immutable_update
    BEFORE UPDATE ON bubbles
    WHEN OLD.state='RED_NEON'
    BEGIN
        SELECT RAISE(ABORT,'Immutable memory');
    END;

    CREATE TRIGGER IF NOT EXISTS immutable_delete
    BEFORE DELETE ON bubbles
    WHEN OLD.state='RED_NEON'
    BEGIN
        SELECT RAISE(ABORT,'Immutable memory');
    END;
    """)
    return db

def digest(content):
    return hashlib.sha256(
        content.encode("utf-8")
    ).hexdigest()

def nitrogen(sector):
    if not isinstance(sector,str) or not sector.strip():
        raise ValueError("Invalid sector")

    ident = uuid.uuid4().hex
    db = connect()

    try:
        with db:
            db.execute(
                "INSERT INTO bubbles VALUES(?,?,?,?,?,?)",
                (ident,sector,"NITROGEN","",None,time.time())
            )
    finally:
        db.close()

    return ident

def fluorine(ident,content):
    if not isinstance(content,str) or not content.strip():
        raise ValueError("Invalid content")

    if len(content.encode())>1000000:
        raise ValueError("Packet too large")

    db = connect()

    try:
        with db:
            result = db.execute("""
                UPDATE bubbles
                SET state='FLUORINE',content=?
                WHERE id=? AND state IN
                ('NITROGEN','FLUORINE')
            """,(content,ident))

            if result.rowcount!=1:
                raise ValueError("Invalid write state")
    finally:
        db.close()

def red_neon(ident):
    db = connect()

    try:
        with db:
            db.execute("BEGIN IMMEDIATE")

            row = db.execute("""
                SELECT content FROM bubbles
                WHERE id=? AND state='FLUORINE'
            """,(ident,)).fetchone()

            if not row or not row[0].strip():
                raise ValueError("Validation failed")

            checksum = digest(row[0])

            db.execute("""
                UPDATE bubbles
                SET state='RED_NEON',digest=?
                WHERE id=?
            """,(checksum,ident))

            return checksum
    finally:
        db.close()

def master_red_neon(sector):
    db = sqlite3.connect(
        f"file:{DATABASE}?mode=ro",uri=True
    )

    try:
        return db.execute("""
            SELECT id,digest FROM bubbles
            WHERE sector=? AND state='RED_NEON'
        """,(sector,)).fetchall()
    finally:
        db.close()

def master_hydrogen():
    db = sqlite3.connect(
        f"file:{DATABASE}?mode=ro",uri=True
    )

    try:
        rows = db.execute("""
            SELECT content,digest FROM bubbles
            WHERE state='RED_NEON'
        """).fetchall()

        valid = sum(
            digest(content)==checksum
            for content,checksum in rows
        )

        return {
            "committed":len(rows),
            "verified":valid,
            "invalid":len(rows)-valid,
            "integrity":db.execute(
                "PRAGMA quick_check"
            ).fetchone()[0]
        }
    finally:
        db.close()

if __name__=="__main__":
    connect().close()
    print("ELEMENTAL MEMORY READY")
    print(master_hydrogen())
