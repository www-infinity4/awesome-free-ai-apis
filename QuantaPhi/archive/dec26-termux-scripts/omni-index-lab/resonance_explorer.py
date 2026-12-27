import sqlite3
import math
import re
import sys

db = sqlite3.connect("reading_intake.db")

STOP = set("""
com www https http github source existing
one the and for with from this that
file files use using used
""".split())

TOTAL = db.execute(
    "SELECT COUNT(*) FROM reading_queue"
).fetchone()[0]

def explore(concept, limit=10):
    concept = concept.lower().strip()

    rows = db.execute("""
    SELECT b.concept,
           COUNT(DISTINCT a.digest),
           COUNT(DISTINCT b.repository)
    FROM reading_concepts a
    JOIN reading_concepts b
      ON a.digest = b.digest
    WHERE a.concept = ?
      AND b.concept != ?
    GROUP BY b.concept
    """, (concept, concept)).fetchall()

    ranked = []

    for word, overlap, repos in rows:
        if word in STOP:
            continue

        frequency = db.execute("""
        SELECT COUNT(DISTINCT digest)
        FROM reading_concepts
        WHERE concept = ?
        """, (word,)).fetchone()[0]

        score = (
            overlap
            * math.log((TOTAL + 1)/(frequency + 1))
            * (1 + 0.2 * repos)
        )

        ranked.append((score, word, overlap, repos))

    return sorted(ranked, reverse=True)[:limit]

def journey(seed, depth=3):
    visited = {seed}
    frontier = [seed]

    for level in range(depth):
        print("\n=== EXPLORATION LEVEL", level+1, "===")
        following = []

        for concept in frontier:
            print("\nCONCEPT:", concept)

            for score, word, overlap, repos in explore(
                concept, 5
            ):
                print(
                    " ->", word,
                    "| documents:", overlap,
                    "| repositories:", repos,
                    "| strength:", round(score, 3)
                )

                if word not in visited:
                    visited.add(word)
                    following.append(word)

        frontier = following[:5]

        if not frontier:
            break

    print("\nDISCOVERED CONCEPTS:", len(visited))
    print("INTEGRITY:", db.execute(
        "PRAGMA quick_check"
    ).fetchone()[0])

if __name__ == "__main__":
    seed = sys.argv[1] if len(sys.argv)>1 else "memory"
    journey(seed)
