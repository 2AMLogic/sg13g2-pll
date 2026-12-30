#!/usr/bin/env python3
"""Sensitivity of the extracted DR-019 divider's low-voltage miss (issue #735).

Edits the raw extracted netlist (capacitors removed or scaled, device widths
scaled) and renders one deck per variant at N=127, mos_tt, 27 C, 2.97 V,
1562 MHz. These are NETLIST EDITS, not layouts: a widened device keeps the
extracted wiring parasitics unchanged, so a passing variant is a sizing lead
and never qualification evidence.

    python3 -I diag_parasitics.py render BASE
    klt sim BASE/diag.request.json --backend batch --wait-for-capacity 600 \
        -o BASE/run --report-out BASE/report.json --format json
    python3 -I diag_parasitics.py collect BASE RESULTS.csv

BASE is the --outdir of
    gen_maxfreq_requests.py detail --pex --dut-snapshot <raw extraction> \
        --pinned-pdk DIR --outdir BASE --units n127_mos_tt_27c_2v97_f1562_detail
"""
import csv
import json
import pathlib
import re
import sys

UID = "n127_mos_tt_27c_2v97_f1562_detail"
N, FIN = 127, 1562e6
GROUND = ("vsubs", "0")


def net_of(node):
    return node.split("__")[0]


def every(a, b):
    return True


def touching(pred):
    return lambda a, b: pred(a) or pred(b)


def named(*names):
    return touching(lambda n: n in names)


def prefixed(*prefixes):
    return touching(lambda n: n.startswith(prefixes))


XD0 = prefixed("XD0_")
CLOCKS = touching(lambda n: re.fullmatch(r"CKIN|ck\d|mod\d", n) is not None)
XD0_IO = touching(lambda n: n.startswith("XD0_") or n in ("ck1", "CKIN", "mod0", "net1"))
DQ_PATH = prefixed("XD0_dq", "XD0_XSW", "XD0_XDFFQ", "ck1")

# name -> (capacitor selector or None, capacitor scale, {cell: width factor})
ALL = "XD0 XD1 XD2 XD3 XD4 XD5 XFRT".split()
VARIANTS = {"base": (None, 1, {})}
for _name, _select in {
    "noC": every,
    "noC_coupling": lambda a, b: b not in GROUND,
    "noC_xd0_internal": XD0,
    "noC_outside_xd0_io": lambda a, b: not XD0_IO(a, b),
    "noC_xd0_io": XD0_IO,
    "noC_mod0": named("mod0"),
    "noC_net1": named("net1"),
    "noC_xd0_pb": named("XD0_pb"),
    "noC_ck1_ckin": named("ck1", "CKIN"),
    "noC_xd0_dff": prefixed("XD0_XDFFM", "XD0_XDFFQ"),
    "noC_dq_path": DQ_PATH,
}.items():
    VARIANTS[_name] = (_select, 0, {})
VARIANTS["halfC"] = (every, 0.5, {})
for _name, _widths in {
    "all_x2": {c: 2 for c in ALL},
    "w0_1p5": {"XD0": 1.5},
    "w0_2": {"XD0": 2},
    "w0_3": {"XD0": 3},
    "w0_2_w1_2": {"XD0": 2, "XD1": 2},
    "w0_2_w1_2_w2_2": {"XD0": 2, "XD1": 2, "XD2": 2},
    "w0_2_w1_2p5": {"XD0": 2, "XD1": 2.5},
    "w0_3_w1_1p5": {"XD0": 3, "XD1": 1.5},
    "w0_3_w1_2": {"XD0": 3, "XD1": 2},
    "w0_3_w1_2p5": {"XD0": 3, "XD1": 2.5},
    "w0_3_w1_3": {"XD0": 3, "XD1": 3},
    "w0_3_w1_2_w2_1p5": {"XD0": 3, "XD1": 2, "XD2": 1.5},
}.items():
    VARIANTS[_name] = (None, 1, _widths)
VARIANTS["w0_2_noC_clocks"] = (CLOCKS, 0, {"XD0": 2})
VARIANTS["w0_2_noC_xd1_internal"] = (prefixed("XD1_"), 0, {"XD0": 2})
VARIANTS["w0_2_halfC"] = (every, 0.5, {"XD0": 2})


