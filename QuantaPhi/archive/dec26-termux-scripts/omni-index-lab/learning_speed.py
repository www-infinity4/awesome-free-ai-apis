import sqlite3
import time
from pathlib import Path

targets = [
    ("laboratory.db","words"),
    ("laboratory.db","transitions"),
    ("laboratory.db","experiments"),
    ("containment.db","discoveries"),
    ("relevance.db","passages"),
    ("adaptive.db","trials"),
    ("intent.db","intentions")
]

previous = {}

while True:
    print("\n=== LEARNING SPEED ===")
    print(time.strftime("%H:%M:%S"))

    for name,table in targets:
        try:
            uri = Path(name).resolve().as_uri()
            with sqlite3.connect(
                uri+"?mode=ro",
                uri=True,
                timeout=3
            ) as db:
                n = db.execute(
                    f"SELECT COUNT(*) FROM {table}"
                ).fetchone()[0]

            key = (name,table)
            delta = n-previous.get(key,n)
            previous[key] = n

            print(
                f"{table:16} "
                f"{n:10,} "
                f"+{delta:,}/cycle"
            )

        except Exception as e:
            print(table,"ERROR:",e)

    print("CORPUS:",
          len(list(Path("corpus").glob("*.md"))))

    time.sleep(10)
