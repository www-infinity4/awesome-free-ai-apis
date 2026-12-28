import sqlite3
import re
import time
import hashlib
import json
from pathlib import Path
from collections import Counter

db = sqlite3.connect("awaken_index.db")
db.execute("PRAGMA journal_mode=WAL")

db.execute("""
CREATE TABLE IF NOT EXISTS representations (
    literal TEXT PRIMARY KEY,
    alphabetic TEXT,
    compact TEXT,
    structured TEXT,
    parity TEXT,
    frequency TEXT,
    reversed TEXT
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS sources (
    digest TEXT PRIMARY KEY,
    path TEXT,
    words INTEGER
)
""")

def represent(word):
    parts = word.split("*")
    lengths = [len(p) for p in parts]
    alphabetic = "".join(parts).lower()

    return (
        word,
        alphabetic,
        "".join(map(str,lengths)),
        ",".join(map(str,lengths)),
        "".join(str(n%2) for n in lengths),
        json.dumps(
            dict(Counter(alphabetic)),
            sort_keys=True
        ),
        alphabetic[::-1]
    )

def index_text(text):
    words = re.findall(
        r"[A-Za-z]+(?:\*[A-Za-z]+)*",
        text
    )

    db.executemany("""
        INSERT OR IGNORE INTO representations
        VALUES (?,?,?,?,?,?,?)
    """,(
        represent(word)
        for word in set(words)
    ))

    return len(words)

start = time.monotonic()
processed = 0
documents = 0

with db:
    processed += index_text(
        "Bu*t th*i*s i*s the one "
        "th*a*t bu*i*l*t A*I. st*atemen*t"
    )

for path in Path("corpus").rglob("*"):

    if not path.is_file() or path.is_symlink():
        continue

    if path.suffix.lower() not in (
        ".txt",".md",".rst",".json",".csv"
    ):
        continue

    if path.stat().st_size>2000000:
        continue

    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()

    if db.execute(
        "SELECT 1 FROM sources WHERE digest=?",
        (digest,)
    ).fetchone():
        continue

    text = raw.decode("utf-8",errors="replace")

    with db:
        count = index_text(text)

        db.execute("""
            INSERT INTO sources
            VALUES (?,?,?)
        """,(digest,str(path),count))

    processed += count
    documents += 1

fields = (
    "alphabetic","compact","structured",
    "parity","frequency","reversed"
)

with db:
    for field in fields:
        db.execute(
            f"CREATE INDEX IF NOT EXISTS "
            f"idx_{field} ON "
            f"representations({field})"
        )

print("=== AWAKEN MULTIDIMENSIONAL INDEX ===")
print("NEW DOCUMENTS:",documents)
print("WORDS PROCESSED:",processed)

print("UNIQUE REPRESENTATIONS:",
      db.execute("""
          SELECT COUNT(*) FROM representations
      """).fetchone()[0])

for field in fields:
    count = db.execute(
        f"SELECT COUNT(DISTINCT {field}) "
        "FROM representations"
    ).fetchone()[0]

    print(field.upper(),count)

print("PROCESSING_SECONDS:",
      round(time.monotonic()-start,3))

print("INTEGRITY:",
      db.execute("PRAGMA quick_check")
      .fetchone()[0])

print("\n=== NUMERICAL RETRIEVAL TEST ===")

for signature in ("21","211","261","3"):
    rows = db.execute("""
        SELECT literal
        FROM representations
        WHERE compact=?
        ORDER BY literal
        LIMIT 20
    """,(signature,)).fetchall()

    print(signature,"=>",
          ", ".join(r[0] for r in rows))

db.close()
