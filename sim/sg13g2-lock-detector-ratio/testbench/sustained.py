#!/usr/bin/env python3
"""Reduce ladder-build --trace trajectories and replay their DR-015 trip grades."""

import argparse
import csv
import hashlib
import json
import math
import sys
import tempfile
from collections import defaultdict
from contextlib import contextmanager
from itertools import chain
from pathlib import Path
from typing import NamedTuple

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
    "lock_last4_min_v", "lock_last4_max_v", "cycle_vwin_avg_v", "cycle_lock_rails",
]
DATA = COLUMNS[COLUMNS.index("first_cycle"):]
IDENTITY = COLUMNS[:COLUMNS.index("first_cycle")]
INSIDE = "inside "      # start label of a deck whose VWIN starts between the trip and its resting level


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
        # A deck killed at its time limit can leave its last row cut mid-number.
        # Only an interrupted trace may drop it; a successful one must parse whole.
        if expected_stop is None and not line.endswith("\n"):
            break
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


def checkpoint(first, cycles, supply):
    err, signed, vwin, wmin, wmax, lmin, lmax, pulses, signed_min, ok = zip(*cycles)
    prev = sum(vwin[-4:-2]) / 2 if len(cycles) >= 4 else "NA"
    final = sum(vwin[-2:]) / 2 if len(cycles) >= 4 else "NA"
    # I/O/T distinguish a whole cycle on the low/high rail from a mixed cycle.
    rails = "".join(bench.d.ladder_state({"x_min": lo, "x_max": hi}, "x", supply)[0]
                    for lo, hi in zip(lmin, lmax))
    values = [first, first + len(cycles), ok.count(False), min(err), max(err),
              min(signed), max(signed), min(pulses), max(pulses), min(signed_min),
              prev, final, min(wmin), max(wmax), min(lmin), max(lmax),
              min(lmin[-2:]), max(lmax[-2:]), min(lmin[-4:]), max(lmax[-4:]),
              " ".join(map(repr, vwin)), rails]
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
                    blocks[i].append(checkpoint(first, pending[i], supply))
                first, pending = end, [[] for _ in copies]
    for i in range(len(copies)):
        if pending[i]:
            blocks[i].append(checkpoint(first, pending[i], supply))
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
        inside = "inside_v0" in m
        if uid != bench.ladder_id(tag, freq, start, frac, polarity, inside):
            raise ValueError(f"{uid}: metadata identifying the operating point changed")
        deck = work / "pinned-request" / (uid + ".sp")
        deck_text = deck.read_text()
        stamp = bench.request_stamp(work, uid)
        if f"echo {stamp}\n" not in deck_text or snapshot not in deck_text or pfd not in deck_text:
            raise ValueError(f"{uid}: staged deck differs from the current DUT or PFD")
        if inside and any(line not in deck_text.splitlines() for c in copies for line in
                          bench.inside_hold(c, start, m["corner"][4], 1 / freq, m["inside_v0"])):
            raise ValueError(f"{uid}: staged deck lacks the recorded inside start")
        digest = sha(deck)
        settings = [(INSIDE if inside else "") + bench.STARTS[start][0], "%.5f" % frac, repr(m["tstop"])]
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
                    "bounded_final", "contradicted_calls", "rail_switches", "max_effective_tau_us",
                    "confirmed_for_us", "excess_travel_v"]


class CheckpointCall(NamedTuple):
    stop: int
    rail: str              # entire checkpoint
    window_rail: str       # last two cycles (the RECORD-003 prediction)
    drift_rail: str        # last four cycles (both VWIN means)
    mean: float
    away: float
    bounded: int
    travel: float = None   # V: projected travel, when the checkpoint drift bounded this call
    extreme: bool = False  # the margin of this call was taken from the measured VWIN extreme


