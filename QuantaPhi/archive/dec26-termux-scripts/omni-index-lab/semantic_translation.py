import re
from cognitive_resistance import perceive

def translate(question):

    text = question.lower().strip(" ?.!")
    queries = [text]

    rules = [
        (
            r"who (?:invented|created|developed) (.+)",
            [
                "{subject} began implementing",
                "{subject} creator",
                "{subject} developed by"
            ]
        ),
        (
            r"when (?:was|did) (.+?) (?:released|release)",
            [
                "{subject} first publicly released",
                "{subject} release date"
            ]
        ),
        (
            r"what is (.+)",
            ["{subject}"]
        ),
        (
            r"how does (.+?) work",
            ["{subject} function","{subject}"]
        )
    ]

    for pattern,templates in rules:

        match = re.fullmatch(pattern,text)

        if match:
            subject = match.group(1)

            queries.extend(
                template.format(subject=subject)
                for template in templates
            )

    return list(dict.fromkeys(queries))

def understand(question):

    findings = {}

    for query in translate(question):

        accepted,resisted = perceive(query)

        for item in accepted:

            number = item["number"]

            if (
                number not in findings
                or item["score"] >
                findings[number]["score"]
            ):
                findings[number] = {
                    **item,
                    "matched_query":query
                }

    return sorted(
        findings.values(),
        key=lambda x:x["score"],
        reverse=True
    )[:5]

if __name__ == "__main__":

    questions = [
        "Who invented Python?",
        "Who created Python?",
        "Who developed Python?",
        "When was Python released?",
        "What is Omni Indexxer?",
        "How does computer memory work?",
        "Who invented zqxvornith?"
    ]

    for question in questions:

        print("\nQUESTION:",question)
        print("TRANSLATIONS:",translate(question))

        results = understand(question)

        if not results:
            print("INSUFFICIENT EVIDENCE")

        for result in results:
            print(
                "UNDERSTOOD:",
                result["content"][:250],
                "| VIA:",result["matched_query"]
            )
