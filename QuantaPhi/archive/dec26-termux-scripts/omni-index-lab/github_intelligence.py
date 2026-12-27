import sqlite3
import subprocess
import json
import re
import time
from pathlib import Path

REPO = "www-infinity4/QuantaPhi"

ROOT = Path.home() / "QuantaPhi"

db = sqlite3.connect("build_registry.db")

db.execute("""
CREATE TABLE IF NOT EXISTS github_work(
    issue INTEGER PRIMARY KEY,
    title TEXT,
    state TEXT,
    next_action TEXT,
    priority INTEGER,
    updated REAL
)
""")

ledger = (
    ROOT / "work/unfinished/INDEX.md"
).read_text()

tickets = {}

for line in ledger.splitlines():

    if not line.startswith("|"):
        continue

    fields = line.split("|")

    if len(fields) < 8:
        continue

    match = re.search(
        r"/issues/(\d+)",fields[2]
    )

    if not match:
        continue

    number = int(match.group(1))
    title = fields[1].strip()
    action = fields[-2].strip()

    priority = 5

    if "avatar" in title.lower():
        priority = 10
    elif "continuity builder" in title.lower():
        priority = 9
    elif "complete me" in title.lower():
        priority = 9
    elif "bubbles" in title.lower():
        priority = 8

    old = tickets.get(number)

    if not old or priority > old[2]:
        tickets[number] = (
            title,action,priority
        )

print("LEDGER ISSUES:",len(tickets))

ordered = sorted(
    tickets.items(),
    key=lambda x:-x[1][2]
)

for number,(title,action,priority) in ordered[:12]:

    print("\nINVESTIGATING:",number,title)

    try:
        result = subprocess.run(
            [
                "gh","issue","view",str(number),
                "--repo",REPO,
                "--json","state,title,url,updatedAt"
            ],
            capture_output=True,
            text=True,
            timeout=30
        )

        if result.returncode:
            print("GITHUB READ FAILED")
            continue

        issue = json.loads(result.stdout)

        state = issue["state"]

        db.execute("""
        INSERT OR REPLACE INTO github_work
        VALUES(?,?,?,?,?,?)
        """,(
            number,issue["title"],state,
            action,priority,time.time()
        ))

        db.commit()

        print("STATE:",state)
        print("LEDGER NEXT ACTION:",action)

    except Exception as e:
        print("ERROR:",str(e))

    time.sleep(2)

print("\n=== ACTIVE ENGINEERING QUEUE ===")

for number,title,action in db.execute("""
SELECT issue,title,next_action
FROM github_work
WHERE state='OPEN'
ORDER BY priority DESC
"""):

    print("\nISSUE:",number,title)
    print("NEXT:",action)

print("\nINTEGRITY:",db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()

print("GITHUB WRITES: 0")
print("PACKAGES INSTALLED: 0")
