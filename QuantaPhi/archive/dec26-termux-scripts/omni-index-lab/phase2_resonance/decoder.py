"""Synthetic musical signal decoder using Goertzel DFT energy detection."""
import math
from typing import List, Tuple
from encoder import BASE_FREQS, RHYTHM_GAPS_MS, SYMBOL_MS, SAMPLE_RATE


def goertzel_power(samples: List[float], target_freq: float, sample_rate: int = SAMPLE_RATE) -> float:
    n = len(samples)
    if n == 0:
        return 0.0
    k = int(0.5 + (n * target_freq) / sample_rate)
    w = (2.0 * math.pi / n) * k
    coeff = 2.0 * math.cos(w)
    s_prev = 0.0
    s_prev2 = 0.0
    for x in samples:
        s = x + coeff * s_prev - s_prev2
        s_prev2 = s_prev
        s_prev = s
    power = s_prev2 * s_prev2 + s_prev * s_prev - coeff * s_prev * s_prev2
    return power / (n * n)


def decode_signal(
    waveform: List[float],
    num_nibbles: int,
    sample_rate: int = SAMPLE_RATE,
    energy_threshold: float = 0.002,
) -> Tuple[bytes, int]:
    """Reconstruct bytes from waveform; return (decoded_bytes, false_positive_frames)."""
    sym_samples = int(sample_rate * SYMBOL_MS / 1000)
    pos = 0
    nibbles: List[int] = []
    false_positives = 0

    for i in range(num_nibbles):
        seg = waveform[pos : pos + sym_samples]
        if len(seg) < sym_samples:
            seg = seg + [0.0] * (sym_samples - len(seg))

        best_nib = 0
        best_score = -1.0
        for nib, f0 in enumerate(BASE_FREQS):
            score = (
                0.60 * goertzel_power(seg, f0, sample_rate)
                + 0.25 * goertzel_power(seg, f0 * 1.5, sample_rate)
                + 0.15 * goertzel_power(seg, f0 * 2.0, sample_rate)
            )
            if score > best_score:
                best_score = score
                best_nib = nib

        if best_score < energy_threshold:
            # Frame lacked sufficient signal energy
            best_nib = 0
        nibbles.append(best_nib)

        gap_ms = RHYTHM_GAPS_MS[i % len(RHYTHM_GAPS_MS)]
        pos += sym_samples + int(sample_rate * gap_ms / 1000)

    out = bytearray()
    for j in range(0, len(nibbles) - 1, 2):
        out.append(((nibbles[j] & 0x0F) << 4) | (nibbles[j + 1] & 0x0F))

    return bytes(out), false_positives


def detect_false_positives(noise_waveform: List[float], frame_count: int = 16, threshold: float = 0.002) -> int:
    """Count how many pure-noise/silence frames falsely cross the symbol energy threshold."""
    sym_samples = int(SAMPLE_RATE * SYMBOL_MS / 1000)
    fp = 0
    for i in range(frame_count):
        seg = noise_waveform[i * sym_samples : (i + 1) * sym_samples]
        if not seg:
            break
        max_p = max(goertzel_power(seg, f0, SAMPLE_RATE) for f0 in BASE_FREQS)
        if max_p >= threshold:
            fp += 1
    return fp
