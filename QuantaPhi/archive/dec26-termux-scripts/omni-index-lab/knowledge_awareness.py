import sqlite3
import time

SUBJECTS = """
intelligence memory image vision recognition
learning reasoning prediction language
conversation knowledge context meaning logic
computer database software hardware storage
retrieval association attention classification
inference perception understanding
""".split()

db = sqlite3.connect("reading_intake.db")

db.execute("""
CREATE TABLE IF NOT EXISTS knowledge_gaps (
    subject TEXT PRIMARY KEY,
    connections INTEGER,
    documents INTEGER,
    priority TEXT,
    updated REAL
)
""")

for subject in SUBJECTS:
    connections = db.execute("""
        SELECT COUNT(*)
        FROM semantic_candidates
        WHERE subject=?
    """, (subject,)).fetchone()[0]

    documents = db.execute("""
        SELECT COUNT(DISTINCT digest)
        FROM reading_concepts
        WHERE concept=?
    """, (subject,)).fetchone()[0]

    if connections == 0:
        priority = "HIGH"
    elif connections < 10:
        priority = "MEDIUM"
    else:
        priority = "LOW"

    db.execute("""
        INSERT OR REPLACE INTO knowledge_gaps
        VALUES (?, ?, ?, ?, ?)
    """, (
        subject,
        connections,
        documents,
        priority,
        time.time()
    ))

db.commit()

print("=== KNOWLEDGE AWARENESS ===")

for subject, count, docs, priority in db.execute("""
    SELECT subject, connections, documents, priority
    FROM knowledge_gaps
    ORDER BY connections ASC
"""):
    print(
        subject.upper(),
        "| CONNECTIONS:", count,
        "| DOCUMENTS:", docs,
        "| LEARNING PRIORITY:", priority
    )

print("\n=== LEARNING PRIORITIES ===")

for priority in ["HIGH", "MEDIUM", "LOW"]:
    count = db.execute("""
        SELECT COUNT(*) FROM knowledge_gaps
        WHERE priority=?
    """, (priority,)).fetchone()[0]

    print(priority, count)

print("INTEGRITY:", db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
