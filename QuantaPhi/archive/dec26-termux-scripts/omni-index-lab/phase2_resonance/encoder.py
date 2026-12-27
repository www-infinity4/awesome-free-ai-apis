"""Synthetic musical signal encoder (offline simulation only)."""
import math
from typing import List, Tuple

SAMPLE_RATE = 8000  # Hz (fast offline simulation)
BASE_FREQS = [
    261.63, 293.66, 329.63, 349.23,  # C4 D4 E4 F4
    392.00, 440.00, 493.88, 523.25,  # G4 A4 B4 C5
    587.33, 659.25, 698.46, 783.99,  # D5 E5 F5 G5
    880.00, 987.77, 1046.50, 1174.66 # A5 B5 C6 D6
]  # 16 pitches -> 4 bits (1 nibble) per symbol

RHYTHM_GAPS_MS = [20, 30, 20, 40]  # repeating 4-step rhythmic gap pattern
SYMBOL_MS = 60
AMPLITUDE_LEVELS = (0.55, 0.90)  # low = even parity nibble, high = odd parity nibble


def _raised_cosine(idx: int, total: int, fade: int = 32) -> float:
    if idx < fade:
        return 0.5 * (1.0 - math.cos(math.pi * idx / fade))
    if idx >= total - fade:
        return 0.5 * (1.0 - math.cos(math.pi * (total - 1 - idx) / fade))
    return 1.0


def bytes_to_nibbles(data: bytes) -> List[int]:
    out = []
    for b in data:
        out.append((b >> 4) & 0x0F)
        out.append(b & 0x0F)
    return out


def encode_signal(data: bytes, sample_rate: int = SAMPLE_RATE) -> Tuple[List[float], dict]:
    """Encode bytes into a synthetic musical waveform using pitch, harmonics, rhythm, duration, and amplitude."""
    nibbles = bytes_to_nibbles(data)
    waveform: List[float] = []
    sym_samples = int(sample_rate * SYMBOL_MS / 1000)
    schedule = []

    for i, nib in enumerate(nibbles):
        f0 = BASE_FREQS[nib]
        f_fifth = f0 * 1.5       # combined frequency: perfect fifth
        f_oct = f0 * 2.0         # combined frequency: octave harmonic
        parity = bin(nib).count("1") % 2
        amp = AMPLITUDE_LEVELS[parity]
        gap_ms = RHYTHM_GAPS_MS[i % len(RHYTHM_GAPS_MS)]
        gap_samples = int(sample_rate * gap_ms / 1000)

        start = len(waveform)
        for n in range(sym_samples):
            t = n / sample_rate
            env = _raised_cosine(n, sym_samples)
            s = (
                0.60 * math.sin(2.0 * math.pi * f0 * t)
                + 0.25 * math.sin(2.0 * math.pi * f_fifth * t)
                + 0.15 * math.sin(2.0 * math.pi * f_oct * t)
            )
            waveform.append(amp * env * s)

        schedule.append({"index": i, "nibble": nib, "start": start, "length": sym_samples, "gap": gap_samples})
        waveform.extend([0.0] * gap_samples)

    meta = {
        "sample_rate": sample_rate,
        "symbol_ms": SYMBOL_MS,
        "rhythm_gaps_ms": RHYTHM_GAPS_MS,
        "num_nibbles": len(nibbles),
        "total_samples": len(waveform),
        "duration_sec": round(len(waveform) / sample_rate, 4),
    }
    return waveform, meta
