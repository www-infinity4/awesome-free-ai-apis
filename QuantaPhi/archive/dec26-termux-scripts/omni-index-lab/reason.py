import re
import sqlite3
import time
from pathlib import Path

BASE = Path(__file__).resolve().parent

STOP = set("""
a an the is are was were to of in
on at for and or it this that me
my you your what how why can could
would should do does did please
""".split())

def tokens(text):
    return list(dict.fromkeys(
        w for w in re.findall(
            r"\w+", text.lower()
        ) if w not in STOP
    ))

def investigate(question):
    start = time.monotonic()
    terms = tokens(question)[:24]

    if not terms:
        return []

    expression = " OR ".join(
        '"' + w + '"' for w in terms
    )

    with sqlite3.connect(
        (BASE / "relevance.db").as_uri()
        + "?mode=ro",
        uri=True,
        timeout=3
    ) as db:

        rows = db.execute("""
            SELECT path,content,bm25(passages)
            FROM passages
            WHERE passages MATCH ?
            ORDER BY bm25(passages)
            LIMIT 40
        """, (expression,)).fetchall()

    results = []

    for path, content, rank in rows:
        words = set(tokens(content))
        matched = set(terms) & words
        coverage = len(matched)/len(terms)

        results.append({
            "source": path,
            "content": content,
            "coverage": coverage,
            "rank": rank,
            "matched": sorted(matched)
        })

    results.sort(
        key=lambda r: (
            -r["coverage"], r["rank"]
        )
    )

    print("CONTEXT_MS:",
          round((time.monotonic()-start)*1000,2))

    return results[:5]

if __name__ == "__main__":
    while True:
        try:
            q = input("REASON > ").strip()

            if q == "/exit":
                break

            for r in investigate(q):
                print("SOURCE:",r["source"])
                print("COVERAGE:",
                      round(r["coverage"]*100,2))
                print(r["content"][:500])

        except (EOFError,KeyboardInterrupt):
            break
