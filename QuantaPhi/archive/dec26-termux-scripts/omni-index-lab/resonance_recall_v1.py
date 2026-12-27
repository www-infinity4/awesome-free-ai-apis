import sqlite3
import sys
import re
import time

STOP = set("""
what where when why how does is are
the and for with from this that
about tell explain please you me
""".split())

def recall(question, depth=3, width=5):
    db = sqlite3.connect(
        "file:reading_intake.db?mode=ro",
        uri=True
    )

    words = re.findall(
        r"[a-z][a-z0-9_]{2,40}",
        question.lower()
    )

    visited = set()
    frontier = [
        (w, [w], 1.0)
        for w in dict.fromkeys(words)
        if w not in STOP
    ][:width]

    results = []

    for level in range(depth):
        following = []

        for seed, path, strength in frontier:
            if seed in visited:
                continue

            visited.add(seed)

            rows = db.execute("""
            SELECT discovery, shared_documents
            FROM exploration_memory
            WHERE seed=?
            ORDER BY shared_documents DESC
            LIMIT ?
            """, (seed, width)).fetchall()

            for word, count in rows:
                if word in visited or word in path:
                    continue

                score = strength * count/(count+5)
                route = path + [word]

                results.append({
                    "concept": word,
                    "path": route,
                    "strength": round(score, 4),
                    "shared_documents": count,
                    "status": "unverified"
                })

                following.append(
                    (word, route, score)
                )

        frontier = sorted(
            following,
            key=lambda x: x[2],
            reverse=True
        )[:width]

        if not frontier:
            break

    db.close()
    return results

if __name__ == "__main__":
    start = time.monotonic()

    question = " ".join(sys.argv[1:]) or "database"

    print("EXPLORING:", question)

    results = recall(question)

    for item in results:
        print(
            " -> ".join(item["path"]),
            "| STRENGTH:", item["strength"],
            "| EVIDENCE:", item["shared_documents"]
        )

    print("ASSOCIATIONS:", len(results))
    print("STATUS: candidate relationships")
    print("SECONDS:", round(
        time.monotonic()-start, 4
    ))
