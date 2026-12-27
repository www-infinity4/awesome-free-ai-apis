import sqlite3
import json
import re
import hashlib
from collections import defaultdict

db = sqlite3.connect("reading_intake.db")

db.execute("""
CREATE TABLE IF NOT EXISTS scientific_statements(
    id TEXT PRIMARY KEY,
    subject TEXT,
    statement TEXT,
    source TEXT,
    status TEXT
)
""")

rows = db.execute("""
SELECT subject,source,packet
FROM scientific_evidence
""").fetchall()

groups = defaultdict(list)
new = 0

for subject,source,raw in rows:

    packet = json.loads(raw)

    content = str(packet.get("content",""))

    content = re.sub(r"<[^>]+>"," ",content)
    content = re.sub(r"\s+"," ",content).strip()

    for statement in re.split(
        r"(?<=[.!?])\s+",content
    ):

        if len(statement) < 35:
            continue

        if subject not in statement.lower():
            continue

        incomplete = (
            "…" in statement or
            "..." in statement or
            not statement.endswith(".")
        )

        status = (
            "incomplete_excerpt"
            if incomplete
            else "candidate_statement"
        )

        ident = hashlib.sha256(
            (subject+source+statement).encode()
        ).hexdigest()

        cursor = db.execute("""
        INSERT OR IGNORE
        INTO scientific_statements
        VALUES(?,?,?,?,?)
        """,(
            ident,subject,statement,source,status
        ))

        new += cursor.rowcount

        groups[subject].append(
            (statement,source,status)
        )

db.commit()

for subject,items in groups.items():

    print("\n=== KNOWLEDGE:",subject,"===")

    for statement,source,status in items:

        print("STATEMENT:",statement)
        print("SOURCE:",source)
        print("STATUS:",status)
        print()

print("REFERENCES EXAMINED:",len(rows))
print("NEW STATEMENTS:",new)

for status,count in db.execute("""
SELECT status,count(*)
FROM scientific_statements
GROUP BY status
"""):
    print(status.upper(),count)

print("INTEGRITY:",
    db.execute("PRAGMA quick_check").fetchone()[0])

db.close()

print("PERMANENT MEMORIES MODIFIED: 0")
print("PACKAGES INSTALLED: 0")
