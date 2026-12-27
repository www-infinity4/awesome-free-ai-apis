import sqlite3
import json
import threading
import urllib.request
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

class Handler(BaseHTTPRequestHandler):

    def reply(self,data,status=200):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urlparse(self.path)

        if url.path not in (
            "/api/status",
            "/api/catalog/search"
        ):
            return self.reply({"error":"Not found"},404)

        db = sqlite3.connect(
            "file:logic.db?mode=ro",
            uri=True
        )

        try:
            if url.path=="/api/status":
                count = db.execute(
                    "SELECT COUNT(*) FROM knowledge_catalog"
                ).fetchone()[0]

                return self.reply({
                    "status":"online",
                    "findings":count,
                    "mode":"read-only"
                })

            q = parse_qs(url.query).get("q",[""])[0]

            if not q or len(q)>200:
                return self.reply({"error":"Invalid query"},400)

            db.row_factory = sqlite3.Row

            rows = db.execute("""
                SELECT extracted_concept,
                       source_url,
                       verification_status
                FROM knowledge_catalog
                WHERE instr(lower(extracted_concept),
                            lower(?))>0
                LIMIT 10
            """,(q,)).fetchall()

            self.reply({
                "query":q,
                "results":[dict(r) for r in rows]
            })

        finally:
            db.close()

    def do_POST(self):
        self.reply({"error":"Read-only API"},403)

if __name__=="__main__":

    testing = "--test" in sys.argv

    server = ThreadingHTTPServer(
        ("127.0.0.1",0 if testing else 8080),
        Handler
    )

    if testing:
        worker = threading.Thread(
            target=server.serve_forever,
            daemon=True
        )
        worker.start()

        try:
            base = "http://127.0.0.1:"+str(
                server.server_port
            )

            for path in [
                "/api/status",
                "/api/catalog/search?q=memory",
                "/api/catalog/search?q=logic",
                "/api/catalog/search?q=python",
                "/api/catalog/search?q=index"
            ]:
                with urllib.request.urlopen(
                    base+path,timeout=5
                ) as response:
                    data = json.load(response)

                print(path)
                print(json.dumps(data,indent=2))

            print("PASS: KNOWLEDGE API")

        finally:
            server.shutdown()
            server.server_close()
            worker.join()
            print("API TEST FINISHED")

    else:
        print("LOCAL API: 127.0.0.1:8080")
        server.serve_forever()
