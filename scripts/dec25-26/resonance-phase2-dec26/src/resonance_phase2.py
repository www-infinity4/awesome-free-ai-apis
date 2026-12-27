#!/usr/bin/env python3
"""Resonance Research Phase 2 — offline synthetic musical signal experiments.

OFFLINE SIMULATION ONLY. This module synthesizes PCM samples in memory,
analyzes its own generated test messages, and attacks deliberately weak toy
ciphers applied to its own generated data. It never plays audio, transmits
physical signals, opens network connections, or touches third-party data.

Verified vs hypothesis: everything measured here is about this synthetic
encoder/decoder and toy ciphers. Nothing here verifies claims about
resonance in nature, real communications, or real cryptography.

Encoding design (each byte -> two 4-bit nibble symbols, redundant channels):
  pitch      MIDI 60+nibble           (full nibble)
  duration   0.12 + (nibble % 4)*0.04 s   (low 2 bits)
  rhythm     gap 0.03 + (nibble//4)*0.02 s after symbol (high 2 bits)
  amplitude  0.45 if nibble even else 0.75  (parity bit)
  combined   second tone MIDI 84+(15-nibble) at 0.35x amplitude (complement)
Decoder segments bursts by silence, identifies pitch by Goertzel (Fourier)
analysis, cross-checks the redundant channels, and rejects low-confidence
bursts so silence/noise does not become false symbols.
"""
import argparse
import hashlib
import hmac
import json
import math
import random
import time
from collections import Counter

SAMPLE_RATE = 8000
MAX_MESSAGE_BYTES = 256
BASE_MIDI = 60
SECOND_BASE_MIDI = 84
LEAD_SILENCE = 0.05


def midi_to_freq(midi):
    return 440.0 * 2.0 ** ((midi - 69) / 12.0)


