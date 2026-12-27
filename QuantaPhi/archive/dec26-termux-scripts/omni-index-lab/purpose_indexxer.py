import json
import re
import unified_indexxer as idx

ALIASES = {
    "boolean": {"logic","logical"},
    "arithmetic": {"addition","calculation"},
    "reasoning": {"inference","deduction"},
    "indexing": {"index","indexer","indexxer"},
    "prediction": {"predictive","forecast"},
    "processor": {"cpu"},
    "memory": {"storage"},
}

STOP = idx.STOP | {
    "work","works","explain","describe",
    "please","understand"
}

def normalize(word):

    if len(word)>4 and word.endswith("ies"):
        return word[:-3]+"y"

    if len(word)>3 and word.endswith("s"):
        if not word.endswith(("ss","us","is")):
            return word[:-1]

    return word

def terms(text):

    return {
        normalize(w)
        for w in re.findall(r"\w+",text.lower())
        if w not in STOP
    }

def expand(words):

    result = set(words)

    for word in words:
        result.update(ALIASES.get(word,set()))

    return result

def search(question,limit=5):

    original = terms(question)
    expanded = expand(original)

    if not original:
        return []

    candidates = {}

    for word in expanded:

        for variant in {word,word+"s"}:

            for item in idx.search(variant,500):
                candidates[item["number"]] = item

    ranked = []

    for item in candidates.values():

        try:
            packet = json.loads(item["content"])
            record = packet["record"]
            category = packet["category"]
        except (ValueError,KeyError,TypeError):
            continue

        subject = str(record.get(
            "subject",
            record.get("extracted_concept","")
        ))

        relation = str(record.get(
            "relation",""
        )).replace("_"," ")

        obj = str(record.get("object",""))

        subject_words = terms(subject)
        object_words = terms(obj)
        relation_words = terms(relation)

        score = (
            20*len(original & subject_words)
            + 8*len(original & object_words)
            + 5*len(original & relation_words)
            + 6*len(expanded & subject_words)
            + 2*len(expanded & object_words)
        )

        if original <= subject_words:
            score += 25

        if category=="knowledge_fact":
            score += 5

        if category=="derived_knowledge":
            score += 3

        if subject.startswith("integer "):
            if "integer" not in original:
                score -= 15

        if score<=0:
            continue

        if subject and relation and obj:
            statement = f"{subject} {relation} {obj}"
        else:
            statement = subject or category

        ranked.append({
            "number":item["number"],
            "subject":subject,
            "statement":statement,
            "category":category,
            "status":item["status"],
            "score":score
        })

    ranked.sort(
        key=lambda r:(-r["score"],r["number"])
    )

    return ranked[:limit]

# LINGUISTIC_NORMALIZATION_V1

_previous_normalize = normalize

WORD_FORMS = {
    "indexes": "index",
    "indices": "index",
    "indexing": "index",
    "matrices": "matrix",
    "vertices": "vertex",
    "processes": "process",
    "addresses": "address",
    "memories": "memory",
    "buses": "bus",
    "classes": "class",
    "analyses": "analysis",
    "categories": "category",
    "technologies": "technology",
    "operations": "operation",
    "processors": "processor",
    "circuits": "circuit",
    "instructions": "instruction"
}

def normalize(word):

    word = word.lower()

    if word in WORD_FORMS:
        return WORD_FORMS[word]

    return _previous_normalize(word)

ALIASES.update({
    "index": {"indexing","indexes","indices"},
    "cpu": {"processor"},
    "processor": {"cpu"},
    "addition": {"arithmetic"},
    "arithmetic": {"addition","calculation"},
    "reasoning": {"inference","deduction"},
    "inference": {"reasoning","deduction"}
})
