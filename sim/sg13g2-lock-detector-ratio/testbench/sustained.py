#!/usr/bin/env python3
"""Reduce ladder-build --trace trajectories and replay their DR-015 trip grades."""

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_tbr as bench  # noqa: E402


# Each checkpoint includes every driven cycle since the previous checkpoint.
# Four cycles are needed for RECORD-003's two VWIN averages.
CHECKPOINT_S = 4e-6
COLUMNS = [
    "unit_id", "deck_sha256", "trace_sha256", "corner_tag", "fref_hz", "sign", "start", "tau_frac",
    "tstop_s", "run_status", "first_cycle", "end_cycle", "bad_drive_cycles",
    "err_duty_min", "err_duty_max", "signed_duty_min", "signed_duty_max",
    "signed_pulses_min", "signed_pulses_max", "signed_level_min",
    "vwin_prev_avg_v", "vwin_final_avg_v", "vwin_min_v", "vwin_max_v",
    "lock_min_v", "lock_max_v", "lock_final_min_v", "lock_final_max_v",
    "lock_last4_min_v", "lock_last4_max_v",
]
DATA = COLUMNS[COLUMNS.index("first_cycle"):]
IDENTITY = COLUMNS[:COLUMNS.index("first_cycle")]


def sha(path):
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def periods(stream, copies, freq, expected_stop=None):
    """Native solver samples split at exact clock boundaries, with linear interpolation."""
    header = ["time"]
    for c in copies:
        header.extend([f"v(x{c}.err)", f"{c}_drive", f"v(x{c}.vwin)", f"v(lk_{c})"])
    if stream.readline().split() != header:
        raise ValueError("unexpected trace vectors")
    points = []
    end = 1
    for line in stream:
        row = list(map(float, line.split()))
        if len(row) != len(header) or not all(map(math.isfinite, row)):
            raise ValueError("invalid solver sample")
        phase = row[0] * freq
        # wrdata's decimal representation may put a clock edge just short of the integer.
        row[0] = round(phase) if abs(phase - round(phase)) < 1e-10 else phase
        if not points:
            if row[0] != 0:
                raise ValueError("trace does not start at zero")
        else:
            last = points[-1]
            dt = row[0] - last[0]
            if dt < 0 or dt > 0.05:
                raise ValueError("non-monotone trace or time step exceeds the deck limit")
            if row[0] >= end:
                if row[0] == end:
                    edge = row
                else:
                    weight = (end - last[0]) / dt
                    edge = [end, *(a + weight * (b - a) for a, b in zip(last[1:], row[1:]))]
                points.append(edge)
                if end > 1:  # the first REF/FB edge occurs at T, after the initial idle period
                    yield end - 1, points
                end += 1
                points = [edge]
                if row[0] == edge[0]:
                    continue
        points.append(row)
    if expected_stop is not None and (not points or points[-1][0] != expected_stop):
        raise ValueError("successful trace does not end at the requested clock boundary")


def cycle_stats(points, offset, supply, frac):
    """Time-weighted ERR/VDD, signed (lead-lag)/VDD and VWIN, plus rail extrema."""
    area = [0., 0., 0.]
    pulses = 0
    for left, right in zip(points, points[1:]):
        half_dt = (right[0] - left[0]) / 2
        for j in range(3):
            i = offset + j
            area[j] += half_dt * (left[i] + right[i])
        pulses += left[offset + 1] < 0.5 <= right[offset + 1]
    err, signed, vwin = area
    err /= supply
    signed_min = min(p[offset + 1] for p in points)
    ok = pulses == 1 and signed_min > -0.5 and bench.drive_ok(err, frac) and bench.drive_ok(signed, frac)
    return (err, signed, vwin, min(p[offset + 2] for p in points),
            max(p[offset + 2] for p in points), min(p[offset + 3] for p in points),
            max(p[offset + 3] for p in points), pulses, signed_min, ok)


def checkpoint(first, cycles):
    err, signed, vwin, wmin, wmax, lmin, lmax, pulses, signed_min, ok = zip(*cycles)
    prev = sum(vwin[-4:-2]) / 2 if len(cycles) >= 4 else "NA"
    final = sum(vwin[-2:]) / 2 if len(cycles) >= 4 else "NA"
    values = [first, first + len(cycles), ok.count(False), min(err), max(err),
              min(signed), max(signed), min(pulses), max(pulses), min(signed_min),
              prev, final, min(wmin), max(wmax), min(lmin), max(lmax),
              min(lmin[-2:]), max(lmax[-2:]), min(lmin[-4:]), max(lmax[-4:])]
    return [repr(v) if isinstance(v, float) else v for v in values]


