import sqlite3
import subprocess
import sys
import time
import fcntl
from pathlib import Path

lock = open("learning_cycle.lock","a")

try:
    fcntl.flock(
        lock,
        fcntl.LOCK_EX | fcntl.LOCK_NB
    )
except BlockingIOError:
    print("Learning cycle already running.")
    raise SystemExit(0)

db = sqlite3.connect("learning_cycles.db")

db.execute("""
CREATE TABLE IF NOT EXISTS executions (
    cycle INTEGER,
    component TEXT,
    exit_code INTEGER,
    elapsed REAL,
    output TEXT
)
""")

cycle = time.time_ns()
start = time.monotonic()

components = [
    "reason_indexxer.py",
    "discover_purpose.py",
    "omni_lab.py",
    "recursive_memory.py",
    "awaken_indexxer.py"
]

for component in components:

    if not Path(component).exists():
        print("MISSING:",component)
        continue

    began = time.monotonic()

    try:
        result = subprocess.run(
            [sys.executable,component],
            capture_output=True,
            text=True,
            timeout=60
        )

        code = result.returncode
        output = result.stdout + result.stderr

    except subprocess.TimeoutExpired:
        code = 124
        output = "Execution timed out."

    elapsed = time.monotonic()-began

    with db:
        db.execute("""
            INSERT INTO executions
            VALUES (?,?,?,?,?)
        """,(
            cycle,component,code,
            elapsed,output
        ))

    print("\nCOMPONENT:",component)
    print("EXIT:",code)
    print("SECONDS:",round(elapsed,3))

    for line in output.splitlines()[-8:]:
        print(line)

    if code != 0:
        print("CYCLE STOPPED")
        break

print("\n=== LEARNING CYCLE RECEIPT ===")
print("CYCLE:",cycle)
print("TOTAL_SECONDS:",
      round(time.monotonic()-start,3))

print("INTEGRITY:",
      db.execute("PRAGMA quick_check")
      .fetchone()[0])

db.close()
lock.close()
