import os
import sqlite3
from pathlib import Path

root = Path.home() / "BubblesOS"
passed = failed = skipped = 0

print("===== DATABASE INTEGRITY =====")

for folder, dirs, files in os.walk(root):
    dirs[:] = [
        d for d in dirs
        if not d.startswith(".")
        and d not in ("node_modules", "__pycache__")
    ]

    for name in sorted(files):
        if name.startswith("."):
            continue
        if not name.endswith((".db", ".sqlite", ".sqlite3")):
            continue

        p = Path(folder) / name
        if p.is_symlink():
            continue

        try:
            with p.open("rb") as f:
                header = f.read(16)

            if header != b"SQLite format 3\x00":
                skipped += 1
                continue

            with sqlite3.connect(
                p.as_uri() + "?mode=ro",
                uri=True,
                timeout=3
            ) as db:
                db.execute("PRAGMA query_only=ON")

                results = db.execute(
                    "PRAGMA quick_check"
                ).fetchall()

                tables = db.execute(
                    "SELECT count(*) FROM sqlite_master "
                    "WHERE type='table'"
                ).fetchone()[0]

            if results == [("ok",)]:
                passed += 1
                print("PASS", p.relative_to(root),
                      "tables=", tables)
            else:
                failed += 1
                print("FAIL", p.relative_to(root))

        except Exception as e:
            failed += 1
            print("ERROR", p.relative_to(root),
                  type(e).__name__)

print("===== VERDICT =====")
print("Passed:", passed)
print("Failed:", failed)
print("Skipped:", skipped)

if failed or not passed:
    raise SystemExit(1)