def read_trace(path, copies, meta, completed=False):
    freq, frac, supply = meta["fref"], meta["frac"], meta["corner"][4]
    stride = max(4, round(freq * CHECKPOINT_S))
    blocks = [[] for _ in copies]
    pending = [[] for _ in copies]
    first = 1
    with path.open() as stream:
        stop = round(meta["tstop"] * freq) if completed else None
        for cycle, points in periods(stream, copies, freq, stop):
            for i in range(len(copies)):
                pending[i].append(cycle_stats(points, 1 + 4 * i, supply, frac))
            # Leave at least four cycles in the final block of a complete run.
            end = cycle + 1
            remaining = round(meta["tstop"] * freq) - end
            if len(pending[0]) == stride and remaining >= 4:
                for i in range(len(copies)):
                    blocks[i].append(checkpoint(first, pending[i]))
                first, pending = end, [[] for _ in copies]
    for i in range(len(copies)):
        if pending[i]:
            blocks[i].append(checkpoint(first, pending[i]))
    return blocks


def collect(work, models):
    work = Path(work)
    meta = json.loads((work / "meta.json").read_text())
    if json.loads((work / "dut.json").read_text())["sha256"] != sha(bench.SNAPSHOT):
        raise ValueError("trace was built for a different detector")
    snapshot, pfd = bench.SNAPSHOT.read_text(), bench.pfd_cells()
    for uid, m in sorted(meta.items()):
        if m["stim"] != "pfd":
            raise ValueError("expected PFD-driven traces")
        unit = work / "out" / uid
        tag = bench.d.tag_of(m["corner"])
        freq, frac, start = m["fref"], m["frac"], m["start"]
        polarity = m.get("sign", "both")
        copies = bench.point_copies(start, polarity)
        signs = ["pos" if c[0] == "p" else "neg" for c in copies]
        if uid != bench.ladder_id(tag, freq, start, frac, polarity):
            raise ValueError(f"{uid}: metadata identifying the operating point changed")
        deck = work / "pinned-request" / (uid + ".sp")
        deck_text = deck.read_text()
        stamp = bench.request_stamp(work, uid)
        if f"echo {stamp}\n" not in deck_text or snapshot not in deck_text or pfd not in deck_text:
            raise ValueError(f"{uid}: staged deck differs from the current DUT or PFD")
        digest = sha(deck)
        settings = [bench.STARTS[start][0], "%.5f" % frac, repr(m["tstop"])]
        if not (unit / "unit.json").exists():
            for sign in signs:
                yield [uid, digest, "NA", tag, "%g" % freq, sign, *settings, "missing receipt",
                       1, 1, *(["NA"] * (len(DATA) - 2))]
            continue
        receipt = json.loads((unit / "unit.json").read_text())
        result, key = receipt["result"], receipt["key"]
        if (result["id"] != uid or key["engine"] != "ngspice" or key["outputs"] != ["trace.tsv"]
                or key["inputs"] or result["host_resolved"] or key["includes"] != models
                or result["deck_sha256"] != digest or key["deck_sha256"] != digest):
            raise ValueError(f"{uid}: deck or model receipt mismatch")
        status = result["status"]
        stdout = bench.d.stdout_of(work / "out", uid) or ""
        stderr = "".join(p.read_text(errors="replace") for p in unit.glob("stderr.*"))
        trace = unit / "trace.tsv"
        # A timeout before ngspice starts can leave an empty log and no trace.
        # All waveform and successful results require the original deck stamp.
        if (trace.exists() or status == "pass" or bench.TOKEN in stdout) and stamp not in stdout.split():
            raise ValueError(f"{uid}: output was not produced by the request deck")
        if status == "pass" and (result["exit_code"] != 0 or result["timed_out"]):
            raise ValueError(f"{uid}: inconsistent successful engine receipt")
        log = (stdout + stderr).lower()
        if "simulation(s) aborted" in log or "timestep too small" in log:
            status = "aborted"
        blocks = [[] for _ in copies]
        trace_digest = receipt["output_sha256"].get("trace.tsv", "NA")
        if trace.exists():
            if sha(trace) != trace_digest:
                raise ValueError(f"{uid}: trace digest mismatch")
            blocks = read_trace(trace, copies, m, completed=status == "pass")
        # Keep interrupted traces for diagnosis, never as settled endpoints.
        for sign, rows in zip(signs, blocks):
            if status == "pass" and (not rows or rows[-1][1] != round(m["tstop"] * m["fref"])):
                raise ValueError(f"{uid}: successful unit lacks the end of the trajectory")
            for row in rows or [[1, 1] + ["NA"] * (len(DATA) - 2)]:
                yield [uid, digest, trace_digest, tag, "%g" % freq, sign, *settings, status, *row]


