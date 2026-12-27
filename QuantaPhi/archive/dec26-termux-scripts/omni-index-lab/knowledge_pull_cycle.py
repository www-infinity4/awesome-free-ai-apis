import sqlite3
import subprocess
import tempfile
import hashlib
import json
import time
from pathlib import Path

start = time.monotonic()

db = sqlite3.connect("reading_intake.db")

db.execute("""
CREATE TABLE IF NOT EXISTS external_knowledge (
    digest TEXT PRIMARY KEY,
    subject TEXT,
    title TEXT,
    source TEXT,
    content TEXT,
    status TEXT,
    created REAL
)
""")

subjects = db.execute("""
SELECT subject
FROM knowledge_gaps
WHERE priority='HIGH'
ORDER BY connections, subject
LIMIT 4
""").fetchall()

stored = 0
failed = 0

for (subject,) in subjects:

    print("\nPULL CRITERIA:", subject, flush=True)

    try:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "response.json"

            subprocess.run(
                ["java", "KnowledgePull",
                 subject, str(output)],
                check=True,
                timeout=40
            )

            data = json.loads(output.read_text())

        pages = data.get("query", {}).get("pages", {})

        for page in pages.values():

            content = page.get("extract", "").strip()
            title = page.get("title", "")
            pageid = page.get("pageid")

            if len(content) < 100 or not pageid:
                raise ValueError(
                    "Insufficient source material")

            digest = hashlib.sha256(
                content.encode()
            ).hexdigest()

            source = (
                "https://en.wikipedia.org/?curid="
                + str(pageid)
            )

            with db:
                cur = db.execute("""
                    INSERT OR IGNORE INTO
                    external_knowledge
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    digest,
                    subject,
                    title,
                    source,
                    content,
                    "unverified",
                    time.time()
                ))

                stored += cur.rowcount

            print("PUSH CRITERIA: educational reference")
            print("TITLE:", title)
            print("CHARACTERS:", len(content))
            print("SOURCE:", source)
            print("STATUS: retained for review")

    except Exception as e:
        failed += 1
        print("PULL FAILED:", str(e))

    time.sleep(1)

print("\n=== KNOWLEDGE INTAKE RECEIPT ===")
print("SUBJECTS REQUESTED:", len(subjects))
print("NEW DOCUMENTS:", stored)
print("FAILED SUBJECTS:", failed)

print("KNOWLEDGE BANK:", db.execute(
    "SELECT COUNT(*) FROM external_knowledge"
).fetchone()[0])

print("SECONDS:", round(
    time.monotonic()-start, 4
))

print("INTEGRITY:", db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
