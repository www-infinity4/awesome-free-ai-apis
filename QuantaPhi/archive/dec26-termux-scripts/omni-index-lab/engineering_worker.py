import sqlite3
import subprocess
import hashlib
import re
import time
import sys
import fcntl
from pathlib import Path

HOME = Path.home()

ROOTS = [
    HOME / "QuantaPhi",
    HOME / "quantaphi",
    HOME / "BubblesOS",
    HOME / "omni-index-lab"
]

db = sqlite3.connect("build_registry.db")

db.execute("""
CREATE TABLE IF NOT EXISTS engineering_tasks(
    id TEXT PRIMARY KEY,
    repository TEXT,
    path TEXT,
    line INTEGER,
    observation TEXT,
    priority INTEGER,
    status TEXT
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS dependencies(
    repository TEXT,
    path TEXT,
    dependency TEXT,
    PRIMARY KEY(repository,path,dependency)
)
""")

PATTERN = re.compile(
    r"\b(TODO|FIXME|NotImplementedError)\b",
    re.I
)

BLOCKED = re.compile(
    r"secret|credential|password|token|"
    r"wallet|private|\.env|node_modules",
    re.I
)

EXTENSIONS = {
    ".py",".js",".ts",".tsx",".java",
    ".kt",".md",".rs",".go",".cpp"
}

def inspect(root):

    if not root.is_dir():
        return

    result = subprocess.run(
        ["git","ls-files","-z"],
        cwd=root,
        capture_output=True,
        timeout=30
    )

    if result.returncode:
        print("NOT A GIT WORKSPACE:",root)
        return

    files = result.stdout.decode(
        errors="replace"
    ).split("\0")

    discovered = 0

    for name in files:

        if not name or BLOCKED.search(name):
            continue

        path = root / name

        if path.suffix not in EXTENSIONS:
            continue

        try:
            if path.is_symlink():
                continue

            if not path.resolve().is_relative_to(
                root.resolve()
            ):
                continue

            if path.stat().st_size > 300000:
                continue

            text = path.read_text(errors="replace")

        except OSError:
            continue

        for number,line in enumerate(
            text.splitlines(),1
        ):

            if BLOCKED.search(line):
                continue

            if PATTERN.search(line):

                priority = 5

                if "avatar" in name.lower():
                    priority = 10

                ident = hashlib.sha256(
                    (str(root)+name+line.strip()).encode()
                ).hexdigest()

                cursor = db.execute("""
                INSERT OR IGNORE
                INTO engineering_tasks
                VALUES(?,?,?,?,?,?,?)
                """,(
                    ident,str(root),name,number,
                    line.strip()[:500],
                    priority,"investigate"
                ))

                discovered += cursor.rowcount

            if path.suffix == ".py":

                match = re.match(
                    r"\s*(?:from|import)\s+"
                    r"([a-zA-Z_][\w.]*)",
                    line
                )

                if match:
                    db.execute("""
                    INSERT OR IGNORE
                    INTO dependencies
                    VALUES(?,?,?)
                    """,(
                        str(root),name,match.group(1)
                    ))

        db.commit()

    print("REPOSITORY:",root.name)
    print("NEW ENGINEERING TASKS:",discovered)

def report():

    print("\n=== ENGINEERING PRIORITIES ===")

    for repo,path,line,observation in db.execute("""
        SELECT repository,path,line,observation
        FROM engineering_tasks
        WHERE status='investigate'
        ORDER BY priority DESC
        LIMIT 15
    """):

        print("\nREPOSITORY:",repo)
        print("FILE:",path)
        print("LINE:",line)
        print("OBSERVATION:",observation)

    print("\nTOTAL TASKS:",db.execute(
        "SELECT count(*) FROM engineering_tasks"
    ).fetchone()[0])

    print("DEPENDENCIES:",db.execute(
        "SELECT count(*) FROM dependencies"
    ).fetchone()[0])

    print("INTEGRITY:",db.execute(
        "PRAGMA quick_check"
    ).fetchone()[0])

with open("engineering_worker.lock","w") as lock:

    try:
        fcntl.flock(
            lock,fcntl.LOCK_EX|fcntl.LOCK_NB
        )
    except BlockingIOError:
        sys.exit("Engineering worker already running")

    start = time.monotonic()

    for root in ROOTS:
        inspect(root)

    report()

    print("SECONDS:",round(
        time.monotonic()-start,2
    ))

    print("SOURCE FILES MODIFIED: 0")

db.close()
