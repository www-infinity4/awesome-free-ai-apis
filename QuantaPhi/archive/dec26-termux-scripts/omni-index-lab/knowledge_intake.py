import hashlib
import pathlib
import os
import time

BASE = pathlib.Path(__file__).resolve().parent
INBOX = BASE / "knowledge-inbox"
CORPUS = BASE / "corpus"

ALLOWED = {
    ".txt", ".md", ".rst"
}

def ingest():
    added = 0
    duplicates = 0
    total = 0
    start = time.monotonic()

    for path in INBOX.rglob("*"):
        if path.is_symlink():
            continue

        if not path.is_file():
            continue

        if path.suffix.lower() not in ALLOWED:
            continue

        if path.stat().st_size > 2000000:
            continue

        raw = path.read_bytes()

        if not raw.strip():
            continue

        digest = hashlib.sha256(raw).hexdigest()
        dest = CORPUS / (digest + ".md")

        if dest.exists():
            duplicates += 1
            continue

        temp = CORPUS / (
            "." + digest + ".tmp"
        )

        temp.write_bytes(raw)
        os.replace(temp,dest)

        added += 1
        total += len(raw)

        print("LEARN:",path.name,len(raw))

    print("NEW_DOCUMENTS:",added)
    print("DUPLICATES:",duplicates)
    print("NEW_BYTES:",total)
    print("CORPUS_FILES:",
          len(list(CORPUS.glob("*.md"))))
    print("SECONDS:",
          round(time.monotonic()-start,3))

if __name__ == "__main__":
    ingest()
