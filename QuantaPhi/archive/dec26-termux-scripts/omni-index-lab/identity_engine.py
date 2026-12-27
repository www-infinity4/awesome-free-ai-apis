import re

IDENTITIES = {
    "tree": {
        "biological tree":
            "oak forest leaves soil plant wood",
        "computing tree":
            "node algorithm binary data software"
    },
    "memory": {
        "computer memory":
            "ram cpu bytes storage register",
        "human memory":
            "person recall experience brain"
    },
    "bus": {
        "computer bus":
            "cpu bits register data address",
        "transport bus":
            "driver passengers road travel"
    },
    "gate": {
        "logic gate":
            "binary boolean circuit input output",
        "physical gate":
            "fence entrance garden door"
    },
    "key": {
        "database key":
            "database table primary unique record",
        "keyboard key":
            "keyboard typing press character",
        "physical key":
            "lock door metal unlock"
    }
}

def resolve(word,context):

    words = set(re.findall(
        r"\w+",context.lower()
    ))

    candidates = []

    for identity,clues in IDENTITIES.get(
        word.lower(),{}
    ).items():

        evidence = words & set(clues.split())

        candidates.append({
            "identity":identity,
            "score":len(evidence),
            "evidence":sorted(evidence)
        })

    candidates.sort(
        key=lambda x:x["score"],
        reverse=True
    )

    if not candidates:
        return None

    if candidates[0]["score"]==0:
        return None

    if len(candidates)>1:
        if candidates[0]["score"]==candidates[1]["score"]:
            return None

    return candidates[0]

if __name__=="__main__":

    tests = [
        ("tree","oak growing in soil","biological tree"),
        ("tree","binary node algorithm","computing tree"),
        ("memory","cpu ram bytes","computer memory"),
        ("memory","person recall experience","human memory"),
        ("bus","cpu register address","computer bus"),
        ("bus","driver passengers road","transport bus"),
        ("gate","boolean circuit","logic gate"),
        ("gate","garden fence","physical gate"),
        ("key","database primary record","database key"),
        ("key","keyboard typing","keyboard key"),
        ("key","metal door lock","physical key"),
        ("tree","tell me about tree",None)
    ]

    passed = 0

    for word,context,expected in tests:

        result = resolve(word,context)

        actual = (
            result["identity"]
            if result else None
        )

        ok = actual==expected
        passed += int(ok)

        print(
            "PASS" if ok else "FAIL",
            word,"=>",actual
        )

    print("CORRECT:",passed,"/",len(tests))
    print("ACCURACY:",100*passed/len(tests))
