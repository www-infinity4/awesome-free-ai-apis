import sqlite3
import time
import hashlib
import fcntl
from pathlib import Path

ROOT = Path.home() / "omni-index-lab"

lock = open(ROOT / "meta.lock", "a")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)

source = sqlite3.connect(
    (ROOT / "laboratory.db").as_uri() + "?mode=ro",
    uri=True,
    timeout=30
)

meta = sqlite3.connect(ROOT / "meta.db", timeout=30)
meta.execute("PRAGMA journal_mode=WAL")

meta.executescript("""
CREATE TABLE IF NOT EXISTS signatures (
    signature TEXT PRIMARY KEY,
    track TEXT,
    value TEXT,
    members INTEGER
);
CREATE TABLE IF NOT EXISTS associations (
    signature TEXT,
    word TEXT,
    PRIMARY KEY(signature,word)
);
CREATE TABLE IF NOT EXISTS track_metrics (
    track TEXT PRIMARY KEY,
    records INTEGER,
    distinct_values INTEGER,
    shared_values INTEGER
);
""")

cycle = 0

print("=== OMNI LEVEL 2 META-INDEX ===", flush=True)

try:
    while True:
        cycle += 1
        start = time.monotonic()

        try:
            source.execute("BEGIN")

            groups = source.execute("""
                SELECT track,value,COUNT(*)
                FROM tracks
                GROUP BY track,value
            """).fetchall()

            added = 0
            shared = 0

            with meta:
                for track,value,count in groups:
                    signature = hashlib.sha256(
                        (track + "|" + value).encode()
                    ).hexdigest()

                    previous = meta.execute("""
                        SELECT members FROM signatures
                        WHERE signature=?
                    """, (signature,)).fetchone()

                    if count > 1:
                        shared += 1

                    if previous and previous[0] == count:
                        continue

                    meta.execute("""
                        INSERT INTO signatures VALUES (?,?,?,?)
                        ON CONFLICT(signature)
                        DO UPDATE SET members=excluded.members
                    """, (signature,track,value,count))

                    members = source.execute("""
                        SELECT word FROM tracks
                        WHERE track=? AND value=?
                    """, (track,value)).fetchall()

                    before = meta.total_changes

                    meta.executemany("""
                        INSERT OR IGNORE INTO associations
                        VALUES (?,?)
                    """, [
                        (signature,w[0]) for w in members
                    ])

                    added += meta.total_changes - before

                metrics = source.execute("""
                    SELECT track,
                           SUM(n),
                           COUNT(*),
                           SUM(CASE WHEN n>1 THEN 1 ELSE 0 END)
                    FROM (
                        SELECT track,value,COUNT(*) AS n
                        FROM tracks
                        GROUP BY track,value
                    )
                    GROUP BY track
                """).fetchall()

                meta.executemany("""
                    INSERT OR REPLACE INTO track_metrics
                    VALUES (?,?,?,?)
                """, metrics)

            source.commit()

            print(
                f"META_CYCLE={cycle} "
                f"SIGNATURES={len(groups)} "
                f"SHARED={shared} "
                f"NEW_LINKS={added} "
                f"SECONDS={time.monotonic()-start:.3f}",
                flush=True
            )

            for track,records,distinct,overlap in metrics:
                print(
                    f"TRACK={track:12} "
                    f"RECORDS={records:7} "
                    f"UNIQUE={distinct:7} "
                    f"SHARED={overlap:7}",
                    flush=True
                )

            examples = meta.execute("""
                SELECT track,value,members
                FROM signatures
                WHERE members BETWEEN 2 AND 8
                  AND track IN ('frequency','sequence')
                ORDER BY RANDOM()
                LIMIT 3
            """).fetchall()

            for track,value,count in examples:
                print(
                    "DISCOVERED:",
                    track, repr(value[:100]),
                    "MEMBERS:", count,
                    flush=True
                )

        except sqlite3.Error as e:
            source.rollback()
            print("DATABASE RETRY:", e, flush=True)

        time.sleep(3)

except KeyboardInterrupt:
    print("META CHECKPOINT SAVED")
finally:
    source.close()
    meta.close()
