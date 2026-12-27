import hashlib
import sqlite3
import master_red_neon as m

def sha(data):
    return hashlib.sha256(data).digest()

def leaf(number, content):
    return sha(
        b"\x00" +
        number.to_bytes(8,"big") +
        sha(content)
    )

def root(leaves):
    level = list(leaves)

    if not level:
        return sha(b"\x02").hex()

    while len(level)>1:

        if len(level)%2:
            level.append(level[-1])

        level = [
            sha(b"\x01"+level[i]+level[i+1])
            for i in range(0,len(level),2)
        ]

    return level[0].hex()

def fingerprint():

    db = sqlite3.connect(
        f"file:{m.DATABASE}?mode=ro",
        uri=True
    )

    try:
        leaves = []

        for number,path,content,digest in db.execute("""
            SELECT number,address,content,digest
            FROM sectors ORDER BY number
        """):

            if m.address(number)!=path:
                raise ValueError("Address mismatch")

            if sha(content).hex()!=digest:
                raise ValueError("Content mismatch")

            leaves.append(leaf(number,content))

        return {
            "sectors":len(leaves),
            "root":root(leaves)
        }

    finally:
        db.close()