def decay_times(calls, freq):
    # Three equally spaced means on one rail give an effective decay time.
    # A resolved same-direction change that grows has no finite decay bound.
    taus = {}
    for i, (a, b, c) in enumerate(zip(calls, calls[1:], calls[2:]), 2):
        dt = c.stop - b.stop
        old, new = b.mean - a.mean, c.mean - b.mean
        if (a.rail == b.rail == c.rail != "TOG" and b.stop - a.stop == dt and old * new > 0
                and min(abs(old), abs(new)) > bench.DRIFT_RES):
            taus[i] = -dt / freq / math.log(new / old) if abs(new) < abs(old) else math.inf
    return taus


def block_rail(row, vsup):
    """Classify LOCK over the entire checkpoint, including any brief excursions."""
    low, high = float(row["lock_min_v"]), float(row["lock_max_v"])
    # A block cannot claim a clean rail that its last four or two cycles left.
    if not (-math.inf < low <= float(row["lock_last4_min_v"]) <= float(row["lock_final_min_v"])
            <= float(row["lock_final_max_v"]) <= float(row["lock_last4_max_v"]) <= high < math.inf):
        raise ValueError("inconsistent LOCK extrema for " + row["unit_id"])
    return bench.d.ladder_state({"lock_min": low, "lock_max": high}, "lock", vsup)


def cycle_history(blocks, vsup):
    """Reassemble all driven cycles. A clean block proves the rail of every cycle."""
    vwin, rails = [], []
    complete_vwin = complete_rails = True
    for row in blocks:
        count = int(row["end_cycle"]) - int(row["first_cycle"])
        if not count:
            continue
        volts = row.get("cycle_vwin_avg_v", "NA")
        if volts == "NA":
            complete_vwin = False
        else:
            values = list(map(float, volts.split()))
            if len(values) != count or not all(map(math.isfinite, values)):
                raise ValueError("invalid per-cycle VWIN history for " + row["unit_id"])
            if count >= 4 and (sum(values[-4:-2]) / 2 != float(row["vwin_prev_avg_v"])
                               or sum(values[-2:]) / 2 != float(row["vwin_final_avg_v"])):
                raise ValueError("per-cycle VWIN disagrees with checkpoint for " + row["unit_id"])
            vwin.extend(values)
        flags = row.get("cycle_lock_rails", "NA")
        state = block_rail(row, vsup)
        if flags == "NA":
            # A mixed block in the older summaries does not locate its transitions.
            if state == "TOG":
                complete_rails = False
            else:
                rails.append(state[0] * count)
        elif len(flags) == count and not set(flags) - set("IOT"):
            if (flags == "I" * count) != (state == "IN") or (flags == "O" * count) != (state == "OUT"):
                raise ValueError("per-cycle LOCK disagrees with checkpoint for " + row["unit_id"])
            rails.append(flags)
        else:
            raise ValueError("invalid per-cycle LOCK history for " + row["unit_id"])
    return (vwin if complete_vwin else None, "".join(rails) if complete_rails else None)


def rail_dwells(rails):
    """Latest exclusive stop on each confirmed rail and changes between such dwells."""
    latest = {"I": 0, "O": 0}
    previous, switches = None, 0
    for stop, (a, b) in enumerate(zip(rails, rails[1:]), 3):
        if a == b and a in latest:
            latest[a] = stop
            switches += previous is not None and previous != a
            previous = a
    return latest, switches


def travel_excess(calls, freq, pairs, rails):
    """Check every subsequent two-cycle mean up to the first break in the rail."""
    # pairs[0] spans driven cycles 1 and 2 (exclusive stop 3). Scan back
    # once so that each candidate compares against its entire continuation.
    worst_after = {}
    extreme = None
    for i in reversed(range(len(pairs))):
        rail = rails[i]
        if rail == "T" or rails[i + 1] != rail:
            extreme = None
            continue
        if extreme is not None:
            worst_after[i + 3] = extreme
        if extreme is None:
            extreme = pairs[i]
        else:
            extreme = min(extreme, pairs[i]) if rail == "I" else max(extreme, pairs[i])

    excess = {}
    for i, call in enumerate(calls):
        if call.rail == "TOG" or call.stop not in worst_after or call.away > bench.DRIFT_RES:
            continue
        direction = -1 if call.rail == "IN" else 1
        approach = max(0., direction * (worst_after[call.stop] - call.mean))
        projected = call.travel
        if projected is None:
            projected = max(abs(call.away), bench.DRIFT_RES) * bench.TAU_MAX * freq / 2
        excess[i] = approach - projected
    return excess


