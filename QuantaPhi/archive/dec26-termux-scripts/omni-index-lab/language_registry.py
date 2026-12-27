import sqlite3
import shutil
import json

languages = [
    ("Python", "python",
     "intelligence reasoning learning prediction"),
    ("Java", "java",
     "android services networking data exchange"),
    ("Kotlin", "kotlinc",
     "native android application interfaces"),
    ("SQL", "sqlite3",
     "knowledge banks persistent memory indexing"),
    ("C", "clang",
     "low level computation hardware interfaces"),
    ("C++", "clang++",
     "vision image processing numerical computation"),
    ("Rust", "rustc",
     "memory safe infrastructure integrity"),
    ("JavaScript", "node",
     "interactive applications browser logic"),
    ("TypeScript", "tsc",
     "typed application logic"),
    ("HTML", None,
     "structured information presentation"),
    ("CSS", None,
     "visual presentation styling"),
    ("Bash", "bash",
     "orchestration maintenance automation"),
    ("Go", "go",
     "concurrent services networking"),
    ("WebAssembly", "wasmtime",
     "portable compiled computation")
]

db = sqlite3.connect("reading_intake.db")

db.execute("""
CREATE TABLE IF NOT EXISTS language_capabilities (
    language TEXT PRIMARY KEY,
    executable TEXT,
    purpose TEXT,
    availability TEXT
)
""")

for language, command, purpose in languages:

    executable = (
        shutil.which(command)
        if command else None
    )

    if language == "SQL" and not executable:
        executable = "Python sqlite3 module"

    status = (
        "AVAILABLE" if executable
        else "DECLARATIVE" if command is None
        else "NOT_DETECTED"
    )

    db.execute("""
        INSERT OR REPLACE INTO
        language_capabilities
        VALUES (?, ?, ?, ?)
    """, (
        language,
        executable,
        purpose,
        status
    ))

    print(language, "|", status)
    print("  PURPOSE:", purpose)

db.commit()

print("\nLANGUAGES REGISTERED:", len(languages))
print("INTEGRITY:", db.execute(
    "PRAGMA quick_check"
).fetchone()[0])

db.close()
