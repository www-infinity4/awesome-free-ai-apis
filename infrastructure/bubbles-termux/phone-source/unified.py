import sqlite3
import re
import time
from pathlib import Path

ROOT = Path.home()/"omni-index-lab"

STOP = set("""
what is are was were the a an of to
in on for and or it this that how why
when where who can could would should
does do did be been with about me you
your my please tell show explain
""".split())

def read(database,sql,args=()):
    path = ROOT/database

    if not path.exists():
        print("WAITING FOR:",database)
        return []

    try:
        with sqlite3.connect(
            path.as_uri()+"?mode=ro",
            uri=True,timeout=5
        ) as db:
            return db.execute(sql,args).fetchall()

    except sqlite3.Error as e:
        print(database,"RETRY:",e)
        return []

def investigate(question):
    start = time.monotonic()

    terms = list(dict.fromkeys(
        w for w in re.findall(
            r"\w+",question.lower()
        ) if w not in STOP
    ))[:12]

    print("\nSUBJECT:",terms)

    if not terms:
        return

    for word in terms:
        print("\n=== # PRIMARY INDEXXER ===")
        print("WORD:",word)

        rows = read(
            "laboratory.db",
            "SELECT frequency FROM words WHERE word=?",
            (word,)
        )

        print("OBSERVATIONS:",rows[0][0] if rows else 0)

        tracks = read(
            "laboratory.db",
            """SELECT track,value FROM tracks
               WHERE word=? LIMIT 30""",
            (word,)
        )

        for track,value in tracks:
            print(track,":",str(value)[:150])

        print("\n=== ## META INDEXXER ===")

        related = read(
            "meta.db",
            """
            SELECT b.word,COUNT(*) AS overlap
            FROM associations a
            JOIN associations b
              ON a.signature=b.signature
            JOIN signatures s
              ON s.signature=a.signature
            WHERE a.word=? AND b.word<>?
              AND s.members BETWEEN 2 AND 100
            GROUP BY b.word
            ORDER BY overlap DESC,b.word
            LIMIT 12
            """,
            (word,word)
        )

        for name,overlap in related:
            print("ASSOCIATION:",name,"TRACKS:",overlap)

        print("\n=== ### PREDICTIVE WATCHER ===")

        predictions = read(
            "laboratory.db",
            """
            SELECT next_word,weight
            FROM transitions
            WHERE context=?
            ORDER BY weight DESC LIMIT 10
            """,
            (word,)
        )

        for name,weight in predictions:
            print("NEXT WORD:",name,"WEIGHT:",weight)

        print("\n=== #### CONTAINMENT ===")

        phrases = read(
            "containment.db",
            """
            SELECT phrase,observations
            FROM discoveries
            WHERE instr(
                ' '||phrase||' ',
                ' '||?||' '
            )>0
            ORDER BY observations DESC
            LIMIT 8
            """,
            (word,)
        )

        for phrase,count in phrases:
            print("PHRASE:",phrase,"COUNT:",count)

    print("\n=== ##### CONTEXTUAL EVIDENCE ===")

    expression = " AND ".join(
        '"'+w+'"' for w in terms
    )

    evidence = read(
        "relevance.db",
        """
        SELECT path,content
        FROM passages
        WHERE passages MATCH ?
        ORDER BY bm25(passages)
        LIMIT 3
        """,
        (expression,)
    )

    for path,content in evidence:
        print("\nSOURCE:",path)
        print(content[:800])

    if not evidence:
        print("KNOWLEDGE GAP: No matching evidence.")

    print("\n=== MEASURED PREDICTION ACCURACY ===")

    scores = read(
        "watcher.db",
        """
        SELECT depth,tested,accuracy
        FROM evaluations
        WHERE corpus_hash=(
            SELECT corpus_hash FROM evaluations
            ORDER BY created DESC LIMIT 1
        )
        ORDER BY depth
        """
    )

    for depth,tested,accuracy in scores:
        print(
            f"DEPTH={depth} "
            f"TESTED={tested} "
            f"ACCURACY={accuracy:.2%}"
        )

    print(
        "\nPIPELINE COMPLETE",
        round(time.monotonic()-start,3),
        "SECONDS"
    )

print("=== OMNI UNIFIED INDEXXERS ===")
print("Type a subject or question. /exit stops.")

while True:
    try:
        question = input("\nOMNI > ").strip()

        if question=="/exit":
            break

        if question:
            investigate(question)

    except (KeyboardInterrupt,EOFError):
        break
