"""Script 141. Default = backup, local examination, non-overwriting install, exit."""
import argparse
import io
import json
import os
from pathlib import Path
import sqlite3
import sys
import zipfile

from bubbles_141 import request
from preserve import Stop, private, snapshot, verify

APP = Path(sys.path[0]).resolve()
HOME = Path.home().resolve()
FILES = ("__main__.py", "bubbles_141.py", "engine.py", "preserve.py", "recall.py")


def sources():
    if APP.is_dir():
        return {name: (APP / name).read_bytes() for name in FILES}
    with zipfile.ZipFile(APP) as z:
        return {name: z.read(name) for name in FILES}


def archive(files):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name in FILES:
            z.writestr(zipfile.ZipInfo(name), files[name])
    return buf.getvalue()


def add_new(path, data):
    if os.path.lexists(path):
        if path.is_symlink() or not path.is_file() or path.read_bytes() != data:
            raise Stop("Destination differs. No existing file replaced.")
        return
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    if path.read_bytes() != data:
        raise Stop("Install readback failed.")


def install(store):
    files = sources()
    dest = store / "Bubbles141.zip"
    add_new(dest, archive(files))
    print("LOCAL APP OK   ~/.bubbles-141/Bubbles141.zip")
    brain = HOME / "BubblesOS/brain"
    if not brain.is_dir():
        print("BUBBLESOS PENDING   ~/BubblesOS/brain not found")
        return
    if brain.resolve() != brain:
        raise Stop("BubblesOS location is a symlink. Adapter skipped.")
    add_new(brain / "bubbles_141.py", files["bubbles_141.py"])
    print("BUBBLESOS ADAPTER OK   ~/BubblesOS/brain/bubbles_141.py")


def exam():
    # Only aggregate results leave this function. No test documents are written.
    first = request("What do you know about Silver Atlas?", app=APP)
    direct = request("How many records does Silver Atlas contain?", app=APP)
    follow = request("How many records does it contain?", first["topic"], app=APP)
    reset = request("How many records does it contain?", app=APP)
    import re
    def known(row):
        return row["evidence"] > 0 and bool(re.search(r"\b73\s+records\b", row["reply"], re.I))
    checks = {"overview": known(first), "direct": known(direct), "follow-up": known(follow),
              "reset": reset["status"] == "clarify" and reset["evidence"] == 0}
    for name, passed in checks.items():
        print("EXAM", name, "PASS" if passed else "UNRESOLVED")
    return all(checks.values())


def chat():
    topic = ""
    print("Local recall only. /reset clears the topic. /exit closes this session.")
    while True:
        try:
            q = input("YOU: ").strip()
        except EOFError:
            break
        if q in ("/exit", "/quit"):
            break
        if q == "/reset":
            topic = ""
        elif q:
            item = request(q, topic, app=APP)
            topic = item["topic"]
            print("BUBBLES:", item["reply"])
            print("STATUS:", item["status"], " EVIDENCE:", item["evidence"])


def main():
    os.umask(0o077)
    if sys.argv[1:] == ["_worker"]:
        from engine import worker
        worker()
        return 0
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", default="setup",
                        choices=("setup", "backup", "live", "backup-live", "verify", "restore", "ask", "chat", "exam"))
    parser.add_argument("backup_id", nargs="?")
    args = parser.parse_args()
    if args.action == "ask":
        data = json.loads(sys.stdin.buffer.read(16385))
        if not isinstance(data, dict) or set(data) - {"question", "prior"}:
            raise Stop("Expected a question and optional prior topic.")
        print(json.dumps(request(data["question"], data.get("prior", ""), app=APP)))
    elif args.action == "chat":
        chat()
    elif args.action == "exam":
        return 0 if exam() else 2
    else:
        store = private(HOME / ".bubbles-141")
        if args.action in ("verify", "restore"):
            verify(HOME, store, args.backup_id, restore=args.action == "restore")
        else:
            snapshot(HOME, store, live=args.action in ("live", "backup-live"))
            if args.action in ("setup", "live"):
                passed = exam()
                install(store)
                if not passed:
                    print("EXAM INCOMPLETE   Check the original Silver Atlas document locally.")
                    return 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Stop as e:
        sys.exit("STOP   " + str(e))
    except KeyboardInterrupt:
        sys.exit("Cancelled.")
    except RuntimeError:
        sys.exit("STOP   Local engine check failed. Confirm the Script 140 modules are present and readable.")
    except sqlite3.Error:
        sys.exit("STOP   SQLite check failed. Keep the original lab intact.")
    except Exception as e:
        sys.exit("STOP   " + type(e).__name__ + "   No private details displayed.")
