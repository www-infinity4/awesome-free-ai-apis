import time
from reason import investigate
from intent import teach,resolve

print("=== OMNI REASONING BRAIN V0.1 ===")
print("/teach  Teach confirmed intention")
print("/exit   Stop conversation")

while True:
    try:
        q = input("\nOMNI > ").strip()

        if q == "/exit":
            break

        if q == "/teach":
            request = input("Request: ")
            purpose = input("Purpose: ")
            meaning = input("Correct meaning: ")
            teach(request,purpose,meaning)
            print("CONFIRMED INTENTION SAVED")
            continue

        if not q:
            continue

        start = time.monotonic()
        candidates = resolve(q)

        print("\n=== REASONING ===")

        if candidates:
            for c in candidates[:3]:
                print("POSSIBLE:",c["meaning"])
                print("PURPOSE:",c["purpose"])
                print("MATCH:",c["score"])

            purpose = input(
                "Purpose (Enter if unknown): "
            ).strip()

            if purpose:
                candidates = resolve(q,purpose)

            if candidates:
                best = candidates[0]
                margin = (
                    best["score"] -
                    candidates[1]["score"]
                    if len(candidates)>1
                    else best["score"]
                )

                if best["score"] >= .8 and margin >= .2:
                    print("PROPOSED MEANING:",
                          best["meaning"])

                    confirmed = input(
                        "Correct? [y/N]: "
                    ).lower()

                    if confirmed == "y":
                        teach(q,best["purpose"],
                              best["meaning"])
                else:
                    print("INTENT UNCERTAIN")

        print("\n=== EVIDENCE RESPONSE ===")

        evidence = investigate(q)

        if evidence:
            best = evidence[0]
            print(best["content"][:700])
            print("SOURCE:",best["source"])
            print("TERM COVERAGE:",
                  round(best["coverage"]*100,1))
        else:
            print("I do not have enough indexed "
                  "evidence to answer this yet.")

        print("TOTAL_SECONDS:",
              round(time.monotonic()-start,3))

    except (EOFError,KeyboardInterrupt):
        break
