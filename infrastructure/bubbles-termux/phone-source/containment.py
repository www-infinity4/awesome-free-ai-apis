import sqlite3
import time
import re
import fcntl
from pathlib import Path
from collections import Counter

ROOT = Path.home() / "omni-index-lab"

lock = open(ROOT / "containment.lock","a")
fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)

source = sqlite3.connect(
    (ROOT/"laboratory.db").as_uri()+"?mode=ro",
    uri=True,timeout=30
)

lab = sqlite3.connect(ROOT/"containment.db",timeout=30)
lab.execute("PRAGMA journal_mode=WAL")

lab.executescript("""
CREATE TABLE IF NOT EXISTS examined (
    experiment_id INTEGER PRIMARY KEY,
    output TEXT,
    tokens INTEGER,
    diversity REAL,
    repetition REAL,
    phrase_support REAL,
    status TEXT,
    examined REAL
);
CREATE TABLE IF NOT EXISTS discoveries (
    phrase TEXT PRIMARY KEY,
    observations INTEGER
);
CREATE TABLE IF NOT EXISTS checkpoint (
    name TEXT PRIMARY KEY,
    value INTEGER
);
""")

def checkpoint():
    row = lab.execute("""
        SELECT value FROM checkpoint
        WHERE name='last_id'
    """).fetchone()
    return row[0] if row else 0

def examine(eid,output):
    words = re.findall(r"\w+",output.lower())
    n = len(words)

    if not n:
        return

    diversity = len(set(words))/n

    pairs = [
        tuple(words[i:i+2])
        for i in range(n-1)
    ]

    repetition = (
        1-len(set(pairs))/max(len(pairs),1)
    )

    phrases = [
        tuple(words[i:i+3])
        for i in range(n-2)
    ]

    supported = 0
    observed = []

    for phrase in phrases:
        context = " ".join(phrase[:2])

        row = source.execute("""
            SELECT weight FROM transitions
            WHERE context=? AND next_word=?
        """,(context,phrase[2])).fetchone()

        if row:
            supported += 1
            observed.append(" ".join(phrase))

    support = supported/max(len(phrases),1)

    if n<8:
        status = "TOO_SHORT"
    elif repetition>0.35:
        status = "REPETITIVE"
    elif support<0.5:
        status = "LOW_CORPUS_SUPPORT"
    else:
        status = "REVIEW_CANDIDATE"

    with lab:
        lab.execute("""
            INSERT OR IGNORE INTO examined
            VALUES (?,?,?,?,?,?,?,?)
        """,(
            eid,output,n,diversity,repetition,
            support,status,time.time()
        ))

        lab.executemany("""
            INSERT INTO discoveries VALUES (?,?)
            ON CONFLICT(phrase)
            DO UPDATE SET observations=
                observations+excluded.observations
        """,Counter(observed).items())

        lab.execute("""
            INSERT OR REPLACE INTO checkpoint
            VALUES ('last_id',?)
        """,(eid,))

    print(
        f"EXPERIMENT={eid} "
        f"WORDS={n} "
        f"DIVERSITY={diversity:.1%} "
        f"REPETITION={repetition:.1%} "
        f"SUPPORT={support:.1%} "
        f"STATUS={status}",
        flush=True
    )

    print("LANGUAGE:",output,flush=True)

print("=== OMNI LEVEL 4 CONTAINMENT LAB ===",flush=True)

cycle = 0

try:
    while True:
        cycle += 1
        start = time.monotonic()

        try:
            batch = source.execute("""
                SELECT id,output FROM experiments
                WHERE id>?
                ORDER BY id LIMIT 100
            """,(checkpoint(),)).fetchall()

            for eid,output in batch:
                examine(eid,output)

            total = lab.execute(
                "SELECT COUNT(*) FROM examined"
            ).fetchone()[0]

            phrases = lab.execute(
                "SELECT COUNT(*) FROM discoveries"
            ).fetchone()[0]

            print(
                f"LAB_CYCLE={cycle} "
                f"NEW={len(batch)} "
                f"EXAMINED={total} "
                f"PHRASES={phrases} "
                f"SECONDS={time.monotonic()-start:.3f}",
                flush=True
            )

        except sqlite3.Error as e:
            print("DATABASE RETRY:",e,flush=True)

        time.sleep(0.5 if batch else 3)

except KeyboardInterrupt:
    print("LAB CHECKPOINT SAVED")
finally:
    source.close()
    lab.close()
