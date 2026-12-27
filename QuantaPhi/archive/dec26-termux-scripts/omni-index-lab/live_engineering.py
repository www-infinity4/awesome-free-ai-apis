import sqlite3
import subprocess
import time
import json
import fcntl
import sys
import shutil
from pathlib import Path

HOME = Path.home()
LAB = HOME / "omni-index-lab"
REPO = HOME / "QuantaPhi"

db = sqlite3.connect(
    LAB / "engineering_iterations.db"
)

db.execute("""
CREATE TABLE IF NOT EXISTS iterations(
    id INTEGER PRIMARY KEY,
    cycle INTEGER,
    objective TEXT,
    operation TEXT,
    result INTEGER,
    seconds REAL,
    output TEXT,
    created REAL
)
""")

def say(message):
    print(
        time.strftime("%H:%M:%S"),
        "BUBBLES |",message,
        flush=True
    )

def execute(cycle,objective,operation,
            command,cwd,limit=600):

    say("OBJECTIVE: "+objective)
    say("OPERATION: "+operation)
    say("EXECUTING: "+" ".join(command))

    start = time.monotonic()
    output = []

    try:
        import tempfile

        with tempfile.TemporaryFile(
            mode="w+t"
        ) as log:

            process = subprocess.Popen(
                command,
                cwd=cwd,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True
            )

            position = 0

            while process.poll() is None:

                log.seek(position)
                chunk = log.read()
                position = log.tell()

                if chunk:
                    print(chunk,end="",flush=True)
                    output.append(chunk)
                    output = ["".join(output)[-16000:]]

                if time.monotonic()-start > limit:
                    import os
                    import signal

                    os.killpg(
                        process.pid,signal.SIGKILL
                    )
                    process.wait()
                    say("TIME LIMIT REACHED")
                    break

                time.sleep(.5)

            log.seek(position)
            chunk = log.read()

            if chunk:
                print(chunk,end="",flush=True)
                output.append(chunk)

            result = process.returncode

    except Exception as error:
        result = -1
        output.append(str(error))
        say(str(error))

    elapsed = time.monotonic()-start

    db.execute("""
    INSERT INTO iterations(
        cycle,objective,operation,
        result,seconds,output,created
    ) VALUES(?,?,?,?,?,?,?)
    """,(
        cycle,objective,operation,
        result,elapsed,
        "".join(output)[-16000:],
        time.time()
    ))

    db.commit()

    say(
        f"RESULT: {result} "
        f"TIME: {elapsed:.2f}s"
    )

    return result

def component(cycle,objective,file,*args):

    if not (LAB/file).is_file():
        say("MISSING COMPONENT: "+file)
        return -1

    return execute(
        cycle,objective,file,
        [sys.executable,"-u",file,*args],
        LAB
    )

def select_objective():

    try:
        with sqlite3.connect(
            LAB/"build_registry.db"
        ) as source:

            rows = source.execute("""
            SELECT issue,title,next_action
            FROM github_work
            WHERE state='OPEN'
            ORDER BY priority DESC
            """).fetchall()

        if rows:
            completed = db.execute("""
            SELECT objective,count(*)
            FROM iterations
            GROUP BY objective
            """).fetchall()

            visits = dict(completed)

            rows.sort(
                key=lambda row:visits.get(
                    str(row[0])+" "+row[1],0
                )
            )

            number,title,action = rows[0]

            return str(number)+" "+title,action

    except sqlite3.Error:
        pass

    return (
        "Avatar AI development",
        "Examine existing implementation"
    )

def cycle_work(cycle):

    say("================================")
    say("ENGINEERING ITERATION "+str(cycle))

    objective,action = select_objective()

    say("SELECTED: "+objective)
    say("NEXT ACTION: "+action)

    say("PHASE 1: Investigate")

    component(
        cycle,objective,
        "continual_research.py","180"
    )

    say("PHASE 2: Assimilate memory")

    component(
        cycle,objective,
        "brain_memory_reader.py"
    )

    component(
        cycle,objective,
        "reading_explorer.py"
    )

    say("PHASE 3: Develop associations")

    component(
        cycle,objective,
        "semantic_learning.py"
    )

    component(
        cycle,objective,
        "brain_material_indexxer.py"
    )

    say("PHASE 4: Examine dependencies")

    component(
        cycle,objective,
        "engineering_worker.py"
    )

    say("PHASE 5: Verify Avatar implementation")

    tests = [
        "test/avatar-ai-card.test.mjs",
        "test/avatar-ai-complete-me.test.mjs",
        "test/avatar-esp32.test.mjs"
    ]

    tests = [
        test for test in tests
        if (REPO/test).is_file()
    ]

    if tests:

        result = execute(
            cycle,objective,
            "Avatar regression tests",
            ["node","--test",*tests],
            REPO
        )

        if result == 0:
            say("TEST PROCESS PASSED")
        else:
            say("TEST FAILURE RETAINED FOR REPAIR")

    say("PHASE 6: Retain engineering outcomes")

    total = db.execute("""
    SELECT count(*) FROM iterations
    """).fetchone()[0]

    say("ENGINEERING RECEIPTS: "+str(total))

    say("DATABASE: "+db.execute(
        "PRAGMA quick_check"
    ).fetchone()[0])

    say("CODE GENERATION: NOT CONNECTED")
    say("ITERATION CHECKPOINT SAVED")

with open(LAB/"live_engineering.lock","w") as lock:

    try:
        fcntl.flock(
            lock,fcntl.LOCK_EX|fcntl.LOCK_NB
        )
    except BlockingIOError:
        sys.exit("Already running")

    say("LIVE ENGINEERING ONLINE")

    end = time.monotonic()+28800
    cycle = 0

    while time.monotonic()<end:

        if shutil.disk_usage(HOME).free < 2**31:
            say("STOP: LOW STORAGE")
            break

        cycle += 1

        try:
            cycle_work(cycle)
        except Exception as error:
            say("ITERATION ERROR: "+str(error))

        say("NEXT ITERATION IN 120 SECONDS")
        time.sleep(120)

    say("SESSION COMPLETE")

db.close()
