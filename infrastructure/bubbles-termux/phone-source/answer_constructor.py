import purpose_indexxer as p
import re

def construct(question):

    query = p.terms(question)
    expanded = p.expand(query)

    results = p.search(question,12)

    evidence = []
    seen = set()

    for item in results:

        if item["category"] not in {
            "knowledge_fact",
            "derived_knowledge"
        }:
            continue

        subject = p.terms(item["subject"])

        if not subject & expanded:
            continue

        statement = item["statement"]

        if statement in seen:
            continue

        seen.add(statement)
        evidence.append(item)

    if not evidence:
        return {
            "answer": (
                "I do not have enough relevant "
                "knowledge to answer that reliably."
            ),
            "status":"knowledge_gap",
            "evidence":[]
        }

    strongest = evidence[0]["score"]

    selected = [
        item for item in evidence
        if item["score"] >= strongest*0.55
    ][:5]

    sentences = []

    for item in selected:

        text = item["statement"].strip()

        text = re.sub(
            r"\s+"," ",text
        )

        sentences.append(
            text[0].upper()+text[1:].rstrip(".")+"."
        )

    return {
        "answer":" ".join(sentences),
        "status":"library_based_unverified",
        "evidence":[
            {
                "number":item["number"],
                "statement":item["statement"],
                "rank":item["score"],
                "status":item["status"]
            }
            for item in selected
        ]
    }