def cycle_call(final, pairs, rails, last_reverse, latest):
    """Rule (a) of run_tbr at a cycle boundary instead of a checkpoint end.

    Applies only to a monotone record: no reverse drift in any window of the final
    dwell on the final rail. Returns the earliest exclusive stop, no later than
    `latest`, whose four cycles lie in that dwell and whose second two-cycle VWIN
    mean moved away from the flipping threshold by more than DRIFT_RES."""
    mark, direction = ("I", 1) if final.rail == "IN" else ("O", -1)
    first = len(rails.rstrip(mark)) + 5     # earliest stop with four cycles in the dwell
    if last_reverse >= first:
        return None
    for stop in range(first, latest + 1):
        if direction * (pairs[stop - 3] - pairs[stop - 5]) > bench.DRIFT_RES:
            return stop
    return None


def confirm_final_rail(calls, pairs, taus, excess, freq, rails=None):
    """Return the qualifying checkpoint, or the measurement that prevents confirmation.

    With `rails`, a moving-away call may also fall between checkpoints (cycle_call)."""
    final = calls[-1]
    # A final margin gained only through checkpoint drift needs a bounded
    # forecast with measured decay and 40 us of confirmation on this rail.
    allow_moving_away = final.travel is None
    first = 1 + max((i for i, c in enumerate(calls) if c.rail != final.rail), default=-1)
    # A mixed block can issue a drift call when its final four cycles are
    # clean. Every subsequent full block must be on the same rail.
    first_call = first - 1 if first and calls[first - 1].drift_rail == final.rail else first
    direction = 1 if final.rail == "IN" else -1

    # Slide two adjacent two-period windows by one cycle. The first four
    # cycles end at exclusive stop 5. Also check slower checkpoint-scale drift.
    comparisons = zip(range(5, final.stop + 1), pairs, pairs[2:])
    slow = ((b.stop, a.mean, b.mean) for a, b in zip(calls, calls[1:]))
    last_reverse = max((stop for stop, v1, v2 in chain(comparisons, slow)
                        if direction * (v2 - v1) < -bench.DRIFT_RES), default=0)

    tail_taus = [tau for j, tau in taus.items() if j >= first + 2]
    overshoot = any(v > 0 for j, v in excess.items() if j >= first)
    decay_ok = bool(tail_taus) and max(tail_taus) <= bench.TAU_MAX
    horizon = round(bench.TAU_MAX * freq)
    candidate = None
    for i, call in enumerate(calls[first_call:-1], first_call):
        if allow_moving_away and call.away > bench.DRIFT_RES and call.stop >= last_reverse:
            return "moving away, sustained rail", call.stop
        if (decay_ok and not overshoot and i in excess and call.bounded
                and final.stop - call.stop >= horizon):
            if call.extreme:
                # Keep looking: a call that does not need the candidate margin keeps its own evidence.
                candidate = candidate or ("measured-extreme bounded call confirmed over 40 us", call.stop)
                continue
            if call.travel is not None:
                kind = "checkpoint-drift bounded call confirmed over 40 us"
            elif final.travel is not None and not final.extreme:
                kind = "bounded call confirmed over 40 us, final margin by checkpoint drift"
            else:
                kind = "bounded call confirmed over 40 us"
            # The run must also end with enough margin. Say so when only the candidate gives it.
            return kind + (", final margin by measured extreme" if final.extreme else ""), call.stop
    # The continuation is at least the final block, as for a checkpoint call.
    if allow_moving_away and rails is not None and len(calls) > 1:
        stop = cycle_call(final, pairs, rails, last_reverse, calls[-2].stop)
        if stop is not None:
            return "moving away between checkpoints, no reverse on final rail", stop
    if candidate:
        return candidate
    if allow_moving_away and any(c.away > bench.DRIFT_RES for c in calls[first_call:-1]):
        return "moving-away call followed by reverse drift", None
    if overshoot:
        return "40 us travel projection exceeded", None
    if tail_taus and not decay_ok:
        return "40 us decay bound unsupported on final rail", None
    if not tail_taus and final.stop - calls[first].stop >= horizon:
        return "no resolved decay on final rail", None
    return "settling call lacks confirming continuation", None


