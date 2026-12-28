import json
import random
import hashlib
from pathlib import Path

LIBRARY = Path(__file__).parent / "verified_components"
LIBRARY.mkdir(exist_ok=True)

PATTERNS = {
    "sum": "sum(v)",
    "maximum": "max(v) if v else None",
    "minimum": "min(v) if v else None",
    "sort": "sorted(v)",
    "unique": "list(dict.fromkeys(v))",
    "even": "[x for x in v if x % 2 == 0]",
    "odd": "[x for x in v if x % 2 != 0]",
    "positive": "[x for x in v if x > 0]",
    "reverse": "v[::-1]",
    "frequency": "{x:v.count(x) for x in set(v)}",
    "average": "sum(v)/len(v) if v else None",
    "count": "len(v)"
}

REFERENCES = {
    "sum": sum,
    "maximum": lambda v:max(v,default=None),
    "minimum": lambda v:min(v,default=None),
    "sort": sorted,
    "unique": lambda v:[x for i,x in enumerate(v)
                        if x not in v[:i]],
    "even": lambda v:[x for x in v if not x & 1],
    "odd": lambda v:[x for x in v if x & 1],
    "positive": lambda v:list(filter(lambda x:x>0,v)),
    "reverse": lambda v:list(reversed(v)),
    "frequency": lambda v:dict(
        __import__("collections").Counter(v)),
    "average": lambda v:sum(v)/len(v) if v else None,
    "count": len
}

LIST_OUTPUT = {
    "sort","unique","even","odd",
    "positive","reverse"
}

def build(operations):
    if not 1 <= len(operations) <= 8:
        raise ValueError("Invalid operation count")

    for i,name in enumerate(operations):
        if name not in PATTERNS:
            raise ValueError("Unknown operation")
        if i < len(operations)-1:
            if name not in LIST_OUTPUT:
                raise ValueError("Incompatible output")

    print("[RED]", " -> ".join(operations))

    source = "def process(v):\n"

    for name in operations:
        source += "    v = " + PATTERNS[name] + "\n"

    source += "    return v\n"

    namespace = {"__builtins__": {
        "sum":sum,"max":max,"min":min,
        "sorted":sorted,"list":list,
        "dict":dict,"set":set,"len":len
    }}

    exec(compile(source,"<builder>","exec"),namespace)

    print("[GREEN] Program generated")

    rng = random.Random(327)
    cases = [[],[0],[1],[-1],[1,1,2]]

    for _ in range(1000):
        cases.append([
            rng.randint(-100,100)
            for _ in range(rng.randint(0,50))
        ])

    for values in cases:
        expected = values[:]

        for name in operations:
            expected = REFERENCES[name](expected)

        actual = namespace["process"](values[:])

        if actual != expected:
            raise RuntimeError("Verification failed")

    print("[PINK] PASS:",len(cases))

    digest = hashlib.sha256(
        source.encode()
    ).hexdigest()

    path = LIBRARY / (
        "_".join(operations)+"_"+digest[:12]+".py"
    )

    if path.exists():
        if path.read_text() != source:
            raise RuntimeError("File conflict")
    else:
        path.write_text(source)

    receipt = {
        "operations":operations,
        "answer":source,
        "file":str(path),
        "digest":digest,
        "tests_passed":len(cases),
        "status":"generated_tested"
    }

    with (LIBRARY/"receipts.jsonl").open("a") as f:
        f.write(json.dumps(receipt)+"\n")

    print("[BLACK] Saved:",path.name)
    return receipt

if __name__ == "__main__":
    jobs = [[name] for name in PATTERNS]

    jobs += [
        ["even","unique","sort"],
        ["positive","sort","sum"],
        ["odd","unique","count"],
        ["unique","sort","reverse"],
        ["positive","even","average"],
        ["sort","frequency"]
    ]

    total = 0

    for job in jobs:
        total += build(job)["tests_passed"]

    print("=== BUILD COMPLETE ===")
    print("PROGRAMS:",len(jobs))
    print("TESTS PASSED:",total)
    print("DIRECTORY:",LIBRARY)
