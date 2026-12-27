import sqlite3
import time
from comprehension import classify
from identity_engine import resolve

questions = [
    ("Who designed this processor?", "QUESTION"),
    ("Where are my records stored?", "QUESTION"),
    ("Why did the application stop?", "QUESTION"),
    ("When was the database created?", "QUESTION"),
    ("How do registers retain information?", "QUESTION"),
    ("Which algorithm is faster?", "QUESTION"),
    ("Repair the application interface", "DEVELOPMENT"),
    ("Create a local storage module", "DEVELOPMENT"),
    ("The dashboard needs a search button", "DEVELOPMENT"),
    ("Implement the missing controls", "DEVELOPMENT"),
    ("That answer is incorrect", "FEEDBACK"),
    ("Yes, that matches my intention", "FEEDBACK"),
    ("Good morning Bubbles", "CONVERSATION"),
    ("I appreciate your help", "CONVERSATION"),
    ("Convert 739 to binary", "QUESTION"),
    ("Calculate 928 plus 317", "QUESTION"),
    ("Show me how indexing works", "QUESTION"),
    ("I want the interface repaired", "DEVELOPMENT"),
    ("/status", "COMMAND"),
    ("/exit", "COMMAND")
]

identities = [
    ("tree","nodes arranged in a binary algorithm",
     "computing tree"),
    ("tree","wood and leaves in a forest",
     "biological tree"),
    ("bus","passengers traveling on the road",
     "transport bus"),
    ("bus","data moving between cpu and register",
     "computer bus"),
    ("key","unique record in a database table",
     "database key"),
    ("key","metal object for a lock",
     "physical key"),
    ("memory","recall of a personal experience",
     "human memory"),
    ("memory","bytes stored in ram",
     "computer memory"),
    ("gate","boolean input and output",
     "logic gate"),
    ("tree","show me a tree",None)
]

db = sqlite3.connect("logic.db")

db.execute("""
CREATE TABLE IF NOT EXISTS intent_exams (
    created REAL,
    category TEXT,
    question TEXT,
    expected TEXT,
    actual TEXT,
    passed INTEGER
)
""")

scores = {}
start = time.monotonic()

def record(category,question,expected,actual):
    ok = expected == actual

    score = scores.setdefault(category,[0,0])
    score[0] += 1
    score[1] += int(ok)

    db.execute("""
        INSERT INTO intent_exams
        VALUES (?,?,?,?,?,?)
    """,(
        time.time(),category,question,
        str(expected),str(actual),int(ok)
    ))

    print("PASS" if ok else "FAIL",question)

    if not ok:
        print(" EXPECTED:",expected)
        print(" ACTUAL:",actual)

with db:
    for question,expected in questions:
        record(
            "comprehension",question,
            expected,classify(question)
        )

    for word,context,expected in identities:
        result = resolve(word,context)
        actual = result["identity"] if result else None

        record(
            "identity",context,expected,actual
        )

print("\n=== INTELLIGENCE EXAMINATION ===")

total = correct = 0

for category,(tested,passed) in scores.items():
    print(category.upper(),
          passed,"/",tested,
          f"{100*passed/tested:.2f}%")

    total += tested
    correct += passed

accuracy = 100*correct/total

print("TOTAL:",total)
print("CORRECT:",correct)
print("ACCURACY:",accuracy)
print("TARGET:",90)
print("TARGET MET:",accuracy>=90)
print("PROCESSING_MS:",
      round((time.monotonic()-start)*1000,2))

db.close()
