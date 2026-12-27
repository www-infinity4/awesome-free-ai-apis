import sqlite3
import secrets
import hmac
import time
import elemental_memory as e

from resonance_proof import sign

class ResonanceMemory:

    def __init__(self):
        self.key = secrets.token_bytes(32)

    def store(self,sector,content):

        ident = e.nitrogen(sector)
        e.fluorine(ident,content)
        checksum = e.red_neon(ident)

        return {
            "id":ident,
            "sector":sector,
            "digest":checksum,
            "state":"RED_NEON"
        }

    def read(self,sector,ident,nonce):

        db = sqlite3.connect(
            f"file:{e.DATABASE}?mode=ro",
            uri=True
        )

        try:
            row = db.execute("""
                SELECT content,digest
                FROM bubbles
                WHERE id=? AND sector=?
                AND state='RED_NEON'
            """,(ident,sector)).fetchone()
        finally:
            db.close()

        if row is None:
            return None

        content,checksum = row

        if e.digest(content)!=checksum:
            raise ValueError("Integrity failure")

        packet = {
            "id":ident,
            "sector":sector,
            "content":content,
            "digest":checksum,
            "nonce":nonce,
            "state":"RED_NEON"
        }

        packet["proof"] = sign(self.key,packet)
        return packet

    def verify(self,packet,nonce,sector,ident):

        if not packet:
            return False

        payload = dict(packet)
        proof = payload.pop("proof","")

        return (
            payload.get("nonce")==nonce
            and payload.get("sector")==sector
            and payload.get("id")==ident
            and payload.get("state")=="RED_NEON"
            and e.digest(payload["content"])
                ==payload["digest"]
            and hmac.compare_digest(
                proof,sign(self.key,payload)
            )
        )

if __name__=="__main__":
    print("RESONANCE MEMORY ENGINE READY")
