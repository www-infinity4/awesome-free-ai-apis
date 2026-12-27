import sqlite3
from pathlib import Path

BANKS = [
    ("unified_index.db",
     "indexed_memory","content"),
    ("reading_intake.db",
     "reading_queue","content")
]

def examine(subject):

    results = {}
    errors = []

    for database,table,column in BANKS:

        if not Path(database).is_file():
            errors.append(database)
            continue

        try:
            with sqlite3.connect(
                f"file:{database}?mode=ro",
                uri=True
            ) as db:

                count = db.execute(
                    f"""SELECT COUNT(*) FROM {table}
                    WHERE instr(
                        lower(CAST({column} AS TEXT)),?
                    ) > 0""",
                    (subject.lower(),)
                ).fetchone()[0]

                results[database] = count

        except sqlite3.Error:
            errors.append(database)

    total = sum(results.values())

    if errors:
        status = "AUDIT_INCOMPLETE"
    elif total == 0:
        status = "KNOWLEDGE_ABSENT"
    elif total < 5:
        status = "INSUFFICIENT_MATERIAL"
    else:
        status = "MATERIAL_AVAILABLE"

    return {
        "subject":subject,
        "banks":results,
        "status":status,
        "errors":errors
    }

if __name__ == "__main__":

    subjects = [
        "scandium",
        "nitrogen",
        "piezoelectric",
        "photoresistor",
        "semiconductor",
        "resonance",
        "electromagnetism",
        "antenna",
        "radio frequency",
        "transistor",
        "capacitance",
        "inductance",
        "conductivity",
        "resistance",
        "dielectric",
        "crystal lattice"
    ]

    print("=== SCIENTIFIC AWARENESS ===")

    for subject in subjects:
        result = examine(subject)
        print(subject.upper())
        print(result["banks"])
        print("STATUS:",result["status"])
        print()

    print("AUDIT COMPLETE")
    print("MEMORIES DELETED: 0")
