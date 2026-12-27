import sqlite3
import json
import re
import time
import sys

db = sqlite3.connect(
    "file:recursive_memory.db?mode=ro",
    uri=True
)

ALIASES = {
    "symmetry": ["symmetrical","symmetric"],
    "symmetrical": ["symmetry","symmetric"],
    "encoding": ["encode","encoder"],
    "index": ["indexing","indexxer"],
    "reasoning": ["reason","inference"],
    "memory": ["storage"],
    "register": ["registers"],
    "prediction": ["predictive","predict"]
}

STOP = set("""
what who where when why how which
is are was were the a an of to
in on for does do did it this
that and or about me tell explain
""".split())

def tokens(text):
    return set(re.findall(
        r"[a-z0-9_]+",text.lower()
    ))-STOP

def expand(query):
    terms = tokens(query)
    expanded = set(terms)

    for term in terms:
        expanded.update(
            ALIASES.get(term,[])
        )

    return terms,expanded

def retrieve(query):

    original,expanded = expand(query)

    if not expanded:
        return []

    marks = ",".join(
        "?" for _ in expanded
    )

    rows = db.execute(f"""
        SELECT DISTINCT
            k.digest,k.source,
            k.category,k.status,k.content
        FROM knowledge k
        JOIN terms t
        ON k.digest=t.digest
        WHERE t.term IN ({marks})
    """,tuple(expanded)).fetchall()

    results = []

    for key,source,category,status,raw in rows:

        try:
            data = json.loads(raw)
        except ValueError:
            data = raw

        if not isinstance(data,dict):
            data = {"content":str(data)}

        subject = str(data.get("subject",""))

        score = 0
        evidence = []

        if category=="knowledge_fact":

            score += 12

            if tokens(subject)&original:
                score += 20

            elif tokens(subject)&expanded:
                score += 10

            evidence.append(
                subject+" "+
                str(data.get("relation",""))
                .replace("_"," ")+" "+
                str(data.get("object",""))
            )

        elif category=="sequence_experiment":

            score += 10

            for name,value in \
                data.get("results",{}).items():

                parts = set(name.split("_"))

                if parts&expanded:
                    score += 20

                    evidence.append(
                        name.replace("_"," ")+
                        ": "+str(value)+
                        " of "+
                        str(data.get("tested","?"))
                        +" total trials"
                    )

        elif category=="encoding_test":

            if original & {
                "encoding","encoder","encode"
            }:
                score += 25

            evidence.append(
                "Encoding test: "+str(data)
            )

        elif category=="research_observation":

            if tokens(subject)&original:
                score += 5

            for item in data.get(
                "observations",[]
            ):

                excerpt = item.get("excerpt","")

                overlap = tokens(excerpt)&original

                if overlap:
                    score += min(3,len(overlap))
                    evidence.append(excerpt)

            score = min(score,10)

        if evidence:

            results.append({
                "score":score,
                "category":category,
                "status":status,
                "source":source,
                "evidence":list(
                    dict.fromkeys(evidence)
                )[:3]
            })

    return sorted(
        results,
        key=lambda x:x["score"],
        reverse=True
    )

def answer(query):

    start = time.monotonic()

    print("\nQUESTION:",query)

    results = retrieve(query)

    seen = set()

    for result in results[:5]:

        print("\nSOURCE:",result["source"])
        print("STATUS:",result["status"])
        print("RANK:",result["score"])

        for text in result["evidence"]:

            if text not in seen:
                print("-",text[:350])
                seen.add(text)

    if not results:
        print("KNOWLEDGE GAP")

    print("\nRETRIEVAL_MS:",
          round(
              (time.monotonic()-start)*1000,2
          ))

if len(sys.argv)>1:
    answer(" ".join(sys.argv[1:]))
else:
    for query in (
        "What is a register?",
        "Symmetry",
        "Encoding",
        "What is memory?",
        "Reasoning",
        "Index"
    ):
        answer(query)

db.close()
