# SINGLE_WORKER_LOCK
import fcntl
from pathlib import Path as LockPath

_lock = open(
    LockPath.home() / "omni-index-lab" / "worker.lock",
    "a"
)

try:
    fcntl.flock(
        _lock,
        fcntl.LOCK_EX | fcntl.LOCK_NB
    )
except BlockingIOError:
    print("Another Omni worker is running", flush=True)
    raise SystemExit(75)

import sqlite3
import pathlib
import re
import time
import random
import hashlib
from collections import Counter

ROOT = pathlib.Path.home() / "omni-index-lab"
DB = sqlite3.connect(ROOT / "laboratory.db")
DB.execute("PRAGMA journal_mode=WAL")
DB.execute("PRAGMA busy_timeout=30000")

DB.executescript("""
CREATE TABLE IF NOT EXISTS documents (
    hash TEXT PRIMARY KEY,
    path TEXT
);
CREATE TABLE IF NOT EXISTS words (
    word TEXT PRIMARY KEY,
    frequency INTEGER
);
CREATE TABLE IF NOT EXISTS tracks (
    word TEXT,
    track TEXT,
    value TEXT,
    PRIMARY KEY(word, track)
);
CREATE TABLE IF NOT EXISTS transitions (
    context TEXT,
    next_word TEXT,
    weight INTEGER,
    PRIMARY KEY(context, next_word)
);
CREATE TABLE IF NOT EXISTS experiments (
    id INTEGER PRIMARY KEY,
    output TEXT UNIQUE,
    created REAL
);
""")

def index_word(word):
    tracks = {
        "alphabet": word,
        "numeric": ",".join(str(ord(c)) for c in word),
        "reverse": word[::-1],
        "length": str(len(word)),
        "frequency": str(sorted(Counter(word).items())),
        "sequence": "|".join(word[i:i+2]
                             for i in range(len(word)-1)),
        "position": str(list(enumerate(word))),
        "symbols": "".join(c for c in word if not c.isalnum())
    }

    DB.executemany(
        "INSERT OR IGNORE INTO tracks VALUES (?,?,?)",
        [(word, k, v) for k, v in tracks.items()]
    )

def ingest(path):
    if path.stat().st_size > 2000000:
        return 0

    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()

    if DB.execute(
        "SELECT 1 FROM documents WHERE hash=?",
        (digest,)
    ).fetchone():
        return 0

    tokens = re.findall(
        r"\w+|[^\w\s]",
        raw.decode("utf-8", errors="replace").lower()
    )

    with DB:
        claim = DB.execute(
            "INSERT OR IGNORE INTO documents VALUES (?,?)",
            (digest, str(path))
        )
        if claim.rowcount == 0:
            return 0

        for word, count in Counter(tokens).items():
            DB.execute("""
                INSERT INTO words VALUES (?,?)
                ON CONFLICT(word) DO UPDATE SET
                frequency=frequency+excluded.frequency
            """, (word, count))
            index_word(word)

        for depth in (1, 2, 3, 4):
            pairs = Counter(
                (" ".join(tokens[i-depth:i]), tokens[i])
                for i in range(depth, len(tokens))
            )
            DB.executemany("""
                INSERT INTO transitions VALUES (?,?,?)
                ON CONFLICT(context,next_word)
                DO UPDATE SET weight=weight+excluded.weight
            """, [(a,b,n) for (a,b),n in pairs.items()])



    return len(tokens)

def experiment():
    seed = DB.execute("""
        SELECT word FROM words
        WHERE length(word)>3
        ORDER BY RANDOM() LIMIT 1
    """).fetchone()

    if not seed:
        return None

    output = [seed[0]]

    for _ in range(79):
        options = []

        for depth in range(min(4,len(output)),0,-1):
            context = " ".join(output[-depth:])
            options = DB.execute("""
                SELECT next_word,weight FROM transitions
                WHERE context=?
            """, (context,)).fetchall()

            if options:
                break

        if not options:
            break

        output.append(random.choices(
            [x[0] for x in options],
            weights=[x[1] for x in options]
        )[0])

    result = " ".join(output)

    if len(output) >= 5:
        with DB:
            DB.execute("""
                INSERT OR IGNORE INTO experiments(output,created)
                VALUES (?,?)
            """, (result,time.time()))
        return result

cycle = 0

print("OMNI LAB STARTED", flush=True)

try:
    while True:
        cycle += 1
        learned = 0

        for path in (ROOT / "corpus").rglob("*"):
            if path.is_file() and path.suffix.lower() in (
                ".txt", ".md", ".json", ".csv"
            ):
                try:
                    learned += ingest(path)
                except OSError:
                    continue

        result = experiment()

        counts = [
            DB.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]
            for table in (
                "documents", "words", "tracks",
                "transitions", "experiments"
            )
        ]

        print(
            f"CYCLE={cycle} NEW_TOKENS={learned} "
            f"DOCS={counts[0]} WORDS={counts[1]} "
            f"TRACKS={counts[2]} LINKS={counts[3]} "
            f"EXPERIMENTS={counts[4]}",
            flush=True
        )

        if result:
            print("GENERATED:", result, flush=True)

        time.sleep(1)

except KeyboardInterrupt:
    print("STOPPED: progress saved")
finally:
    DB.close()