POINT = IDENTITY + ["cycles_observed", "bad_drive_cycles", "state", "settled", "evidence",
                    "bounded_final", "contradicted_calls", "max_effective_tau_us", "confirmed_for_us", "excess_travel_v"]


def decay_times(states, stops, mean, freq):
    # Three equally spaced averages on a single clean rail give an effective
    # decay time. A resolved, same-direction change that grows or stays
    # constant supplies no finite decay bound for this part of the trajectory.
    taus = {}
    for i in range(2, len(mean)):
        dt = stops[i] - stops[i - 1]
        old, new = mean[i - 1] - mean[i - 2], mean[i] - mean[i - 1]
        if (states[i] != "TOG" and states[i - 2:i] == [states[i]] * 2
                and stops[i - 1] - stops[i - 2] == dt and old * new > 0
                and min(abs(old), abs(new)) > bench.DRIFT_RES):
            taus[i] = -dt / freq / math.log(new / old) if abs(new) < abs(old) else math.inf
    return taus


def travel_excess(states, mean, away, freq):
    """Measured approach minus the 40 us projection, on each uninterrupted rail."""
    excess = {}
    for i, state in enumerate(states[:-1]):
        if state == "TOG" or states[i + 1] != state or away[i] > bench.DRIFT_RES:
            continue
        direction = -1 if state == "IN" else 1
        largest = 0.
        for j in range(i + 1, len(states)):
            if states[j] != state:
                break
            largest = max(largest, direction * (mean[j] - mean[i]))
        projected = max(abs(away[i]), bench.DRIFT_RES) * bench.TAU_MAX * freq / 2
        excess[i] = largest - projected
    return excess


