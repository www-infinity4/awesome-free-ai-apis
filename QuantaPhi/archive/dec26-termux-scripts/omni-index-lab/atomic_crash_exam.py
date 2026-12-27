import tempfile
import subprocess
import pathlib
import sys
import time

import atomic_memory as a

with tempfile.TemporaryDirectory() as lab:

    a.DATABASE = str(
        pathlib.Path(lab)/"crash_test.db"
    )

    start = time.perf_counter()

    a.commit([
        (i,f"Verified memory {i}")
        for i in range(10000)
    ])

    trusted = a.audit()

    worker = """
import sys
import os
import hashlib
import atomic_memory as a

a.DATABASE = sys.argv[1]

db = a.connect()
db.execute("BEGIN IMMEDIATE")

previous = db.execute(
    "SELECT fingerprint FROM journal "
    "ORDER BY sequence DESC LIMIT 1"
).fetchone()[0]

for i in range(10000,15000):

    content = f"Unfinished memory {i}".encode()
    digest = hashlib.sha256(content).hexdigest()

    current = a.fingerprint(previous,i,digest)

    db.execute(
        "INSERT INTO memory VALUES(?,?,?,?)",
        (i,a.address(i),content,digest)
    )

    db.execute(
        "INSERT INTO journal "
        "(number,digest,previous,fingerprint,created) "
        "VALUES(?,?,?,?,?)",
        (i,digest,previous,current,0)
    )

    previous = current

print("UNCOMMITTED RECORDS: 5000",flush=True)

os._exit(77)
"""

    result = subprocess.run(
        [
            sys.executable,"-c",
            worker,a.DATABASE
        ],
        capture_output=True,
        text=True,
        timeout=60
    )

    print(result.stdout.strip())

    assert result.returncode==77

    print("PASS: TEST PROCESS TERMINATED")

    recovered = a.audit()

    assert recovered==trusted

    print("PASS: UNCOMMITTED MEMORY DISCARDED")
    print("PASS: ORIGINAL JOURNAL PRESERVED")
    print("RECOVERED RECORDS:",recovered["verified"])

    a.commit([
        (10000,"Memory after recovery")
    ])

    final = a.audit()

    assert final["verified"]==10001
    assert final["integrity"]=="ok"

    print("PASS: CONTINUED AFTER CRASH")
    print("FINAL AUDIT:",final)
    print("SECONDS:",round(
        time.perf_counter()-start,4
    ))
    print("VERDICT: PASS")
