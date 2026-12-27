import sqlite3
import sys
import time
import uuid

db = sqlite3.connect("build_registry.db")

db.execute("""
CREATE TABLE IF NOT EXISTS builds(
    id TEXT PRIMARY KEY,
    idea TEXT NOT NULL,
    repository TEXT NOT NULL,
    status TEXT NOT NULL,
    created REAL,
    updated REAL
)
""")

def propose(idea,repository):

    existing = db.execute("""
    SELECT id FROM builds
    WHERE idea=? AND repository=?
    """,(idea,repository)).fetchone()

    if existing:
        return existing[0]

    ident = uuid.uuid4().hex[:12]

    db.execute("""
    INSERT INTO builds VALUES(?,?,?,?,?,?)
    """,(
        ident,idea,repository,
        "proposed",time.time(),time.time()
    ))

    db.commit()
    return ident

if len(sys.argv)>1 and sys.argv[1]=="propose":

    idea = " ".join(sys.argv[2:])

    if not idea.strip():
        sys.exit("Missing build idea")

    ident = propose(
        idea,"www-infinity4/QuantaPhi"
    )

    print("BUILD REGISTERED:",ident)

print("\n=== BUBBLES BUILD QUEUE ===")

for ident,idea,repo,status in db.execute("""
SELECT id,idea,repository,status
FROM builds ORDER BY created
"""):
    print("\nBUILD:",ident)
    print("IDEA:",idea)
    print("REPOSITORY:",repo)
    print("STATUS:",status)

print("\nINTEGRITY:",
    db.execute("PRAGMA quick_check").fetchone()[0])

db.close()