def point(blocks, vsup, thresholds, imax):
    """Test an early settling call against its continuation under the same measured drive."""
    first, last = blocks[0], blocks[-1]
    freq, frac = float(first["fref_hz"]), float(first["tau_frac"])
    identity = [first[col] for col in IDENTITY]
    expected = round(float(first["tstop_s"]) * freq)
    end = 1
    bad = 0
    states, away, mean, stops = [], [], [], []
    window_states, drift_states, bounded = [], [], []
    for row in blocks:
        if ([row[col] for col in IDENTITY] != identity or int(row["first_cycle"]) != end
                or int(row["end_cycle"]) < end or int(row["end_cycle"]) > expected):
            raise ValueError("inconsistent or discontinuous checkpoints for " + first["unit_id"])
        count = int(row["end_cycle"]) - end
        end += count
        if count:
            nbad = int(row["bad_drive_cycles"])
            ranges_ok = all(bench.drive_ok(float(row[k]), frac) for k in
                            ("err_duty_min", "err_duty_max", "signed_duty_min", "signed_duty_max"))
            pulses_ok = (row["signed_pulses_min"] == row["signed_pulses_max"] == "1"
                         and float(row["signed_level_min"]) > -0.5)
            if not (0 <= nbad <= count) or (nbad == 0) != (ranges_ok and pulses_ok):
                raise ValueError("inconsistent PFD verification counts for " + first["unit_id"])
            bad += nbad
        if row["vwin_final_avg_v"] == "NA":
            continue
        v1, v2, low, high = (float(row[k]) for k in ("vwin_prev_avg_v", "vwin_final_avg_v",
                                                     "lock_min_v", "lock_max_v"))
        g = dict(x_vwin1=v1, x_vwin2=v2, x_lock_min=low, x_lock_max=high)
        state = bench.d.signl_copy_state(g, "x", vsup)
        g.update(x_lock_min=float(row["lock_final_min_v"]), x_lock_max=float(row["lock_final_max_v"]))
        window_state, settled = bench.copy_state(g, "x", vsup, thresholds, frac, freq, i_max=imax)
        window_states.append(window_state)
        # Both two-period VWIN averages must lie on this rail for a drift
        # observation to support a call immediately after a transition.
        g.update(x_lock_min=float(row["lock_last4_min_v"]), x_lock_max=float(row["lock_last4_max_v"]))
        drift_states.append(bench.d.signl_copy_state(g, "x", vsup))
        states.append(state)
        away.append((v2 - v1) if window_state == "IN" else (v1 - v2))
        bounded.append(settled)
        mean.append(v2)
        stops.append(end)
    state = states[-1] if states else "NA"
    taus = decay_times(states, stops, mean, freq)
    excess = travel_excess(states, mean, away, freq)
    # RECORD-003 makes its prediction on the last two cycles, even when the
    # wider checkpoint includes a transition. Compare like windows for reversals.
    contradicted = sum(call and any(s not in (st, "TOG") for s in window_states[k+1:])
                       for k, (st, call) in enumerate(zip(window_states, bounded)))
    legacy = bounded[-1] if bounded and first["run_status"] == "pass" else "NA"
    settled = 0
    confirmed_for = "NA"
    if first["run_status"] != "pass":
        why = first["run_status"]
    elif end != expected or last["vwin_final_avg_v"] == "NA":
        raise ValueError("incomplete successful trace: " + first["unit_id"])
    elif bad:
        why = "wrong PFD drive"
    elif state == "TOG":
        why = "ambiguous late transition"
    elif contradicted:
        why = "earlier settled call contradicted"
    elif not bounded[-1]:
        why = "final VWIN margin insufficient"
    else:
        why = "settling call lacks confirming continuation"
        # A mixed earlier block is a possible crossing. Only the uninterrupted
        # final rail can confirm a prediction, including when checking rule (a).
        start = 1 + max((i for i, st in enumerate(states) if st != state), default=-1)
        tail_taus = [tau for j, tau in taus.items() if j >= start + 2]
        tail_overshoot = any(v > 0 for j, v in excess.items() if j >= start)
        if tail_overshoot:
            why = "40 us travel projection exceeded"
        elif tail_taus and max(tail_taus) > bench.TAU_MAX:
            why = "40 us decay bound unsupported on final rail"
        elif not tail_taus and stops[-1] - stops[start] >= round(bench.TAU_MAX * freq):
            why = "no resolved decay on final rail"
        direction = 1 if state == "IN" else -1
        mean_steps = [direction * (b - a) for a, b in zip(mean, mean[1:])]
        # A transition early in the preceding block can leave its final
        # four cycles entirely on the new rail. Every subsequent full
        # block must hold that same rail to confirm the measured drift.
        drift_start = start - 1 if start and drift_states[start - 1] == state else start
        for i in range(drift_start, len(states) - 1):
            if (away[i] > bench.DRIFT_RES and min(away[i:]) >= -bench.DRIFT_RES
                    and min(mean_steps[i:]) >= -bench.DRIFT_RES):
                why, settled = "moving away, sustained rail", 1
                break
            if i not in excess or not bounded[i] or stops[-1] - stops[i] < round(bench.TAU_MAX * freq):
                continue
            # Require resolved decay on this rail of this copy. A slower measured
            # decay invalidates the 40 us assumption anywhere on this rail.
            if not tail_taus or max(tail_taus) > bench.TAU_MAX or tail_overshoot:
                continue
            why, settled = "bounded call confirmed over 40 us", 1
            break
        if settled:
            confirmed_for = "%.6g" % ((stops[-1] - stops[i]) / freq * 1e6)
    max_tau = "%.5g" % (max(taus.values()) * 1e6) if taus else "NA"
    if max_tau == "inf":
        max_tau = "nondecaying"
    excess_v = "%.6g" % max(0., max(excess.values())) if excess else "NA"
    return identity + [end - 1, bad if end > 1 else "NA", state, settled, why, legacy, contradicted,
                       max_tau, confirmed_for, excess_v]


