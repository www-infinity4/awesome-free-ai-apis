import sqlite3
import json
import time
import re
import hashlib
import fcntl
import sys
from bubbles_search import search

db = sqlite3.connect("continual_research.db")
db.execute("PRAGMA journal_mode=WAL")

db.executescript("""
CREATE TABLE IF NOT EXISTS research(
    subject TEXT PRIMARY KEY,
    parent TEXT,
    depth INTEGER,
    status TEXT
);

CREATE TABLE IF NOT EXISTS findings(
    id TEXT PRIMARY KEY,
    subject TEXT,
    title TEXT,
    source TEXT,
    content TEXT,
    status TEXT
);

CREATE TABLE IF NOT EXISTS receipts(
    created REAL,
    completed INTEGER,
    findings INTEGER,
    seconds REAL
);
""")

SEEDS = [
    "photoresistor",
    "semiconductor physics",
    "optical spectroscopy",
    "signal processing",
    "information theory",
    "computer memory",
    "error detection",
    "digital signal encoding",
    "sensor calibration",
    "scientific measurement"
]

for subject in SEEDS:
    db.execute("""
    INSERT OR IGNORE INTO research
    VALUES(?,?,?,?)
    """,(subject,"foundation",0,"pending"))

db.commit()

def investigate(subject):

    data = search(subject)
    results = data.get("results",[])

    terms = set(re.findall(
        r"[a-z]{3,}",subject.lower()
    ))

    accepted = 0

    for item in results:

        title = str(item.get("title",""))
        content = str(item.get("content",""))
        source = str(item.get("url",""))

        words = set(re.findall(
            r"[a-z]{3,}",
            (title+" "+content).lower()
        ))

        if not terms:
            continue

        coverage = len(terms & words)/len(terms)

        if coverage < 0.75:
            continue

        if not source.startswith("https://"):
            continue

        if len(content) < 40:
            continue

        ident = hashlib.sha256(
            (subject+source+content).encode()
        ).hexdigest()

        cursor = db.execute("""
        INSERT OR IGNORE INTO findings
        VALUES(?,?,?,?,?,?)
        """,(
            ident,subject,title,source,
            content,"unverified"
        ))

        accepted += cursor.rowcount

    return accepted,len(results)

def develop(subject,depth):

    if depth >= 1:
        return

    for suffix in [
        "working principle",
        "measurement methods",
        "limitations"
    ]:

        child = subject+" "+suffix

        db.execute("""
        INSERT OR IGNORE INTO research
        VALUES(?,?,?,?)
        """,(child,subject,depth+1,"pending"))

def run(seconds):

    start = time.monotonic()
    completed = 0
    total = 0

    while time.monotonic()-start < seconds:

        row = db.execute("""
        SELECT subject,depth FROM research
        WHERE status='pending'
        ORDER BY depth,rowid
        LIMIT 1
        """).fetchone()

        if not row:
            print("QUEUE COMPLETE")
            break

        subject,depth = row

        print("\nINVESTIGATING:",subject)

        try:
            count,retrieved = investigate(subject)

            status = (
                "examined" if count
                else "needs_review"
            )

            if count:
                develop(subject,depth)

            db.execute("""
            UPDATE research SET status=?
            WHERE subject=?
            """,(status,subject))

            db.commit()

            completed += 1
            total += count

            print("RETRIEVED:",retrieved)
            print("NEW FINDINGS:",count)
            print("STATUS:",status)

        except Exception as e:

            db.rollback()
            print("RESEARCH ERROR:",str(e))
            break

        time.sleep(3)

    elapsed = time.monotonic()-start

    db.execute("""
    INSERT INTO receipts VALUES(?,?,?,?)
    """,(time.time(),completed,total,elapsed))

    db.commit()

    print("\n=== RESEARCH CHECKPOINT ===")

    for status,count in db.execute("""
        SELECT status,count(*)
        FROM research GROUP BY status
    """):
        print(status.upper(),count)

    print("TOTAL FINDINGS:",db.execute(
        "SELECT count(*) FROM findings"
    ).fetchone()[0])

    print("SESSION SECONDS:",round(elapsed,2))
    print("INTEGRITY:",db.execute(
        "PRAGMA quick_check"
    ).fetchone()[0])

with open("continual_research.lock","w") as lock:

    try:
        fcntl.flock(
            lock,
            fcntl.LOCK_EX | fcntl.LOCK_NB
        )
    except BlockingIOError:
        sys.exit("Research already running")

    run(int(sys.argv[1]) if len(sys.argv)>1 else 120)