def stationary(volts, rails, freq):
    """Did VWIN stop moving, at print resolution, for the whole last TAU_MAX?

    Every per-cycle VWIN mean of that tail lies within DRIFT_RES and LOCK holds
    one rail. This is a screening observation only and never settles a copy: a
    relaxation of time constant TAU_MAX that moved d over a span TAU_MAX still
    has 0.58 d to travel, which can exceed the remaining margin to the flipping
    threshold."""
    horizon = round(bench.TAU_MAX * freq)
    if volts is None or rails is None or len(volts) < horizon:
        return False
    tail = volts[-horizon:]
    return max(tail) - min(tail) <= bench.DRIFT_RES and rails[-horizon:] in ("I" * horizon, "O" * horizon)


def measured_extreme(row, rail, v1, v2):
    """Check both recorded VWIN bounds of a checkpoint and return the one nearest the flipping threshold.

    The bounds must be finite and enclose both two-cycle means and any per-cycle means.
    Returns None when the checkpoint did not record the bound on the threshold side."""
    low, high = (None if row[k] == "NA" else float(row[k]) for k in ("vwin_min_v", "vwin_max_v"))
    means = [v1, v2]
    cycles = row.get("cycle_vwin_avg_v", "NA")
    if cycles != "NA":
        means.extend(map(float, cycles.split()))
    if not (all(map(math.isfinite, means))
            and (low is None or -math.inf < low <= min(means))
            and (high is None or max(means) <= high < math.inf)):
        raise ValueError(f"inconsistent VWIN extrema for {row['unit_id']} at cycle {row['first_cycle']}")
    return low if rail == "IN" else high


def checkpoint_margin(previous, call, frac, freq, thresholds, imax, extreme=None, guard=None):
    """Rule (b) of run_tbr with its drift resolved over one checkpoint (RECORD-014).

    Rule (b) bounds the travel left to a relaxation of time constant at most TAU_MAX
    by the change d that VWIN made over a span D: at most d * TAU_MAX / D. run_tbr
    takes d between adjacent two-cycle means, D = 2 T_ref, so the DRIFT_RES floor
    stands for 100 mV at 50 MHz. When those means show no resolved change, the
    two-cycle mean that closed the previous checkpoint gives d over the whole block.

    Returns (projected travel, margin left after travel, ripple and GUARD) in volts,
    or None unless this block and the one before it each held the same clean rail.

    With `extreme`, the RECORD-017 candidate: the margin is measured from the VWIN extreme
    that the block itself recorded on the side of the flipping threshold, in place of the
    two-cycle mean less a worst-case ripple. The projected travel is unchanged. `guard`
    replaces GUARD for that candidate only, so that a check can ask what rests on it."""
    if (previous is None or call.rail not in ("IN", "OUT") or previous.rail != call.rail
            or abs(call.away) > bench.DRIFT_RES):
        return None
    span = call.stop - previous.stop
    travel = max(abs(call.mean - previous.mean), bench.DRIFT_RES) * bench.TAU_MAX * freq / span
    if extreme is not None:
        reached = extreme - thresholds[1] if call.rail == "IN" else thresholds[0] - extreme
        return travel, reached - (travel + (bench.GUARD if guard is None else guard))
    if guard is not None:
        raise ValueError("the guard can be replaced for the measured-extreme candidate only")
    margin = call.mean - thresholds[1] if call.rail == "IN" else thresholds[0] - call.mean
    ripple = imax * (frac / freq) / bench.C_WIN_MIN
    return travel, margin - (travel + ripple + bench.GUARD)


