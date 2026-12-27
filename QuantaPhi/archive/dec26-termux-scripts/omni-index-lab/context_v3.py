import re
import math
import sqlite3
import time
from collections import Counter
from pathlib import Path
from reason import STOP

BASE = Path(__file__).resolve().parent

COMMON = STOP | set("""
build design make get use using
want need know determine explain
show tell create look work
one two first second specific
also like would could should
""".split())

def clean(text):
    text = re.sub(
        r'https?://[^\s<>]+', ' ', text
    )
    return re.sub(r'\s+', ' ', text).strip()

def words(text):
    return [
        w for w in re.findall(
            r'[a-z][a-z0-9_-]+',
            clean(text).lower()
        )
        if w not in COMMON
    ]

def subjects(document, limit=12):
    counts = Counter(words(document))

    return [
        (word, round(1+math.log(count),3))
        for word,count in
        counts.most_common(limit)
    ]

def reason(document, objective):
    start = time.monotonic()

    topic = subjects(document)
    weights = dict(topic)

    objective_words = set(words(objective))

    for word in objective_words:
        weights[word] = weights.get(word,0)+2

    print("\n=== SUBJECT WEIGHTS ===")

    for word,weight in topic:
        print(word,weight)

    print("\n=== PURPOSE ===")
    print(objective)

    if not weights:
        print("KNOWLEDGE GAP")
        return

    expression = " OR ".join(
        '"'+word+'"' for word in weights
    )

    with sqlite3.connect(
        (BASE/"relevance.db").as_uri()
        +"?mode=ro",
        uri=True,
        timeout=3
    ) as db:

        rows = db.execute("""
            SELECT path,content,bm25(passages)
            FROM passages
            WHERE passages MATCH ?
            ORDER BY bm25(passages)
            LIMIT 60
        """,(expression,)).fetchall()

    ranked = []
    topic_words = set(dict(topic))
    total = sum(weights.values())

    for path,content,rank in rows:
        available = set(words(content))
        matched = available & set(weights)
        subject_matches = available & topic_words

        score = sum(
            weights[w] for w in matched
        )/total

        if len(subject_matches) < min(
            3,len(topic_words)
        ):
            continue

        if score < .35:
            continue

        ranked.append(
            (score,rank,path,content,
             sorted(subject_matches))
        )

    ranked.sort(
        key=lambda r:(-r[0],r[1])
    )

    print("\n=== VERIFIED CONTEXT MATCHES ===")

    if not ranked:
        print("No sufficiently relevant "
              "indexed passage.")
        print("Original document retained.")
    else:
        for score,rank,path,content,matched \
                in ranked[:3]:

            print("\nSOURCE:",path)
            print("SUBJECT MATCHES:",matched)
            print("WEIGHTED SCORE:",
                  round(score*100,2))
            print(content[:700])

    print("\nPROCESSING_MS:",
          round(
              (time.monotonic()-start)*1000,
              2
          ))

def receive():
    lines = []

    while True:
        line = input()

        if line.strip() == "/exit":
            return None

        if line.strip() == "/send":
            return "\n".join(lines)

        lines.append(line)

print("=== OMNI CONTEXT BRAIN V0.3 ===")
print("Subject and purpose separation enabled.")

while True:
    try:
        print("\nPaste document, then /send")
        document = receive()

        if document is None:
            break

        while True:
            objective = input(
                "\nPURPOSE > "
            ).strip()

            if objective == "/exit":
                raise EOFError

            if objective == "/new":
                break

            if objective:
                reason(document,objective)

    except (EOFError,KeyboardInterrupt):
        break
    except Exception as error:
        print("RECOVERABLE ERROR:",error)
