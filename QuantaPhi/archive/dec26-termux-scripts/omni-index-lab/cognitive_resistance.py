import unified_indexxer as idx
import time

def perceive(question, limit=5):

    candidates = idx.search(question,30)

    if not candidates:
        return [], []

    strongest = max(
        float(x["score"]) for x in candidates
    )

    threshold = max(0.60,strongest*0.80)

    accepted = []
    resisted = []

    for item in candidates:

        score = float(item["score"])

        decision = min(7,round(score*7))
        resistance = 7-decision

        record = {
            **item,
            "attention":decision,
            "resistance":resistance
        }

        if score >= threshold:
            accepted.append(record)
        else:
            resisted.append(record)

    return accepted[:limit],resisted

if __name__ == "__main__":

    questions = [
        "Guido Python Christmas 1989",
        "Python ABC programming language",
        "Python February 1991",
        "Omni Indexxer Christmas 2026",
        "Historical parallel 37 years",
        "Similarity causation information transfer"
    ]

    start = time.monotonic()
    total_seen = 0
    total_resisted = 0

    for question in questions:

        accepted,resisted = perceive(question)

        print("\nQUESTION:",question)

        for item in accepted:
            print(
                "PERCEIVED:",
                item["content"][:300],
                "| ATTENTION:",item["attention"],
                "| RESISTANCE:",item["resistance"]
            )

        print("RESISTED:",len(resisted))

        total_seen += len(accepted)
        total_resisted += len(resisted)

    print("\n=== COGNITIVE FILTER RECEIPT ===")
    print("PERCEIVED:",total_seen)
    print("RESISTED:",total_resisted)
    print("MEMORIES DELETED: 0")
    print("SECONDS:",round(
        time.monotonic()-start,4
    ))
