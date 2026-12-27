import sqlite3
import re
import time
from collections import Counter

db = sqlite3.connect("reading_intake.db",timeout=30)
db.execute("PRAGMA journal_mode=WAL")

db.execute("""
CREATE TABLE IF NOT EXISTS material_evidence (
    material TEXT PRIMARY KEY,
    evidence_type TEXT,
    confidence TEXT,
    language TEXT,
    updated REAL
)
""")

RULES = [
    ("LIMITATION", r"\b(not implemented|not verified|not proof|not yet|unavailable|does not|no configured)\b"),
    ("FAILURE", r"\b(failed|failure|blocker|regression|exception)\b"),
    ("REQUIREMENT", r"\b(must|should|requires|requirement)\b"),
    ("REPORTED_TEST", r"\b(tests? passed|verified|test results|checks passed)\b"),
    ("REPORTED_BUILD", r"\b(implemented|compiled|deployed|created|merged)\b"),
    ("PROPOSAL", r"\b(proposed|future|planned|optional|will later)\b"),
    ("SOURCE_REFERENCE", r"\.(py|java|mjs|js|cpp|rs|sql|sh)\b")
]

RULES = [
    (name,re.compile(pattern,re.I))
    for name,pattern in RULES
]

LANGUAGES = [
    ("Python",r"\bpython[0-9]*\b|\.py\b"),
    ("Java",r"\bjava\b|\.java\b"),
    ("JavaScript",r"\bjavascript\b|\bnode\b|\.(mjs|js)\b"),
    ("SQL",r"\bsqlite\b|\bsql\b|\.sql\b"),
    ("C++",r"c\+\+|\.cpp\b"),
    ("Rust",r"\brust\b|\.rs\b"),
    ("Bash",r"\bbash\b|\.sh\b")
]

counts = Counter()
start = time.monotonic()
processed = 0

cursor = db.execute("""
SELECT id,category,content
FROM build_materials
WHERE id NOT IN (
    SELECT material FROM material_evidence
)
""")

while True:
    batch = cursor.fetchmany(500)

    if not batch:
        break

    records = []

    for identity,category,content in batch:

        matches = [
            name for name,pattern in RULES
            if pattern.search(content)
        ]

        evidence = (
            matches[0] if matches
            else "GENERAL_REFERENCE"
        )

        languages = [
            name for name,pattern in LANGUAGES
            if re.search(pattern,content,re.I)
        ]

        records.append((
            identity,
            evidence,
            "unverified",
            ",".join(languages) or "unspecified",
            time.time()
        ))

        counts[evidence] += 1
        processed += 1

    with db:
        db.executemany("""
        INSERT OR IGNORE INTO material_evidence
        VALUES (?,?,?,?,?)
        """,records)

    print(
        "DIFFERENTIATED:",processed,
        "| BATCH:",len(batch),
        "| RATE:",round(
            processed/max(
                time.monotonic()-start,0.001
            )
        ),"/SEC",
        flush=True
    )

print("\n=== ENGINEERING EVIDENCE BANK ===")

for evidence,count in db.execute("""
SELECT evidence_type,COUNT(*)
FROM material_evidence
GROUP BY evidence_type
ORDER BY COUNT(*) DESC
"""):
    print(evidence,count)

print("\n=== LANGUAGE MATERIALS ===")

for language,count in db.execute("""
SELECT language,COUNT(*)
FROM material_evidence
GROUP BY language
ORDER BY COUNT(*) DESC
LIMIT 20
"""):
    print(language,count)

print("NEW MATERIALS:",processed)
print("SECONDS:",round(time.monotonic()-start,4))
print("INTEGRITY:",db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
