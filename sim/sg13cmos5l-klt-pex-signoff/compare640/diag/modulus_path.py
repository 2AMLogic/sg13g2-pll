#!/usr/bin/env python3
"""Time XD0's swallow path against the CKIN edge that samples it (issue #519).

    python3 -I modulus_path.py render --compare640 <root> --out <dir> --tag r9
    python3 -I modulus_path.py analyze <waves.txt>

`render` writes `<dir>/waves-extracted-125c-n127-modulus-<tag>.sp`: the
extracted leg's committed N=127 `mos_tt`/125 C/640 MHz deck with its
transient run to 620 ns, twenty XD0 modulus-path nodes saved from 396 ns at
20 ps spacing (one complete settled FB period between the crossings at
415.50 and 615.50 ns) and dumped with `linearize` + `wrdata`
(`make_probes.wave_deck`); `replay_probes.py --root` stages the pinned models
and runs it. The 64 ns probe cannot see the swallow: MODIN of XD0 is XD1's
MODOUT, which asserts only once the modulus chain has settled.

`analyze` reads the dump and times, against the CKIN edge that swallows (the
first rising edge after MODIN rises with Q low and MODOUT high) and the next
measured CKIN edge, the 10/50/90 % crossings of the MODOUT flop's slave
node, MODOUT, the swallow term's NAND3 and inverter, and the toggle flop's D;
then the launch path (Q -> NAND2 -> inverter -> the MODOUT flop's master node)
on the ordinary toggle before it. Stdlib only.
"""
import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_probes import wave_deck  # noqa: E402

WINDOW_S = (3.96e-7, 6.20e-7)
NODES = ["ck", "fb", "xdiv.ck1", "xdiv.ck2", "xdiv.mod0", "xdiv.mod1", "xdiv.net1",
         "xdiv.XD0_dmodout", "xdiv.XD0_nm", "xdiv.XD0_t1", "xdiv.XD0_nt", "xdiv.XD0_dq",
         "xdiv.XD0_XDFFM_CLKB", "xdiv.XD0_XDFFM_CKBB", "xdiv.XD0_XDFFM_M", "xdiv.XD0_XDFFM_S",
         "xdiv.XD0_XDFFQ_CLKB", "xdiv.XD0_XDFFQ_M", "xdiv.XD0_XDFFQ_S", "xdiv.XD0_XDFFQ_SB"]
SHORT = [n.removeprefix("xdiv.").removeprefix("XD0_") for n in NODES]


def render(root, out, tag):
    decks = root / "extracted" / "decks"
    text = (decks / "n127_mos_tt_125c_3v3_f0640.sp").read_text()
    name = f"waves-extracted-125c-n127-modulus-{tag}"
    deck = wave_deck(text, "extracted", decks, decks / "divider_chain.spice", out / f"{name}.txt")
    vectors = " ".join(f"v({n})" for n in NODES)
    deck = re.sub(r"(?m)^\.save .*$", ".save " + vectors, deck)
    deck = re.sub(r"(?m)^tran 2e-11 64n 0 2e-11$",
                  f"tran 2e-11 {WINDOW_S[1]:.3e} {WINDOW_S[0]:.3e} 2e-11", deck)
    deck = re.sub(r"(?m)^linearize .*$", "linearize " + vectors, deck)
    deck = re.sub(r"(?m)^wrdata '\S+' .*$", f"wrdata '{out / f'{name}.txt'}' {vectors}", deck)
    counts = [len(re.findall(rf"(?m)^{k} ", deck)) for k in ("tran 2e-11", "linearize", "wrdata")]
    if counts != [1, 1, 1] or "64n" in deck:
        raise SystemExit(f"the deck's wave block is not the shape this renderer rewrites: {counts}")
    (out / f"{name}.sp").write_text(deck)
    print("wrote", out / f"{name}.sp")


def columns(path):
    times, cols = [], [[] for _ in NODES]
    for line in Path(path).read_text().splitlines():
        parts = line.split()
        if len(parts) != 2 * len(NODES):
            continue
        times.append(float(parts[0]))
        for i in range(len(NODES)):
            cols[i].append(float(parts[2 * i + 1]))
    return times, {n: c for n, c in zip(SHORT, cols)}


