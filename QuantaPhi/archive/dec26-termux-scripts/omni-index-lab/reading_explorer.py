import sqlite3
import re
import time
from collections import Counter

start = time.monotonic()
db = sqlite3.connect("reading_intake.db")

db.executescript("""
CREATE TABLE IF NOT EXISTS reading_concepts (
    digest TEXT,
    repository TEXT,
    concept TEXT,
    frequency INTEGER,
    PRIMARY KEY(digest, concept)
);

CREATE INDEX IF NOT EXISTS concept_lookup
ON reading_concepts(concept);

CREATE TABLE IF NOT EXISTS repository_resonance (
    source TEXT,
    target TEXT,
    concept TEXT,
    strength INTEGER,
    PRIMARY KEY(source, target, concept)
);
""")

STOP = set("""
the and for with from this that have will
your are was were not but can into all
you our has had its their they them then
when where which what how more also about
using use used each than only should
""".split())

rows = db.execute("""
SELECT digest, repository, content
FROM reading_queue
WHERE status = 'unreviewed'
LIMIT 100
""").fetchall()

processed = 0

for digest, repo, content in rows:
    words = re.findall(
        r"[a-z][a-z0-9_]{2,40}",
        content.lower()
    )

    counts = Counter(
        w for w in words if w not in STOP
    )

    with db:
        db.executemany("""
        INSERT OR REPLACE INTO reading_concepts
        VALUES (?, ?, ?, ?)
        """, [
            (digest, repo, word, count)
            for word, count in counts.most_common(80)
        ])

        db.execute("""
        UPDATE reading_queue
        SET status = 'explored'
        WHERE digest = ?
        """, (digest,))

    processed += 1

with db:
    db.execute("DELETE FROM repository_resonance")

    db.execute("""
    INSERT INTO repository_resonance
    SELECT a.repository, b.repository,
           a.concept,
           COUNT(DISTINCT a.digest)
           + COUNT(DISTINCT b.digest)
    FROM reading_concepts a
    JOIN reading_concepts b
      ON a.concept = b.concept
     AND a.repository < b.repository
    GROUP BY a.repository,
             b.repository, a.concept
    """)

print("\n=== READING EXPLORATION ===")
print("PROCESSED:", processed)

for table in [
    "reading_concepts",
    "repository_resonance"
]:
    print(table.upper(), db.execute(
        "SELECT COUNT(*) FROM " + table
    ).fetchone()[0])

print("\n=== CROSS-REPOSITORY RESONANCE ===")

for source, target, concept, strength in db.execute("""
SELECT source, target, concept, strength
FROM repository_resonance
ORDER BY strength DESC
LIMIT 25
"""):
    print(source, "<->", target,
          "|", concept, "|", strength)

print("\n=== CHECKPOINT ===")
print("REMAINING:", db.execute("""
SELECT COUNT(*) FROM reading_queue
WHERE status = 'unreviewed'
""").fetchone()[0])

print("SECONDS:", round(time.monotonic()-start, 4))
print("INTEGRITY:", db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
