import subprocess
import json
import sys
import os
from pathlib import Path

ROOT = Path.home() / "searxng"
PYTHON = ROOT / ".venv/bin/python"

WORKER = r'''
import sys
import json
import threading
import urllib.request
import urllib.parse
from werkzeug.serving import make_server
from searx.webapp import app

question = sys.argv[1]

server = make_server(
    "127.0.0.1",0,app,threaded=True
)

thread = threading.Thread(
    target=server.serve_forever,
    daemon=True
)
thread.start()

try:
    query = urllib.parse.urlencode({
        "q":question,
        "format":"json",
        "engines":"bing",
        "language":"en"
    })

    url = (
        f"http://127.0.0.1:"
        f"{server.server_port}/search?{query}"
    )

    with urllib.request.urlopen(
        url,timeout=40
    ) as response:
        data = json.load(response)

    print("SEARCH_PACKET:"+json.dumps({
        "query":question,
        "results":data.get("results",[])[:10],
        "errors":data.get("unresponsive_engines",[])
    }))

finally:
    server.shutdown()
    server.server_close()
'''

def search(question):

    env = os.environ.copy()

    env["SEARXNG_SETTINGS_PATH"] = str(
        Path.home() /
        ".config/searxng/settings.yml"
    )

    process = subprocess.run(
        [str(PYTHON),"-c",WORKER,question],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=60
    )

    for line in process.stdout.splitlines():
        if line.startswith("SEARCH_PACKET:"):
            return json.loads(
                line[len("SEARCH_PACKET:"):]
            )

    raise RuntimeError(
        "Search returned no valid packet"
    )

if __name__ == "__main__":

    question = " ".join(sys.argv[1:])

    if not question:
        raise SystemExit("Provide a search question")

    data = search(question)

    for item in data["results"]:
        print("\nTITLE:",item.get("title"))
        print("SOURCE:",item.get("url"))
        print("CONTENT:",item.get("content"))

    print("\nRESULTS:",len(data["results"]))
    print("ERRORS:",data["errors"])
    print("STATUS: UNVERIFIED REFERENCES")
    print("MEMORIES MODIFIED: 0")
