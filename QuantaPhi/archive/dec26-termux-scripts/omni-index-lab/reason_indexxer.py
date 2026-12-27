import sqlite3
import re
import time
from collections import defaultdict

db = sqlite3.connect("logic.db")

db.execute("""
CREATE TABLE IF NOT EXISTS reason_evidence (
    digest TEXT,
    dimension TEXT,
    evidence TEXT,
    status TEXT,
    PRIMARY KEY(digest,dimension,evidence)
)
""")

patterns = {
    "WHO": [
        r"\bowner\b",
        r"\buser\b",
        r"\boperator\b",
        r"\bdeveloper\b"
    ],
    "WHAT": [
        r"\bcomponent\b",
        r"\bsystem\b",
        r"\bprogram\b",
        r"\bengine\b",
        r"\barchitecture\b"
    ],
    "WHEN": [
        r"\b20\d{2}\b",
        r"\bmilestone\b",
        r"\bbefore\b",
        r"\bafter\b",
        r"\bdeadline\b"
    ],
    "WHERE": [
        r"\blocal\b",
        r"\boffline\b",
        r"\bphone\b",
        r"\bunderneath\b",
        r"\bserver\b"
    ],
    "WHY": [
        r"\bpurpose\b",
        r"\bbecause\b",
        r"\bso that\b",
        r"\bwithout\b",
        r"\bgoal\b",
        r"\bobjective\b"
    ],
    "HOW": [
        r"\busing\b",
        r"\bthrough\b",
        r"\bmethod\b",
        r"\brule engine\b",
        r"\bpattern matching\b",
        r"\balgorithm\b"
    ],
    "REQUIREMENT": [
        r"\bmust\b",
        r"\bshould\b",
        r"\brequires?\b",
        r"\bmilestone\b"
    ],
    "CONSTRAINT": [
        r"\bno\b",
        r"\bzero\b",
        r"\bwithout\b",
        r"\bindependent\b",
        r"\bpermissions\b",
        r"\bsafety\b"
    ],
    "UNCERTAINTY": [
        r"\bproposal\b",
        r"\bnot yet\b",
        r"\bcould\b",
        r"\btheoretical\b",
        r"\bprediction\b"
    ]
}

def segments(text):
    text = re.sub(
        r"https?://[^\s<>]+"," ",text
    )

    return [
        s.strip(" *#-\t")
        for s in re.split(
            r"\n+|(?<=[.!?])\s+",text
        )
        if len(s.strip())>8
    ]

def investigate(text):
    evidence = defaultdict(list)

    for sentence in segments(text):
        for dimension,rules in patterns.items():
            if any(
                re.search(p,sentence,re.I)
                for p in rules
            ):
                evidence[dimension].append(
                    sentence
                )

    return evidence

documents = db.execute("""
    SELECT digest,content
    FROM learning_documents
""").fetchall()

start = time.monotonic()
total = 0

for digest,content in documents:
    result = investigate(content)

    print("\nDOCUMENT:",digest[:16])

    with db:
        for dimension,items in result.items():
            print("\n===",dimension,"===")

            for item in dict.fromkeys(items):
                claim = db.execute("""
                    INSERT OR IGNORE
                    INTO reason_evidence
                    VALUES (?,?,?,?)
                """,(
                    digest,
                    dimension,
                    item,
                    "candidate"
                ))

                total += claim.rowcount

                print("-",item[:300])

print("\nDOCUMENTS:",len(documents))
print("NEW REASON EVIDENCE:",total)
print("PROCESSING_MS:",
      round((time.monotonic()-start)*1000,2))

db.close()
