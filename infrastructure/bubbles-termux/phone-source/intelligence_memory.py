import atomic_memory as a
import hashlib
import json
import sqlite3

CAPACITY = 10**12

SOURCES = {
    "bubbles",
    "primary_indexxer",
    "meta_indexxer",
    "predictive_phi",
    "omni",
    "associative",
    "catalog",
    "containment"
}

STATUSES = {
    "unverified",
    "observed",
    "tested",
    "verified"
}

def remember(source,content,status="unverified"):

    if source not in SOURCES:
        raise ValueError("Unknown source")

    if status not in STATUSES:
        raise ValueError("Unknown status")

    if not isinstance(content,str) or not content.strip():
        raise ValueError("Empty memory")

    if len(content.encode())>1000000:
        raise ValueError("Memory too large")

    packet = {
        "source":source,
        "content":content,
        "status":status
    }

    payload = json.dumps(
        packet,
        sort_keys=True,
        ensure_ascii=False
    ).encode()

    digest = hashlib.sha256(payload).digest()

    number = int.from_bytes(
        digest[:8],"big"
    ) % CAPACITY

    for attempt in range(100):

        try:
            a.commit([(number,payload)])
            return number

        except sqlite3.IntegrityError:

            db = a.connect()

            try:
                row = db.execute(
                    "SELECT content FROM memory "
                    "WHERE number=?",(number,)
                ).fetchone()
            finally:
                db.close()

            if row and row[0]==payload:
                return number

            if row is None:
                raise

            number = (number+1)%CAPACITY

    raise RuntimeError("Address allocation failed")

def recall(number):

    db = a.connect()

    try:
        row = db.execute(
            "SELECT content,digest,address "
            "FROM memory WHERE number=?",
            (number,)
        ).fetchone()
    finally:
        db.close()

    if row is None:
        return None

    content,digest,path = row

    if hashlib.sha256(content).hexdigest()!=digest:
        raise ValueError("Memory corruption")

    if path!=a.address(number):
        raise ValueError("Address corruption")

    result = json.loads(content)
    result["number"] = number
    result["address"] = path

    return result

def status():
    return a.audit()
