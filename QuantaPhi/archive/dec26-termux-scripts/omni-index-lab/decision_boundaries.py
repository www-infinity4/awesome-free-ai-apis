def decide(a, b, maximum=7):
    raw = a + b
    result = max(0, min(raw, maximum))

    return {
        "arithmetic": raw,
        "decision": result,
        "maximum": maximum,
        "saturated": raw > maximum,
        "excess": max(0, raw - maximum)
    }

tests = [
    (3, 6, 7),
    (2, 3, 5),
    (7, 7, 7),
    (0, 0, 0),
    (4, 3, 7)
]

for a, b, expected in tests:
    result = decide(a, b)

    assert result["decision"] == expected

    print(
        a, "+", b,
        "| RAW:", result["arithmetic"],
        "| DECISION:", result["decision"],
        "| EXCESS:", result["excess"],
        "| PASS"
    )

print("DECISION TESTS: 5/5 PASS")