def analyze(path):
    times, col = columns(path)
    period = 1.5625e-9

    def at(t):
        return min(range(len(times)), key=lambda i: abs(times[i] - t))

    def cross(node, t0, t1, level, rising):
        c = col[node]
        for k in range(at(t0), at(t1)):
            a, b = c[k], c[k + 1]
            if (a < level <= b) if rising else (a > level >= b):
                return times[k] + (level - a) / (b - a) * (times[k + 1] - times[k])
        return None

    def edges(node, t0, t1):
        c = col[node]
        return [cross(node, times[k], times[k + 1], 1.65, True)
                for k in range(at(t0), at(t1)) if c[k] < 1.65 <= c[k + 1]]

    t_mod0 = next(t for t, v in zip(times, col["mod0"]) if v > 1.65)
    swallow = next(
        (
            t
            for t in edges("ck", t_mod0, t_mod0 + 4 * period)
            if col["ck1"][at(t - 0.03e-9)] < 1.0 and col["net1"][at(t - 0.03e-9)] > 2.5
        ),
        None,
    )
    if swallow is None:
        # The one-shot never opens: every CKIN edge after MODIN rises finds
        # MODOUT low, so no swallow can be decided (RECORD-010 section 7).
        # The count is then decided by the launch into the MODOUT flop, so
        # time that: the edge that raises Q, dmodout's rise after it and the
        # edge that samples dmodout.
        opens = cross("net1", times[0], times[-1], 1.65, True) is not None
        print(
            f"MODIN of XD0 (mod0) rises at {t_mod0 * 1e9:.3f} ns; no CKIN edge in the four periods "
            "after it finds Q low with MODOUT high: the one-shot never opens "
            f"(net1 {'rises' if opens else 'does not rise'} in the window)"
        )
        print(
            f"{'launch after the edge that raises Q':38} {'Q rise':>8} {'dmodout':>9} "
            f"{'sample edge':>12} {'margin':>8}"
        )
        for q_rise in edges("ck1", t_mod0 - 4 * period, t_mod0 + 4 * period)[:4]:
            launched = max(e for e in edges("ck", q_rise - 1.2 * period, q_rise) if e < q_rise)
            d_rise = cross("dmodout", q_rise, q_rise + period, 1.65, True)
            sample = next(e for e in edges("ck", launched + 0.5 * period, launched + 2.5 * period))
            if d_rise is None:
                print(f"{'':38} {(q_rise - launched) * 1e12:8.0f} {'none':>9}")
                continue
            master = col["XDFFM_M"]
            span = range(at(sample), at(sample + 0.8e-9))
            after = [times[k] for k in span if master[k] < 1.65 <= master[k + 1]]
            back = [times[k] for k in span if master[k] > 1.65 >= master[k + 1]]
            fate = "master rises " + (
                f"+{(after[0] - sample) * 1e12:.0f} ps" if after else "never"
            ) + (f", falls back +{(back[0] - sample) * 1e12:.0f} ps" if back else " and holds")
            print(
                f"{'':38} {(q_rise - launched) * 1e12:8.0f} {(d_rise - launched) * 1e12:9.0f} "
                f"{(sample - launched) * 1e12:12.0f} {(sample - d_rise) * 1e12:8.0f}   {fate}"
            )
        return 0
    nxt, following = edges("ck", swallow + 0.5 * period, swallow + 2.5 * period)
    rise = cross("ck1", swallow, swallow + 4 * period, 1.65, True)
    print(f"MODIN of XD0 (mod0) rises at {t_mod0 * 1e9:.3f} ns; the swallowing CKIN edge follows at "
          f"+{(swallow - t_mod0) * 1e12:.0f} ps; the next edge at +{(nxt - swallow) * 1e12:.0f} ps; "
          f"the following edge at +{(following - swallow) * 1e12:.0f} ps")
    print(f"{'swallow path after the edge':22} {'10 %':>7} {'50 %':>7} {'90 %':>7}   (ps)")
    for node, rising in (("XDFFM_S", False), ("net1", False), ("nt", True), ("t1", False), ("dq", True)):
        t10 = cross(node, swallow - 0.1e-9, nxt + 0.8e-9, 0.33 if rising else 2.97, rising)
        t50 = cross(node, swallow - 0.1e-9, nxt + 0.8e-9, 1.65, rising)
        t90 = cross(node, swallow - 0.1e-9, nxt + 0.8e-9, 2.97 if rising else 0.33, rising)
        shown = lambda t: f"{(t - swallow) * 1e12:7.0f}" if t else "      -"  # noqa: E731
        print(f"{node:22} {shown(t10)} {shown(t50)} {shown(t90)}")
    if rise is None:
        print("Q (ck1) does not rise in the four periods after the swallowing edge")
    else:
        if rise < nxt:
            cycle = "before the next CKIN edge"
        elif rise < following:
            cycle = "within the next CKIN cycle"
        else:
            cycle = "at or after the following CKIN edge"
        print(f"Q (ck1) first rises at +{(rise - swallow) * 1e12:.0f} ps, {cycle}")
    ordinary = swallow - 3 * period
    print(f"\nlaunch path after the ordinary toggle {3} periods earlier (Q falls):")
    for node, rising in (("XDFFQ_S", False), ("ck1", False), ("nm", True), ("dmodout", False), ("XDFFM_M", False)):
        t50 = cross(node, ordinary - 0.1e-9, ordinary + 1.5e-9, 1.65, rising)
        print(f"{node:22} {'rise' if rising else 'fall'} 50 % at "
              f"{(t50 - ordinary) * 1e12:6.0f} ps after that edge" if t50 else f"{node:22} no crossing")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("--compare640", type=Path, required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--tag", required=True)
    a = sub.add_parser("analyze")
    a.add_argument("waves", type=Path)
    args = ap.parse_args(argv)
    if args.cmd == "render":
        args.out.mkdir(parents=True, exist_ok=True)
        render(args.compare640.resolve(), args.out.resolve(), args.tag)
        return 0
    return analyze(args.waves)


if __name__ == "__main__":
    sys.exit(main())
