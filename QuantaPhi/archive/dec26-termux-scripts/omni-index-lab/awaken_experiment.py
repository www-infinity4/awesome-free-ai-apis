import sqlite3
import hashlib
import json
import random
import time
from collections import Counter

db = sqlite3.connect("awaken.db")

db.execute("""
CREATE TABLE IF NOT EXISTS originals (
    digest TEXT PRIMARY KEY,
    content TEXT,
    analysis TEXT
)
""")

db.execute("""
CREATE TABLE IF NOT EXISTS experiments (
    seed INTEGER PRIMARY KEY,
    tested INTEGER,
    results TEXT,
    elapsed REAL
)
""")

originals = [
    "Bu*t th*i*s i*s the one th*a*t bu*i*l*t A*I.",
    "212111133211211111",
    "343",
    "141",
    "153",
    "34",
    "st*atemen*t"
]

def analyze(text):
    result = {
        "characters":len(text),
        "bytes":len(text.encode()),
        "asterisk_positions":[
            i for i,c in enumerate(text)
            if c=="*"
        ],
        "segments":text.split("*"),
        "segment_lengths":[
            len(s) for s in text.split("*")
        ],
        "reverse":text[::-1],
        "symmetry":text==text[::-1],
        "character_frequency":dict(Counter(text))
    }

    if text.isdigit():
        numbers = [int(c) for c in text]

        result.update({
            "sum":sum(numbers),
            "parity":[n%2 for n in numbers],
            "differences":[
                b-a for a,b in
                zip(numbers,numbers[1:])
            ]
        })

    return result

with db:
    for text in originals:
        digest = hashlib.sha256(
            text.encode()
        ).hexdigest()

        result = analyze(text)

        db.execute("""
            INSERT OR IGNORE INTO originals
            VALUES (?,?,?)
        """,(digest,text,json.dumps(result)))

        print("\nORIGINAL:",text)
        print(json.dumps(result,indent=2))

rng = random.Random(2027)
counts = Counter()
start = time.monotonic()

N = 100000

for i in range(N):
    length = rng.randint(2,12)

    sequence = "".join(
        str(rng.randrange(10))
        for _ in range(length)
    )

    counts["tested"] += 1

    if sequence==sequence[::-1]:
        counts["symmetrical"] += 1

    if sum(map(int,sequence))%2==0:
        counts["even_sum"] += 1

    parity = [int(c)%2 for c in sequence]

    if all(
        a!=b for a,b in zip(
            parity,parity[1:]
        )
    ):
        counts["alternating_parity"] += 1

    if length==3 and parity==[1,0,1]:
        counts["odd_even_odd"] += 1

    if length==2:
        completed = sequence+sequence[0]

        assert completed==completed[::-1]

        counts["mirror_completion"] += 1

elapsed = time.monotonic()-start

with db:
    db.execute("""
        INSERT OR REPLACE INTO experiments
        VALUES (?,?,?,?)
    """,(
        2027,N,json.dumps(counts),elapsed
    ))

print("\n=== AWAKEN EXPERIMENT ===")

for name,count in counts.items():
    print(name.upper(),count)

print("SECONDS:",round(elapsed,3))
print("TESTS_PER_SECOND:",
      round(N/max(elapsed,0.000001)))

print("INTEGRITY:",
      db.execute("PRAGMA quick_check")
      .fetchone()[0])

db.close()
