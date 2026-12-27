import secrets
import random
import time

from resonance_signature import signature, verify

def reconstruct(a, b, c):
    if not len(a) == len(b) == len(c):
        raise ValueError("Length mismatch")

    return bytes(
        (x & y) | (x & z) | (y & z)
        for x, y, z in zip(a, b, c)
    )

def examination():

    rng = random.Random(2027)
    key = secrets.token_bytes(32)
    total = 100000

    start = time.perf_counter()

    for errors in (1, 4, 8, 16, 32):

        recovered = 0

        for i in range(total):

            original = secrets.token_bytes(16)
            nonce = secrets.token_bytes(32)
            proof = signature(key, nonce, original)

            copies = [
                bytearray(original)
                for _ in range(3)
            ]

            for bit in rng.sample(range(128), errors):
                target = rng.randrange(3)
                copies[target][bit//8] ^= 1 << (bit%8)

            restored = reconstruct(*copies)

            assert restored == original
            assert verify(key, nonce, restored, proof)

            recovered += 1

        print(
            "ERRORS:", errors,
            "| RECOVERED:", recovered,
            "| ACCURACY:", recovered/total*100
        )

    original = secrets.token_bytes(16)
    nonce = secrets.token_bytes(32)
    proof = signature(key, nonce, original)

    damaged = bytes(
        [original[0] ^ 1]
    ) + original[1:]

    failed = reconstruct(
        damaged, damaged, original
    )

    assert not verify(
        key, nonce, failed, proof
    )

    print("PASS: UNRECOVERABLE DAMAGE DETECTED")
    print("TOTAL PACKETS:", total*5)
    print("SECONDS:", round(
        time.perf_counter()-start, 4
    ))
    print("VERDICT: PASS")

if __name__ == "__main__":
    examination()
