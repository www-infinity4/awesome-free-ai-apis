import re
import sys
from statement_intelligence import investigate

MEANINGS = {
    "memory": {
        "conversational memory": {
            "conversation", "chat", "persistchat",
            "note", "retention", "dialogue"
        },
        "computer memory": {
            "ram", "allocation", "buffer",
            "bytes", "mib", "hardware"
        },
        "persistent storage": {
            "database", "sqlite", "storage",
            "checkpoint", "disk", "persistent"
        },
        "associative memory": {
            "association", "concept", "recall",
            "retrieval", "relationship"
        }
    },
    "intelligence": {
        "artificial intelligence": {
            "reasoning", "learning", "model",
            "prediction", "inference", "knowledge"
        },
        "android software": {
            "android", "package", "settings",
            "apk", "system"
        }
    },
    "image": {
        "visual recognition": {
            "vision", "recognition", "object",
            "pixel", "classification"
        },
        "media storage": {
            "photo", "gallery", "archive",
            "storage", "album"
        },
        "web presentation": {
            "preview", "html", "card",
            "thumbnail", "crawler"
        }
    }
}

def words(text):
    return set(re.findall(
        r"[a-z0-9]+", text.lower()
    ))

def differentiate(topic, context=""):
    topic = topic.lower().strip(" .?!")
    findings = investigate(topic, limit=50)
    senses = MEANINGS.get(topic, {})
    groups = {}

    for item in findings:
        vocabulary = words(item["statement"])

        ranked = sorted(
            [
                (len(vocabulary & terms), meaning)
                for meaning, terms in senses.items()
            ],
            reverse=True
        )

        if not ranked or ranked[0][0] == 0:
            meaning = "unclassified"

        elif len(ranked)>1 and (
            ranked[0][0] == ranked[1][0]
        ):
            meaning = "ambiguous"

        else:
            meaning = ranked[0][1]

        groups.setdefault(meaning, []).append(item)

    context_words = words(context)

    preferences = sorted(
        [
            (len(context_words & terms), meaning)
            for meaning, terms in senses.items()
        ],
        reverse=True
    )

    selected = None

    if preferences and preferences[0][0]>0:
        if len(preferences)==1 or (
            preferences[0][0]>preferences[1][0]
        ):
            selected = preferences[0][1]

    return groups, selected

if __name__ == "__main__":
    topic = sys.argv[1] if len(sys.argv)>1 else "memory"
    context = " ".join(sys.argv[2:])

    groups, selected = differentiate(topic, context)

    print("SUBJECT:", topic)
    print("SELECTED MEANING:", selected or "Undetermined")

    for meaning, findings in groups.items():
        print("\nMEANING:", meaning)
        print("EVIDENCE:", len(findings))

        for item in findings[:2]:
            print("-", item["statement"])
            print("  SOURCE:", item["document"],
                  "LINE:", item["line"])

    print("\nSTATUS: semantic candidates")
