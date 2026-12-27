import sqlite3
import hashlib
import re
import time

def connect():
    db = sqlite3.connect("associative.db")
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""
    CREATE TABLE IF NOT EXISTS memories(
        id TEXT PRIMARY KEY,
        content TEXT NOT NULL,
        created REAL
    );

    CREATE TABLE IF NOT EXISTS associations(
        term TEXT,
        memory_id TEXT,
        PRIMARY KEY(term,memory_id)
    );

    CREATE INDEX IF NOT EXISTS association_lookup
    ON associations(term);
    """)
    return db

STOP = set("""
the a an is are was were to of in for
and or it this that with how what does
""".split())

def tokens(text):
    return set(re.findall(
        r"\w+",text.lower()
    )) - STOP

def remember(text):
    digest = hashlib.sha256(
        text.encode()
    ).hexdigest()

    with connect() as db:
        db.execute(
            "INSERT OR IGNORE INTO memories VALUES(?,?,?)",
            (digest,text,time.time())
        )

        db.executemany(
            "INSERT OR IGNORE INTO associations VALUES(?,?)",
            [(word,digest) for word in tokens(text)]
        )

    return digest

def recall(cue,limit=5):
    words = tokens(cue)

    if not words:
        return []

    placeholders = ",".join("?" for _ in words)

    with connect() as db:
        rows = db.execute(f"""
            SELECT m.id,m.content,COUNT(*) AS matches
            FROM associations a
            JOIN memories m ON m.id=a.memory_id
            WHERE a.term IN ({placeholders})
            GROUP BY m.id,m.content
            ORDER BY matches DESC,m.id
            LIMIT ?
        """,(*sorted(words),limit)).fetchall()

    results = []

    for digest,content,matches in rows:
        results.append({
            "id":digest,
            "memory":content,
            "coverage":matches/len(words),
            "matches":matches,
            "integrity":hashlib.sha256(
                content.encode()
            ).hexdigest()==digest
        })

    return results

if __name__=="__main__":
    with connect() as db:
        print("ASSOCIATIVE MEMORY READY")
        print("MEMORIES:",db.execute(
            "SELECT COUNT(*) FROM memories"
        ).fetchone()[0])
        print("INTEGRITY:",db.execute(
            "PRAGMA quick_check"
        ).fetchone()[0])
