from comprehension_memory import understand
import sqlite3
import re
import time
from datetime import datetime
from collections import Counter

db = sqlite3.connect("logic.db")
db.execute("PRAGMA busy_timeout=5000")

db.execute("""
CREATE TABLE IF NOT EXISTS brain_dialogue (
    id INTEGER PRIMARY KEY,
    question TEXT,
    answer TEXT,
    subjects TEXT,
    created REAL
)
""")
db.commit()

OPS = {
    "what":"definition",
    "who":"identity",
    "when":"time",
    "where":"location",
    "why":"reason",
    "how":"mechanism",
    "which":"selection"
}

STOP = set("""
a an the is are was were be been
to of in on for from with and or
does do did it this that they
what who when where why how which
""".split())

previous = []

def normalize(text):
    return " ".join(
        re.findall(r"\w+",text.lower())
    )

def words(text):
    return set(normalize(text).split())-STOP

def identify(text):
    query = " "+normalize(text)+" "

    subjects = [
        s for s, in db.execute(
            "SELECT DISTINCT subject FROM facts"
        )
        if s not in OPS
    ]

    subjects.sort(key=len,reverse=True)
    found = []

    for subject in subjects:
        term = " "+normalize(subject)+" "

        if term in query:
            found.append(subject)
            query = query.replace(term," ")

    return found

def classify(text):
    q = normalize(text)

    for op,meaning in OPS.items():
        if q.startswith(op+" "):
            return meaning

    if q.startswith(("explain ","describe ")):
        return "mechanism"

    if q.startswith(("take me to ","go to ")):
        return "destination"

    return "definition"

def relations(subject):
    return db.execute("""
        SELECT relation,object
        FROM facts WHERE subject=?
    """,(subject,)).fetchall()

def categories(subject):
    return [
        r[0] for r in db.execute("""
            WITH RECURSIVE chain(object) AS (
                SELECT object FROM facts
                WHERE subject=? AND relation='is_a'
                UNION
                SELECT f.object
                FROM facts f JOIN chain c
                ON f.subject=c.object
                WHERE f.relation='is_a'
            )
            SELECT object FROM chain
        """,(subject,))
    ]

def document_evidence(question):
    q = words(question)
    ranked = []

    for dimension,text in db.execute("""
        SELECT DISTINCT dimension,evidence
        FROM reason_evidence
    """):
        overlap = len(q & words(text))

        if overlap >= 2:
            ranked.append(
                (overlap,dimension,text)
            )

    ranked.sort(reverse=True)

    return ranked[:3]

def objectives():
    rows = db.execute("""
        SELECT purpose,evidence_count
        FROM discovered_purposes
        ORDER BY evidence_count DESC
        LIMIT 8
    """).fetchall()

    return [
        "- "+purpose
        for purpose,count in rows
    ]


import experimental_brain


import computational_brain

def construct(question):
    computed = computational_brain.answer(
        question
    )

    if computed:
        return computed,[]

    experimental = experimental_brain.answer(
        question
    )

    if experimental:
        return experimental,[]

    global previous

    mode = classify(question)
    found = identify(question)

    if not found and re.search(
        r"\b(it|this|that|they)\b",
        question.lower()
    ):
        found = previous

    q = normalize(question)

    if q in (
        "what are our objectives",
        "what is our purpose",
        "show project objectives"
    ):
        return (
            "Discovered project objectives "
            "(unverified):\n"
            +"\n".join(objectives()),
            []
        )

    if found:
        previous = found

    priorities = {
        "definition":[
            "function","is_a","equals",
            "describes","represents","output",
            "binary","hexadecimal","sum",
            "carry_out","maximum","has_base",
            "measures","stores"
        ],
        "mechanism":[
            "function","uses","requires",
            "contains","controls","produces",
            "accepts","coordinates","performs",
            "uses_order","time_complexity"
        ],
        "reason":[
            "purpose","explains","causes",
            "requires","supports","function",
            "prevents","limits"
        ],
        "identity":["identity","is_a"],
        "time":["scheduled_at","occurs_at"],
        "location":["located_at","destination"],
        "selection":["option","is_a"]
    }

    wanted = priorities.get(mode,[])
    output = []

    for subject in found[:5]:

        rows = relations(subject)

        selected = sorted(
            [r for r in rows if r[0] in wanted],
            key=lambda r:wanted.index(r[0])
        )

        if not selected:
            continue

        output.append(subject.capitalize()+":")

        for relation,obj in selected[:6]:
            if relation == "function":
                output.append(
                    "It "+obj+"."
                )
            elif relation == "is_a":
                output.append(
                    "Category: "+obj+"."
                )
            else:
                output.append(
                    relation.replace("_"," ")
                    .capitalize()+": "+obj+"."
                )

        if mode == "definition":
            inherited = categories(subject)

            if inherited:
                output.append(
                    "Classification: "
                    +", ".join(inherited)
                )

    evidence = document_evidence(question)

    if evidence:
        output.append(
            "\nRelated document evidence "
            "(unverified):"
        )

        for score,dimension,text in evidence:
            output.append(
                dimension+": "+text
            )

    if not output:
        output.append(
            "I do not have sufficient "
            "knowledge to answer that yet."
        )

    return "\n".join(output),found