def edit(netlist, select, scale, widths):
    """Return the edited netlist (SPICE continuation lines joined first)."""
    out = []
    for line in re.sub(r"\n\+ ?", " ", netlist).splitlines():
        p = line.split()
        if select and len(p) == 4 and p[0].startswith("C") and select(net_of(p[1]), net_of(p[2])):
            line = f"* {line}" if scale == 0 else f"{p[0]} {p[1]} {p[2]} {float(p[3]) * scale}"
        elif widths and line.startswith("X$"):
            # A device belongs to the cell(s) named by its internal nets.
            cells = {m[1] for n in p[1:5] if (m := re.match(r"(XD\d|XFRT)_", net_of(n)))}
            factor = next((widths[c] for c in ALL if c in cells and c in widths), 1)
            if factor != 1:
                line = re.sub(r"\b(W|AS|AD|PS|PD)=([0-9.]+)([UP])",
                              lambda m: f"{m[1]}={float(m[2]) * factor:.4g}{m[3]}", line)
        out.append(line)
    return "\n".join(out) + "\n"


def render(base):
    decks = base / "decks"
    netlist = (decks / "divider_chain.spice").read_text()
    deck = (decks / f"{UID}.sp").read_text()
    units = []
    for name, spec in VARIANTS.items():
        (decks / f"dut_{name}.spice").write_text(edit(netlist, *spec))
        text = deck.replace(".include divider_chain.spice", f".include dut_{name}.spice")
        # No waveform dumps: the edge measurements carry the verdict.
        text = re.sub(r"(?m)^\s*(linearize|wrdata) .*$", "", text)
        (decks / f"{name}.sp").write_text(text)
        units.append({"id": name, "deck": f"decks/{name}.sp", "timeout_s": 1500})
    request = json.loads((base / "detail.request.json").read_text())
    request["decks"] = units
    request["batch"].update(max_units_per_job=8, max_concurrent_jobs=5, job_timeout_s=3400)
    request["options"]["max_workers"] = 8
    (base / "diag.request.json").write_text(json.dumps(request, indent=2) + "\n")
    print(f"wrote {len(units)} variants")


def edges(log, name):
    found = {int(k): float(v) for k, v in
             re.findall(rf"(?m)^{name}_(\d+)\s*=\s*([0-9.eE+-]+)", log)}
    return [found[k] for k in sorted(found)]


def collect(base, results):
    report = json.loads((base / "report.json").read_text())
    rows = []
    for unit in report["units"]:
        folder = base / "run" / unit["id"]
        log = (folder / "stdout.bin").read_text(errors="replace")
        ck, fb = edges(log, "tck"), edges(log, "tfb")
        lo, hi = 2 * N / FIN, 7.5 * N / FIN
        counts = [sum(a <= x < b for x in ck) for a, b in zip(fb, fb[1:]) if a >= lo and b <= hi]
        current = re.search(r"i_vdd_avg\s*=\s*([-0-9.eE+]+)", log)
        if unit["status"] != "pass" or not ck or current is None:
            raise SystemExit(f"{unit['id']}: no usable measurement")
        verdict = ("exact" if len(counts) >= 5 and set(counts) == {N}
                   else "fb-stopped" if not counts else "miscount")
        dut = [v for k, v in unit["include_sha256"].items() if k.endswith(".spice")]
        rows.append([unit["id"], verdict, " ".join(map(str, counts)),
                     f"{abs(float(current[1])) * 1e3:.5f}", dut[0], unit["deck_sha256"]])
    if sorted(r[0] for r in rows) != sorted(VARIANTS):
        raise SystemExit("report does not cover every variant")
    with open(results, "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["variant", "verdict", "ckin_per_scored_fb_period",
                    "vdd_div_mean_ma", "dut_sha256", "deck_sha256"])
        w.writerows(sorted(rows, key=lambda r: list(VARIANTS).index(r[0])))
    print(f"wrote {len(rows)} rows")


if __name__ == "__main__":
    if sys.argv[1:2] == ["render"] and len(sys.argv) == 3:
        render(pathlib.Path(sys.argv[2]))
    elif sys.argv[1:2] == ["collect"] and len(sys.argv) == 4:
        collect(pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]))
    else:
        raise SystemExit(__doc__)
