#!/usr/bin/env python3
"""Regenerate the three `klt sim` request files in this directory.

    python3 -I gen_requests.py --pinned-pdk DIR     (or PINNED_PDK=DIR)

`DIR` is the `ihp-sg13cmos5l` tree.  To reproduce the campaign, use
`607e18d4bd9214a52575c194b4181ef449f9252f` beside `ihp-sg13g2` at
`5cccb161f7492697cfa52eb14dc03beb00bdca9e`.  There is no `$PDK_ROOT`
fallback.

mc.request.json                the campaign: 5 mismatch-enabled process
                               corners x 3 temperatures x N=100, seed 178,
                               batch backend (1500 units).
negative_control.request.json  mos_tt (NO mismatch section) x 27 C x 20
                               samples, local: every spread must be exactly 0.
positive_probe.request.json    mos_tt_mismatch x 27 C x 3 samples, local: the
                               spread must be non-zero (the mismatch section
                               is live under this exact netlist).

All three share one measurement block and one options block, so a control
exercises the same deck path as the campaign.

The mm_ok guard
---------------
The CMOS5L model symlinks resolve into the sibling `ihp-sg13g2` tree.
With the repository's cold-start pair (`ihp-sg13cmos5l` at `f7bca326...`
and `ihp-sg13g2` at `5cccb161...`), all eight libraries match the recorded
campaign digests and both HV MOS subcircuits default to `mm_ok=1`.  With
both trees at `f7bca326...`, four libraries differ and both defaults are
`mm_ok=0`.

The frozen netlist has no instance-level `mm_ok` overrides.  With both
defaults off, every `agauss(...)` collapses to its nominal and the campaign
would report zero sigma.  `check_mismatch_enabled()` follows the model
includes in the campaign's mismatch sections and requires `mm_ok=1` for
both HV devices in each section.
See ../records/RECORD-002 and ../README.md "Mismatch is PDK-revision
sensitive".

The committed campaign records cite the former pin and carry
`old-revision` addenda according to `sim/README.md`'s provenance contract.
The staging mechanism is the same one
`../../sg13cmos5l-vco-kvco-table/testbench/gen_rerun318.py` uses for issue
#318: `options.stage_model_inputs`, which
stages `models.lib`'s whole `.include` closure plus the OSDI objects from the
*submitting* host and reports a sha256 per staged file in the response's
`environment.staged_model_inputs[]` -- so the record can state the bytes that
ran instead of trusting the fleet image.  `models.pdk` is deliberately
omitted so the worker uses the staged files.
"""
import argparse
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "sim" / "tools"))  # python3 -I: no script dir
from stage_pinned_pdk import INCLUDE_RE, resolve_pinned_pdk, walk_model_closure  # noqa: E402

CORNER_LIB = "cornerMOShv.lib"
POSITIVE_CORNER = "mos_tt_mismatch"
MISMATCH_CORNERS = (POSITIVE_CORNER, "mos_ss_mismatch", "mos_ff_mismatch",
                    "mos_sf_mismatch", "mos_fs_mismatch")
HV_DEVICES = ("sg13_hv_nmos", "sg13_hv_pmos")
# Match a named section through its own .endl without crossing another section.
LIB_SECTION = re.compile(
    r"^[ \t]*\.lib[ \t]+(\w+)[ \t]*\n"
    r"((?:^(?![ \t]*\.(?:lib|endl)\b).*\n)*)"
    r"^[ \t]*\.endl(?:[ \t]+\1)?[ \t]*$", re.I | re.M)

#: `.subckt <name> ... mm_ok=<v> ...` -- the per-instance mismatch enable.
HV_SUBCKT = re.compile(r"^\.subckt[ \t]+(sg13_hv_[np]mos)([ \t].*)?$", re.I | re.M)
QUOTED = re.compile(r"'(?:\\.|[^'\\])*'|" r'"(?:\\.|[^"\\])*"')
END_COMMENT = re.compile(r"(?:;|//|(?<![^\s,])\$).*")
MM_OK = re.compile(r"(?<!\S)mm_ok[ \t]*=[ \t]*(\S+)", re.I)
NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:e[+-]?\d+)?", re.I)


def hv_defaults(text):
    """Read literal HV defaults from logical SPICE cards."""
    lines = []
    for line in text.splitlines():
        if line.lstrip().startswith(("*", "#")):
            continue
        # A quoted expression is opaque to this literal-default check. Mask
        # it before removing end-of-line comments, then join continuations.
        code = END_COMMENT.sub("", QUOTED.sub("?", line)).strip()
        if code:
            lines.append(code)
    cards = "\n".join(lines).replace("\n+", " ")
    for name, parameters in HV_SUBCKT.findall(cards):
        values = MM_OK.findall(parameters)
        value = float(values[0]) if len(values) == 1 and NUMBER.fullmatch(values[0]) else None
        yield name.lower(), value


