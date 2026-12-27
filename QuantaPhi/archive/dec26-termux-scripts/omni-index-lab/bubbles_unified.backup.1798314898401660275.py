import time
import os
import select

from answer_constructor import construct
from unified_intake import classify,retain
from learning_interface import handle

import intelligence_memory as memory
import unified_indexxer as indexxer

def receive():

    print("\nYOU: ",end="",flush=True)

    data = os.read(0,65536)

    if not data:
        raise EOFError

    chunks = [data]

    while select.select([0],[],[],1.2)[0]:

        data = os.read(0,65536)

        if not data:
            break

        chunks.append(data)

    return b"".join(chunks).decode(
        "utf-8",errors="replace"
    ).strip()

print("="*45)
print("BUBBLES UNIFIED INTELLIGENCE V2")
print("Memory: CONNECTED")
print("Purpose Indexxer: CONNECTED")
print("Comprehension: CONNECTED")
print("Document intake: CONNECTED")
print("Adaptive learning: CONNECTED")
print("Commands: /status /refresh /exit")
print("="*45)

while True:

    try:

        text = receive()

        if not text:
            continue

        if text=="/exit":
            break


        # DOCUMENT_RECALL_V1
        if text.startswith("/recall "):

            from document_recall import answer

            question = text[8:].strip()

            print("BUBBLES:",answer(question))

            continue

        if text=="/status":
            print("MASTER AUDIT:",memory.status())
            continue

        if text=="/refresh":
            print("INDEX:",indexxer.build())
            continue

        if "\n" not in text:

            result = handle(text)

            if result is not None:
                print("BUBBLES:",result)
                continue

        category = classify(text)

        print("INPUT TYPE:",category)

        if category in {"DOCUMENT","CODE"}:

            receipt = retain(text,category)

            # AUTOMATIC_LEARNING_V1
            if category=="DOCUMENT" and receipt["new"]:

                from unified_learning import learn

                print("LEARNING DOCUMENT...")

                print("LEARNING RECEIPT:",learn())



            print("DOCUMENT RECEIPT:",receipt)
            print(
                "BUBBLES: Material retained "
                "for review and indexing."
            )

            continue

        if category=="DEVELOPMENT":

            print("REQUEST RECEIPT:",retain(
                text,category
            ))

            print(
                "BUBBLES: Development request "
                "retained for review."
            )

            continue

        if category=="FEEDBACK":

            print("FEEDBACK RECEIPT:",retain(
                text,category
            ))

            continue

        if category!="QUESTION":

            print(
                "BUBBLES: Please tell me "
                "what you want to explore."
            )

            continue

        start = time.perf_counter()

        result = construct(text)

        print("BUBBLES:",result["answer"])
        print("STATUS:",result["status"])
        print("EVIDENCE:",len(result["evidence"]))
        print("RESPONSE MS:",round(
            (time.perf_counter()-start)*1000,3
        ))

    except (EOFError,KeyboardInterrupt):
        break

    except Exception as error:
        print("RECOVERABLE ERROR:",str(error))

print("BUBBLES SESSION CLOSED")
