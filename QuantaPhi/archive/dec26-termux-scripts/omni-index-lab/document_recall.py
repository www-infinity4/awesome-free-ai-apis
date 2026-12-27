import sqlite3
import json
import re
import pathlib
import hashlib

import atomic_memory as atomic
import unified_indexxer as idx
import purpose_indexxer as purpose

def recall(question,limit=5):

    words = purpose.terms(question)

    if not words:
        return []

    candidates = {}

    for word in purpose.expand(words):

        for variant in {word,word+"s"}:

            for item in idx.search(variant,1000):

                candidates[item["number"]] = item

    results = []

    path = pathlib.Path(
        atomic.DATABASE
    ).resolve()

    db = sqlite3.connect(
        path.as_uri()+"?mode=ro",
        uri=True
    )

    try:

        for item in candidates.values():

            try:
                packet = json.loads(item["content"])
                record = packet["record"]

                if packet["category"]!="document_evidence":
                    continue

                text = record["content"]

            except (KeyError,ValueError,TypeError):
                continue

            matched = words & purpose.terms(text)

            if not matched:
                continue

            coverage = len(matched)/len(words)

            if coverage < 0.5:
                continue

            row = db.execute("""
                SELECT content,digest FROM memory
                WHERE number=?
            """,(item["number"],)).fetchone()

            if not row:
                continue

            content,digest = row

            if hashlib.sha256(content).hexdigest()!=digest:
                continue

            original = json.loads(content)

            if original["content"]!=item["content"]:
                continue

            results.append({
                "number":item["number"],
                "document":record["document"],
                "line":record["line"],
                "type":record["evidence_type"],
                "content":text,
                "coverage":coverage,
                "status":"unverified"
            })

    finally:
        db.close()

    results.sort(
        key=lambda r:(
            -r["coverage"],
            r["document"],
            r["line"]
        )
    )

    return results[:limit]

def answer(question):

    results = recall(question)

    if not results:
        return "No sufficiently relevant document evidence."

    lines = [
        "I found the following in retained documents:"
    ]

    for result in results:

        lines.append(
            f"\n{result['content']}\n"
            f"Source: {result['document'][:16]} "
            f"line {result['line']}\n"
            f"Memory: {result['number']}\n"
            f"Status: unverified"
        )

    return "\n".join(lines)

if __name__=="__main__":

    questions = [
        "Node.js",
        "AI APIs",
        "tutorials",
        "API documentation",
        "free AI models",
        "zqxvornith"
    ]

    for question in questions:

        print("\nQUESTION:",question)
        print(answer(question))

    assert not recall("zqxvornith")

    print("\nPASS: UNKNOWN DOCUMENT ABSTENTION")
