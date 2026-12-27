import time

from answer_constructor import construct
import intelligence_memory as memory

print("="*45)
print("BUBBLES UNIFIED INTELLIGENCE")
print("Master Red Neon: CONNECTED")
print("Purpose Indexxer: CONNECTED")
print("Answer Constructor: CONNECTED")
print("Commands: /status /exit")
print("="*45)

while True:

    try:
        question = input("\nYOU: ").strip()
    except (EOFError,KeyboardInterrupt):
        break

    if not question:
        continue

    if question=="/exit":
        break

    if question=="/status":

        print("MASTER AUDIT:",memory.status())
        continue

    start = time.perf_counter()

    result = construct(question)

    print("BUBBLES:",result["answer"])
    print("KNOWLEDGE STATUS:",result["status"])
    print("EVIDENCE:",len(result["evidence"]))
    print("RESPONSE MS:",round(
        (time.perf_counter()-start)*1000,3
    ))

print("BUBBLES SESSION CLOSED")
