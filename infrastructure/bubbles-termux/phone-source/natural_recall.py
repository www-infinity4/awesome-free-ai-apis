import re
import document_recall as docs
import purpose_indexxer as purpose

IGNORE = {
    "find","give","know","learned",
    "remember","recall","contain",
    "contains","many","much","did",
    "recorded","stored","project",
    "called","named","have","has"
}

def answer(question):

    words = purpose.terms(question)-IGNORE

    if not words:
        return None

    query = " ".join(sorted(words))

    candidates = docs.recall(query,30)

    selected = []

    for item in candidates:

        text = item["content"]

        available = purpose.terms(text)

        if not words <= available:
            continue

        selected.append(item)

    if not selected:
        return None

    lines = [
        "According to my retained documents:"
    ]

    for item in selected[:3]:

        lines.append(
            f"\n{item['content']}\n"
            f"Source: {item['document'][:16]} "
            f"line {item['line']}\n"
            f"Status: unverified"
        )

    return "\n".join(lines)

if __name__=="__main__":

    questions = [
        "What do you know about Silver Atlas?",
        "How many records does Silver Atlas contain?",
        "What is I-901?",
        "What is zqxvornith?"
    ]

    for question in questions:

        print("\nQUESTION:",question)
        print("ANSWER:",answer(question))

    assert answer("Silver Atlas")
    assert answer("73 records")
    assert answer("I-901")
    assert answer("zqxvornith") is None

    print("\nPRECISION RECALL: PASS")
