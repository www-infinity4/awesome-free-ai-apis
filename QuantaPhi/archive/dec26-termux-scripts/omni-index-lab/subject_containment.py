import re
import json
from semantic_translation import understand

def identify(question):

    text = question.lower().strip(" ?.!")

    patterns = [
        ("WHO",r"who (?:invented|created|developed) (.+)"),
        ("WHEN",r"when was (.+?) released"),
        ("WHAT",r"what is (.+)"),
        ("HOW",r"how does (.+?) work"),
        ("WHY",r"why does (.+?) work")
    ]

    for dimension,pattern in patterns:
        match = re.fullmatch(pattern,text)

        if match:
            return dimension,match.group(1)

    return "GENERAL",text

def contains(text,subject):

    pattern = (
        r"(?<!\w)"
        + re.escape(subject)
        + r"(?!\w)"
    )

    return bool(re.search(pattern,text,re.I))

def extract_statement(content):

    try:
        packet = json.loads(content)
    except (ValueError,TypeError):
        return content

    if not isinstance(packet,dict):
        return None

    category = packet.get("category")
    record = packet.get("record",{})

    if category in (
        "knowledge_fact","derived_knowledge"
    ):
        return " ".join([
            str(record.get("subject","")),
            str(record.get("relation","")).replace("_"," "),
            str(record.get("object",""))
        ])

    return None

def answer(question):

    dimension,subject = identify(question)
    accepted = []
    resisted = 0

    for item in understand(question):

        statement = extract_statement(
            item["content"]
        )

        if not statement:
            resisted += 1
            continue

        if not contains(statement,subject):
            resisted += 1
            continue

        if dimension == "WHO":
            if not re.search(
                r"\b(invented|created|developed|"
                r"began implementing)\b",
                statement,re.I
            ):
                resisted += 1
                continue

        if dimension == "WHEN":
            if not re.search(
                r"\b(?:19|20)\d{2}\b",
                statement
            ):
                resisted += 1
                continue

        accepted.append({
            "statement":statement,
            "number":item["number"],
            "status":item["status"]
        })

    return {
        "dimension":dimension,
        "subject":subject,
        "accepted":accepted,
        "resisted":resisted
    }

if __name__ == "__main__":

    tests = [
        ("Who invented Python?",True),
        ("Who created Python?",True),
        ("Who developed Python?",True),
        ("When was Python released?",True),
        ("What is Omni Indexxer?",True),
        ("How does computer memory work?",True),
        ("Who invented zqxvornith?",False),
        ("Who created xyzunknown?",False),
        ("When was nonexistentprogram released?",False)
    ]

    passed = 0

    for question,expected in tests:

        result = answer(question)
        success = bool(result["accepted"]) == expected
        passed += success

        print("\nQUESTION:",question)
        print("DIMENSION:",result["dimension"])
        print("SUBJECT:",result["subject"])

        for item in result["accepted"]:
            print("EVIDENCE:",item["statement"])

        if not result["accepted"]:
            print("INSUFFICIENT EVIDENCE")

        print("RESISTED:",result["resisted"])
        print("TEST:","PASS" if success else "FAIL")

    print("\nSUBJECT CONTAINMENT:",passed,"/",len(tests))
