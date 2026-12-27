"""Offline Phase 2 runner, benchmarks, layer comparison, and SHA-256 receipt."""
import hashlib
import json
import math
import os
import random
import time
from pathlib import Path

from encoder import encode_signal, SAMPLE_RATE
from decoder import decode_signal, detect_false_positives
from pattern_analysis import dft_top_peaks, autocorrelation_peaks
from toy_crypto_and_layers import (
    caesar_encrypt,
    crack_caesar_by_known_prefix,
    xor_repeating_key,
    recover_repeating_xor_key,
    auth_tag,
    verify_tag,
    ecc_encode_rep3,
    ecc_decode_rep3,
)

LAB_ROOT = Path.home() / "omni-index-lab"
RECEIPT_DIR = Path(__file__).parent / "receipts"
RECEIPT_DIR.mkdir(parents=True, exist_ok=True)


def add_awgn(signal, snr_db, rng):
    sig_power = sum(x * x for x in signal) / len(signal)
    if sig_power == 0:
        return list(signal)
    snr_lin = 10.0 ** (snr_db / 10.0)
    noise_power = sig_power / snr_lin
    std = math.sqrt(noise_power)
    return [x + rng.gauss(0.0, std) for x in signal]


def snapshot_existing_modules():
    snap = {}
    for p in sorted(LAB_ROOT.iterdir()):
        if p.is_file():
            snap[p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return snap


def byte_accuracy(orig: bytes, rec: bytes) -> float:
    n = max(len(orig), len(rec), 1)
    matches = sum(1 for a, b in zip(orig, rec) if a == b)
    return round(matches / n, 4)


def main():
    rng = random.Random(20261226)
    before_snap = snapshot_existing_modules()
    message = b"BUBBLES-PH2-TEST-343"

    # 1. Encode & Decode (clean)
    t0 = time.perf_counter()
    waveform, meta = encode_signal(message)
    t_enc_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    t1 = time.perf_counter()
    decoded, _ = decode_signal(waveform, meta["num_nibbles"])
    t_dec_ms = round((time.perf_counter() - t1) * 1000.0, 2)

    # 2. Pattern recognition on first symbol + full signal
    dft_peaks = dft_top_peaks(waveform[:512])
    acf_peaks = autocorrelation_peaks(waveform)

    # 3. Noise tolerance sweep
    noise_results = []
    for snr in [None, 20, 10, 5, 0, -3]:
        test_wf = waveform if snr is None else add_awgn(waveform, snr, rng)
        rec, _ = decode_signal(test_wf, meta["num_nibbles"])
        noise_results.append({
            "snr_db": "clean" if snr is None else snr,
            "byte_accuracy": byte_accuracy(message, rec),
            "exact_match": rec == message,
        })

    # 4. False positives on pure white noise
    noise_only = [rng.gauss(0.0, 0.05) for _ in range(SAMPLE_RATE)]
    fp_count = detect_false_positives(noise_only, frame_count=16, threshold=0.002)

    # 5. Weak toy cipher tests
    c_ct = caesar_encrypt(message, 73)
    cracked_shift, cracked_pt = crack_caesar_by_known_prefix(c_ct, b"BUBBLES")
    x_key = b"K9X"
    x_ct = xor_repeating_key(message, x_key)
    rec_key = recover_repeating_xor_key(b"BUB", x_ct, len(x_key))

    # 6. Layer separation checks (Auth & ECC)
    secret = b"offline-demo-key"
    tag = auth_tag(message, secret)
    tampered = bytearray(message)
    tampered[-1] ^= 0x01
    auth_valid_clean = verify_tag(message, tag, secret)
    auth_valid_tampered = verify_tag(bytes(tampered), tag, secret)

    ecc_buf = bytearray(ecc_encode_rep3(message))
    ecc_buf[0] ^= 0xFF  # corrupt first byte completely in 1 of 3 copies
    ecc_recovered = ecc_decode_rep3(bytes(ecc_buf))

    after_snap = snapshot_existing_modules()
    modules_preserved = (before_snap == after_snap)

    receipt = {
        "phase": "Resonance Research Phase 2",
        "mode": "offline_simulation_only",
        "message_len_bytes": len(message),
        "signal_meta": meta,
        "performance": {
            "encode_ms": t_enc_ms,
            "decode_ms": t_dec_ms,
            "samples_per_sec_decode": round(len(waveform) / max((t_dec_ms / 1000.0), 1e-6), 1),
        },
        "clean_exact_match": decoded == message,
        "noise_tolerance": noise_results,
        "false_positives_on_noise_16_frames": fp_count,
        "pattern_analysis": {
            "dft_top_peaks_first_symbol": dft_peaks,
            "autocorrelation_top_peaks": acf_peaks,
        },
        "toy_crypto_audit": {
            "caesar_shift_recovered": cracked_shift,
            "caesar_plaintext_match": cracked_pt == message,
            "xor_key_recovered_hex": rec_key.hex(),
            "xor_key_match": rec_key == x_key,
        },
        "layer_separation_verified": {
            "auth_clean_valid": auth_valid_clean,
            "auth_tampered_rejected": not auth_valid_tampered,
            "ecc_rep3_recovered_exact": ecc_recovered == message,
        },
        "existing_modules_preserved": modules_preserved,
    }

    ts = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    receipt_path = RECEIPT_DIR / f"phase2_receipt_{ts}.json"
    body = json.dumps(receipt, indent=2, sort_keys=True)
    receipt_path.write_text(body)
    digest = hashlib.sha256(body.encode()).hexdigest()

    manifest = RECEIPT_DIR / "sha256_manifest.txt"
    with manifest.open("a") as f:
        f.write(f"{digest}  {receipt_path.name}\n")

    print(body)
    print(f"\nReceipt saved: {receipt_path}")
    print(f"SHA-256: {digest}")


if __name__ == "__main__":
    main()
