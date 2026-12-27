import tempfile
import subprocess
import pathlib
import sys
import time

import atomic_memory as a

WORKERS = 8
RECORDS = 12500
BATCH = 500

worker = """
import sys
import atomic_memory as a

a.DATABASE = sys.argv[1]

worker = int(sys.argv[2])
records = int(sys.argv[3])
batch = int(sys.argv[4])

base = worker * records
committed = 0

for offset in range(0,records,batch):

    count,head = a.commit([
        (base+i,f"Worker {worker} memory {i}")
        for i in range(
            offset,min(offset+batch,records)
        )
    ])

    committed += count

assert committed==records

print(
    f"WORKER {worker}: "
    f"{committed} COMMITTED"
)
"""

with tempfile.TemporaryDirectory() as lab:

    a.DATABASE = str(
        pathlib.Path(lab)/"concurrent.db"
    )

    db = a.connect()
    db.close()

    processes = []
    start = time.perf_counter()

    try:
        for i in range(WORKERS):

            p = subprocess.Popen(
                [
                    sys.executable,"-c",
                    worker,a.DATABASE,
                    str(i),str(RECORDS),
                    str(BATCH)
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )

            processes.append(p)

        for p in processes:

            out,err = p.communicate(timeout=120)

            print(out.strip())

            if p.returncode!=0:
                raise RuntimeError(err)

    finally:
        for p in processes:
            if p.poll() is None:
                p.kill()
                p.wait()

    elapsed = time.perf_counter()-start

    result = a.audit()

    assert result["verified"]==WORKERS*RECORDS
    assert result["integrity"]=="ok"

    db = a.connect()

    try:
        for w in range(WORKERS):

            count = db.execute(
                """
                SELECT COUNT(*) FROM memory
                WHERE number>=? AND number<?
                """,
                (w*RECORDS,(w+1)*RECORDS)
            ).fetchone()[0]

            assert count==RECORDS

    finally:
        db.close()

    print("PASS: ALL WRITERS COMPLETED")
    print("PASS: ALL MEMORY RANGES VERIFIED")
    print("PASS: SHARED JOURNAL CONSISTENT")
    print("WORKERS:",WORKERS)
    print("TOTAL MEMORIES:",result["verified"])
    print("WRITE SECONDS:",round(elapsed,4))
    print("WRITES PER SECOND:",
          round(result["verified"]/elapsed,2))
    print("MASTER AUDIT:",result)
    print("VERDICT: PASS")
