import sqlite3
import re
import sys
import time
import hashlib
from collections import Counter

def investigate(topic, limit=10):
    db = sqlite3.connect(
        "file:reading_intake.db?mode=ro",
        uri=True
    )

    pattern = re.compile(
        r"\b" + re.escape(topic.strip()) + r"\b",
        re.I
    )

    findings = []
    seen = set()

    for digest, repo, content in db.execute("""
        SELECT digest, repository, content
        FROM reading_queue
    """):
        if not pattern.search(content):
            continue

        for number, line in enumerate(
            content.splitlines(), 1
        ):
            if not pattern.search(line):
                continue

            for sentence in re.split(
                r"(?<=[.!?])\s+", line
            ):
                sentence = sentence.strip()

                if not pattern.search(sentence):
                    continue

                if not 35 <= len(sentence) <= 400:
                    continue

                if re.search(
                    r"token|password|secret|credential|"
                    r"api.key|authorization|private.key",
                    sentence, re.I
                ):
                    continue

                if re.search(
                    r"https?://|@|[A-Za-z0-9_-]{32,}",
                    sentence
                ):
                    continue

                words = re.findall(
                    r"[a-zA-Z]+", sentence
                )

                if len(words) < 7:
                    continue

                if sentence.count("_") > 2:
                    continue

                normalized = " ".join(
                    sentence.lower().split()
                )

                identity = hashlib.sha256(
                    normalized.encode()
                ).hexdigest()

                if identity in seen:
                    continue

                seen.add(identity)

                score = 1

                if re.search(
                    r"\b(is|means|provides|uses|"
                    r"contains|supports|enables|"
                    r"requires|allows)\b",
                    sentence, re.I
                ):
                    score += 3

                findings.append({
                    "statement": sentence,
                    "repository": repo,
                    "document": digest[:16],
                    "line": number,
                    "score": score,
                    "status": "unverified"
                })

    db.close()

    findings.sort(
        key=lambda x: x["score"],
        reverse=True
    )

    return findings[:limit]

if __name__ == "__main__":
    start = time.monotonic()
    topic = " ".join(sys.argv[1:]) or "intelligence"

    print("INVESTIGATING:", topic)

    findings = investigate(topic)

    for i, item in enumerate(findings, 1):
        print("\nSTATEMENT", i)
        print(item["statement"])
        print("REPOSITORY:", item["repository"])
        print("DOCUMENT:", item["document"])
        print("LINE:", item["line"])
        print("STATUS:", item["status"])

    print("\nSTATEMENTS:", len(findings))
    print("SECONDS:", round(
        time.monotonic()-start, 4
    ))
