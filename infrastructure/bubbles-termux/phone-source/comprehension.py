import re
import time

def classify(text):

    q = text.strip()
    low = q.lower()

    code_patterns = [
        r"(?m)^\s*def\s+\w+\(",
        r"(?m)^\s*import\s+\w+",
        r"(?m)^\s*from\s+\w+\s+import",
        r"(?m)^\s*class\s+\w+",
        r"(?m)^\s*cat\s+>",
        r"(?m)^\s*SELECT\s+",
        r"(?m)^\s*function\s+\w+"
    ]

    code_score = sum(
        bool(re.search(p,q))
        for p in code_patterns
    )

    if code_score >= 2:
        return "CODE"

    if q.startswith("/"):
        return "COMMAND"

    if re.match(
        r"^(what|who|when|where|why|how|which|"
        r"can|does|is|are|could)\b",
        low
    ) and len(q)<500 and q.count("\n")<3:
        return "QUESTION"

    if len(q)<500 and q.count("\n")<3:

        if re.search(
            r"\b(build|fix|add|implement|"
            r"repair|update|needs?|create)\b",
            low
        ):
            return "DEVELOPMENT"

        if re.match(
            r"^(yes|no|correct|exactly|thanks)\b",
            low
        ):
            return "FEEDBACK"

    if len(q)>350 or q.count("\n")>2:
        return "DOCUMENT"

    return "CONVERSATION"


if __name__=="__main__":

    tests = [
        ("What is a register?","QUESTION"),
        ("Who built Python?","QUESTION"),
        ("Why does memory need power?","QUESTION"),
        ("Where is the database?","QUESTION"),
        ("When did the test finish?","QUESTION"),
        ("How does a decoder work?","QUESTION"),
        ("Build game controls","DEVELOPMENT"),
        ("Fix the dashboard","DEVELOPMENT"),
        ("The bot needs controls","DEVELOPMENT"),
        ("Yes that is correct","FEEDBACK"),
        ("No that is wrong","FEEDBACK"),
        ("/status","COMMAND"),
        ("Hello Bubbles","CONVERSATION"),
        ("import sqlite3\ndef run():\n pass","CODE"),
        ("Research notes.\n"*100,"DOCUMENT")
    ]

    start = time.monotonic()
    passed = 0

    for question,expected in tests:

        result = classify(question)
        ok = result==expected
        passed += int(ok)

        print(
            "PASS" if ok else "FAIL",
            result,
            question[:60]
        )

    print("TESTED:",len(tests))
    print("CORRECT:",passed)
    print("ACCURACY:",100*passed/len(tests))
    print("PROCESSING_MS:",
          round((time.monotonic()-start)*1000,2))




# INTENT_EXPANSION_V1
import re

_base_classify = classify

def classify(text):
    result = _base_classify(text)

    if result != "CONVERSATION":
        return result

    t = text.strip().lower()

    rules = [
        ("FEEDBACK",
         r"\b(answer|response|result|conclusion)\b.*\b(wrong|incorrect|inaccurate)\b"),

        ("FEEDBACK",
         r"^you (misunderstood|misinterpreted)\b"),

        ("FEEDBACK",
         r"^not what i meant\b"),

        ("QUESTION",
         r"^(convert|calculate|compute|evaluate|solve|determine)\b"),

        ("QUESTION",
         r"^(show|tell|teach) me (how|why|what|where|when|which|who)\b"),

        ("DEVELOPMENT",
         r"^i (want|need|would like)\b.*\b(repaired|fixed|built|updated|installed|implemented|created|added|removed)\b"),

        ("DEVELOPMENT",
         r"^(please )?(modify|redesign|upgrade|restore|integrate)\b")
    ]

    for category,pattern in rules:
        if re.search(pattern,t):
            return category

    return result
