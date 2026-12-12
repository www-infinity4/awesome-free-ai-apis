"""Offline freshwater estimate. Run with Python 3.8+ for JSON on stdout."""
import argparse
import hashlib
import json
import math
from pathlib import Path

RHO = 1000.0  # kg/m^3
G = 9.81  # m/s^2
K = 2.2e9  # Pa, approximate constant bulk modulus
ATM = 101325.0  # Pa


def estimate(depth_m, rim_m_s, volume_m3):
    """Depth below the rim surface. Compare points at equal elevation.
    For solid-body rotation, integrate dp/dr = rho * omega^2 * r.
    The resulting drop does not apply to arbitrary vortex profiles.
    """
    if any(not math.isfinite(x) or x < 0 for x in (depth_m, rim_m_s, volume_m3)):
        raise ValueError("Inputs must be finite and nonnegative")
    head = RHO * G * depth_m
    drop = 0.5 * RHO * rim_m_s ** 2
    if not all(map(math.isfinite, (head, drop))):
        raise ValueError("Input outside numerical range")
    if head > 0.01 * K:
        raise ValueError("Beyond this model's conservative 1% strain limit")
    if drop > head:
        raise ValueError("Point above the depressed central surface. No liquid estimate.")
    gauge = head - drop
    energy = volume_m3 * gauge ** 2 / (2 * K)
    if not math.isfinite(energy):
        raise ValueError("Energy outside numerical range")
    return dict(rim_absolute_pa=ATM + head, axis_absolute_pa=ATM + gauge,
                surface_depression_m=drop / (RHO * G),
                axis_compression_fraction=gauge / K,
                axis_elastic_energy_j=energy)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--depth-m", type=float, default=100)
    parser.add_argument("--rim-m-s", type=float, default=10)
    parser.add_argument("--volume-m3", type=float, default=1)
    args = parser.parse_args()
    try:
        result = estimate(**vars(args))
    except (ValueError, OverflowError) as exc:
        parser.error(str(exc))
    print(json.dumps(dict(id="vortex-ai", inputs=vars(args), outputs=result,
                          source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()),
                     allow_nan=False, sort_keys=True))


if __name__ == "__main__":
    main()
