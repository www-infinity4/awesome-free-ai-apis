from logic import Logic
import re
import time

brain = Logic("logic.db")

OPS = (
    "how many","how much","how long",
    "who","what","when","where",
    "why","how","which"
)

def normalize(text):
    return " ".join(
        re.findall(r"\w+",text.lower())
    )

subjects = [
    s for (s,) in brain.db.execute(
        "SELECT DISTINCT subject FROM facts"
    )
    if s not in OPS
]

subjects.sort(key=len,reverse=True)

previous = []
document = ""

def identify(text):
    q = " "+normalize(text)+" "
    found = []

    for s in subjects:
        name = " "+normalize(s)+" "

        if name in q:
            found.append(s)
            q = q.replace(name," ",1)

    return found

def classify(text):
    q = normalize(text)

    for op in OPS:
        if q == op or q.startswith(op+" "):
            return op

    return "what"

def facts(subject):
    direct = brain.db.execute("""
        SELECT relation,object
        FROM facts WHERE subject=?
    """,(subject,)).fetchall()

    return direct

def answer(text):
    global previous

    start = time.monotonic()
    op = classify(text)
    found = identify(text)

    if not found and re.search(
        r"\b(it|this|that|they)\b",
        text.lower()
    ):
        found = previous

    if not found:
        print("No supported subject identified.")
        return

    previous = found

    priorities = {
        "what":[
            "function","is_a","equals",
            "output","binary","hexadecimal",
            "sum","carry_out","has_base",
            "maximum"
        ],
        "how":[
            "function","uses","requires",
            "contains","accepts","produces",
            "controls","coordinates",
            "time_complexity"
        ],
        "why":[
            "purpose","causes","occurs_when",
            "requires","function","supports"
        ],
        "who":["identity","is_a"],
        "when":["occurs_at","scheduled_at",
                "occurs_when"],
        "where":["located_at","destination"],
        "which":["option","is_a"]
    }

    wanted = priorities.get(op,[])

    print("QUESTION:",op.upper())
    print("SUBJECTS:",", ".join(found))

    for subject in found:
        rows = facts(subject)

        ranked = sorted(
            [r for r in rows if r[0] in wanted],
            key=lambda r:wanted.index(r[0])
        )

        print("\n"+subject.upper())

        if not ranked:
            print("Direct answer unavailable.")
            continue

        for relation,obj in ranked[:8]:
            if relation == "function":
                print(subject.capitalize(),obj+".")
            elif relation == "is_a":
                print("Category:",obj)
            else:
                print(
                    relation.replace("_"," ")
                    .capitalize()+":",obj
                )

    print("\nRESPONSE_MS:",
          round((time.monotonic()-start)*1000,2))

print("BUBBLES PURPOSE V2")
print("Single question: type normally")
print("Document: /document")
print("Finish document: /send")
print("Exit: /exit")

while True:
    try:
        q = input("\nBUBBLES > ").strip()

        if q == "/exit":
            break

        if q == "/document":
            lines = []
            print("Paste document; finish with /send")

            while True:
                line = input()

                if line.strip() == "/send":
                    break

                lines.append(line)

            document = "\n".join(lines)
            previous = identify(document)

            print("DOCUMENT RETAINED")
            print("CHARACTERS:",len(document))
            print("TOPICS:",", ".join(previous))
            print("Ask a question about the document.")
            continue

        if q:
            answer(q)

    except (KeyboardInterrupt,EOFError):
        break

brain.db.close()
