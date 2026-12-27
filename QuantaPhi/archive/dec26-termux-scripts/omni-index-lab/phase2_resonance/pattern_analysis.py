"""Fourier analysis (DFT) and autocorrelation periodicity checks."""
import math
from typing import List, Dict
from encoder import SAMPLE_RATE


def dft_top_peaks(samples: List[float], sample_rate: int = SAMPLE_RATE, top_k: int = 5) -> List[Dict[str, float]]:
    """Compute magnitude spectrum via DFT on a short window and return top frequency peaks."""
    n = min(len(samples), 512)
    win = samples[:n]
    mags = []
    for k in range(1, n // 2):
        re = 0.0
        im = 0.0
        angle_step = 2.0 * math.pi * k / n
        for t, x in enumerate(win):
            ang = angle_step * t
            re += x * math.cos(ang)
            im -= x * math.sin(ang)
        mag = math.sqrt(re * re + im * im) / n
        freq = (k * sample_rate) / n
        mags.append({"freq_hz": round(freq, 2), "magnitude": round(mag, 5)})
    mags.sort(key=lambda d: d["magnitude"], reverse=True)
    return mags[:top_k]


def autocorrelation_peaks(samples: List[float], max_lag: int = 1200, top_k: int = 3) -> List[Dict[str, float]]:
    """Normalized autocorrelation over lags to detect rhythm/pitch periodicity."""
    n = min(len(samples), 2400)
    x = samples[:n]
    denom = sum(v * v for v in x)
    if denom == 0.0:
        return []
    scores = []
    for lag in range(40, min(max_lag, n // 2)):
        num = sum(x[i] * x[i + lag] for i in range(n - lag))
        scores.append((lag, num / denom))
    # Pick simple local maxima
    peaks = []
    for i in range(1, len(scores) - 1):
        if scores[i][1] > scores[i - 1][1] and scores[i][1] > scores[i + 1][1] and scores[i][1] > 0.15:
            peaks.append({"lag_samples": scores[i][0], "lag_ms": round(scores[i][0] * 1000.0 / SAMPLE_RATE, 2), "r": round(scores[i][1], 4)})
    peaks.sort(key=lambda d: d["r"], reverse=True)
    return peaks[:top_k]
