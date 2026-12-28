import sqlite3
import re
import time
from comprehension import classify

CATEGORIES = {
    "QUESTION","DEVELOPMENT","FEEDBACK",
    "CONVERSATION","COMMAND","DOCUMENT","CODE"
}

def connect():
    db = sqlite3.connect("logic.db")
    db.execute("""
        CREATE TABLE IF NOT EXISTS adaptive_intent (
            example TEXT PRIMARY KEY,
            category TEXT NOT NULL,
            created REAL
        )
    """)
    return db

def features(text):
    words = re.findall(r"\w+",text.lower())
    result = set(words)

    result.update(
        a+" "+b
        for a,b in zip(words,words[1:])
    )

    return result

def teach(text,category):
    if category not in CATEGORIES:
        raise ValueError("Invalid category")

    db = connect()

    with db:
        db.execute("""
            INSERT OR REPLACE INTO adaptive_intent
            VALUES (?,?,?)
        """,(text.lower().strip(),category,time.time()))

    db.close()

def understand(text):
    baseline = classify(text)
    normalized = text.lower().strip()

    if baseline in {"CODE","DOCUMENT","COMMAND"}:
        return baseline,"protected",None

    query = features(text)

    db = connect()
    rows = db.execute("""
        SELECT example,category FROM adaptive_intent
    """).fetchall()
    db.close()

    candidates = {}

    for example,category in rows:

        if normalized == example:
            return category,"explicit correction",1.0

        known = features(example)
        union = query | known

        similarity = (
            len(query & known)/len(union)
            if union else 0
        )

        candidates[category] = max(
            similarity,
            candidates.get(category,0)
        )

    ranked = sorted(
        candidates.items(),
        key=lambda x:x[1],
        reverse=True
    )

    if ranked:
        category,score = ranked[0]
        second = ranked[1][1] if len(ranked)>1 else 0

        if score>=0.65 and score-second>=0.20:
            return category,"learned similarity",score

    return baseline,"baseline",None

if __name__=="__main__":

    db = connect()

    print("ADAPTIVE INTENT READY")
    print("LEARNED EXAMPLES:",db.execute(
        "SELECT COUNT(*) FROM adaptive_intent"
    ).fetchone()[0])

    print("INTEGRITY:",db.execute(
        "PRAGMA quick_check"
    ).fetchone()[0])

    db.close()


# SEMANTIC_NORMALIZATION_V1

MODIFIERS = {
    "very","really","quite","rather",
    "extremely","somewhat"
}

def features(text):

    words = [
        word for word in
        re.findall(r"\w+",text.lower())
        if word not in MODIFIERS
    ]

    result = set(words)

    result.update(
        a+" "+b
        for a,b in zip(words,words[1:])
    )

    return result
