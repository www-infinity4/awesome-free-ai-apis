import sqlite3
import json
import time
import fcntl

import document_extractor as extractor
import intelligence_memory as memory
import unified_indexxer as indexxer

def learn():

    with open("unified_learning.lock","a") as lock:

        try:
            fcntl.flock(
                lock,
                fcntl.LOCK_EX | fcntl.LOCK_NB
            )
        except BlockingIOError:
            return {"status":"already_running"}

        start = time.perf_counter()

        before = memory.status()["verified"]

        extractor.run()

        db = sqlite3.connect(
            "file:logic.db?mode=ro",
            uri=True
        )

        processed = 0

        try:

            for row in db.execute("""
                SELECT id,document,line,category,
                       content,identifiers
                FROM document_evidence
                ORDER BY document,line
            """):

                ident,doc,line,kind,text,ids = row

                packet = {
                    "database":"logic.db",
                    "category":"document_evidence",
                    "record":{
                        "id":ident,
                        "document":doc,
                        "line":line,
                        "evidence_type":kind,
                        "content":text,
                        "identifiers":ids
                    }
                }

                memory.remember(
                    "bubbles",
                    json.dumps(
                        packet,
                        sort_keys=True,
                        ensure_ascii=False
                    ),
                    "unverified"
                )

                processed += 1

        finally:
            db.close()

        index = indexxer.build()
        audit = memory.status()

        assert audit["integrity"]=="ok"
        assert index["integrity"]=="ok"
        assert index["indexed"]==audit["verified"]

        return {
            "status":"PASS",
            "processed":processed,
            "new_memories":audit["verified"]-before,
            "total_memories":audit["verified"],
            "indexed":index["indexed"],
            "associations":index["terms"],
            "fingerprint":audit["fingerprint"],
            "seconds":round(
                time.perf_counter()-start,4
            )
        }

if __name__=="__main__":
    print("LEARNING RECEIPT:",learn())
