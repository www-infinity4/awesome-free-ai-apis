import sqlite3
import hashlib
import time
from comprehension import classify

def connect():
    db = sqlite3.connect("logic.db")

    db.execute("""
    CREATE TABLE IF NOT EXISTS comprehension_memory (
        digest TEXT PRIMARY KEY,
        content TEXT,
        predicted TEXT,
        corrected TEXT,
        created REAL
    )
    """)

    return db

def understand(text):

    digest = hashlib.sha256(
        text.encode()
    ).hexdigest()

    db = connect()

    row = db.execute("""
        SELECT corrected
        FROM comprehension_memory
        WHERE digest=?
    """,(digest,)).fetchone()

    category = (
        row[0] if row and row[0]
        else classify(text)
    )

    with db:
        db.execute("""
            INSERT OR IGNORE INTO
            comprehension_memory
            VALUES (?,?,?,?,?)
        """,(
            digest,text,category,None,time.time()
        ))

    db.close()
    return category

def correct(text,category):

    allowed = {
        "QUESTION","DEVELOPMENT","DOCUMENT",
        "CODE","FEEDBACK","COMMAND",
        "CONVERSATION"
    }

    category = category.upper()

    if category not in allowed:
        raise ValueError("Unknown category")

    understand(text)

    digest = hashlib.sha256(
        text.encode()
    ).hexdigest()

    db = connect()

    with db:
        db.execute("""
            UPDATE comprehension_memory
            SET corrected=?
            WHERE digest=?
        """,(category,digest))

    db.close()

if __name__=="__main__":

    tests = [
        "What is a register?",
        "Build the dashboard",
        "Hello Bubbles",
        "The bot needs controls",
        "No that is incorrect"
    ]

    for text in tests:
        print(understand(text),"|",text)

    sample = "Test classification correction"

    correct(sample,"QUESTION")
    assert understand(sample)=="QUESTION"

    print("PASS: persistent correction recall")


# ADAPTIVE_MEMORY_BRIDGE_V1

import adaptive_intent as adaptive

_original_understand = understand
_original_correct = correct

def understand(text):
    original = _original_understand(text)

    if not isinstance(original,str):
        return original

    if original in {"CODE","DOCUMENT","COMMAND"}:
        return original

    category,method,score = adaptive.understand(text)

    if method in {
        "explicit correction",
        "learned similarity"
    }:
        return category

    return original

def correct(text,category):

    if category not in adaptive.CATEGORIES:
        raise ValueError("Invalid category")

    result = _original_correct(text,category)

    adaptive.teach(text,category)

    return result
