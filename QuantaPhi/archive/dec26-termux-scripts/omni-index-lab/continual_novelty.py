import sqlite3
import math
import time
import argparse
import fcntl
from collections import Counter

parser = argparse.ArgumentParser()
parser.add_argument("--cycles", type=int, default=100)
parser.add_argument("--delay", type=float, default=1)
args = parser.parse_args()

lock = open("continual_novelty.lock", "a")

try:
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    raise SystemExit("Explorer already running")

db = sqlite3.connect("reading_intake.db", timeout=30)

db.execute("""
CREATE TABLE IF NOT EXISTS novelty_history (
    subject TEXT PRIMARY KEY,
    discoveries INTEGER,
    distance REAL,
    created REAL
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS novelty_discoveries (
    subject TEXT,
    concept TEXT,
    shared_documents INTEGER,
    status TEXT DEFAULT 'unverified',
    PRIMARY KEY(subject,concept)
)
""")

STOP = set("""
the and for with from this that have
are was were not only can will would
should could has had been being
https http com www github source
into when then than there their
which what where about also
""".split())

frequency = dict(db.execute("""
SELECT concept, COUNT(DISTINCT digest)
FROM reading_concepts
GROUP BY concept
"""))

total = db.execute(
    "SELECT COUNT(*) FROM reading_queue"
).fetchone()[0]

def neighborhood(subject):
    return {
        row[0] for row in db.execute("""
        SELECT digest FROM reading_concepts
        WHERE concept=?
        """, (subject,))
    }

def distance(a,b):
    union = a | b
    return 1-len(a & b)/max(1,len(union))

completed = {
    row[0] for row in db.execute(
        "SELECT subject FROM novelty_history"
    )
}

recent = [
    neighborhood(row[0])
    for row in db.execute("""
    SELECT subject FROM novelty_history
    ORDER BY created DESC LIMIT 8
    """)
]

candidates = [
    word for word,count in frequency.items()
    if 3 <= count <= 80
    and word not in STOP
    and word.isalpha()
    and word not in completed
]

print("AVAILABLE SUBJECTS:",len(candidates))
print("PREVIOUSLY EXPLORED:",len(completed))

try:
    for cycle in range(max(0,args.cycles)):

        if not candidates:
            print("KNOWLEDGE FRONTIER EXHAUSTED")
            break

        ranked = []

        for word in candidates[:200]:
            docs = neighborhood(word)

            novelty = min(
                (distance(docs,r) for r in recent),
                default=1.0
            )

            ranked.append(
                (novelty,word,docs)
            )

        novelty,subject,docs = max(
            ranked,key=lambda x:x[0]
        )

        if novelty < 0.65:
            print("Novelty threshold reached")
            break

        candidates.remove(subject)

        related = db.execute("""
        SELECT b.concept,COUNT(DISTINCT b.digest)
        FROM reading_concepts a
        JOIN reading_concepts b
        ON a.digest=b.digest
        WHERE a.concept=?
        AND b.concept!=?
        GROUP BY b.concept
        HAVING COUNT(DISTINCT b.digest)>=2
        """,(subject,subject)).fetchall()

        related = [
            (word,count)
            for word,count in related
            if word not in STOP
            and word.isalpha()
        ]

        related.sort(
            key=lambda x:
            x[1]*math.log(
                (total+1)/(frequency[x[0]]+1)
            ),
            reverse=True
        )

        added = 0

        with db:
            for word,count in related[:15]:
                cur = db.execute("""
                INSERT OR IGNORE INTO
                novelty_discoveries
                (subject,concept,shared_documents)
                VALUES (?,?,?)
                """,(subject,word,count))

                added += cur.rowcount

            db.execute("""
            INSERT INTO novelty_history
            VALUES (?,?,?,?)
            """,(
                subject,added,novelty,time.time()
            ))

        recent.append(docs)
        recent = recent[-8:]

        print(
            f"CYCLE {cycle+1}/{args.cycles}",
            "| SUBJECT:",subject,
            "| NOVELTY:",round(novelty,3),
            "| DISCOVERIES:",added,
            flush=True
        )

        time.sleep(max(0.2,args.delay))

except KeyboardInterrupt:
    print("\nOWNER STOP: checkpoint preserved")

finally:
    print("\n=== NOVELTY CHECKPOINT ===")

    for table in [
        "novelty_history",
        "novelty_discoveries"
    ]:
        print(table.upper(),db.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0])

    print("INTEGRITY:",db.execute(
        "PRAGMA quick_check"
    ).fetchone()[0])

    db.close()
    lock.close()
