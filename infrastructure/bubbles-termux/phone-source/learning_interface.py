import sqlite3
import json
from comprehension_memory import understand, correct
from adaptive_intent import CATEGORIES
from comprehension import classify

def handle(text):

    if text == "/learning":
        db = sqlite3.connect("logic.db")

        try:
            rows = db.execute("""
                SELECT example,category
                FROM adaptive_intent
                ORDER BY created DESC
                LIMIT 20
            """).fetchall()
        finally:
            db.close()

        return json.dumps({
            "learned_examples": [
                {"text":t,"category":c}
                for t,c in rows
            ]
        },indent=2)

    if text.startswith("/teach "):

        payload = text[7:].strip()

        if "|" not in payload:
            return "Usage: /teach CATEGORY | sentence"

        category,sentence = payload.split("|",1)
        category = category.strip().upper()
        sentence = sentence.strip()

        if category not in CATEGORIES:
            return "Invalid category"

        if not sentence or len(sentence)>500:
            return "Invalid teaching example"

        if classify(sentence) in {
            "CODE","COMMAND","DOCUMENT"
        }:
            return "Protected input type"

        correct(sentence,category)

        return (
            "LEARNED: "+category+
            " | "+sentence
        )

    if text.startswith("/understand "):

        sentence = text[12:].strip()

        return (
            "UNDERSTOOD AS: "+
            str(understand(sentence))
        )

    return None


import os
import select
import sys

def receive():

    print("You> ",end="",flush=True)

    fd = sys.stdin.fileno()
    first = os.read(fd,65536)

    if not first:
        return "/exit"

    chunks = [first]

    while select.select([fd],[],[],1.2)[0]:

        chunk = os.read(fd,65536)

        if not chunk:
            break

        chunks.append(chunk)

    return b"".join(chunks).decode(
        "utf-8",errors="replace"
    ).strip()

if __name__=="__main__":

    print("BUBBLES BUFFERED LEARNING")
    print("Multiline intake enabled")
    print("/teach CATEGORY | sentence")
    print("/understand sentence")
    print("/learning")
    print("/exit")

    while True:

        try:
            text = receive()
        except (EOFError,KeyboardInterrupt):
            break

        if not text:
            continue

        if text == "/exit":
            break

        if "\n" not in text:
            result = handle(text)
        else:
            result = None

        if result is None:
            category = understand(text)

            result = (
                str(category)
                + " | CHARACTERS: "
                + str(len(text))
                + " | LINES: "
                + str(len(text.splitlines()))
            )

        print("Bubbles>",result)

