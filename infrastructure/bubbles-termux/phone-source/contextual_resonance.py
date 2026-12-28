import sqlite3
import re
import sys
import time
import math
from collections import Counter, defaultdict

STOP = set("""
the and for with from this that
what where when why how does
about tell explain please you
are was were not can will have
has had been being into their
they them its our your which
http https www com github
""".split())

def explore(topic, radius=8, limit=20):
    db = sqlite3.connect(
        "file:reading_intake.db?mode=ro",
        uri=True
    )

    seeds = set(re.findall(
        r"[a-z][a-z0-9_]{2,40}",
        topic.lower()
    )) - STOP

    scores = Counter()
    occurrences = Counter()
    evidence = defaultdict(set)
    repositories = defaultdict(set)

    for digest, repo, content in db.execute("""
        SELECT digest, repository, content
        FROM reading_queue
    """):
        words = re.findall(
            r"[a-z][a-z0-9_]{2,40}",
            content.lower()
        )

        local = Counter()

        for i, word in enumerate(words):
            if word not in seeds:
                continue

            for j in range(
                max(0,i-radius),
                min(len(words),i+radius+1)
            ):
                other = words[j]

                if other in seeds or other in STOP:
                    continue

                if "_" in other or len(other)<3:
                    continue

                distance = abs(i-j)

                if distance == 0:
                    continue

                local[other] += 1/distance
                occurrences[other] += 1

        for word, weight in local.items():
            scores[word] += min(weight,3)
            evidence[word].add(digest)
            repositories[word].add(repo)

    db.close()

    ranked = sorted(
        scores,
        key=lambda w: (
            scores[w] *
            math.log1p(len(evidence[w]))
        ),
        reverse=True
    )

    return [{
        "concept": word,
        "score": round(scores[word],3),
        "occurrences": occurrences[word],
        "documents": len(evidence[word]),
        "repositories": len(repositories[word]),
        "status": "contextual_candidate"
    } for word in ranked[:limit]]

if __name__ == "__main__":
    start = time.monotonic()
    topic = " ".join(sys.argv[1:]) or "intelligence"

    print("CONTEXTUAL EXPLORATION:", topic)

    results = explore(topic)

    for item in results:
        print(
            topic, "->", item["concept"],
            "| Documents:", item["documents"],
            "| Occurrences:", item["occurrences"],
            "| Score:", item["score"]
        )

    print("DISCOVERIES:", len(results))
    print("SECONDS:", round(
        time.monotonic()-start,4
    ))
