import sqlite3
import re
import time
from collections import Counter

start = time.monotonic()
db = sqlite3.connect("reading_intake.db")

before = db.execute(
    "SELECT COUNT(*) FROM reading_concepts"
).fetchone()[0]

rows = db.execute("""
SELECT digest, repository, content
FROM reading_queue
""").fetchall()

for digest, repo, content in rows:
    words = re.findall(
        r"[a-z][a-z0-9_]{2,40}",
        content.lower()
    )

    counts = Counter(words)

    with db:
        db.executemany("""
        INSERT OR IGNORE INTO reading_concepts
        (digest, repository, concept, frequency)
        VALUES (?, ?, ?, ?)
        """, [
            (digest, repo, word, count)
            for word, count in counts.items()
        ])

after = db.execute(
    "SELECT COUNT(*) FROM reading_concepts"
).fetchone()[0]

print("DOCUMENTS:", len(rows))
print("PREVIOUS ASSOCIATIONS:", before)
print("EXPANDED ASSOCIATIONS:", after)
print("NEW ASSOCIATIONS:", after-before)

print("\n=== CONCEPT VERIFICATION ===")

for word in [
    "memory", "intelligence", "predictive",
    "light", "nodes", "reasoning",
    "resonance", "learning", "vision"
]:
    count = db.execute("""
    SELECT COUNT(DISTINCT digest)
    FROM reading_concepts
    WHERE concept = ?
    """, (word,)).fetchone()[0]

    print(word, "| DOCUMENTS:", count)

print("\nSECONDS:", round(
    time.monotonic()-start, 4
))
print("INTEGRITY:", db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