def check_mismatch_enabled(models: pathlib.Path) -> list[pathlib.Path]:
    """Verify the declarations selected in every requested mismatch corner."""
    corner_lib = (models / CORNER_LIB).resolve()
    if not corner_lib.is_file():
        raise SystemExit(f"mm_ok guard: {corner_lib} is not a readable file")
    sections = LIB_SECTION.findall(corner_lib.read_text(errors="replace"))
    proof = set()
    problems = []
    for corner in MISMATCH_CORNERS:
        bodies = [body for name, body in sections if name.lower() == corner]
        if len(bodies) != 1:
            problems.append(f"{corner}: expected one section in {corner_lib}, found {len(bodies)}")
            continue
        body, = bodies
        seeds = INCLUDE_RE.findall(body)
        if any("/" in target or target.startswith("$") for target in seeds):
            raise SystemExit(f"mm_ok guard ({corner}): expected same-directory includes in {corner_lib}")
        inputs = walk_model_closure(models, seeds, label=f"mm_ok guard ({corner})")
        sources = [(corner_lib, body)]
        sources.extend((src, src.read_text(errors="replace")) for _, src in inputs)
        declarations = {dev: [] for dev in HV_DEVICES}
        for src, text in sources:
            for dev, value in hv_defaults(text):
                declarations[dev].append((value, src))
        for dev, found in declarations.items():
            if len(found) != 1:
                files = ", ".join(str(src) for _, src in found)
                problems.append(f"{corner}: expected one {dev} declaration, found {len(found)}"
                                + (f" in {files}" if files else f" from {corner_lib}"))
                continue
            (value, src), = found
            if value != 1.0:
                default = f"mm_ok={value:g}" if value is not None else "no numeric mm_ok default"
                problems.append(f"{corner}: {dev} has {default} in {src}")
            else:
                proof.add(src)
    if problems:
        raise SystemExit(
            "mm_ok guard: expected mm_ok=1 for both HV MOS devices in each mismatch section.\n"
            + "\n".join(problems)
            + "\nCheck the resolved ihp-sg13g2 model libraries. The campaign used "
              "ihp-sg13cmos5l 607e18d4 beside ihp-sg13g2 5cccb161. "
              "The cold-start pair (ihp-sg13cmos5l f7bca326, ihp-sg13g2 5cccb161) "
              "also enables mismatch. With both trees at f7bca326 the defaults are off.")
    return sorted(proof)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--pinned-pdk", default=None,
        help="ihp-sg13cmos5l tree (or PINNED_PDK). For reproduction use "
             "607e18d4 beside ihp-sg13g2 5cccb161. The cold-start pair "
             "(ihp-sg13cmos5l f7bca326, ihp-sg13g2 5cccb161) also passes "
             "the mm_ok guard. Both trees at f7bca326 disable mismatch. "
             "No $PDK_ROOT fallback.")
    a = ap.parse_args()
    pdk = resolve_pinned_pdk(a.pinned_pdk, prog="gen_requests.py")
    tech = pdk / "libs.tech" / "ngspice"
    proof = check_mismatch_enabled(tech / "models")

    base = {
        "engine": "ngspice",
        "netlist": "tb_cp_mc.sp",
        "models": {"lib": str(tech / "models" / CORNER_LIB)},
        "analysis": {"kind": "dc", "args": "Vup 0 3.3 3.3"},
        "measurements": [
            {"name": "iup_a", "unit": "A", "expr": "i(Vout)[1]"},
            {"name": "idn_a", "unit": "A", "expr": "i(Vout)[0]"},
            # (Iup + Idn) / mean(|Iup|, |Idn|), Idn < 0.  Limit: see README
            # "Limit" -- an evidence-derived screening limit, NOT a ratified
            # spec number (spec row 7 proposes none).
            {"name": "mismatch_pct", "unit": "%",
             "expr": "(i(Vout)[1] + i(Vout)[0]) / ((i(Vout)[1] - i(Vout)[0]) / 2) * 100",
             "limits": {"min": -3.5, "max": 3.5}},
        ],
        "options": {
            "osdi_preload": [f"{tech}/osdi/{n}.osdi"
                             for n in ("psp103", "psp103_nqs", "mosvar")],
            "stage_model_inputs": True,
            # num_threads=1: one ngspice thread per unit, so the fleet
            # instance's own concurrency owns the parallelism (as in the
            # sibling bench's rerun requests).
            "ngspice_init": ["set numdgt=12", "set num_threads=1"],
            # 30 s per unit is ~180x the measured 0.167 s a unit of this deck
            # takes, and it is also what sizes the campaign's shards: the
            # fleet's whole-job ceiling is 3600 s, so `job_ceiling_check:
            # "split"` packs floor((3600 - 120) / 30) = 116 units per job and
            # submits ceil(1500 / 116) = 13 of them.
            "timeout_s": 30,
        },
    }

    def emit(name, **over):
        r = json.loads(json.dumps(base))
        r.update(over)
        (HERE / name).write_text(json.dumps(r, indent=2) + "\n")
        print("wrote", name)

    emit("mc.request.json", backend="batch",
         # Host rules: a multi-corner / Monte Carlo grid goes to the batch
         # fleet, and the submit waits for Spot capacity instead of failing.
         # 1500 units do not fit one job: klt's conservative fully-serial
         # bound (timeout_s x units + 120 s) exceeds the fleet's 3600 s
         # whole-job ceiling, so the run is split into balanced shard jobs
         # that each fit, at most 4 in flight so one campaign does not take
         # the whole shared fleet. Monte Carlo seeds are sample_index-derived
         # and resolved client-side, so slicing the unit list does not change
         # a single draw.
         batch={"capacity_wait_s": 600, "job_ceiling_check": "split",
                "max_concurrent_jobs": 4},
         corners={"process": MISMATCH_CORNERS,
                  "temperature_c": [-40, 27, 125]},
         monte_carlo={"n": 100, "seed": 178, "vary": "mismatch",
                      "quantiles": [0.5, 5, 50, 95, 99.5]})
    emit("negative_control.request.json", backend="local",
         corners={"process": ["mos_tt"], "temperature_c": [27]},
         monte_carlo={"n": 20, "seed": 178, "vary": "mismatch"})
    emit("positive_probe.request.json", backend="local",
         corners={"process": [POSITIVE_CORNER], "temperature_c": [27]},
         monte_carlo={"n": 3, "seed": 178, "vary": "mismatch"})
    print(f"mm_ok guard: per-instance mismatch enabled by default in {pdk}"
          f" (proof read from {', '.join(map(str, proof))})")


if __name__ == "__main__":
    main()
