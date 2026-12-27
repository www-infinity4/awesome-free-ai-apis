import sqlite3
import time
import random

db = sqlite3.connect("reading_intake.db")
start = time.monotonic()

db.execute("""
CREATE TABLE IF NOT EXISTS exploration_memory (
    seed TEXT,
    discovery TEXT,
    shared_documents INTEGER,
    status TEXT DEFAULT 'unverified',
    PRIMARY KEY(seed, discovery)
)
""")

STOP = set("""
the and for with from this that
https http com www github source
existing one file files using used
have will are was were not can
""".split())

seeds = [
    word for word, count in db.execute("""
    SELECT concept, COUNT(*)
    FROM reading_concepts
    GROUP BY concept
    HAVING COUNT(*) BETWEEN 3 AND 80
    """)
    if word not in STOP
]

random.shuffle(seeds)
new = 0

for i, seed in enumerate(seeds[:30], 1):
    discoveries = db.execute("""
    SELECT b.concept, COUNT(*)
    FROM reading_concepts a
    JOIN reading_concepts b
      ON a.digest = b.digest
    WHERE a.concept = ?
      AND b.concept != ?
    GROUP BY b.concept
    HAVING COUNT(*) >= 2
    ORDER BY COUNT(*) DESC
    LIMIT 50
    """, (seed, seed)).fetchall()

    selected = [
        (word, count)
        for word, count in discoveries
        if word not in STOP
    ][:10]

    with db:
        for word, count in selected:
            cur = db.execute("""
            INSERT OR IGNORE INTO exploration_memory
            (seed, discovery, shared_documents)
            VALUES (?, ?, ?)
            """, (seed, word, count))
            new += cur.rowcount

    print(
        f"EXPLORATION {i}/30:",
        seed, "->",
        ", ".join(w for w, c in selected),
        flush=True
    )

print("\nNEW DISCOVERIES:", new)
print("TOTAL DISCOVERIES:", db.execute(
    "SELECT COUNT(*) FROM exploration_memory"
).fetchone()[0])

print("SECONDS:", round(
    time.monotonic()-start, 3
))

print("INTEGRITY:", db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
