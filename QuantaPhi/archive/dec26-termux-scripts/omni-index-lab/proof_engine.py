import sqlite3
import time
import json
from collections import deque

db = sqlite3.connect("logic.db")

db.execute("""
CREATE TABLE IF NOT EXISTS derived_knowledge (
    subject TEXT,
    relation TEXT,
    object TEXT,
    proof TEXT,
    status TEXT,
    PRIMARY KEY(subject,relation,object)
)
""")

def derive(subject):

    queue = deque([(subject,[])])
    visited = {subject}
    results = []

    while queue:

        current,proof = queue.popleft()

        if len(proof)>=12:
            continue

        rows = db.execute("""
            SELECT object FROM facts
            WHERE subject=?
            AND relation='is_a'
        """,(current,)).fetchall()

        for target, in rows:

            if target in visited:
                continue

            visited.add(target)

            chain = proof+[
                [current,"is_a",target]
            ]

            queue.append((target,chain))

            if len(chain)>1:
                results.append(
                    (subject,"is_a",target,chain)
                )

    return results

start = time.monotonic()

subjects = db.execute("""
    SELECT DISTINCT subject FROM facts
""").fetchall()

added = 0
derived = 0

with db:

    for subject, in subjects:

        for s,r,o,proof in derive(subject):

            derived += 1

            result = db.execute("""
                INSERT OR IGNORE INTO
                derived_knowledge
                VALUES (?,?,?,?,?)
            """,(
                s,r,o,json.dumps(proof),
                "deduced_from_library"
            ))

            added += result.rowcount

print("=== DEDUCTIVE REASONING ===")
print("SUBJECTS EXAMINED:",len(subjects))
print("DERIVABLE CONCLUSIONS:",derived)
print("NEW CONCLUSIONS:",added)

for s,r,o,proof in db.execute("""
    SELECT subject,relation,object,proof
    FROM derived_knowledge
    LIMIT 15
"""):

    print("\nCONCLUSION:",s,r,o)

    for step in json.loads(proof):
        print(" PROOF:"," ".join(step))

print("\nPROCESSING_MS:",
      round((time.monotonic()-start)*1000,2))

print("INTEGRITY:",
      db.execute("PRAGMA quick_check")
      .fetchone()[0])

db.close()
