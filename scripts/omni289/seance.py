"""Read the Seance AI note offline. Run python scripts/omni289/seance.py [--json] [--text TEXT]."""
import argparse
import json
from pathlib import Path
import re

if __package__:
    from . import omni
else:
    import omni

NOTE = Path(__file__).resolve().parents[2] / ".claude" / "Seance AI"
TOKEN = re.compile(r"https?://\S+|\w+|[^\w\s]")


def read(text):
    tokens = []
    for match in TOKEN.finditer(text):
        value = match.group()
        item = dict(text=value, offset=match.start())
        if value.startswith(("https://", "http://")):
            item["kind"] = "link"
        elif not re.match(r"\w", value):
            item["kind"] = "punctuation"
        elif value.casefold() in omni.INDEX:
            item["kind"] = "known"
            item["group"] = omni.unpack(omni.pack(value))["group"]
        else:
            item["kind"] = "unknown"
        tokens.append(item)
    return dict(text=text, tokens=tokens, matches=sum(t["kind"] == "known" for t in tokens))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--text", help="Read this text instead of the saved note")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        report = read(NOTE.read_text(encoding="utf-8") if args.text is None else args.text)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
        return
    print("Seance AI | offline text only | Omni 289")
    print(report["text"])
    print("Dictionary matches:", report["matches"])
    for token in report["tokens"]:
        print(token["offset"], token["text"], "->", token.get("group", token["kind"]))


if __name__ == "__main__":
    main()
