import sqlite3
import re
import time

def evaluate(hypotheses,evidence):
    results = []

    for name,rules in hypotheses.items():
        support = []
        opposition = []
        score = 0

        for pattern,weight in rules:
            matches = [
                item for item in evidence
                if re.search(pattern,item,re.I)
            ]

            if not matches:
                continue

            score += weight

            record = (
                weight,matches[0]
            )

            if weight > 0:
                support.append(record)
            else:
                opposition.append(record)

        results.append({
            "hypothesis":name,
            "score":score,
            "support":support,
            "opposition":opposition
        })

    return sorted(
        results,
        key=lambda x:x["score"],
        reverse=True
    )

def report(results):
    for result in results:
        print("\nHYPOTHESIS:",
              result["hypothesis"])

        print("SCORE:",result["score"])

        for weight,text in result["support"]:
            print(" SUPPORT:",weight,text[:180])

        for weight,text in result["opposition"]:
            print(" AGAINST:",weight,text[:180])

    if not results:
        print("NO HYPOTHESES")
        return

    best = results[0]

    margin = best["score"] - (
        results[1]["score"]
        if len(results)>1 else 0
    )

    print("\n=== CONCLUSION ===")

    if best["score"] <= 0 or margin < 3:
        print("INSUFFICIENT EVIDENCE")
    else:
        print("LIKELY PURPOSE:",
              best["hypothesis"])
        print("EVIDENCE MARGIN:",margin)
        print("STATUS: provisional")

# Controlled intent tests

destination = {
    "Obtain food at restaurant":[
        (r"hungry|hamburger|food",6),
        (r"lunch|dinner",2),
        (r"restaurant",4),
        (r"meet ryan",-5)
    ],
    "Visit Ryan McDonald":[
        (r"ryan mcdonald",7),
        (r"meet ryan|appointment with ryan",6),
        (r"hamburger|hungry",-3)
    ]
}

tests = [
    (
        ["Take me to McDonald's",
         "I am hungry","Lunch time"],
        "Obtain food at restaurant"
    ),
    (
        ["Take me to McDonald's",
         "Appointment with Ryan McDonald",
         "Meet Ryan"],
        "Visit Ryan McDonald"
    )
]

for evidence,expected in tests:
    results = evaluate(destination,evidence)

    assert results[0]["hypothesis"] == expected

    print("PASS:",expected)

unknown = evaluate(
    destination,
    ["Take me to McDonald's"]
)

assert unknown[0]["score"] == 0

print("PASS: ambiguous request retained")

# Analyze stored project evidence

hypotheses = {
    "Maintain independent local control":[
        (r"owner authorization",6),
        (r"offline operation",5),
        (r"zero ai dependencies",5),
        (r"independent shutdown",4),
        (r"replaceable application",4),
        (r"no autonomous expansion",4)
    ],
    "Improve AI prediction accuracy":[
        (r"prediction accuracy",6),
        (r"training data",4),
        (r"neural network training",4)
    ],
    "Create scientific reference library":[
        (r"scientific reference",5),
        (r"spectral transitions",3),
        (r"measured properties",3)
    ],
    "Develop physical input interface":[
        (r"button timing",4),
        (r"touch gestures",3),
        (r"physical inputs",4)
    ]
}

db = sqlite3.connect("logic.db")

documents = db.execute("""
    SELECT DISTINCT digest
    FROM reason_evidence
""").fetchall()

for digest, in documents:
    start = time.monotonic()

    evidence = [
        row[0] for row in db.execute("""
            SELECT DISTINCT evidence
            FROM reason_evidence
            WHERE digest=?
        """,(digest,))
    ]

    print("\nDOCUMENT:",digest[:16])

    results = evaluate(
        hypotheses,evidence
    )

    report(results)

    print("PROCESSING_MS:",
          round(
              (time.monotonic()-start)*1000,2
          ))

db.close()
