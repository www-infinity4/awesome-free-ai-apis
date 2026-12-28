import sqlite3
import re
import time
import random
import math
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path.home() / "omni-index-lab"

db = sqlite3.connect(ROOT/"contextual.db",timeout=30)
db.execute("PRAGMA journal_mode=WAL")

db.execute("""
CREATE TABLE IF NOT EXISTS conversations (
    id INTEGER PRIMARY KEY,
    question TEXT,
    evidence TEXT,
    response TEXT,
    created REAL
)
""")
db.commit()

def tokenize(text):
    return re.findall(
        r"\w+|[^\w\s]",text.lower()
    )

def load():
    passages = []

    for path in sorted((ROOT/"corpus").glob("*")):
        if not path.is_file():
            continue

        raw = path.read_text(errors="replace")

        for paragraph in re.split(r"\n\s*\n",raw):
            words = tokenize(paragraph)

            if len(words)>=8:
                passages.append(
                    (path.name,paragraph,words)
                )

    return passages

def retrieve(question,passages):
    query = set(tokenize(question))
    df = Counter()

    for _,_,words in passages:
        df.update(set(words)&query)

    ranked = []

    for name,text,words in passages:
        counts = Counter(words)
        score = sum(
            math.log(
                1+(len(passages)+1)/(df[w]+1)
            )*math.log1p(counts[w])
            for w in query if counts[w]
        )

        if score>0:
            ranked.append((score,name,text,words))

    ranked.sort(key=lambda x:x[0],reverse=True)
    return ranked[:12]

def generate(question,results):
    query = set(tokenize(question))
    model = defaultdict(Counter)

    for score,_,_,words in results:
        for depth in range(1,5):
            for i in range(depth,len(words)):
                key = tuple(words[i-depth:i])
                model[key][words[i]] += score

    seeds = []

    for score,_,_,words in results:
        for i,w in enumerate(words):
            if w in query:
                seeds.append(
                    (score,words[max(0,i-2):i+1])
                )

    if not seeds:
        return ""

    seeds.sort(key=lambda x:x[0],reverse=True)
    output = list(seeds[0][1])

    for _ in range(120):
        options = {}

        for depth in range(min(4,len(output)),0,-1):
            key = tuple(output[-depth:])

            if key in model:
                options = model[key]
                break

        if not options:
            break

        recent = Counter(output[-30:])
        choices = list(options)

        weights = [
            options[w]/(1+recent[w]*2)
            for w in choices
        ]

        output.append(
            random.choices(choices,weights=weights)[0]
        )

    result = " ".join(output)
    return re.sub(r"\s+([.,!?;:])",r"\1",result)

print("=== OMNI LEVEL 5 CONTEXT ENGINE ===")
print("Local corpus only. Type /exit to stop.")

while True:
    try:
        question = input("\nYOU > ").strip()

        if question=="/exit":
            break

        if not question:
            continue

        start = time.monotonic()
        passages = load()
        results = retrieve(question,passages)

        print("PASSAGES_SEARCHED:",len(passages))
        print("MATCHED_PASSAGES:",len(results))

        if not results:
            print("OMNI > No matching corpus material.")
            continue

        evidence = []

        for score,name,text,_ in results[:3]:
            excerpt = text[:400]
            evidence.append(excerpt)

            print(
                f"\nEVIDENCE SCORE={score:.3f} "
                f"SOURCE={name[:16]}"
            )
            print(excerpt)

        response = generate(question,results)

        print("\nOMNI EXPERIMENT > ",end="",flush=True)

        for word in response.split():
            print(word,end=" ",flush=True)
            time.sleep(0.025)

        print()

        with db:
            db.execute("""
                INSERT INTO conversations
                (question,evidence,response,created)
                VALUES (?,?,?,?)
            """,(
                question,"\n".join(evidence),
                response,time.time()
            ))

        print(
            "RESPONSE_WORDS:",len(response.split()),
            "SECONDS:",round(time.monotonic()-start,3)
        )

    except (KeyboardInterrupt,EOFError):
        break

db.close()
print("CONTEXT CHECKPOINT SAVED")
