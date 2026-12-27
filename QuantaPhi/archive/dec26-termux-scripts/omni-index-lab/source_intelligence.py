import ast
import sqlite3
import subprocess
import hashlib
import time
import json
from pathlib import Path

db = sqlite3.connect("reading_intake.db")
db.execute("PRAGMA journal_mode=WAL")

db.executescript("""
CREATE TABLE IF NOT EXISTS source_components (
    id TEXT PRIMARY KEY,
    repository TEXT,
    path TEXT,
    language TEXT,
    name TEXT,
    kind TEXT,
    line INTEGER,
    source TEXT,
    dependencies TEXT,
    status TEXT
);

CREATE TABLE IF NOT EXISTS source_checkpoints (
    digest TEXT PRIMARY KEY,
    path TEXT,
    components INTEGER
);
""")

roots = [
    Path.home()/"BubblesOS",
    Path.home()/"QuantaPhi",
    Path.home()/"quantaphi"
]

start = time.monotonic()
total = 0
files = 0
errors = 0

for root in roots:

    if not (root/".git").exists():
        continue

    result = subprocess.run(
        ["git","-C",str(root),
         "ls-files","-z","--","*.py"],
        capture_output=True
    )

    if result.returncode:
        continue

    for name in result.stdout.decode(
        errors="replace"
    ).split("\0"):

        if not name:
            continue

        if any(x in name.lower() for x in [
            "secret","credential","token",
            "password","private","wallet",
            "backup",".env","auth"
        ]):
            continue

        path = root/name

        try:
            if path.is_symlink():
                continue

            if not path.resolve().is_relative_to(
                root.resolve()
            ):
                continue

            if path.stat().st_size > 500000:
                continue

            source = path.read_text(
                encoding="utf-8"
            )

            digest = hashlib.sha256(
                (str(root)+name+source).encode()
            ).hexdigest()

            if db.execute("""
                SELECT 1 FROM source_checkpoints
                WHERE digest=?
            """,(digest,)).fetchone():
                continue

            tree = ast.parse(source)

        except (OSError,SyntaxError,UnicodeError):
            errors += 1
            continue

        records = []

        for node in ast.walk(tree):

            if not isinstance(node,(
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef
            )):
                continue

            fragment = ast.get_source_segment(
                source,node
            )

            if not fragment:
                continue

            dependencies = sorted({
                ast.unparse(child.func)
                for child in ast.walk(node)
                if isinstance(child,ast.Call)
            })

            identity = hashlib.sha256(
                (digest+str(node.lineno)
                 +node.name).encode()
            ).hexdigest()

            records.append((
                identity,root.name,name,
                "Python",node.name,
                type(node).__name__,
                node.lineno,fragment,
                json.dumps(dependencies),
                "parsed_not_tested"
            ))

        with db:
            db.executemany("""
                INSERT OR IGNORE INTO
                source_components
                VALUES (?,?,?,?,?,?,?,?,?,?)
            """,records)

            db.execute("""
                INSERT INTO source_checkpoints
                VALUES (?,?,?)
            """,(digest,name,len(records)))

        files += 1
        total += len(records)

        print(
            "SHRED SOURCE:",files,
            "| COMPONENTS:",len(records),
            "| TOTAL:",total,
            "|",root.name+"/"+name,
            flush=True
        )

print("\n=== SOURCE INTELLIGENCE ===")
print("FILES:",files)
print("COMPONENTS:",total)
print("READ/PARSE ERRORS:",errors)
print("SECONDS:",round(
    time.monotonic()-start,4
))

print("COMPONENT BANK:",db.execute(
    "SELECT COUNT(*) FROM source_components"
).fetchone()[0])

print("INTEGRITY:",db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
