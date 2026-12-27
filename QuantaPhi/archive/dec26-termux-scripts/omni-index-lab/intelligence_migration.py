import sqlite3
import pathlib
import json
import time

import intelligence_memory as m

BASE = pathlib.Path(__file__).resolve().parent

def migrate(database,query,source,category):

    path = BASE/database

    if not path.is_file():
        print("MISSING:",database)
        return 0

    db = sqlite3.connect(
        path.as_uri()+"?mode=ro",
        uri=True
    )

    count = 0

    try:
        cursor = db.execute(query)
        columns = [c[0] for c in cursor.description]

        for row in cursor:

            record = dict(zip(columns,row))

            packet = json.dumps({
                "database":database,
                "category":category,
                "record":record
            },sort_keys=True,ensure_ascii=False)

            m.remember(
                source,
                packet,
                "unverified"
            )

            count += 1

            if count%500==0:
                print(source,"PROCESSED:",count)

    finally:
        db.close()

    print("IMPORTED OR ALREADY PRESENT:",
          source,count)

    return count

def main():

    start = time.perf_counter()

    before = m.status()["verified"]

    total = 0

    jobs = [
        (
            "logic.db",
            "SELECT subject,relation,object FROM facts",
            "bubbles",
            "knowledge_fact"
        ),
        (
            "logic.db",
            "SELECT * FROM derived_knowledge",
            "bubbles",
            "derived_knowledge"
        ),
        (
            "logic.db",
            "SELECT * FROM knowledge_catalog",
            "catalog",
            "catalog_entry"
        ),
        (
            "omni_lab.db",
            "SELECT * FROM results",
            "omni",
            "research_result"
        ),
        (
            "logic.db",
            "SELECT * FROM experimental_knowledge",
            "omni",
            "experimental_observation"
        )
    ]

    for job in jobs:
        total += migrate(*job)

    result = m.status()

    assert result["integrity"]=="ok"

    print("SOURCE RECORDS:",total)
    print("NEW MEMORIES:",result["verified"]-before)
    print("MASTER AUDIT:",result)
    print("SECONDS:",round(
        time.perf_counter()-start,4
    ))
    print("VERDICT: PASS")

if __name__=="__main__":
    main()
