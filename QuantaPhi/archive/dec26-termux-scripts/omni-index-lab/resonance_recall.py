import sqlite3
import re
import math
import sys
import time

STOP = set("""
the and for with from this that
what where when why how does
about tell explain please you
paid quick links official rights
file files source github www com
http https using used have will
were are was not can one another
""".split())

def recall(question, depth=3, width=5):
    db = sqlite3.connect(
        "file:reading_intake.db?mode=ro",
        uri=True
    )

    total = db.execute(
        "SELECT COUNT(*) FROM reading_queue"
    ).fetchone()[0]

    frequencies = dict(db.execute("""
        SELECT concept, COUNT(*)
        FROM reading_concepts
        GROUP BY concept
    """))

    seeds = [
        w for w in dict.fromkeys(
            re.findall(
                r"[a-z][a-z0-9_]{2,40}",
                question.lower()
            )
        )
        if w not in STOP
    ][:width]

    frontier = [(w,[w],1.0) for w in seeds]
    visited = set()
    results = []

    for level in range(depth):
        following = []

        for seed,path,strength in frontier:
            if seed in visited:
                continue

            visited.add(seed)

            rows = db.execute("""
                SELECT b.concept, COUNT(*)
                FROM reading_concepts a
                JOIN reading_concepts b
                ON a.digest=b.digest
                WHERE a.concept=?
                AND b.concept!=?
                GROUP BY b.concept
            """,(seed,seed)).fetchall()

            ranked = []

            for word,count in rows:
                if word in STOP or word in visited:
                    continue

                if count < 2:
                    continue

                specificity = math.log(
                    (total+1)/(frequencies[word]+1)
                )

                score = (
                    count /
                    max(1,frequencies.get(seed,1))
                ) * specificity

                ranked.append((score,word,count))

            ranked.sort(reverse=True)

            for score,word,count in ranked[:width]:
                route = path+[word]

                results.append({
                    "concept":word,
                    "path":route,
                    "strength":round(score,4),
                    "shared_documents":count,
                    "status":"unverified"
                })

                following.append(
                    (word,route,score)
                )

        frontier = sorted(
            following,
            key=lambda x:x[2],
            reverse=True
        )[:width]

        if not frontier:
            break

    db.close()
    return results

if __name__=="__main__":
    start=time.monotonic()
    topic=" ".join(sys.argv[1:]) or "image"

    results=recall(topic)

    for item in results[:15]:
        print(
            " -> ".join(item["path"]),
            "| Documents:",
            item["shared_documents"]
        )

    print("ASSOCIATIONS:",len(results))
    print("SECONDS:",round(
        time.monotonic()-start,4
    ))
