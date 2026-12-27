import sqlite3
import hashlib
import re
import time
from collections import Counter

db = sqlite3.connect(
    "reading_intake.db", timeout=30
)

db.execute("PRAGMA journal_mode=WAL")

db.executescript("""
CREATE TABLE IF NOT EXISTS build_materials (
    id TEXT PRIMARY KEY,
    document TEXT,
    source TEXT,
    category TEXT,
    content TEXT,
    status TEXT
);

CREATE TABLE IF NOT EXISTS material_terms (
    term TEXT,
    material TEXT,
    PRIMARY KEY(term,material)
);

CREATE TABLE IF NOT EXISTS material_checkpoints (
    document TEXT PRIMARY KEY,
    materials INTEGER
);

CREATE INDEX IF NOT EXISTS material_category
ON build_materials(category);
""")

RULES = {
    "COMPONENT": r"\b(class|function|module|component|service|engine)\b",
    "INTERFACE": r"\b(api|endpoint|interface|protocol|route)\b",
    "REQUIREMENT": r"\b(must|should|requires|requirement|needs)\b",
    "TEST": r"\b(test|passed|verified|assert|expected)\b",
    "FAILURE": r"\b(failed|error|broken|failure|blocker)\b",
    "STORAGE": r"\b(database|sqlite|memory|storage|checkpoint)\b",
    "DEPENDENCY": r"\b(import|dependency|requires|library|package)\b",
    "IMPLEMENTATION": r"\b(implemented|build|created|compiled|deployed)\b",
    "REASONING": r"\b(because|therefore|inference|reasoning|proof)\b"
}

RULES = {
    k:re.compile(v,re.I)
    for k,v in RULES.items()
}

STOP = set("""
the and for with from this that
have are was were not only can
will would should could has had
been being into then than there
their which what where about also
""".split())

rows = db.execute("""
SELECT digest,path,content
FROM reading_queue
WHERE digest NOT IN (
    SELECT document
    FROM material_checkpoints
)
""").fetchall()

start = time.monotonic()
counts = Counter()
total = 0

for i,(digest,source,content) in enumerate(rows,1):

    materials = []
    terms = []

    fragments = re.split(
        r"\n+|(?<=[.!?])\s+",
        content
    )

    for fragment in fragments:

        fragment = fragment.strip()

        if not 15 <= len(fragment) <= 2000:
            continue

        if re.search(
            r"password|secret|credential|"
            r"api.key|private.key|bearer",
            fragment,re.I
        ):
            continue

        categories = [
            category
            for category,pattern in RULES.items()
            if pattern.search(fragment)
        ]

        if not categories:
            continue

        words = set(re.findall(
            r"[a-z][a-z0-9_]{2,40}",
            fragment.lower()
        )) - STOP

        for category in categories:

            identity = hashlib.sha256(
                (digest+category+fragment).encode()
            ).hexdigest()

            materials.append((
                identity,digest,source,
                category,fragment,"unverified"
            ))

            terms.extend(
                (word,identity)
                for word in words
            )

            counts[category] += 1

    with db:
        db.executemany("""
        INSERT OR IGNORE INTO build_materials
        VALUES (?,?,?,?,?,?)
        """,materials)

        db.executemany("""
        INSERT OR IGNORE INTO material_terms
        VALUES (?,?)
        """,terms)

        db.execute("""
        INSERT INTO material_checkpoints
        VALUES (?,?)
        """,(digest,len(materials)))

    total += len(materials)

    print(
        f"SHRED {i}/{len(rows)}",
        "| FRAGMENTS:",len(fragments),
        "| MATERIALS:",len(materials),
        "| ASSOCIATIONS:",len(terms),
        "| TOTAL:",total,
        flush=True
    )

elapsed = time.monotonic()-start

print("\n=== BUILD MATERIAL RECEIPT ===")

for category,count in counts.most_common():
    print(category,count)

print("MATERIALS PROCESSED:",total)
print("SECONDS:",round(elapsed,4))
print("MATERIALS/SECOND:",
      round(total/max(elapsed,0.001),2))

print("BANK MATERIALS:",db.execute(
    "SELECT COUNT(*) FROM build_materials"
).fetchone()[0])

print("BANK ASSOCIATIONS:",db.execute(
    "SELECT COUNT(*) FROM material_terms"
).fetchone()[0])

print("INTEGRITY:",db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