def respond(question):
    start = time.monotonic()

    answer,found = construct(question)

    with db:
        db.execute("""
            INSERT INTO brain_dialogue
            (question,answer,subjects,created)
            VALUES (?,?,?,?)
        """,(
            question,answer,
            ", ".join(found),time.time()
        ))

    print("\n"+answer)

    print("\nREASONING_MS:",
          round(
              (time.monotonic()-start)*1000,2
          ))

def status():
    for table in (
        "facts",
        "learning_documents",
        "reason_evidence",
        "discovered_purposes",
        "brain_dialogue"
    ):
        count = db.execute(
            "SELECT COUNT(*) FROM "+table
        ).fetchone()[0]

        print(table.upper(),count)

print("=== BUBBLES UNIFIED BRAIN ===")
print("LOCAL TIME:",datetime.now())
print("/status  /test  /exit")
status()


import os
import sys
import select
import hashlib

def receive():
    print("\nBUBBLES > ",end="",flush=True)

    data = os.read(sys.stdin.fileno(),65536)

    if not data:
        raise EOFError

    while select.select(
        [sys.stdin],[],[],0.85
    )[0]:
        part = os.read(
            sys.stdin.fileno(),65536
        )
        if not part:
            break
        data += part

    return data.decode(
        "utf-8",errors="replace"
    ).strip()

def retain_document(text):
    digest = hashlib.sha256(
        text.encode()
    ).hexdigest()

    topics = identify(
        re.sub(r"https?://[^\\s<>]+"," ",text)
    )

    with db:
        result = db.execute("""
            INSERT OR IGNORE INTO learning_documents
            (digest,content,topics,status,created)
            VALUES (?,?,?,?,?)
        """,(
            digest,text,
            ", ".join(topics),
            "unverified",
            time.time()
        ))

    print("DOCUMENT RETAINED")
    print("CHARACTERS:",len(text))
    print("NEW DOCUMENT:",bool(result.rowcount))
    print("TOPICS:",", ".join(topics[:12]))
    print("Original symbols preserved.")

while True:
    try:
        q = receive()

        # LIVE_LEARNING_BRIDGE_V1
        from learning_interface import handle
        learning_result = None
        if "\n" not in q:
            learning_result = handle(q)
        if learning_result is not None:
            print("Bubbles>",learning_result)
            continue
        category = understand(q)
        print("INPUT TYPE:",category)
        if category in ("DOCUMENT","CODE"):
            retain_document(q)
            continue


        if q == "/exit":
            break

        if q == "/status":
            status()
            continue

        if q == "/test":
            for question in (
                "What is an and gate?",
                "How does binary search work?",
                "What is integer 42?",
                "How does a register work?",
                "What are our objectives?"
            ):
                print("\nTEST:",question)
                respond(question)

            continue

        if q:
            respond(q)

    except (EOFError,KeyboardInterrupt):
        break

db.close()
