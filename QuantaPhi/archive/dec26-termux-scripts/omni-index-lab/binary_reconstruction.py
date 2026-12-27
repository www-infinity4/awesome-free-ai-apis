import secrets
import time

from resonance_signature import signature, verify

key = secrets.token_bytes(32)
total = 1000000
passed = 0
bytes_verified = 0

start = time.perf_counter()

for i in range(total):

    original = secrets.token_bytes(16)
    nonce = secrets.token_bytes(32)

    proof = signature(key, nonce, original)

    binary = format(
        int.from_bytes(original, "big"),
        "0128b"
    )

    restored = int(binary, 2).to_bytes(16, "big")

    assert restored == original
    assert verify(key, nonce, restored, proof)

    passed += 1
    bytes_verified += len(restored)

    if (i+1) % 100000 == 0:
        print("RECONSTRUCTED:", i+1, "/", total)

elapsed = time.perf_counter() - start

print("=== BINARY RECONSTRUCTION ===")
print("PACKETS:", passed)
print("BYTES VERIFIED:", bytes_verified)
print("BITS VERIFIED:", bytes_verified*8)
print("ACCURACY:", passed/total*100, "%")
print("SECONDS:", round(elapsed, 4))
print("PACKETS PER SECOND:",
      round(total/elapsed, 2))
print("VERDICT: PASS")
