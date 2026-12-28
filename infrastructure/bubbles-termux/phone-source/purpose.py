from logic import Logic
from datetime import datetime
import re

brain = Logic("logic.db")

operators = [
    "how many","how much","how long",
    "who","what","when","where",
    "why","how","which"
]

def normalize(text):
    return " ".join(
        re.findall(r"\w+",text.lower())
    )

def classify(text):
    q = normalize(text)

    for op in operators:
        if q == op or q.startswith(op+" "):
            return op

    if q.startswith(("take me to ","go to ")):
        return "where"

    if q.startswith(("build ","make ","create ")):
        return "how"

    return "what"

def entities(text):
    q = " "+normalize(text)+" "

    known = brain.db.execute("""
        SELECT DISTINCT subject FROM facts
    """).fetchall()

    matches = [
        s for (s,) in known
        if " "+normalize(s)+" " in q
    ]

    matches.sort(key=len,reverse=True)

    selected = []

    for s in matches:
        if not any(
            " "+normalize(s)+" " in
            " "+normalize(x)+" "
            for x in selected
        ):
            selected.append(s)

    return selected

def investigate(text):
    operator = classify(text)
    subjects = entities(text)

    now = datetime.now()

    print("QUESTION TYPE:",operator.upper())
    print("LOCAL TIME:",now.strftime("%H:%M"))
    print("ENTITIES:",subjects)

    if not subjects:
        print("No confirmed entity identified.")
        return

    relations = {
        "who":["is_a","identity"],
        "what":["is_a","equals","output",
                "binary","hexadecimal",
                "sum","carry_out"],
        "when":["scheduled_at","occurs_at"],
        "where":["located_at","destination"],
        "why":["purpose","causes",
               "requires","supports"],
        "how":["uses","uses_order",
               "requires","performs",
               "processes","method"],
        "which":["option","is_a"]
    }

    wanted = relations.get(operator,[])

    for subject in subjects:
        evidence = []

        for category in brain.reason(subject):
            evidence.append(
                ("is_a",category,subject)
            )

        for source,relation,obj in \
            brain.properties(subject):
            evidence.append(
                (relation,obj,source)
            )

        selected = [
            e for e in evidence
            if e[0] in wanted
        ]

        print("\nSUBJECT:",subject)

        if not selected:
            print("No direct answer supported.")

            for relation,obj,source in evidence:
                print("RELATED:",relation,obj)

            continue

        for relation,obj,source in selected:
            print(
                subject,
                relation.replace("_"," "),
                obj
            )
            print("  Evidence:",source)

if __name__ == "__main__":
    print("BUBBLES PURPOSE ENGINE")
    print("/exit to close")

    while True:
        try:
            q = input("\nBUBBLES > ").strip()

            if q == "/exit":
                break

            if q:
                investigate(q)

        except (EOFError,KeyboardInterrupt):
            break
