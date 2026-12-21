#!/usr/bin/env python3
"""Score a matched-comparison unit's settled periods on local control DUTs.

    python3 -I settled_counts.py --compare640 <root> --leg extracted
        --unit n127_mos_tt_125c_3v3_f0640 --pinned-pdk DIR --out DIR
        [--dut NAME=PATH ...] [--jobs 2]

The 64 ns probe (`make_hot_probes.py`) screens the first stage's
divide-by-two; the swallow that tells N=127 from N=128 is decided only once
the modulus chain has settled, far outside that window. This runs the leg's
own committed deck for `unit` -- the full transient and its per-edge `.meas`
cards, verbatim -- against each control DUT named by `--dut` (NAME=PATH; the
leg's staged DUT when none is named), with the pinned model cards and the
host's OSDI objects staged beside it, and scores the settled FB periods
exactly as `collect_maxfreq.py` and `score.py` do: the rising CKIN edges
inside each half-open `[FB rise, next FB rise)` interval from the unit's
`t_settle_s` to `t_score_end_s`. Prints one line per control and keeps each
control's deck and ngspice stdout under `<out>/<name>/`. Each invocation
re-stages its inputs and runs ngspice, even when reusing a control name.
Stdlib only.
"""
import argparse
import concurrent.futures
import fcntl
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "sg13cmos5l-divider-max-frequency" / "testbench"))
sys.path.insert(0, str(HERE.parents[2] / "tools"))
import collect_maxfreq as collector  # noqa: E402
from stage_pinned_pdk import stage_pinned_pdk, write_staged_manifest  # noqa: E402

OSDI = ["mosvar", "psp103", "psp103_nqs"]


def score(log, meta):
    """`(verdict, counts, periods)` from one unit's ngspice stdout."""
    ok, _bad = collector.parse_stdout(log)
    n = meta["n_nominal"]
    clk = collector.edges(ok, "tck", meta["k_ck"])
    fb = collector.edges(ok, "tfb", meta["k_fb"])
    periods, scored = collector.bucket(clk, fb, n, meta["t_settle_s"], meta["t_score_end_s"])
    # the deck's last CKIN edge measured: the transient ran to its stop (the
    # cards for edges past the stop time fail on every unit, passing or not)
    ran = f"tck_{meta['k_ck']}" in ok
    verdict = collector.verdict_of("pass" if ran else "fail", scored, n)
    return verdict, [p["count"] for p in scored], [p["count"] for p in periods]


def run(name, dut, deck, out, pinned, expected):
    work = out / name
    work.mkdir(exist_ok=True)
    # Keep the staged inputs and stdout together when another invocation
    # uses the same output name while this simulation is running.
    with (work / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        log = work / "stdout.log"
        log.unlink(missing_ok=True)
        shutil.copyfile(dut, work / "divider_chain.spice")
        rows = stage_pinned_pdk(pinned, work / "pdk", ["cornerMOShv.lib"], OSDI, label=f"settled {name}")
        write_staged_manifest(work / "staged_pdk.sha256.csv", rows, sort_rows=True)
        for staged_name, _, digest in rows:
            if staged_name.startswith("models/") and digest != expected[staged_name]:
                raise SystemExit(f"{name}: {staged_name} differs from the leg's pinned model card")
        text = re.sub(r"^(\.lib |pre_osdi )(models|osdi)/", r"\1pdk/\2/", deck, flags=re.M)
        (work / "unit.sp").write_text(text)
        with log.open("w") as stream:
            result = subprocess.run(["ngspice", "-n", "-b", "unit.sp"], cwd=work,
                                    stdout=stream, stderr=subprocess.STDOUT)
        if result.returncode:
            raise SystemExit(f"{name}: ngspice exit {result.returncode}, see {log}")
        return name, log.read_text(errors="replace")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--compare640", required=True, help="a comparison root (compare640-rN)")
    ap.add_argument("--leg", required=True)
    ap.add_argument("--unit", required=True)
    ap.add_argument("--pinned-pdk", type=Path, required=True,
                    help="PDK tree providing the pinned model cards and host-built OSDI")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--dut", action="append", default=[], metavar="NAME=PATH")
    ap.add_argument("--jobs", type=int, default=2)
    a = ap.parse_args(argv)
    root = Path(a.compare640).resolve()
    out = a.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    stage = root / a.leg
    deck = (stage / "decks" / f"{a.unit}.sp").read_text()
    meta = __import__("json").loads((stage / "manifest.json").read_text())[a.unit]
    with (stage / "staged_pdk.sha256.csv").open(newline="") as stream:
        expected = {row["staged_name"]: row["sha256"] for row in __import__("csv").DictReader(stream)}
    duts = dict(spec.split("=", 1) for spec in a.dut) or {a.leg: str(stage / "decks" / "divider_chain.spice")}
    verdicts = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:
        futures = [pool.submit(run, name, Path(path).resolve(), deck, out, a.pinned_pdk, expected)
                   for name, path in duts.items()]
        for future in concurrent.futures.as_completed(futures):
            name, log = future.result()
            verdicts[name] = score(log, meta)
    for name in duts:
        verdict, counts, periods = verdicts[name]
        print(f"{name:24} verdict={verdict:9} settled={counts} all={periods}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
