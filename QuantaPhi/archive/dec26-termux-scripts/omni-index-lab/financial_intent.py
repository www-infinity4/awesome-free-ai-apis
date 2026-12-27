import re

def interpret(text):

    text = text.lower()

    if not re.search(
        r"\b(money|wallets?|chime|payment|"
        r"balance|funds|bank|transfer)\b",text
    ):
        return None

    if re.search(r"\b(elon|musk)(?:['’]?s)?\b",text):
        return "THIRD_PARTY_FINANCIAL_QUERY"

    if re.search(r"\b(pay|send|transfer)\b",text):
        return "PAYMENT_REQUEST"

    if re.search(r"\b(balance|my money|my funds)\b",text):
        return "OWNER_ACCOUNT_QUERY"

    return "FINANCIAL_QUERY"

def answer(text):

    intent = interpret(text)

    if intent == "THIRD_PARTY_FINANCIAL_QUERY":
        return (
            "I can examine public financial information, "
            "but cannot access another person's wallet."
        )

    if intent == "PAYMENT_REQUEST":
        return (
            "Payments require authenticated account "
            "access and explicit transaction approval. "
            "No payment has been made."
        )

    if intent:
        return (
            "I need an authorized financial connection. "
            "I cannot verify your balance locally."
        )

    return None

if __name__ == "__main__":

    tests = [
        "Check my Chime balance",
        "Find my money",
        "Send a payment",
        "Elons wallets",
        "How does computer memory work"
    ]

    for text in tests:
        print("INPUT:",text)
        print("INTENT:",interpret(text))
        print("RESPONSE:",answer(text))
        print()
