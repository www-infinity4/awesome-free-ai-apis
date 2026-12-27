import sqlite3
import re
import json
import time

STOP = set("""
what who when where why how which
is are was were the a an of to
does do can could would should
tell me about explain please
""".split())

ALIASES = {
    "index": {"indexing","indexer","indexxer"},
    "memory": {"storage","retention"},
    "reasoning": {"inference","deduction"},
    "logic": {"boolean","logical"},
    "database": {"sqlite","tables"},
    "processor": {"cpu","instruction"},
    "prediction": {"predictive","forecast"}
}

def tokens(text):
    return set(re.findall(
        r"[a-z0-9_]+",text.lower()
    ))-STOP

def search(question,limit=8):

    original = tokens(question)
    expanded = set(original)

    for word in original:
        expanded.update(ALIASES.get(word,set()))

    if not original:
        return []

    db = sqlite3.connect(
        "file:logic.db?mode=ro",uri=True
    )

    results = []

    try:
        for s,r,o in db.execute(
            "SELECT subject,relation,object FROM facts"
        ):
            subject = tokens(s)
            content = tokens(s+" "+r+" "+o)

            if not expanded & content:
                continue

            score = (
                12*len(original & subject)
                + 5*len(expanded & subject)
                + 2*len(original & content)
            )

            results.append({
                "answer":f"{s} {r} {o}",
                "source":"knowledge library",
                "status":"library_entry",
                "score":score
            })

        for concept,source,keywords,status in db.execute("""
            SELECT extracted_concept,source_url,
                   vector_keywords,verification_status
            FROM knowledge_catalog
        """):
            subject = tokens(concept)
            content = tokens(concept+" "+keywords)

            if not expanded & content:
                continue

            score = (
                8*len(original & subject)
                + 3*len(expanded & subject)
                + len(original & content)
            )

            results.append({
                "answer":concept,
                "source":source,
                "status":status,
                "score":score
            })

    finally:
        db.close()

    results.sort(
        key=lambda x:x["score"],reverse=True
    )

    return results[:limit]

if __name__=="__main__":

    questions = [
        "How does memory work?",
        "What is logical reasoning?",
        "Explain indexing",
        "What is a processor?",
        "How does a database store information?"
    ]

    for question in questions:
        start = time.monotonic()

        print("\nQUESTION:",question)

        for result in search(question,5):
            print(json.dumps(result))

        print("RETRIEVAL_MS:",round(
            (time.monotonic()-start)*1000,2
        ))
