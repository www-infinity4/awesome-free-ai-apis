import sqlite3
import hashlib
import time
import re
import threading
from pathlib import Path

ROOT = Path.home()/"omni-index-lab"
CORPUS = ROOT/"corpus"
CORPUS.mkdir(exist_ok=True)

DB = ROOT/"relevance.db"

STOP = set("""
what is are was were the a an of to
in on for and or it this that how why
when where who can could would should
does do did be been with about me you
your my please tell show explain
""".split())

def connect():
    db = sqlite3.connect(DB,timeout=30)
    db.execute("PRAGMA busy_timeout=30000")
    return db

db = connect()
db.execute("PRAGMA journal_mode=WAL")

db.executescript("""
CREATE TABLE IF NOT EXISTS files (
    path TEXT PRIMARY KEY,
    digest TEXT,
    bytes INTEGER
);

CREATE VIRTUAL TABLE IF NOT EXISTS passages
USING fts5(path UNINDEXED, content);
""")
db.close()

def scan():
    db = connect()
    cycle = 0

    while True:
        cycle += 1
        changed = 0

        for path in sorted(CORPUS.iterdir()):
            if not path.is_file():
                continue

            if path.suffix.lower() not in (
                ".txt",".md",".json",".csv",".rst"
            ):
                continue

            try:
                if path.stat().st_size > 2000000:
                    continue

                raw = path.read_bytes()
                digest = hashlib.sha256(raw).hexdigest()

                old = db.execute(
                    "SELECT digest FROM files WHERE path=?",
                    (path.name,)
                ).fetchone()

                if old and old[0]==digest:
                    continue

                text = raw.decode(errors="replace")

                paragraphs = [
                    p.strip()
                    for p in re.split(r"\n\s*\n",text)
                    if len(p.strip())>=20
                ]

                with db:
                    db.execute(
                        "DELETE FROM passages WHERE path=?",
                        (path.name,)
                    )

                    db.executemany(
                        "INSERT INTO passages VALUES (?,?)",
                        [(path.name,p) for p in paragraphs]
                    )

                    db.execute("""
                        INSERT OR REPLACE INTO files
                        VALUES (?,?,?)
                    """,(path.name,digest,len(raw)))

                changed += 1

                print(
                    f"\nINDEXED {path.name[:40]} "
                    f"BYTES={len(raw)} "
                    f"PASSAGES={len(paragraphs)}",
                    flush=True
                )

            except Exception as e:
                print("FILE ERROR:",e,flush=True)

        files = db.execute(
            "SELECT COUNT(*) FROM files"
        ).fetchone()[0]

        passages = db.execute(
            "SELECT COUNT(*) FROM passages"
        ).fetchone()[0]

        pending = 0

        try:
            source = sqlite3.connect(
                (ROOT/"laboratory.db").as_uri()+"?mode=ro",
                uri=True,timeout=2
            )

            for digest, in db.execute(
                "SELECT digest FROM files"
            ):
                found = source.execute(
                    "SELECT 1 FROM documents WHERE hash=?",
                    (digest,)
                ).fetchone()

                if not found:
                    pending += 1

            source.close()

        except sqlite3.Error:
            pending = "UNKNOWN"

        print(
            f"\nCYCLE={cycle} FILES={files} "
            f"PASSAGES={passages} CHANGED={changed} "
            f"LEVEL1_PENDING={pending}",
            flush=True
        )

        time.sleep(5)

def search(question):
    terms = list(dict.fromkeys(
        w for w in re.findall(
            r"\w+",question.lower()
        )
        if w not in STOP
    ))

    print("SUBJECT TERMS:",terms)

    if not terms:
        print("No identifiable subject.")
        return

    expression = " AND ".join(
        '"'+w+'"' for w in terms
    )

    db = connect()

    rows = db.execute("""
        SELECT path,content,bm25(passages)
        FROM passages
        WHERE passages MATCH ?
        ORDER BY bm25(passages)
        LIMIT 3
    """,(expression,)).fetchall()

    db.close()

    if not rows:
        print("KNOWLEDGE GAP: No matching evidence.")
        return

    for i,(path,content,score) in enumerate(rows,1):
        print(f"\nMATCH {i} SOURCE={path[:32]}")
        print(content[:1000])

print("=== OMNI RELEVANCE ENGINE ===")

threading.Thread(
    target=scan,daemon=True
).start()

while True:
    try:
        question = input("\nOMNI SEARCH > ").strip()

        if question=="/exit":
            break

        if question:
            search(question)

    except (KeyboardInterrupt,EOFError):
        break
