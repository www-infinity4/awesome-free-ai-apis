import re

def interpret(text):
    text = text.strip()

    patterns = [
        r"^i want to explore\s+(.+)",
        r"^i want to understand\s+(.+)",
        r"^i want to know\s+(.+)",
        r"^let.s explore\s+(.+)",
        r"^i would like to learn\s+(.+)",
    ]

    for pattern in patterns:
        match = re.match(pattern, text, re.I)
        if match:
            topic = match.group(1).strip()
            return {
                "intent": "EXPLORATION",
                "topic": topic,
                "question": topic
            }

    return None

if __name__ == "__main__":
    tests = [
        "I want to explore how memory works",
        "I want to understand binary addition",
        "I want to know how reasoning works",
        "Let's explore computational logic",
        "I would like to learn about memory"
    ]

    for text in tests:
        result = interpret(text)
        assert result is not None
        print("PASS:", result["topic"])

    assert interpret("Hello Bubbles") is None
    print("PASS: ordinary conversation")
    print("VERDICT: 6/6 PASS")
