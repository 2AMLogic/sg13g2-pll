#!/usr/bin/env python3
"""sg13g2-pll :: sim/sg13cmos5l-klt-pex-signoff/track672/gen_track672.py
(issue #672) -- RECORD-013 of this slug: the idle VDUMP tracking grid of
sg13cmos5l-cp-icp-trim RECORD-009, reproduced on both cp legs.

    python3 -I gen_track672.py --pinned-pdk DIR      (or PINNED_PDK=DIR)

RECORD-012 (the #683 refresh) left one nominal VDUMP observation per leg at
the 10 uA point, single-steered (UP, then DN).  The idle tracking condition
(DR-010 condition 1) was never measured post-layout, at any other trim code or
at any other corner.  This generator derives, per leg, the deck and the three
requests that reproduce RECORD-009's idle DC grid verbatim:

    schematic/                       the flattened Amendment 1 leg, dut/pll_cp.schematic.sp
    extracted/                       the matched extraction, reports/refresh683/pll_cp.pex.spice
      tb_cp_track_dc.sp             RECORD-009's tb_cp_otabuf_dc_r2.sp with its six IDLE
                                     (off<code>) instances re-pinned onto `pll_cp`
      track_probe.request.json       1 unit: mos_tt / 27 C / 3.3 V (the fleet probe)
      track_pvt.request.json         15 units: 5 MOS x {-40, 27, 125} C at 3.3 V
      track_supply.request.json      2 units: mos_tt / 27 C at VDD 3.0 / 3.6 V
    leg-equivalence.json             the 28-device sizing comparison of the two legs
    pinned-closure.csv               the 11 staged model files with their sha256

The deck is derived by text substitution from the committed RECORD-009 deck,
every substitution occurrence-counted: the banner, the `.include`, the six
`Xoff` instance lines (re-pinned from `cp UP DN IBP ICP IBN ICN VOUT VDD VSS`
to `pll_cp DN IBN IBP ICN ICP UP VDD VOUT VSS`, node names unchanged so every
measurement expression is RECORD-009's byte for byte) and one `Vsubs` source
for the extracted leg's `.GLOBAL vsubs`.  The up/dn/both instances are not
taken: they exist for the trim table, not for idle tracking.  The requests are
RECORD-009's own `.r2.pinned` files with only `netlist` repointed and the
model paths pinned; **no limit, expression or corner is changed**.

Before emitting anything the generator refuses unless:
  * the two legs and the two RECORD-012 testbenches hash to the values
    `reports/pex.cp.json` records (the check #693 is automating), and
  * the two legs carry the same multiset of (model, W, L) over their 28
    devices, and the schematic leg's ten `XXBUF_*` devices are the DR-010
    Amendment 1 sizes of the sibling bench's frozen snapshot
    (cp_otabuf_r2.spice, sha256 d251fd5e...).

Submit with (host policy: no local ngspice grids; probe first, then the grid):

    klt sim --batch-set schematic/track_probe.request.json \
        extracted/track_probe.request.json --wait-for-capacity 600 ...
    klt sim --batch-set schematic/track_pvt.request.json schematic/track_supply.request.json \
        extracted/track_pvt.request.json extracted/track_supply.request.json \
        --wait-for-capacity 600 ...
"""
import argparse
import hashlib
import json
import pathlib
import re
import sys
from collections import Counter

HERE = pathlib.Path(__file__).resolve().parent
SLUG = HERE.parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "sim" / "sg13cmos5l-cp-icp-trim" / "testbench"))
sys.path.insert(0, str(ROOT / "sim" / "tools"))
from gen_otabuf_pvt_pinned import pin_request, verify_pinned_closure  # noqa: E402
from stage_pinned_pdk import resolve_pinned_pdk  # noqa: E402

PROG = "gen_track672.py"
ENVELOPE = SLUG / "reports" / "pex.cp.json"
LEGS = {"schematic": "dut/pll_cp.schematic.sp", "extracted": "reports/refresh683/pll_cp.pex.spice"}
TESTBENCHES = ["dut/tb_cp_up.sp", "dut/tb_cp_dn.sp"]
SRC_DECK = ROOT / "sim" / "sg13cmos5l-cp-icp-trim" / "testbench" / "tb_cp_otabuf_dc_r2.sp"
R2_SNAPSHOT = ROOT / "sim" / "sg13cmos5l-cp-icp-trim" / "netlist-snapshots" / "cp_otabuf_r2.spice"
R2_SHA256 = "d251fd5edff40c3d21028598bed6bd806fba299b80d60f2767db7e8a63836d39"
SRC_REQUESTS = ROOT / "sim" / "sg13cmos5l-cp-icp-trim" / "testbench"
#: request stem in this campaign -> RECORD-009 request it is copied from
REQUESTS = {"track_probe": "otabuf_probe.r2.pinned.request.json",
            "track_pvt": "otabuf_pvt.r2.pinned.request.json",
            "track_supply": "otabuf_supply.r2.pinned.request.json"}
