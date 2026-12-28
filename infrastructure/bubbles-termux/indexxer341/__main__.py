"""Bubbles 341 for Termux. Python 3.10+ with SQLite. No installation required."""
import argparse
import json
import sys

from dialogue import Chat


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", default="chat", choices=["chat", "ask", "unified", "test"])
    parser.add_argument("question", nargs="?")
    args = parser.parse_args()
    if args.mode == "test":
        import checks
        return checks.run()
    chat = Chat()
    if args.mode == "ask":
        if args.question is None:
            req = json.loads(sys.stdin.buffer.read(16385))
            if not isinstance(req, dict) or not isinstance(req.get("prior", ""), str):
                parser.error("Expected a question and optional prior topic.")
            chat.topic = req.get("prior", "")
            question = req["question"]
        else:
            question = args.question
        if isinstance(question, str) and question.strip().casefold().startswith("/inspect"):
            parser.error("Use chat for a printed inspection.")
        print(json.dumps(chat.turn(question), ensure_ascii=False))
        return 0
    print("BUBBLES 341  ·  " + ("Unified Indexxers" if args.mode == "unified" else "Local English and math"))
    print("Ask a question. Type /help for examples or /exit to finish.")
    while True:
        try:
            q = input("YOU: " if sys.stdin.isatty() else "").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if q.casefold() in ("/exit", "/quit"):
            break
        if q:
            item = chat.turn(q, inspect=args.mode == "unified")
            if item["reply"]:
                label = "BUBBLES (saved, unverified)" if item["evidence"] else "BUBBLES"
                print(label + ": " + item["reply"], flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