def point(blocks, vsup, thresholds, imax, flat_tail=False, cycle_calls=False, checkpoint_drift=False,
          extreme_margin=False, candidate_guard=None):
    """Test an early settling call against its continuation under the same measured drive.

    `extreme_margin` adds the RECORD-017 candidate to the checkpoint-drift call: where the
    RECORD-014 margin fails, the margin is taken from the measured VWIN extreme of the block.
    `candidate_guard` replaces GUARD in that candidate margin only."""
    if extreme_margin and not checkpoint_drift:
        raise ValueError("the measured-extreme candidate extends the checkpoint-drift call")
    if candidate_guard is not None and not extreme_margin:
        raise ValueError("a candidate guard needs the measured-extreme candidate")
    first, last = blocks[0], blocks[-1]
    freq, frac = float(first["fref_hz"]), float(first["tau_frac"])
    identity = [first[col] for col in IDENTITY]
    expected = round(float(first["tstop_s"]) * freq)
    end = 1
    bad = 0
    calls = []
    previous = None     # the call of the block just before this one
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
            previous = None
            continue
        state = block_rail(row, vsup)
        v1, v2 = float(row["vwin_prev_avg_v"]), float(row["vwin_final_avg_v"])
        g = dict(x_vwin1=v1, x_vwin2=v2, x_lock_min=float(row["lock_final_min_v"]),
                 x_lock_max=float(row["lock_final_max_v"]))
        window_state, settled = bench.copy_state(g, "x", vsup, thresholds, frac, freq, i_max=imax)
        # Both two-period VWIN averages must lie on this rail for a drift
        # observation to support a call immediately after a transition.
        g.update(x_lock_min=float(row["lock_last4_min_v"]), x_lock_max=float(row["lock_last4_max_v"]))
        drift_state = bench.d.signl_copy_state(g, "x", vsup)
        away = v2 - v1 if window_state == "IN" else v1 - v2
        call = CheckpointCall(end, state, window_state, drift_state, v2, away, settled)
        if checkpoint_drift and not settled:
            test = checkpoint_margin(previous, call, frac, freq, thresholds, imax)
            if test is not None and test[1] > 0:
                call = call._replace(bounded=1, travel=test[0])
            elif test is not None and extreme_margin:
                reached = measured_extreme(row, call.rail, v1, v2)
                if reached is not None and checkpoint_margin(previous, call, frac, freq, thresholds, imax,
                                                             reached, candidate_guard)[1] > 0:
                    call = call._replace(bounded=1, travel=test[0], extreme=True)
        calls.append(call)
        previous = call
    state = calls[-1].rail if calls else "NA"
    taus = decay_times(calls, freq)
    volts, rails = cycle_history(blocks, vsup)
    excess = {}
    contradicted = switches = None
    if rails and end > 1:
        dwell, switches = rail_dwells(rails)
        contradicted = sum(c.bounded and dwell["O" if c.window_rail == "IN" else "I"] > c.stop for c in calls)
    if volts and rails:
        pairs = [(a + b) / 2 for a, b in zip(volts, volts[1:])]
        excess = travel_excess(calls, freq, pairs, rails)
    legacy = calls[-1].bounded if calls and first["run_status"] == "pass" else "NA"
    settled = 0
    confirmed_for = "NA"
    if first["run_status"] != "pass":
        why = first["run_status"]
    elif end != expected or last["vwin_final_avg_v"] == "NA":
        raise ValueError("incomplete successful trace: " + first["unit_id"])
    elif bad:
        why = "wrong PFD drive"
    elif switches is not None and switches >= 2:
        why = "repeated LOCK switching"
    elif contradicted:
        why = "earlier settled call contradicted"
    elif state == "TOG":
        why = "ambiguous late transition"
    elif not calls[-1].bounded:
        why = "final VWIN margin insufficient"
    elif volts is None or rails is None:
        why = "per-cycle continuation unavailable"
    else:
        why, call_stop = confirm_final_rail(calls, pairs, taus, excess, freq, rails if cycle_calls else None)
        if call_stop is not None:
            settled = 1
            confirmed_for = "%.6g" % ((end - call_stop) / freq * 1e6)
    # Screening note only: flatness never promotes a trip endpoint.
    if (flat_tail and not settled and first["run_status"] == "pass" and not bad and state != "TOG"
            and switches is not None and switches < 2 and not contradicted and stationary(volts, rails, freq)):
        why += "; flat 40 us tail (screen only)"
    max_tau = "%.5g" % (max(taus.values()) * 1e6) if taus else "NA"
    if max_tau == "inf":
        max_tau = "nondecaying"
    excess_v = "%.6g" % max(0., max(excess.values())) if excess else "NA"
    return identity + [end - 1, bad if end > 1 else "NA", state, settled, why, legacy,
                       contradicted if contradicted is not None else "NA", switches if switches is not None else "NA",
                       max_tau, confirmed_for, excess_v]