DECK = "tb_cp_track_dc.sp"  # beside its requests, as RECORD-009 lays them out
CP_PINS = "UP DN IBP ICP IBN ICN VOUT VDD VSS".split()
PLLCP_PINS = "DN IBN IBP ICN ICP UP VDD VOUT VSS".split()
#: hierarchical vectors a measurement expression may read: v(x<inst>.node) and i(V<name>)
REF = re.compile(r"\b[vi]\((?:x(?P<inst>\w+)\.|(?P<src>V\w+))")
KEEP_MEAS = 15  # 6 limited idle max + 6 to-2.9 V diagnostic + 2 signed @10 uA + 1 Idd
#: the six off<code> blocks, as the RECORD-009 deck writes them
BLOCK = re.compile(r"(?ms)^\* --- off(?P<code>\w+): UP=0 DN=0 Iref=(?P<iref>\S+)\n"
                   r"(?P<pre>(?:Vmdd_\S+ \S+ \S+ dc 0\n)?)"
                   r"(?P<inst>Xoff\S+ [^\n]*\n)(?P<body>(?:I\w+ \S+ \S+ dc \S+\n){4}"
                   r"(?:B\w+ \S+ \S+ V=\S+\n){2}Vm_off\S+ \S+ \S+ dc 0\n)")
XOFF = re.compile(r"^Xoff(\S+) (.*?) cp$", re.M)


def sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sub_once(text, old, new, n=1, what=""):
    k = text.count(old)
    if k != n:
        raise SystemExit(f"{PROG}: expected {n} occurrence(s) of {old!r}{what}, found {k}")
    return text.replace(old, new)


def envelope_hash(key: str) -> str:
    """A sha256 `reports/pex.cp.json` records, with its `sha256:` prefix stripped."""
    env = json.loads(ENVELOPE.read_text())
    node = env
    for part in key.strip("/").split("/"):
        if isinstance(node, list):
            node = node[int(part)]
        else:
            node = node[part]
    if not isinstance(node, str) or not re.fullmatch(r"(sha256:)?[0-9a-f]{64}", node):
        raise SystemExit(f"{PROG}: {ENVELOPE.relative_to(ROOT)} has no sha256 at /{key}: {node!r}")
    return node.removeprefix("sha256:")


def metres(tok: str) -> str:
    """`w=96u` / `W=96U` / `l=0.5u` -> the value in metres as a canonical string."""
    v = tok.split("=", 1)[1]
    scale = {"u": 1e-6, "n": 1e-9, "p": 1e-12}
    if v[-1].lower() in scale:
        return f"{float(v[:-1]) * scale[v[-1].lower()]:.6e}"
    return f"{float(v):.6e}"


def devices(text: str) -> list[tuple[str, str, str]]:
    """(model, W, L) per device card, W/L normalised to metres as a canonical string.
    Both legs write D G S B then the model; the schematic leg `w= l=`, the
    extracted leg `W= L=` (the key is folded to upper case)."""
    out = []
    for line in text.splitlines():
        if not line.startswith("X"):
            continue
        card = line.split()
        kv = {}
        for tok in card[6:]:
            k, sep, v = tok.partition("=")
            if sep:
                kv[k.upper()] = v
        out.append((card[5].lower(), metres(f"w={kv['W']}"), metres(f"l={kv['L']}")))
    return out