def replay(path, points_path, trips_path):
    if len({p.resolve() for p in (path, points_path, trips_path)}) != 3:
        raise ValueError("checkpoint, observation and grid paths must be distinct")
    grid = {bench.d.tag_of(c): c for c in bench.corners()}
    thresholds, imax = bench.load_thresholds(), bench.load_imax()
    groups = defaultdict(dict)
    with path.open() as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames != COLUMNS:
            raise ValueError("unexpected sustained trace columns")
        for row in reader:
            group = groups[row["deck_sha256"], row["trace_sha256"], row["run_status"], row["sign"]]
            if group.setdefault(int(row["first_cycle"]), row) != row:
                raise ValueError("conflicting checkpoints for " + row["unit_id"])
    raw, points = [], []
    settling_notes = defaultdict(dict)
    for group in groups.values():
        blocks = [group[k] for k in sorted(group)]
        last = blocks[-1]
        tag = last["corner_tag"]
        freq, frac = float(last["fref_hz"]), float(last["tau_frac"])
        cor = grid[tag]
        obs = point(blocks, cor[4], thresholds[tag], imax[tag])
        points.append(obs)
        p = dict(zip(POINT, obs))
        status = p["run_status"]
        if status == "pass":
            status = "wrong PFD drive" if p["bad_drive_cycles"] else "ok"
        if status == "ok" and not p["settled"]:
            label = f"{p['start']} {frac:.5f}"
            notes = settling_notes[freq, tag, p["sign"]]
            stop = float(p["tstop_s"])
            if label not in notes or stop >= notes[label][0]:
                notes[label] = stop, f"{label}: {p['evidence']}"
        raw.append([p["deck_sha256"], tag, *cor, freq, frac / freq * 1e9, frac, p["sign"], p["start"],
                    last["vwin_prev_avg_v"], last["vwin_final_avg_v"], last["lock_min_v"], last["lock_max_v"],
                    p["state"], p["settled"], p["tstop_s"], status, "pfd"])
    delay = bench.load_delay(bench.HERE.parent / "corners/delay_candidate_135.csv", sha(bench.SNAPSHOT))
    trips = bench.grade_trips(raw, delay, bench.FREFS, digits=5, repeated_tog_is_chatter=False)
    # Keep the earlier observation history visible, without inserting an
    # unchecked endpoint into a measured bracket or borrowing drive from a retry.
    with (bench.HERE.parent / "corners/trips_pfd_bounded.csv").open() as fh:
        previous = {(r["corner_tag"], float(r["fref_hz"]), r["sign"]): r for r in csv.DictReader(fh)}
    out = []
    for trip in trips:
        old = previous[(trip[0], float(trip[6]), trip[7])]
        fields = dict(zip(bench.TRIPS, trip))
        notes = settling_notes[float(trip[6]), trip[0], trip[7]]
        reasons = []
        for reason in fields["note"].split("; "):
            # The historical grader can form a width from a physical zero
            # lower bound. Cite widths here only between two measured edges.
            if reason.startswith("bracket wider than "):
                continue
            if reason.endswith(": drifting"):
                reason = notes[reason.removesuffix(": drifting")][1]
            if reason:
                reasons.append(reason)
        for prefix, start in (("a", "assertion"), ("d", "release")):
            grade = fields[prefix + "_grade"]
            lo, hi = fields[prefix + "_lo_frac"], fields[prefix + "_hi_frac"]
            if lo not in ("NA", "0.00000") and hi != "NA" and round(float(hi) - float(lo), 5) > bench.MAX_BRACKET:
                reasons.append(f"{start} bracket wider than {bench.MAX_BRACKET:g} T")
            if grade == "miss":
                reasons.append(start + " outside DR-015 band")
            elif grade == "unresolved":
                if hi == "NA" or lo == "0.00000":
                    reasons.append(start + " one-sided")
                else:
                    reasons.append(start + " straddles band edge")
        # Zero is the historical grader's physical lower bound in the
        # absence of an IN observation. Only measured edges appear here.
        for prefix in ("a", "d"):
            col = prefix + "_lo_frac"
            if fields[col] == "0.00000":
                trip[bench.TRIPS.index(col)] = "NA"
                if prefix == "d":
                    trip[bench.TRIPS.index("sep_lo_ns")] = "NA"
        if fields["floor"] == 0:
            reasons.append("rising delay below 2.5 ns")
        if fields["hys_ok"] == 0:
            reasons.append("upper separation bound below the delay-dependent minimum")
        elif fields["hys_ok"] == "unresolved" and trip[bench.TRIPS.index("sep_lo_ns")] != "NA":
            reasons.append("lower separation bound does not establish the required margin")
        if fields["reach"] == 0:
            reasons.append("trip beyond half the reference period")
        trip[-1] = "; ".join(reasons)
        out.append(trip + bench.bracket_ns(trip) + [old["verdict"], old["note"]])
    bench.r3.write_csv(points_path, POINT, points)
    bench.r3.write_csv(trips_path, bench.TRIPS + bench.NS_COLS + ["record003_verdict", "record003_note"], out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest="cmd", required=True)
    p = subs.add_parser("collect", help="verify engine receipts and reduce native trace.tsv files")
    p.add_argument("out", type=Path)
    p.add_argument("work", nargs="+", type=Path)
    p = subs.add_parser("replay", help="grade the saved checkpoints without a simulator")
    p.add_argument("trace", type=Path)
    p.add_argument("points", type=Path)
    p.add_argument("trips", type=Path)
    args = parser.parse_args()
    if args.cmd == "replay":
        replay(args.trace, args.points, args.trips)
        return
    with (bench.HERE.parent / "corners/staged_pdk.sha256.csv").open() as fh:
        models = {r["staged_name"]: r["sha256"] for r in csv.DictReader(fh)}
    rows = [r for work in args.work for r in collect(work, models)]
    bench.r3.write_csv(args.out, COLUMNS, rows)


if __name__ == "__main__":
    main()