# Largest share of the inside copy's own displacement that may still separate the two copies.
ENCLOSE_GAP = 0.1
ENCLOSE_MOVE = 20 * bench.DRIFT_RES     # V: displacement needed to resolve that share


class Enclosure(NamedTuple):
    why: str
    moved: float = None     # V: inside copy, away from the flipping threshold, first cycle to last two
    gap: float = None       # V: between the final two-cycle means of the two copies
    nearest: float = None   # V: how much closer to the threshold the inside copy has been than either ends


def enclosure(far, near, vsup):
    """Do two held copies of one width enclose their resting VWIN from both sides?

    `far` starts on the far side of the resting level (the ladder's start), `near` between it
    and the flipping threshold. Under constant drive the charge lost or gained per cycle depends
    on VWIN alone, so two copies on one LOCK rail never pass each other and both approach the
    resting level between them. `near` held the rail from VWIN closer to the threshold than that
    level. Neither a decay time, a threshold, a worst-case ripple nor a guard enters the test:

      - both copies hold the starting rail on every driven cycle, `near` for at least TAU_MAX;
      - `near` moved away from the threshold by ENCLOSE_MOVE or more and has not turned back;
      - the two ended within ENCLOSE_GAP of that movement of each other;
      - the closest VWIN extreme of `near` is from its first checkpoint, and is closer to the
        threshold than the last checkpoint of either copy by more than the remaining gap.

    Blocks may be cut at any checkpoint, for the check of a call against its continuation."""
    first = far[0]
    same = ("corner_tag", "fref_hz", "sign", "tau_frac")
    if near[0]["start"] != INSIDE + first["start"] or any(near[0][k] != first[k] for k in same):
        raise ValueError("inside start does not belong to " + first["unit_id"])
    mark, direction = ("I", 1) if first["start"] == "charged" else ("O", -1)
    freq = float(first["fref_hz"])
    histories = [cycle_history(blocks, vsup) for blocks in (far, near)]
    if any(v is None or rails is None or len(v) < 4 for v, rails in histories):
        return Enclosure("per-cycle continuation unavailable")
    (far_v, far_rails), (near_v, near_rails) = histories
    for rails, name in ((near_rails, "inside start"), (far_rails, "far start")):
        if rails.strip(mark):
            return Enclosure(name + " left the rail")
    # From here on a larger number is further from the flipping threshold.
    far_end, near_end = (direction * sum(v[-2:]) / 2 for v in (far_v, near_v))
    moved, gap = near_end - direction * near_v[0], abs(far_end - near_end)
    turned = max(direction * (a + b) / 2 for a, b in zip(near_v, near_v[1:])) - near_end
    extreme = "vwin_min_v" if direction == 1 else "vwin_max_v"
    reach = [[direction * float(row[extreme]) for row in blocks] for blocks in (far, near)]
    nearest = min(reach[0][-1], reach[1][-1]) - reach[1][0]
    numbers = moved, gap, nearest
    if len(near_v) < round(bench.TAU_MAX * freq):
        return Enclosure("inside start too short", *numbers)
    if moved < ENCLOSE_MOVE:
        return Enclosure("inside start did not move away", *numbers)
    if turned > ENCLOSE_GAP * moved:
        return Enclosure("inside start turned back", *numbers)
    if gap > ENCLOSE_GAP * moved:
        return Enclosure("copies still apart", *numbers)
    if nearest <= gap or reach[1][0] > min(reach[1]):
        return Enclosure("inside start was not the closest approach", *numbers)
    return Enclosure("", *numbers)


