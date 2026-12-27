import sqlite3
import hashlib
import time
import re
import json
import sys
from collections import Counter
from pathlib import Path

db = sqlite3.connect("omni_lab.db")
db.execute("PRAGMA journal_mode=WAL")
db.execute("PRAGMA busy_timeout=5000")

db.executescript("""
CREATE TABLE IF NOT EXISTS documents (
    digest TEXT PRIMARY KEY,
    content TEXT NOT NULL,
    created REAL
);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY,
    digest TEXT UNIQUE,
    subject TEXT,
    operation TEXT,
    parent TEXT,
    depth INTEGER,
    status TEXT,
    created REAL
);

CREATE TABLE IF NOT EXISTS results (
    job_id INTEGER PRIMARY KEY,
    content TEXT,
    created REAL
);

CREATE TABLE IF NOT EXISTS relationships (
    source TEXT,
    relation TEXT,
    target TEXT,
    PRIMARY KEY(source,relation,target)
);

CREATE TABLE IF NOT EXISTS checkpoints (
    created REAL,
    completed INTEGER,
    pending INTEGER
);
""")

STOP = set("""
the a an is are was were be been
of to in for on with and or that
this these those it its as by from
can could should would must will
your you our we they their
""".split())

def digest(text):
    return hashlib.sha256(
        text.encode()
    ).hexdigest()

def enqueue(subject,operation,parent="",depth=0):

    if depth>2:
        return

    key = digest(
        subject.lower()+"|"+operation
    )

    db.execute("""
        INSERT OR IGNORE INTO jobs
        (digest,subject,operation,parent,
         depth,status,created)
        VALUES (?,?,?,?,?,?,?)
    """,(
        key,subject,operation,parent,
        depth,"pending",time.time()
    ))

def topics(text):

    words = re.findall(
        r"[a-z][a-z0-9_-]{2,}",
        text.lower()
    )

    return Counter(
        w for w in words if w not in STOP
    ).most_common(12)

def ingest(text):

    key = digest(text)

    with db:
        result = db.execute("""
            INSERT OR IGNORE INTO documents
            VALUES (?,?,?)
        """,(key,text,time.time()))

        if not result.rowcount:
            return False

        for subject,count in topics(text):

            db.execute("""
                INSERT OR IGNORE INTO relationships
                VALUES (?,?,?)
            """,(key,"mentions",subject))

            enqueue(
                subject,"investigate",key
            )

    return True

def investigate(subject):

    observations = []
    related = Counter()

    pattern = re.compile(
        r"\b"+re.escape(subject)+r"\b",
        re.I
    )

    for key,text in db.execute("""
        SELECT digest,content
        FROM documents
    """):

        sentences = re.split(
            r"\n+|(?<=[.!?])\s+",text
        )

        for sentence in sentences:

            if not pattern.search(sentence):
                continue

            observations.append({
                "source":key,
                "excerpt":sentence[:500]
            })

            for word,count in topics(sentence):
                if word!=subject:
                    related[word]+=count

    return {
        "subject":subject,
        "observations":observations[:20],
        "related":related.most_common(8),
        "matches":len(observations),
        "status":"unverified observations"
    }

def process(limit=100,seconds=30):

    start = time.monotonic()
    completed = 0

    while completed<limit:

        if time.monotonic()-start>=seconds:
            break

        job = db.execute("""
            SELECT id,digest,subject,depth
            FROM jobs
            WHERE status='pending'
            ORDER BY depth,id
            LIMIT 1
        """).fetchone()

        if not job:
            break

        jid,key,subject,depth = job

        result = investigate(subject)

        with db:

            db.execute("""
                INSERT OR REPLACE INTO results
                VALUES (?,?,?)
            """,(
                jid,json.dumps(result),
                time.time()
            ))

            for related,count in result["related"]:

                db.execute("""
                    INSERT OR IGNORE
                    INTO relationships
                    VALUES (?,?,?)
                """,(
                    subject,"co_occurs",related
                ))

                if count>=2:
                    enqueue(
                        related,"investigate",
                        key,depth+1
                    )

            db.execute("""
                UPDATE jobs SET status='complete'
                WHERE id=?
            """,(jid,))

        completed+=1

    pending = db.execute("""
        SELECT COUNT(*) FROM jobs
        WHERE status='pending'
    """).fetchone()[0]

    with db:
        db.execute("""
            INSERT INTO checkpoints
            VALUES (?,?,?)
        """,(time.time(),completed,pending))

    print("COMPLETED THIS SESSION:",completed)
    print("PENDING:",pending)
    print("SECONDS:",
          round(time.monotonic()-start,3))

def status():

    for table in (
        "documents","jobs","results",
        "relationships","checkpoints"
    ):
        print(table.upper(),
              db.execute(
                  "SELECT COUNT(*) FROM "+table
              ).fetchone()[0])

    print("INTEGRITY:",
          db.execute("PRAGMA quick_check")
          .fetchone()[0])

# Import existing document memory

source = Path("logic.db")

if source.exists():

    old = sqlite3.connect(
        "file:logic.db?mode=ro",uri=True
    )

    exists = old.execute("""
        SELECT 1 FROM sqlite_master
        WHERE name='learning_documents'
    """).fetchone()

    if exists:
        for text, in old.execute("""
            SELECT content
            FROM learning_documents
        """):
            ingest(text)

    old.close()

# Import explicitly supplied research files

for filename in sys.argv[1:]:

    path = Path(filename)

    if path.is_file() and not path.is_symlink():
        if path.stat().st_size<=2000000:
            ingest(path.read_text(
                encoding="utf-8"
            ))

process()
status()
db.close()
