import re
from synthesis_engine import build

VOCABULARY = {
    "sort": r"\b(sort|arrange|ascending)\b",
    "unique": r"\b(unique|distinct|duplicates)\b",
    "even": r"\beven\b",
    "odd": r"\bodd\b",
    "positive": r"\bpositive\b",
    "reverse": r"\b(reverse|descending)\b",
    "sum": r"\b(sum|total)\b",
    "average": r"\b(average|mean)\b",
    "count": r"\b(count|quantity)\b",
    "frequency": r"\b(frequency|frequencies)\b",
    "maximum": r"\b(maximum|largest)\b",
    "minimum": r"\b(minimum|smallest)\b"
}

def plan(question):
    q = question.lower().strip()

    if not re.search(
        r"\b(build|create|write|construct|generate)\b",
        q
    ):
        return None

    if not re.search(
        r"\b(program|function|pipeline|component)\b",
        q
    ):
        return None

    matches = []

    for operation, pattern in VOCABULARY.items():
        match = re.search(pattern, q)
        if match:
            matches.append((match.start(),operation))

    operations = [
        name for _,name in sorted(matches)
    ]

    if not operations:
        return None

    terminal = {
        "sum","average","count",
        "frequency","maximum","minimum"
    }

    if sum(x in terminal for x in operations) > 1:
        raise ValueError("Multiple output objectives")

    operations = [
        x for x in operations if x not in terminal
    ] + [
        x for x in operations if x in terminal
    ]

    return operations

def route_synthesis(question):
    operations = plan(question)

    if operations is None:
        return None

    print("[#] Objective recognized")
    print("[##] Operations:", operations)
    print("[###] Dependency ordering established")

    result = build(operations)
    result["objective"] = question
    return result

if __name__ == "__main__":
    tests = [
        (
            "Build a program to filter even numbers, "
            "remove duplicates and sort",
            ["even","unique","sort"]
        ),
        (
            "Create a function to filter positive "
            "numbers and calculate their sum",
            ["positive","sum"]
        ),
        (
            "Construct a program to count unique "
            "odd numbers",
            ["unique","odd","count"]
        ),
        (
            "Build a program to sort numbers",
            ["sort"]
        )
    ]

    for question,expected in tests:
        assert plan(question) == expected
        result = route_synthesis(question)
        assert result["tests_passed"] == 1005

    assert plan("What is a compiler?") is None

    print("PASS: Natural language synthesis")
