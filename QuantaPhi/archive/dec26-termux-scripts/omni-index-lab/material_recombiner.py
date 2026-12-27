import sqlite3
import re
import sys
import json
import time
import hashlib

db = sqlite3.connect("reading_intake.db")

db.execute("""
CREATE TABLE IF NOT EXISTS build_packets (
    id TEXT PRIMARY KEY,
    objective TEXT,
    materials TEXT,
    status TEXT,
    created REAL
)
""")

objective = " ".join(sys.argv[1:])

if not objective.strip():
    raise SystemExit("Provide a build objective")

words = sorted(set(re.findall(
    r"[a-z][a-z0-9_]{2,40}",
    objective.lower()
)))[:30]

if not words:
    raise SystemExit("No searchable criteria")

marks = ",".join("?" for _ in words)

rows = db.execute(f"""
SELECT m.id,m.category,m.content,
       m.source,COUNT(*) AS relevance
FROM material_terms t
JOIN build_materials m
ON m.id=t.material
WHERE t.term IN ({marks})
GROUP BY m.id
ORDER BY relevance DESC,m.id
LIMIT 300
""",words).fetchall()

packet = {}
seen = set()

for identity,category,content,source,score in rows:

    if content in seen:
        continue

    group = packet.setdefault(category,[])

    if len(group)>=5:
        continue

    seen.add(content)

    group.append({
        "id":identity,
        "content":content,
        "source":source,
        "relevance":score
    })

    print(
        "RECOMBINE:",category,
        "| MATCHES:",score,
        "|",content[:180],
        flush=True
    )

if not packet:
    raise SystemExit("No supporting build materials")

payload = json.dumps(
    packet,sort_keys=True,
    ensure_ascii=False
)

identity = hashlib.sha256(
    (objective+payload).encode()
).hexdigest()

with db:
    db.execute("""
    INSERT OR IGNORE INTO build_packets
    VALUES (?,?,?,?,?)
    """,(
        identity,objective,payload,
        "candidate_unverified",time.time()
    ))

print("\n=== BUILD PACKET ===")
print("OBJECTIVE:",objective)
print("CATEGORIES:",len(packet))
print("MATERIALS:",sum(map(len,packet.values())))
print("PACKET:",identity)
print("STATUS: candidate awaiting validation")

db.close()
