import re
import time
from reason import investigate, tokens
from intent import resolve, teach

def clean(text):
    text = re.sub(
        r'https?://[^\s<>]+', ' ', text
    )
    return re.sub(r'\s+', ' ', text).strip()

def receive():
    print("\nOMNI INPUT")
    print("Paste complete message.")
    print("Type /send on its own line.")

    lines = []

    while True:
        line = input()

        if line.strip() == "/send":
            return "\n".join(lines)

        if line.strip() == "/exit":
            return None

        lines.append(line)

def respond(raw):
    start = time.monotonic()
    text = clean(raw)

    if not text:
        return

    questions = re.findall(
        r'[^.!?\n]+\?', text
    )

    print("\n=== INPUT GATE ===")
    print("CHARACTERS:", len(raw))
    print("CLEAN CHARACTERS:", len(text))
    print("LINES:", len(raw.splitlines()))
    print("QUESTIONS:", len(questions))

    if len(raw.splitlines()) > 3:
        print("Document received.")
        focus = input(
            "What should I determine from it? "
        ).strip()

        if not focus:
            print("Awaiting a specific objective.")
            return
    else:
        focus = text

    print("\n=== REASON INDEX ===")
    print("OBJECTIVE:", focus)

    candidates = resolve(focus)

    if candidates:
        print("POSSIBLE MEANINGS:")

        for candidate in candidates[:3]:
            print(candidate)

    print("\n=== CONTEXTUAL VERIFICATION ===")

    evidence = investigate(focus)

    accepted = [
        e for e in evidence
        if e["coverage"] >= .55
        and len(e["matched"]) >= min(
            2, len(tokens(focus))
        )
    ]

    if not accepted:
        print("KNOWLEDGE GAP")
        print("Insufficient relevant evidence.")
        print("I need more context or knowledge.")
    else:
        for e in accepted[:3]:
            print("\nSOURCE:", e["source"])
            print("MATCHED:", e["matched"])
            print("COVERAGE:",
                  round(e["coverage"]*100,1))
            print("EVIDENCE:",
                  e["content"][:700])

    print("\nTOTAL_MS:",
          round(
              (time.monotonic()-start)*1000,
              2
          ))

print("=== OMNI BRAIN V0.2 ===")
print("Complete-message input gate enabled.")

while True:
    try:
        raw = receive()

        if raw is None:
            break

        respond(raw)

    except (EOFError, KeyboardInterrupt):
        break
    except Exception as error:
        print("RECOVERABLE ERROR:", error)