def symbol_params(nibble):
    if not 0 <= nibble <= 15:
        raise ValueError("nibble out of range")
    return {
        "nibble": nibble,
        "midi": BASE_MIDI + nibble,
        "freq": midi_to_freq(BASE_MIDI + nibble),
        "second_midi": SECOND_BASE_MIDI + (15 - nibble),
        "second_freq": midi_to_freq(SECOND_BASE_MIDI + (15 - nibble)),
        "duration": 0.12 + (nibble % 4) * 0.04,
        "gap": 0.03 + (nibble // 4) * 0.02,
        "amplitude": 0.45 if nibble % 2 == 0 else 0.75,
    }


def message_to_nibbles(data):
    if len(data) > MAX_MESSAGE_BYTES:
        raise ValueError(f"message too long (max {MAX_MESSAGE_BYTES} bytes)")
    out = []
    for b in data:
        out.append(b >> 4)
        out.append(b & 0x0F)
    return out


def encode(data):
    """Bytes -> in-memory PCM float list. No playback, no transmission."""
    nibbles = message_to_nibbles(data)
    pcm = [0.0] * int(LEAD_SILENCE * SAMPLE_RATE)
    schedule = []
    for n in nibbles:
        p = symbol_params(n)
        start = len(pcm)
        count = int(p["duration"] * SAMPLE_RATE)
        fade = int(0.005 * SAMPLE_RATE)
        for i in range(count):
            t = i / SAMPLE_RATE
            env = 1.0
            if i < fade:
                env = i / fade
            elif i >= count - fade:
                env = (count - i) / fade
            pcm.append(env * p["amplitude"] * (
                math.sin(2 * math.pi * p["freq"] * t)
                + 0.35 * math.sin(2 * math.pi * p["second_freq"] * t)))
        schedule.append({**p, "start": start, "samples": count})
        pcm.extend([0.0] * int(p["gap"] * SAMPLE_RATE))
    pcm.extend([0.0] * int(LEAD_SILENCE * SAMPLE_RATE))
    return pcm, schedule


# --- Fourier analysis (Goertzel = single-bin DFT) ---------------------------

def goertzel_power(samples, freq, sample_rate=SAMPLE_RATE):
    if not samples:
        return 0.0
    w = 2 * math.pi * freq / sample_rate
    coeff = 2 * math.cos(w)
    s1 = s2 = 0.0
    for x in samples:
        s0 = x + coeff * s1 - s2
        s2, s1 = s1, s0
    return s1 * s1 + s2 * s2 - coeff * s1 * s2


def spectrum_scan(samples, lo=100, hi=3200, step=5):
    """Coarse Fourier magnitude scan; returns [(freq, power), ...]."""
    return [(f, goertzel_power(samples, f)) for f in range(lo, hi + 1, step)]


def _best_candidate(samples, midis):
    scored = sorted(((goertzel_power(samples, midi_to_freq(m)), m)
                     for m in midis), reverse=True)
    best_power, best_midi = scored[0]
    median_power = sorted(p for p, _ in scored)[len(scored) // 2] or 1e-12
    return best_midi, best_power / median_power


# --- Autocorrelation ---------------------------------------------------------

def autocorrelation(samples, max_lag):
    n = len(samples)
    if n == 0:
        return []
    mean = sum(samples) / n
    centered = [x - mean for x in samples]
    denom = sum(x * x for x in centered) or 1e-12
    return [sum(centered[i] * centered[i + lag] for i in range(n - lag)) / denom
            for lag in range(max_lag + 1)]


def autocorr_pitch(samples):
    """Estimate fundamental Hz from first strong autocorrelation peak."""
    min_lag = int(SAMPLE_RATE / 700)   # ~11
    max_lag = int(SAMPLE_RATE / 200)   # 40
    ac = autocorrelation(samples, max_lag)
    if len(ac) <= max_lag:
        return None, 0.0
    lag = max(range(min_lag, max_lag + 1), key=lambda k: ac[k])
    return SAMPLE_RATE / lag, ac[lag]


# --- Decoder -----------------------------------------------------------------

def _segment(pcm, threshold=0.20, min_gap=0.015):
    """Find bursts separated by silence. Returns [(start, end), ...]."""
    win = 40
    env = []
    acc = 0.0
    squares = [x * x for x in pcm]
    for i, sq in enumerate(squares):
        acc += sq
        if i >= win:
            acc -= squares[i - win]
        env.append(math.sqrt(max(acc, 0.0) / min(i + 1, win)))
    bursts, start = [], None
    for i, e in enumerate(env):
        if e > threshold and start is None:
            start = i
        elif e <= threshold and start is not None:
            bursts.append([start, i])
            start = None
    if start is not None:
        bursts.append([start, len(pcm)])
    merged = []
    for b in bursts:
        if merged and b[0] - merged[-1][1] < int(min_gap * SAMPLE_RATE):
            merged[-1][1] = b[1]
        else:
            merged.append(b)
    # Drop blips shorter than half the shortest symbol (0.12 s).
    return [(s, e) for s, e in merged if e - s >= int(0.06 * SAMPLE_RATE)]


def decode(pcm):
    """PCM -> (bytes, report). Low-confidence bursts are rejected, not guessed."""
    bursts = _segment(pcm)
    nibbles, symbols = [], []
    for idx, (s, e) in enumerate(bursts):
        seg = pcm[s:e]
        rms = math.sqrt(sum(x * x for x in seg) / len(seg))
        midi, confidence = _best_candidate(
            seg, [BASE_MIDI + n for n in range(16)])
        second_midi, second_conf = _best_candidate(
            seg, [SECOND_BASE_MIDI + n for n in range(16)])
        nibble = midi - BASE_MIDI
        complement = 15 - (second_midi - SECOND_BASE_MIDI)
        duration = (e - s) / SAMPLE_RATE
        gap = ((bursts[idx + 1][0] - e) / SAMPLE_RATE
               if idx + 1 < len(bursts) else None)
        p = symbol_params(nibble)
        checks = {
            "complement_matches": complement == nibble,
            "duration_matches": abs(duration - p["duration"]) < 0.03,
            "amplitude_matches": (rms > 0.42) == (nibble % 2 == 1),
            "gap_matches": gap is None or abs(gap - p["gap"]) < 0.025,
        }
        accepted = rms >= 0.15 and confidence >= 8.0
        symbols.append({"nibble": nibble, "midi": midi, "rms": round(rms, 4),
                        "confidence": round(confidence, 2),
                        "second_confidence": round(second_conf, 2),
                        "duration": round(duration, 4),
                        "gap": None if gap is None else round(gap, 4),
                        "checks": checks, "accepted": accepted})
        if accepted:
            nibbles.append(nibble)
    if len(nibbles) % 2:
        nibbles = nibbles[:-1]  # dangling half-byte cannot form a byte
    data = bytes((nibbles[i] << 4) | nibbles[i + 1]
                 for i in range(0, len(nibbles), 2))
    return data, {"bursts": len(bursts), "symbols": symbols,
                  "rejected": sum(1 for s in symbols if not s["accepted"])}


def add_noise(pcm, sigma, seed):
    rng = random.Random(seed)
    return [x + rng.gauss(0, sigma) for x in pcm]


# --- Toy ciphers on our own generated data (deliberately weak) ---------------

_ENGLISH = " etaoinshrdlcumwfgypbvkjxqz"


def _english_score(data):
    score = 0
    for b in data:
        ch = chr(b).lower()
        if ch in _ENGLISH:
            score += len(_ENGLISH) - _ENGLISH.index(ch)
        elif not (32 <= b < 127):
            score -= 50
    return score


def caesar(data, shift):
    return bytes((b + shift) % 256 for b in data)


def crack_caesar(ciphertext):
    return max((caesar(ciphertext, -s) for s in range(256)),
               key=_english_score)


def xor_bytes(data, key):
    return bytes(b ^ key[i % len(key)] for i, b in enumerate(data))


def crack_xor_single(ciphertext):
    return max((xor_bytes(ciphertext, bytes([k])) for k in range(256)),
               key=_english_score)


def crack_xor_repeating(ciphertext, key_len):
    """Per-column frequency attack; works because key repeats (the weakness)."""
    key = bytearray()
    for col in range(key_len):
        column = ciphertext[col::key_len]
        key.append(max(range(256),
                       key=lambda k: _english_score(bytes(b ^ k for b in column))))
    return bytes(key), xor_bytes(ciphertext, bytes(key))


# --- Authentication vs error correction (separate operations) ----------------

def authenticate(data, key):
    return hmac.new(key, data, hashlib.sha256).digest()


def verify_auth(data, key, tag):
    return hmac.compare_digest(authenticate(data, key), tag)


def hamming74_encode(nibble):
    d = [(nibble >> 3) & 1, (nibble >> 2) & 1, (nibble >> 1) & 1, nibble & 1]
    p1 = d[0] ^ d[1] ^ d[3]
    p2 = d[0] ^ d[2] ^ d[3]
    p3 = d[1] ^ d[2] ^ d[3]
    return (p1 << 6) | (p2 << 5) | (d[0] << 4) | (p3 << 3) | (d[1] << 2) | (d[2] << 1) | d[3]


def hamming74_decode(code):
    bits = [(code >> (6 - i)) & 1 for i in range(7)]
    s1 = bits[0] ^ bits[2] ^ bits[4] ^ bits[6]
    s2 = bits[1] ^ bits[2] ^ bits[5] ^ bits[6]
    s3 = bits[3] ^ bits[4] ^ bits[5] ^ bits[6]
    pos = (s1 << 0) + (s2 << 1) + (s3 << 2)  # 1-based error position, 0 = clean
    if pos:
        bits[pos - 1] ^= 1
    return (bits[2] << 3) | (bits[4] << 2) | (bits[5] << 1) | bits[6], pos


COMPARISON = {
    "encoding": "Reversible representation (this musical encoder). No secrecy: "
                "anyone with the codebook decodes it. No tamper detection.",
    "encryption": "Secrecy under a key. Toy Caesar/XOR here are deliberately "
                  "weak and crackable by frequency/brute force on own data. "
                  "Encryption alone does not prove who sent it or detect edits.",
    "authentication": "HMAC proves possession of the key and detects any "
                      "tampering. It hides nothing; data stays readable.",
    "error_correction": "Hamming(7,4) repairs 1 flipped bit per codeword from "
                        "noise/damage. It provides no secrecy and no proof of "
                        "origin; 2-bit errors can miscorrect.",
}


# --- Experiments / receipts ---------------------------------------------------

def run_experiments(seed=43):
    message = b"Bubbles resonance phase two test 0123456789"
    t0 = time.perf_counter()
    pcm, schedule = encode(message)
    encode_s = time.perf_counter() - t0
    t0 = time.perf_counter()
    decoded, report = decode(pcm)
    decode_s = time.perf_counter() - t0

    noise = {}
    for sigma in (0.0, 0.02, 0.05, 0.10, 0.20):
        noisy = add_noise(pcm, sigma, seed) if sigma else pcm
        out, _ = decode(noisy)
        correct = sum(1 for a, b in zip(out, message) if a == b)
        noise[str(sigma)] = {
            "byte_accuracy": round(correct / len(message), 4),
            "decoded_len": len(out), "exact": out == message}

    rng = random.Random(seed)
    false_positives = 0
    trials = 20
    for trial in range(trials):
        if trial % 2 == 0:
            junk = [0.0] * SAMPLE_RATE  # silence
        else:
            junk = [rng.gauss(0, 0.05) for _ in range(SAMPLE_RATE)]
        out, _ = decode(junk)
        false_positives += len(out)

    # Autocorrelation + Fourier on first symbol segment.
    first = schedule[0]
    seg = pcm[first["start"]:first["start"] + first["samples"]]
    ac_freq, ac_strength = autocorr_pitch(seg)
    peak_freq = max(spectrum_scan(seg), key=lambda fp: fp[1])[0]

    plain = (b"the quick brown fox jumps over the lazy dog and then "
             b"the dog runs home through the green field at sunset ") * 3
    t0 = time.perf_counter()
    caesar_ok = crack_caesar(caesar(plain, 17)) == plain
    xor_ok = crack_xor_single(xor_bytes(plain, b"K")) == plain
    key, recovered = crack_xor_repeating(xor_bytes(plain, b"KEY"), 3)
    cipher_s = time.perf_counter() - t0

    tag = authenticate(message, b"own-test-key")
    tampered = bytes([message[0] ^ 1]) + message[1:]
    hamming_fixed = all(
        hamming74_decode(hamming74_encode(n) ^ (1 << bit))[0] == n
        for n in range(16) for bit in range(7))

    return {
        "offline_simulation_only": True,
        "message": message.decode(),
        "symbols": len(schedule),
        "pcm_samples": len(pcm),
        "clean_exact_reconstruction": decoded == message,
        "clean_rejected_bursts": report["rejected"],
        "redundant_channel_checks_all_pass": all(
            all(s["checks"].values()) for s in report["symbols"]),
        "noise_sigma": noise,
        "false_positive_bytes": false_positives,
        "false_positive_trials": trials,
        "fourier_peak_hz_first_symbol": peak_freq,
        "first_symbol_true_hz": round(first["freq"], 2),
        "autocorr_hz_first_symbol": None if ac_freq is None else round(ac_freq, 2),
        "autocorr_strength": round(ac_strength, 4),
        "toy_cipher_cracks": {"caesar": caesar_ok, "xor_single": xor_ok,
                              "xor_repeating_key_recovered": key.decode(
                                  "latin1"), "xor_repeating": recovered == plain},
        "hmac_tamper_detected": not verify_auth(tampered, b"own-test-key", tag),
        "hmac_valid_accepted": verify_auth(message, b"own-test-key", tag),
        "hamming74_all_single_bit_errors_corrected": hamming_fixed,
        "speed_seconds": {"encode": round(encode_s, 4),
                          "decode": round(decode_s, 4),
                          "toy_cipher_cracks": round(cipher_s, 4)},
        "comparison": COMPARISON,
        "verified_scope": "Synthetic encoder/decoder + toy ciphers on own "
                          "generated data only. No physical transmission, no "
                          "third-party data, no real-cryptography claim.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--message", default="Bubbles resonance phase two")
    parser.add_argument("--seed", type=int, default=43)
    parser.add_argument("--receipt", help="write JSON receipt to this path")
    args = parser.parse_args()
    receipt = run_experiments(args.seed)
    pcm, _ = encode(args.message.encode())
    decoded, _ = decode(pcm)
    receipt["cli_message_roundtrip_exact"] = decoded == args.message.encode()
    print(json.dumps(receipt, indent=2))
    if args.receipt:
        with open(args.receipt, "w", encoding="utf-8") as fh:
            json.dump(receipt, fh, indent=2)
            fh.write("\n")
    return 0 if receipt["clean_exact_reconstruction"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
