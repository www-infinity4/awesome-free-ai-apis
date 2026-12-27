import sqlite3
import re
import time
from collections import Counter

db = sqlite3.connect("logic.db")

db.execute("""
CREATE TABLE IF NOT EXISTS discovered_purposes (
    digest TEXT,
    purpose TEXT,
    evidence_count INTEGER,
    evidence TEXT,
    status TEXT,
    PRIMARY KEY(digest,purpose)
)
""")

STOP = set("""
a an the is are was were be been being
of in on at to for from by with as
and or but if it its this that these
those you your we our they their
can could would should must will
have has had do does did not no
what who when where why how
""".split())

patterns = [
    r"\b(?:goal|objective|purpose)\s+"
    r"(?:is|was|will be)\s+(?:to\s+)?(.+)",

    r"\b(?:in order to|so as to)\s+(.+)",

    r"\bso that\s+(.+)",

    r"\b(?:must|should|needs to)\s+(.+)",

    r"\b(?:designed|intended)\s+to\s+(.+)",

    r"\b(?:allows|enables)\s+(.+)"
]

def words(text):
    return set(
        re.findall(r"[a-z][a-z0-9_-]+",
                   text.lower())
    ) - STOP

def similarity(a,b):
    x,y = words(a),words(b)
    return len(x&y)/max(1,len(x|y))

def discover(text,evidence):
    candidates = {}

    sentences = re.split(
        r"\n+|(?<=[.!?])\s+",text
    )

    for sentence in sentences:
        sentence = sentence.strip()

        for pattern in patterns:
            match = re.search(
                pattern,sentence,re.I
            )

            if not match:
                continue

            purpose = match.group(1)
            purpose = purpose.strip(" .;:*")

            if len(words(purpose)) < 2:
                continue

            candidates.setdefault(
                purpose,set()
            ).add(sentence)

    for purpose,support in candidates.items():
        for sentence in evidence:
            if similarity(purpose,sentence)>=0.25:
                support.add(sentence)

    return sorted(
        candidates.items(),
        key=lambda x:len(x[1]),
        reverse=True
    )

# Discovery test: previously unseen objective

sample = """
The system must preserve local backups.
The program should verify backup integrity.
The purpose is to recover lost documents.
"""

test = discover(sample,[])

assert any(
    "recover lost documents" in p
    for p,e in test
)

print("PASS: unseen objective discovered")

start = time.monotonic()

documents = db.execute("""
    SELECT digest,content
    FROM learning_documents
""").fetchall()

total = 0

for digest,text in documents:

    evidence = [
        r[0] for r in db.execute("""
            SELECT DISTINCT evidence
            FROM reason_evidence
            WHERE digest=?
        """,(digest,))
    ]

    results = discover(text,evidence)

    print("\nDOCUMENT:",digest[:16])

    for purpose,support in results:
        print("\nCANDIDATE:",purpose)
        print("UNIQUE EVIDENCE:",len(support))

        for item in sorted(support):
            print(" -",item[:200])

        with db:
            db.execute("""
                INSERT INTO discovered_purposes
                VALUES (?,?,?,?,?)
                ON CONFLICT(digest,purpose)
                DO UPDATE SET
                    evidence_count=
                        excluded.evidence_count,
                    evidence=excluded.evidence
            """,(
                digest,
                purpose,
                len(support),
                "\n".join(sorted(support)),
                "candidate"
            ))

        total += 1

print("\nOBJECTIVES DISCOVERED:",total)
print("PROCESSING_MS:",
      round((time.monotonic()-start)*1000,2))

db.close()
