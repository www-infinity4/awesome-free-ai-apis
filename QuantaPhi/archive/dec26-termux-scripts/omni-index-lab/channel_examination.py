import secrets
import random
import time

from resonance_signature import signature, verify

key = secrets.token_bytes(32)
rng = random.Random(2027)

total = 100000
start = time.perf_counter()

for errors in (0, 1, 2, 4, 8, 16):

    accepted = 0
    rejected = 0

    for i in range(total):

        original = secrets.token_bytes(16)
        nonce = secrets.token_bytes(32)
        proof = signature(key, nonce, original)

        received = bytearray(original)

        for bit in rng.sample(range(128), errors):
            received[bit//8] ^= 1 << (bit%8)

        valid = verify(
            key, nonce, bytes(received), proof
        )

        accepted += valid
        rejected += not valid

    expected = total if errors == 0 else 0

    assert accepted == expected

    print(
        "BIT ERRORS:", errors,
        "| ACCEPTED:", accepted,
        "| REJECTED:", rejected
    )

print("TOTAL PACKETS:", total*6)
print("SECONDS:", round(
    time.perf_counter()-start, 4
))
print("VERDICT: PASS")
