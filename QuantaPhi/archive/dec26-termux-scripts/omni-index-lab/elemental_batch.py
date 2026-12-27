import elemental_memory as e
import uuid
import time

def commit_batch(records):

    prepared = []

    for sector,content in records:

        if not isinstance(sector,str) or not sector.strip():
            raise ValueError("Invalid sector")

        if not isinstance(content,str) or not content.strip():
            raise ValueError("Invalid content")

        if len(content.encode())>1000000:
            raise ValueError("Packet too large")

        prepared.append((
            uuid.uuid4().hex,
            sector,
            content,
            e.digest(content),
            time.time()
        ))

    db = e.connect()

    try:
        with db:
            db.execute("BEGIN IMMEDIATE")

            db.executemany("""
                INSERT INTO bubbles
                VALUES(?,?,'NITROGEN','',NULL,?)
            """,[
                (ident,sector,created)
                for ident,sector,content,checksum,created
                in prepared
            ])

            db.executemany("""
                UPDATE bubbles
                SET state='FLUORINE',content=?
                WHERE id=? AND state='NITROGEN'
            """,[
                (content,ident)
                for ident,sector,content,checksum,created
                in prepared
            ])

            db.executemany("""
                UPDATE bubbles
                SET state='RED_NEON',digest=?
                WHERE id=? AND state='FLUORINE'
            """,[
                (checksum,ident)
                for ident,sector,content,checksum,created
                in prepared
            ])

    finally:
        db.close()

    return [
        {
            "id":ident,
            "sector":sector,
            "digest":checksum
        }
        for ident,sector,content,checksum,created
        in prepared
    ]

if __name__=="__main__":
    print("ELEMENTAL BATCH ENGINE READY")
