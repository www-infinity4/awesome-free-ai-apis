import sqlite3
import random
import time
import json

rng = random.Random(2027)

db = sqlite3.connect("logic.db")

db.execute("""
CREATE TABLE IF NOT EXISTS reasoning_exams (
    created REAL,
    category TEXT,
    tested INTEGER,
    correct INTEGER,
    accuracy REAL
)
""")

scores = {}

def check(category,actual,expected):

    score = scores.setdefault(
        category,[0,0]
    )

    score[0]+=1
    score[1]+=int(actual==expected)

def binary(n):

    result = ""

    while n:
        result = str(n%2)+result
        n//=2

    return result or "0"

def add(a,b):

    while b:
        a,b = a^b,(a&b)<<1

    return a

start = time.monotonic()

for _ in range(10000):

    a = rng.randrange(65536)
    b = rng.randrange(65536)

    check("binary_conversion",
          binary(a),format(a,"b"))

    check("binary_addition",
          add(a,b),a+b)

    x = a%2
    y = b%2

    check("and_gate",
          x*y,x&y)

    check("or_gate",
          int(x+y>0),x|y)

    check("xor_gate",
          int(x!=y),x^y)

    check("not_gate",
          1-x,int(not x))

total = 0
correct = 0

with db:

    for category,(tested,passed) in \
        scores.items():

        accuracy = 100*passed/tested

        db.execute("""
            INSERT INTO reasoning_exams
            VALUES (?,?,?,?,?)
        """,(
            time.time(),category,
            tested,passed,accuracy
        ))

        print(category.upper(),
              passed,"/",tested,
              f"{accuracy:.2f}%")

        total+=tested
        correct+=passed

print("\nTOTAL TESTS:",total)
print("CORRECT:",correct)
print("ACCURACY:",100*correct/total)
print("SECONDS:",
      round(time.monotonic()-start,3))

print("INTEGRITY:",
      db.execute("PRAGMA quick_check")
      .fetchone()[0])

db.close()
