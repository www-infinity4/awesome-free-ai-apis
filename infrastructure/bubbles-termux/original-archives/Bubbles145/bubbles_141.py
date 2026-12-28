"""BubblesOS opt-in Python point of entry. No service, credentials or cloud fallback."""
import json
import os
from pathlib import Path
import subprocess
import sys


def local_env():
    keep = ("HOME", "PATH", "PREFIX", "TMPDIR", "LANG", "LC_ALL",
            "ANDROID_ROOT", "ANDROID_DATA", "LD_LIBRARY_PATH", "SYSTEMROOT")
    return {k: os.environ[k] for k in keep if k in os.environ}


def request(question, prior="", *, app=None):
    if not isinstance(question, str) or not isinstance(prior, str):
        raise ValueError("Question and topic must be text.")
    archive = "Bubbles145.zip" if Path(__file__).name == "bubbles_145.py" else "Bubbles141.zip"
    path = app or Path.home() / ".bubbles-141" / archive
    args = [sys.executable, "-I", "-B", "-S", str(path), "_worker"]
    data = json.dumps({"question": question, "prior": prior}, ensure_ascii=True).encode("ascii")
    if len(data) > 16384:
        raise ValueError("Question too long.")
    try:
        child = subprocess.run(args, input=data, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, timeout=18, env=local_env(), check=True)
        if len(child.stdout) > 32768:
            raise ValueError
        obj = json.loads(child.stdout)
        if set(obj) != {"reply", "status", "evidence", "topic"}:
            raise ValueError
        return obj
    except (OSError, subprocess.SubprocessError, ValueError, TypeError):
        raise RuntimeError("Local Script 140 modules unavailable or incompatible.") from None


def ask(question, prior=""):
    item = request(question, prior)
    return item["reply"] + (" [unverified]" if item["evidence"] else "")


def answer(question):
    return ask(question)


if __name__ == "__main__":
    print(ask(input("YOU: ")))
