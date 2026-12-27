import sqlite3
import json
import re
import time

def connect(name):
    return sqlite3.connect(
        f"file:{name}?mode=ro",uri=True
    )

def answer(question):
    q = question.lower()
    output = []

    if re.search(
        r"encoding|encoder|asterisk",q
    ):
        with connect("awaken.db") as db:

            rows = db.execute("""
                SELECT result
                FROM encoding_verification
                ORDER BY created DESC
                LIMIT 1
            """).fetchall()

            for raw, in rows:
                data = json.loads(raw)

                tested = data["tested"]
                passed = data["passed"]

                output.append(
                    f"Encoding verification: "
                    f"{passed:,} of {tested:,} "
                    f"synthetic tests passed."
                )

                output.append(
                    f"Accuracy: "
                    f"{100*passed/tested:.2f}%."
                )

                output.append(
                    f"Processing rate: "
                    f"{data['rate']:,.0f} "
                    f"tests per second."
                )

                output.append(
                    "Scope: tested segmentation "
                    "rule, not general intelligence."
                )

    aliases = {
        "symmetrical": [
            "symmetry","symmetrical",
            "palindrome"
        ],
        "even_sum": [
            "even sum"
        ],
        "alternating_parity": [
            "alternating parity"
        ],
        "odd_even_odd": [
            "odd even odd",
            "odd-even-odd"
        ],
        "mirror_completion": [
            "mirror completion"
        ]
    }

    with connect("logic.db") as db:

        rows = db.execute("""
            SELECT property,observed_count,
                   total_trials,percentage
            FROM experimental_knowledge
        """).fetchall()

        for name,count,total,pct in rows:

            terms = aliases.get(name,[])

            if any(term in q for term in terms):

                output.append(
                    f"{name.replace('_',' ')}: "
                    f"{count:,} of {total:,} "
                    f"trials ({pct:.4f}%)."
                )

                if name=="mirror_completion":
                    output.append(
                        "Mirror completion was "
                        "constructed by the test."
                    )

    if re.search(
        r"research jobs|research progress|"
        r"completed work|research status",q
    ):
        with connect("omni_lab.db") as db:

            for table in (
                "documents","results",
                "relationships","checkpoints"
            ):
                count = db.execute(
                    "SELECT COUNT(*) FROM "+table
                ).fetchone()[0]

                output.append(
                    f"{table.capitalize()}: "
                    f"{count:,}"
                )

            pending = db.execute("""
                SELECT COUNT(*) FROM jobs
                WHERE status='pending'
            """).fetchone()[0]

            output.append(
                f"Pending jobs: {pending}"
            )

            output.append(
                "Research relationships are "
                "textual observations."
            )

    return "\n".join(output)

if __name__=="__main__":

    tests = [
        "What did encoding tests discover?",
        "What did symmetry tests discover?",
        "How common was alternating parity?",
        "What is our research progress?"
    ]

    for question in tests:

        start = time.monotonic()

        result = answer(question)

        assert result,question

        print("\nQUESTION:",question)
        print(result)
        print("PROCESSING_MS:",
              round(
                  (time.monotonic()-start)*1000,2
              ))

    print("\nPASS: experimental memory tests")
