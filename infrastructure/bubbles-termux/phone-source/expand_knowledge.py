from logic import Logic
from itertools import product

brain = Logic("logic.db")

before = brain.db.execute(
    "SELECT COUNT(*) FROM facts"
).fetchone()[0]

facts = []

def add(s,r,o):
    facts.append((str(s),str(r),str(o)))

# Digital mathematics: complete 8-bit reference

for n in range(256):
    s = f"integer {n}"

    add(s,"binary",format(n,"08b"))
    add(s,"hexadecimal",format(n,"02X"))
    add(s,"parity","even" if n%2==0 else "odd")
    add(s,"set_bits",n.bit_count())

# Boolean operations

gates = {
    "and":lambda a,b:a&b,
    "or":lambda a,b:a|b,
    "xor":lambda a,b:a^b,
    "nand":lambda a,b:1-(a&b),
    "nor":lambda a,b:1-(a|b),
    "xnor":lambda a,b:1-(a^b)
}

for name,operation in gates.items():
    add(name+" gate","is_a","logic gate")

    for a,b in product(range(2),repeat=2):
        add(
            f"{name} gate input {a} {b}",
            "output",
            operation(a,b)
        )

# Binary arithmetic

for a,b,carry in product(range(2),repeat=3):
    total = a+b+carry
    s = f"full adder {a} {b} {carry}"

    add(s,"sum",total%2)
    add(s,"carry_out",total//2)

# Powers and storage quantities

for n in range(33):
    add(f"2 power {n}","equals",2**n)

for n in range(1,65):
    add(
        f"{n} bit unsigned integer",
        "maximum",
        2**n-1
    )

# Engineering concepts

groups = {
    "logic gate":[
        "and gate","or gate","not gate",
        "xor gate","nand gate","nor gate"
    ],
    "memory technology":[
        "sram","dram","flash memory",
        "eeprom","rom"
    ],
    "data structure":[
        "array","linked list","stack",
        "queue","tree","graph","hash table",
        "trie","heap"
    ],
    "software test":[
        "unit test","integration test",
        "regression test","system test",
        "acceptance test"
    ],
    "network protocol":[
        "tcp","udp","http","https",
        "dns","dhcp","icmp"
    ],
    "search algorithm":[
        "binary search","linear search",
        "breadth first search",
        "depth first search"
    ],
    "sorting algorithm":[
        "merge sort","quick sort",
        "insertion sort","heap sort"
    ],
    "sensor":[
        "temperature sensor","light sensor",
        "distance sensor","pressure sensor",
        "humidity sensor","accelerometer"
    ],
    "database operation":[
        "insert","select","update","delete"
    ],
    "programming concept":[
        "variable","function","class",
        "object","loop","condition",
        "recursion","exception"
    ]
}

for parent,children in groups.items():
    for child in children:
        add(child,"is_a",parent)

# Functional relationships

definitions = """
stack|uses_order|last in first out
queue|uses_order|first in first out
binary search|requires|sorted data
compiler|translates|source code
interpreter|executes|program instructions
scheduler|allocates|processor time
cache|reduces|access latency
checksum|detects|data corruption
mutex|controls|exclusive access
semaphore|coordinates|resource access
deadlock|prevents|execution progress
recursion|requires|termination condition
database index|accelerates|lookup
foreign key|references|related record
sqlite|supports|transactions
sqlite|supports|indexes
sqlite|supports|sql
wal|is_a|database journaling mode
tokenization|divides|text into tokens
inverted index|maps|terms to documents
embedding|represents|data as vectors
classifier|predicts|category
regression|estimates|numeric value
training data|supports|model training
test data|measures|generalization
overfitting|reduces|generalization
precision|measures|positive prediction correctness
recall|measures|positive example coverage
deduplication|prevents|duplicate records
provenance|identifies|information origin
confidence|represents|estimated certainty
inference|requires|premises
conclusion|requires|supporting evidence
contradiction|requires|resolution
hypothesis|requires|testing
measurement|produces|observations
verification|checks|specified conditions
context|supports|interpretation
intent|represents|user objective
ambiguity|permits|multiple interpretations
feedback|supports|error correction
simulation|represents|system behavior
sensor|produces|measurements
controller|processes|feedback
safety constraint|limits|permitted operation
"""

for line in definitions.strip().splitlines():
    add(*line.split("|"))

# Question ontology

questions = {
    "who":("identity","person or organization"),
    "what":("definition","object or concept"),
    "when":("time","temporal information"),
    "where":("location","spatial information"),
    "why":("purpose","cause or objective"),
    "how":("method","procedure or mechanism"),
    "which":("selection","candidate alternative"),
    "how many":("quantity","numeric count"),
    "how much":("measurement","numeric amount"),
    "how long":("duration","time interval")
}

for word,(intent,answer) in questions.items():
    add(word,"is_a","question operator")
    add(word,"requests",intent)
    add(word,"expects",answer)

with brain.db:
    brain.db.executemany(
        "INSERT OR IGNORE INTO facts VALUES (?,?,?)",
        facts
    )

after = brain.db.execute(
    "SELECT COUNT(*) FROM facts"
).fetchone()[0]

print("NEW FACTS:",after-before)
print("TOTAL FACTS:",after)
print("INTEGRITY:",
      brain.db.execute(
          "PRAGMA quick_check"
      ).fetchone()[0])

brain.db.close()
