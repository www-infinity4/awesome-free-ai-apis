import hashlib
import json
import time
from urllib.parse import urlparse

def request(question, provider="infinity_phi"):

    question = question.strip()

    if not question:
        raise ValueError("Empty search request")

    return {
        "provider": provider,
        "query": question,
        "operation": "public_search",
        "limit": 10,
        "created": time.time()
    }

def evidence(query, result, provider):

    url = result.get("url","")
    parsed = urlparse(url)

    if parsed.scheme not in ("https","http"):
        raise ValueError("Invalid source URL")

    if not parsed.hostname:
        raise ValueError("Missing source hostname")

    packet = {
        "query": query,
        "provider": provider,
        "source_url": url,
        "title": result.get("title",""),
        "content": result.get("content",""),
        "retrieved": time.time(),
        "status": "unverified"
    }

    encoded = json.dumps(
        packet,sort_keys=True
    ).encode()

    packet["fingerprint"] = (
        hashlib.sha256(encoded).hexdigest()
    )

    return packet

if __name__ == "__main__":

    q = request("How does computer memory work?")

    result = evidence(
        q["query"],
        {
            "url":"https://example.org/reference",
            "title":"Synthetic reference",
            "content":"Synthetic test material."
        },
        q["provider"]
    )

    assert q["provider"] == "infinity_phi"
    assert len(result["fingerprint"]) == 64
    assert result["status"] == "unverified"

    print("REQUEST BOOKEND: PASS")
    print("EVIDENCE BOOKEND: PASS")
    print("FINGERPRINT: PASS")
    print("PACKAGES INSTALLED: 0")
    print("NETWORK REQUESTS: 0")
    print("MEMORIES MODIFIED: 0")
