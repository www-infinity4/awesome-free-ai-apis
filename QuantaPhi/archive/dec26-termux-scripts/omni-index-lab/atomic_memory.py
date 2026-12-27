import sqlite3
import hashlib
import time

from hierarchical_address import address

DATABASE = "atomic_memory.db"
GENESIS = "0"*64

def connect():

    db = sqlite3.connect(DATABASE,timeout=10)

    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")

    db.executescript("""
        CREATE TABLE IF NOT EXISTS memory(
            number INTEGER PRIMARY KEY,
            address TEXT UNIQUE NOT NULL,
            content BLOB NOT NULL,
            digest TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS journal(
            sequence INTEGER PRIMARY KEY,
            number INTEGER NOT NULL,
            digest TEXT NOT NULL,
            previous TEXT NOT NULL,
            fingerprint TEXT NOT NULL,
            created REAL NOT NULL
        );
    """)

    return db

def fingerprint(previous,number,digest):

    return hashlib.sha256(
        bytes.fromhex(previous)
        + number.to_bytes(8,"big")
        + bytes.fromhex(digest)
    ).hexdigest()

def commit(records):

    db = connect()

    try:
        with db:
            db.execute("BEGIN IMMEDIATE")

            row = db.execute("""
                SELECT fingerprint FROM journal
                ORDER BY sequence DESC LIMIT 1
            """).fetchone()

            previous = row[0] if row else GENESIS
            count = 0

            for number,content in records:

                path = address(number)

                if isinstance(content,str):
                    content = content.encode()

                if not isinstance(content,bytes):
                    raise TypeError("Bytes required")

                digest = hashlib.sha256(
                    content
                ).hexdigest()

                current = fingerprint(
                    previous,number,digest
                )

                db.execute("""
                    INSERT INTO memory
                    VALUES(?,?,?,?)
                """,(number,path,content,digest))

                db.execute("""
                    INSERT INTO journal(
                        number,digest,previous,
                        fingerprint,created
                    ) VALUES(?,?,?,?,?)
                """,(
                    number,digest,previous,
                    current,time.time()
                ))

                previous = current
                count += 1

            return count,previous

    finally:
        db.close()

def audit():

    db = connect()

    try:
        db.execute("BEGIN")

        previous = GENESIS
        verified = 0
        seen = set()

        for seq,n,d,p,f,path,content,stored in db.execute("""
            SELECT j.sequence,j.number,j.digest,
                   j.previous,j.fingerprint,
                   m.address,m.content,m.digest
            FROM journal j
            LEFT JOIN memory m ON j.number=m.number
            ORDER BY j.sequence
        """):

            if (
                seq != verified+1
                or n in seen
                or content is None
                or path != address(n)
                or d != stored
                or hashlib.sha256(content).hexdigest()!=d
                or p != previous
                or fingerprint(p,n,d)!=f
            ):
                raise ValueError("Audit mismatch")

            seen.add(n)
            previous = f
            verified += 1

        count = db.execute(
            "SELECT COUNT(*) FROM memory"
        ).fetchone()[0]

        if count!=verified:
            raise ValueError("Unjournaled memory")

        return {
            "verified":verified,
            "fingerprint":previous,
            "integrity":db.execute(
                "PRAGMA quick_check"
            ).fetchone()[0]
        }

    finally:
        db.close()
