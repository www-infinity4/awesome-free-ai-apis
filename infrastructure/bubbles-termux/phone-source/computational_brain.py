import re
import sqlite3
import json

def answer(question):

    q = question.lower().strip()

    match = re.search(
        r"(?:binary of|convert)\s+(\d+)",
        q
    )

    if not match:
        match = re.search(
            r"(\d+)\s+(?:in|to)\s+binary",
            q
        )

    if match:
        n = int(match.group(1))

        if n.bit_length()>4096:
            return "Number exceeds limit."

        return (
            f"{n} in binary is {n:b}."
        )

    match = re.search(
        r"(\d+)\s+(?:plus|\+)\s+(\d+)",
        q
    )

    if match:
        a,b = map(int,match.groups())

        return f"{a} + {b} = {a+b}."

    match = re.search(
        r"(\d+)\s+(?:times|\*)\s+(\d+)",
        q
    )

    if match:
        a,b = map(int,match.groups())

        return f"{a} times {b} = {a*b}."

    match = re.search(
        r"\b([01])\s+(and|or|xor)\s+([01])\b",
        q
    )

    if match:
        a,op,b = match.groups()
        a,b = int(a),int(b)

        operations = {
            "and":a&b,
            "or":a|b,
            "xor":a^b
        }

        return (
            f"{a} {op.upper()} {b} = "
            f"{operations[op]}."
        )

    match = re.search(
        r"\bnot\s+([01])\b",q
    )

    if match:
        a = int(match.group(1))
        return f"NOT {a} = {1-a}."

    if q.startswith("prove "):

        subject = q[6:].strip(" ?. ")

        db = sqlite3.connect(
            "file:logic.db?mode=ro",
            uri=True
        )

        rows = db.execute("""
            SELECT relation,object,proof
            FROM derived_knowledge
            WHERE subject=?
        """,(subject,)).fetchall()

        db.close()

        output = []

        for relation,obj,proof in rows:

            output.append(
                f"Conclusion: {subject} "
                f"{relation} {obj}"
            )

            for step in json.loads(proof):
                output.append(
                    "Premise: "+" ".join(step)
                )

        return "\n".join(output) or None

    return None

if __name__=="__main__":

    tests = [
        ("Convert 42 to binary","101010"),
        ("What is 728 plus 913?","1641"),
        ("What is 37 times 19?","703"),
        ("What is 1 AND 0?","= 0"),
        ("What is 1 XOR 0?","= 1"),
        ("What is NOT 1?","= 0"),
        ("Prove and gate","digital circuit")
    ]

    passed = 0

    for question,expected in tests:

        result = answer(question)

        ok = bool(
            result and expected in result
        )

        passed += int(ok)

        print("\nQUESTION:",question)
        print("ANSWER:",result)
        print("PASS" if ok else "FAIL")

    print("\nPASSED:",passed,"/",len(tests))
