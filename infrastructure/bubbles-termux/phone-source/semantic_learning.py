import sqlite3
import time
from contextual_resonance import explore

start = time.monotonic()

db = sqlite3.connect("reading_intake.db")

db.execute("""
CREATE TABLE IF NOT EXISTS semantic_candidates (
    subject TEXT,
    concept TEXT,
    documents INTEGER,
    occurrences INTEGER,
    score REAL,
    status TEXT DEFAULT 'unverified',
    PRIMARY KEY(subject, concept)
)
""")

subjects = [
    "intelligence", "memory", "image",
    "vision", "recognition", "learning",
    "reasoning", "prediction", "language",
    "conversation", "knowledge", "context",
    "meaning", "logic", "computer",
    "database", "software", "hardware",
    "storage", "retrieval", "association",
    "attention", "classification", "inference",
    "perception", "understanding"
]

new = 0

for i, subject in enumerate(subjects, 1):
    findings = explore(
        subject,
        radius=5,
        limit=30
    )

    added = 0

    with db:
        for item in findings:
            if item["documents"] < 2:
                continue

            cur = db.execute("""
                INSERT OR IGNORE INTO
                semantic_candidates
                (subject, concept, documents,
                 occurrences, score)
                VALUES (?, ?, ?, ?, ?)
            """, (
                subject,
                item["concept"],
                item["documents"],
                item["occurrences"],
                item["score"]
            ))

            added += cur.rowcount

    new += added

    print(
        f"LEARNING {i}/{len(subjects)}",
        subject,
        "| NEW:", added,
        flush=True
    )

print("\n=== SEMANTIC LEARNING RECEIPT ===")
print("NEW CANDIDATES:", new)
print("TOTAL CANDIDATES:", db.execute(
    "SELECT COUNT(*) FROM semantic_candidates"
).fetchone()[0])

print("SECONDS:", round(
    time.monotonic()-start, 4
))

print("INTEGRITY:", db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
