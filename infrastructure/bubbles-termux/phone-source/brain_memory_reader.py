import sqlite3
import hashlib
import json
import time
import argparse
import fcntl
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--continuous",action="store_true")
args = parser.parse_args()

lock = open("brain_reader.lock","a")
# BUBBLES_LOCK_REPAIR_165
import time as _lock_time
for _attempt in range(20):
    try:
        fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
        break
    except BlockingIOError:
        _lock_time.sleep(0.25)
else:
    print('MEMORY READER: BUSY; retry on next assignment')
    raise SystemExit(75)

bank = sqlite3.connect("reading_intake.db",timeout=30)

bank.execute("""
CREATE TABLE IF NOT EXISTS brain_reading_receipts (
    digest TEXT PRIMARY KEY,
    database_name TEXT,
    table_name TEXT,
    created REAL
)
""")

SOURCES = {
    "logic.db": {
        "facts": ["subject","relation","object"],
        "derived_knowledge": [
            "subject","relation","object","proof"
        ],
        "brain_dialogue": ["question","answer"],
        "document_evidence": ["category","content"]
    },
    "atomic_memory.db": {
        "memory": ["number","content","digest"]
    },
    "omni_lab.db": {
        "results": ["job_id","content"]
    }
}

def read_cycle():
    added = 0

    for filename,tables in SOURCES.items():

        path = Path(filename).resolve()

        if not path.is_file():
            print("MISSING:",filename)
            continue

        source = sqlite3.connect(
            path.as_uri()+"?mode=ro",
            uri=True,timeout=15
        )

        try:
            for table,columns in tables.items():

                count = 0

                try:
                    rows = source.execute(
                        "SELECT "+",".join(columns)
                        +" FROM "+table
                    )

                    while True:
                        batch = rows.fetchmany(100)

                        if not batch:
                            break

                        with bank:
                            for row in batch:

                                values = [
                                    v.decode(
                                        "utf-8",
                                        errors="replace"
                                    )
                                    if isinstance(v,bytes)
                                    else v for v in row
                                ]

                                content = json.dumps(
                                    dict(zip(columns,values)),
                                    ensure_ascii=False
                                )

                                digest = hashlib.sha256(
                                    content.encode()
                                ).hexdigest()

                                cur = bank.execute("""
                                INSERT OR IGNORE INTO
                                brain_reading_receipts
                                VALUES (?,?,?,?)
                                """,(
                                    digest,filename,
                                    table,time.time()
                                ))

                                if not cur.rowcount:
                                    continue

                                bank.execute("""
                                INSERT OR IGNORE INTO
                                reading_queue
                                (digest,repository,path,
                                 content,status)
                                VALUES (?,?,?,?,?)
                                """,(
                                    digest,
                                    "BubblesBrain",
                                    filename+"/"+table,
                                    content,
                                    "unreviewed"
                                ))

                                count += 1

                        added += count
                        count = 0

                    print("READ:",filename,table,
                          flush=True)

                except sqlite3.Error as e:
                    print("TABLE ERROR:",table,e)

        finally:
            source.close()

    return added

try:
    while True:
        start = time.monotonic()
        added = read_cycle()

        print("\n=== BRAIN READING CHECKPOINT ===")
        print("NEW MEMORIES:",added)
        print("TOTAL READ:",bank.execute("""
            SELECT COUNT(*)
            FROM brain_reading_receipts
        """).fetchone()[0])

        print("SECONDS:",
              round(time.monotonic()-start,4))

        print("INTEGRITY:",bank.execute(
            "PRAGMA quick_check"
        ).fetchone()[0],flush=True)

        if not args.continuous:
            break

        time.sleep(5 if added else 60)

except KeyboardInterrupt:
    print("OWNER STOP: memories preserved")

finally:
    bank.close()
    lock.close()
