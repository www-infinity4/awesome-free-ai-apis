import sqlite3
import time
import re
import hashlib
import fcntl
from pathlib import Path
from collections import Counter, defaultdict

ROOT = Path.home() / "omni-index-lab"

lock = open(ROOT / "watcher.lock", "a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

meta = sqlite3.connect(
    (ROOT / "meta.db").as_uri() + "?mode=ro",
    uri=True, timeout=30
)

db = sqlite3.connect(ROOT / "watcher.db", timeout=30)
db.execute("PRAGMA journal_mode=WAL")

db.executescript("""
CREATE TABLE IF NOT EXISTS evaluations (
    corpus_hash TEXT,
    depth INTEGER,
    tested INTEGER,
    correct INTEGER,
    covered INTEGER,
    accuracy REAL,
    created REAL,
    PRIMARY KEY(corpus_hash,depth)
);
CREATE TABLE IF NOT EXISTS track_observations (
    track TEXT PRIMARY KEY,
    records INTEGER,
    distinct_values INTEGER,
    shared_values INTEGER,
    uniqueness REAL,
    updated REAL
);
""")

last_hash = None
cycle = 0

def tokenize(raw):
    return re.findall(
        r"\w+|[^\w\s]",
        raw.decode("utf-8",errors="replace").lower()
    )

def evaluate():
    global last_hash

    documents = []
    digest = hashlib.sha256()

    for path in sorted((ROOT / "corpus").glob("*")):
        if not path.is_file():
            continue

        raw = path.read_bytes()
        digest.update(hashlib.sha256(raw).digest())
        documents.append(tokenize(raw))

    corpus_hash = digest.hexdigest()

    if corpus_hash == last_hash:
        print("CORPUS UNCHANGED: previous evaluation retained")
        return

    if len(documents) < 2:
        print("BLOCKED: need at least two documents")
        return

    train = []
    test = []

    for tokens in documents:
        split = int(len(tokens)*0.8)
        train.append(tokens[:split])
        test.append(tokens[split:])

    print("TRAIN_TOKENS:", sum(map(len,train)))
    print("HELD_OUT_TOKENS:", sum(map(len,test)))

    for depth in range(1,5):
        model = defaultdict(Counter)

        for tokens in train:
            for i in range(depth,len(tokens)):
                key = tuple(tokens[i-depth:i])
                model[key][tokens[i]] += 1

        predictions = {
            key: counts.most_common(1)[0][0]
            for key,counts in model.items()
        }

        tested = correct = covered = 0

        for tokens in test:
            for i in range(depth,len(tokens)):
                key = tuple(tokens[i-depth:i])
                predicted = predictions.get(key)

                tested += 1

                if predicted is not None:
                    covered += 1
                    correct += int(predicted == tokens[i])

        accuracy = correct/max(tested,1)
        coverage = covered/max(tested,1)

        with db:
            db.execute("""
                INSERT OR REPLACE INTO evaluations
                VALUES (?,?,?,?,?,?,?)
            """, (
                corpus_hash,depth,tested,correct,
                covered,accuracy,time.time()
            ))

        print(
            f"DEPTH={depth} "
            f"CONTEXTS={len(model)} "
            f"TESTED={tested} "
            f"CORRECT={correct} "
            f"ACCURACY={accuracy:.2%} "
            f"COVERAGE={coverage:.2%}",
            flush=True
        )

    last_hash = corpus_hash

print("=== OMNI LEVEL 3 WATCHER ===", flush=True)

try:
    while True:
        cycle += 1
        start = time.monotonic()

        print(f"\nWATCHER_CYCLE={cycle}", flush=True)

        try:
            evaluate()

            metrics = meta.execute("""
                SELECT track,records,
                       distinct_values,shared_values
                FROM track_metrics
            """).fetchall()

            with db:
                for track,n,unique,shared in metrics:
                    ratio = unique/max(n,1)

                    db.execute("""
                        INSERT OR REPLACE
                        INTO track_observations
                        VALUES (?,?,?,?,?,?)
                    """, (
                        track,n,unique,shared,
                        ratio,time.time()
                    ))

                    print(
                        f"TRACK={track:12} "
                        f"UNIQUENESS={ratio:.2%} "
                        f"SHARED_GROUPS={shared}",
                        flush=True
                    )

            best = db.execute("""
                SELECT depth,accuracy
                FROM evaluations
                WHERE corpus_hash=?
                ORDER BY accuracy DESC
                LIMIT 1
            """,(last_hash,)).fetchone()

            if best:
                print(
                    f"BEST_TESTED_DEPTH={best[0]} "
                    f"ACCURACY={best[1]:.2%}"
                )

        except sqlite3.Error as e:
            print("DATABASE RETRY:",e,flush=True)

        print(
            f"WATCHER_SECONDS={time.monotonic()-start:.3f}",
            flush=True
        )

        time.sleep(5)

except KeyboardInterrupt:
    print("WATCHER CHECKPOINT SAVED")
finally:
    db.close()
    meta.close()
