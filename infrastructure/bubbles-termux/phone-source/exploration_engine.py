import sqlite3
import time
import math

start = time.monotonic()
db = sqlite3.connect("reading_intake.db")

db.execute("""
CREATE TABLE IF NOT EXISTS exploration_history (
    concept TEXT PRIMARY KEY,
    visits INTEGER,
    discoveries INTEGER,
    last_explored REAL
)
""")

STOP = set("""
the and for with from this that
https http com www github source
existing one file files using used
have will are was were not can
""".split())

frequencies = dict(db.execute("""
SELECT concept, COUNT(*)
FROM reading_concepts
GROUP BY concept
"""))

total = db.execute(
    "SELECT COUNT(*) FROM reading_queue"
).fetchone()[0]

seeds = db.execute("""
SELECT c.concept, COUNT(*)
FROM reading_concepts c
LEFT JOIN exploration_history h
ON c.concept = h.concept
WHERE h.concept IS NULL
GROUP BY c.concept
HAVING COUNT(*) BETWEEN 3 AND 80
ORDER BY COUNT(*) DESC
""").fetchall()

seeds = [
    word for word, count in seeds
    if word not in STOP
][:100]

new = 0

for i, seed in enumerate(seeds, 1):
    rows = db.execute("""
    SELECT b.concept, COUNT(*)
    FROM reading_concepts a
    JOIN reading_concepts b
    ON a.digest = b.digest
    WHERE a.concept = ?
    AND b.concept != ?
    GROUP BY b.concept
    HAVING COUNT(*) >= 2
    """, (seed, seed)).fetchall()

    ranked = sorted([
        (
            count * math.log(
                (total+1)/(frequencies[word]+1)
            ),
            word,
            count
        )
        for word, count in rows
        if word not in STOP
    ], reverse=True)[:10]

    added = 0

    with db:
        for score, word, count in ranked:
            cur = db.execute("""
            INSERT OR IGNORE INTO exploration_memory
            (seed, discovery, shared_documents)
            VALUES (?, ?, ?)
            """, (seed, word, count))

            added += cur.rowcount

        db.execute("""
        INSERT INTO exploration_history
        VALUES (?, 1, ?, ?)
        """, (seed, added, time.time()))

    new += added

    print(
        f"EXPLORE {i}/{len(seeds)}:",
        seed, "| NEW:", added,
        flush=True
    )

print("\n=== EXPLORATION RECEIPT ===")
print("NEW DISCOVERIES:", new)

for table in [
    "exploration_memory",
    "exploration_history"
]:
    print(table.upper(), db.execute(
        "SELECT COUNT(*) FROM " + table
    ).fetchone()[0])

print("SECONDS:", round(
    time.monotonic()-start, 3
))
print("INTEGRITY:", db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
