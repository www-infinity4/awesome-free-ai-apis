import hashlib
import hmac
import secrets
import multiprocessing as mp
import time
import json

PROTOCOL = "resonance_bus_v1"

def sign(key, payload):
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",",":")
    ).encode()

    return hmac.new(
        key,encoded,hashlib.sha256
    ).hexdigest()

def nitrogen_carrier(pipe,key):
    sequence = 0

    try:
        while True:
            request = pipe.recv()

            if request is None:
                break

            if (
                request.get("target") != "NITROGEN"
                or request.get("protocol") != PROTOCOL
                or request.get("operation") != "PING_PROOF"
            ):
                pipe.send({"status":"REJECTED"})
                continue

            sequence += 1

            response = {
                "protocol":PROTOCOL,
                "state":"NITROGEN",
                "status":"VERIFIED_CARRIER",
                "nonce":request["nonce"],
                "sequence":sequence
            }

            response["proof"] = sign(key,response)
            pipe.send(response)

    finally:
        pipe.close()

def challenge():
    return {
        "target":"NITROGEN",
        "operation":"PING_PROOF",
        "protocol":PROTOCOL,
        "nonce":secrets.token_hex(32)
    }

def verify(key,request,response,expected):
    payload = dict(response)
    proof = payload.pop("proof","")

    return (
        payload.get("protocol")==PROTOCOL
        and payload.get("state")=="NITROGEN"
        and payload.get("status")=="VERIFIED_CARRIER"
        and payload.get("nonce")==request["nonce"]
        and payload.get("sequence")==expected
        and hmac.compare_digest(
            proof,sign(key,payload)
        )
    )

def examination():
    key = secrets.token_bytes(32)
    parent,child = mp.Pipe()

    worker = mp.Process(
        target=nitrogen_carrier,
        args=(child,key)
    )

    worker.start()
    child.close()

    passed = 0
    trials = 10000
    start = time.perf_counter()

    try:
        for sequence in range(1,trials+1):

            request = challenge()
            parent.send(request)

            if not parent.poll(2):
                raise TimeoutError("Carrier timeout")

            response = parent.recv()

            if verify(
                key,request,response,sequence
            ):
                passed += 1

            if sequence % 2000 == 0:
                print("PROGRESS:",sequence,
                      "/",trials)

        elapsed = time.perf_counter()-start

        replay = not verify(
            key,challenge(),response,trials+1
        )

        modified = dict(response)
        modified["sequence"] += 1

        tamper = not verify(
            key,request,modified,trials+1
        )

        wrong_key = not verify(
            secrets.token_bytes(32),
            request,response,trials
        )

        print("=== RESONANCE BUS PROOF ===")
        print("VALID RESPONSES:",passed)
        print("TOTAL:",trials)
        print("ACCURACY:",passed/trials*100,"%")
        print("REPLAY BLOCKED:",replay)
        print("TAMPERING BLOCKED:",tamper)
        print("WRONG KEY BLOCKED:",wrong_key)
        print("SECONDS:",round(elapsed,4))
        print("PINGS PER SECOND:",
              round(trials/elapsed,2))

        parent.send(None)
        worker.join(3)

        offline = not worker.is_alive()
        print("CARRIER STOPPED:",offline)

        assert passed == trials
        assert replay and tamper and wrong_key
        assert offline

        print("VERDICT: PASS")

    finally:
        parent.close()

        if worker.is_alive():
            worker.terminate()
            worker.join()

if __name__=="__main__":
    examination()
