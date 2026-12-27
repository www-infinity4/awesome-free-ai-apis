import sqlite3
import time
from scientific_awareness import examine

subjects = {
    "scandium": "Materials science",
    "nitrogen": "Chemistry",
    "piezoelectric": "Materials science",
    "photoresistor": "Electronics",
    "semiconductor": "Electronics",
    "resonance": "Physics",
    "electromagnetism": "Physics",
    "antenna": "Communications",
    "radio frequency": "Communications",
    "transistor": "Electronics",
    "capacitance": "Electronics",
    "inductance": "Electronics",
    "conductivity": "Physics",
    "resistance": "Electronics",
    "dielectric": "Materials science",
    "crystal lattice": "Materials science",
    "digital modulation": "Communications",
    "signal processing": "Computing",
    "information theory": "Computing",
    "error correction": "Computing"
}

with sqlite3.connect("reading_intake.db") as db:

    db.execute("""
        CREATE TABLE IF NOT EXISTS scientific_queue(
            subject TEXT PRIMARY KEY,
            discipline TEXT,
            available_records INTEGER,
            priority INTEGER,
            status TEXT,
            updated REAL
        )
    """)

    for subject,discipline in subjects.items():

        result = examine(subject)
        count = sum(result["banks"].values())

        if result["errors"]:
            priority = 0
            status = "AUDIT_REQUIRED"
        elif count == 0:
            priority = 3
            status = "EDUCATION_REQUIRED"
        elif count < 5:
            priority = 2
            status = "MORE_REFERENCE_REQUIRED"
        else:
            priority = 1
            status = "VALIDATION_REQUIRED"

        db.execute("""
            INSERT OR REPLACE INTO scientific_queue
            VALUES(?,?,?,?,?,?)
        """,(
            subject,discipline,count,
            priority,status,time.time()
        ))

    db.commit()

    print("=== SCIENTIFIC EDUCATION QUEUE ===")

    for row in db.execute("""
        SELECT subject,discipline,
               available_records,status
        FROM scientific_queue
        ORDER BY priority DESC,subject
    """):
        print(*row,sep=" | ")

    print("\nTOTAL SUBJECTS:",
        db.execute("""
            SELECT COUNT(*) FROM scientific_queue
        """).fetchone()[0])

    print("INTEGRITY:",
        db.execute("PRAGMA quick_check").fetchone()[0])

print("MEMORIES DELETED: 0")
print("EDUCATION QUEUE READY")
