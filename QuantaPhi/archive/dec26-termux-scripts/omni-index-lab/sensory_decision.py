import sqlite3
import time

db = sqlite3.connect("reading_intake.db")

db.execute("""
CREATE TABLE IF NOT EXISTS sensory_decisions (
    id INTEGER PRIMARY KEY,
    stimulus TEXT,
    raw_value INTEGER,
    decision INTEGER,
    excess INTEGER,
    action TEXT,
    created REAL
)
""")

def process(stimulus, signal, relevance):

    raw = signal + relevance
    decision = max(0,min(raw,7))

    rule = db.execute("""
        SELECT action FROM sensory_filters
        WHERE stimulus=?
    """,(stimulus,)).fetchone()

    action = rule[0] if rule else "ABSTAIN"

    if action in ("FILTER","RESTRICT","ABSTAIN"):
        decision = 0

    elif action == "DEPRIORITIZE":
        decision = min(decision,1)

    excess = max(0,raw-7)

    with db:
        db.execute("""
        INSERT INTO sensory_decisions
        (stimulus,raw_value,decision,
         excess,action,created)
        VALUES (?,?,?,?,?,?)
        """,(
            stimulus,raw,decision,
            excess,action,time.time()
        ))

    return decision,action,excess

tests = [
    ("constant_light",3,6,1),
    ("electrical_noise",5,5,0),
    ("brightness_change",3,6,7),
    ("repeated_pattern",2,1,3),
    ("recognized_pattern",2,2,4),
    ("unknown_pattern",3,3,6),
    ("private_information",7,7,0),
    ("uncertain_measurement",6,6,0)
]

for stimulus,signal,relevance,expected in tests:

    decision,action,excess = process(
        stimulus,signal,relevance
    )

    assert decision == expected

    print(
        stimulus.upper(),
        "| RAW:",signal+relevance,
        "| DECISION:",decision,
        "| ACTION:",action,
        "| EXCESS:",excess,
        "| PASS"
    )

print("SENSORY DECISION TESTS: 8/8 PASS")
print("INTEGRITY:",db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
