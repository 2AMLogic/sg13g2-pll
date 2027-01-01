"""AC deck replay and loop measurements for the SG13CMOS5L bandwidth bench."""

import math
import os
import subprocess
import sys
from pathlib import Path

MEASUREMENT_COLUMNS = ("fc_hz", "pm_deg", "fc_ceiling_hz", "meets_ceiling", "meets_pm45")
RESULT_HEADER = ("pvt_bundle", "band_code", "kvco_interval", "kvco_hz_per_v",
                 "fvco_hz", "fref_hz", "n_div", "trim_code", "icp_a") + MEASUREMENT_COLUMNS


def run_ac(tmpl, subs, tag):
    src = (Path(__file__).parent / tmpl).read_text()
    for key, value in subs.items():
        src = src.replace(key, str(value))
    # ngspice does not expand environment variables in .lib or .include paths.
    src = src.replace("@PDK_ROOT@", os.environ["PDK_ROOT"]).replace("@PDK@", os.environ["PDK"])

    work = Path(os.environ["WORK"])
    deck = work / f"tb_{tag}.sp"
    deck.write_text(src)
    result = subprocess.run(["ngspice", "-b", deck.name], cwd=work,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True)
    if result.returncode != 0:
        print(f"ngspice failed for {tag} (exit {result.returncode}):",
              file=sys.stderr)
        print(result.stdout, file=sys.stderr)
        raise SystemExit(f"ngspice failed for {tag} -- exit {result.returncode}")

    rows = []
    with (work / "ac.dat").open() as data:
        for line in data:
            fields = line.split()
            if len(fields) >= 4:
                try:
                    rows.append((float(fields[0]), float(fields[1]), float(fields[3])))
                except ValueError:
                    pass
    return rows


def crossover(rows):
    """Interpolate frequency (Hz) and phase margin (deg) at the first downward unity crossing.

    Return (None, None) when the sweep contains no such crossing.
    """
    prev = None
    for f, m, ph in rows:
        if prev and prev[1] >= 1.0 > m and m > 0:
            f0, m0, p0 = prev
            t = (0.0 - math.log10(m0)) / (math.log10(m) - math.log10(m0))
            fc = 10 ** (math.log10(f0) + t * (math.log10(f) - math.log10(f0)))
            pm = 180.0 + (p0 + t * (ph - p0))
            return fc, pm
        prev = (f, m, ph)
    return None, None


def measurement_fields(fref, fc, pm):
    """The MEASUREMENT_COLUMNS values for a crossover at `fc` Hz with phase
    margin `pm` deg at reference frequency `fref` Hz, in that column order.

    `fc` and `pm` are crossover()'s raw return values: (None, None) for a sweep
    with no downward unity crossing. Both limits are applied to the raw values
    before formatting, so a 449999.96 Hz crossover at f_ref=4.5 MHz passes the
    f_ref/10 ceiling although it prints as 4.500000e+05, and a 44.9996 deg
    margin fails the 45 deg floor although it prints as 45.000. A missing
    crossing is NA everywhere except the ceiling, which depends on fref only.
    """
    ceiling = fref / 10
    return ("NA" if fc is None else f"{fc:.6e}",
            "NA" if pm is None else f"{pm:.3f}",
            f"{ceiling:.6e}",
            "NA" if fc is None else ("yes" if fc < ceiling else "no"),
            "NA" if pm is None else ("yes" if pm >= 45 else "no"))


def gains(icp, kvco_hz, n):
    return {"@KD@": repr(icp / (2 * math.pi)),
            "@KV@": repr(2 * math.pi * kvco_hz),
            "@INVN@": repr(1.0 / n)}
