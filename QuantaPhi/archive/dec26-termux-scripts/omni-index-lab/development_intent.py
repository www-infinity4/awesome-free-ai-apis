import re
import sqlite3
import json
import time

def analyze(text):
    q = text.lower()

    repos = re.findall(
        r"\b(?:repo|repository)\s+([\w./-]+)",
        text,re.I
    )

    requirements = []

    for sentence in re.split(r"[.!?\n]+",text):
        if re.search(
            r"\b(needs?|must|should|add|fix)\b",
            sentence,re.I
        ):
            requirements.append(sentence.strip())

    existing = bool(re.search(
        r"already|existing|previously built",
        q
    ))

    return {
        "repositories":repos,
        "requirements":requirements,
        "reuse_existing":existing,
        "next_step":(
            "inspect existing implementation"
            if repos or existing
            else "identify requirements"
        )
    }

db = sqlite3.connect("logic.db")

db.execute("""
CREATE TABLE IF NOT EXISTS development_intents (
    document TEXT PRIMARY KEY,
    analysis TEXT,
    status TEXT,
    created REAL
)
""")

added = 0

for digest,content in db.execute("""
    SELECT digest,content
    FROM learning_documents
""").fetchall():

    result = analyze(content)

    if not result["repositories"]:
        continue

    with db:
        row = db.execute("""
            INSERT OR IGNORE INTO
            development_intents
            VALUES (?,?,?,?)
        """,(
            digest,
            json.dumps(result),
            "pending_review",
            time.time()
        ))

        added += row.rowcount

    print(json.dumps(result,indent=2))

print("NEW DEVELOPMENT INTENTS:",added)
print("INTEGRITY:",
      db.execute("PRAGMA quick_check")
      .fetchone()[0])

db.close()
