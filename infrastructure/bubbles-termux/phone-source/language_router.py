import sqlite3
import re
import sys

ROUTES = {
    "intelligence": ["Python"],
    "reasoning": ["Python"],
    "prediction": ["Python"],
    "learning": ["Python"],
    "database": ["SQL", "Python"],
    "storage": ["SQL", "Java", "Python"],
    "bank": ["SQL", "Java"],
    "retrieve": ["Java", "Python"],
    "http": ["Java", "Python"],
    "network": ["Java", "Go", "Python"],
    "android": ["Java", "Kotlin"],
    "browser": ["JavaScript"],
    "interface": ["JavaScript", "Java"],
    "website": ["JavaScript"],
    "image": ["C++", "Python"],
    "vision": ["C++", "Python"],
    "hardware": ["C", "C++"],
    "computation": ["C++", "C", "Python"],
    "integrity": ["Rust", "Python"],
    "maintenance": ["Bash", "Python"],
    "terminal": ["Bash"],
    "arithmetic": ["Python", "SQL"],
    "calculate": ["Python", "SQL"]
}

def route(task):
    db = sqlite3.connect(
        "file:reading_intake.db?mode=ro",
        uri=True
    )

    available = {
        language
        for language,status in db.execute("""
        SELECT language,status
        FROM language_experiments
        WHERE id IN (
            SELECT MAX(id)
            FROM language_experiments
            GROUP BY language
        )
        """)
        if status == "PASS"
    }

    db.close()

    words = set(re.findall(
        r"[a-z]+",task.lower()
    ))

    scores = {}
    evidence = {}

    for keyword,languages in ROUTES.items():
        if keyword not in words:
            continue

        for rank,language in enumerate(languages):
            if language not in available:
                continue

            scores[language] = (
                scores.get(language,0)
                + max(1,3-rank)
            )

            evidence.setdefault(
                language,[]
            ).append(keyword)

    ranked = sorted(
        scores,
        key=lambda lang: (-scores[lang],lang)
    )

    return [
        {
            "language":lang,
            "score":scores[lang],
            "criteria":evidence[lang]
        }
        for lang in ranked
    ]

if __name__ == "__main__":

    tests = [
        ("intelligence reasoning learning","Python"),
        ("retrieve http information","Java"),
        ("database bank storage","SQL"),
        ("browser website interface","JavaScript"),
        ("image vision computation","C++"),
        ("hardware","C"),
        ("terminal maintenance","Bash"),
        ("integrity","Python"),
        ("calculate arithmetic","Python")
    ]

    if len(sys.argv)>1:
        task = " ".join(sys.argv[1:])
        print("TASK:",task)
        print("ROUTING:",route(task))
    else:
        passed = 0

        for task,expected in tests:
            results = route(task)
            selected = (
                results[0]["language"]
                if results else None
            )

            ok = selected == expected
            passed += ok

            print("TASK:",task)
            print("SELECTED:",selected)
            print("STATUS:",
                  "PASS" if ok else "FAIL")
            print()

        assert not route("zqxvornith")

        print("=== LANGUAGE ROUTING RECEIPT ===")
        print("PASSED:",passed,"/",len(tests))
        print("UNKNOWN TASK: abstained")
