import secrets
import hashlib
import hmac
import time

def signature(key, challenge, payload):
    message = challenge + hashlib.sha256(payload).digest()
    return hmac.digest(key, message, "sha256")

def verify(key, challenge, payload, response):
    expected = signature(key, challenge, payload)
    return hmac.compare_digest(expected, response)

def examination():
    key = secrets.token_bytes(32)
    total = 100000

    authentic = 0
    noise_rejected = 0
    replay_rejected = 0
    mutation_rejected = 0

    start = time.perf_counter()

    for i in range(total):
        challenge = secrets.token_bytes(32)
        payload = secrets.token_bytes(64)

        response = signature(
            key, challenge, payload
        )

        authentic += verify(
            key, challenge, payload, response
        )

        noise_rejected += not verify(
            key, challenge, payload,
            secrets.token_bytes(32)
        )

        replay_rejected += not verify(
            key, secrets.token_bytes(32),
            payload, response
        )

        altered = bytes([payload[0] ^ 1]) + payload[1:]

        mutation_rejected += not verify(
            key, challenge, altered, response
        )

        if (i+1) % 20000 == 0:
            print("PROGRESS:", i+1, "/", total)

    elapsed = time.perf_counter() - start

    print("=== RESONANCE SIGNATURE EXAM ===")
    print("AUTHENTIC:", authentic)
    print("NOISE REJECTED:", noise_rejected)
    print("REPLAY REJECTED:", replay_rejected)
    print("MUTATION REJECTED:", mutation_rejected)
    print("TOTAL CHECKS:", total*4)
    print("SECONDS:", round(elapsed, 4))
    print("CHECKS PER SECOND:",
          round(total*4/elapsed, 2))

    assert authentic == total
    assert noise_rejected == total
    assert replay_rejected == total
    assert mutation_rejected == total

    print("VERDICT: PASS")

if __name__ == "__main__":
    examination()
