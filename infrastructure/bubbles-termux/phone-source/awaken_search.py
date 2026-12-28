import sqlite3
import time

db = sqlite3.connect(
    "file:awaken_index.db?mode=ro",
    uri=True
)

fields = (
    "literal","alphabetic","compact",
    "structured","parity",
    "frequency","reversed"
)

print("AWAKEN SEARCH")
print("Enter a word or numerical signature.")
print("/exit to close")

while True:
    try:
        q = input("\nAWAKEN > ").strip()

        if q=="/exit":
            break

        if not q:
            continue

        start = time.monotonic()

        for field in fields:
            value = (
                q.lower()
                if field=="alphabetic"
                else q
            )

            count = db.execute(
                f"SELECT COUNT(*) "
                f"FROM representations "
                f"WHERE {field}=?",
                (value,)
            ).fetchone()[0]

            if not count:
                continue

            rows = db.execute(
                f"SELECT literal "
                f"FROM representations "
                f"WHERE {field}=? "
                f"ORDER BY literal LIMIT 20",
                (value,)
            ).fetchall()

            print("\n",field.upper())
            print("MATCHES:",count)
            print(", ".join(r[0] for r in rows))

        print("\nSEARCH_MS:",
              round(
                  (time.monotonic()-start)*1000,2
              ))

    except (EOFError,KeyboardInterrupt):
        break

db.close()
