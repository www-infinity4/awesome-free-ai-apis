import sqlite3
from pathlib import Path

db = sqlite3.connect("logic.db")

db.execute("""
CREATE TABLE IF NOT EXISTS self_knowledge (
    component TEXT PRIMARY KEY,
    purpose TEXT,
    availability TEXT
)
""")

components = [
    ("Primary Indexxer","Knowledge indexing",
     "unified_indexxer.py"),
    ("Purpose Indexxer","Contextual retrieval",
     "purpose_indexxer.py"),
    ("Persistent Memory","Local memory storage",
     "atomic_memory.db"),
    ("Cognitive Resistance","Attention filtering",
     "cognitive_resistance.py"),
    ("Semantic Translation","Question reformulation",
     "semantic_translation.py"),
    ("Subject Containment","Identity preservation",
     "subject_containment.py"),
    ("Operational Intent","Purpose recognition",
     "operational_intent.py"),
    ("Conversation","Local interaction",
     "bubbles_unified.py"),
    ("Engineering Materials","Source decomposition",
     "brain_material_indexxer.py"),
    ("Knowledge Pull","Public educational retrieval",
     "KnowledgePull.java"),
    ("Reasoning","Logical inference",
     "proof_engine.py")
]

for name,purpose,path in components:

    status = (
        "PRESENT"
        if Path(path).is_file()
        else "NOT FOUND"
    )

    db.execute("""
        INSERT OR REPLACE INTO self_knowledge
        VALUES (?,?,?)
    """,(name,purpose,status))

    print(name,"|",purpose,"|",status)

db.commit()

print("\nCOMPONENTS:",len(components))
print("INTEGRITY:",
      db.execute("PRAGMA quick_check").fetchone()[0])

db.close()