def leg_equivalence() -> dict:
    """The two legs' 28-device sizing must agree; the schematic leg's buffer must be
    the Amendment 1 snapshot's."""
    sch_text, pex_text = (SLUG / LEGS["schematic"]).read_text(), (SLUG / LEGS["extracted"]).read_text()
    sch, pex = devices(sch_text), devices(pex_text)
    sch_c, pex_c = Counter(sch), Counter(pex)
    r2_text = R2_SNAPSHOT.read_text()
    if sha256(R2_SNAPSHOT) != R2_SHA256:
        raise SystemExit(f"{PROG}: {R2_SNAPSHOT.name} hashes to {sha256(R2_SNAPSHOT)}, expected {R2_SHA256}")
    body = re.search(r"(?ms)^\.subckt cp_dumpbuf .*?^\.ends\n", r2_text).group(0)
    wdl = lambda l: (l.split()[5].lower(), *map(metres, l.split()[6:8]))  # noqa: E731
    r2_buf = Counter(wdl(l) for l in body.splitlines() if l.startswith("X"))
    sch_buf = Counter(wdl(l) for l in sch_text.splitlines() if l.startswith("XXBUF_"))
    only_sch, only_pex = sch_c - pex_c, pex_c - sch_c
    ok = (len(sch) == len(pex) == 28 and not only_sch and not only_pex
          and sum(sch_buf.values()) == 10 and sch_buf == r2_buf)
    return {
        "legs": {leg: {"path": rel, "sha256": sha256(SLUG / rel)} for leg, rel in LEGS.items()},
        "device_count": {"schematic": len(sch), "extracted": len(pex)},
        "sizing_multiset_equal": not only_sch and not only_pex,
        "only_in_schematic": sorted(" ".join(d) for d in only_sch.elements()),
        "only_in_extracted": sorted(" ".join(d) for d in only_pex.elements()),
        "dumpbuf_devices_schematic_leg": sorted(" ".join(d) for d in sch_buf.elements()),
        "dumpbuf_devices_equal_amendment1_snapshot": sch_buf == r2_buf,
        "amendment1_snapshot": {"path": str(R2_SNAPSHOT.relative_to(ROOT)), "sha256": R2_SHA256},
        "ok": ok,
    }


def derive_deck(src: str, leg: str, include: str) -> str:
    """RECORD-009's DC deck reduced to its six idle blocks, re-pinned onto `pll_cp`."""
    blocks = list(BLOCK.finditer(src))
    if len(blocks) != 6 or [b["code"] for b in blocks] != ["2p5", "5", "10", "20", "40", "80"]:
        raise SystemExit(f"{PROG}: {SRC_DECK.name} has {len(blocks)} off blocks, expected the six trim codes")
    kept = []
    for b in blocks:
        code = b["code"]
        # re-pin: cp(UP DN IBP ICP IBN ICN VOUT VDD VSS) -> pll_cp(DN IBN IBP ICN ICP UP VDD VOUT VSS)
        m = XOFF.match(b["inst"])
        if not m or m.group(1) != code:
            raise SystemExit(f"{PROG}: off{code} instance line is {b['inst']!r}")
        nodes = m.group(2).split()
        if len(nodes) != len(CP_PINS) or nodes[-1] != "0":
            raise SystemExit(f"{PROG}: off{code} instance has {len(nodes)} tokens, expected {len(CP_PINS)}")
        pins = dict(zip(CP_PINS, nodes))
        new_inst = "Xoff{} {} pll_cp\n".format(
            code, " ".join(pins[p] for p in PLLCP_PINS))
        kept.append(f"* --- off{code}: UP=0 DN=0 Iref={b['iref']}\n{b['pre']}{new_inst}{b['body']}")
    header = (
        "* sg13g2-pll :: sim/sg13cmos5l-klt-pex-signoff/track672 (issue #672, RECORD-013)\n"
        f"* DERIVED by gen_track672.py from RECORD-009's tb_cp_otabuf_dc_r2.sp -- do not\n"
        f"* edit by hand.  LEG: {leg} ({LEGS[leg]}).  The six IDLE (off<code>) instances of\n"
        "* RECORD-009's DC deck, re-pinned onto `pll_cp` (the flattened Amendment 1 leg and\n"
        "* the matched extraction share its 9-pin contract; VDUMP stays an internal node,\n"
        "* read hierarchically).  Every reference current, switch source, ammeter and\n"
        "* measurement expression is RECORD-009's byte for byte; the up/dn/both instances\n"
        "* (the trim table) are not taken.  Vsubs ties the extracted leg's .GLOBAL vsubs\n"
        "* (a no-op node on the schematic leg).\n"
        f".include {include}\n\n"
        "Vdd VDD 0 dc 3.3\nVs vs 0 dc 1.65\nVsubs vsubs 0 dc 0\n\n")
    return header + "".join(kept)


