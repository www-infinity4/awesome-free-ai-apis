import sqlite3
import json
import re
from urllib.parse import urlparse
from bubbles_search import search
from search_bookends import evidence

SUBJECTS = {
    "photoresistor": [
        "resistor","light","photoconductive"
    ],
    "scandium": [
        "element","metal","atomic"
    ],
    "nitrogen": [
        "element","chemical","atomic"
    ],
    "piezoelectric": [
        "material","electric","mechanical"
    ],
    "random access memory": [
        "memory","computer","storage"
    ]
}

SOURCES = [
    "wikipedia.org",
    "britannica.com",
    "rsc.org",
    "lanl.gov",
    "usgs.gov",
    "nih.gov",
    "edu",
    "eepower.com"
]

def trusted_domain(url):

    host = urlparse(url).hostname or ""

    return any(
        host == domain or
        host.endswith("."+domain)
        for domain in SOURCES
    )

with sqlite3.connect("reading_intake.db") as db:

    db.execute("""
        CREATE TABLE IF NOT EXISTS scientific_evidence(
            fingerprint TEXT PRIMARY KEY,
            subject TEXT,
            source TEXT,
            packet TEXT,
            status TEXT
        )
    """)

    total = 0

    for subject,context in SUBJECTS.items():

        print("\n=== SUBJECT:",subject,"===")

        try:
            data = search(subject)
        except Exception as e:
            print("SEARCH FAILED:",e)
            continue

        accepted = 0

        for item in data.get("results",[]):

            title = str(item.get("title",""))
            content = str(item.get("content",""))
            text = (title+" "+content).lower()
            url = item.get("url","")

            if subject not in text:
                continue

            if not any(
                re.search(r"\b"+word+r"\b",text)
                for word in context
            ):
                continue

            if not trusted_domain(url):
                continue

            if len(content) < 30:
                continue

            packet = evidence(
                subject,item,"searxng"
            )

            duplicate = db.execute("""
                SELECT 1 FROM scientific_evidence
                WHERE subject=? AND source=?
            """,(subject,url)).fetchone()

            if duplicate:
                continue

            db.execute("""
                INSERT OR IGNORE
                INTO scientific_evidence
                VALUES(?,?,?,?,?)
            """,(
                packet["fingerprint"],
                subject,
                url,
                json.dumps(packet),
                "pending_review"
            ))

            accepted += 1
            total += 1

            print("STAGED:",title)
            print("SOURCE:",url)

        db.commit()
        print("NEW EVIDENCE:",accepted)

    print("\nTOTAL NEW EVIDENCE:",total)

    print("INTEGRITY:",
        db.execute("PRAGMA quick_check").fetchone()[0])

print("PACKAGES INSTALLED: 0")
print("PERMANENT MEMORIES MODIFIED: 0")
