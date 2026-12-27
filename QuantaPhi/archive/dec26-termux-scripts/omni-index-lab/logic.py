import sqlite3
from pathlib import Path

class Logic:
    def __init__(self,path):
        self.db = sqlite3.connect(path)
        self.db.execute("""
            CREATE TABLE IF NOT EXISTS facts (
                subject TEXT,
                relation TEXT,
                object TEXT,
                PRIMARY KEY(subject,relation,object)
            )
        """)
        self.db.commit()

    def teach(self,s,r,o):
        with self.db:
            self.db.execute("""
                INSERT OR IGNORE INTO facts
                VALUES (?,?,?)
            """,(s,r,o))

    def reason(self,subject):
        rows = self.db.execute("""
            WITH RECURSIVE chain(object) AS (
                SELECT object FROM facts
                WHERE subject=? AND relation='is_a'
                UNION
                SELECT f.object
                FROM facts f JOIN chain c
                ON f.subject=c.object
                WHERE f.relation='is_a'
            )
            SELECT object FROM chain
        """,(subject,)).fetchall()

        return sorted(r[0] for r in rows)

    def properties(self,subject):
        entities = [subject]+self.reason(subject)
        results = []

        for entity in entities:
            for relation,obj in self.db.execute("""
                SELECT relation,object
                FROM facts
                WHERE subject=?
                AND relation!='is_a'
            """,(entity,)):
                results.append(
                    (entity,relation,obj)
                )

        return results

def self_test():
    brain = Logic(":memory:")

    brain.teach("oak","is_a","tree")
    brain.teach("tree","is_a","plant")
    brain.teach("plant","requires","water")

    assert "plant" in brain.reason("oak")
    assert ("plant","requires","water") \
        in brain.properties("oak")

    brain.teach("oak","is_a","tree")

    assert brain.db.execute(
        "SELECT COUNT(*) FROM facts"
    ).fetchone()[0] == 3

    assert brain.reason("unknown") == []

    print("PASS: relationship inference")
    print("PASS: property inheritance")
    print("PASS: duplicate protection")
    print("PASS: unknown subject handling")

if __name__ == "__main__":
    self_test()

    brain = Logic(
        Path(__file__).parent/"logic.db"
    )

    print("LOGIC ENGINE READY")
    print("TEACH subject|relation|object")
    print("ASK subject")
    print("/exit")

    while True:
        try:
            q = input("LOGIC > ").strip()

            if q == "/exit":
                break

            if q.startswith("TEACH "):
                parts = [
                    p.strip().lower()
                    for p in q[6:].split("|")
                ]

                if len(parts)==3 and all(parts):
                    brain.teach(*parts)
                    print("FACT SAVED")

            elif q.startswith("ASK "):
                subject = q[4:].strip().lower()
                classes = brain.reason(subject)
                properties = brain.properties(subject)

                if not classes and not properties:
                    print("KNOWLEDGE GAP")
                    continue

                for item in classes:
                    print(subject,"is a",item)

                for source,relation,obj in properties:
                    print(subject,relation,obj,
                          "| inherited from",source)

        except (EOFError,KeyboardInterrupt):
            break
