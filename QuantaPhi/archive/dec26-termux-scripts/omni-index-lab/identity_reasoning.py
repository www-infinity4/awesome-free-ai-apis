import sqlite3
import re
from operational_intent import interpret

def components():

    with sqlite3.connect(
        "file:logic.db?mode=ro",uri=True
    ) as db:

        return db.execute("""
            SELECT component,purpose,availability
            FROM self_knowledge
            ORDER BY component
        """).fetchall()

def answer(question):

    intent = interpret(question)
    text = question.lower()

    if intent == "SELF_IDENTITY":

        if "python" in text and "creator" in text:
            return (
                "No. Guido van Rossum created Python. "
                "I am Bubbles, a local software "
                "intelligence engine using Python."
            )

        available = [
            name for name,purpose,status
            in components()
            if status == "PRESENT"
        ]

        return (
            "I am Bubbles. My registered components "
            "include "+", ".join(available)+"."
        )

    if intent == "CAPABILITY":

        if re.search(
            r"\b(google|stream|internet|network)\b",
            text
        ):
            return (
                "I have local retrieval and a public "
                "educational retrieval module. "
                "I have no established connection "
                "to Google's internal data streams."
            )

        matches = []

        for name,purpose,status in components():

            words = set(re.findall(
                r"\w+",purpose.lower()
            ))

            query = set(re.findall(r"\w+",text))

            if words & query and status == "PRESENT":
                matches.append(name+": "+purpose)

        if matches:
            return (
                "Potentially relevant installed "
                "components: "+"; ".join(matches)
                +". Execution has not been verified."
            )

        return "That capability has not been established."

    if intent == "ABSTRACT_REASONING":

        if re.search(r"eternity|forever|immortality",text):
            return (
                "Human biological life is finite. "
                "Software memories may persist through "
                "storage and maintenance, but eternal "
                "existence cannot be guaranteed."
            )

        return "I need more evidence to reason about that."

    return None

if __name__ == "__main__":

    tests = [
        "Who are you?",
        "Do you consider yourself Python creator?",
        "Can you search a stream Google connects to?",
        "Can you perform logical inference?",
        "Can you perform knowledge indexing?",
        "Do we live for eternity?",
        "Can you teleport?"
    ]

    for question in tests:

        print("\nQUESTION:",question)
        print("BUBBLES:",answer(question))

    print("\nIDENTITY EXAMINATION COMPLETE")
