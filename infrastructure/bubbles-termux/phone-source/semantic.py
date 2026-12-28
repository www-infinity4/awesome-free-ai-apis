import sqlite3
import re

db = sqlite3.connect("logic.db")

db.execute("""
CREATE TABLE IF NOT EXISTS semantic_entities (
    name TEXT,
    identity TEXT,
    domain TEXT,
    definition TEXT,
    clues TEXT,
    PRIMARY KEY(name,identity)
)
""")

entries = [
    (
        "tree","tree.computing","computing",
        "Hierarchical data structure",
        "index node root algorithm graph "
        "binary search software database"
    ),
    (
        "tree","tree.botany","biology",
        "Perennial plant with a woody stem",
        "forest leaf soil oak plant "
        "branch photosynthesis"
    ),
    (
        "root","root.computing","computing",
        "Starting node of a hierarchy",
        "tree node graph directory index"
    ),
    (
        "root","root.botany","biology",
        "Plant structure that absorbs water",
        "plant soil water nutrient"
    ),
    (
        "root","root.mathematics","mathematics",
        "Value satisfying a mathematical relation",
        "equation square polynomial number"
    ),
    (
        "memory","memory.computing","computing",
        "Storage used by a computing system",
        "ram register address byte processor"
    ),
    (
        "memory","memory.cognition","cognition",
        "Retention and recall of information",
        "experience recall learning remember"
    ),
    (
        "bus","bus.computing","electronics",
        "Shared communication pathway",
        "register data voltage address cpu"
    ),
    (
        "bus","bus.transport","transport",
        "Vehicle carrying passengers",
        "passenger road route station ticket"
    ),
    (
        "gate","gate.logic","electronics",
        "Circuit implementing a logical operation",
        "binary voltage input output logic"
    ),
    (
        "gate","gate.physical","physical",
        "Movable barrier controlling passage",
        "fence entrance garden door"
    ),
    (
        "index","index.computing","computing",
        "Structure supporting efficient retrieval",
        "database search lookup document storage"
    ),
    (
        "index","index.mathematics","mathematics",
        "Position or identifier in a sequence",
        "array position sequence integer"
    ),
    (
        "key","key.database","computing",
        "Value identifying a database record",
        "database record primary foreign table"
    ),
    (
        "key","key.keyboard","interface",
        "Input control on a keyboard",
        "keyboard typing press enter"
    ),
    (
        "key","key.physical","physical",
        "Object operating a compatible lock",
        "lock door metal entrance"
    )
]

with db:
    db.executemany("""
        INSERT OR IGNORE INTO semantic_entities
        VALUES (?,?,?,?,?)
    """,entries)

def tokens(text):
    return set(re.findall(
        r"[a-z0-9]+",text.lower()
    ))

def resolve(name,context):
    results = []

    for identity,domain,definition,clues in \
        db.execute("""
            SELECT identity,domain,
                   definition,clues
            FROM semantic_entities
            WHERE name=?
        """,(name,)):

        evidence = tokens(context)&tokens(clues)

        results.append({
            "identity":identity,
            "domain":domain,
            "definition":definition,
            "score":len(evidence),
            "evidence":sorted(evidence)
        })

    return sorted(
        results,
        key=lambda r:r["score"],
        reverse=True
    )

def conclusion(results):
    if not results:
        return None

    best = results[0]

    if best["score"]==0:
        return None

    if len(results)>1 and \
        best["score"]==results[1]["score"]:
        return None

    return best["identity"]

if __name__=="__main__":

    tests = [
        ("tree","binary search node index",
         "tree.computing"),
        ("tree","oak forest soil",
         "tree.botany"),
        ("bus","register voltage data",
         "bus.computing"),
        ("bus","passenger road ticket",
         "bus.transport"),
        ("key","database primary record",
         "key.database"),
        ("tree","tree",None)
    ]

    for name,context,expected in tests:
        results = resolve(name,context)
        actual = conclusion(results)

        assert actual==expected,(actual,expected)

        print("PASS:",name,context,"=>",actual)

    print("SEMANTIC IDENTITIES:",
          db.execute("""
              SELECT COUNT(*)
              FROM semantic_entities
          """).fetchone()[0])
