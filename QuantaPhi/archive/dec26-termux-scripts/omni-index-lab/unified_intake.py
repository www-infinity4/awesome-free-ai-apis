import hashlib
import sqlite3
import time
import re

from comprehension_memory import understand

DATABASE = "logic.db"

def classify(text):

    lines = text.splitlines()

    if len(lines)>=4 or len(text)>700:
        return "DOCUMENT"

    if re.search(
        r"(?m)^\s*(import |from .* import |def |class |cat >)",
        text
    ):
        return "CODE"

    return understand(text)

def retain(text,category):

    digest = hashlib.sha256(
        text.encode()
    ).hexdigest()

    db = sqlite3.connect(DATABASE)

    try:
        with db:

            db.execute("""
                CREATE TABLE IF NOT EXISTS unified_intake(
                    digest TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    category TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created REAL NOT NULL
                )
            """)

            cursor = db.execute("""
                INSERT OR IGNORE INTO unified_intake
                VALUES(?,?,?,?,?)
            """,(
                digest,text,category,
                "unverified",time.time()
            ))

            added = cursor.rowcount==1

        return {
            "digest":digest,
            "new":added,
            "characters":len(text),
            "lines":len(text.splitlines()),
            "category":category,
            "status":"unverified"
        }

    finally:
        db.close()
