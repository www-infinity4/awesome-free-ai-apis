import sqlite3
import hashlib
import json
import re
import time
import pathlib

import atomic_memory as a

STOP = {
    "what","where","when","why","how",
    "the","is","are","a","an","of",
    "does","do","can","me","about",
    "tell","show","and","in"
}

def tokens(text):

    return set(
        re.findall(r"\w+",text.lower())
    )-STOP

def search(question,limit=5):

    query = tokens(question)

    if not query:
        return []

    path = pathlib.Path(a.DATABASE).resolve()

    db = sqlite3.connect(
        path.as_uri()+"?mode=ro",
        uri=True
    )

    results = []

    try:
        for number,content,digest in db.execute(
            "SELECT number,content,digest FROM memory"
        ):

            if hashlib.sha256(content).hexdigest()!=digest:
                raise ValueError("Corrupted memory")

            try:
                packet = json.loads(content)
                text = packet["content"]
            except (ValueError,KeyError,TypeError):
                continue

            matched = query & tokens(text)

            if not matched:
                continue

            results.append({
                "number":number,
                "source":packet["source"],
                "status":packet["status"],
                "content":text,
                "score":len(matched)/len(query)
            })

    finally:
        db.close()

    results.sort(
        key=lambda x:x["score"],
        reverse=True
    )

    return results[:limit]

if __name__=="__main__":

    questions = [
        "How does computer memory work?",
        "What is binary arithmetic?",
        "What is indexing?",
        "How does prediction work?",
        "What is a digital circuit?"
    ]

    for question in questions:

        start = time.perf_counter()

        print("\nQUESTION:",question)

        for result in search(question,3):

            print("SOURCE:",result["source"])
            print("STATUS:",result["status"])
            print("SCORE:",result["score"])
            print("MEMORY:",result["content"][:350])

        print("SEARCH MS:",round(
            (time.perf_counter()-start)*1000,3
        ))
