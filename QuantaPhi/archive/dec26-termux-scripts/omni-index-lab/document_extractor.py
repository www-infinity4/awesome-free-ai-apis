import sqlite3
import hashlib
import re
import time

DATABASE = "logic.db"

def extract(text):

    records = []

    for number,line in enumerate(
        text.splitlines(),1
    ):

        line = line.strip()

        if not line or len(line)<5:
            continue

        if re.fullmatch(r"[-|:\s]+",line):
            continue

        if line.startswith("#"):
            category = "heading"

        elif line.endswith("?"):
            category = "question"

        elif re.search(
            r"\b(gap|pending|unresolved|blocker)\b",
            line,re.I
        ):
            category = "open_gap"

        elif re.search(
            r"\b(must|should|requires|needs)\b",
            line,re.I
        ):
            category = "requirement"

        elif re.search(
            r"\b(verified|passed|recorded)\b",
            line,re.I
        ):
            category = "reported_result"

        else:
            category = "candidate_statement"

        identifiers = re.findall(
            r"\bI-\d{3,}\b",line
        )

        records.append({
            "line":number,
            "category":category,
            "content":line,
            "identifiers":",".join(identifiers)
        })

    return records

def run():

    db = sqlite3.connect(DATABASE,timeout=10)

    try:
        db.execute("""
            CREATE TABLE IF NOT EXISTS
            document_evidence(
                id TEXT PRIMARY KEY,
                document TEXT NOT NULL,
                line INTEGER NOT NULL,
                category TEXT NOT NULL,
                content TEXT NOT NULL,
                identifiers TEXT NOT NULL,
                status TEXT NOT NULL
            )
        """)

        documents = db.execute("""
            SELECT digest,content
            FROM unified_intake
            WHERE category='DOCUMENT'
        """).fetchall()

        added = 0

        with db:

            for digest,text in documents:

                records = extract(text)

                for record in records:

                    ident = hashlib.sha256(
                        (
                            digest+
                            str(record["line"])+
                            record["content"]
                        ).encode()
                    ).hexdigest()

                    cursor = db.execute("""
                        INSERT OR IGNORE INTO
                        document_evidence
                        VALUES(?,?,?,?,?,?,?)
                    """,(
                        ident,
                        digest,
                        record["line"],
                        record["category"],
                        record["content"],
                        record["identifiers"],
                        "unverified"
                    ))

                    added += cursor.rowcount

                print("DOCUMENT:",digest[:16])
                print("EXTRACTED:",len(records))

        print("DOCUMENTS:",len(documents))
        print("NEW EVIDENCE:",added)

        for category,count in db.execute("""
            SELECT category,COUNT(*)
            FROM document_evidence
            GROUP BY category
        """):
            print(category.upper(),count)

        integrity = db.execute(
            "PRAGMA quick_check"
        ).fetchone()[0]

        assert integrity=="ok"

        print("INTEGRITY:",integrity)
        print("VERDICT: PASS")

    finally:
        db.close()

if __name__=="__main__":
    start = time.perf_counter()
    run()
    print("SECONDS:",round(
        time.perf_counter()-start,4
    ))
