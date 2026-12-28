#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-cp-icp-trim/testbench/gen_otabuf_pvt_pinned.py
(issue #517) -- RECORD-008 of this slug.

    python3 -I gen_otabuf_pvt_pinned.py --pinned-pdk DIR      (or PINNED_PDK=DIR)

Rewrites RECORD-005's four committed batch requests (and a one-corner probe
of the first) so that they stage the PINNED model closure instead of whatever
tree `/home/ubuntu/share/pdk/ihp-sg13cmos5l` happens to be on the submitting
host.  The committed requests stay byte-identical; the new files sit beside
them with a `.pinned` infix:

    otabuf_pvt.pinned.request.json       DC tracking + trim table, 5 MOS x {-40, 27, 125} C (15 units)
    otabuf_supply.pinned.request.json    DC, mos_tt / 27 C x VDD {3.0, 3.6} (2 units)
    otabuf_cin_pvt.pinned.request.json   AC buffer loading on VOUT (15 units)
    otabuf_lg_pvt.pinned.request.json    AC buffer loop gain / PM (15 units)
    otabuf_probe.pinned.request.json     the DC request at mos_tt / 27 C only (1 unit): the
                                         fleet probe, the corner RECORD-005 ran locally
    pinned-closure.csv                   every file the requests stage, with its sha256