def deck_elements(deck: str) -> set[str]:
    """Every element and instance name the derived deck defines (lower case: ngspice
    names are case-insensitive)."""
    return {ln.split()[0].lower() for ln in deck.splitlines()
            if ln and not ln.startswith(("*", "."))}


def trim_request(req: dict, deck: str, src_name: str) -> tuple[dict, list[str]]:
    """Drop the measurements the derived deck cannot resolve, because the trim
    table's up/dn/both instances were not taken.  Every kept measurement --
    expression, unit, limit -- is RECORD-009's verbatim, in its order."""
    names = deck_elements(deck)
    kept, dropped = [], []
    for m in req["measurements"]:
        refs = {("x" + mm["inst"] if mm["inst"] else mm["src"]).lower() for mm in REF.finditer(m["expr"])}
        (kept if refs <= names else dropped).append(m)
    limited = sum(1 for m in kept if m.get("limits"))
    if len(kept) != KEEP_MEAS or limited != 6:
        raise SystemExit(f"{PROG}: {src_name}: kept {len(kept)} measurements ({limited} limited) "
                         f"for a deck with {sorted(names)}; expected {KEEP_MEAS} and 6")
    out = dict(req)
    out["measurements"] = kept
    return out, [m["name"] for m in dropped]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pinned-pdk", default=None,
                    help="the ihp-sg13g2 tree holding sim/README.md's pinned model "
                         "bytes (env: PINNED_PDK). Required; verified by content.")
    a = ap.parse_args()
    pdk = resolve_pinned_pdk(a.pinned_pdk, prog=PROG)
    rows = verify_pinned_closure(pdk, PROG)
    ng = pdk / "libs.tech" / "ngspice"

    # 1. the committed inputs hash to what RECORD-012's envelope records
    recorded = {
        "reference_netlist_sha256": sha256(SLUG / LEGS["schematic"]),
        "extraction/netlist_sha256": sha256(SLUG / LEGS["extracted"]),
        "testbenches/0/netlist_sha256": sha256(SLUG / TESTBENCHES[0]),
        "testbenches/1/netlist_sha256": sha256(SLUG / TESTBENCHES[1]),
    }
    for key, got in recorded.items():
        want = envelope_hash(key)
        if got != want:
            raise SystemExit(f"{PROG}: pex.cp.json /{key} is {want}, the tree holds {got}")

    # 2. the two legs describe the same Amendment 1 device set
    equiv = leg_equivalence()
    if not equiv["ok"]:
        raise SystemExit(f"{PROG}: the legs do not describe the same sizing: {json.dumps(equiv, indent=1)}")
    (HERE / "leg-equivalence.json").write_text(json.dumps(equiv, indent=1) + "\n")
    print(f"legs: {equiv['device_count']} devices each, same (model, W, L) multiset; "
          f"schematic-leg buffer == Amendment 1 snapshot")

    # 3. decks and requests, per leg
    src = SRC_DECK.read_text()
    derivation = {}
    for leg, rel in LEGS.items():
        out = HERE / leg
        deck = derive_deck(src, leg, f"../../{rel}")
        (out / DECK).write_text(deck)
        print(f"wrote {leg}/{DECK}")
        for stem, src_name in REQUESTS.items():
            req = pin_request(json.loads((SRC_REQUESTS / src_name).read_text()), ng, src_name)
            req["netlist"] = DECK
            req, dropped = trim_request(req, deck, src_name)
            (out / f"{stem}.request.json").write_text(json.dumps(req, indent=2) + "\n")
            print(f"wrote {leg}/{stem}.request.json ({len(req['measurements'])} measurements)")
            derivation[f"{leg}/{stem}"] = {
                "source": f"sim/sg13cmos5l-cp-icp-trim/testbench/{src_name}",
                "kept": [m["name"] for m in req["measurements"]],
                "dropped_trim_table": dropped,
                "limited_kept": [m["name"] for m in req["measurements"] if m.get("limits")],
            }
    (HERE / "request-derivation.json").write_text(json.dumps(derivation, indent=1) + "\n")

    with open(HERE / "pinned-closure.csv", "w", newline="") as fh:
        fh.write("staged_name,source_path,sha256\n")
        for name, src_path, h in rows:
            fh.write(f"{name},{src_path},{h}\n")
    print(f"pinned closure: {len(rows)} files verified against the committed manifests")


if __name__ == "__main__":
    main()
