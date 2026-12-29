"""Measure unity-gain frequency and phase margin from ngspice wrdata sweeps."""

import argparse
import math
from pathlib import Path


def crossover(path):
    samples = []
    with path.open() as trace:
        for line_number, line in enumerate(trace, 1):
            if not line.strip():
                continue
            frequency, magnitude, phase_frequency, phase = map(float, line.split())
            if not all(map(math.isfinite, (frequency, magnitude, phase))):
                raise ValueError(f"non-finite sample at line {line_number}")
            if frequency != phase_frequency or frequency <= 0 or magnitude < 0:
                raise ValueError(f"invalid frequency or magnitude at line {line_number}")
            if samples and frequency <= samples[-1][0]:
                raise ValueError(f"frequencies out of order at line {line_number}")
            samples.append((frequency, magnitude, phase))

    for (f0, m0, phase0), (f1, m1, phase1) in zip(samples, samples[1:]):
        if m0 == 1 and m1 < 1:
            return f0, 180 + phase0
        if m0 > 1 >= m1 > 0:
            # Interpolate gain and frequency in log space, phase in degrees.
            fraction = math.log(m0) / (math.log(m0) - math.log(m1))
            fc = math.exp(math.log(f0) + fraction * (math.log(f1) - math.log(f0)))
            return fc, 180 + phase0 + fraction * (phase1 - phase0)
    raise ValueError("no descending unity-gain crossing")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("traces", type=Path, nargs="+")
    for path in parser.parse_args().traces:
        try:
            fc, pm = crossover(path)
        except (OSError, ValueError) as error:
            parser.exit(1, f"{path}: {error}\n")
        print(f"{path}: fc={fc:.6e} Hz PM={pm:.3f} deg")