Why (issue #517 step 2; the #318 / #319 "pinned closure" route): the
committed requests name absolute model and OSDI paths under
`/home/ubuntu/share/pdk`.  On the host that wrote them that tree was the git
checkout at the `PDK-PIN ihp-sg13cmos5l` revision; on a worker whose
`~/share/pdk` has since been synced to the newer artifact-broker install it is
not, and `options.stage_model_inputs` would ship the newer bytes -- on the
host that ran RECORD-008 four of the eight HV-MOS model libraries differ
between the two installs.  At the pin, every file of this bench's closure --
the eight HV-MOS model libraries and the OSDI paths -- is a symlink into the
sibling `ihp-sg13g2` tree, so the pinned bytes ARE that tree's bytes.  This
generator therefore points the requests at the `ihp-sg13g2` tree and refuses
to emit anything unless every file it will stage hashes to the value recorded
by the two committed pinned-closure manifests that were produced from
git-verified checkouts of the pins (`sg13cmos5l-vco-kvco-table` RECORD-002's
`corners/staged_pdk_rerun318.sha256.csv` and
`sg13cmos5l-closed-loop-real-divider` RECORD-003's
`testbench/pvt/pinned-closure.csv`).  That is a content check, not a path
check: it holds for a git checkout at the pin and for the v0.3.0 release
install alike, whose `libs.tech/ngspice/models` is byte-identical to the pin.

`--pinned-pdk` is that `ihp-sg13g2` tree.  Only `models.lib` and
`options.osdi_preload` change; every other field -- the netlist, the analysis,
every expression, every limit, the remaining options, the corner axes and the
batch block -- is copied verbatim and asserted equal to the committed request.

Submit with (host policy: no local ngspice grids):

    klt sim otabuf_probe.pinned.request.json --backend batch --wait-for-capacity 600 ...
    klt sim --batch-set otabuf_pvt.pinned.request.json otabuf_supply.pinned.request.json \
        otabuf_cin_pvt.pinned.request.json otabuf_lg_pvt.pinned.request.json \
        --wait-for-capacity 600 --capacity-retries 3 ...
"""
import argparse
import copy
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "sim" / "tools"))  # python3 -I: no script dir
from stage_pinned_pdk import pinned_closure, resolve_pinned_pdk  # noqa: E402

#: The HV-MOS closure this DUT reads: `cornerMOShv.lib`'s same-directory
#: include closure plus the three OSDI objects the committed requests preload.
#: Values are the sha256 the two committed pinned-closure manifests record.
PINNED = {
    "models/cornerMOShv.lib": "5a1f862dc304fdfe2fb9758b15d54809a688d83c3ce981dad2e8473b3e93481a",
    "models/sg13g2_moshv_mod.lib": "d4b348b494998d7057bdde6fb111c60153d8b86175fafcfc6de461737e7a644b",
    "models/sg13g2_svaricaphv_mod.lib": "1462f67e80da7f5fa6f6b51efb0eb0e4dc7ef2da28d8bfde95a19ce2a780580a",
    "models/sg13g2_moshv_mismatch.lib": "2e9612bdb8252c281f422511039dc9b3ea983892aec89f8ef3361592e68fed09",
    "models/sg13g2_moshv_mod_mismatch.lib": "be170c9619bed19215f7f7b55141e0869344874e3fcf7f30b2d2aa37659b1a0e",
    "models/sg13g2_svaricaphv_mod_mismatch.lib": "16da7669ee7e963645a604f64770d2f8d871fa8483c34e3dddaa9fcf01c51f50",
    "models/sg13g2_moshv_stat.lib": "cd30f22637e41fdbbaba506ebe0f17746b8438027e4651a7a87b241a39d68903",
    "models/sg13g2_moshv_parm.lib": "eea5bbed39184cb1e2654ae29425a9ed6ee2f2341d6cb76c472591c75237bd35",
    "osdi/psp103.osdi": "2e4299c4683997e26469410dc1ab36b02ced924b1ac0972d6c4eae360e1fc796",
    "osdi/psp103_nqs.osdi": "839b164483205601c09032951f6c41d3580f15e506dc40a7202950d3afbdfc7d",
    "osdi/mosvar.osdi": "25e64a374ab523dbfeb7ffed75dcb8b086ee10f06120a9074bd68b92d7b0fb41",
}
SEED, OSDI = "cornerMOShv.lib", ("psp103", "psp103_nqs", "mosvar")

#: committed request -> pinned request (same directory, so `netlist` stays valid)
GRIDS = ["otabuf_pvt", "otabuf_supply", "otabuf_cin_pvt", "otabuf_lg_pvt"]
PROBE_SRC, PROBE_OUT = "otabuf_pvt", "otabuf_probe"


def verify_pinned_closure(pdk: pathlib.Path, prog: str) -> list[tuple[str, str, str]]:
    """Stage nothing; return the manifest rows after checking every file the
    requests will stage against PINNED.  Aborts on a missing, extra or
    different byte, naming the file."""
    rows = pinned_closure(pdk, [SEED], list(OSDI), label=prog)
    malformed = sorted(n for n, h in PINNED.items() if not re.fullmatch(r"[0-9a-f]{64}", h))
    if malformed:
        raise SystemExit(f"{prog}: PINNED sha256 is not 64 hex for {', '.join(malformed)} "
                         "(a typo in this generator, not in the PDK tree)")
    got = {name: h for name, _, h in rows}
    for name in sorted(set(PINNED) - set(got)):
        raise SystemExit(f"{prog}: pinned closure is missing {name}")
    for name in sorted(set(got) - set(PINNED)):
        raise SystemExit(f"{prog}: {name} is not part of this bench's pinned closure")
    bad = [n for n in sorted(got) if got[n] != PINNED[n]]
    if bad:
        raise SystemExit(
            f"{prog}: --pinned-pdk does not hold the pinned bytes (sha256 differs for "
            f"{', '.join(bad)}). Point it at the ihp-sg13g2 tree at sim/README.md's "
            "PDK-PIN ihp-sg13g2 revision (5cccb161...). See the module docstring.")
    return rows


def pin_request(req: dict, ng: pathlib.Path, src: str) -> dict:
    """Copy `req`, repointing only `models.lib` and `options.osdi_preload`."""
    out = copy.deepcopy(req)
    if pathlib.Path(req["models"]["lib"]).name != SEED:
        raise SystemExit(f"{src}: models.lib is not {SEED}; refusing to rewrite")
    if [pathlib.Path(p).name for p in req["options"]["osdi_preload"]] != [f"{n}.osdi" for n in OSDI]:
        raise SystemExit(f"{src}: osdi_preload is not exactly {', '.join(OSDI)}; refusing")
    if req.get("backend") != "batch" or req.get("options", {}).get("stage_model_inputs") is not True:
        raise SystemExit(f"{src}: not a batch request with stage_model_inputs; refusing")
    out["models"]["lib"] = str(ng / "models" / SEED)
    out["options"]["osdi_preload"] = [str(ng / "osdi" / f"{n}.osdi") for n in OSDI]
    back = copy.deepcopy(out)
    back["models"]["lib"] = req["models"]["lib"]
    back["options"]["osdi_preload"] = req["options"]["osdi_preload"]
    assert back == req, src  # everything but the two path fields is verbatim
    return out


def emit(name: str, req: dict) -> None:
    (HERE / name).write_text(json.dumps(req, indent=2) + "\n")
    print(f"wrote {name}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pinned-pdk", default=None,
                    help="the ihp-sg13g2 tree holding sim/README.md's pinned model "
                         "bytes (env: PINNED_PDK). Required; verified by content.")
    a = ap.parse_args()
    pdk = resolve_pinned_pdk(a.pinned_pdk, prog="gen_otabuf_pvt_pinned.py")
    rows = verify_pinned_closure(pdk, "gen_otabuf_pvt_pinned.py")
    ng = pdk / "libs.tech" / "ngspice"

    pinned = {}
    for stem in GRIDS:
        src = f"{stem}.request.json"
        pinned[stem] = pin_request(json.loads((HERE / src).read_text()), ng, src)
        emit(f"{stem}.pinned.request.json", pinned[stem])
    probe = copy.deepcopy(pinned[PROBE_SRC])
    probe["corners"] = {"process": ["mos_tt"], "temperature_c": [27]}
    emit(f"{PROBE_OUT}.pinned.request.json", probe)

    with open(HERE / "pinned-closure.csv", "w", newline="") as fh:
        fh.write("staged_name,source_path,sha256\n")
        for name, src, h in rows:
            fh.write(f"{name},{src},{h}\n")
    print(f"pinned closure: {len(rows)} files verified against the committed manifests")


if __name__ == "__main__":
    main()