def trace_key(blocks):
    """(corner, f_ref, sign, width, ladder start) shared by a copy and its inside start."""
    first = blocks[0]
    return (*(first[k] for k in ("corner_tag", "fref_hz", "sign", "tau_frac")),
            first["start"].removeprefix(INSIDE))


def drive_verified(blocks):
    """A completed run that reached its stop with every driven cycle checked good."""
    first, last = blocks[0], blocks[-1]
    return (first["run_status"] == "pass" and int(last["end_cycle"]) == round(float(first["tstop_s"])
                                                                            * float(first["fref_hz"]))
            and all(r["bad_drive_cycles"] == "0" for r in blocks if r["end_cycle"] != r["first_cycle"]))


def read_inside(path):
    """key -> completed, drive-verified inside starts."""
    found = defaultdict(list)
    for blocks in read_traces(path):
        if not blocks[0]["start"].startswith(INSIDE):
            raise ValueError("ordinary start among the inside starts: " + blocks[0]["unit_id"])
        if drive_verified(blocks):
            found[trace_key(blocks)].append(blocks)
    return found


def read_traces(path):
    """Return the checkpoints of each sign-trace in cycle order.

    The cumulative inputs may repeat a trace. Identical repeats collapse; rows that
    give one checkpoint two values are an error in either order."""
    groups = defaultdict(dict)
    with path.open() as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames not in (COLUMNS, COLUMNS[:-2]):
            raise ValueError("unexpected sustained trace columns")
        for row in reader:
            group = groups[row["deck_sha256"], row["trace_sha256"], row["run_status"], row["sign"]]
            if group.setdefault(int(row["first_cycle"]), row) != row:
                raise ValueError("conflicting checkpoints for " + row["unit_id"])
    return [[group[k] for k in sorted(group)] for group in groups.values()]


@contextmanager
def screen_output(checkpoints, out):
    """Reject input aliases up front and replace any link created while the screen runs."""
    if out.exists() and out.samefile(checkpoints):
        raise ValueError("checkpoint and screen paths must be distinct")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / "screen.csv"
        yield staged
        staged.replace(out)


def replay(path, points_path, trips_path, flat_tail=False, cycle_calls=False, checkpoint_drift=False,
           extreme_margin=False, inside_path=None):
    if len({p.resolve() for p in (path, points_path, trips_path)}) != 3:
        raise ValueError("checkpoint, observation and grid paths must be distinct")
    grid = {bench.d.tag_of(c): c for c in bench.corners()}
    thresholds, imax = bench.load_thresholds(), bench.load_imax()
    inside = read_inside(inside_path) if inside_path else {}
    raw, points = [], []
    settling_notes = defaultdict(dict)
    for blocks in read_traces(path):
        last = blocks[-1]
        tag = last["corner_tag"]
        freq, frac = float(last["fref_hz"]), float(last["tau_frac"])
        cor = grid[tag]
        obs = point(blocks, cor[4], thresholds[tag], imax[tag], flat_tail, cycle_calls, checkpoint_drift,
                    extreme_margin)
        p = dict(zip(POINT, obs))
        # A copy that every other call leaves open may be enclosed by an inside start.
        if not p["settled"] and p["rail_switches"] == 0 and p["state"] != "TOG" and drive_verified(blocks):
            for near in inside.get(trace_key(blocks), ()):
                found = enclosure(blocks, near, cor[4])
                if not found.why:
                    p.update(settled=1, evidence="enclosed by an inside start", confirmed_for_us="%.6g" % (
                        (int(near[-1]["end_cycle"]) - 1) / freq * 1e6))
                    break
        points.append([p[k] for k in POINT])
        status = p["run_status"]
        if status == "pass":
            status = "wrong PFD drive" if p["bad_drive_cycles"] else "ok"
        if status == "ok" and not p["settled"]:
            label = f"{p['start']} {frac:.5f}"
            notes = settling_notes[freq, tag, p["sign"]]
            stop = float(p["tstop_s"])
            if label not in notes or stop >= notes[label][0]:
                notes[label] = stop, f"{label}: {p['evidence']}"
        switches = p["rail_switches"]
        grade_state = p["state"]
        if switches == "NA":
            grade_state = "TOG"
        elif switches >= 2:
            grade_state = "CHATTER"
        raw.append([p["deck_sha256"], tag, *cor, freq, frac / freq * 1e9, frac, p["sign"], p["start"],
                    last["vwin_prev_avg_v"], last["vwin_final_avg_v"], last["lock_min_v"], last["lock_max_v"],
                    grade_state, p["settled"], p["tstop_s"], status, "pfd"])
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
            elif grade == "missing" and fields["method"] == "PFD_LADDER":
                reasons.append(start + " has no confirmed endpoint")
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


