import json
import hashlib
import sqlite3
import time

from synthesis_engine import (
    LIBRARY, PATTERNS, REFERENCES,
    LIST_OUTPUT, build
)

def execute(operations, values):
    if not isinstance(values, list):
        raise ValueError("List required")

    if len(values) > 1000:
        raise ValueError("Input too large")

    if any(type(x) is not int or abs(x)>10**9
           for x in values):
        raise ValueError("Bounded integers required")

    if not 1 <= len(operations) <= 8:
        raise ValueError("Invalid pipeline")

    for i, name in enumerate(operations):
        if name not in PATTERNS:
            raise ValueError("Unknown operation")
        if i < len(operations)-1:
            if name not in LIST_OUTPUT:
                raise ValueError("Incompatible stages")

    source = "def process(v):\n"

    for name in operations:
        source += "    v = "+PATTERNS[name]+"\n"

    source += "    return v\n"

    digest = hashlib.sha256(
        source.encode()
    ).hexdigest()

    path = LIBRARY / (
        "_".join(operations)+"_"+digest[:12]+".py"
    )

    if not path.exists():
        build(operations)
    else:
        print("[##] Component recalled")

    if path.read_text() != source:
        raise RuntimeError("Integrity failure")

    print("[BLUE] Source verified")

    namespace = {"__builtins__":{
        "sum":sum,"max":max,"min":min,
        "sorted":sorted,"list":list,
        "dict":dict,"set":set,"len":len
    }}

    exec(compile(source,str(path),"exec"),namespace)

    started = time.perf_counter()
    output = namespace["process"](values[:])
    elapsed = time.perf_counter()-started

    expected = values[:]

    for name in operations:
        expected = REFERENCES[name](expected)

    if output != expected:
        raise RuntimeError("Verification failed")

    print("[GREEN] Execution completed")
    print("[PINK] Result verified")

    db = sqlite3.connect(LIBRARY/"runtime.db")

    try:
        with db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS executions(
                    id INTEGER PRIMARY KEY,
                    operations TEXT,
                    input TEXT,
                    output TEXT,
                    digest TEXT,
                    elapsed REAL,
                    created REAL
                )
            """)

            db.execute("""
                INSERT INTO executions(
                    operations,input,output,
                    digest,elapsed,created
                ) VALUES(?,?,?,?,?,?)
            """,(
                json.dumps(operations),
                json.dumps(values),
                json.dumps(output),
                digest,elapsed,time.time()
            ))
    finally:
        db.close()

    print("[BLACK] Execution stored")

    return {
        "answer":output,
        "status":"component_execution_verified",
        "operations":operations,
        "digest":digest,
        "elapsed_ms":elapsed*1000
    }

if __name__ == "__main__":
    tests = [
        (["even","unique","sort"],
         [8,2,3,8,4,2],[2,4,8]),
        (["positive","sum"],
         [-10,20,30,-5],50),
        (["unique","odd","count"],
         [1,1,3,5,6],3),
        (["positive","even","average"],
         [-2,2,4,6,7],4.0),
        (["sort","frequency"],
         [3,1,3,2,1],{1:2,2:1,3:2})
    ]

    for operations,values,expected in tests:
        assert execute(
            operations,values
        )["answer"] == expected

        print("PASS:",expected)

    print("=== RUNTIME REPAIRED ===")
