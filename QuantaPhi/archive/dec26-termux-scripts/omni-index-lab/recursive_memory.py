import sqlite3
import hashlib
import json
import time
import re
from pathlib import Path

db = sqlite3.connect("recursive_memory.db")
db.execute("PRAGMA journal_mode=WAL")

db.executescript("""
CREATE TABLE IF NOT EXISTS knowledge (
    digest TEXT PRIMARY KEY,
    source TEXT,
    category TEXT,
    content TEXT,
    status TEXT,
    created REAL
);

CREATE TABLE IF NOT EXISTS terms (
    term TEXT,
    digest TEXT,
    frequency INTEGER,
    PRIMARY KEY(term,digest)
);

CREATE INDEX IF NOT EXISTS
term_lookup ON terms(term);
""")

from collections import Counter

def remember(source,category,content,status):

    if not isinstance(content,str):
        content = json.dumps(
            content,sort_keys=True
        )

    key = hashlib.sha256(
        (source+"|"+category+"|"+content)
        .encode()
    ).hexdigest()

    with db:
        result = db.execute("""
            INSERT OR IGNORE INTO knowledge
            VALUES (?,?,?,?,?,?)
        """,(
            key,source,category,
            content,status,time.time()
        ))

        if not result.rowcount:
            return 0

        counts = Counter(
            re.findall(
                r"\w+|\*",
                content.lower()
            )
        )

        db.executemany("""
            INSERT INTO terms
            VALUES (?,?,?)
        """,(
            (word,key,count)
            for word,count in counts.items()
        ))

    return 1

def connect(name):
    if not Path(name).exists():
        return None

    return sqlite3.connect(
        f"file:{name}?mode=ro",
        uri=True
    )

def exists(source,table):
    return source.execute("""
        SELECT 1 FROM sqlite_master
        WHERE name=?
    """,(table,)).fetchone()

start = time.monotonic()
added = 0

lab = connect("omni_lab.db")

if lab:

    for jid,content in lab.execute("""
        SELECT job_id,content FROM results
    """):

        added += remember(
            f"omni_job:{jid}",
            "research_observation",
            content,
            "unverified"
        )

    lab.close()

awaken = connect("awaken.db")

if awaken:

    if exists(awaken,"experiments"):

        for seed,tested,results,elapsed in \
            awaken.execute("""
                SELECT seed,tested,
                       results,elapsed
                FROM experiments
            """):

            added += remember(
                f"awaken_seed:{seed}",
                "sequence_experiment",
                {
                    "tested":tested,
                    "results":json.loads(results),
                    "elapsed":elapsed
                },
                "recorded_experiment"
            )

    if exists(awaken,"encoding_verification"):

        for result, in awaken.execute("""
            SELECT result
            FROM encoding_verification
        """):

            added += remember(
                "awaken_encoder",
                "encoding_test",
                result,
                "recorded_test"
            )

    awaken.close()

logic = connect("logic.db")

if logic:

    if exists(logic,"facts"):

        for s,r,o in logic.execute("""
            SELECT subject,relation,object
            FROM facts
        """):

            added += remember(
                "logic_library",
                "knowledge_fact",
                {
                    "subject":s,
                    "relation":r,
                    "object":o
                },
                "library_entry"
            )

    logic.close()

print("=== RECURSIVE MEMORY ===")
print("NEW RECORDS:",added)

for category,count in db.execute("""
    SELECT category,COUNT(*)
    FROM knowledge
    GROUP BY category
"""):
    print(category.upper(),count)

print("INDEXED TERMS:",
      db.execute("""
          SELECT COUNT(DISTINCT term)
          FROM terms
      """).fetchone()[0])

print("TOTAL RELATIONSHIPS:",
      db.execute("""
          SELECT COUNT(*) FROM terms
      """).fetchone()[0])

print("SECONDS:",
      round(time.monotonic()-start,3))

print("INTEGRITY:",
      db.execute("PRAGMA quick_check")
      .fetchone()[0])

db.close()
