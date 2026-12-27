import re

def interpret(text):

    text = text.lower().strip(" ?.!")

    rules = [
        (
            "CAPABILITY",
            r"^(can|could|are you able to)\b"
        ),
        (
            "SELF_IDENTITY",
            r"\b(do you consider|yourself|yourseof|who are you)\b"
        ),
        (
            "ABSTRACT_REASONING",
            r"\b(eternity|forever|meaning of life|immortality)\b"
        ),
        (
            "COMPARISON",
            r"\b(versus|compared to|difference between)\b"
        ),
        (
            "DURATION",
            r"^how long\b"
        ),
        (
            "IDENTITY",
            r"^who\b"
        ),
        (
            "TIME",
            r"^when\b"
        ),
        (
            "LOCATION",
            r"^where\b"
        ),
        (
            "CAUSATION",
            r"^why\b"
        ),
        (
            "MECHANISM",
            r"^how\b"
        ),
        (
            "DEFINITION",
            r"^what\b"
        )
    ]

    for intent,pattern in rules:
        if re.search(pattern,text):
            return intent

    return "CONVERSATION"

if __name__ == "__main__":

    tests = [
        "How long is our life bubbles do we live for eternity?",
        "Do you consider yourseof Python creator?",
        "Can you search a stream Google connects to?",
        "Who created Python?",
        "When was Python released?",
        "Python versus Java",
        "How does memory work?",
        "Where is the database?",
        "Why does memory persist?"
    ]

    for text in tests:
        print("\nINPUT:",text)
        print("PURPOSE:",interpret(text))
