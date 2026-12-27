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

        # LIVE_RESONANCE_V3
        import re
        match = re.match(
            r"^(?:/explore|explore|tell me about)\s+(.+)$",
            text.strip(), re.I
        )
        if match:
            from resonance_recall import recall
            topic = match.group(1).strip()
            # STATEMENT_INTELLIGENCE_V1
            from statement_intelligence import investigate
            
            clean_topic = topic.strip(" .?!")
            statements = investigate(clean_topic, limit=5)
            
            print("BUBBLES: Investigating", clean_topic)
            
            if statements:
                print("Here is what my documents contain:")
            
                for item in statements:
                    print("-", item["statement"])
                    print("  SOURCE:", item["repository"],
                          item["document"],
                          "LINE:", item["line"])
            
                print("STATUS: Retrieved, not independently verified.")
            else:
                print("No complete statements found.")
            
            print("RELATED CONCEPTS:")
            findings = recall(topic)
            print("BUBBLES: Exploring", topic)
            for item in findings[:15]:
                print(" -> ".join(item["path"]),
                      "| Documents:", item["shared_documents"])
            if not findings:
                print("No explored associations yet.")
            print("ASSOCIATIONS:", len(findings))
            print("STATUS: candidate relationships")
            continue
        # FINANCIAL_REASONING_V1
        from financial_intent import answer as financial_answer
        if len(text) < 350 and "\n" not in text:
            financial = financial_answer(text)
            if financial is not None:
                print("BUBBLES:",financial)
                print("MODE: FINANCIAL REASONING")
                print("TRANSACTIONS EXECUTED: 0")
                continue
        # IDENTITY_REASONING_V1
        from identity_reasoning import answer as identity_answer
        if len(text) < 350 and "\n" not in text:
            identity = identity_answer(text)
            if identity is not None:
                print("BUBBLES:",identity)
                print("MODE: IDENTITY AND CAPABILITY")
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

        # EXPLORATION_ROUTING_V1
        from conversation_intent import interpret
        exploration = interpret(text)
        if exploration:
            text = exploration['question']
            print('EXPLORATION:', text)
            category = 'QUESTION'
        else:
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


        # NATURAL_RECALL_V1
        from natural_recall import answer

        recalled = answer(text)

        if recalled is not None:

            print("BUBBLES:",recalled)

            print("RESPONSE MS:",round(
                (time.perf_counter()-start)*1000,3
            ))

            continue

        # SUBJECT_CONTAINMENT_V1
        from subject_containment import answer as contained_answer
        contained = contained_answer(text)
        if contained["dimension"] in ("WHO","WHEN","WHAT","HOW","WHY"):
            if contained["accepted"]:
                print("BUBBLES:")
                for evidence in contained["accepted"]:
                    print(evidence["statement"])
                print("EVIDENCE: stored memory; factual verification pending")
                continue
            elif contained["dimension"] in ("WHO","WHEN"):
                print("BUBBLES: I have insufficient evidence to answer that.")
                continue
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
