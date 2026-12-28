import json
import time
from pathlib import Path

from intent_execution import route
from answer_constructor import construct

receipt = Path.home() / (
    "omni-index-lab/execution_receipts.jsonl"
)

print("=== BUBBLES EXECUTION INTELLIGENCE ===")
print("[#] Primary Indexxer: existing library")
print("[##] Knowledge retrieval: connected")
print("[GREEN] Guido computation: connected")
print("[PINK] Function verification: connected")
print("[BLACK] Execution receipts: enabled")
print("Type /exit to close.")

while True:
    try:
        question = input("\nYOU: ").strip()

        if question == "/exit":
            break

        if not question:
            continue

        started = time.perf_counter()
        result = route(question)

        if result is not None:
            print("[RED] Objective:", question)
            print("[GREEN] Execution completed")
            print("BUBBLES:", result["answer"])
            print("[PINK]", result["status"])

            with receipt.open("a") as file:
                file.write(json.dumps({
                    "question": question,
                    "result": result,
                    "created": time.time()
                }) + "\n")

            print("[BLACK] Receipt saved")

        else:
            result = construct(question)
            print("BUBBLES:", result)

        print(
            "RESPONSE MS:",
            round(
                (time.perf_counter() - started) * 1000,
                3
            )
        )

    except (EOFError, KeyboardInterrupt):
        break

    except Exception as error:
        print("[ORANGE]", type(error).__name__, error)
