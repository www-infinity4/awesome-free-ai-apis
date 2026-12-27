import sqlite3
import hashlib
import pathlib
import json
import re
import time

import atomic_memory as a

INDEX = "unified_index.db"

STOP = set("""
what where when why how the is are
a an of does do can me about tell
show and in to for from with
""".split())

def tokens(text):
    return set(
        re.findall(r"\w+",text.lower())
    )-STOP

def connect():

    db = sqlite3.connect(INDEX)

    db.executescript("""
        CREATE TABLE IF NOT EXISTS indexed_memory(
            number INTEGER PRIMARY KEY,
            digest TEXT NOT NULL,
            source TEXT NOT NULL,
            status TEXT NOT NULL,
            content TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS terms(
            term TEXT NOT NULL,
            number INTEGER NOT NULL,
            PRIMARY KEY(term,number)
        );

        CREATE INDEX IF NOT EXISTS term_number
        ON terms(number);
    """)

    return db

def build():

    path = pathlib.Path(a.DATABASE).resolve()

    src = sqlite3.connect(
        path.as_uri()+"?mode=ro",
        uri=True
    )

    dst = connect()

    added = 0
    skipped = 0
    seen = set()

    try:
        with dst:

            for n,content,digest in src.execute(
                "SELECT number,content,digest FROM memory"
            ):

                if hashlib.sha256(content).hexdigest()!=digest:
                    raise ValueError("Corrupted memory")

                seen.add(n)

                old = dst.execute(
                    "SELECT digest FROM indexed_memory "
                    "WHERE number=?",(n,)
                ).fetchone()

                if old and old[0]==digest:
                    skipped += 1
                    continue

                packet = json.loads(content)
                text = packet["content"]

                dst.execute(
                    "DELETE FROM terms WHERE number=?",
                    (n,)
                )

                dst.execute("""
                    INSERT OR REPLACE INTO indexed_memory
                    VALUES(?,?,?,?,?)
                """,(
                    n,digest,packet["source"],
                    packet["status"],text
                ))

                dst.executemany(
                    "INSERT INTO terms VALUES(?,?)",
                    [(t,n) for t in tokens(text)]
                )

                added += 1

            existing = {
                row[0] for row in dst.execute(
                    "SELECT number FROM indexed_memory"
                )
            }

            for n in existing-seen:
                dst.execute(
                    "DELETE FROM terms WHERE number=?",(n,)
                )
                dst.execute(
                    "DELETE FROM indexed_memory "
                    "WHERE number=?",(n,)
                )

        return {
            "indexed":len(seen),
            "new_or_updated":added,
            "unchanged":skipped,
            "terms":dst.execute(
                "SELECT COUNT(*) FROM terms"
            ).fetchone()[0],
            "integrity":dst.execute(
                "PRAGMA quick_check"
            ).fetchone()[0]
        }

    finally:
        src.close()
        dst.close()

def search(question,limit=5):

    words = sorted(tokens(question))

    if not words:
        return []

    db = connect()

    try:
        marks = ",".join("?" for _ in words)

        rows = db.execute(f"""
            SELECT m.number,m.source,m.status,
                   m.content,COUNT(*) AS matches
            FROM terms t
            JOIN indexed_memory m
            ON t.number=m.number
            WHERE t.term IN ({marks})
            GROUP BY m.number
            ORDER BY matches DESC,m.number
            LIMIT ?
        """,(*words,limit)).fetchall()

        return [
            {
                "number":n,
                "source":source,
                "status":status,
                "content":content,
                "score":matches/len(words)
            }
            for n,source,status,content,matches in rows
        ]

    finally:
        db.close()

if __name__=="__main__":

    start = time.perf_counter()

    print("INDEX:",build())

    print("BUILD SECONDS:",round(
        time.perf_counter()-start,4
    ))