CHANGES = ["corner_tag", "fref_hz", "sign", "column", "before", "after"]
GRADED = ["a_lo_frac", "a_hi_frac", "d_lo_frac", "d_hi_frac", "a_grade", "d_grade", "sep_lo_ns", "hys_ok",
          "steady", "reach", "verdict"]


def changes(before_path, after_path, out_path):
    """List every graded field that differs between two grids of the same rows."""
    with before_path.open() as a, after_path.open() as b:
        before, after = list(csv.DictReader(a)), list(csv.DictReader(b))
    key = ("corner_tag", "fref_hz", "sign")
    if [[r[k] for k in key] for r in before] != [[r[k] for k in key] for r in after]:
        raise ValueError("the two grids list different rows")
    rows = [[*(x[k] for k in key), col, x[col], y[col]]
            for x, y in zip(before, after) for col in GRADED if x[col] != y[col]]
    bench.r3.write_csv(out_path, CHANGES, rows)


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
    p.add_argument("--flat-tail", action="store_true",
                   help="annotate unsettled copies whose VWIN is flat over the last 40 us; grades no trip")
    p.add_argument("--cycle-calls", action="store_true",
                   help="RECORD-013: also accept a moving-away call at a cycle boundary between checkpoints")
    p.add_argument("--checkpoint-drift", action="store_true",
                   help="RECORD-014: where adjacent VWIN means show no change, bound the travel by the checkpoint drift")
    p.add_argument("--measured-extreme", action="store_true",
                   help="RECORD-017 candidate, with --checkpoint-drift: where that margin fails, take the margin "
                        "from the measured VWIN extreme of the checkpoint; no grid of record uses it")
    p.add_argument("--inside", type=Path, metavar="CHECKPOINTS",
                   help="RECORD-020: settle a held copy that an inside start of the same width encloses")
    p = subs.add_parser("changes", help="list the graded fields that differ between two grids")
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    p.add_argument("out", type=Path)
    args = parser.parse_args()
    if args.cmd == "changes":
        changes(args.before, args.after, args.out)
        return
    if args.cmd == "replay":
        if args.measured_extreme and not args.checkpoint_drift:
            parser.error("--measured-extreme extends --checkpoint-drift")
        replay(args.trace, args.points, args.trips, args.flat_tail, args.cycle_calls, args.checkpoint_drift,
               args.measured_extreme, args.inside)
        return
    with (bench.HERE.parent / "corners/staged_pdk.sha256.csv").open() as fh:
        models = {r["staged_name"]: r["sha256"] for r in csv.DictReader(fh)}
    rows = [r for work in args.work for r in collect(work, models)]
    bench.r3.write_csv(args.out, COLUMNS, rows)


if __name__ == "__main__":
    main()
