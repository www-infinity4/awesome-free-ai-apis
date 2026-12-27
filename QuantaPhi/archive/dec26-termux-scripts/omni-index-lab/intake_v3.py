import os
import sys
import re
import time
import select
import sqlite3
import hashlib
from collections import Counter

db = sqlite3.connect("logic.db")

db.execute("""
CREATE TABLE IF NOT EXISTS learning_documents (
    digest TEXT PRIMARY KEY,
    content TEXT NOT NULL,
    topics TEXT,
    status TEXT,
    created REAL
)
""")

db.commit()

OPS = (
    "how many","how much","how long",
    "who","what","when","where",
    "why","how","which"
)

def normalize(text):
    return " ".join(
        re.findall(r"\w+",text.lower())
    )

def clean(text):
    return re.sub(
        r"https?://[^\s<>]+",
        " ",text
    )

subjects = [
    s for (s,) in db.execute(
        "SELECT DISTINCT subject FROM facts"
    )
    if s not in OPS
]

subjects.sort(key=len,reverse=True)

def identify(text):
    q = " "+normalize(clean(text))+" "
    found = Counter()

    for s in subjects:
        term = " "+normalize(s)+" "
        count = q.count(term)

        if count:
            found[s] = count
            q = q.replace(term," ")

    return found

def receive():
    print("\nBUBBLES > ",end="",flush=True)

    data = os.read(sys.stdin.fileno(),65536)

    if not data:
        raise EOFError

    while select.select(
        [sys.stdin],[],[],0.65
    )[0]:
        more = os.read(
            sys.stdin.fileno(),65536
        )

        if not more:
            break

        data += more

    return data.decode(
        "utf-8",errors="replace"
    ).strip()

def classify(text):
    q = normalize(text)

    if len(text)>350 or text.count("\n")>2:
        return "DOCUMENT"

    for op in OPS:
        if q.startswith(op+" "):
            return op.upper()

    if q.startswith(("take me to ","go to ")):
        return "DESTINATION"

    if q.startswith(("build ","create ","make ")):
        return "TASK"

    if text.endswith("?"):
        return "QUESTION"

    return "STATEMENT"

def retain(text,topics):
    digest = hashlib.sha256(
        text.encode()
    ).hexdigest()

    with db:
        result = db.execute("""
            INSERT OR IGNORE
            INTO learning_documents
            VALUES (?,?,?,?,?)
        """,(
            digest,text,
            ", ".join(topics),
            "unverified",
            time.time()
        ))

    return result.rowcount

def answer(text,mode):
    found = identify(text)

    if not found:
        print("No confirmed subject identified.")
        return

    for subject,count in found.most_common(5):
        rows = db.execute("""
            SELECT relation,object
            FROM facts
            WHERE subject=?
        """,(subject,)).fetchall()

        print("\n"+subject.upper())

        preferred = {
            "WHAT":(
                "function","is_a","equals",
                "output","binary","hexadecimal",
                "sum","carry_out","has_base"
            ),
            "HOW":(
                "function","uses","requires",
                "contains","produces","controls"
            ),
            "WHY":(
                "purpose","causes","requires",
                "supports","occurs_when"
            ),
            "WHO":("identity","is_a"),
            "WHEN":("scheduled_at","occurs_at"),
            "WHERE":("located_at","destination")
        }.get(mode,())

        selected = [
            (r,o) for r,o in rows
            if r in preferred
        ]

        if not selected:
            print("Related knowledge only:")
            selected = rows[:5]

        for relation,obj in selected:
            print(
                relation.replace("_"," ")+":",
                obj
            )

print("BUBBLES INTELLIGENT INTAKE V3")
print("Paste questions or complete documents.")
print("/exit to close")

while True:
    try:
        text = receive()

        if text == "/exit":
            break

        if not text:
            continue

        start = time.monotonic()
        mode = classify(text)

        print("INPUT TYPE:",mode)

        if mode == "DOCUMENT":
            found = identify(text)
            topics = [
                s for s,n in
                found.most_common(12)
            ]

            saved = retain(text,topics)

            print("DOCUMENT CHARACTERS:",len(text))
            print("NEW DOCUMENT:",bool(saved))
            print("TOPICS:",", ".join(topics))
            print("STATUS: retained for verification")
            print("No claims accepted automatically.")

        else:
            answer(text,mode)

        print("PROCESSING_MS:",
              round((time.monotonic()-start)*1000,2))

    except (EOFError,KeyboardInterrupt):
        break

db.close()
