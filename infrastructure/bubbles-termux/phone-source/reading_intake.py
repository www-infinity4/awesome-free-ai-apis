import os
import sqlite3
import hashlib
from pathlib import Path

HOME = Path.home()
ROOTS = [
    HOME / "BubblesOS",
    HOME / "QuantaPhi",
    HOME / "quantaphi",
    HOME / "omni-index-lab" / "corpus",
]

EXTENSIONS = {
    ".md", ".rst", ".txt"
}

BLOCKED = {
    ".git", ".env", "secrets", "credentials",
    "tokens", "node_modules", ".ssh",
    "private", "backups", "logs"
}

db = sqlite3.connect("reading_intake.db")

db.execute("""
CREATE TABLE IF NOT EXISTS reading_queue (
    digest TEXT PRIMARY KEY,
    repository TEXT,
    path TEXT,
    content TEXT,
    status TEXT DEFAULT 'unreviewed'
)
""")

new = 0
scanned = 0

for root in ROOTS:
    if not root.is_dir():
        continue

    print("EXPLORING:", root)

    for folder, dirs, files in os.walk(root):
        dirs[:] = [
            d for d in dirs
            if not d.startswith(".")
            and d.lower() not in BLOCKED
        ]

        for name in files:
            p = Path(folder) / name

            if p.suffix.lower() not in EXTENSIONS:
                continue

            if p.is_symlink():
                continue

            if any(x in name.lower() for x in (
                "secret", "token", "password",
                "credential", "private", "key",
                "wallet", "session", "auth"
            )):
                continue

            try:
                if p.stat().st_size > 250000:
                    continue

                text = p.read_text(errors="replace")

                if len(text.strip()) < 100:
                    continue

                scanned += 1
                digest = hashlib.sha256(
                    text.encode()
                ).hexdigest()

                cur = db.execute("""
                    INSERT OR IGNORE INTO reading_queue
                    (digest, repository, path, content)
                    VALUES (?, ?, ?, ?)
                """, (
                    digest, root.name,
                    str(p), text
                ))

                new += cur.rowcount

            except OSError:
                continue

        db.commit()

print("SCANNED:", scanned)
print("NEW READING MATERIAL:", new)
print("TOTAL QUEUED:", db.execute(
    "SELECT COUNT(*) FROM reading_queue"
).fetchone()[0])

print("INTEGRITY:", db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
