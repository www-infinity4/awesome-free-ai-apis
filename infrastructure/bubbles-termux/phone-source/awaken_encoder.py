import re
import random
import time
import sqlite3
import json

def encode(text):
    words = re.findall(
        r"[A-Za-z]+(?:\*[A-Za-z]+)*",
        text
    )

    return [
        [len(part) for part in word.split("*")]
        for word in words
    ]

def compact(groups):
    return "".join(
        str(n)
        for group in groups
        for n in group
    )

def structured(groups):
    return "|".join(
        ",".join(map(str,group))
        for group in groups
    )

original = (
    "Bu*t th*i*s i*s the one "
    "th*a*t bu*i*l*t A*I."
)

expected = "212111133211211111"

groups = encode(original)

print("ORIGINAL:",original)
print("GROUPS:",groups)
print("COMPACT:",compact(groups))
print("STRUCTURED:",structured(groups))

assert compact(groups)==expected

print("PASS: original encoding reproduced")

assert encode("st*atemen*t")==[[2,6,1]]

print("PASS: statement encoding 261")

# Detect ambiguous compact representations

a = [[1,11]]
b = [[11,1]]

assert compact(a)==compact(b)
assert structured(a)!=structured(b)

print("PASS: compact ambiguity detected")

# Million-case synthetic verification

rng = random.Random(2027)

N = 1000000
passed = 0
start = time.monotonic()

for i in range(N):

    lengths = [
        rng.randint(1,12)
        for _ in range(rng.randint(1,6))
    ]

    text = "*".join(
        "a"*n for n in lengths
    )

    result = encode(text)

    if result==[lengths]:
        passed += 1

elapsed = time.monotonic()-start

assert passed==N

receipt = {
    "tested":N,
    "passed":passed,
    "seconds":elapsed,
    "rate":N/max(elapsed,0.000001)
}

db = sqlite3.connect("awaken.db")

db.execute("""
CREATE TABLE IF NOT EXISTS
encoding_verification (
    created REAL,
    result TEXT
)
""")

with db:
    db.execute("""
        INSERT INTO encoding_verification
        VALUES (?,?)
    """,(time.time(),json.dumps(receipt)))

print("\n=== ENCODING VERIFICATION ===")
print("TESTED:",N)
print("PASSED:",passed)
print("ACCURACY:",passed/N*100)
print("SECONDS:",round(elapsed,3))
print("PER SECOND:",round(receipt["rate"]))

db.close()
