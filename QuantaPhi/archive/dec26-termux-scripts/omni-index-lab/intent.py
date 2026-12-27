import sqlite3
from pathlib import Path
from reason import tokens

BASE = Path(__file__).resolve().parent

db = sqlite3.connect(
    BASE / "intent.db", timeout=5
)

db.execute("PRAGMA journal_mode=WAL")

db.execute("""
CREATE TABLE IF NOT EXISTS intentions (
    request TEXT NOT NULL,
    purpose TEXT NOT NULL,
    meaning TEXT NOT NULL,
    confirmations INTEGER DEFAULT 1,
    UNIQUE(request,purpose,meaning)
)
""")

db.commit()

def teach(request,purpose,meaning):
    with db:
        db.execute("""
            INSERT INTO intentions
            (request,purpose,meaning)
            VALUES (?,?,?)
            ON CONFLICT(request,purpose,meaning)
            DO UPDATE SET
            confirmations=confirmations+1
        """,(request,purpose,meaning))

def resolve(request,purpose=""):
    q = set(tokens(request))
    p = set(tokens(purpose))
    results = []

    for req,why,meaning,n in db.execute("""
        SELECT request,purpose,
               meaning,confirmations
        FROM intentions
    """):
        r = set(tokens(req))
        w = set(tokens(why))

        similarity = len(q&r)/max(1,len(q|r))
        purpose_match = len(p&w)/max(1,len(p|w))

        if similarity == 0:
            continue

        score = (
            .4*similarity+.6*purpose_match
            if p else similarity
        )

        results.append({
            "meaning": meaning,
            "purpose": why,
            "score": round(score,4),
            "confirmations": n
        })

    return sorted(
        results,
        key=lambda x: -x["score"]
    )

if __name__ == "__main__":
    print("=== INTENT ENGINE READY ===")
    print("Confirmed intentions:",
          db.execute(
              "SELECT COUNT(*) FROM intentions"
          ).fetchone()[0])
