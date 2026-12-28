import sqlite3
import time
import re
import hashlib
import fcntl
import random
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path.home()/"omni-index-lab"

lock = open(ROOT/"adaptive.lock","a")
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)

db = sqlite3.connect(ROOT/"adaptive.db",timeout=30)
db.execute("PRAGMA journal_mode=WAL")

db.executescript("""
CREATE TABLE IF NOT EXISTS trials (
    id INTEGER PRIMARY KEY,
    corpus_hash TEXT,
    strategy TEXT,
    tested INTEGER,
    correct INTEGER,
    covered INTEGER,
    accuracy REAL,
    elapsed REAL,
    created REAL
);

CREATE TABLE IF NOT EXISTS preferences (
    corpus_hash TEXT,
    strategy TEXT,
    trials INTEGER,
    accuracy REAL,
    PRIMARY KEY(corpus_hash,strategy)
);
""")

def load():
    docs = {}
    for p in sorted((ROOT/"corpus").iterdir()):
        if not p.is_file():
            continue
        if p.suffix.lower() not in (
            ".txt",".md",".json",".csv",".rst"
        ):
            continue
        if p.stat().st_size>2000000:
            continue
        raw = p.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        docs[digest] = re.findall(
            r"\w+|[^\w\s]",
            raw.decode(errors="replace").lower()
        )

    digest = hashlib.sha256(
        "".join(sorted(docs)).encode()
    ).hexdigest()

    return digest,list(docs.values())

def train(documents):
    models = {
        d:defaultdict(Counter)
        for d in range(1,5)
    }

    for words in documents:
        for d in models:
            for i in range(d,len(words)):
                key = tuple(words[i-d:i])
                models[d][key][words[i]] += 1

    return models

STRATEGIES = {
    "DEPTH_1":(1,),
    "DEPTH_2":(2,),
    "DEPTH_3":(3,),
    "DEPTH_4":(4,),
    "BACKOFF":(4,3,2,1),
    "SHALLOW_BACKOFF":(2,1),
    "ENSEMBLE":(1,2,3,4),
    "SHALLOW_ENSEMBLE":(1,2)
}

def predict(context,models,name,depths):
    combined = Counter()

    for d in depths:
        if len(context)<d:
            continue

        options = models[d].get(
            tuple(context[-d:])
        )

        if not options:
            continue

        if "ENSEMBLE" not in name:
            return options.most_common(1)[0][0]

        total = sum(options.values())

        for word,count in options.items():
            combined[word] += count/total

    if combined:
        return combined.most_common(1)[0][0]

    return None

print("=== OMNI LEVEL 8 ADAPTIVE ENGINE ===")

cycle = 0

while True:
    cycle += 1
    digest,docs = load()
    docs = [d for d in docs if len(d)>=20]

    if len(docs)<3:
        print("WAITING: insufficient documents")
        time.sleep(10)
        continue

    rng = random.Random(cycle)
    rng.shuffle(docs)

    split = max(1,int(len(docs)*0.8))
    training = docs[:split]
    testing = docs[split:]

    start = time.monotonic()
    models = train(training)

    samples = []

    for words in testing:
        for i in range(4,len(words)):
            samples.append(
                (words[i-4:i],words[i])
            )

    if len(samples)>10000:
        samples = rng.sample(samples,10000)

    if not samples:
        time.sleep(5)
        continue

    print(
        f"\nCYCLE={cycle} "
        f"TRAIN_DOCS={len(training)} "
        f"TEST_DOCS={len(testing)} "
        f"TESTS={len(samples)}",
        flush=True
    )

    for name,depths in STRATEGIES.items():
        t = time.monotonic()
        correct = covered = 0

        for context,actual in samples:
            guess = predict(
                context,models,name,depths
            )

            covered += guess is not None
            correct += guess == actual

        accuracy = correct/len(samples)
        elapsed = time.monotonic()-t

        with db:
            db.execute("""
                INSERT INTO trials
                (corpus_hash,strategy,tested,
                 correct,covered,accuracy,
                 elapsed,created)
                VALUES (?,?,?,?,?,?,?,?)
            """,(
                digest,name,len(samples),
                correct,covered,accuracy,
                elapsed,time.time()
            ))

            db.execute("""
                INSERT INTO preferences
                VALUES (?,?,1,?)
                ON CONFLICT(corpus_hash,strategy)
                DO UPDATE SET
                accuracy=(
                    accuracy*trials+
                    excluded.accuracy
                )/(trials+1),
                trials=trials+1
            """,(digest,name,accuracy))

        print(
            f"{name:18} "
            f"ACCURACY={accuracy:7.2%} "
            f"COVERAGE={covered/len(samples):7.2%} "
            f"MS={elapsed*1000:.1f}",
            flush=True
        )

    ranked = db.execute("""
        SELECT strategy,accuracy,trials
        FROM preferences
        WHERE corpus_hash=?
        ORDER BY accuracy DESC
    """,(digest,)).fetchall()

    print("\n=== LEARNED PREFERENCES ===")

    for rank,(name,accuracy,trials) in enumerate(
        ranked,1
    ):
        print(
            f"RANK={rank} {name} "
            f"SCORE={accuracy:.2%} "
            f"TRIALS={trials}"
        )

    print("PREFERRED:",ranked[0][0])
    print(
        "CYCLE_SECONDS:",
        round(time.monotonic()-start,3)
    )
    print("CHECKPOINT SAVED",flush=True)

    del models,samples
    time.sleep(10)
