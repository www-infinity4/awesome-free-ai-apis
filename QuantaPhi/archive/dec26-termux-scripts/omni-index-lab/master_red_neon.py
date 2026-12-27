import sqlite3
import hashlib
import time

from hierarchical_address import address, resolve

DATABASE = "master_red_neon.db"

def connect():
    db = sqlite3.connect(DATABASE, timeout=10)
    db.execute("PRAGMA journal_mode=WAL")

    db.execute("""
        CREATE TABLE IF NOT EXISTS sectors(
            number INTEGER PRIMARY KEY,
            address TEXT UNIQUE NOT NULL,
            content BLOB NOT NULL,
            digest TEXT NOT NULL,
            created REAL NOT NULL
        )
    """)

    return db

def allocate(records):

    rows = []

    for number, content in records:

        path = address(number)

        if isinstance(content, str):
            content = content.encode("utf-8")

        if not isinstance(content, bytes):
            raise TypeError("Bytes required")

        checksum = hashlib.sha256(
            content
        ).hexdigest()

        rows.append((
            number, path, content,
            checksum, time.time()
        ))

    db = connect()

    try:
        with db:
            db.executemany("""
                INSERT INTO sectors
                VALUES(?,?,?,?,?)
            """, rows)
    finally:
        db.close()

    return len(rows)

def recall(path):

    number = resolve(path)
    db = connect()

    try:
        row = db.execute("""
            SELECT content,digest
            FROM sectors
            WHERE number=? AND address=?
        """, (number,path)).fetchone()
    finally:
        db.close()

    if row is None:
        return None

    content, checksum = row

    if hashlib.sha256(content).hexdigest() != checksum:
        raise ValueError("Integrity failure")

    return content

def audit():

    db = connect()
    valid = 0
    invalid = 0

    try:
        for number,path,content,checksum in db.execute("""
            SELECT number,address,content,digest
            FROM sectors
        """):

            correct = (
                address(number)==path
                and hashlib.sha256(
                    content
                ).hexdigest()==checksum
            )

            valid += correct
            invalid += not correct

        integrity = db.execute(
            "PRAGMA quick_check"
        ).fetchone()[0]

        return {
            "verified":valid,
            "invalid":invalid,
            "integrity":integrity
        }

    finally:
        db.close()
