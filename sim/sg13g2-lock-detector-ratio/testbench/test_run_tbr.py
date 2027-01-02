"""Offline checks of the settled-flag grading in run_tbr.py (issue #762). No simulator."""
import argparse
import contextlib
import csv
import gzip
import io
import json
import math
import statistics
import sys
import tarfile
import tempfile
import unittest
from collections import Counter
from decimal import Decimal
from itertools import product
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import continuation_screen  # noqa: E402
import inside_start  # noqa: E402
import margin_screen  # noqa: E402
import prefix_check  # noqa: E402
import run_outcomes  # noqa: E402
import run_tbr as t  # noqa: E402
import settle_reach  # noqa: E402
import sustained  # noqa: E402

TAG = min(map(t.d.tag_of, t.corners()))
DELAY = {TAG: {"floor": "1", "t_bare_s": "4e-9", "t_loaded_s": "4e-9"}}


def row(frac, start, state, settled=1, status="ok", stop="2e-5"):
    r = dict.fromkeys(t.RAW, "0")
    r.update(corner_tag=TAG, tstop_s=stop, fref_hz="5e+07", sign="pos", tau_frac="%.5f" % frac, start=start,
             state=state, settled=settled, unit_status=status, stim="pfd")
    return [r[k] for k in t.RAW]


VTH = (1.9, 1.3)          # rising, falling
# RECORD-014 counts, from the committed corners/sustained-r14 tables.
R14_DRIFT_CALLS, R14_MARGIN_CALLS = 183, 51
R14_PREFIX_DRIFT_CALLS = {"cold other": 133, "cold res_wcs": 76, "other": 743}
R14_LEAVING_CHECKPOINTS, R14_PASSING_CHECKPOINTS, R14_CLOSEST_SLACK_V = 65, 17412, -0.0592
R14_SETS = ("sustained-hot50", "sustained-hot-gear", "sustained-gear-r7", "sustained-grid24", "sustained-grid24b",
            "sustained-grid3p5", "sustained-grid50", "sustained-cover50", "sustained-r13", "sustained-r14")
# RECORD-015 counts, from the committed corners/sustained-r15 tables.
R15_PASSES_50MHZ = 143
R15_RERUN_CORNERS, R15_RERUN_WIDTHS, R15_UNLAUNCHED_WIDTHS = 73, 146, 16
R15_EVIDENCE = {("pass", "1", "checkpoint-drift bounded call confirmed over 40 us"): 219,
                ("pass", "1", "bounded call confirmed over 40 us"): 63,
                ("pass", "1", "bounded call confirmed over 40 us, final margin by checkpoint drift"): 10}
R15_FORECAST = {"pass": 151, "unresolved": 90}
R15_PREFIX_DRIFT_CALLS = {"cold other": 157, "cold res_wcs": 76, "other": 1077}
R15_LEAVING_CHECKPOINTS, R15_PASSING_CHECKPOINTS, R15_CLOSEST_SLACK_V = 65, 21056, -0.0592
# RECORD-016 counts, from the committed corners/sustained-r16 tables.
R16_PASSES_24MHZ = 136
R16_UNLAUNCHED = {("x", "5e+07"): 16, ("v", "2.44e+07"): 6}
R16_EVIDENCE = {("pass", "1", "checkpoint-drift bounded call confirmed over 40 us"): 44,
                ("pass", "1", "bounded call confirmed over 40 us"): 6,
                ("pass", "1", "bounded call confirmed over 40 us, final margin by checkpoint drift"): 6,
                ("pass", "0", "final VWIN margin insufficient"): 2}
R16_FORECAST_COPIES = (46, 0)     # open copies at the rerun widths, and those that did not settle
R16_UNFORECAST_COPY = ("mos_fs_res_typ_cap_typ_27_3V", "2.44e+07", "pos", "charged", "0.29000")
# Run length in us: (cycles in the last checkpoint, margin left in mV, VWIN mean from the threshold in mV).
R16_FINAL_MARGINS = {
    R16_UNFORECAST_COPY: {70.1: (44, -0.48, 102.1), 88.2: (92, 0.43, 101.8)},
    ("mos_ss_res_wcs_cap_wcs_125_3V", "2.44e+07", "pos", "charged", "0.27070"): {60.2: (95, -0.26, 96.9), 90.2: (43, -1.50, 96.9)},
    ("mos_tt_res_wcs_cap_wcs_125_3p3V", "2.44e+07", "pos", "charged", "0.27930"): {70.1: (44, -2.66, 104.7), 88.2: (92, -1.42, 104.8)},
}
R16_PREFIX_DRIFT_CALLS = {"cold other": 157, "cold res_wcs": 76, "other": 1242}
R16_PASSING_CHECKPOINTS = 21847
R16_CANDIDATE = (25811, -0.0362)     # checkpoints passing the measured-extreme candidate, closest later-switching slack in V
# RECORD-017 counts, from the committed corners/sustained-r17 tables.
R17_SETS = R14_SETS + ("sustained-r15", "sustained-r16", "sustained-r17")
R17_PASSES = {"2.44e+07": 136, "5e+07": 149}
R17_RECORD013_PASSES = {"2.44e+07": 41, "5e+07": 1}     # without the checkpoint-drift call
R17_CANDIDATE_PASSES = {"2.44e+07": 153, "5e+07": 149}
# Observations that differ between the grid's calls and the candidate: (f_ref, settled and evidence before, after).
R17_CANDIDATE_MOVES = {
    ("3.5e+06", "final VWIN margin insufficient", "1 measured-extreme bounded call confirmed over 40 us"): 117,
    ("3.5e+06", "final VWIN margin insufficient", "0 settling call lacks confirming continuation"): 241,
    ("3.5e+06", "final VWIN margin insufficient", "0 40 us decay bound unsupported on final rail"): 21,
    ("3.5e+06", "final VWIN margin insufficient", "0 per-cycle continuation unavailable"): 2,
    ("2.44e+07", "final VWIN margin insufficient", "1 measured-extreme bounded call confirmed over 40 us"): 54,
    ("2.44e+07", "settling call lacks confirming continuation", "1 measured-extreme bounded call confirmed over 40 us"): 39,
    ("2.44e+07", "final VWIN margin insufficient", "0 settling call lacks confirming continuation"): 1,
    ("5e+07", "final VWIN margin insufficient", "1 measured-extreme bounded call confirmed over 40 us"): 2,
    ("5e+07", "settling call lacks confirming continuation", "1 measured-extreme bounded call confirmed over 40 us"): 1,
    ("5e+07", "final VWIN margin insufficient", "0 settling call lacks confirming continuation"): 13,
}
R17_JOBS = {("v", "pass"): 10, ("v", "aborted"): 1, ("v", "timeout"): 1, ("x", "pass"): 23, ("x", "aborted"): 1}
R17_EVIDENCE = {
    ("v", "pass", 1, "checkpoint-drift bounded call confirmed over 40 us"): 7,
    ("v", "pass", 1, "bounded call confirmed over 40 us"): 3,
    ("v", "aborted", 0, "aborted"): 1,
    ("v", "timeout", 0, "timeout"): 1,
    ("x", "pass", 1, "checkpoint-drift bounded call confirmed over 40 us"): 18,
    ("x", "pass", 1, "bounded call confirmed over 40 us"): 4,
    ("x", "pass", 1, "bounded call confirmed over 40 us, final margin by checkpoint drift"): 1,
    ("x", "aborted", 0, "aborted"): 1,
}
R17_DRIFT, R17_BOUNDED = "checkpoint-drift bounded call confirmed over 40 us", "bounded call confirmed over 40 us"
# The 160 us copies at -40 C res_wcs corners: (evidence, supporting call at us, recorded after it in us, projected travel
# in mV, largest approach to the flipping threshold after it in mV, margin at the end in mV, resolved decay in us).
R17_LONG = {
    ("mos_ff_res_wcs_cap_wcs_m40_3p6V", "charged", "0.32780", "neg"): (R17_DRIFT, 24.1, 136.0, 16.59, 0.81, 141.0, 3.5979),
    ("mos_ff_res_wcs_cap_wcs_m40_3p6V", "charged", "0.32780", "pos"): (R17_DRIFT, 24.1, 136.0, 16.7, 0.81, 140.5, 3.6036),
    ("mos_fs_res_wcs_cap_wcs_m40_3V", "discharged", "0.17240", "neg"): ("aborted",),
    ("mos_fs_res_wcs_cap_wcs_m40_3V", "discharged", "0.17240", "pos"): (R17_BOUNDED, 24.1, 136.0, 59.21, 4.93, 124.4, 5.0792),
    ("mos_sf_res_wcs_cap_wcs_m40_3V", "charged", "0.30340", "neg"): (R17_DRIFT, 28.2, 132.0, 13.78, 0.77, 115.0, 3.9259),
    ("mos_sf_res_wcs_cap_wcs_m40_3V", "charged", "0.30340", "pos"): ("timeout",),
    ("mos_sf_res_wcs_cap_wcs_m40_3p3V", "discharged", "0.17380", "neg"): (R17_BOUNDED, 24.1, 136.0, 71.81, 5.78, 135.1, 4.9704),
    ("mos_sf_res_wcs_cap_wcs_m40_3p3V", "discharged", "0.17380", "pos"): (R17_BOUNDED, 24.1, 136.0, 70.98, 5.7, 136.3, 4.959),
    ("mos_ss_res_wcs_cap_wcs_m40_3V", "charged", "0.30280", "neg"): (R17_DRIFT, 28.2, 132.0, 14.96, 0.83, 115.2, 3.9995),
    ("mos_ss_res_wcs_cap_wcs_m40_3V", "charged", "0.30280", "pos"): (R17_DRIFT, 28.2, 132.0, 14.98, 0.83, 115.1, 3.9957),
    ("mos_ss_res_wcs_cap_wcs_m40_3p3V", "charged", "0.31350", "neg"): (R17_DRIFT, 32.2, 128.0, 3.35, 0.18, 95.5, 3.8053),
    ("mos_ss_res_wcs_cap_wcs_m40_3p3V", "charged", "0.31350", "pos"): (R17_DRIFT, 36.2, 124.0, 1.17, 0.06, 94.4, 3.8002),
}
R17_LONG_PREFIX_CALLS = 232
# Prefix calls: (all, those that depend on the checkpoint-drift test by corner class, measured-extreme calls by class).
R17_DRIFT_PREFIX_CALLS = {"cold other": 169, "cold res_wcs": 236, "other": 1249}
R17_PREFIX = {
    "prefix_check.csv": (31032, R17_DRIFT_PREFIX_CALLS, {}),
    "prefix_check_measured_extreme.csv": (31766, R17_DRIFT_PREFIX_CALLS, {"cold other": 293, "cold res_wcs": 121, "other": 320}),
    "prefix_check_measured_extreme_no_guard.csv": (32411, R17_DRIFT_PREFIX_CALLS,
                                                   {"cold other": 483, "cold res_wcs": 202, "other": 729}),
}
R17_NO_GUARD_MOVING_AWAY_LOST = 35
# Margin screens: (cycle-flat checkpoints that precede a rail change, closest of them in V, checkpoints that pass).
R17_SCREENS = {"margin_screen.csv": (65, -0.0592, 22461), "margin_screen_measured_extreme.csv": (65, -0.0362, 26441)}
# Copies that pass the candidate margin with no guard and later leave their rail: (copies, such checkpoints,
# latest end in us after one of the first checkpoint off the rail, largest guard-free slack in mV, settled
# prefixes that the continuation contradicts).
R17_GUARD_FREE = (8, 23, 28.9, 13.8, 0)
R17_GUARD_FREE_SETTLED_BY_GRID = 7     # of those eight copies, on the rail they moved to

# RECORD-018 counts, from the committed corners/sustained-r18 tables.
R18_SETS = R17_SETS + ("sustained-r18",)
R18_PASSES = {"2.44e+07": 136, "5e+07": 151}
R18_CANDIDATE_PASSES = {"3.5e+06": 62, "2.44e+07": 153, "5e+07": 151}
R18_EXTREME = "measured-extreme bounded call confirmed over 40 us"
# Observations that differ between the grid's calls and the candidate: (f_ref, settled and evidence before, after).
R18_CANDIDATE_MOVES = {
    ("3.5e+06", "final VWIN margin insufficient", "1 " + R18_EXTREME): 179,
    ("3.5e+06", "final VWIN margin insufficient", "0 settling call lacks confirming continuation"): 241,
    ("3.5e+06", "final VWIN margin insufficient", "0 40 us decay bound unsupported on final rail"): 22,
    ("3.5e+06", "final VWIN margin insufficient", "0 per-cycle continuation unavailable"): 2,
    ("2.44e+07", "final VWIN margin insufficient", "1 " + R18_EXTREME): 54,
    ("2.44e+07", "settling call lacks confirming continuation", "1 " + R18_EXTREME): 39,
    ("2.44e+07", "final VWIN margin insufficient", "0 settling call lacks confirming continuation"): 1,
    ("5e+07", "final VWIN margin insufficient", "1 " + R18_EXTREME): 2,
    ("5e+07", "settling call lacks confirming continuation", "1 " + R18_EXTREME): 1,
    ("5e+07", "final VWIN margin insufficient", "0 settling call lacks confirming continuation"): 13,
}
R18_JOBS = {("x", "pass"): 8, ("z", "pass"): 63, ("z", "aborted"): 1}
R18_OBSERVATIONS = (5371, 275)          # rows of observations.csv, and those that only the candidate settles
# Drive-checked cycles by job letter, the aborted copy included. The idle period before the first edge is not one.
R18_DRIVEN_CYCLES = {"x": 26024, "z": 27189}
R18_X_EVIDENCE = {("pass", 1, R17_DRIFT): 6, ("pass", 1, R17_BOUNDED): 2}
R18_X_FORECAST = {("mos_fs_res_wcs_cap_wcs_125_3p3V", "neg"): "pass", ("mos_fs_res_wcs_cap_wcs_125_3p3V", "pos"): "unresolved",
                  ("mos_ss_res_bcs_cap_bcs_m40_3V", "neg"): "pass", ("mos_ss_res_bcs_cap_bcs_m40_3V", "pos"): "unresolved"}
# The 3.5 MHz release copies that the candidate settles on the longer reruns: (supporting call at us, recorded after it
# in us, projected travel in mV, largest approach to the flipping threshold after it in mV, margin at the end in mV,
# resolved decay in us). The grid's calls settle none of them.
R18_Z = {
    ("mos_ff_res_bcs_cap_bcs_m40_3p6V", "charged", "0.28810", "neg"): (52.3, 53.7, 8.29, 1.39, 459.4, 9.229),
    ("mos_ff_res_bcs_cap_bcs_m40_3p6V", "charged", "0.28810", "pos"): (52.3, 53.7, 7.61, 1.28, 458.4, 9.3415),
    ("mos_ff_res_typ_cap_typ_27_3p3V", "charged", "0.28540", "neg"): (68.3, 53.7, 7.28, 1.67, 397.4, 14.09),
    ("mos_ff_res_typ_cap_typ_27_3p3V", "charged", "0.28540", "pos"): (68.3, 53.7, 7.79, 1.8, 395.5, 14.09),
    ("mos_ff_res_typ_cap_typ_27_3p6V", "charged", "0.28710", "neg"): (64.3, 53.7, 7.18, 1.6, 432.9, 11.684),
    ("mos_ff_res_typ_cap_typ_27_3p6V", "charged", "0.28710", "pos"): (64.3, 53.7, 7.4, 1.65, 430.8, 11.686),
    ("mos_ff_res_typ_cap_typ_m40_3V", "charged", "0.28810", "neg"): (68.3, 53.7, 7.79, 1.67, 316.1, 20.013),
    ("mos_ff_res_typ_cap_typ_m40_3V", "charged", "0.28810", "pos"): (68.3, 53.7, 8.02, 1.66, 315.5, 20.19),
    ("mos_ff_res_wcs_cap_wcs_m40_3V", "charged", "0.29140", "pos"): (80.3, 53.7, 6.02, 1.48, 269.6, 21.561),
    ("mos_ff_res_wcs_cap_wcs_m40_3p3V", "charged", "0.29360", "neg"): (72.3, 53.7, 7.95, 2.03, 300.1, 13.312),
    ("mos_ff_res_wcs_cap_wcs_m40_3p3V", "charged", "0.29360", "pos"): (72.3, 53.7, 7.99, 1.96, 299.4, 13.29),
    ("mos_fs_res_bcs_cap_bcs_m40_3p6V", "charged", "0.28710", "neg"): (56.3, 49.7, 5.48, 0.9, 466.3, 9.0517),
    ("mos_fs_res_bcs_cap_bcs_m40_3p6V", "charged", "0.28710", "pos"): (56.3, 49.7, 5.49, 0.91, 464.7, 9.0676),
    ("mos_fs_res_typ_cap_typ_27_3p3V", "charged", "0.28480", "neg"): (72.3, 53.7, 5.85, 1.36, 390.8, 14.852),
    ("mos_fs_res_typ_cap_typ_27_3p3V", "charged", "0.28480", "pos"): (72.3, 53.7, 6.02, 1.34, 388.7, 14.859),
    ("mos_fs_res_typ_cap_typ_27_3p6V", "charged", "0.28630", "neg"): (64.3, 53.7, 7.94, 1.7, 433.0, 11.951),
    ("mos_fs_res_typ_cap_typ_27_3p6V", "charged", "0.28630", "pos"): (64.3, 53.7, 7.98, 1.7, 432.4, 11.947),
    ("mos_fs_res_typ_cap_typ_m40_3p3V", "charged", "0.28910", "neg"): (64.3, 53.7, 8.32, 1.74, 353.4, 12.114),
    ("mos_fs_res_typ_cap_typ_m40_3p3V", "charged", "0.28910", "pos"): (64.3, 53.7, 7.68, 1.63, 352.9, 12.098),
    ("mos_fs_res_typ_cap_typ_m40_3p6V", "charged", "0.29120", "neg"): (64.3, 53.7, 5.98, 1.27, 382.1, 10.676),
    ("mos_fs_res_typ_cap_typ_m40_3p6V", "charged", "0.29120", "pos"): (64.3, 53.7, 6.06, 0.93, 380.9, 10.704),
    ("mos_fs_res_wcs_cap_wcs_27_3p3V", "charged", "0.28760", "neg"): (80.3, 53.7, 6.16, 1.65, 333.2, 16.032),
    ("mos_fs_res_wcs_cap_wcs_27_3p3V", "charged", "0.28760", "pos"): (80.3, 53.7, 6.25, 1.73, 331.7, 16.044),
    ("mos_fs_res_wcs_cap_wcs_m40_3p3V", "charged", "0.29260", "neg"): (76.3, 53.7, 6.18, 1.6, 302.5, 13.709),
    ("mos_fs_res_wcs_cap_wcs_m40_3p3V", "charged", "0.29260", "pos"): (76.3, 53.7, 6.19, 1.6, 302.1, 13.689),
    ("mos_fs_res_wcs_cap_wcs_m40_3p6V", "charged", "0.29480", "neg"): (72.3, 53.7, 6.02, 1.41, 332.9, 12.449),
    ("mos_fs_res_wcs_cap_wcs_m40_3p6V", "charged", "0.29480", "pos"): (72.3, 53.7, 5.86, 1.44, 331.4, 12.485),
    ("mos_sf_res_bcs_cap_bcs_m40_3p3V", "charged", "0.28420", "neg"): (60.3, 53.7, 7.98, 1.48, 437.6, 15.917),
    ("mos_sf_res_bcs_cap_bcs_m40_3p3V", "charged", "0.28420", "pos"): (60.3, 53.7, 8.07, 1.46, 436.4, 16.009),
    ("mos_sf_res_typ_cap_typ_27_3p3V", "charged", "0.28360", "neg"): (72.3, 57.7, 8.03, 2.08, 396.5, 20.973),
    ("mos_sf_res_typ_cap_typ_27_3p3V", "charged", "0.28360", "pos"): (72.3, 57.7, 7.96, 1.97, 394.8, 21.085),
    ("mos_sf_res_typ_cap_typ_m40_3p3V", "charged", "0.28760", "neg"): (68.3, 53.7, 6.89, 1.64, 358.8, 20.172),
    ("mos_sf_res_typ_cap_typ_m40_3p3V", "charged", "0.28760", "pos"): (68.3, 53.7, 6.93, 1.65, 358.3, 15.339),
    ("mos_sf_res_typ_cap_typ_m40_3p6V", "charged", "0.28960", "neg"): (64.3, 53.7, 6.34, 1.39, 393.1, 11.433),
    ("mos_sf_res_typ_cap_typ_m40_3p6V", "charged", "0.28960", "pos"): (64.3, 53.7, 6.5, 1.44, 392.3, 11.443),
    ("mos_sf_res_wcs_cap_wcs_27_3p3V", "charged", "0.28600", "neg"): (80.3, 53.7, 7.38, 2.13, 340.9, 20.904),
    ("mos_sf_res_wcs_cap_wcs_27_3p3V", "charged", "0.28600", "pos"): (80.3, 53.7, 7.54, 2.18, 339.2, 20.981),
    ("mos_sf_res_wcs_cap_wcs_27_3p6V", "charged", "0.28780", "neg"): (76.3, 53.7, 6.49, 1.84, 376.9, 14.693),
    ("mos_sf_res_wcs_cap_wcs_27_3p6V", "charged", "0.28780", "pos"): (76.3, 53.7, 6.55, 1.87, 376.0, 14.711),
    ("mos_sf_res_wcs_cap_wcs_m40_3p3V", "charged", "0.29080", "neg"): (76.3, 53.7, 6.77, 1.81, 305.7, 16.12),
    ("mos_sf_res_wcs_cap_wcs_m40_3p3V", "charged", "0.29080", "pos"): (76.3, 53.7, 6.84, 1.82, 305.6, 16.192),
    ("mos_sf_res_wcs_cap_wcs_m40_3p6V", "charged", "0.29310", "neg"): (72.3, 53.7, 6.81, 1.44, 334.5, 13.096),
    ("mos_sf_res_wcs_cap_wcs_m40_3p6V", "charged", "0.29310", "pos"): (72.3, 53.7, 6.55, 1.72, 334.1, 13.113),
    ("mos_ss_res_bcs_cap_bcs_m40_3p6V", "charged", "0.28500", "neg"): (56.3, 53.7, 7.61, 1.39, 481.4, 10.657),
    ("mos_ss_res_typ_cap_typ_27_3p6V", "charged", "0.28460", "neg"): (68.3, 53.7, 7.22, 1.74, 429.2, 13.764),
    ("mos_ss_res_typ_cap_typ_27_3p6V", "charged", "0.28460", "pos"): (68.3, 53.7, 7.27, 1.76, 427.4, 13.757),
    ("mos_ss_res_typ_cap_typ_m40_3p3V", "charged", "0.28670", "neg"): (68.3, 53.7, 8.09, 1.86, 361.5, 16.972),
    ("mos_ss_res_typ_cap_typ_m40_3p3V", "charged", "0.28670", "pos"): (68.3, 53.7, 8.09, 1.86, 360.9, 17.119),
    ("mos_ss_res_typ_cap_typ_m40_3p6V", "charged", "0.28860", "neg"): (64.3, 53.7, 7.18, 1.59, 398.2, 11.756),
    ("mos_ss_res_typ_cap_typ_m40_3p6V", "charged", "0.28860", "pos"): (64.3, 53.7, 7.28, 1.62, 397.5, 11.739),
    ("mos_ss_res_wcs_cap_wcs_27_3p6V", "charged", "0.28720", "neg"): (76.3, 53.7, 7.22, 2.06, 370.4, 15.113),
    ("mos_ss_res_wcs_cap_wcs_27_3p6V", "charged", "0.28720", "pos"): (76.3, 53.7, 6.97, 1.97, 368.4, 15.103),
    ("mos_ss_res_wcs_cap_wcs_m40_3p3V", "charged", "0.28980", "neg"): (76.3, 53.7, 7.86, 2.12, 310.9, 17.595),
    ("mos_ss_res_wcs_cap_wcs_m40_3p3V", "charged", "0.28980", "pos"): (76.3, 53.7, 7.88, 2.06, 310.1, 17.731),
    ("mos_ss_res_wcs_cap_wcs_m40_3p6V", "charged", "0.29200", "neg"): (72.3, 53.7, 7.27, 1.93, 340.7, 13.399),
    ("mos_ss_res_wcs_cap_wcs_m40_3p6V", "charged", "0.29200", "pos"): (72.3, 53.7, 7.11, 1.88, 340.8, 13.37),
    ("mos_tt_res_bcs_cap_bcs_m40_3p3V", "charged", "0.28480", "neg"): (56.3, 57.7, 9.2, 1.5, 431.4, 12.825),
    ("mos_tt_res_bcs_cap_bcs_m40_3p3V", "charged", "0.28480", "pos"): (60.3, 53.7, 5.87, 1.04, 430.0, 12.824),
    ("mos_tt_res_typ_cap_typ_27_3p3V", "charged", "0.28420", "neg"): (72.3, 53.7, 6.92, 1.66, 392.5, 17.131),
    ("mos_tt_res_typ_cap_typ_27_3p3V", "charged", "0.28420", "pos"): (72.3, 53.7, 6.75, 1.62, 390.6, 17.139),
    ("mos_tt_res_typ_cap_typ_m40_3p3V", "charged", "0.28840", "neg"): (68.3, 53.7, 6.28, 1.38, 353.7, 13.231),
    ("mos_tt_res_typ_cap_typ_m40_3p3V", "charged", "0.28840", "pos"): (68.3, 53.7, 6.2, 1.35, 353.1, 13.228),
}
R18_Z_EVIDENCE = {("pass", 0, "final VWIN margin insufficient"): 63, ("aborted", 0, "aborted"): 1}
R18_Z_CANDIDATE = {("pass", 1, R18_EXTREME): 62, ("pass", 0, "40 us decay bound unsupported on final rail"): 1,
                   ("aborted", 0, "aborted"): 1}
# (corner, start, width, sign, ...): the one completed copy the candidate refuses, for a resolved decay in us above
# the 40 us bound (REF leading); and the one that aborted in ngspice (FB leading) after the given number of driven cycles.
R18_Z_REFUSED = ("mos_ss_res_bcs_cap_bcs_m40_3p6V", "charged", "0.28500", "pos", 68.648)
R18_Z_ABORTED = ("mos_ff_res_wcs_cap_wcs_m40_3V", "charged", "0.29140", "neg", 225)
R18_Z_UNRUN = (102, 80, 43)    # widths the candidate screen lists without the aborted copy, their corners, rows forecast
R18_Z_PREFIX_CALLS = 249       # candidate calls on the 63 completed 3.5 MHz traces, with and without the guard
# What the reruns share with the earlier runs they repeat, by job letter: (set of the earlier runs, copies, end of
# the earlier runs in us, shared checkpoints, largest difference of their VWIN means in mV, smallest and largest new
# time of a completed copy in us).
R18_OVERLAP = {"z": ("sustained-grid3p5", 64, 81.1, 1213, 1.33, 24.9, 52.9),
               "x": ("sustained-grid50", 8, 48.1, 88, 0.0, 12.0, 20.0)}
R18_Z_FIRST_PREFIX_US = 92.3   # end of the earliest prefix that the candidate settles: past the repeated 81.1 us
R18_Z_REFUSED_EARLIER_TAU = 10.656     # resolved decay of the refused copy on its earlier 81.1 us run, in us
R18_Z_LATE_SPAN_MV = 0.646     # largest span of the checkpoint means over the last 40 us of a settled copy, in mV
R18_Z_CLASSES = {"cold other": 25, "cold res_wcs": 15, "other": 22}
# Prefix calls: (all, those that depend on the checkpoint-drift test by corner class, measured-extreme calls by class).
R18_DRIFT_PREFIX_CALLS = {"cold other": 172, "cold res_wcs": 236, "other": 1253}
# Calls that the grid's prefix check gains over RECORD-017, by frequency, corner class and call.
R18_PREFIX_GAINED = {("5e+07", "other", "checkpoint-drift bounded call confirmed over 40 us"): 4,
                     ("5e+07", "cold other", "checkpoint-drift bounded call confirmed over 40 us"): 3,
                     ("5e+07", "cold other", "bounded call confirmed over 40 us"): 2}
R18_PREFIX = {
    "prefix_check.csv": (31041, R18_DRIFT_PREFIX_CALLS, {}),
    "prefix_check_measured_extreme.csv": (32027, R18_DRIFT_PREFIX_CALLS,
                                          {"cold other": 393, "cold res_wcs": 181, "other": 412}),
    "prefix_check_measured_extreme_no_guard.csv": (32674, R18_DRIFT_PREFIX_CALLS,
                                                   {"cold other": 583, "cold res_wcs": 262, "other": 823}),
}
# Margin screens: (cycle-flat checkpoints that precede a rail change, closest of them in V, checkpoints that pass).
R18_SCREENS = {"margin_screen.csv": (65, -0.0592, 22558), "margin_screen_measured_extreme.csv": (65, -0.0362, 27487)}
# Continuation screens of the checkpoints through RECORD-018: (open copies, widths, corners, rows passing, if confirmed).
R18_SCREEN = {"3.5e+06": (23, 13, 13, 0), "2.44e+07": (14, 9, 8, 0), "5e+07": (106, 56, 41, 0)}
R18_SCREEN_CANDIDATE = {"3.5e+06": (201, 103, 81, 44), "2.44e+07": (8, 5, 4, 1), "5e+07": (117, 62, 44, 4)}

# RECORD-019 counts, from the committed corners/sustained-r19 tables.
R19_PASSES = {"2.44e+07": 136, "5e+07": 151}
R19_CANDIDATE_PASSES = {"3.5e+06": 87, "2.44e+07": 153, "5e+07": 151}
R19_CEILING = (("0.36790", {"mos_fs_res_wcs_cap_wcs_m40_3p6V"}), ("0.36320", {"mos_tt_res_wcs_cap_wcs_m40_3p6V"}))
R19_DRIVEN_CYCLES = 177829
# Job: (f_ref, deck timeout in s, Gear integration).
R19_JOBS = {"y00": (3.5e6, 850, True), "y01": (3.5e6, 850, True), "y02": (3.5e6, 850, True), "y03": (3.5e6, 850, True),
            "n35": (3.5e6, 1700, True), "n50": (50e6, 3400, True), "t35": (3.5e6, 1700, False),
            "m35": (3.5e6, 1100, False)}
# (calls, measured-extreme calls) of each prefix check.
R19_PREFIX = {"prefix_check.csv": (32895, 0), "prefix_check_measured_extreme.csv": (34630, 1735), "prefix_check_measured_extreme_no_guard.csv": (36648, 3788)}
R19_LEAVING_CHECKPOINTS = 65
# RECORD-020: passes of the grid and of the same checkpoints without the enclosure call.
R20_PASSES = Counter({"3.5e+06": 198, "2.44e+07": 166, "5e+07": 160})
R20_PASSES_WITHOUT = Counter({"2.44e+07": 138, "5e+07": 152})
R20_CONTROLS = (60, 59)                 # planned, completed
R20_PREFIX_CALLS = 76423
R20_ENCLOSURES = Counter({"encloses": 723, "copies still apart": 29, "inside start did not move away": 4,
                          "per-cycle continuation unavailable": 4, "no completed far copy": 1})
R20_TRAPEZOIDAL = {"a35r", "a24", "c50t", "e24a"}


def state_of(g, rule="bounded"):
    return t.copy_state(g, "x", 3.3, VTH, 0.2, 50e6, rule, 4e-5)


def graded(rows, delay=DELAY):
    return next(dict(zip(t.TRIPS, r)) for r in t.grade_trips(rows, delay) if r[0] == TAG and r[7] == "pos")


class Grading(unittest.TestCase):
    def ladder(self, a_hi=0.18, d_lo=0.27):
        return [row(0.172, "discharged", "IN"), row(a_hi, "discharged", "OUT"),
                row(d_lo, "charged", "IN"), row(d_lo + 0.008, "charged", "OUT")]

    def test_pass(self):
        self.assertEqual(graded(self.ladder())["verdict"], "pass")

    def test_hysteresis_unresolved_when_brackets_are_close(self):
        g = graded(self.ladder(a_hi=0.195, d_lo=0.24))       # 0.9 ns apart, limit 1.0 ns
        self.assertEqual((g["hys_ok"], g["verdict"]), ("unresolved", "unresolved"))

    def test_out_of_band_is_a_miss(self):
        rows = [row(0.12, "discharged", "IN"), row(0.18, "discharged", "OUT"),
                row(0.38, "charged", "IN"), row(0.42, "charged", "OUT")]
        self.assertEqual(graded(rows)["d_grade"], "miss")

    def test_drifting_point_does_not_bracket(self):
        rows = self.ladder()
        rows[1] = row(0.18, "discharged", "OUT", settled=0)
        g = graded(rows)
        self.assertEqual((g["a_grade"], g["verdict"]), ("unresolved", "unresolved"))
        self.assertIn("drifting", g["note"])

    def test_a_start_with_no_settled_point_is_missing(self):
        self.assertEqual(graded(self.ladder()[2:])["verdict"], "missing")

    def test_drift_toward_the_flip_is_not_settled(self):
        g = {"x_lock_min": 0.0, "x_lock_max": 0.01, "x_vwin1": 2.0, "x_vwin2": 1.9}
        self.assertEqual(state_of(g), ("IN", 0))
        g.update(x_vwin2=2.1)
        self.assertEqual(state_of(g), ("IN", 1))

    def test_stable_rail_with_zero_drift_is_settled(self):
        out = {"x_lock_min": 3.29, "x_lock_max": 3.3, "x_vwin1": 0.032, "x_vwin2": 0.032}
        self.assertEqual(state_of(out), ("OUT", 1))
        self.assertEqual(state_of(out, "drift-sign"), ("OUT", 0))
        locked = {"x_lock_min": 0.0, "x_lock_max": 0.01, "x_vwin1": 2.9, "x_vwin2": 2.9}
        self.assertEqual(state_of(locked), ("IN", 1))

    def test_clean_rail_that_can_still_cross_is_not_settled(self):
        # LOCK is clean, but VWIN creeps toward the rising threshold fast enough to reach it
        g = {"x_lock_min": 3.29, "x_lock_max": 3.3, "x_vwin1": 1.6, "x_vwin2": 1.601}
        self.assertEqual(state_of(g), ("OUT", 0))
        g = {"x_lock_min": 0.0, "x_lock_max": 0.01, "x_vwin1": 1.6, "x_vwin2": 1.599}
        self.assertEqual(state_of(g), ("IN", 0))

    def test_ambiguous_late_transition_is_unresolved(self):
        # resting just short of the threshold: inside the travel bound plus ripple and guard
        g = {"x_lock_min": 3.29, "x_lock_max": 3.3, "x_vwin1": 1.8, "x_vwin2": 1.8}
        self.assertEqual(state_of(g), ("OUT", 0))
        # both rails seen in one window
        self.assertEqual(state_of(dict(g, x_lock_min=0.0)), ("TOG", 0))

    def test_wide_bracket_cannot_pass_but_can_miss(self):
        rows = self.ladder()
        rows[0] = row(0.12, "discharged", "IN")
        g = graded(rows)
        self.assertEqual(g["verdict"], "unresolved")
        self.assertIn("bracket wider", g["note"])
        rows[2:] = [row(0.38, "charged", "IN"), row(0.42, "charged", "OUT")]
        self.assertEqual(graded(rows)["verdict"], "miss")

    def test_bracket_limit_is_exact_at_recorded_precision(self):
        self.assertEqual(graded(self.ladder(a_hi=0.18200))["verdict"], "pass")      # 0.01000 T wide
        g = graded(self.ladder(a_hi=0.18201))                                       # 0.01001 T wide
        self.assertEqual(g["verdict"], "unresolved")
        self.assertIn("bracket wider", g["note"])

    def test_ripple_uses_the_smallest_modeled_window_capacitance(self):
        # margin 171.200 mV: travel plus ripple plus guard is 169.388 mV at 6 pF, 171.225 mV at cap_bcs -40 C
        self.assertLessEqual(t.C_WIN_MIN, 5.480627e-12)
        frac, fref, fall = 0.15510, 50e6, 1.3
        v2 = fall + 0.171200
        travel = t.DRIFT_RES * t.TAU_MAX * fref / 2
        i_max = 37.5e-6
        self.assertGreater(v2 - fall, travel + i_max * frac / fref / 6e-12 + t.GUARD)
        g = {"x_lock_min": 0.0, "x_lock_max": 0.01, "x_vwin1": v2, "x_vwin2": v2}
        self.assertEqual(t.copy_state(g, "x", 3.0, (1.9, fall), frac, fref, i_max=i_max), ("IN", 0))

    def test_ripple_uses_the_measured_corner_current(self):
        # fs/bcs 125 C 3.6 V: 46.758 uA at VWIN = 1.632 V; 37.5 uA (25 x 1.5) accepted this point
        tag = "mos_fs_res_bcs_cap_bcs_125_3p6V"
        imax = t.load_imax()
        self.assertEqual(set(imax), {t.d.tag_of(c) for c in t.corners()})
        self.assertGreaterEqual(imax[tag], 46.758e-6)
        g = {"x_lock_min": 0.0, "x_lock_max": 0.01, "x_vwin1": 1.5, "x_vwin2": 1.5}
        frac, fref, fall = 0.2617, 50e6, 1.5 - 0.19377
        self.assertEqual(t.copy_state(g, "x", 3.6, (1.9, fall), frac, fref, i_max=37.5e-6), ("IN", 1))
        self.assertEqual(t.copy_state(g, "x", 3.6, (1.9, fall), frac, fref, i_max=imax[tag]), ("IN", 0))

    def test_flipped_pfd_pulse_cannot_bound_a_trip(self):
        rows = self.ladder()
        drive = [float(r[t.RAW.index("tau_frac")]) for r in rows]
        def grade(drv):
            return next(dict(zip(t.TRIPS, r)) for r in t.grade_trips(rows, DELAY, drive=drv)
                        if r[0] == TAG and r[7] == "pos")
        self.assertEqual(grade(drive)["verdict"], "pass")
        g = grade([drive[0], 1 - 0.18, *drive[2:]])
        self.assertEqual((g["a_hi_frac"], g["verdict"]), ("NA", "unresolved"))
        self.assertIn("PFD drive failed", g["note"])
        g = grade([drive[0], None, *drive[2:]])
        self.assertEqual(g["verdict"], "unresolved")
        self.assertIn("PFD drive unchecked", g["note"])

    def test_pfd_deck_measures_the_delivered_pulse(self):
        net = t.SNAPSHOT.read_text()
        cor = next(iter(t.corners()))
        self.assertIn("meas tran na_err avg v(xna.err)", t.ladder_deck(cor, 0.2, 50e6, net, "a", 2e-6, "pfd"))
        self.assertNotIn("na_err", t.ladder_deck(cor, 0.2, 50e6, net, "a", 2e-6))

    def test_ns_edges_keep_the_grading_precision(self):
        row_ = ["NA"] * len(t.TRIPS)
        row_[t.TRIPS.index("fref_hz")] = "5e+07"
        row_[t.TRIPS.index("a_hi_frac")] = "0.18201"
        self.assertEqual(t.bracket_ns(row_)[1], "3.6402")

    def test_committed_50mhz_widths_come_from_the_placement_estimates(self):
        corners = t.HERE.parent / "corners"
        est = t.load_est(*(corners / ("balance_estimate_err_%s.csv" % n) for n in ("partial", "remaining")))
        placed = {(tag, start, "%.5f" % frac) for tag, start, frac, _, _ in
                  t.near_points(est, 50e6, [-0.01, 0.0, 0.01], 14e-6)}
        with (corners / "ladder_raw_pfd_50mhz_near.csv").open() as fh:
            run = {(r["corner_tag"], "d" if r["start"] == "charged" else "a",
                    r["tau_frac"]) for r in csv.DictReader(fh)}
        self.assertEqual(len(run), 243)
        self.assertLessEqual(run, placed)

    def test_longer_drifting_conflict_removes_old_bound_in_either_order(self):
        rows = self.ladder() + [row(0.18, "discharged", "IN", settled=0, stop="4e-5")]
        for runs in (rows, rows[::-1]):
            g = graded(runs)
            self.assertEqual((g["a_hi_frac"], g["verdict"]), ("NA", "unresolved"))
            self.assertIn("conflicting", g["note"])
            self.assertIn("drifting", g["note"])

    def test_opposing_settled_rails_cannot_tighten_either_edge(self):
        for longer, shorter in (("OUT", "IN"), ("IN", "OUT")):
            rows = self.ladder() + [row(.175, "discharged", shorter),
                                    row(.175, "discharged", longer, stop="4e-5")]
            for reverse in (False, True):
                with self.subTest(longer=longer, reverse=reverse):
                    g = graded(rows[::-1] if reverse else rows)
                    self.assertEqual((g["a_lo_frac"], g["a_hi_frac"], g["sep_lo_ns"]), ("0.1720", "0.1800", "1.8"))
                    self.assertEqual(g["verdict"], "unresolved")
                    self.assertIn("discharged 0.17500: conflicting states", g["note"])

    def test_longer_successful_run_supersedes_drift_and_ignores_aborted_retry(self):
        runs = [row(0.18, "discharged", "OUT", settled=0, stop="1e-5"),
                row(0.18, "discharged", "NA", settled=0, stop="4e-5", status="aborted")]
        self.assertEqual(graded(self.ladder() + runs)["verdict"], "pass")

    def test_single_mixed_window_is_not_yet_chatter(self):
        g = graded(self.ladder() + [row(0.18, "discharged", "TOG", settled=0, stop="4e-5")])
        self.assertEqual((g["steady"], g["verdict"]), ("unresolved", "unresolved"))
        self.assertIn("needs a longer run", g["note"])

    def test_longer_stable_run_resolves_transient_and_keeps_history(self):
        rows = self.ladder()
        rows[0] = row(0.172, "discharged", "TOG", settled=0, stop="1e-5")
        g = graded(rows + [row(0.172, "discharged", "IN", stop="4e-5")])
        self.assertEqual((g["steady"], g["verdict"]), (1, "pass"))
        self.assertIn("earlier TOG resolved", g["note"])

    def test_mixed_windows_at_two_durations_are_chatter(self):
        runs = [row(0.18, "discharged", "TOG", settled=0, stop=s) for s in ("1e-5", "4e-5")]
        g = graded(self.ladder() + runs)
        self.assertEqual((g["steady"], g["verdict"]), (0, "miss"))

    def test_ideal_pulse_screen_cannot_qualify(self):
        rows = [r[:-1] + ["ideal"] for r in self.ladder()]
        g = graded(rows)
        self.assertEqual((g["a_grade"], g["method"], g["verdict"]), ("pass", "IDEAL_SCREEN", "unresolved"))
        g = graded(rows + self.ladder())
        self.assertEqual((g["method"], g["verdict"]), ("PFD_LADDER", "pass"))

    def test_pfd_ladder_deck_drives_ref_and_fb(self):
        net = t.SNAPSHOT.read_text()
        for start, copies in (("a", ("pa", "na")), ("d", ("pb", "nb"))):
            deck = t.ladder_deck(t.corners()[0], 0.2, 50e6, net, start, 2e-5, "pfd")
            for c in copies:
                self.assertIn("Xp%s %s_ref %s_fb %s_up %s_dn vdd 0 pfd" % (c, c, c, c, c), deck)
                self.assertNotIn("\nV%s_up " % c, deck)
            self.assertEqual(deck.count(".subckt inv_hv "), 1)

    def test_explicit_clock_edges_match_the_pulse_source(self):
        T, offset = 1 / 3.5e6, 0.3 / 3.5e6
        lines = t.pfd_clock("fb", 3.6, T, offset, 4*T, True)
        self.assertEqual(lines[0], "Vfb fb 0 pwl(0 0")
        self.assertEqual(len(lines), 5)
        for cycle, line in enumerate(lines[1:], 1):
            data = list(map(float, line.strip("+) ").split()))
            self.assertEqual(data[1::2], [0, 3.6, 3.6, 0])
            rise, high, fall, low = data[::2]
            for actual, expected in ((rise, cycle*T + offset), (high-rise, 100e-12),
                                     (fall-high, T/4), (low-fall, 100e-12)):
                self.assertAlmostEqual(actual, expected, delta=1e-20)

    def test_native_trace_uses_the_driven_pfd_polarity(self):
        net = t.SNAPSHOT.read_text()
        for start, (pos, neg) in ((s, v[1]) for s, v in t.STARTS.items()):
            deck = t.ladder_deck(t.corners()[0], 0.2, 3.5e6, net, start, 10e-6, "pfd", trace=True)
            self.assertIn(f"let {pos}_drive = (v({pos}_up) - v({pos}_dn))", deck)
            self.assertIn(f"let {neg}_drive = (v({neg}_dn) - v({neg}_up))", deck)
            self.assertIn(f"wrdata trace.tsv v(x{pos}.err) {pos}_drive", deck)
        with self.assertRaisesRegex(ValueError, "requires PFD"):
            t.ladder_deck(t.corners()[0], 0.2, 3.5e6, net, "a", 10e-6, trace=True)

    def test_corner_shard_keeps_all_widths_and_both_starts(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            work = Path(tmp)
            tags = [t.d.tag_of(c) for c in t.corners()[:3]]
            points = work / "points.csv"
            with points.open("w") as fh:
                csv.writer(fh).writerows((tag, start, frac, 50e6, 2e-5) for start in ("a", "d")
                                         for tag in tags for frac in (.17, .18))
            args = argparse.Namespace(work=work, fref=50e6, netlist=t.SNAPSHOT, points=points,
                                      shard="1/2", shard_by_corner=True, split_signs=False, legacy_starts=False, timeout=3600,
                                      stim="pfd", trace=True, trtol=1, gear=False, pwl=False)
            t.cmd_ladder_build(args)
            request = json.loads((work / "request/request.json").read_text())
            self.assertEqual(request["options"]["timeout_s"], 3600)
            units = request["decks"]
            self.assertEqual(len(units), 4)
            self.assertTrue(all(u["id"].startswith(tags[1] + "_") and u["outputs"] == ["trace.tsv"]
                                for u in units))

    def test_isolated_polarities_keep_the_same_driver_and_initial_condition(self):
        cor = t.corners()[0]
        for start, pair in t.STARTS.items():
            both = t.ladder_deck(cor, .17, 50e6, t.SNAPSHOT.read_text(), start, 4e-6, "pfd", trace=True)
            for sign, c, other in (("pos", *pair[1]), ("neg", *pair[1][::-1])):
                deck = t.ladder_deck(cor, .17, 50e6, t.SNAPSHOT.read_text(), start, 4e-6, "pfd",
                                     trace=True, sign=sign)
                for line in both.splitlines():
                    if line.startswith((f"V{c}_", f"Xp{c} ", f"X{c} ", f".ic v({c}_up)")):
                        self.assertIn(line, deck.splitlines())
                self.assertIn(f".ic v(x{c}.vwin)={t.start_v(start, cor[4]):g}\n", deck)
                self.assertNotIn(f"Xp{other} ", deck)
                self.assertNotIn(f"{other}_drive", deck)
                self.assertEqual(t.point_copies(start, sign), [c])

    def test_result_must_come_from_the_request_deck(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            work = Path(tmp)
            args = argparse.Namespace(work=work, netlist=t.SNAPSHOT, out=work / "delays.csv")
            with patch.object(t, "corners", return_value=t.corners()[:1]):
                t.cmd_delay_build(args)
                uid = t.d.tag_of(t.corners()[0])
                out = work / "out" / uid
                out.mkdir(parents=True)
                (out / "stdout.txt").write_text("t_bare = 3e-9\n")
                with self.assertRaisesRegex(ValueError, "not produced by the request deck"):
                    t.cmd_delay_reduce(args)

                def delay_output(bare):
                    values = {"t_bare": bare, "t_loaded": 4e-9, "t_xor": 1e-10, "w_err": 14e-9}
                    lines = [t.request_stamp(work, uid)]
                    lines.extend(f"{name} = {value} targ= 5e-9 trig= 1e-9" for name, value in values.items())
                    return "\n".join(lines)

                (out / "stdout.txt").write_text(delay_output(4e-9))
                retry = work / "retry/out" / uid
                retry.mkdir(parents=True)
                (retry / "stdout.txt").write_text("simulation aborted")
                with self.assertRaisesRegex(ValueError, "not produced by the request deck"):
                    t.cmd_delay_reduce(args)
                (out / "stderr.txt").write_text("simulation aborted")
                (retry / "stdout.txt").write_text(delay_output(3e-9))
                t.cmd_delay_reduce(args)
                with args.out.open() as fh:
                    self.assertEqual(float(next(csv.DictReader(fh))["t_bare_s"]), 3e-9)
                with self.assertRaisesRegex(ValueError, "earlier results"):
                    t.cmd_delay_build(args)

    def test_ladder_and_err_use_the_same_attempt(self):
        def save(unit, kind, value, stamp):
            unit.mkdir(parents=True)
            if kind == "missing":
                (unit / "stderr.txt").write_text("simulation aborted")
                return
            lines = [stamp]
            for c in ("pa", "na"):
                lines += [
                    f"{c}_vwin1 = {value} from= 1 to= 2",
                    f"{c}_vwin2 = {value} from= 2 to= 3",
                    f"{c}_lock_min = 0 at= 3",
                    f"{c}_lock_max = 0 at= 3",
                ]
            if kind == "incomplete":
                lines.pop()  # negative copy lacks a rail measurement
            lines.append(f"pa_err = {value}")
            if kind != "missing_err":
                lines.append(f"na_err = {value / 2}")
            if kind == "stdout_abort":
                lines.append("Simulation  aborted")
            if kind == "stderr_abort":
                (unit / "stderr.txt").write_text("warning")
                (unit / "stderr.bin").write_text("Timestep too small")
            if kind == "binary":
                (unit / "stdout.txt").write_text(stamp + "\nsimulation aborted")
            filename = "stdout.bin" if kind == "binary" else "stdout.txt"
            (unit / filename).write_text("\n".join(lines))

        complete = ("complete", "missing_err", "binary")
        cases = complete + ("missing", "incomplete", "stdout_abort", "stderr_abort")
        meta = {"u": {"start": "a", "windows": [1, 2, 3], "corner": t.corners()[0]}}
        vsup = meta["u"]["corner"][4]
        for primary, retry in product(cases, repeat=2):
            with self.subTest(primary=primary, retry=retry), tempfile.TemporaryDirectory() as tmp:
                work = Path(tmp)
                (work / "meta.json").write_text(json.dumps(meta))
                t.d.write_request(work, [("u", t.stamp("test\n.control\nrun\n.endc\n.end\n"))], 60)
                stamp = t.request_stamp(work, "u")
                save(work / "out/u", primary, 1, stamp)
                save(work / "retry/out/u", retry, 2, stamp)
                measures = t.d.signl_measures(work, "u", 1, 2, 3, ["pa", "na"])
                duties = t.drive_duties(work)
                if primary not in complete and retry not in complete:
                    self.assertIsNone(measures)
                    self.assertEqual(duties, {})
                    first = retry if primary == "missing" else primary
                    self.assertEqual(t.d.unit_status(work, "u"), "aborted" if first.endswith("_abort") else first)
                    continue
                selected, value = (primary, 1) if primary in complete else (retry, 2)
                self.assertEqual((measures["pa_vwin1"], measures["na_vwin2"]), (value, value))
                expected = {("u", "pos"): value / vsup}
                if selected != "missing_err":
                    expected["u", "neg"] = value / 2 / vsup
                self.assertEqual(duties, expected)

    LIVE = next(c for c in t.corners() if t.d.tag_of(c) == "mos_ff_res_wcs_cap_wcs_m40_3p6V")

    def live_work(self, work, a_hi):
        """Work directory of four PFD decks whose saved outputs bracket both trips.
        -> ID of the unit at the upper assertion width a_hi"""
        fref, tag, units, meta = 3.5e6, t.d.tag_of(self.LIVE), [], {}
        tstop = 74 / fref
        for start, frac in (("a", 0.1779), ("a", a_hi), ("d", 0.27), ("d", 0.278)):
            uid = t.ladder_id(tag, fref, start, frac, "both")
            units.append((uid, t.stamp("test\n.control\nrun\n.endc\n.end\n")))
            meta[uid] = {"corner": list(self.LIVE), "fref": fref, "frac": frac, "start": start, "tstop": tstop,
                         "stim": "pfd", "windows": list(t.d.signl_windows(tstop, fref))}
        t.d.write_request(work, units, 60)
        (work / "meta.json").write_text(json.dumps(meta))
        (work / "dut.json").write_text(json.dumps({"sha256": t.hashlib.sha256(t.SNAPSHOT.read_bytes()).hexdigest()}))
        for uid, state in zip(meta, ("IN", "OUT", "IN", "OUT")):
            self.live_output(work, uid, state, meta[uid]["frac"])
        return list(meta)[1]

    def live_output(self, work, uid, state, duty, run="out", complete=True):
        """Save one settled output. duty is the positive copy's ERR reading, None to omit it."""
        m = json.loads((work / "meta.json").read_text())[uid]
        t1, t2, t3 = m["windows"]
        v1, v2, low, high = {"IN": (2.5, 2.6, 0, 0.01), "OUT": (0.5, 0.4, 3.59, 3.6)}[state]
        lines = [t.request_stamp(work, uid)]
        for c in t.point_copies(m["start"]):
            lines += [f"{c}_vwin1 = {v1} from= {t1!r} to= {t2!r}", f"{c}_vwin2 = {v2} from= {t2!r} to= {t3!r}",
                      f"{c}_lock_min = {low} at= {t3!r}", f"{c}_lock_max = {high} at= {t3!r}"]
            reading = duty if c[0] == "p" else m["frac"]
            if reading is not None:
                lines.append(f"{c}_err = {reading * self.LIVE[4]!r}")
        unit = work / run / uid
        unit.mkdir(parents=True, exist_ok=True)
        (unit / "stdout.txt").write_text("\n".join(lines if complete else lines[:2]) + "\n")

    def live_reduce(self, tmp, works):
        """-> (positive-sign trip, raw rows by (unit, sign), widths on the retry list)"""
        args = argparse.Namespace(cmd="ladder-reduce", raw=tmp / "raw.csv", out=tmp / "trips.csv", work=works,
                                  delay=t.HERE.parent / "corners/delay_candidate_135.csv", freq=[3.5e6],
                                  rule="bounded", retry_points=tmp / "retry.csv")
        with contextlib.redirect_stdout(io.StringIO()):
            t.cmd_ladder_reduce(args)
        with args.out.open() as fh:
            trip = next(r for r in csv.DictReader(fh)
                        if r["sign"] == "pos" and r["corner_tag"] == t.d.tag_of(self.LIVE))
        with args.raw.open() as fh:
            reader = csv.DictReader(fh)
            self.assertEqual(reader.fieldnames, t.RAW)
            raw = {(r["unit_id"], r["sign"]): r for r in reader}
        with args.retry_points.open() as fh:
            return trip, raw, [r[2] for r in csv.reader(fh)]

    def test_live_grade_never_borrows_an_archived_duty(self):
        with tempfile.TemporaryDirectory() as folder:
            tmp, work = Path(folder), Path(folder) / "work"
            uid = self.live_work(work, 0.1859)
            archive = t.load_drive()
            self.assertTrue(t.drive_ok(archive[uid, "pos"], 0.1859))
            g, _, retry = self.live_reduce(tmp, [work])
            self.assertEqual((g["a_hi_frac"], g["verdict"], retry), ("0.18590", "pass", []))
            self.live_output(work, uid, "OUT", None)
            g, _, _ = self.live_reduce(tmp, [work])
            self.assertEqual(g["verdict"], "unresolved")
            self.assertIn("PFD drive unchecked", g["note"])

            # Raw tables hold no duty, so replaying one still uses the archive.
            others = {(r, "pos"): m["frac"] for r, m in json.loads((work / "meta.json").read_text()).items() if r != uid}
            args = argparse.Namespace(cmd="replay", raw=tmp / "raw.csv", out=tmp / "replay.csv", repeats=[],
                                      delay=t.HERE.parent / "corners/delay_candidate_135.csv", freq=[3.5e6],
                                      retry_points=None)
            with patch.object(t, "load_drive", return_value={**archive, **others}), \
                    contextlib.redirect_stdout(io.StringIO()):
                t.cmd_ladder_reduce(args)
            with args.out.open() as fh:
                g = next(r for r in csv.DictReader(fh)
                         if r["sign"] == "pos" and r["corner_tag"] == t.d.tag_of(self.LIVE))
            self.assertEqual(g["verdict"], "pass")

    def test_primary_that_finishes_after_the_retry_was_read_cannot_supply_its_duty(self):
        with tempfile.TemporaryDirectory() as folder:
            tmp, work = Path(folder), Path(folder) / "work"
            uid = self.live_work(work, 0.1858)
            self.live_output(work, uid, "OUT", None, complete=False)
            self.live_output(work, uid, "OUT", None, run="retry/out")
            select = t.d.signl_attempt

            def select_then_finish(w, unit, *windows):
                selected = select(w, unit, *windows)
                if unit == uid:
                    self.live_output(work, uid, "IN", 0.1858)
                return selected

            with patch.object(t.d, "signl_attempt", select_then_finish):
                g, raw, _ = self.live_reduce(tmp, [work])
            self.assertEqual(raw[uid, "pos"]["state"], "OUT")
            self.assertEqual((g["a_hi_frac"], g["verdict"]), ("0.18580", "unresolved"))
            self.assertIn("PFD drive unchecked", g["note"])
            # Once the primary is complete, its own state and duty grade together.
            g, raw, _ = self.live_reduce(tmp, [work])
            self.assertEqual((raw[uid, "pos"]["state"], g["a_hi_frac"], g["verdict"]), ("IN", "NA", "unresolved"))
            self.assertNotIn("PFD drive unchecked", g["note"])

    def test_repeated_unit_keeps_the_duty_of_each_work_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder)
            works = [tmp / "first", tmp / "second"]
            uid, _ = [self.live_work(work, 0.1858) for work in works]
            g, _, retry = self.live_reduce(tmp, works)
            self.assertEqual((g["verdict"], retry), ("pass", []))
            self.live_output(works[0], uid, "OUT", 1 - 0.1858)
            for order in (works, works[::-1]):
                g, _, retry = self.live_reduce(tmp, order)
                self.assertEqual((g["a_hi_frac"], g["verdict"], retry), ("0.18580", "unresolved", ["0.18580"]))
                self.assertIn("PFD drive failed, excluded", g["note"])

    def test_balance_needs_full_windows_and_no_abort(self):
        lines = ["vthp = 2.0", "vthm = 1.0"]
        for fref in t.FREFS:
            t1, t2 = t.bal_window(fref)
            lines += ["i_%s_%s_%d = 1e-6 from= %r to= %r" % (t.FL[fref].lower(), st, k, t1, t2)
                      for st in "ar" for k in (0, 1)]
        good = "\n".join(lines) + "\n"
        short = "\n".join(lines[:2] + [x.split(" from=")[0] + " from= 1e-9 to= 2e-9" for x in lines[2:]]) + "\n"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out" / "u"
            out.mkdir(parents=True)
            for text, stderr, ok in ((good, "", True), (short, "", False), (good, "simulation aborted", False)):
                (out / "stdout.txt").write_text(text)
                (out / "stderr.txt").write_text(stderr)
                self.assertEqual(t.bal_measures(tmp, "u") is not None, ok)
            retry = Path(tmp) / "retry/out/u"
            retry.mkdir(parents=True)
            (retry / "stdout.bin").write_text(good.replace("vthp = 2.0", "vthp = 2.1"))
            for text, stderr in ((short, ""), (good, "simulation aborted")):
                (out / "stdout.txt").write_text(text)
                (out / "stderr.txt").write_text(stderr)
                self.assertEqual(t.bal_measures(tmp, "u")["vthp"], 2.1)

    def test_balance_window_end_may_overshoot_by_one_step_only(self):
        t1, t2 = t.bal_window(50e6)
        for end, ok in ((t2 + 0.5 * t.BAL_STEP, True), (t2 + 2 * t.BAL_STEP, False),
                        (t2 - 0.5 * t.BAL_STEP, False)):
            got = t.d.parse_measures("i = 1e-6 from= %r to= %r\n" % (t1, end), t1, t2, {"i"}, set(),
                                     end_overshoot=t.BAL_STEP)
            self.assertEqual(got is not None, ok)

    def test_same_duration_disagreement_is_unresolved(self):
        g = graded(self.ladder() + [row(0.18, "discharged", "IN")])
        self.assertEqual((g["a_hi_frac"], g["verdict"]), ("NA", "unresolved"))
        self.assertIn("conflicting", g["note"])

    def test_missing_corner_sign_and_entire_frequency(self):
        trips = t.grade_trips(self.ladder(), DELAY, [50e6, 24.4e6])
        grades = {(float(r[6]), r[0], r[7]): r[-2] for r in trips}
        self.assertEqual(len(grades), 540)
        self.assertEqual(grades.pop((50e6, TAG, "pos")), "pass")
        self.assertEqual(set(grades.values()), {"missing"})

    def test_absent_or_invalid_delay_preserves_bands(self):
        for delay in ({}, {TAG: {"t_bare_s": "NA", "t_loaded_s": "NA", "floor": "NA"}},
                      {TAG: dict(DELAY[TAG], t_loaded_s="NA")}):
            g = graded(self.ladder(), delay)
            self.assertEqual((g["a_grade"], g["d_grade"]), ("pass", "pass"))
            self.assertEqual((g["floor"], g["sep_limit_ns"], g["hys_ok"]), ("NA", "NA", "NA"))
            self.assertEqual(g["verdict"], "unresolved")
            self.assertIn("delay", g["note"])

    def test_empty_request_with_known_frequency(self):
        trips = t.grade_trips([], {}, [50e6])
        self.assertEqual(len(trips), 270)
        self.assertTrue(all(r[-2] == "missing" for r in trips))

    def test_replay_ignores_obsolete_settled_bits(self):
        rows = self.ladder()
        for r in rows:
            r[6] = 3.3
            r[12:16] = (2.5, 2.6, 0, 0.01) if r[16] == "IN" else (0.5, 0.4, 3.29, 3.3)
        rows[1][12:14] = (1.6, 1.601)
        with tempfile.TemporaryDirectory() as folder:
            raw, out = Path(folder) / "raw.csv", Path(folder) / "trips.csv"
            t.r3.write_csv(raw, t.RAW, rows)
            args = argparse.Namespace(raw=raw, out=out, delay=None, cmd="replay", freq=[50e6],
                                      repeats=[], retry_points=None)
            with patch("builtins.print"):
                t.cmd_ladder_reduce(args)
            with out.open() as fh:
                g = next(r for r in csv.DictReader(fh) if r["sign"] == "pos" and r["corner_tag"] == TAG)
            self.assertEqual(g["a_hi_frac"], "NA")
            self.assertIn("drifting", g["note"])

    def test_retry_uses_longest_run_and_schedules_both_signs_together(self):
        rows = [row(0.18, "discharged", "OUT", settled=0, stop="4e-5")]
        neg = rows[0].copy()
        neg[10] = "neg"
        self.assertEqual(list(t.retry_points(rows + [neg] + self.ladder()[1:2], [0.18] * 3)),
                         [(TAG, "a", "0.18000", "5e+07", 8e-5)])

    def test_candidate_delay_build_and_missing_results(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            work = Path(tmp)
            delay = work / "delays.csv"
            args = argparse.Namespace(work=work, netlist=t.SNAPSHOT, out=delay)
            with patch.object(t, "corners", return_value=t.corners()[:1]):
                t.cmd_delay_build(args)
            deck = next((work / "request").glob("*.sp")).read_text()
            self.assertIn("Xp ref fb up dn vdd 0 pfd", deck)
            self.assertIn("Xd up dn lkd vdd 0 lock_detector_ratio", deck)
            self.assertIn("XNW ERR ERRD", deck)
            self.assertIn("XMSA VWIN ERR", deck)
            self.assertIn("meas tran t_loaded trig v(xd.err)", deck)
            self.assertEqual(deck.count(".subckt inv_hv "), 1)
            t.cmd_delay_reduce(args)
            with delay.open() as fh:
                dv = next(csv.DictReader(fh))
            self.assertEqual(dv["loaded_minus_bare_s"], "NA")
            self.assertEqual(dv["dut_sha256"], t.hashlib.sha256(t.SNAPSHOT.read_bytes()).hexdigest())

    def test_historical_delay_cannot_certify_candidate(self):
        args = argparse.Namespace(delay=t.OLD.parent / "corners/fullpvt_delay.csv")
        with self.assertRaisesRegex(ValueError, "delay-reduce"):
            t.cmd_ladder_reduce(args)


class SustainedTrace(unittest.TestCase):
    def blocks(self, n=16, tau_us=12, voltage=None, rail=None, width=.18, start="discharged"):
        freq, stride = 3.5e6, 14
        if voltage is None:
            def voltage(cycle):
                return .95 - .32 * math.exp(-cycle / freq / (tau_us * 1e-6))
        levels = {"I": (.00, .01), "O": (3.25, 3.30), "T": (.01, 3.30)}
        rows = []
        for first in range(1, stride * n, stride):
            cycles = []
            for c in range(first, first + stride):
                v = voltage(c)
                lo, hi = levels[rail(c) if rail else "O"]
                cycles.append((width, width, v, v-.01, v+.01, lo, hi, 1, 0., True))
            row = dict(zip(sustained.DATA, map(str, sustained.checkpoint(first, cycles, 3.3))))
            row.update(unit_id="u", deck_sha256=f"{width}-{n}", trace_sha256="trace", corner_tag=TAG,
                       start=start, fref_hz=str(freq), sign="pos", tau_frac=str(width),
                       tstop_s=str((stride*n + 1)/freq), run_status="pass")
            rows.append(row)
        return rows

    @staticmethod
    def observation(rows):
        return dict(zip(sustained.POINT, sustained.point(rows, 3.3, VTH, 3e-5)))

    def enclosed(self, far=None, near=None, **kw):
        """Enclosure of a 0.95 V resting level held OUT: far copy from 0.63 V, inside start from 1.00 V."""
        def inside(c):
            return .95 + .05 * math.exp(-c / 3.5 / 12)

        mirror = kw.pop("charged", False)
        start, rail = ("charged", "I") if mirror else ("discharged", "O")
        flip = (lambda f: lambda c: 2.6 - f(c)) if mirror else (lambda f: f)
        far_kw, near_kw = ({"rail": lambda c: rail, **kw.get(k, {})} for k in ("far_kw", "near_kw"))
        far = self.blocks(n=20, voltage=flip(far or (lambda c: .95 - .32 * math.exp(-c / 3.5 / 12))), start=start, **far_kw)
        near = self.blocks(voltage=flip(near or inside), start="inside " + start, **near_kw)
        return sustained.enclosure(far, near, 3.3)

    def test_an_inside_start_encloses_the_resting_level_of_a_held_copy(self):
        for charged in (False, True):
            found = self.enclosed(charged=charged)
            self.assertEqual(found.why, "")
            self.assertAlmostEqual(found.moved, .05 * math.exp(-1 / 42), delta=6e-4)
            self.assertLess(found.gap, .1 * found.moved)
            self.assertGreater(found.nearest, found.gap)

    def test_enclosure_refuses_every_copy_it_cannot_bound(self):
        # No resting level on this rail: the inside start drifts on towards the threshold, or leaves.
        self.assertEqual(self.enclosed(near=lambda c: 1. + 1e-4 * c).why, "inside start did not move away")
        self.assertEqual(self.enclosed(near_kw={"rail": lambda c: "I" if c > 180 else "O"}).why, "inside start left the rail")
        self.assertEqual(self.enclosed(far_kw={"rail": lambda c: "I" if c > 180 else "O"}).why, "far start left the rail")
        self.assertEqual(self.enclosed(near_kw={"rail": lambda c: "T" if c == 3 else "O"}).why, "inside start left the rail")
        # A second, slower state brings the inside start back.
        back = lambda c: .95 + .05 * math.exp(-c / 42) + 1e-4 * max(0, c - 100)
        self.assertEqual(self.enclosed(near=back).why, "inside start turned back")
        # The far copy is still on its way, so the level between the two is not yet known.
        self.assertEqual(self.enclosed(far=lambda c: .95 - .32 * math.exp(-c / 3.5 / 40)).why, "copies still apart")
        self.assertEqual(self.enclosed(near_kw={"n": 9}).why, "inside start too short")
        # Starting on the far side is no second side.
        self.assertEqual(self.enclosed(near=lambda c: .95 - .05 * math.exp(-c / 42)).why, "inside start did not move away")

    def test_enclosure_needs_the_same_operating_point(self):
        far, near = self.blocks(), self.blocks(start="inside discharged", width=.19)
        with self.assertRaisesRegex(ValueError, "does not belong"):
            sustained.enclosure(far, near, 3.3)
        with self.assertRaisesRegex(ValueError, "does not belong"):
            sustained.enclosure(far, self.blocks(), 3.3)

    def test_inside_deck_releases_vwin_before_the_first_edge_and_forces_one_lock_state(self):
        cor = t.corners()[0]
        for start, copy, level in (("a", "pa", cor[4]), ("d", "pb", 0)):
            plain, held = (t.ladder_deck(cor, .18, 50e6, "* dut", start, 1e-6, "pfd", 1.5, trace=True, pwl=True,
                                         sign="pos", inside=inside) for inside in (False, True))
            extra = t.inside_hold(copy, start, cor[4], 20e-9, 1.5)
            # Only the three hold lines are added: the DUT, the PFD, the clocks and the solver are unchanged.
            self.assertEqual([x for x in held.splitlines() if x not in extra], plain.splitlines())
            self.assertIn(f".ic v(lk_{copy})={level:g}", extra)
            self.assertLess(float(extra[0].split()[-2]), 20e-9)
            self.assertTrue(extra[0].endswith(" 0)"))
        with self.assertRaises(ValueError):
            t.ladder_deck(cor, .18, 50e6, "* dut", "a", 1e-6, "pfd", inside=True)

    def test_bounds_need_observed_decay_and_continuation(self):
        p = self.observation(self.blocks())
        self.assertEqual(p["evidence"], "bounded call confirmed over 40 us")
        self.assertAlmostEqual(float(p["max_effective_tau_us"]), 12.)
        self.assertEqual(self.observation(self.blocks(n=8))["settled"], 0)
        self.assertEqual(self.observation(self.blocks(tau_us=80))["settled"], 0)

    def test_flat_tail_is_noted_but_never_settles(self):
        # 40 us is 140 cycles at 3.5 MHz. A trace that has stopped moving has
        # no decay left to measure and sits too near the trip for the forecast.
        def flat(rows):
            return dict(zip(sustained.POINT, sustained.point(rows, 3.3, VTH, 3e-5, flat_tail=True)))

        def still(volts=1.85, **kw):
            return self.blocks(voltage=lambda c: volts, **kw)

        self.assertEqual(self.observation(still())["settled"], 0)
        note = "; flat 40 us tail (screen only)"
        p = flat(still())
        self.assertEqual((p["settled"], p["confirmed_for_us"]), (0, "NA"))
        self.assertTrue(p["evidence"].endswith(note))
        self.assertNotIn(note, flat(still(n=9))["evidence"])     # shorter than 40 us
        moving = self.blocks(voltage=lambda c: 1.85 + 1e-6 * c)  # 0.14 mV over the tail
        self.assertNotIn(note, flat(moving)["evidence"])
        self.assertNotIn(note, flat(still(rail=lambda c: "T" if c == 150 else "O"))["evidence"])
        switched = flat(still(rail=lambda c: "I" if 17 <= c <= 22 else "O"))
        self.assertEqual((switched["settled"], switched["rail_switches"]), (0, 2))

    def test_flat_tail_that_later_crosses_cannot_bound_a_trip(self):
        # A 40 us relaxation that is flat within 0.1 mV at 64 us, 6 uV short
        # of the 1.9 V threshold, and crosses it at 70 us.
        def volts(c):
            return 1.90004 - .00004 * math.exp((70 - c / 3.5) / 40)

        def rail(c):
            return "I" if volts(c) >= 1.9 else "O"

        early, late = (dict(zip(sustained.POINT, sustained.point(
            self.blocks(n=n, voltage=volts, rail=rail), 3.3, VTH, 3e-5, flat_tail=True))) for n in (16, 30))
        self.assertEqual((early["state"], early["settled"]), ("OUT", 0))
        self.assertIn("flat 40 us tail", early["evidence"])
        self.assertEqual(late["state"], "IN")

    def test_one_bad_pulse_anywhere_disqualifies_the_run(self):
        rows = self.blocks()
        rows[0].update(bad_drive_cycles="1", signed_pulses_min="0")
        p = self.observation(rows)
        self.assertEqual((p["evidence"], p["settled"]), ("wrong PFD drive", 0))
        rows[0]["bad_drive_cycles"] = "0"
        with self.assertRaisesRegex(ValueError, "inconsistent PFD"):
            self.observation(rows)

    def test_abort_or_late_transition_cannot_confirm_a_bound(self):
        rows = self.blocks()
        for r in rows:
            r["run_status"] = "aborted"
        self.assertEqual(self.observation(rows)["evidence"], "aborted")
        for r in rows:
            r["run_status"] = "pass"
        rows = self.blocks(rail=lambda c: "T" if c == 224 else "O")
        self.assertEqual(self.observation(rows)["evidence"], "ambiguous late transition")
        with self.assertRaisesRegex(ValueError, "incomplete"):
            self.observation(rows[:-1])

    def test_published_grid_replays_and_every_numeric_edge_has_a_verified_copy(self):
        source = t.HERE.parent / "corners/sustained"
        with tempfile.TemporaryDirectory() as tmp:
            points, trips = Path(tmp) / "points.csv", Path(tmp) / "trips.csv"
            sustained.replay(source / "checkpoints.csv", points, trips)
            self.assertEqual(points.read_bytes(), (source / "observations.csv").read_bytes())
            self.assertEqual(trips.read_bytes(), (source / "trips.csv").read_bytes())
            with points.open() as f:
                edges = {(p["corner_tag"], p["fref_hz"], p["sign"], p["start"], p["state"], p["tau_frac"])
                         for p in csv.DictReader(f) if p["settled"] == "1" and p["run_status"] == "pass"
                         and p["bad_drive_cycles"] == "0"}
            with trips.open() as f:
                grid = list(csv.DictReader(f))
        keys = {(r["corner_tag"], float(r["fref_hz"]), r["sign"]) for r in grid}
        self.assertEqual(keys, {(t.d.tag_of(c), f, s) for c in t.corners() for f in t.FREFS for s in ("pos", "neg")})
        self.assertEqual(len(grid), len(keys))
        for row in grid:
            for code, start in (("a", "discharged"), ("d", "charged")):
                for side, state in (("lo", "IN"), ("hi", "OUT")):
                    frac = row[f"{code}_{side}_frac"]
                    if frac != "NA":
                        self.assertIn((row["corner_tag"], row["fref_hz"], row["sign"], start, state, frac), edges)

    def test_hot_gear_grid_replays_from_all_three_checkpoint_sets(self):
        corners = t.HERE.parent / "corners"
        with tempfile.TemporaryDirectory() as tmp:
            merged = Path(tmp) / "checkpoints.csv"
            data = (corners / "sustained/checkpoints.csv").read_bytes()
            for name in ("sustained-hot50", "sustained-hot-gear"):
                with gzip.open(corners / name / "checkpoints.csv.gz", "rb") as new:
                    new.readline()
                    data += new.read()
            merged.write_bytes(data)
            points, trips = Path(tmp) / "points.csv", Path(tmp) / "trips.csv"
            sustained.replay(merged, points, trips)
            for out, name in ((points, "observations"), (trips, "trips")):
                self.assertEqual(out.read_bytes(), (corners / f"sustained-hot-gear/{name}.csv").read_bytes())

    def test_r7_grid_replays_from_all_four_checkpoint_sets(self):
        corners = t.HERE.parent / "corners"
        with tempfile.TemporaryDirectory() as tmp:
            merged = Path(tmp) / "checkpoints.csv"
            data = (corners / "sustained/checkpoints.csv").read_bytes()
            for name in ("sustained-hot50", "sustained-hot-gear", "sustained-gear-r7"):
                with gzip.open(corners / name / "checkpoints.csv.gz", "rb") as new:
                    new.readline()
                    data += new.read()
            merged.write_bytes(data)
            points, trips = Path(tmp) / "points.csv", Path(tmp) / "trips.csv"
            sustained.replay(merged, points, trips)
            for out, name in ((points, "observations"), (trips, "trips")):
                self.assertEqual(out.read_bytes(), (corners / f"sustained-gear-r7/{name}.csv").read_bytes())

    def test_grid24_replays_from_all_five_checkpoint_sets(self):
        corners = t.HERE.parent / "corners"
        with tempfile.TemporaryDirectory() as tmp:
            merged = Path(tmp) / "checkpoints.csv"
            data = (corners / "sustained/checkpoints.csv").read_bytes()
            for name in ("sustained-hot50", "sustained-hot-gear", "sustained-gear-r7", "sustained-grid24"):
                with gzip.open(corners / name / "checkpoints.csv.gz", "rb") as new:
                    new.readline()
                    data += new.read()
            merged.write_bytes(data)
            points, trips = Path(tmp) / "points.csv", Path(tmp) / "trips.csv"
            sustained.replay(merged, points, trips)
            for out, name in ((points, "observations"), (trips, "trips")):
                self.assertEqual(out.read_bytes(), (corners / f"sustained-grid24/{name}.csv").read_bytes())
            with trips.open() as fh:
                verdicts = [r["verdict"] for r in csv.DictReader(fh)]
        self.assertEqual([verdicts.count(v) for v in ("pass", "miss", "unresolved", "missing")],
                         [28, 0, 152, 630])

    def test_r13_grids_replay_under_both_rules_and_list_their_differences(self):
        corners = t.HERE.parent / "corners"
        new = corners / "sustained-r13"
        earlier = ("sustained-hot50", "sustained-hot-gear", "sustained-gear-r7", "sustained-grid24",
                   "sustained-grid24b", "sustained-grid3p5", "sustained-grid50", "sustained-cover50")
        with tempfile.TemporaryDirectory() as tmp:
            merged, points, trips, old, diff = (Path(tmp) / n for n in ("all.csv", "p.csv", "t.csv", "o.csv", "d.csv"))
            data = (corners / "sustained/checkpoints.csv").read_bytes()
            for name in earlier + ("sustained-r13",):
                with gzip.open(corners / name / "checkpoints.csv.gz", "rb") as fh:
                    data += fh.read().split(b"\n", 1)[1]
            merged.write_bytes(data)
            sustained.replay(merged, points, trips, cycle_calls=True)
            self.assertEqual(points.read_bytes(), (new / "observations.csv").read_bytes())
            self.assertEqual(trips.read_bytes(), (new / "trips.csv").read_bytes())
            sustained.replay(merged, points, old)
            self.assertEqual(old.read_bytes(), (new / "trips_checkpoint_calls.csv").read_bytes())
            sustained.changes(old, trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "cycle_call_changes.csv").read_bytes())
        # The cycle-boundary call only adds settled copies, every one of them on the
        # rail it switched to; it removes no endpoint and turns no row into a miss.
        with (new / "observations.csv").open() as fh:
            called = [r for r in csv.DictReader(fh) if r["evidence"].startswith("moving away between checkpoints")]
        self.assertTrue(called)
        self.assertEqual({(r["settled"], r["rail_switches"], r["bad_drive_cycles"]) for r in called}, {("1", "1", "0")})
        with (new / "cycle_call_changes.csv").open() as fh:
            moved = list(csv.DictReader(fh))
        self.assertFalse([r for r in moved if r["after"] in ("NA", "miss", "missing")])

    def test_r14_grids_replay_with_and_without_the_checkpoint_drift_call(self):
        corners = t.HERE.parent / "corners"
        new = corners / "sustained-r14"
        earlier = ("sustained-hot50", "sustained-hot-gear", "sustained-gear-r7", "sustained-grid24",
                   "sustained-grid24b", "sustained-grid3p5", "sustained-grid50", "sustained-cover50", "sustained-r13")
        with tempfile.TemporaryDirectory() as tmp:
            merged, points, trips, old, diff = (Path(tmp) / n for n in ("all.csv", "p.csv", "t.csv", "o.csv", "d.csv"))
            data = (corners / "sustained/checkpoints.csv").read_bytes()
            for name in earlier + ("sustained-r14",):
                with gzip.open(corners / name / "checkpoints.csv.gz", "rb") as fh:
                    data += fh.read().split(b"\n", 1)[1]
            merged.write_bytes(data)
            sustained.replay(merged, points, trips, cycle_calls=True, checkpoint_drift=True)
            self.assertEqual(points.read_bytes(), (new / "observations.csv").read_bytes())
            self.assertEqual(trips.read_bytes(), (new / "trips.csv").read_bytes())
            sustained.replay(merged, points, old, cycle_calls=True)
            self.assertEqual(old.read_bytes(), (new / "trips_record013_calls.csv").read_bytes())
            sustained.changes(old, trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "checkpoint_drift_changes.csv").read_bytes())
            # The RECORD-004 calls alone, the default replay, on the same checkpoints.
            sustained.replay(merged, points, old)
            with old.open() as fh:
                default = Counter(r["verdict"] for r in csv.DictReader(fh))

        def verdicts(name):
            with (new / name).open() as fh:
                return Counter((r["fref_hz"], r["verdict"]) for r in csv.DictReader(fh))

        self.assertEqual(default, {"pass": 29, "unresolved": 781})
        self.assertEqual(verdicts("trips_record013_calls.csv"),
                         {("3.5e+06", "unresolved"): 270, ("2.44e+07", "pass"): 41,
                          ("2.44e+07", "unresolved"): 229, ("5e+07", "unresolved"): 270})
        self.assertEqual(verdicts("trips.csv"),
                         {("3.5e+06", "unresolved"): 270, ("2.44e+07", "pass"): 108,
                          ("2.44e+07", "unresolved"): 162, ("5e+07", "unresolved"): 270})
        # The checkpoint-drift call only adds settled copies, none of which switched.
        with (new / "observations.csv").open() as fh:
            called = [r for r in csv.DictReader(fh) if "checkpoint drift" in r["evidence"].replace("-", " ")]
        self.assertEqual(Counter(r["evidence"] for r in called),
                         {"checkpoint-drift bounded call confirmed over 40 us": R14_DRIFT_CALLS,
                          "bounded call confirmed over 40 us, final margin by checkpoint drift": R14_MARGIN_CALLS})
        self.assertEqual({(r["settled"], r["rail_switches"], r["bad_drive_cycles"]) for r in called}, {("1", "0", "0")})
        self.assertLessEqual(max(float(r["max_effective_tau_us"]) for r in called), 40)
        self.assertGreaterEqual(min(float(r["confirmed_for_us"]) for r in called), 40)
        with (new / "checkpoint_drift_changes.csv").open() as fh:
            moved = list(csv.DictReader(fh))
        self.assertFalse([r for r in moved if r["after"] in ("NA", "miss", "missing")])
        self.assertEqual({(r["before"], r["after"]) for r in moved if r["column"] == "verdict"}, {("unresolved", "pass")})

    def test_r14_solver_conflicts_among_rows_that_meet_the_numeric_limits(self):
        limit = Decimal(str(t.MAX_BRACKET))
        with (t.HERE.parent / "corners/sustained-r14/trips.csv").open() as fh:
            held = [r for r in csv.DictReader(fh) if r["verdict"] == "unresolved"
                    and r["a_grade"] == r["d_grade"] == "pass"
                    and all(r[k] == "1" for k in ("floor", "hys_ok", "steady", "reach"))
                    and all(Decimal(r[f"{p}_hi_frac"]) - Decimal(r[f"{p}_lo_frac"]) <= limit for p in ("a", "d"))]
        conflicts = [r for r in held if "conflicting states" in r["note"]]
        self.assertEqual((len(held) - len(conflicts), len(conflicts)), (41, 3))
        # Both settings settle at 0.13480 on opposite rails. Neither can bound this trip.
        hot = next(r for r in conflicts if r["corner_tag"] == "mos_ss_res_wcs_cap_wcs_125_3V"
                   and r["fref_hz"] == "5e+07" and r["sign"] == "pos")
        self.assertEqual((hot["a_lo_frac"], hot["a_hi_frac"], hot["sep_lo_ns"]), ("0.12990", "0.13980", "2.392"))
        self.assertIn("discharged 0.13480: conflicting states (settled IN and OUT, excluded)", hot["note"])

    def test_r14_screens_find_no_contradicted_call_and_no_passing_copy_that_later_switches(self):
        new = t.HERE.parent / "corners/sustained-r14"
        with (new / "prefix_check.csv").open() as fh:
            checks = list(csv.DictReader(fh))
        self.assertEqual({r["contradicted"] for r in checks}, {"0"})
        drift = Counter()
        for r in checks:
            if "checkpoint drift" in r["call"].replace("-", " "):
                drift[r["corner_class"]] += int(r["calls"])
        self.assertEqual(drift, R14_PREFIX_DRIFT_CALLS)
        with (new / "margin_screen.csv").open() as fh:
            screen = list(csv.DictReader(fh))
        leaving = [r for r in screen if r["continuation"] == "leaves the rail"]
        self.assertEqual((sum(int(r["flat_checkpoints"]) for r in leaving), {r["pass_margin"] for r in leaving}),
                         (R14_LEAVING_CHECKPOINTS, {"0"}))
        self.assertEqual(max(float(r["max_slack_v"]) for r in leaving), R14_CLOSEST_SLACK_V)
        self.assertEqual(sum(int(r["pass_margin"]) for r in screen), R14_PASSING_CHECKPOINTS)
        # With the one-checkpoint floor, no fitted release trip needs a bracket above 1%.
        with (new / "settle_reach.csv").open() as fh:
            reach = [float(r["reach_low_frac"]) for r in csv.DictReader(fh) if r["trip"] == "release"]
        self.assertLessEqual(max(reach), t.MAX_BRACKET)

    def test_r15_grids_replay_and_every_new_pass_is_a_50mhz_row_under_the_checkpoint_drift_call(self):
        corners = t.HERE.parent / "corners"
        new = corners / "sustained-r15"
        with tempfile.TemporaryDirectory() as tmp:
            r14, merged, points, trips, old, diff = (Path(tmp) / n for n in
                                                     ("r14.csv", "all.csv", "p.csv", "t.csv", "o.csv", "d.csv"))
            data = (corners / "sustained/checkpoints.csv").read_bytes()
            for name in R14_SETS:
                with gzip.open(corners / name / "checkpoints.csv.gz", "rb") as fh:
                    data += fh.read().split(b"\n", 1)[1]
            r14.write_bytes(data)
            with gzip.open(new / "checkpoints.csv.gz", "rb") as fh:
                merged.write_bytes(data + fh.read().split(b"\n", 1)[1])
            sustained.replay(merged, points, trips, cycle_calls=True, checkpoint_drift=True)
            self.assertEqual(points.read_bytes(), (new / "observations.csv").read_bytes())
            self.assertEqual(trips.read_bytes(), (new / "trips.csv").read_bytes())
            sustained.replay(merged, points, old, cycle_calls=True)
            self.assertEqual(old.read_bytes(), (new / "trips_record013_calls.csv").read_bytes())
            sustained.changes(old, trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "checkpoint_drift_changes.csv").read_bytes())
            sustained.changes(corners / "sustained-r14/trips.csv", trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "new_run_changes.csv").read_bytes())
            # The RECORD-004 calls alone, the default replay, on the same checkpoints.
            sustained.replay(merged, points, old)
            with old.open() as fh:
                default = Counter(r["verdict"] for r in csv.DictReader(fh))
            # The forecast that placed the reruns is the screen of the checkpoints through RECORD-014.
            t.r3.write_csv(diff, continuation_screen.COLUMNS, continuation_screen.screen(r14)[0])
            self.assertEqual(diff.read_bytes(), (new / "continuation_forecast.csv").read_bytes())

        def verdicts(name):
            with (new / name).open() as fh:
                return Counter((r["fref_hz"], r["verdict"]) for r in csv.DictReader(fh))

        # Without the checkpoint-drift call the new runs change no verdict: no 50 MHz row passes.
        self.assertEqual(default, {"pass": 29, "unresolved": 781})
        self.assertEqual(verdicts("trips_record013_calls.csv"),
                         {("3.5e+06", "unresolved"): 270, ("2.44e+07", "pass"): 41,
                          ("2.44e+07", "unresolved"): 229, ("5e+07", "unresolved"): 270})
        self.assertEqual(verdicts("trips.csv"),
                         {("3.5e+06", "unresolved"): 270, ("2.44e+07", "pass"): 108, ("2.44e+07", "unresolved"): 162,
                          ("5e+07", "pass"): R15_PASSES_50MHZ, ("5e+07", "unresolved"): 270 - R15_PASSES_50MHZ})
        # The new runs add edges and passes at 50 MHz only. They remove no edge and produce no miss.
        with (new / "new_run_changes.csv").open() as fh:
            moved = list(csv.DictReader(fh))
        self.assertEqual({r["fref_hz"] for r in moved}, {"5e+07"})
        self.assertFalse([r for r in moved if r["after"] in ("NA", "0", "miss", "missing")])
        self.assertEqual(Counter((r["before"], r["after"]) for r in moved if r["column"] == "verdict"),
                         {("unresolved", "pass"): R15_PASSES_50MHZ})
        # Every pass keeps both brackets in band and at most 1% wide, with the separation, floor and rail flags set.
        limit = Decimal(str(t.MAX_BRACKET))
        with (new / "trips.csv").open() as fh:
            passes = [r for r in csv.DictReader(fh) if r["verdict"] == "pass"]
        for r in passes:
            self.assertEqual((r["a_grade"], r["d_grade"], r["floor"], r["hys_ok"], r["steady"], r["reach"]),
                             ("pass", "pass", "1", "1", "1", "1"))
            for p in ("a", "d"):
                self.assertLessEqual(Decimal(r[f"{p}_hi_frac"]) - Decimal(r[f"{p}_lo_frac"]), limit)
            self.assertGreaterEqual(float(r["sep_lo_ns"]), float(r["sep_limit_ns"]))

    def test_r15_reruns_are_the_forecast_widths_and_settle_as_forecast(self):
        new = t.HERE.parent / "corners/sustained-r15"
        with (new / "continuation_forecast.csv").open() as fh:
            forecast = [r for r in csv.DictReader(fh) if r["fref_hz"] == "5e+07"]
        self.assertEqual(Counter((r["fref_hz"], r["needed_us"] != "NA") for r in forecast), {("5e+07", True): 428})
        rows = {(r["corner_tag"], r["sign"]): r["row_if_confirmed"] for r in forecast}
        self.assertEqual(Counter(rows.values()), R15_FORECAST)
        # Planned: every width open for continuation at a corner with a row forecast to pass, on both signs.
        chosen = {tag for (tag, _), verdict in rows.items() if verdict == "pass"}
        needed = {}
        for r in forecast:
            if r["corner_tag"] in chosen:
                key = r["corner_tag"], r["start"], r["tau_frac"]
                needed[key] = max(needed.get(key, 0), float(r["needed_us"]))
        # Three withdrawn jobs left the widths of eight corners unlaunched. Each has one row forecast to pass.
        with (new / "unlaunched_points.csv").open() as fh:
            unlaunched = {(r["corner_tag"], t.STARTS[r["start"]][0], "%.5f" % float(r["tau_frac"]))
                          for r in csv.DictReader(fh)}
        self.assertTrue(unlaunched < set(needed))
        self.assertEqual(len(unlaunched), R15_UNLAUNCHED_WIDTHS)
        for tag in {key[0] for key in unlaunched}:
            self.assertEqual(sorted(rows[tag, sign] for sign in ("neg", "pos")), ["pass", "unresolved"])
        needed = {key: us for key, us in needed.items() if key not in unlaunched}
        self.assertEqual((len({key[0] for key in needed}), len(needed)), (R15_RERUN_CORNERS, R15_RERUN_WIDTHS))
        with gzip.open(new / "checkpoints.csv.gz", "rt", newline="") as fh:
            traces = {(r["corner_tag"], r["start"], r["tau_frac"], r["sign"]): (r["deck_sha256"], float(r["tstop_s"]))
                      for r in csv.DictReader(fh)}
        self.assertEqual(set(traces), {(*key, sign) for key in needed for sign in ("neg", "pos")})
        # Each ran at least one 4 us checkpoint beyond the forecast length.
        self.assertGreaterEqual(min(stop * 1e6 - needed[key[:3]] for key, (_, stop) in traces.items()), 3.99)
        decks = {(deck, key[3]) for key, (deck, _) in traces.items()}
        with (new / "observations.csv").open() as fh:
            runs = [r for r in csv.DictReader(fh) if (r["deck_sha256"], r["sign"]) in decks]
        self.assertEqual(len(runs), len(traces))
        self.assertEqual(Counter((r["run_status"], r["settled"], r["evidence"]) for r in runs), R15_EVIDENCE)
        settled = [r for r in runs if r["settled"] == "1"]
        self.assertEqual({(r["rail_switches"], r["bad_drive_cycles"], r["contradicted_calls"]) for r in settled},
                         {("0", "0", "0")})
        self.assertEqual({(r["start"], r["state"]) for r in settled}, {("discharged", "OUT"), ("charged", "IN")})
        self.assertLessEqual(max(float(r["max_effective_tau_us"]) for r in settled), 40)
        self.assertGreaterEqual(min(float(r["confirmed_for_us"]) for r in settled), 40)
        # A row forecast to pass passes when its widths were rerun and all of them settle, and only then.
        with (new / "trips.csv").open() as fh:
            grid = {(r["corner_tag"], r["sign"]): r["verdict"] for r in csv.DictReader(fh) if r["fref_hz"] == "5e+07"}
        rerun = {key[0] for key in needed}
        open_rows = {(r["corner_tag"], r["sign"]) for r in runs if r["settled"] != "1"}
        for key, verdict in rows.items():
            with self.subTest(row=key):
                self.assertEqual(grid[key] == "pass", verdict == "pass" and key[0] in rerun and key not in open_rows)
        self.assertEqual(sum(v == "pass" for v in grid.values()), R15_PASSES_50MHZ)

    def test_r15_screens_find_no_contradicted_call_and_no_passing_copy_that_later_switches(self):
        new = t.HERE.parent / "corners/sustained-r15"
        with (new / "prefix_check.csv").open() as fh:
            checks = list(csv.DictReader(fh))
        self.assertEqual({r["contradicted"] for r in checks}, {"0"})
        drift = Counter()
        for r in checks:
            if "checkpoint drift" in r["call"].replace("-", " "):
                drift[r["corner_class"]] += int(r["calls"])
        # The reruns add no -40 C res_wcs corner, so that class keeps its RECORD-014 count.
        self.assertEqual(drift, R15_PREFIX_DRIFT_CALLS)
        self.assertEqual(drift["cold res_wcs"], R14_PREFIX_DRIFT_CALLS["cold res_wcs"])
        with (new / "margin_screen.csv").open() as fh:
            screen = list(csv.DictReader(fh))
        leaving = [r for r in screen if r["continuation"] == "leaves the rail"]
        self.assertEqual((sum(int(r["flat_checkpoints"]) for r in leaving), {r["pass_margin"] for r in leaving}),
                         (R15_LEAVING_CHECKPOINTS, {"0"}))
        self.assertEqual(max(float(r["max_slack_v"]) for r in leaving), R15_CLOSEST_SLACK_V)
        self.assertEqual(sum(int(r["pass_margin"]) for r in screen), R15_PASSING_CHECKPOINTS)
        with (new / "settle_reach.csv").open() as fh:
            reach = [float(r["reach_low_frac"]) for r in csv.DictReader(fh) if r["trip"] == "release"]
        self.assertLessEqual(max(reach), t.MAX_BRACKET)

    def test_r16_grids_replay_and_every_new_pass_is_a_24mhz_row(self):
        corners = t.HERE.parent / "corners"
        new = corners / "sustained-r16"
        with tempfile.TemporaryDirectory() as tmp:
            merged, points, trips, old, diff = (Path(tmp) / n for n in ("all.csv", "p.csv", "t.csv", "o.csv", "d.csv"))
            data = (corners / "sustained/checkpoints.csv").read_bytes()
            for name in R14_SETS + ("sustained-r15", "sustained-r16"):
                with gzip.open(corners / name / "checkpoints.csv.gz", "rb") as fh:
                    data += fh.read().split(b"\n", 1)[1]
            merged.write_bytes(data)
            sustained.replay(merged, points, trips, cycle_calls=True, checkpoint_drift=True)
            self.assertEqual(points.read_bytes(), (new / "observations.csv").read_bytes())
            self.assertEqual(trips.read_bytes(), (new / "trips.csv").read_bytes())
            sustained.replay(merged, points, old, cycle_calls=True)
            self.assertEqual(old.read_bytes(), (new / "trips_record013_calls.csv").read_bytes())
            sustained.changes(old, trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "checkpoint_drift_changes.csv").read_bytes())
            sustained.changes(corners / "sustained-r15/trips.csv", trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "new_run_changes.csv").read_bytes())
            # The RECORD-004 calls alone, the default replay, on the same checkpoints.
            sustained.replay(merged, points, old)
            with old.open() as fh:
                default = Counter(r["verdict"] for r in csv.DictReader(fh))
            # The three rerun release copies that had failed the final margin, each on its earlier and its new run.
            finals = {copy: {} for copy in R16_FINAL_MARGINS}
            grid = {t.d.tag_of(c): c for c in t.corners()}
            for blocks in sustained.read_traces(merged):
                first = blocks[0]
                copy = tuple(first[k] for k in ("corner_tag", "fref_hz", "sign", "start", "tau_frac"))
                if copy in finals:
                    *_, last = margin_screen.checkpoints(blocks, grid[copy[0]][4], t.load_thresholds()[copy[0]],
                                                         t.load_imax()[copy[0]])
                    self.assertEqual(last[3], 0)
                    finals[copy][round(float(first["tstop_s"]) * 1e6, 1)] = (
                        int(blocks[-1]["end_cycle"]) - int(blocks[-2]["end_cycle"]), round(last[1] * 1e3, 2),
                        round(last[2] * 1e3, 1))
            # The candidate screen is a screen of these checkpoints. It is no input to any grid above.
            t.r3.write_csv(diff, margin_screen.COLUMNS, margin_screen.screen(merged, measured=True))
            self.assertEqual(diff.read_bytes(), (new / "margin_screen_measured_extreme.csv").read_bytes())

        def verdicts(name):
            with (new / name).open() as fh:
                return Counter((r["fref_hz"], r["verdict"]) for r in csv.DictReader(fh))

        # No copy's VWIN mean moved by more than 0.3 mV between its runs. The margin left moved by about 1 mV
        # with the length of the last checkpoint: the DRIFT_RES floor on the projected travel scales with the
        # inverse of that span. The copy behind the unforecast pass failed by 0.48 mV and passes by 0.43 mV.
        self.assertEqual(finals, R16_FINAL_MARGINS)
        self.assertEqual([copy for copy, runs in finals.items() if max(runs.items())[1][1] > 0], [R16_UNFORECAST_COPY])
        # Without the checkpoint-drift call the new runs change no verdict.
        self.assertEqual(default, {"pass": 29, "unresolved": 781})
        self.assertEqual(verdicts("trips_record013_calls.csv"),
                         {("3.5e+06", "unresolved"): 270, ("2.44e+07", "pass"): 41,
                          ("2.44e+07", "unresolved"): 229, ("5e+07", "unresolved"): 270})
        self.assertEqual(verdicts("trips.csv"),
                         {("3.5e+06", "unresolved"): 270, ("2.44e+07", "pass"): R16_PASSES_24MHZ,
                          ("2.44e+07", "unresolved"): 270 - R16_PASSES_24MHZ,
                          ("5e+07", "pass"): R15_PASSES_50MHZ, ("5e+07", "unresolved"): 270 - R15_PASSES_50MHZ})
        # The new runs add edges and passes at 24.4 MHz only. They remove no edge and produce no miss.
        with (new / "new_run_changes.csv").open() as fh:
            moved = list(csv.DictReader(fh))
        self.assertEqual({r["fref_hz"] for r in moved}, {"2.44e+07"})
        self.assertFalse([r for r in moved if r["after"] in ("NA", "0", "miss", "missing")])
        self.assertEqual(Counter((r["before"], r["after"]) for r in moved if r["column"] == "verdict"),
                         {("unresolved", "pass"): R16_PASSES_24MHZ - 108})
        # Every pass keeps both brackets in band and at most 1% wide, with the separation, floor and rail flags set.
        limit = Decimal(str(t.MAX_BRACKET))
        with (new / "trips.csv").open() as fh:
            passes = [r for r in csv.DictReader(fh) if r["verdict"] == "pass"]
        for r in passes:
            self.assertEqual((r["a_grade"], r["d_grade"], r["floor"], r["hys_ok"], r["steady"], r["reach"]),
                             ("pass", "pass", "1", "1", "1", "1"))
            for p in ("a", "d"):
                self.assertLessEqual(Decimal(r[f"{p}_hi_frac"]) - Decimal(r[f"{p}_lo_frac"]), limit)
            self.assertGreaterEqual(float(r["sep_lo_ns"]), float(r["sep_limit_ns"]))

    def test_r16_reruns_are_forecast_widths_and_a_row_passes_only_when_all_its_widths_settle(self):
        corners = t.HERE.parent / "corners"
        new = corners / "sustained-r16"
        # The forecast is the RECORD-015 screen, published before these runs.
        with (corners / "sustained-r15/continuation_screen.csv").open() as fh:
            forecast = [r for r in csv.DictReader(fh) if r["fref_hz"] == "2.44e+07"]
        rows = {(r["corner_tag"], r["sign"]): r["row_if_confirmed"] for r in forecast}
        chosen = {row for row, verdict in rows.items() if verdict == "pass"}
        self.assertEqual(len(chosen), 27)
        # Planned: every open width of a row forecast to pass, on both signs, for the longer forecast of the two.
        planned = {(r["corner_tag"], r["start"], r["tau_frac"]) for r in forecast
                   if (r["corner_tag"], r["sign"]) in chosen}
        needed = {}
        for r in forecast:
            key = r["corner_tag"], r["start"], r["tau_frac"]
            if key in planned:
                needed[key] = max(needed.get(key, 0), float(r["needed_us"]))
        self.assertEqual((len({key[0] for key in planned}), len(planned)), (18, 29))
        self.assertEqual((min(needed.values()), max(needed.values())), (64.1803, 80.2459))
        with (new / "unlaunched_points.csv").open() as fh:
            unlaunched = [(r["job"], r["corner_tag"], t.STARTS[r["start"]][0], "%.5f" % float(r["tau_frac"]), r["fref_hz"])
                          for r in csv.DictReader(fh)]
        # Not run: the 16 widths RECORD-015 left unlaunched at 50 MHz and six validation widths at -40 C res_wcs corners.
        self.assertEqual(Counter((job[0], freq) for job, _, _, _, freq in unlaunched), R16_UNLAUNCHED)
        self.assertFalse({key[1:4] for key in unlaunched} & planned)
        self.assertEqual({key[1].rsplit("_", 2)[1] for key in unlaunched if key[0] == "v00"}, {"m40"})
        self.assertTrue(all("res_wcs" in key[1] for key in unlaunched if key[0] == "v00"))
        with gzip.open(new / "checkpoints.csv.gz", "rt", newline="") as fh:
            traces = {(r["corner_tag"], r["start"], r["tau_frac"], r["sign"]): (r["deck_sha256"], float(r["tstop_s"]))
                      for r in csv.DictReader(fh)}
        self.assertEqual(set(traces), {(*key, sign) for key in planned for sign in ("neg", "pos")})
        # Each ran at least two 4 us checkpoints beyond the forecast length.
        self.assertGreaterEqual(min(stop * 1e6 - needed[key[:3]] for key, (_, stop) in traces.items()), 7.9)
        decks = {(deck, key[3]) for key, (deck, _) in traces.items()}
        with (new / "observations.csv").open() as fh:
            runs = [r for r in csv.DictReader(fh) if (r["deck_sha256"], r["sign"]) in decks]
        self.assertEqual(len(runs), len(traces))
        self.assertEqual(Counter((r["run_status"], r["settled"], r["evidence"]) for r in runs), R16_EVIDENCE)
        settled = [r for r in runs if r["settled"] == "1"]
        self.assertEqual({(r["rail_switches"], r["bad_drive_cycles"], r["contradicted_calls"]) for r in settled},
                         {("0", "0", "0")})
        self.assertEqual({(r["start"], r["state"]) for r in settled}, {("discharged", "OUT"), ("charged", "IN")})
        self.assertLessEqual(max(float(r["max_effective_tau_us"]) for r in settled), 40)
        self.assertGreaterEqual(min(float(r["confirmed_for_us"]) for r in settled), 40)
        # Every copy the screen forecast to settle was rerun and settled, and all 27 rows forecast to pass do pass.
        done = {(r["corner_tag"], r["start"], r["tau_frac"], r["sign"]) for r in settled}
        open_copies = {(r["corner_tag"], r["start"], r["tau_frac"], r["sign"]) for r in forecast
                       if (r["corner_tag"], r["start"], r["tau_frac"]) in planned}
        self.assertEqual((len(open_copies), len(open_copies - done)), R16_FORECAST_COPIES)

        def passing(name):
            with (corners / name / "trips.csv").open() as fh:
                return {(r["corner_tag"], r["sign"]) for r in csv.DictReader(fh)
                        if r["fref_hz"] == "2.44e+07" and r["verdict"] == "pass"}

        before, after = passing("sustained-r15"), passing("sustained-r16")
        self.assertTrue(before < after and chosen <= after and not chosen & before)
        # One more row passes, which the screen did not list: its release copy had failed the final margin.
        self.assertEqual(after - before - chosen, {(R16_UNFORECAST_COPY[0], R16_UNFORECAST_COPY[2])})
        unlisted = [r for r in runs if (r["corner_tag"], r["start"], r["tau_frac"], r["sign"]) not in open_copies]
        self.assertEqual(Counter(r["evidence"] for r in unlisted if r["settled"] != "1"),
                         {"final VWIN margin insufficient": 2})
        self.assertEqual(len(after), R16_PASSES_24MHZ)

    def test_r16_screens_find_no_contradicted_call_and_no_passing_copy_that_later_switches(self):
        new = t.HERE.parent / "corners/sustained-r16"
        with (new / "prefix_check.csv").open() as fh:
            checks = list(csv.DictReader(fh))
        self.assertEqual({r["contradicted"] for r in checks}, {"0"})
        drift = Counter()
        for r in checks:
            if "checkpoint drift" in r["call"].replace("-", " "):
                drift[r["corner_class"]] += int(r["calls"])
        # The reruns add no -40 C corner, so both cold classes keep their RECORD-015 counts.
        self.assertEqual(drift, R16_PREFIX_DRIFT_CALLS)
        self.assertEqual({k: drift[k] for k in ("cold other", "cold res_wcs")},
                         {k: R15_PREFIX_DRIFT_CALLS[k] for k in ("cold other", "cold res_wcs")})
        for name, passing, closest in (("margin_screen.csv", R16_PASSING_CHECKPOINTS, R15_CLOSEST_SLACK_V),
                                       ("margin_screen_measured_extreme.csv", *R16_CANDIDATE)):
            with self.subTest(screen=name), (new / name).open() as fh:
                screen = list(csv.DictReader(fh))
                leaving = [r for r in screen if r["continuation"] == "leaves the rail"]
                # No checkpoint that passes either margin is followed by a rail change.
                self.assertEqual((sum(int(r["flat_checkpoints"]) for r in leaving), {r["pass_margin"] for r in leaving}),
                                 (R15_LEAVING_CHECKPOINTS, {"0"}))
                self.assertEqual(max(float(r["max_slack_v"]) for r in leaving), closest)
                self.assertEqual(sum(int(r["pass_margin"]) for r in screen), passing)
        with (new / "settle_reach.csv").open() as fh:
            reach = [float(r["reach_low_frac"]) for r in csv.DictReader(fh) if r["trip"] == "release"]
        self.assertLessEqual(max(reach), t.MAX_BRACKET)

    def r17_merged(self, tmp):
        corners = t.HERE.parent / "corners"
        merged = Path(tmp) / "all.csv"
        data = (corners / "sustained/checkpoints.csv").read_bytes()
        for name in R17_SETS:
            with gzip.open(corners / name / "checkpoints.csv.gz", "rb") as fh:
                data += fh.read().split(b"\n", 1)[1]
        merged.write_bytes(data)
        return merged

    def test_r17_grids_replay_and_the_candidate_only_adds_to_the_grid_of_record(self):
        corners = t.HERE.parent / "corners"
        new = corners / "sustained-r17"
        with tempfile.TemporaryDirectory() as tmp:
            merged = self.r17_merged(tmp)
            points, trips, old, diff, extreme, grid = (Path(tmp) / n for n in ("p.csv", "t.csv", "o.csv", "d.csv",
                                                                               "e.csv", "g.csv"))
            sustained.replay(merged, points, trips, cycle_calls=True, checkpoint_drift=True)
            self.assertEqual(points.read_bytes(), (new / "observations.csv").read_bytes())
            self.assertEqual(trips.read_bytes(), (new / "trips.csv").read_bytes())
            sustained.replay(merged, extreme, old, cycle_calls=True)
            self.assertEqual(old.read_bytes(), (new / "trips_record013_calls.csv").read_bytes())
            sustained.changes(old, trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "checkpoint_drift_changes.csv").read_bytes())
            sustained.changes(corners / "sustained-r16/trips.csv", trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "new_run_changes.csv").read_bytes())
            sustained.replay(merged, extreme, old)
            with old.open() as fh:
                default = Counter(r["verdict"] for r in csv.DictReader(fh))
            # The candidate grid and its differences. No grid of record reads the candidate.
            sustained.replay(merged, extreme, grid, cycle_calls=True, checkpoint_drift=True, extreme_margin=True)
            self.assertEqual(grid.read_bytes(), (new / "trips_measured_extreme_candidate.csv").read_bytes())
            sustained.changes(trips, grid, diff)
            self.assertEqual(diff.read_bytes(), (new / "measured_extreme_changes.csv").read_bytes())
            with points.open() as a, extreme.open() as b:
                pairs = list(zip(csv.DictReader(a), csv.DictReader(b)))

        def verdicts(name):
            with (new / name).open() as fh:
                return Counter((r["fref_hz"], r["verdict"]) for r in csv.DictReader(fh))

        def expected(passes):
            return {(f, v): n for f in ("3.5e+06", "2.44e+07", "5e+07")
                    for v, n in (("pass", passes.get(f, 0)), ("unresolved", 270 - passes.get(f, 0))) if n}

        self.assertEqual(default, {"pass": 29, "unresolved": 781})
        self.assertEqual(verdicts("trips_record013_calls.csv"), expected(R17_RECORD013_PASSES))
        self.assertEqual(verdicts("trips.csv"), expected(R17_PASSES))
        self.assertEqual(verdicts("trips_measured_extreme_candidate.csv"), expected(R17_CANDIDATE_PASSES))
        # An observation that the grid's calls settle is the same row under the candidate: same call, same
        # evidence and same confirmation. Every observation that the candidate adds names it in its evidence.
        self.assertEqual(len(pairs), len({(a["deck_sha256"], a["trace_sha256"], a["sign"], a["run_status"])
                                          for a, _ in pairs}))
        moves = Counter()
        for a, b in pairs:
            if a["settled"] == "1":
                self.assertEqual(a, b)
            elif a != b:
                self.assertEqual({k for k in a if a[k] != b[k]} - {"settled", "evidence", "bounded_final",
                                                                    "confirmed_for_us"}, set())
                moves[a["fref_hz"], a["evidence"], b["settled"] + " " + b["evidence"]] += 1
                if b["settled"] == "1":
                    self.assertEqual(b["evidence"], "measured-extreme bounded call confirmed over 40 us")
                    self.assertEqual((b["rail_switches"], b["bad_drive_cycles"], b["contradicted_calls"]),
                                     ("0", "0", "0"))
                    self.assertGreaterEqual(float(b["confirmed_for_us"]), 40)
                    self.assertLessEqual(float(b["max_effective_tau_us"]), 40)
        self.assertEqual(dict(moves), R17_CANDIDATE_MOVES)
        # The candidate moves verdicts from unresolved to pass only, and removes no edge.
        with (new / "measured_extreme_changes.csv").open() as fh:
            moved = list(csv.DictReader(fh))
        self.assertFalse([r for r in moved if r["after"] in ("NA", "0", "miss", "missing")])
        self.assertEqual({(r["before"], r["after"]) for r in moved if r["column"] == "verdict"}, {("unresolved", "pass")})
        self.assertEqual(Counter(r["fref_hz"] for r in moved if r["column"] == "verdict"),
                         {f: n - R17_PASSES.get(f, 0) for f, n in R17_CANDIDATE_PASSES.items()
                          if n - R17_PASSES.get(f, 0)})
        # The new runs remove no confirmed endpoint and produce no miss.
        with (new / "new_run_changes.csv").open() as fh:
            moved = list(csv.DictReader(fh))
        self.assertFalse([r for r in moved if r["after"] in ("NA", "0", "miss", "missing")])
        self.assertEqual({(r["before"], r["after"]) for r in moved if r["column"] == "verdict"} - {("unresolved", "pass")},
                         set())
        # Every pass of either grid keeps both brackets in band and at most 1% wide, with the separation,
        # floor and rail flags set.
        limit = Decimal(str(t.MAX_BRACKET))
        for name in ("trips.csv", "trips_measured_extreme_candidate.csv"):
            with (new / name).open() as fh:
                passes = [r for r in csv.DictReader(fh) if r["verdict"] == "pass"]
            for r in passes:
                self.assertEqual((r["a_grade"], r["d_grade"], r["floor"], r["hys_ok"], r["steady"], r["reach"]),
                                 ("pass", "pass", "1", "1", "1", "1"))
                for p in ("a", "d"):
                    self.assertLessEqual(Decimal(r[f"{p}_hi_frac"]) - Decimal(r[f"{p}_lo_frac"]), limit)
                self.assertGreaterEqual(float(r["sep_lo_ns"]), float(r["sep_limit_ns"]))

    def r17_runs(self):
        """The new sign-traces by job letter, with their observation under the grid's calls and the candidate."""
        new = t.HERE.parent / "corners/sustained-r17"
        grid = {t.d.tag_of(c): c for c in t.corners()}
        thresholds, imax = t.load_thresholds(), t.load_imax()
        with tempfile.TemporaryDirectory() as tmp:
            saved = Path(tmp) / "new.csv"
            with gzip.open(new / "checkpoints.csv.gz", "rb") as fh:
                saved.write_bytes(fh.read())
            traces = sustained.read_traces(saved)
        runs = []
        for blocks in traces:
            first = blocks[0]
            tag, freq, stop = first["corner_tag"], first["fref_hz"], float(first["tstop_s"])
            job = {"3.5e+06": "z", "5e+07": "x"}.get(freq, "v")
            how = dict(cycle_calls=True, checkpoint_drift=True)
            rule, candidate = (dict(zip(sustained.POINT, sustained.point(blocks, grid[tag][4], thresholds[tag],
                                                                         imax[tag], extreme_margin=e, **how)))
                               for e in (False, True))
            runs.append((job, blocks, rule, candidate, (grid[tag], thresholds[tag], imax[tag])))
        return runs

    def test_r17_runs_are_the_planned_widths_and_every_completed_copy_has_a_verified_drive(self):
        new = t.HERE.parent / "corners/sustained-r17"
        runs = self.r17_runs()
        with (t.HERE.parent / "corners/sustained-r16/unlaunched_points.csv").open() as fh:
            planned = {(r["corner_tag"], t.STARTS[r["start"]][0], "%.5f" % float(r["tau_frac"]), "%g" % float(r["fref_hz"]))
                       for r in csv.DictReader(fh)}
        with (new / "continuation_forecast_measured_extreme.csv").open() as fh:
            forecast = [r for r in csv.DictReader(fh) if r["fref_hz"] == "3.5e+06"]
        # The 3.5 MHz job reruns the one open width of every corner where the candidate screen of the RECORD-016
        # checkpoints forecasts both signs to pass and lists a single width.
        by_corner = {}
        for r in forecast:
            by_corner.setdefault(r["corner_tag"], []).append(r)
        pilot = {(tag, rows[0]["start"], rows[0]["tau_frac"], "3.5e+06") for tag, rows in by_corner.items()
                 if {r["sign"]: r["row_if_confirmed"] for r in rows} == {"neg": "pass", "pos": "pass"}
                 and len({(r["start"], r["tau_frac"]) for r in rows}) == 1}
        self.assertEqual((len(pilot), sum("_m40_" in k[0] and "res_wcs" in k[0] for k in pilot)), (32, 8))
        ran = Counter()
        for job, blocks, rule, _, _ in runs:
            first = blocks[0]
            key = (first["corner_tag"], first["start"], first["tau_frac"], first["fref_hz"])
            self.assertIn(key, pilot if job == "z" else planned)
            ran[job, rule["run_status"]] += 1
            if rule["run_status"] == "pass":
                self.assertEqual(rule["bad_drive_cycles"], 0)
        self.assertEqual(dict(ran), R17_JOBS)
        self.assertEqual(Counter((job, rule["run_status"], rule["settled"], rule["evidence"])
                                 for job, _, rule, _, _ in runs if job != "z"), R17_EVIDENCE)
        with (new / "unlaunched_points.csv").open() as fh:
            left = {(r["corner_tag"], t.STARTS[r["start"]][0], "%.5f" % float(r["tau_frac"]), "%g" % float(r["fref_hz"]))
                    for r in csv.DictReader(fh)}
        done = {(b[0]["corner_tag"], b[0]["start"], b[0]["tau_frac"], b[0]["fref_hz"]) for _, b, _, _, _ in runs}
        # Every planned width either ran or is listed as not collected.
        self.assertEqual(left | done, planned | pilot)
        self.assertFalse(left & done)

    def test_r17_long_cold_traces_stay_inside_the_travel_projected_at_their_supporting_call(self):
        seen, prefix_calls = {}, 0
        for job, blocks, rule, candidate, (cor, thresholds, imax) in self.r17_runs():
            if job != "v":
                continue
            first = blocks[0]
            freq = float(first["fref_hz"])
            self.assertEqual((cor[1], cor[3], first["fref_hz"]), ("res_wcs", -40, "2.44e+07"))
            self.assertGreaterEqual(float(first["tstop_s"]), 160e-6)
            key = (first["corner_tag"], first["start"], first["tau_frac"], first["sign"])
            if rule["run_status"] != "pass":
                seen[key] = (rule["run_status"],)
                continue
            # These runs need no candidate: it gives the same observation as the grid's calls.
            self.assertEqual(candidate, rule)
            self.assertEqual((rule["settled"], rule["rail_switches"], rule["contradicted_calls"]), (1, 0, 0))
            # Every prefix that the rule settles is held by the whole recorded continuation.
            calls = [held for call, held, _ in prefix_check.prefixes(blocks, cor[4], thresholds, imax, True) if call]
            self.assertTrue(calls and all(calls))
            prefix_calls += len(calls)
            ends = [int(b["end_cycle"]) for b in blocks]
            means = [float(b["vwin_final_avg_v"]) for b in blocks]
            # The checkpoint of the supporting call, from the time that the rule says it was confirmed for.
            after = float(rule["confirmed_for_us"])
            k = min(range(1, len(ends)), key=lambda i: abs((ends[-1] - ends[i]) / freq * 1e6 - after))
            self.assertLess(abs((ends[-1] - ends[k]) / freq * 1e6 - after), 2e6 / freq)
            projected = (max(abs(means[k] - means[k - 1]), t.DRIFT_RES) * t.TAU_MAX * freq / (ends[k] - ends[k - 1]))
            toward = -1 if rule["state"] == "IN" else 1
            approach = max(toward * (m - means[k]) for m in means[k:])
            # The later means travel toward the flipping threshold by less than a tenth of the projection,
            # and the checkpoint means of the last 80 us agree within 1 uV.
            self.assertLess(approach, 0.1 * projected)
            late = [m for e, m in zip(ends, means) if e >= ends[-1] - 80e-6 * freq]
            self.assertLess(max(late) - min(late), 1e-6)
            margin = means[-1] - thresholds[1] if rule["state"] == "IN" else thresholds[0] - means[-1]
            seen[key] = (rule["evidence"], round(ends[k] / freq * 1e6, 1), round(after, 1), round(projected * 1e3, 2),
                         round(approach * 1e3, 2), round(margin * 1e3, 1), float(rule["max_effective_tau_us"]))
        self.assertEqual(seen, R17_LONG)
        self.assertEqual(prefix_calls, R17_LONG_PREFIX_CALLS)

    def test_r17_screens_find_no_contradicted_call_with_or_without_the_candidate_guard(self):
        new = t.HERE.parent / "corners/sustained-r17"
        found = {}
        for name in ("prefix_check.csv", "prefix_check_measured_extreme.csv",
                     "prefix_check_measured_extreme_no_guard.csv"):
            with (new / name).open() as fh:
                checks = list(csv.DictReader(fh))
            self.assertEqual({r["contradicted"] for r in checks}, {"0"})
            drift, extreme = Counter(), Counter()
            for r in checks:
                call = r["call"].replace("-", " ")
                if "measured extreme" in call:
                    extreme[r["corner_class"]] += int(r["calls"])
                elif "checkpoint drift" in call:
                    drift[r["corner_class"]] += int(r["calls"])
            found[name] = (sum(int(r["calls"]) for r in checks), dict(drift), dict(extreme))
        self.assertEqual(found, R17_PREFIX)
        # The candidate takes no call from the grid's calls: with its guard every other kind keeps its count in
        # every class. With the guard at zero the calls that depend on the checkpoint-drift test still do. Some
        # moving-away calls go: a guard-free margin that a rail change follows is a contradicted bounded call,
        # and the rule then settles nothing on that copy (see the guard-free test below).
        self.assertFalse(found["prefix_check.csv"][2])
        self.assertEqual({found[name][1] == found["prefix_check.csv"][1] for name in found}, {True})

        def others(name):
            with (new / name).open() as fh:
                return {(r["fref_hz"], r["corner_class"], r["call"]): r["calls"] for r in csv.DictReader(fh)
                        if "measured-extreme" not in r["call"]}

        self.assertEqual(others("prefix_check_measured_extreme.csv"), others("prefix_check.csv"))
        lost = {k: int(v) - int(others("prefix_check_measured_extreme_no_guard.csv")[k])
                for k, v in others("prefix_check.csv").items()}
        self.assertEqual(({k[2] for k, v in lost.items() if v}, sum(lost.values())),
                         ({"moving away, sustained rail"}, R17_NO_GUARD_MOVING_AWAY_LOST))
        screens = {}
        for name in ("margin_screen.csv", "margin_screen_measured_extreme.csv"):
            with (new / name).open() as fh:
                screen = list(csv.DictReader(fh))
            leaving = [r for r in screen if r["continuation"] == "leaves the rail"]
            # No checkpoint that passes either margin test alone is followed by a rail change.
            self.assertEqual({r["pass_margin"] for r in leaving}, {"0"})
            screens[name] = (sum(int(r["flat_checkpoints"]) for r in leaving),
                             max(float(r["max_slack_v"]) for r in leaving), sum(int(r["pass_margin"]) for r in screen))
        self.assertEqual(screens, R17_SCREENS)
        with (new / "settle_reach.csv").open() as fh:
            reach = [float(r["reach_low_frac"]) for r in csv.DictReader(fh) if r["trip"] == "release"]
        self.assertLessEqual(max(reach), t.MAX_BRACKET)

    def test_r17_a_guard_free_candidate_margin_precedes_a_rail_change_only_inside_the_confirmation_time(self):
        grid = {t.d.tag_of(c): c for c in t.corners()}
        thresholds, imax = t.load_thresholds(), t.load_imax()
        with tempfile.TemporaryDirectory() as tmp:
            traces = sustained.read_traces(self.r17_merged(tmp))
        copies, gaps, slacks, settled, flagged = set(), [], [], 0, [0, 0]
        for blocks in traces:
            first = blocks[0]
            tag, freq = first["corner_tag"], float(first["fref_hz"])
            vsup, how = grid[tag][4], (thresholds[tag], imax[tag])
            if (first["run_status"] != "pass"
                    or dict(zip(sustained.POINT, sustained.point(blocks, vsup, *how)))["bad_drive_cycles"]):
                continue
            rails = [sustained.block_rail(r, vsup) for r in blocks]
            stop = int(blocks[-1]["end_cycle"])
            for leaves, left, _, after in margin_screen.checkpoints(blocks, vsup, *how, measured=True):
                # `left` is the margin after travel and GUARD. Without the guard these checkpoints pass.
                if leaves and left + t.GUARD > 0:
                    off = next(b for b, r in zip(blocks, rails) if r != rails[0])
                    copies.add((first["deck_sha256"], first["trace_sha256"], first["sign"]))
                    gaps.append((int(off["end_cycle"]) - (stop - after)) / freq * 1e6)
                    slacks.append(left + t.GUARD)
            if (first["deck_sha256"], first["trace_sha256"], first["sign"]) in copies:
                settled += sum(call is not None and not held for call, held, _ in
                               prefix_check.prefixes(blocks, vsup, *how, True, True, 0.))
                rule, guarded, bare = (dict(zip(sustained.POINT, sustained.point(
                    blocks, vsup, *how, cycle_calls=True, checkpoint_drift=True, **extra)))
                    for extra in ({}, {"extreme_margin": True}, {"extreme_margin": True, "candidate_guard": 0.}))
                # With its guard the candidate changes nothing on such a copy. Without it the rule marks each
                # of those margins as a bounded call that the later dwell contradicts, and settles nothing.
                self.assertEqual(guarded, rule)
                self.assertEqual((bare["settled"], bare["evidence"]), (0, "earlier settled call contradicted"))
                flagged[0] += bare["contradicted_calls"] - rule["contradicted_calls"]
                flagged[1] += rule["settled"]
        # The copy has left its rail by the end of a checkpoint that closes less than TAU_MAX after each such
        # checkpoint, so the rule never has its 40 us of confirmation: no settled prefix is contradicted.
        self.assertEqual((len(copies), len(gaps), round(max(gaps), 1), round(max(slacks) * 1e3, 1), settled),
                         R17_GUARD_FREE)
        self.assertLess(max(gaps), t.TAU_MAX * 1e6)
        # Every guard-free margin is flagged, and the flag costs the observations that the grid's calls settle
        # on the rail those copies moved to.
        self.assertEqual(flagged, [len(gaps), R17_GUARD_FREE_SETTLED_BY_GRID])

    def r18_merged(self, tmp):
        corners = t.HERE.parent / "corners"
        merged = Path(tmp) / "all.csv"
        data = (corners / "sustained/checkpoints.csv").read_bytes()
        for name in R18_SETS:
            with gzip.open(corners / name / "checkpoints.csv.gz", "rb") as fh:
                data += fh.read().split(b"\n", 1)[1]
        merged.write_bytes(data)
        return merged

    def test_r18_grids_replay_and_the_candidate_passes_rows_at_3mhz5_for_the_first_time(self):
        corners = t.HERE.parent / "corners"
        new = corners / "sustained-r18"
        with tempfile.TemporaryDirectory() as tmp:
            merged = self.r18_merged(tmp)
            points, trips, old, diff, extreme, grid, default = (Path(tmp) / n for n in (
                "p.csv", "t.csv", "o.csv", "d.csv", "e.csv", "g.csv", "f.csv"))
            sustained.replay(merged, points, trips, cycle_calls=True, checkpoint_drift=True)
            self.assertEqual(points.read_bytes(), (new / "observations.csv").read_bytes())
            self.assertEqual(trips.read_bytes(), (new / "trips.csv").read_bytes())
            sustained.replay(merged, extreme, old, cycle_calls=True)
            self.assertEqual(old.read_bytes(), (new / "trips_record013_calls.csv").read_bytes())
            sustained.changes(old, trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "checkpoint_drift_changes.csv").read_bytes())
            sustained.changes(corners / "sustained-r17/trips.csv", trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "new_run_changes.csv").read_bytes())
            sustained.replay(merged, extreme, default)
            with default.open() as fh:
                self.assertEqual(Counter(r["verdict"] for r in csv.DictReader(fh)), {"pass": 29, "unresolved": 781})
            # The candidate grid and its differences. No grid of record reads the candidate.
            sustained.replay(merged, extreme, grid, cycle_calls=True, checkpoint_drift=True, extreme_margin=True)
            self.assertEqual(grid.read_bytes(), (new / "trips_measured_extreme_candidate.csv").read_bytes())
            sustained.changes(trips, grid, diff)
            self.assertEqual(diff.read_bytes(), (new / "measured_extreme_changes.csv").read_bytes())
            with points.open() as a, extreme.open() as b:
                pairs = list(zip(csv.DictReader(a), csv.DictReader(b)))

        def verdicts(name):
            with (new / name).open() as fh:
                return Counter((r["fref_hz"], r["verdict"]) for r in csv.DictReader(fh))

        def expected(passes):
            return {(f, v): n for f in ("3.5e+06", "2.44e+07", "5e+07")
                    for v, n in (("pass", passes.get(f, 0)), ("unresolved", 270 - passes.get(f, 0))) if n}

        self.assertEqual(verdicts("trips_record013_calls.csv"), expected(R17_RECORD013_PASSES))
        self.assertEqual(verdicts("trips.csv"), expected(R18_PASSES))
        self.assertEqual(verdicts("trips_measured_extreme_candidate.csv"), expected(R18_CANDIDATE_PASSES))
        # An observation that the grid's calls settle is the same row under the candidate: same call, same
        # evidence and same confirmation. Every observation that the candidate adds names it in its evidence.
        self.assertEqual(len(pairs), len({(a["deck_sha256"], a["trace_sha256"], a["sign"], a["run_status"])
                                          for a, _ in pairs}))
        moves = Counter()
        for a, b in pairs:
            if a["settled"] == "1":
                self.assertEqual(a, b)
            elif a != b:
                self.assertEqual({k for k in a if a[k] != b[k]} - {"settled", "evidence", "bounded_final",
                                                                  "confirmed_for_us"}, set())
                moves[a["fref_hz"], a["evidence"], b["settled"] + " " + b["evidence"]] += 1
                if b["settled"] == "1":
                    self.assertEqual(b["evidence"], R18_EXTREME)
                    self.assertEqual((b["rail_switches"], b["bad_drive_cycles"], b["contradicted_calls"]),
                                     ("0", "0", "0"))
                    self.assertGreaterEqual(float(b["confirmed_for_us"]), 40)
                    self.assertLessEqual(float(b["max_effective_tau_us"]), 40)
        self.assertEqual(dict(moves), R18_CANDIDATE_MOVES)
        self.assertEqual((len(pairs), sum(a["settled"] != b["settled"] for a, b in pairs)), R18_OBSERVATIONS)
        # The moves above exclude observations that already failed for the same reason.
        reasons = Counter(b["evidence"] for _, b in pairs if b["fref_hz"] == "3.5e+06")
        self.assertEqual(reasons["40 us decay bound unsupported on final rail"], 94)
        self.assertEqual(reasons["settling call lacks confirming continuation"], 264)
        # The candidate moves verdicts from unresolved to pass only, and removes no edge.
        with (new / "measured_extreme_changes.csv").open() as fh:
            moved = list(csv.DictReader(fh))
        self.assertFalse([r for r in moved if r["after"] in ("NA", "0", "miss", "missing")])
        self.assertEqual({(r["before"], r["after"]) for r in moved if r["column"] == "verdict"}, {("unresolved", "pass")})
        self.assertEqual(Counter(r["fref_hz"] for r in moved if r["column"] == "verdict"),
                         {f: n - R18_PASSES.get(f, 0) for f, n in R18_CANDIDATE_PASSES.items()
                          if n - R18_PASSES.get(f, 0)})
        # The reruns close open attempts below the release lower edges from earlier 121.14 us traces.
        with (corners / "sustained-r17/trips_measured_extreme_candidate.csv").open() as fh:
            before = {(r["corner_tag"], r["fref_hz"], r["sign"]): r for r in csv.DictReader(fh)}
        with (new / "trips_measured_extreme_candidate.csv").open() as fh:
            after = {(r["corner_tag"], r["fref_hz"], r["sign"]): r for r in csv.DictReader(fh)}
        self.assertEqual({k for k in after if after[k]["verdict"] != before[k]["verdict"]},
                         {k for k in after if before[k]["verdict"] == "unresolved" and after[k]["verdict"] == "pass"})
        self.assertEqual(Counter(k[1] for k in after if after[k]["verdict"] != before[k]["verdict"]), {"3.5e+06": 62, "5e+07": 2})
        releases = {(b["corner_tag"], b["sign"], b["tau_frac"]) for _, b in pairs
                    if b["fref_hz"] == "3.5e+06" and b["start"] == "charged" and b["state"] == "IN"
                    and b["settled"] == "1" and round(float(b["tstop_s"]) * 1e6, 2) == 121.14}
        reruns = {(tag, sign): width for tag, _, width, sign in R18_Z}
        for k in after:
            if after[k]["verdict"] != before[k]["verdict"] and k[1] == "3.5e+06":
                tag, _, sign = k
                edge, width = before[k]["d_lo_frac"], reruns[tag, sign]
                self.assertIn((tag, sign, edge), releases)
                self.assertEqual(before[k]["note"], f"charged {width}: settling call lacks confirming continuation")
                self.assertIn(Decimal(edge) - Decimal(width), (Decimal("0.00480"), Decimal("0.00490")))
                self.assertEqual([after[k][c] for c in ("a_lo_frac", "a_hi_frac", "d_lo_frac", "d_hi_frac", "a_grade", "d_grade")],
                                 [before[k][c] for c in ("a_lo_frac", "a_hi_frac", "d_lo_frac", "d_hi_frac", "a_grade", "d_grade")])
        # The two the candidate gains at 50 MHz are the two rows that the grid gains.
        with (new / "trips.csv").open() as fh:
            self.assertEqual({k for k in after if after[k]["verdict"] != before[k]["verdict"] and k[1] == "5e+07"},
                             {(r["corner_tag"], r["fref_hz"], r["sign"]) for r in csv.DictReader(fh) if r["verdict"] == "pass"}
                             - {k for k, r in before.items() if r["verdict"] == "pass"})
        # The new runs remove no confirmed endpoint and produce no miss.
        with (new / "new_run_changes.csv").open() as fh:
            moved = list(csv.DictReader(fh))
        self.assertFalse([r for r in moved if r["after"] in ("NA", "0", "miss", "missing")])
        self.assertEqual({(r["before"], r["after"]) for r in moved if r["column"] == "verdict"} - {("unresolved", "pass")},
                         set())
        # Every pass of either grid keeps both brackets in band and at most 1% wide, with the separation,
        # floor and rail flags set.
        limit = Decimal(str(t.MAX_BRACKET))
        for name in ("trips.csv", "trips_measured_extreme_candidate.csv"):
            with (new / name).open() as fh:
                passes = [r for r in csv.DictReader(fh) if r["verdict"] == "pass"]
            for r in passes:
                self.assertEqual((r["a_grade"], r["d_grade"], r["floor"], r["hys_ok"], r["steady"], r["reach"]),
                                 ("pass", "pass", "1", "1", "1", "1"))
                for p in ("a", "d"):
                    self.assertLessEqual(Decimal(r[f"{p}_hi_frac"]) - Decimal(r[f"{p}_lo_frac"]), limit)
                self.assertGreaterEqual(float(r["sep_lo_ns"]), float(r["sep_limit_ns"]))
        # The first 3.5 MHz passes under any call: at 32 corners, 30 with both signs.
        with (new / "trips_measured_extreme_candidate.csv").open() as fh:
            passes = [r for r in csv.DictReader(fh) if r["verdict"] == "pass" and r["fref_hz"] == "3.5e+06"]
        self.assertEqual((len(passes), len({r["corner_tag"] for r in passes}),
                          Counter(Counter(r["corner_tag"] for r in passes).values())),
                         (62, 32, {2: 30, 1: 2}))
        self.assertEqual(Counter(r["sign"] for r in passes), {"neg": 31, "pos": 31})
        self.assertEqual((min(float(r["sep_lo_ns"]) for r in passes), min(Decimal(r["d_lo_frac"]) for r in passes),
                          max(Decimal(r["d_hi_frac"]) for r in passes)), (29.71, Decimal("0.28840"), Decimal("0.30460")))
        self.assertEqual({r["corner_tag"] for r in passes} - {(r["corner_tag"]) for r in passes
                                                             if (r["corner_tag"], "neg") in {(p["corner_tag"], p["sign"]) for p in passes}
                                                             and (r["corner_tag"], "pos") in {(p["corner_tag"], p["sign"]) for p in passes}},
                         {"mos_ff_res_wcs_cap_wcs_m40_3V", "mos_ss_res_bcs_cap_bcs_m40_3p6V"})

    def r18_runs(self):
        """The new sign-traces by job letter, with their observation under the grid's calls and the candidate."""
        new = t.HERE.parent / "corners/sustained-r18"
        grid = {t.d.tag_of(c): c for c in t.corners()}
        thresholds, imax = t.load_thresholds(), t.load_imax()
        with tempfile.TemporaryDirectory() as tmp:
            saved = Path(tmp) / "new.csv"
            with gzip.open(new / "checkpoints.csv.gz", "rb") as fh:
                saved.write_bytes(fh.read())
            traces = sustained.read_traces(saved)
        runs = []
        for blocks in traces:
            first = blocks[0]
            tag, freq = first["corner_tag"], first["fref_hz"]
            job = {"3.5e+06": "z", "5e+07": "x"}[freq]
            how = dict(cycle_calls=True, checkpoint_drift=True)
            rule, candidate = (dict(zip(sustained.POINT, sustained.point(blocks, grid[tag][4], thresholds[tag],
                                                                          imax[tag], extreme_margin=e, **how)))
                               for e in (False, True))
            runs.append((job, blocks, rule, candidate, (grid[tag], thresholds[tag], imax[tag])))
        return runs

    def test_r18_archived_points_rebuild_disjoint_split_sign_requests(self):
        new = t.HERE.parent / "corners/sustained-r18"
        with (new / "fleet_attempts.csv").open() as fh:
            attempts = list(csv.DictReader(fh))
        self.assertEqual(Counter(r["withdrawn"] for r in attempts), {"yes": 1, "no": 3})
        launched = {r["job"]: r for r in attempts if r["withdrawn"] == "no"}
        scheduled = set()
        with tarfile.open(new / "requests-and-receipts.tar.xz") as archive, tempfile.TemporaryDirectory() as tmp:
            for job, freq, timeout in (("x27", 50e6, 3000), ("z00", 3.5e6, 1000), ("z01", 3.5e6, 1000)):
                with self.subTest(job=job):
                    work = Path(tmp) / job
                    work.mkdir()
                    points = work / "points.csv"
                    rows = archive.extractfile(f"{job}/points.csv").read()
                    points.write_bytes(rows)
                    args = argparse.Namespace(work=work, fref=freq, netlist=t.SNAPSHOT, points=points,
                                              shard="0/1", shard_by_corner=False, split_signs=True, legacy_starts=False,
                                              timeout=timeout, stim="pfd", trace=True, trtol=1, gear=True, pwl=True)
                    with contextlib.redirect_stdout(io.StringIO()):
                        t.cmd_ladder_build(args)
                    request = json.loads((work / "request/request.json").read_text())
                    ids = [deck["id"] for deck in request["decks"]]
                    self.assertEqual(len(ids), 2 * len(rows.splitlines()))
                    report = json.loads((new / "reports" / f"{job}.json").read_text())
                    self.assertEqual(launched[job]["fleet_job_id"], report["environment"]["remote"]["job_id"])
                    self.assertEqual((float(launched[job]["fref_hz"]), int(launched[job]["decks"])), (freq, len(ids)))
                    self.assertEqual(len(ids), report["unit_count"])
                    self.assertCountEqual(ids, [unit["id"] for unit in report["units"]])
                    self.assertEqual(request, json.load(archive.extractfile(f"{job}/request/request.json")))
                    self.assertEqual(json.loads((work / "meta.json").read_text()),
                                     json.load(archive.extractfile(f"{job}/meta.json")))
                    self.assertTrue(scheduled.isdisjoint(ids))
                    scheduled.update(ids)
        self.assertEqual(len(scheduled), 72)

    def test_r18_runs_are_the_widths_record017_left_unlaunched_and_every_completed_copy_has_a_verified_drive(self):
        new = t.HERE.parent / "corners/sustained-r18"
        runs = self.r18_runs()
        with (t.HERE.parent / "corners/sustained-r17/unlaunched_points.csv").open() as fh:
            left = [r for r in csv.DictReader(fh)]
        planned = {(r["corner_tag"], t.STARTS[r["start"]][0], "%.5f" % float(r["tau_frac"]), "%g" % float(r["fref_hz"]))
                   for r in left if r["job"] == "x27"}
        with (t.HERE.parent / "corners/sustained-r17/continuation_forecast_measured_extreme.csv").open() as fh:
            forecast = [r for r in csv.DictReader(fh) if r["fref_hz"] == "3.5e+06"]
        # The 3.5 MHz job reruns the one open width of every corner where the candidate screen of the RECORD-016
        # checkpoints forecasts both signs to pass and lists a single width (RECORD-017's pilot).
        by_corner = {}
        for r in forecast:
            by_corner.setdefault(r["corner_tag"], []).append(r)
        pilot = {(tag, rows[0]["start"], rows[0]["tau_frac"], "3.5e+06") for tag, rows in by_corner.items()
                 if {r["sign"]: r["row_if_confirmed"] for r in rows} == {"neg": "pass", "pos": "pass"}
                 and len({(r["start"], r["tau_frac"]) for r in rows}) == 1}
        self.assertEqual((len(pilot), sum("_m40_" in k[0] and "res_wcs" in k[0] for k in pilot)), (32, 8))
        self.assertEqual({(r["corner_tag"], t.STARTS[r["start"]][0], "%.5f" % float(r["tau_frac"]), r["fref_hz"])
                         for r in left if r["job"] == "z00"}, pilot)
        ran, driven, seen = Counter(), Counter(), {}
        for job, blocks, rule, candidate, (cor, _, _) in runs:
            first = blocks[0]
            key = (first["corner_tag"], first["start"], first["tau_frac"], first["fref_hz"])
            self.assertIn(key, pilot if job == "z" else planned)
            ran[job, rule["run_status"]] += 1
            # Every copy ran to its requested stop or aborted; each drives every observed cycle and none leaves its rail:
            # a charged start holds LOCK low (IN), a discharged start holds it high (OUT).
            self.assertEqual(rule["bad_drive_cycles"], 0)
            # The count is that of the cycles whose drive was measured, not the exclusive end of the last block.
            self.assertEqual(rule["cycles_observed"], sum(len(b["cycle_lock_rails"]) for b in blocks))
            driven[job] += rule["cycles_observed"]
            if rule["run_status"] == "pass":
                rail = {"charged": "IN", "discharged": "OUT"}[first["start"]]
                self.assertEqual((rule["rail_switches"], rule["state"], float(first["tstop_s"]) * 1e6 >= 60), (0, rail, True))
            seen[job, first["corner_tag"], first["sign"], first["start"], first["tau_frac"]] = (rule, candidate)
        self.assertEqual(dict(ran), R18_JOBS)
        self.assertEqual(dict(driven), R18_DRIVEN_CYCLES)
        # Both planned lists are covered, both signs each.
        done = {(k[1], k[3], k[4], {"z": "3.5e+06", "x": "5e+07"}[k[0]], k[2]) for k in seen}
        self.assertEqual(done, {(*k, s) for k in planned | pilot for s in ("neg", "pos")})
        # 50 MHz: the four widths forecast two rows to pass, and those two pass; every copy settles under the grid's calls.
        for (job, tag, sign, start, frac), (rule, candidate) in seen.items():
            if job == "x":
                self.assertEqual(rule["settled"], 1)
                self.assertEqual(candidate, rule)
        self.assertEqual(Counter((rule["run_status"], rule["settled"], rule["evidence"])
                                 for (job, _, _, _, _), (rule, _) in seen.items() if job == "x"), R18_X_EVIDENCE)
        with (new / "trips.csv").open() as fh:
            trips = list(csv.DictReader(fh))
        minimum = min((Decimal(r["sep_lo_ns"]), r["corner_tag"], r["fref_hz"], r["sign"])
                      for r in trips if r["sep_lo_ns"] != "NA")
        self.assertEqual(minimum, (Decimal("2.010"), "mos_ss_res_bcs_cap_bcs_125_3V", "5e+07", "pos"))
        grid = {(r["corner_tag"], r["sign"]): r for r in trips if r["fref_hz"] == "5e+07"}
        self.assertEqual({(k[1], k[2]): grid[k[1], k[2]]["verdict"] for k in seen if k[0] == "x"}, R18_X_FORECAST)
        held = grid["mos_ss_res_bcs_cap_bcs_m40_3V", "pos"]
        self.assertEqual((held["a_lo_frac"], held["a_hi_frac"]), ("0.13210", "0.15490"))
        with (new.parent / "sustained-r17/continuation_screen.csv").open() as fh:
            needed = [float(r["needed_us"]) for r in csv.DictReader(fh) if r["fref_hz"] == "5e+07"
                      and ("x", r["corner_tag"], r["sign"], r["start"], r["tau_frac"]) in seen]
        self.assertEqual((len(needed), min(needed), max(needed)), (8, 56.08, 64.08))
        # 3.5 MHz: the grid's calls settle none of the 63 completed copies; the candidate settles 62 and refuses one
        # for a resolved decay above 40 us. The aborted copy bounds nothing.
        z = [(rule, candidate) for (job, _, _, _, _), (rule, candidate) in seen.items() if job == "z"]
        self.assertEqual(Counter((rule["run_status"], rule["settled"], rule["evidence"]) for rule, _ in z), R18_Z_EVIDENCE)
        self.assertEqual(Counter((c["run_status"], c["settled"], c["evidence"]) for _, c in z), R18_Z_CANDIDATE)
        # The candidate's forecast for each copy (RECORD-017, from the checkpoints through RECORD-016) against the outcome.
        fc = {(r["corner_tag"], r["start"], r["tau_frac"], r["sign"]): r["row_if_confirmed"] for r in forecast}
        with (new / "trips_measured_extreme_candidate.csv").open() as fh:
            cand = {(r["corner_tag"], r["sign"]): r["verdict"] for r in csv.DictReader(fh) if r["fref_hz"] == "3.5e+06"}
        outcome = Counter()
        for (job, tag, sign, start, frac), (rule, candidate) in seen.items():
            if job == "z":
                outcome[fc[tag, start, frac, sign], candidate["settled"], cand[tag, sign]] += 1
        self.assertEqual(outcome, {("pass", 1, "pass"): 62, ("pass", 0, "unresolved"): 2})

    def test_r18_runs_repeat_earlier_runs_and_only_their_continuation_is_new(self):
        # RECORD-018 is a continuation test: every copy repeats a completed run that the RECORD-016 screens read.
        corners = t.HERE.parent / "corners"
        runs = self.r18_runs()

        def key(blocks):
            return tuple(blocks[0][c] for c in ("corner_tag", "fref_hz", "sign", "start", "tau_frac"))

        found = {}
        for letter, (name, *_) in R18_OVERLAP.items():
            self.assertIn(name, R17_SETS)
            self.assertNotEqual(name, "sustained-r17")
            with tempfile.TemporaryDirectory() as tmp:
                saved = Path(tmp) / "earlier.csv"
                with gzip.open(corners / name / "checkpoints.csv.gz", "rb") as fh:
                    saved.write_bytes(fh.read())
                earlier = {key(b): b for b in sustained.read_traces(saved)}
            ends, shared, worst, added = set(), 0, 0.0, []
            copies = [run for run in runs if run[0] == letter]
            for _, blocks, rule, candidate, (cor, thresholds, imax) in copies:
                old = earlier[key(blocks)]
                freq = float(blocks[0]["fref_hz"])
                self.assertEqual(old[0]["run_status"], "pass")
                before, after = ({int(b["end_cycle"]): float(b["vwin_final_avg_v"]) for b in trace
                                  if b["vwin_final_avg_v"] != "NA"} for trace in (old, blocks))
                end = max(before) / freq * 1e6
                ends.add(round(end, 1))
                both = before.keys() & after.keys()
                shared += len(both)
                worst = max([worst] + [abs(before[c] - after[c]) for c in both])
                if rule["run_status"] == "pass":
                    added.append(max(after) / freq * 1e6 - end)
                if letter == "x":
                    continue
                # The candidate already makes its call on the earlier run and lacks only the confirming time.
                then = dict(zip(sustained.POINT, sustained.point(old, cor[4], thresholds, imax, cycle_calls=True,
                                                                 checkpoint_drift=True, extreme_margin=True)))
                self.assertEqual((then["settled"], then["evidence"]), (0, "settling call lacks confirming continuation"))
                if candidate["settled"] == 1:
                    self.assertLess(max(after) / freq * 1e6 - float(candidate["confirmed_for_us"]), end)
                elif rule["run_status"] == "pass":
                    self.assertEqual((blocks[0]["corner_tag"], blocks[0]["sign"]), (R18_Z_REFUSED[0], R18_Z_REFUSED[3]))
                    self.assertEqual(float(then["max_effective_tau_us"]), R18_Z_REFUSED_EARLIER_TAU)
            self.assertEqual(len(ends), 1)
            found[letter] = (name, len(copies), ends.pop(), shared, round(worst * 1e3, 2), round(min(added), 1),
                             round(max(added), 1))
        self.assertEqual(found, R18_OVERLAP)

    def test_r18_long_3mhz5_traces_settle_under_the_candidate_only_and_hold_their_rail(self):
        seen, prefix_calls, bare_calls, late_span, first_cut = {}, 0, 0, 0.0, float("inf")
        ripple = []
        for job, blocks, rule, candidate, (cor, thresholds, imax) in self.r18_runs():
            if job != "z":
                continue
            first = blocks[0]
            self.assertEqual((first["start"], first["fref_hz"]), ("charged", "3.5e+06"))
            key = (first["corner_tag"], first["start"], first["tau_frac"], first["sign"])
            if rule["run_status"] != "pass":
                seen[key] = ("aborted", rule["cycles_observed"])
                continue
            # The grid's calls settle nothing on these traces; the candidate settles every copy whose resolved decay
            # is at most 40 us, and names itself in the evidence.
            self.assertEqual((rule["settled"], rule["evidence"]), (0, "final VWIN margin insufficient"))
            self.assertEqual((rule["rail_switches"], rule["state"], rule["bad_drive_cycles"]), (0, "IN", 0))
            ripple.append(imax * float(first["tau_frac"]) / float(first["fref_hz"]) / t.C_WIN_MIN)
            calls = [held for call, held, _ in prefix_check.prefixes(blocks, cor[4], thresholds, imax, True, False) if call]
            self.assertFalse(calls)
            calls = [(call, held, left) for call, held, left in prefix_check.prefixes(blocks, cor[4], thresholds, imax, True, True)
                     if call]
            bare = [held for call, held, _ in prefix_check.prefixes(blocks, cor[4], thresholds, imax, True, True, 0.) if call]
            first_cut = min([first_cut] + [(int(blocks[-1]["end_cycle"]) - left) / float(first["fref_hz"]) for _, _, left in calls])
            prefix_calls += len(calls)
            bare_calls += len(bare)
            self.assertEqual(len(bare), len(calls))
            if candidate["settled"] != 1:
                # A copy whose resolved decay exceeds 40 us: the candidate settles no prefix of it either.
                seen[key] = ("refused", candidate["evidence"], float(candidate["max_effective_tau_us"]))
                self.assertFalse(calls)
                # Count only triples that clear the drift floor, including the outlier ending at cycle 239.
                checkpoints = [sustained.CheckpointCall(int(b["end_cycle"]), sustained.block_rail(b, cor[4]),
                                                        "IN", "IN", float(b["vwin_final_avg_v"]), 0., 0)
                               for b in blocks]
                resolved = sustained.decay_times(checkpoints, float(first["fref_hz"]))
                taus = {checkpoints[i].stop: tau * 1e6 for i, tau in resolved.items()}
                self.assertEqual(round(taus.pop(239), 3), R18_Z_REFUSED[4])
                self.assertNotIn(295, taus)
                self.assertEqual((len(taus), round(min(taus.values()), 1), round(max(taus.values()), 1)),
                                 (17, 8.4, 14.1))
                continue
            # No prefix call of the candidate is contradicted by the recorded continuation, with or without the guard.
            self.assertTrue(calls and all(held for _, held, _ in calls) and all(bare))
            self.assertEqual(candidate["evidence"], R18_EXTREME)
            self.assertEqual((candidate["rail_switches"], candidate["contradicted_calls"]), (0, 0))
            ends = [int(b["end_cycle"]) for b in blocks]
            means = [float(b["vwin_final_avg_v"]) for b in blocks]
            freq = float(first["fref_hz"])
            # The checkpoint of the supporting call, from the time that the rule says it was confirmed for.
            after = float(candidate["confirmed_for_us"])
            k = min(range(1, len(ends)), key=lambda i: abs((ends[-1] - ends[i]) / freq * 1e6 - after))
            self.assertLess(abs((ends[-1] - ends[k]) / freq * 1e6 - after), 2e6 / freq)
            projected = (max(abs(means[k] - means[k - 1]), t.DRIFT_RES) * t.TAU_MAX * freq / (ends[k] - ends[k - 1]))
            approach = max(means[k] - m for m in means[k:])       # IN: toward the threshold is downward
            # The later means travel toward the flipping threshold by less than 0.3 of the projection, the copy ends
            # at least 269 mV from that threshold, and the checkpoint means of the last 40 us stay within 1 mV.
            self.assertLess(approach, 0.3 * projected)
            self.assertGreaterEqual(projected * 1e3, 5.4)
            late = [m for e, m in zip(ends, means) if e >= ends[-1] - 40e-6 * freq]
            self.assertLess(max(late) - min(late), 1e-3)
            late_span = max(late_span, max(late) - min(late))
            margin = means[-1] - thresholds[1]
            self.assertGreaterEqual(margin, 0.269)
            seen[key] = (round(ends[k] / freq * 1e6, 1), round(after, 1), round(projected * 1e3, 2), round(approach * 1e3, 2),
                         round(margin * 1e3, 1), float(candidate["max_effective_tau_us"]))
        self.assertEqual(seen, {**R18_Z, R18_Z_REFUSED[:4]: ("refused", "40 us decay bound unsupported on final rail", R18_Z_REFUSED[4]),
                                R18_Z_ABORTED[:4]: ("aborted", R18_Z_ABORTED[4])})
        self.assertEqual((len(ripple), round(min(ripple), 3), round(max(ripple), 3)), (63, 0.252, 0.511))
        settled = [v for v in seen.values() if len(v) == 6]
        self.assertEqual((len(settled), min(v[5] for v in settled), max(v[5] for v in settled)), (62, 9.0517, 21.561))
        self.assertAlmostEqual(statistics.median(v[5] for v in settled), 13.733)
        self.assertEqual((min(v[1] for v in settled), max(v[1] for v in settled)), (49.7, 57.7))
        self.assertLess(max(v[3] / v[2] for v in settled), 0.29)
        self.assertEqual((prefix_calls, bare_calls), (R18_Z_PREFIX_CALLS, R18_Z_PREFIX_CALLS))
        # Each of those prefixes ends past the 81.1 us that the copies repeat, so all its continuation is new time.
        self.assertEqual(round(first_cut * 1e6, 1), R18_Z_FIRST_PREFIX_US)
        self.assertEqual(round(late_span * 1e3, 3), R18_Z_LATE_SPAN_MV)
        # The settled copies by corner class.
        grid = {t.d.tag_of(c): c for c in t.corners()}
        self.assertEqual(Counter(prefix_check.corner_class(grid[k[0]]) for k, v in seen.items() if len(v) == 6), R18_Z_CLASSES)

    def test_r18_screens_find_no_contradicted_call_with_or_without_the_candidate_guard(self):
        new = t.HERE.parent / "corners/sustained-r18"
        found = {}
        for name in ("prefix_check.csv", "prefix_check_measured_extreme.csv",
                     "prefix_check_measured_extreme_no_guard.csv"):
            with (new / name).open() as fh:
                checks = list(csv.DictReader(fh))
            self.assertEqual({r["contradicted"] for r in checks}, {"0"})
            drift, extreme = Counter(), Counter()
            for r in checks:
                call = r["call"].replace("-", " ")
                if "measured extreme" in call:
                    extreme[r["corner_class"]] += int(r["calls"])
                elif "checkpoint drift" in call:
                    drift[r["corner_class"]] += int(r["calls"])
            found[name] = (sum(int(r["calls"]) for r in checks), dict(drift), dict(extreme))
        self.assertEqual(found, R18_PREFIX)
        # The candidate takes no call from the grid's calls: with its guard every other kind keeps its count in
        # every class; without the guard only moving-away calls go, as in RECORD-017.
        self.assertFalse(found["prefix_check.csv"][2])
        self.assertEqual({found[name][1] == found["prefix_check.csv"][1] for name in found}, {True})

        def others(name):
            with (new / name).open() as fh:
                return {(r["fref_hz"], r["corner_class"], r["call"]): r["calls"] for r in csv.DictReader(fh)
                        if "measured-extreme" not in r["call"]}

        self.assertEqual(others("prefix_check_measured_extreme.csv"), others("prefix_check.csv"))
        lost = {k: int(v) - int(others("prefix_check_measured_extreme_no_guard.csv")[k])
                for k, v in others("prefix_check.csv").items()}
        self.assertEqual(({k[2] for k, v in lost.items() if v}, sum(lost.values())),
                         ({"moving away, sustained rail"}, R17_NO_GUARD_MOVING_AWAY_LOST))
        # The new traces add nine prefix calls to the grid's calls, all at 50 MHz, and take none away in any class.
        def by_class(campaign):
            with (t.HERE.parent / "corners" / campaign / "prefix_check.csv").open() as fh:
                rows = [((r["fref_hz"], r["corner_class"], r["call"]), int(r["calls"])) for r in csv.DictReader(fh)]
            self.assertEqual(len(dict(rows)), len(rows))       # no row overwrites another
            return Counter(dict(rows))

        r17, r18 = by_class("sustained-r17"), by_class("sustained-r18")
        self.assertEqual(r18 - r17, R18_PREFIX_GAINED)
        self.assertFalse(r17 - r18)
        screens = {}
        for name in ("margin_screen.csv", "margin_screen_measured_extreme.csv"):
            with (new / name).open() as fh:
                screen = list(csv.DictReader(fh))
            leaving = [r for r in screen if r["continuation"] == "leaves the rail"]
            # No checkpoint that passes either margin test alone is followed by a rail change.
            self.assertEqual({r["pass_margin"] for r in leaving}, {"0"})
            screens[name] = (sum(int(r["flat_checkpoints"]) for r in leaving),
                             max(float(r["max_slack_v"]) for r in leaving), sum(int(r["pass_margin"]) for r in screen))
        self.assertEqual(screens, R18_SCREENS)
        with (new / "settle_reach.csv").open() as fh:
            reach = [float(r["reach_low_frac"]) for r in csv.DictReader(fh) if r["trip"] == "release"]
        self.assertLessEqual(max(reach), t.MAX_BRACKET)
        # The guard-free analysis of RECORD-017 is unchanged: no new trace leaves its rail.
        grid = {t.d.tag_of(c): c for c in t.corners()}
        thresholds, imax = t.load_thresholds(), t.load_imax()
        with tempfile.TemporaryDirectory() as tmp:
            traces = sustained.read_traces(self.r18_merged(tmp))
        copies, gaps, slacks = set(), [], []
        for blocks in traces:
            first = blocks[0]
            tag, freq = first["corner_tag"], float(first["fref_hz"])
            vsup, how = grid[tag][4], (thresholds[tag], imax[tag])
            if (first["run_status"] != "pass"
                    or dict(zip(sustained.POINT, sustained.point(blocks, vsup, *how)))["bad_drive_cycles"]):
                continue
            rails = [sustained.block_rail(r, vsup) for r in blocks]
            stop = int(blocks[-1]["end_cycle"])
            for leaves, left, _, after in margin_screen.checkpoints(blocks, vsup, *how, measured=True):
                if leaves and left + t.GUARD > 0:
                    off = next(b for b, r in zip(blocks, rails) if r != rails[0])
                    copies.add((first["deck_sha256"], first["trace_sha256"], first["sign"]))
                    gaps.append((int(off["end_cycle"]) - (stop - after)) / freq * 1e6)
                    slacks.append(left + t.GUARD)
        self.assertEqual((len(copies), len(gaps), round(max(gaps), 1), round(max(slacks) * 1e3, 1)),
                         R17_GUARD_FREE[:4])
        # Continuation screens of the checkpoints through RECORD-018: the grid's calls and the candidate.
        # (open copies, their widths, their corners, rows that would pass if every listed copy stayed where it ended).
        for name, table in (("continuation_screen.csv", R18_SCREEN), ("continuation_screen_measured_extreme.csv",
                                                                      R18_SCREEN_CANDIDATE)):
            with (new / name).open() as fh:
                screen = list(csv.DictReader(fh))
            self.assertEqual({r["row_verdict"] for r in screen}, {"unresolved"})
            got = {f: (len(rows), len({(r["corner_tag"], r["start"], r["tau_frac"]) for r in rows}),
                       len({r["corner_tag"] for r in rows}),
                       len({(r["corner_tag"], r["sign"]) for r in rows if r["row_if_confirmed"] == "pass"}))
                   for f in ("3.5e+06", "2.44e+07", "5e+07") for rows in [[r for r in screen if r["fref_hz"] == f]]}
            self.assertEqual(got, table)
        # The screen lists no copy of a row that passes, and the 3.5 MHz list still holds the aborted copy's earlier run.
        with (new / "continuation_screen_measured_extreme.csv").open() as fh:
            screen = [r for r in csv.DictReader(fh) if r["fref_hz"] == "3.5e+06"]
        with (new / "trips_measured_extreme_candidate.csv").open() as fh:
            passing = {(r["corner_tag"], r["sign"]) for r in csv.DictReader(fh) if r["fref_hz"] == "3.5e+06" and r["verdict"] == "pass"}
        self.assertFalse({(r["corner_tag"], r["sign"]) for r in screen} & passing)
        self.assertIn((R18_Z_ABORTED[0], "neg"), {(r["corner_tag"], r["sign"]) for r in screen})
        need = [float(r["needed_us"]) for r in screen]
        self.assertEqual((round(min(need), 1), round(max(need), 1)), (85.1, 133.1))
        # The widths still to run are those without the aborted copy, which is a rerun: (widths, corners, rows forecast).
        unrun = [r for r in screen if (r["corner_tag"], r["start"], r["tau_frac"], r["sign"]) != R18_Z_ABORTED[:4]]
        self.assertEqual(len(unrun), len(screen) - 1)
        need = [float(r["needed_us"]) for r in unrun]
        self.assertEqual((round(min(need), 1), round(max(need), 1)), (85.1, 133.1))
        self.assertEqual((len({(r["corner_tag"], r["start"], r["tau_frac"]) for r in unrun}), len({r["corner_tag"] for r in unrun}),
                          len({(r["corner_tag"], r["sign"]) for r in unrun if r["row_if_confirmed"] == "pass"})),
                         R18_Z_UNRUN)

    def test_run_outcomes_reproduces_the_record018_table(self):
        # The RECORD-018 test computes these six numbers on its own from the checkpoints.
        with tempfile.TemporaryDirectory() as tmp:
            saved = Path(tmp) / "new.csv"
            with gzip.open(t.HERE.parent / "corners/sustained-r18/checkpoints.csv.gz", "rb") as fh:
                saved.write_bytes(fh.read())
            rows = [dict(zip(run_outcomes.COLUMNS, r)) for r in run_outcomes.table(saved)]
        got = {(r["corner_tag"], r["start"], r["tau_frac"], r["sign"]):
               tuple(float(r[c]) for c in ("call_us", "after_us", "projected_mv", "approach_mv", "end_margin_mv", "max_tau_us"))
               for r in rows if r["candidate_evidence"] == R18_EXTREME and r["fref_hz"] == "3.5e+06"}
        self.assertEqual(got.keys(), R18_Z.keys())
        for key, want in R18_Z.items():
            for a, b, places in zip(got[key], want, (1, 1, 2, 2, 1, 2)):
                self.assertAlmostEqual(a, b, delta=1.01 * 10 ** -places)
        self.assertEqual(Counter((r["run_status"], r["left_rail_us"]) for r in rows), {("pass", "NA"): 71, ("aborted", "NA"): 1})

    def r19_merged(self, tmp):
        merged = self.r18_merged(tmp)
        with gzip.open(t.HERE.parent / "corners/sustained-r19/checkpoints.csv.gz", "rb") as fh, merged.open("ab") as out:
            out.write(fh.read().split(b"\n", 1)[1])
        return merged

    def test_r19_grids_replay_and_no_run_adds_a_miss_or_removes_an_edge(self):
        corners = t.HERE.parent / "corners"
        new = corners / "sustained-r19"
        with tempfile.TemporaryDirectory() as tmp:
            merged = self.r19_merged(tmp)
            points, trips, other, grid, diff = (Path(tmp) / n for n in ("p.csv", "t.csv", "o.csv", "g.csv", "d.csv"))
            sustained.replay(merged, points, trips, cycle_calls=True, checkpoint_drift=True)
            self.assertEqual(points.read_bytes(), (new / "observations.csv").read_bytes())
            self.assertEqual(trips.read_bytes(), (new / "trips.csv").read_bytes())
            sustained.replay(merged, other, grid, cycle_calls=True)
            self.assertEqual(grid.read_bytes(), (new / "trips_record013_calls.csv").read_bytes())
            sustained.changes(grid, trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "checkpoint_drift_changes.csv").read_bytes())
            sustained.changes(corners / "sustained-r18/trips.csv", trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "new_run_changes.csv").read_bytes())
            sustained.replay(merged, other, grid, cycle_calls=True, checkpoint_drift=True, extreme_margin=True)
            self.assertEqual(grid.read_bytes(), (new / "trips_measured_extreme_candidate.csv").read_bytes())
            sustained.changes(trips, grid, diff)
            self.assertEqual(diff.read_bytes(), (new / "measured_extreme_changes.csv").read_bytes())

        def load(path):
            with path.open() as fh:
                return {(r["corner_tag"], r["fref_hz"], r["sign"]): r for r in csv.DictReader(fh)}

        lost = {"trips.csv": [], "trips_measured_extreme_candidate.csv": []}
        for name, passes in (("trips.csv", R19_PASSES), ("trips_measured_extreme_candidate.csv", R19_CANDIDATE_PASSES)):
            before, after = load(corners / "sustained-r18" / name), load(new / name)
            self.assertEqual(Counter(r["verdict"] for r in after.values()),
                             {"pass": sum(passes.values()), "unresolved": 810 - sum(passes.values())})
            self.assertEqual(Counter(k[1] for k, r in after.items() if r["verdict"] == "pass"), passes)
            limit = Decimal(str(t.MAX_BRACKET))
            for key, r in after.items():
                old = before[key]
                if old["verdict"] == "pass" and r["verdict"] != "pass":
                    lost[name].append(r["note"])
                # A confirmed edge only tightens: lower edges rise and upper edges fall.
                for column, way in (("a_lo_frac", 1), ("a_hi_frac", -1), ("d_lo_frac", 1), ("d_hi_frac", -1)):
                    if old[column] != "NA":
                        self.assertGreaterEqual(way * (Decimal(r[column]) - Decimal(old[column])), 0)
                if r["verdict"] == "pass":
                    self.assertEqual((r["a_grade"], r["d_grade"], r["floor"], r["hys_ok"], r["steady"], r["reach"]),
                                     ("pass", "pass", "1", "1", "1", "1"))
                    for p in ("a", "d"):
                        self.assertLessEqual(Decimal(r[f"{p}_hi_frac"]) - Decimal(r[f"{p}_lo_frac"]), limit)
        # The grid loses no pass. The candidate loses 15, each only to one new unsettled copy inside its release bracket.
        self.assertEqual(lost["trips.csv"], [])
        notes = lost["trips_measured_extreme_candidate.csv"]
        self.assertEqual(Counter(n.split(": ", 1)[1] for n in notes), {"final VWIN margin insufficient": 14, "aborted": 1})
        # The binding edge: the largest confirmed 50 MHz release upper edge falls from 0.36790 to 0.36320.
        for name, want in (("sustained-r18", R19_CEILING[0]), ("sustained-r19", R19_CEILING[1])):
            rows = [(Decimal(r["d_hi_frac"]), k[0]) for k, r in load(corners / name / "trips.csv").items() if k[1] == "5e+07"]
            self.assertEqual((str(max(rows)[0]), {tag for v, tag in rows if v == max(rows)[0]}), want)

    def r20_inputs(self, tmp):
        new, merged, inside = t.HERE.parent / "corners/sustained-r20", self.r19_merged(tmp), Path(tmp) / "inside.csv"
        with gzip.open(new / "checkpoints.csv.gz", "rb") as fh, merged.open("ab") as out:
            out.write(fh.read().split(b"\n", 1)[1])
        with gzip.open(new / "inside_checkpoints.csv.gz", "rb") as fh:
            inside.write_bytes(fh.read())
        return new, merged, inside

    def test_r20_grids_replay_and_the_enclosure_call_removes_no_pass(self):
        corners = t.HERE.parent / "corners"
        with tempfile.TemporaryDirectory() as tmp:
            new, merged, inside = self.r20_inputs(tmp)
            points, trips, other, grid, diff = (Path(tmp) / n for n in ("p.csv", "t.csv", "o.csv", "g.csv", "d.csv"))
            sustained.replay(merged, points, trips, cycle_calls=True, checkpoint_drift=True, inside_path=inside)
            self.assertEqual(points.read_bytes(), (new / "observations.csv").read_bytes())
            self.assertEqual(trips.read_bytes(), (new / "trips.csv").read_bytes())
            sustained.replay(merged, other, grid, cycle_calls=True, checkpoint_drift=True)
            self.assertEqual(grid.read_bytes(), (new / "trips_record014_calls.csv").read_bytes())
            sustained.changes(grid, trips, diff)
            self.assertEqual(diff.read_bytes(), (new / "enclosure_changes.csv").read_bytes())
            sustained.changes(corners / "sustained-r19/trips.csv", grid, diff)
            self.assertEqual(diff.read_bytes(), (new / "new_run_changes.csv").read_bytes())
            sustained.replay(merged, other, grid, cycle_calls=True, inside_path=inside)
            self.assertEqual(grid.read_bytes(), (new / "trips_record013_calls_enclosure.csv").read_bytes())

        def load(path):
            with path.open() as fh:
                return {(r["corner_tag"], r["fref_hz"], r["sign"]): r for r in csv.DictReader(fh)}

        before, without, after = (load(corners / n) for n in (
            "sustained-r19/trips.csv", "sustained-r20/trips_record014_calls.csv", "sustained-r20/trips.csv"))
        for grid, want in ((after, R20_PASSES), (without, R20_PASSES_WITHOUT)):
            self.assertEqual(Counter(k[1] for k, r in grid.items() if r["verdict"] == "pass"), want)
            self.assertEqual({r["verdict"] for r in grid.values()}, {"pass", "unresolved"})
        limit = Decimal(str(t.MAX_BRACKET))
        for key, r in after.items():
            if before[key]["verdict"] == "pass":
                self.assertEqual(r["verdict"], "pass")
            if r["verdict"] == "pass":
                self.assertEqual((r["a_grade"], r["d_grade"], r["floor"], r["hys_ok"], r["steady"], r["reach"]),
                                 ("pass", "pass", "1", "1", "1", "1"))
                for p in ("a", "d"):
                    self.assertLessEqual(Decimal(r[f"{p}_hi_frac"]) - Decimal(r[f"{p}_lo_frac"]), limit)
        # Both signs have a settled bracket of at most 1% at the worst measured corner of every band edge.
        for freq in ("3.5e+06", "2.44e+07", "5e+07"):
            rows = [r for k, r in after.items() if k[1] == freq]
            for p, side, pick in (("a", "lo", min), ("a", "hi", max), ("d", "lo", min), ("d", "hi", max)):
                column = f"{p}_{side}_frac"
                worst = pick(Decimal(r[column]) for r in rows if r[column] != "NA")
                for tag in {r["corner_tag"] for r in rows if r[column] != "NA" and Decimal(r[column]) == worst}:
                    for sign in ("neg", "pos"):
                        r = after[tag, freq, sign]
                        self.assertEqual(r[f"{p}_grade"], "pass", (tag, freq, sign, column))
                        self.assertLessEqual(Decimal(r[f"{p}_hi_frac"]) - Decimal(r[f"{p}_lo_frac"]), limit,
                                             (tag, freq, sign, column))

    def test_r20_outcomes_regenerate_and_no_control_supports_a_call(self):
        with tempfile.TemporaryDirectory() as tmp:
            new, merged, inside = self.r20_inputs(tmp)
            out = Path(tmp) / "out.csv"
            with contextlib.redirect_stdout(io.StringIO()):
                inside_start.outcomes(merged, inside, out)
            self.assertEqual(out.read_bytes(), (new / "inside_outcomes.csv").read_bytes())
        with (new / "inside_outcomes.csv").open() as fh:
            rows = list(csv.DictReader(fh))
        with (new / "planned_points.csv").open() as fh:
            plan = list(csv.DictReader(fh))

        def key(r, start):
            return r["corner_tag"], "%g" % float(r["fref_hz"]), r["sign"], start, "%.5f" % float(r["tau_frac"])

        controls = {key(p, t.STARTS[p["start"]][0]) for p in plan if p["purpose"] == "control"}
        done = [r for r in rows if r["run_status"] == "pass"]
        mine = [r for r in done if key(r, r["start"]) in controls]
        self.assertEqual((len(controls), len(mine)), R20_CONTROLS)
        self.assertEqual({(r["enclosure"], r["prefix_calls"]) for r in mine}, {("inside start left the rail", "0")})
        self.assertEqual(sum(int(r["prefix_calls"]) for r in done), R20_PREFIX_CALLS)
        self.assertEqual({r["contradicted_prefix_calls"] for r in done}, {"0"})
        self.assertEqual(Counter(r["enclosure"] for r in done if r not in mine), R20_ENCLOSURES)

    def test_r20_archived_points_rebuild_the_requests(self):
        new = t.HERE.parent / "corners/sustained-r20"
        with (new / "fleet_attempts.csv").open() as fh:
            launched = {r["job"]: r for r in csv.DictReader(fh) if r["withdrawn"] == "no"}
        with (new / "planned_points.csv").open() as fh:
            plan = list(csv.DictReader(fh))
        self.assertEqual(launched.keys(), {p["job"] for p in plan})
        with tarfile.open(new / "requests-and-receipts.tar.xz") as archive, tempfile.TemporaryDirectory() as tmp:
            held = {m.name: archive.extractfile(m).read() for m in archive if m.isfile() and "/receipts/" not in m.name}
            for job in launched:
                with self.subTest(job=job):
                    work = Path(tmp) / job
                    work.mkdir()
                    points = work / "points.csv"
                    points.write_bytes(held[f"{job}/points.csv"])
                    mine = [p for p in plan if p["job"] == job]
                    if job == "f50":    # an ordinary ladder request: one line per width, both signs
                        place = {"points": points, "inside_points": None}
                    else:
                        place = {"points": None, "inside_points": points}
                        with points.open() as fh:
                            self.assertEqual(list(csv.DictReader(fh)), [{k: v for k, v in p.items() if k not in ("job", "purpose")}
                                                                       for p in mine])
                    request = json.loads(held[f"{job}/request/request.json"])
                    args = argparse.Namespace(work=work, fref=float(mine[0]["fref_hz"]), netlist=t.SNAPSHOT, shard="0/1",
                                              shard_by_corner=False, split_signs=True, legacy_starts=False,
                                              timeout=request["options"]["timeout_s"], stim="pfd", trace=True, trtol=1,
                                              gear=job not in R20_TRAPEZOIDAL, pwl=True, **place)
                    with contextlib.redirect_stdout(io.StringIO()):
                        t.cmd_ladder_build(args)
                    for built in (work / "request").iterdir():
                        self.assertEqual(built.read_bytes(), held[f"{job}/request/{built.name}"])
                    report = json.loads((new / "reports" / f"{job}.json").read_text())
                    self.assertEqual(launched[job]["fleet_job_id"], report["environment"]["remote"]["job_id"])
                    self.assertCountEqual([d["id"] for d in request["decks"]], [u["id"] for u in report["units"]])
                    self.assertEqual(int(launched[job]["decks"]), len(mine))

    def test_r19_outcomes_regenerate_and_match_the_plan(self):
        new = t.HERE.parent / "corners/sustained-r19"
        with tempfile.TemporaryDirectory() as tmp:
            saved, out = Path(tmp) / "new.csv", Path(tmp) / "out.csv"
            with gzip.open(new / "checkpoints.csv.gz", "rb") as fh:
                saved.write_bytes(fh.read())
            t.r3.write_csv(out, run_outcomes.COLUMNS, run_outcomes.table(saved))
            self.assertEqual(out.read_bytes(), (new / "run_outcomes.csv").read_bytes())
        with (new / "run_outcomes.csv").open() as fh:
            rows = list(csv.DictReader(fh))
        with (new / "planned_points.csv").open() as fh:
            plan = list(csv.DictReader(fh))
        key = {}
        for p in plan:
            length = "%.6g" % ((int(float(p["tstop_s"]) * float(p["fref_hz"])) + 4) / float(p["fref_hz"]) * 1e6)
            key.setdefault((p["corner_tag"], t.STARTS[p["start"]][0], "%.5f" % float(p["tau_frac"]),
                            "%g" % float(p["fref_hz"]), length), []).append(p["job"])
        # Every planned copy ran once per job, both signs, and nothing else ran.
        self.assertEqual(Counter((r["corner_tag"], r["start"], r["tau_frac"], r["fref_hz"], r["ran_us"], r["sign"]) for r in rows),
                         {(*k, s): len(jobs) for k, jobs in key.items() for s in ("neg", "pos")})
        self.assertEqual({r["bad_drive_cycles"] for r in rows if r["cycles_observed"] != "0"}, {"0"})
        self.assertEqual(sum(int(r["cycles_observed"]) for r in rows), R19_DRIVEN_CYCLES)
        self.assertEqual({(r["prefix_contradicted"], r["unguarded_contradicted"]) for r in rows}, {("0", "0")})
        # Near the trip: every copy at a midpoint that leaves settles OUT; every copy that holds is refused for margin,
        # and only the guard keeps the candidate from calling it.
        near = {(p["corner_tag"], "%.5f" % float(p["tau_frac"])) for p in plan if p["job"] in ("n35", "m35")}
        done = [r for r in rows if r["fref_hz"] == "3.5e+06" and (r["corner_tag"], r["tau_frac"]) in near and r["run_status"] == "pass"]
        left = [r for r in done if r["left_rail_us"] != "NA"]
        held = [r for r in done if r["left_rail_us"] == "NA"]
        self.assertEqual((len(left), len(held)), (29, 31))
        self.assertEqual({(r["state"], r["grid_settled"], r["candidate_settled"]) for r in left}, {("OUT", "1", "1")})
        for r in left:      # no prefix of it was called before it left
            self.assertGreaterEqual(float(r["first_prefix_us"]), float(r["left_rail_us"]))
        self.assertEqual({(r["state"], r["candidate_evidence"], r["prefix_calls"]) for r in held},
                         {("IN", "final VWIN margin insufficient", "0")})
        self.assertEqual((sum(int(r["unguarded_calls"]) for r in held), sum(r["unguarded_calls"] != "0" for r in held)), (1342, 29))
        self.assertEqual((min(float(r["end_margin_mv"]) for r in held), max(float(r["end_margin_mv"]) for r in held)), (100.1, 132.0))
        # Continuation: all 199 completed copies settle under the candidate and hold their rail.
        jobs = {(p["corner_tag"], "%.5f" % float(p["tau_frac"])) for p in plan if p["job"][0] == "y"}
        again = {(p["corner_tag"], "%.5f" % float(p["tau_frac"])) for p in plan if p["job"] == "t35"}
        copies = [r for r in rows if (r["corner_tag"], r["tau_frac"]) in jobs | again and r["fref_hz"] == "3.5e+06"]
        self.assertEqual(Counter(r["run_status"] for r in copies), {"pass": 199 + 12, "aborted": 4, "timeout": 1})
        self.assertEqual(Counter(r["candidate_settled"] for r in copies if r["run_status"] == "pass"), {"1": 210, "0": 1})
        self.assertEqual({r["left_rail_us"] for r in copies}, {"NA"})

    def test_r19_decay_refusals_come_from_the_start_up_ramp(self):
        new = t.HERE.parent / "corners/sustained-r19"
        with tempfile.TemporaryDirectory() as tmp:
            merged = self.r19_merged(tmp)
            out, points, trips = (Path(tmp) / n for n in ("out.csv", "p.csv", "t.csv"))
            t.r3.write_csv(out, run_outcomes.DECAY_COLUMNS, run_outcomes.decay_refusals(merged))
            self.assertEqual(out.read_bytes(), (new / "decay_refusals.csv").read_bytes())
            with out.open() as fh:
                rows = [r for r in csv.DictReader(fh) if r["fref_hz"] == "3.5e+06"]
            ramp = [r for r in rows if float(r["last_over_us"]) <= 40]
            self.assertEqual((len(rows), len(ramp), max(float(r["last_over_us"]) for r in ramp),
                              min(float(r["last_over_drift_mv"]) for r in ramp)), (95, 93, 36.3, 19.5))
            self.assertEqual({r["last_over_drift_mv"] for r in rows if r not in ramp}, {"0.26", "0.30"})
            # What-if, no grade: the candidate at 3.5 MHz with triples that end in the first 40 us left out.
            whole = sustained.decay_times

            def later(calls, freq):
                return {i: tau for i, tau in whole(calls, freq).items() if freq != 3.5e6 or calls[i].stop / freq > 40e-6}

            with patch.object(sustained, "decay_times", later):
                sustained.replay(merged, points, trips, cycle_calls=True, checkpoint_drift=True, extreme_margin=True)
            with trips.open() as fh:
                after = {(r["corner_tag"], r["fref_hz"], r["sign"]): r["verdict"] for r in csv.DictReader(fh)}
        with (new / "trips_measured_extreme_candidate.csv").open() as fh:
            before = {(r["corner_tag"], r["fref_hz"], r["sign"]): r["verdict"] for r in csv.DictReader(fh)}
        self.assertEqual(Counter((k[1], before[k], after[k]) for k in after if after[k] != before[k]),
                         {("3.5e+06", "unresolved", "pass"): 12})

    def test_r19_archived_points_rebuild_the_requests(self):
        new = t.HERE.parent / "corners/sustained-r19"
        with (new / "fleet_attempts.csv").open() as fh:
            launched = {r["job"]: r for r in csv.DictReader(fh) if r["withdrawn"] == "no"}
        with (new / "planned_points.csv").open() as fh:
            plan = list(csv.DictReader(fh))
        self.assertEqual(launched.keys(), {p["job"] for p in plan})
        with tarfile.open(new / "requests-and-receipts.tar.xz") as archive, tempfile.TemporaryDirectory() as tmp:
            held = {m.name: archive.extractfile(m).read() for m in archive if m.isfile() and "/receipts/" not in m.name}
            for job, (freq, timeout, gear) in R19_JOBS.items():
                with self.subTest(job=job):
                    work = Path(tmp) / job
                    work.mkdir()
                    points = work / "points.csv"
                    points.write_bytes(held[f"{job}/points.csv"])
                    self.assertEqual([r for r in csv.reader(io.StringIO(points.read_text()))],
                                     [[p[c] for c in ("corner_tag", "start", "tau_frac", "fref_hz", "tstop_s")]
                                      for p in plan if p["job"] == job])
                    args = argparse.Namespace(work=work, fref=freq, netlist=t.SNAPSHOT, points=points, shard="0/1",
                                              shard_by_corner=False, split_signs=True, legacy_starts=False,
                                              timeout=timeout, stim="pfd", trace=True, trtol=1, gear=gear, pwl=True)
                    with contextlib.redirect_stdout(io.StringIO()):
                        t.cmd_ladder_build(args)
                    for built in (work / "request").iterdir():
                        self.assertEqual(built.read_bytes(), held[f"{job}/request/{built.name}"])
                    request = json.loads((work / "request/request.json").read_text())
                    report = json.loads((new / "reports" / f"{job}.json").read_text())
                    self.assertEqual(launched[job]["fleet_job_id"], report["environment"]["remote"]["job_id"])
                    self.assertCountEqual([d["id"] for d in request["decks"]], [u["id"] for u in report["units"]])
                    self.assertEqual(int(launched[job]["decks"]), len(request["decks"]))

    def test_r19_screens_find_no_contradicted_call(self):
        new = t.HERE.parent / "corners/sustained-r19"
        found = {}
        for name in R19_PREFIX:
            with (new / name).open() as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual({r["contradicted"] for r in rows}, {"0"})
            found[name] = (sum(int(r["calls"]) for r in rows),
                           sum(int(r["calls"]) for r in rows if "measured-extreme" in r["call"]))
        self.assertEqual(found, R19_PREFIX)
        # No 3.5 MHz copy is open for continuation any more, under either set of calls.
        for name in ("continuation_screen.csv", "continuation_screen_measured_extreme.csv"):
            with (new / name).open() as fh:
                self.assertNotIn("3.5e+06", {r["fref_hz"] for r in csv.DictReader(fh)})
        for name in ("margin_screen.csv", "margin_screen_measured_extreme.csv"):
            with (new / name).open() as fh:
                leaving = [r for r in csv.DictReader(fh) if r["continuation"] == "leaves the rail"]
            self.assertEqual((sum(int(r["flat_checkpoints"]) for r in leaving), {r["pass_margin"] for r in leaving}),
                             (R19_LEAVING_CHECKPOINTS, {"0"}))

    def test_r13_prefix_check_coverage_at_cold_high_resistance_corners(self):
        with (t.HERE.parent / "corners/sustained-r13/prefix_check.csv").open() as fh:
            checks = list(csv.DictReader(fh))
        self.assertEqual({r["contradicted"] for r in checks}, {"0"})
        cold = Counter()
        for r in checks:
            if r["corner_class"] == "cold res_wcs":
                cold[r["call"]] += int(r["calls"])
        self.assertEqual(cold, {"moving away, sustained rail": 2153, "bounded call confirmed over 40 us": 385})

    def test_r13_cycle_calls_settle_nine_more_long_r9_traces(self):
        corners = t.HERE.parent / "corners"
        decks = {u["deck_sha256"] for report in (corners / "sustained-grid24b/reports").glob("l*.json")
                 for u in json.loads(report.read_text())["units"]}

        def long_runs(campaign):
            with (corners / campaign / "observations.csv").open() as fh:
                return {(r["deck_sha256"], r["trace_sha256"], r["sign"]): r["settled"]
                        for r in csv.DictReader(fh) if r["deck_sha256"] in decks}

        before, after = long_runs("sustained-grid24b"), long_runs("sustained-r13")
        self.assertEqual(before.keys(), after.keys())
        self.assertEqual(Counter((before[k], after[k]) for k in before),
                         {("1", "1"): 27, ("0", "1"): 9, ("0", "0"): 60})

    def test_r13_release_width_exceptions_match_the_saved_pairs(self):
        bench = t.HERE.parent
        campaign = bench / "corners/sustained-r13"
        jobs = {u["deck_sha256"]: report.stem for report in (campaign / "reports").glob("e*.json")
                for u in json.loads(report.read_text())["units"]}
        widths, saved = {}, {}
        with (campaign / "observations.csv").open() as fh:
            for r in csv.DictReader(fh):
                job = jobs.get(r["deck_sha256"])
                if job:
                    widths.setdefault((job, r["corner_tag"]), set()).add(Decimal(r["tau_frac"]))
        with (bench / "corners/sustained-cover50/observations.csv").open() as fh:
            for r in csv.DictReader(fh):
                if float(r["fref_hz"]) == 3.5e6 and r["start"] == "charged" and r["run_status"] == "pass":
                    saved.setdefault((r["corner_tag"], r["state"]), set()).add(Decimal(r["tau_frac"]))

        exceptions = []
        for (job, tag), pair in widths.items():
            first, second = sorted(pair, reverse=True)
            # The midpoint rounded to four places identifies the saved pair.
            (lo, hi), = [(a, b) for a in saved[tag, "IN"] for b in saved[tag, "OUT"]
                         if abs((a + b) / 2 - first) <= Decimal("0.00005")]
            if lo - second != Decimal("0.00400"):
                exceptions.append(f"| `{job}` | `{tag}` | {lo} | {hi} | {first} | {second} | {lo - second} |")
        self.assertEqual((len(widths), len(exceptions)), (64, 3))
        record = (bench / "records/RECORD-013-missing-rows-and-cycle-calls.md").read_text()
        for row in exceptions:
            self.assertIn(row, record)

    def test_r7_remaining_work_and_cold_bound_match_the_grid(self):
        bench = t.HERE.parent
        with (bench / "corners/sustained-gear-r7/trips.csv").open() as fh:
            grid = list(csv.DictReader(fh))
        unrun = [r for r in grid if r["method"] == "MISSING"]
        missing = [r for r in grid if r["verdict"] == "missing"]
        unrun_24 = sum(float(r["fref_hz"]) == 24.4e6 for r in unrun)
        self.assertEqual((len(unrun), unrun_24, len(missing), len(missing) - len(unrun)),
                         (740, 208, 745, 5))
        record = (bench / "records/RECORD-007-cold-extremum-corner-coverage.md").read_text()
        self.assertIn(f"{unrun_24} rows at 24.4 MHz and 264 at 50 MHz without", record)
        self.assertIn(f"{len(unrun)} rows need a first sustained attempt", record)
        cold = [r for r in grid if r["corner_tag"] == "mos_ff_res_wcs_cap_wcs_m40_3p6V"
                and float(r["fref_hz"]) == 50e6]
        self.assertEqual([(r["d_lo_frac"], r["d_hi_frac"]) for r in cold],
                         [("0.33780", "0.36280")] * 2)

    def test_r12_unlaunched_trips_match_the_gaps_in_returned_jobs(self):
        bench = t.HERE.parent
        campaign = bench / "corners/sustained-cover50"
        trips = {"a": "Assertion", "d": "Release"}
        # Either sign lacking an endpoint put the trip on the 50 MHz list.
        with (bench / "corners/sustained-grid50/trips.csv").open() as fh:
            targets = {(r["corner_tag"], trip) for r in csv.DictReader(fh) if float(r["fref_hz"]) == 50e6
                       for code, trip in trips.items() if r[f"{code}_grade"] == "missing"}

        # Observations are cumulative. Count every deck in the c jobs, including aborts.
        decks = {u["deck_sha256"] for report in (campaign / "reports").glob("c*.json")
                 for u in json.loads(report.read_text())["units"]}
        by_start = {t.STARTS[code][0]: trip for code, trip in trips.items()}
        with (campaign / "observations.csv").open() as fh:
            returned = {(r["corner_tag"], by_start[r["start"]]) for r in csv.DictReader(fh)
                        if r["deck_sha256"] in decks}
        self.assertEqual((len(targets), len(returned)), (84, 80))
        record = (bench / "records/RECORD-012-switched-side-coverage.md").read_text()
        self.assertCountEqual([line for line in record.splitlines() if line.startswith("| `c11` |")],
                              [f"| `c11` | `{tag}` | {trip} |" for tag, trip in targets - returned])

    def test_r13_record_counts_trapezoidal_repeats_by_gear_outcome(self):
        bench = t.HERE.parent
        campaign = bench / "corners/sustained-r13"
        decks = {u["deck_sha256"] for report in (campaign / "reports").glob("t0*.json")
                 for u in json.loads(report.read_text())["units"]}
        with (campaign / "observations.csv").open() as fh:
            rows = [r for r in csv.DictReader(fh) if float(r["fref_hz"]) == 50e6]

        def key(r):
            return r["corner_tag"], r["start"], r["tau_frac"], r["sign"]

        trap = [r for r in rows if r["deck_sha256"] in decks]
        gear = {key(r): r for r in rows if r["deck_sha256"] not in decks}
        table = {}
        for r in trap:
            other = gear.get(key(r))
            tally = table.setdefault(other and other["run_status"], [0, 0, 0])
            tally[0] += 1
            tally[1] += r["run_status"] == "pass" and r["settled"] == "1"
            tally[2] += r["run_status"] == "aborted"
            if other and r["run_status"] == other["run_status"] == "pass":
                self.assertEqual([(x["state"], x["settled"]) for x in (r, other)], [("OUT", "1")] * 2)
        record = (bench / "records/RECORD-013-missing-rows-and-cycle-calls.md").read_text()
        for status, label in (("aborted", "Aborted (`t00`, `t01`)"), ("pass", "Completed (`t00`, `t01`)"),
                              (None, "Not run (`t02`)")):
            self.assertIn("| %s | %d | %d | %d |" % (label, *table.pop(status)), record)
        self.assertFalse(table)

    def test_r13_hot_release_rows_settle_eleven_cycles_after_the_switch(self):
        corners = t.HERE.parent / "corners"
        with (corners / "sustained-cover50/trips.csv").open() as fh:
            missing = {(r["corner_tag"], r["sign"]) for r in csv.DictReader(fh)
                       if r["verdict"] == "missing" and float(r["fref_hz"]) == 3.5e6}
        traces = {}
        for name in ("sustained-grid3p5", "sustained-cover50"):
            with gzip.open(corners / name / "checkpoints.csv.gz", "rt") as fh:
                for r in csv.DictReader(fh):
                    if (float(r["fref_hz"]) == 3.5e6 and r["start"] == "charged"
                            and (r["corner_tag"], r["sign"]) in missing):
                        traces.setdefault((r["deck_sha256"], r["sign"]), []).append(r)
        held, aborted, first_out, late, earlier = 0, 0, [], [], []
        for rows in traces.values():
            rails = "".join(r["cycle_lock_rails"] for r in rows)
            if rows[0]["run_status"] != "pass":
                aborted += 1
            elif rails[-1] == "I":
                held += 1
            else:
                volts = [float(v) for r in rows for v in r["cycle_vwin_avg_v"].split()]
                pairs = [(a + b) / 2 for a, b in zip(volts, volts[1:])]
                start = len(rails.rstrip("O"))      # list index of the first whole OUT cycle
                first_out.append(start + 1)
                for spread, after in ((late, 11), (earlier, 10)):
                    spread.append(max(abs(p - pairs[-1]) for p in pairs[start + after:]))
        self.assertEqual((len(missing), len(first_out), held, aborted), (7, 21, 5, 2))
        self.assertEqual((min(first_out), max(first_out)), (16, 43))
        self.assertLess(max(late), 1e-5)
        self.assertEqual("%.3f" % (max(earlier) * 1e3), "0.045")

    def test_hot_gear_record_counts_only_brackets_within_the_width_limit(self):
        bench = t.HERE.parent
        record = (bench / "records/RECORD-006-hot-ss-gear-pfd.md").read_text().splitlines()
        limit = Decimal(str(t.MAX_BRACKET))
        for number, campaign in (("005", "sustained-hot50"), ("006", "sustained-hot-gear")):
            with (bench / "corners" / campaign / "trips.csv").open() as fh:
                grid = list(csv.DictReader(fh))
            for prefix, trip in (("a", "Assertion"), ("d", "Release")):
                in_band = [r for r in grid if r[f"{prefix}_grade"] == "pass"]
                narrow = sum(Decimal(r[f"{prefix}_hi_frac"]) - Decimal(r[f"{prefix}_lo_frac"]) <= limit
                             for r in in_band)
                self.assertIn(f"| RECORD-{number} | {trip} | {len(in_band)} | {narrow} |", record)

    def test_hot_wcs_ref_leading_assertion_by_setting_and_duration(self):
        corners = t.HERE.parent / "corners"
        tag = "mos_ss_res_wcs_cap_wcs_125_3V"

        def target(row):
            return row["corner_tag"] == tag and float(row["fref_hz"]) == 50e6 and row["sign"] == "pos"

        trap, gear = "sustained-hot50", "sustained-hot-gear"
        checkpoints = {}
        for campaign in (trap, gear):
            with gzip.open(corners / campaign / "checkpoints.csv.gz", "rt", newline="") as archive:
                checkpoints[campaign] = [r for r in csv.DictReader(archive)
                                         if target(r) and r["start"] == "discharged"]

        with tempfile.TemporaryDirectory() as tmp:
            source, points, trips = (Path(tmp) / name for name in ("checkpoints.csv", "points.csv", "trips.csv"))

            def replay(rows):
                with source.open("w", newline="") as fh:
                    writer = csv.DictWriter(fh, sustained.COLUMNS)
                    writer.writeheader()
                    writer.writerows(rows)
                sustained.replay(source, points, trips)
                with trips.open() as fh:
                    return next(r for r in csv.DictReader(fh) if target(r))

            for campaign, bounds, rail in (
                (trap, ("NA", "0.13980"), ("OUT", "0")),
                (gear, ("0.13480", "NA"), ("IN", "1")),
            ):
                with self.subTest(campaign=campaign):
                    bracket = replay(checkpoints[campaign])
                    self.assertEqual((bracket["a_lo_frac"], bracket["a_hi_frac"], bracket["a_grade"]),
                                     (*bounds, "unresolved"))
                    with points.open() as fh:
                        selected = next(r for r in csv.DictReader(fh)
                                        if r["tau_frac"] == "0.13480" and float(r["tstop_s"]) == 6.008e-5)
                    self.assertEqual((selected["state"], selected["settled"]), rail)

            # Under RECORD-004 the longer TRAP run still lacks margin.
            conflict = "conflicting states"
            margin = "final VWIN margin insufficient"
            for omitted, reasons in (
                (None, [conflict, margin]),
                ((gear, 6.008e-5), [margin]),
                ((trap, 6.008e-5), [conflict, margin]),
                ((trap, 0.00010008), [conflict, "conflicting repeats at equal duration"]),
            ):
                with self.subTest(omitted=omitted):
                    included = []
                    for campaign, rows in checkpoints.items():
                        for row in rows:
                            attempt = (campaign, float(row["tstop_s"]))
                            if row["tau_frac"] != "0.13480" or attempt != omitted:
                                included.append(row)
                    bracket = replay(included)
                    self.assertEqual((bracket["a_lo_frac"], bracket["a_hi_frac"]), ("0.12990", "0.13980"))
                    prefix = "discharged 0.13480: "
                    self.assertEqual([note for note in bracket["note"].split("; ") if note.startswith(prefix)],
                                     [prefix + reason for reason in reasons])

        with (corners / "sustained-hot-gear/trips.csv").open() as fh:
            combined = next(r for r in csv.DictReader(fh) if target(r))
        self.assertEqual((combined["a_lo_frac"], combined["a_hi_frac"], combined["a_grade"], combined["verdict"]),
                         ("0.12990", "0.13980", "pass", "unresolved"))
        record = (t.HERE.parent / "records/RECORD-006-hot-ss-gear-pfd.md").read_text()
        report_row = next(line for line in record.splitlines() if line.startswith("| res_wcs, 50 | pos |"))
        self.assertIn("0.12990 (2.598) GEAR / 0.13980 (2.796) TRAP", report_row)
        self.assertIn("pass (mixed settings)", report_row)

    def test_hot50_grids_replay_and_the_flat_tail_screen_grades_nothing(self):
        corners = t.HERE.parent / "corners"
        with tempfile.TemporaryDirectory() as tmp:
            merged = Path(tmp) / "checkpoints.csv"
            with gzip.open(corners / "sustained-hot50/checkpoints.csv.gz", "rb") as new:
                new.readline()
                merged.write_bytes((corners / "sustained/checkpoints.csv").read_bytes() + new.read())
            points, trips = Path(tmp) / "points.csv", Path(tmp) / "trips.csv"
            sustained.replay(merged, points, trips)
            for out, name in ((points, "observations"), (trips, "trips")):
                self.assertEqual(out.read_bytes(), (corners / f"sustained-hot50/{name}.csv").read_bytes())
            graded = trips.read_text()
            sustained.replay(merged, points, trips, True)
            self.assertEqual(points.read_bytes(), (corners / "sustained-hot50/observations_flat.csv").read_bytes())
            screened = trips.read_text().replace("; flat 40 us tail (screen only)", "")
            self.assertEqual(screened, graded)

    def test_cold24_confirm_reverses_on_the_out_rail_between_checkpoints(self):
        source = t.HERE.parent / "corners/sustained"
        with (source / "checkpoints.csv").open() as f:
            rows = [r for r in csv.DictReader(f)
                    if r["trace_sha256"] == "fbafc5eacbcccf5825c8576c0eacb1fb5ecac87ab24a8708eb8763d4018bd875"]
        volts, rails = sustained.cycle_history(rows, 3.6)
        for stop, expected_mv in ((1275, -.110), (1283, .214), (1357, .229)):
            # Driven cycle 1 is volts[0], and stop is exclusive.
            four = volts[stop-5:stop-1]
            self.assertEqual(rails[stop-5:stop-1], "OOOO")
            self.assertAlmostEqual(500 * (sum(four[2:]) - sum(four[:2])), expected_mv, places=3)
        tag = rows[0]["corner_tag"]
        obs = dict(zip(sustained.POINT, sustained.point(rows, 3.6, t.load_thresholds()[tag], t.load_imax()[tag])))
        self.assertEqual((obs["bounded_final"], obs["settled"]), (1, 0))
        with (source / "trips.csv").open() as f:
            row = next(r for r in csv.DictReader(f) if r["corner_tag"] == tag
                       and float(r["fref_hz"]) == 24.4e6 and r["sign"] == "pos")
        self.assertEqual((row["a_lo_frac"], row["a_hi_frac"], row["a_grade"]), ("0.16440", "NA", "unresolved"))

    def test_cold50_fb_leading_release_at_the_ceiling_lacks_confirmation(self):
        source = t.HERE.parent / "corners/sustained"
        with (source / "checkpoints.csv").open() as f:
            rows = [r for r in csv.DictReader(f) if r["unit_id"].endswith("50M_d_f37000_neg")]
        volts, rails = sustained.cycle_history(rows, 3.6)
        four = volts[995:999]  # four cycles ending at exclusive boundary 1000
        self.assertEqual(rails[995:999], "OOOO")
        self.assertAlmostEqual(500 * (sum(four[2:]) - sum(four[:2])), .116, places=3)
        with (source / "trips.csv").open() as f:
            row = next(r for r in csv.DictReader(f) if r["corner_tag"] == rows[0]["corner_tag"]
                       and float(r["fref_hz"]) == 50e6 and r["sign"] == "neg")
        self.assertEqual((row["d_hi_frac"], row["d_grade"], row["verdict"]), ("NA", "missing", "missing"))

    def test_block_summaries_alone_cannot_confirm_a_forecast(self):
        rows = self.blocks()
        for row in rows:
            del row["cycle_vwin_avg_v"], row["cycle_lock_rails"]
        obs = self.observation(rows)
        self.assertEqual((obs["settled"], obs["rail_switches"]), (0, 0))
        self.assertEqual(obs["evidence"], "per-cycle continuation unavailable")
        rows[0]["lock_min_v"] = "0.01"
        self.assertEqual(self.observation(rows)["rail_switches"], "NA")

    def test_remaining_travel_uses_only_the_same_rail(self):
        # At 3.5 MHz a 1 mV two-period drift projects a further 70 mV.
        rails = "IIIITOO"
        pairs = [2.45, 2.35, 2.42, .8, .5, .1]
        calls = [sustained.CheckpointCall(stop, state, state, state, mean, -.001, 1)
                 for stop, state, mean in [(3, "IN", 2.45), (5, "IN", 2.42), (6, "TOG", .8), (8, "OUT", .1)]]
        ex = sustained.travel_excess(calls, 3.5e6, pairs, rails)
        self.assertEqual(set(ex), {0})
        self.assertAlmostEqual(ex[0], .030)

    def test_post_transition_drift_requires_four_clean_cycles_and_a_clean_continuation(self):
        def rows(transition):
            return self.blocks(n=3, voltage=lambda c: 1.05 - .001 * min(c, 14),
                               rail=lambda c: "T" if c == transition else "O")
        self.assertEqual(self.observation(rows(4))["evidence"], "moving away, sustained rail")
        self.assertEqual(self.observation(rows(12))["settled"], 0)

    def test_cycle_call_needs_a_monotone_final_dwell_and_a_block_of_continuation(self):
        def observation(voltage=lambda c: 1.05 - .001 * min(c, 14), cycle_calls=True):
            rows = self.blocks(n=3, voltage=voltage, rail=lambda c: "T" if c == 12 else "O")
            return dict(zip(sustained.POINT, sustained.point(rows, 3.3, VTH, 3e-5, cycle_calls=cycle_calls)))
        # VWIN stops falling two cycles after the mixed cycle, so no checkpoint's
        # last four cycles see it move. The RECORD-004 rule leaves the copy open.
        self.assertEqual(observation(cycle_calls=False)["settled"], 0)
        p = observation()
        self.assertEqual((p["settled"], p["evidence"]),
                         (1, "moving away between checkpoints, no reverse on final rail"))
        # Cycles 13 to 16 are the first clean window; the call stops at 17 of 43.
        self.assertEqual(p["confirmed_for_us"], "%.6g" % (26 / 3.5))
        # A later rise on the same rail, or movement seen only in the final block, vetoes it.
        self.assertEqual(observation(lambda c: 1.05 - .001 * min(c, 14) + (.001 if c in (20, 21) else 0))["settled"], 0)
        self.assertEqual(observation(lambda c: 1.05 - .001 * max(0, min(c, 33) - 29))["settled"], 0)

    def test_checkpoint_drift_bounds_a_tail_that_adjacent_means_cannot_resolve(self):
        def observation(n=30, level=1.565, tau_us=12, amplitude=.3, **flags):
            rows = self.blocks(n=n, voltage=lambda c: level - amplitude * math.exp(-c / 3.5e6 / (tau_us * 1e-6)))
            return dict(zip(sustained.POINT, sustained.point(rows, 3.3, VTH, 3e-5, **flags)))
        # The copy ends 335 mV under the rising threshold. Ripple and GUARD take 331.5 mV,
        # the adjacent-mean floor 7 mV more, one 14-cycle checkpoint of drift only 1 mV.
        self.assertEqual(observation()["evidence"], "final VWIN margin insufficient")
        p = observation(checkpoint_drift=True)
        self.assertEqual((p["settled"], p["evidence"], p["confirmed_for_us"]),
                         (1, "checkpoint-drift bounded call confirmed over 40 us", "52"))
        # It still needs 40 us of continuation, a decay that stays inside the projection, and the margin.
        self.assertEqual(observation(n=24, checkpoint_drift=True)["evidence"],
                         "settling call lacks confirming continuation")
        self.assertEqual(observation(tau_us=80, amplitude=.005, checkpoint_drift=True)["evidence"],
                         "40 us travel projection exceeded")
        self.assertEqual(observation(level=1.5685, checkpoint_drift=True)["evidence"],
                         "final VWIN margin insufficient")
        # A copy that the RECORD-004 margin test already bounds keeps that call.
        self.assertEqual(observation(level=1.55, checkpoint_drift=True), observation(level=1.55))
        self.assertEqual(observation(level=1.55)["evidence"], "bounded call confirmed over 40 us")

    def test_measured_extreme_call_takes_the_margin_from_the_recorded_vwin_extreme(self):
        def observation(n=30, level=1.5685, step=0., **flags):
            rows = self.blocks(n=n, voltage=lambda c: level - .3 * math.exp(-c / 3.5e6 / 12e-6)
                               + (step if c > 14 * (n - 1) else 0.))
            return dict(zip(sustained.POINT, sustained.point(rows, 3.3, VTH, 3e-5, **flags)))

        drift = dict(checkpoint_drift=True)
        candidate = dict(drift, extreme_margin=True)
        # The copy ends 331.5 mV under the rising threshold, and ripple and GUARD take 331.5 mV
        # of the mean. Its cycles reach 10 mV above their mean, 321.5 mV short of the threshold.
        self.assertEqual(observation(**drift)["evidence"], "final VWIN margin insufficient")
        p = observation(**candidate)
        # The larger margin also covers the larger travel projected two checkpoints earlier, so the call
        # stops 60 us before the end where the checkpoint-drift call of a copy 3.5 mV lower stops 52 us before it.
        self.assertEqual((p["settled"], p["evidence"], p["confirmed_for_us"]),
                         (1, "measured-extreme bounded call confirmed over 40 us", "60"))
        self.assertEqual(observation(level=1.565, **drift)["confirmed_for_us"], "52")
        # It is the checkpoint-drift call with another margin: the same continuation and decay are required.
        self.assertEqual(observation(n=24, **candidate)["evidence"], "settling call lacks confirming continuation")
        # A copy that an earlier call already settles keeps that call and its evidence.
        self.assertEqual(observation(level=1.565, **candidate), observation(level=1.565, **drift))
        # An extreme within GUARD plus the projected travel of the threshold does not pass. With the
        # candidate's guard set to zero it does, which is how the prefix check asks what rests on the guard.
        self.assertEqual(observation(level=1.845, **candidate)["evidence"], "final VWIN margin insufficient")
        self.assertEqual(observation(level=1.845, candidate_guard=0., **candidate)["evidence"],
                         "measured-extreme bounded call confirmed over 40 us")
        self.assertEqual(observation(level=1.8895, candidate_guard=0., **candidate)["evidence"],
                         "final VWIN margin insufficient")
        # An earlier checkpoint-drift call can support a run whose last block passes by the candidate only:
        # a 0.8 mV step in the last block projects 8 mV of travel, inside the first call's projection.
        last = observation(n=34, level=1.567, step=.0008, **candidate)
        self.assertEqual(observation(n=34, level=1.567, step=.0008, **drift)["evidence"],
                         "final VWIN margin insufficient")
        self.assertEqual((last["settled"], last["evidence"]),
                         (1, "checkpoint-drift bounded call confirmed over 40 us, final margin by measured extreme"))
        # The candidate extends the checkpoint-drift call and its guard belongs to the candidate alone.
        for flags in (dict(extreme_margin=True), dict(drift, candidate_guard=0.)):
            with self.subTest(flags=flags), self.assertRaises(ValueError):
                observation(**flags)
        call = sustained.CheckpointCall
        previous, now = call(986, "OUT", "OUT", "OUT", 1.5, 0., 0), call(1000, "OUT", "OUT", "OUT", 1.5, 0., 0)
        travel, slack = sustained.checkpoint_margin(previous, now, .18, 3.5e6, VTH, 3e-5, extreme=1.51)
        self.assertAlmostEqual(travel, 1e-3)
        self.assertAlmostEqual(slack, VTH[0] - 1.51 - 1e-3 - t.GUARD)
        with self.assertRaises(ValueError):
            sustained.checkpoint_margin(previous, now, .18, 3.5e6, VTH, 3e-5, guard=0.)
        # A block that did not record the extreme on the threshold side gets no candidate call.
        bare = self.blocks(n=30, voltage=lambda c: 1.5685 - .3 * math.exp(-c / 3.5e6 / 12e-6))
        for row in bare:
            row["vwin_max_v"] = "NA"
        self.assertEqual(dict(zip(sustained.POINT, sustained.point(bare, 3.3, VTH, 3e-5, **candidate)))["evidence"],
                         "final VWIN margin insufficient")

    def test_prefix_check_exposes_a_contradicted_measured_extreme_call(self):
        late = self.blocks(n=34, voltage=lambda c: 1.5685 - .3 * math.exp(-c / 3.5e6 / 12e-6),
                           rail=lambda c: "I" if c >= 460 else "O")
        # Neither the RECORD-004 calls nor the checkpoint-drift call settles a prefix of this copy.
        for flags in ((), (True,)):
            self.assertFalse([c for c, _, _ in prefix_check.prefixes(late, 3.3, VTH, 3e-5, *flags) if c])
        calls = [(c, held) for c, held, _ in prefix_check.prefixes(late, 3.3, VTH, 3e-5, True, True) if c]
        self.assertEqual(calls, [("measured-extreme bounded call confirmed over 40 us", False)] * 8)
        p = dict(zip(sustained.POINT, sustained.point(late, 3.3, VTH, 3e-5, checkpoint_drift=True,
                                                      extreme_margin=True)))
        self.assertEqual((p["settled"], p["evidence"]), (0, "earlier settled call contradicted"))
        # With no guard the candidate also calls a copy whose extreme is 45 mV from the threshold.
        near = self.blocks(n=34, voltage=lambda c: 1.845 - .3 * math.exp(-c / 3.5e6 / 12e-6),
                           rail=lambda c: "I" if c >= 460 else "O")
        self.assertFalse([c for c, _, _ in prefix_check.prefixes(near, 3.3, VTH, 3e-5, True, True) if c])
        self.assertEqual(len([c for c, _, _ in prefix_check.prefixes(near, 3.3, VTH, 3e-5, True, True, 0.) if c]), 8)

    def test_checkpoint_drift_final_margin_requires_bounded_confirmation(self):
        # Motion stops at a checkpoint (14) or between checkpoints (8). The
        # last margin clears only the checkpoint-drift test, with no timed decay.
        for end, cycle_calls in ((14, False), (8, True)):
            for n in (3, 16):
                with self.subTest(end=end, blocks=n):
                    rows = self.blocks(n=n, voltage=lambda c: 1.565 + .001 * max(0, end - c))
                    p = dict(zip(sustained.POINT, sustained.point(rows, 3.3, VTH, 3e-5, cycle_calls=cycle_calls,
                                                                  checkpoint_drift=True)))
                    self.assertEqual((p["bounded_final"], p["max_effective_tau_us"]), (1, "NA"))
                    self.assertEqual((p["settled"], p["confirmed_for_us"]), (0, "NA"))
                    self.assertEqual(p["evidence"], "settling call lacks confirming continuation" if n == 3
                                     else "no resolved decay on final rail")

    def test_continuation_screen_finds_the_shortest_run_that_confirms_a_held_rail(self):
        def rows(n):
            return self.blocks(n=n, voltage=lambda c: 1.565 - .3 * math.exp(-c / 3.5e6 / 12e-6))

        def graded(blocks):
            return dict(zip(sustained.POINT, sustained.point(blocks, 3.3, VTH, 3e-5, **continuation_screen.CALLS)))

        short = rows(24)
        saved = [dict(r) for r in short]
        self.assertEqual(graded(short)["evidence"], continuation_screen.OPEN)
        # The call at 68 us needs 40 us of continuation: 27 checkpoints of 4 us, three more than recorded.
        assumed = continuation_screen.needed(short, 3.3, VTH, 3e-5)
        self.assertEqual((len(assumed), graded(assumed)["settled"], graded(assumed)["confirmed_for_us"]), (27, 1, "40"))
        self.assertEqual(graded(continuation_screen.extended(short, 2))["evidence"], continuation_screen.OPEN)
        # A measured run of that length settles by the same call.
        self.assertEqual((graded(rows(27))["settled"], graded(rows(27))["confirmed_for_us"]), (1, "40"))
        # Assumed checkpoints are marked, restate the stop and leave the recorded trace alone.
        self.assertEqual(short, saved)
        mark = continuation_screen.ASSUMED
        self.assertEqual({(r["deck_sha256"], r["trace_sha256"], r["tstop_s"]) for r in assumed},
                         {(short[0]["deck_sha256"] + mark, "trace" + mark, repr((27 * 14 + 1) / 3.5e6))})
        self.assertEqual([r["cycle_lock_rails"] for r in assumed[24:]], ["O" * 14] * 3)
        self.assertEqual({r["vwin_final_avg_v"] for r in assumed[23:]}, {short[-1]["vwin_final_avg_v"]})

    def test_continuation_screen_cannot_confirm_a_copy_without_a_measured_decay(self):
        # Motion stops between checkpoints and leaves no decay to time. Holding the rail
        # for 40 us more ends as "no resolved decay on final rail", so no run length is forecast.
        rows = self.blocks(n=3, voltage=lambda c: 1.565 + .001 * max(0, 8 - c))
        p = dict(zip(sustained.POINT, sustained.point(rows, 3.3, VTH, 3e-5, **continuation_screen.CALLS)))
        self.assertEqual(p["evidence"], continuation_screen.OPEN)
        self.assertIsNone(continuation_screen.needed(rows, 3.3, VTH, 3e-5))
        long = continuation_screen.extended(rows, 11)
        p = dict(zip(sustained.POINT, sustained.point(long, 3.3, VTH, 3e-5, **continuation_screen.CALLS)))
        self.assertEqual((p["settled"], p["evidence"]), (0, "no resolved decay on final rail"))

    @staticmethod
    def unlaunched_corner():
        """Saved 50 MHz checkpoints of a corner whose two reruns never launched (RECORD-015 job x24)."""
        tag, out = "mos_ff_res_typ_cap_typ_27_3V", []
        for name in R14_SETS:
            with gzip.open(t.HERE.parent / "corners" / name / "checkpoints.csv.gz", "rt", newline="") as fh:
                header, *lines = fh.read().splitlines()
            tag_col, freq_col = (header.split(",").index(c) for c in ("corner_tag", "fref_hz"))
            out += [line for line in lines
                    if line.split(",")[tag_col] == tag and float(line.split(",")[freq_col]) == 50e6]
        return tag, "\n".join([header, *out, ""]).encode()

    @staticmethod
    def run_screen(module, *args):
        with patch.object(sys, "argv", [module.__file__, *map(str, args)]), \
                contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            module.main()

    def test_continuation_screen_keeps_an_unlaunched_forecast_apart_from_measured_trips(self):
        tag, data = self.unlaunched_corner()
        with (t.HERE.parent / "corners/sustained-r15/unlaunched_points.csv").open() as fh:
            self.assertEqual(sum(r["corner_tag"] == tag for r in csv.DictReader(fh)), 2)
        with tempfile.TemporaryDirectory() as tmp:
            saved, out, points, trips, diff = (Path(tmp) / n for n in ("c.csv", "s.csv", "p.csv", "t.csv", "d.csv"))
            saved.write_bytes(data)
            self.run_screen(continuation_screen, saved, out)
            # The screen is the only file written. Its forecast pass sits beside the unresolved measured verdict.
            self.assertEqual({p.name for p in Path(tmp).iterdir()}, {"c.csv", "s.csv"})
            with out.open() as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual([(r["start"], r["row_verdict"], r["row_if_confirmed"]) for r in rows if r["sign"] == "pos"],
                             [("charged", "unresolved", "pass"), ("discharged", "unresolved", "pass")])
            self.assertFalse(set(rows[0]) & {"verdict", "method", "a_grade", "d_grade", "sep_lo_ns"})
            # The measured grid of the same checkpoints has no pass and neither missing edge.
            sustained.replay(saved, points, trips, **continuation_screen.CALLS)
            with trips.open() as fh:
                grid = list(csv.DictReader(fh))
            self.assertNotIn("pass", {r["verdict"] for r in grid})
            row, = (r for r in grid if (r["corner_tag"], r["fref_hz"], r["sign"]) == (tag, "5e+07", "pos"))
            self.assertEqual((row["a_hi_frac"], row["d_lo_frac"], row["sep_lo_ns"], row["verdict"]),
                             ("NA", "NA", "NA", "unresolved"))
            # Grid tools refuse the screen, and no option saves the regraded grid.
            with self.assertRaisesRegex(ValueError, "different rows"):
                sustained.changes(trips, out, diff)
            with self.assertRaises(SystemExit):
                self.run_screen(continuation_screen, saved, out, "--grid", diff)
            self.assertFalse(diff.exists())

    def test_screens_do_not_overwrite_their_checkpoints(self):
        data = self.unlaunched_corner()[1]
        with tempfile.TemporaryDirectory() as tmp:
            saved, soft, hard = (Path(tmp) / n for n in ("c.csv", "soft.csv", "hard.csv"))
            saved.write_bytes(data)
            soft.symlink_to(saved)
            hard.hardlink_to(saved)
            for module, out in product((continuation_screen, margin_screen), (saved, soft, hard)):
                with self.subTest(screen=module.__name__, out=out.name):
                    with self.assertRaisesRegex(ValueError, "must be distinct"):
                        self.run_screen(module, saved, out)
                    self.assertEqual(saved.read_bytes(), data)

    def test_screens_replace_an_output_linked_to_their_checkpoints_while_they_run(self):
        data = self.unlaunched_corner()[1]
        for module, link in product((continuation_screen, margin_screen), ("hardlink_to", "symlink_to")):
            with self.subTest(screen=module.__name__, link=link), tempfile.TemporaryDirectory() as tmp:
                saved, out = Path(tmp) / "c.csv", Path(tmp) / "s.csv"
                saved.write_bytes(data)
                real = module.screen

                def linked(*args):
                    result = real(*args)
                    getattr(out, link)(saved)       # the alias appears after the path check, before the write
                    return result

                with patch.object(module, "screen", linked):
                    self.run_screen(module, saved, out)
                self.assertEqual(saved.read_bytes(), data)
                self.assertFalse(out.is_symlink() or out.samefile(saved))
                self.assertEqual(out.read_text().splitlines()[0], ",".join(module.COLUMNS))
                self.assertEqual({p.name for p in Path(tmp).iterdir()}, {"c.csv", "s.csv"})

    def test_continuation_screen_reads_checkpoints_without_a_final_newline(self):
        data = self.unlaunched_corner()[1]
        with tempfile.TemporaryDirectory() as tmp:
            saved, whole, cut = (Path(tmp) / n for n in ("c.csv", "whole.csv", "cut.csv"))
            saved.write_bytes(data)
            self.run_screen(continuation_screen, saved, whole)
            saved.write_bytes(data.removesuffix(b"\n"))
            self.run_screen(continuation_screen, saved, cut)
            self.assertEqual(cut.read_bytes(), whole.read_bytes())

    def test_checkpoint_margin_takes_the_drift_of_one_whole_block(self):
        call = sustained.CheckpointCall

        def margin(mean, previous_mean=1.6, span=200, freq=50e6, away=0., rail="IN", previous_rail="IN"):
            previous = call(1000 - span, previous_rail, previous_rail, previous_rail, previous_mean, 0., 0)
            return sustained.checkpoint_margin(previous, call(1000, rail, rail, rail, mean, away, 0),
                                               .3, freq, VTH, 3e-5)

        ripple = 3e-5 * (.3 / 50e6) / t.C_WIN_MIN
        # The DRIFT_RES floor is 1 mV over a 4 us block at either f_ref, against 100 mV
        # between adjacent two-cycle means at 50 MHz.
        travel, slack = margin(1.6)
        self.assertAlmostEqual(travel, 1e-3)
        self.assertAlmostEqual(slack, 1.6 - VTH[1] - 1e-3 - ripple - t.GUARD)
        self.assertAlmostEqual(margin(1.6, span=14, freq=3.5e6)[0], 1e-3)
        # A short final block uses its actual span, unlike the nominal reach screen.
        self.assertAlmostEqual(margin(1.6, span=44, freq=24.4e6)[0], .0976 / 44)
        self.assertAlmostEqual(settle_reach.required_margin(0, .3, 24.4e6, checkpoint_drift=True) - t.GUARD,
                               .0976 / 98)
        self.assertAlmostEqual(t.DRIFT_RES * t.TAU_MAX * 50e6 / 2, .1)
        # 0.5 mV of approach over the block projects 5 mV, though adjacent means resolve none of it.
        self.assertAlmostEqual(margin(1.5995, away=-5e-5)[0], 5e-3)
        # No call across a rail change, on a mixed block, without a previous block,
        # or while the adjacent means still show a resolved change.
        self.assertIsNone(margin(1.6, previous_rail="OUT"))
        self.assertIsNone(margin(1.6, rail="TOG", previous_rail="TOG"))
        self.assertIsNone(margin(1.6, away=-2e-4))
        self.assertIsNone(sustained.checkpoint_margin(None, call(1000, "IN", "IN", "IN", 1.6, 0., 0),
                                                      .3, 50e6, VTH, 3e-5))
        # An unlocked copy is measured from the rising threshold.
        self.assertAlmostEqual(margin(1.5, previous_mean=1.5, rail="OUT", previous_rail="OUT")[1],
                               VTH[0] - 1.5 - 1e-3 - ripple - t.GUARD)

    def test_prefix_check_and_margin_screen_expose_a_contradicted_checkpoint_drift_call(self):
        def rows(rail=None):
            return self.blocks(n=34, voltage=lambda c: 1.565 - .3 * math.exp(-c / 3.5e6 / 12e-6), rail=rail)

        late = rows(lambda c: "I" if c >= 460 else "O")
        # Without the option the prefixes make no call, so there is nothing to contradict.
        self.assertFalse([c for c, _, _ in prefix_check.prefixes(late, 3.3, VTH, 3e-5) if c])
        calls = [(c, held) for c, held, _ in prefix_check.prefixes(late, 3.3, VTH, 3e-5, True) if c]
        self.assertEqual(calls, [("checkpoint-drift bounded call confirmed over 40 us", False)] * 6)
        p = dict(zip(sustained.POINT, sustained.point(late, 3.3, VTH, 3e-5, checkpoint_drift=True)))
        self.assertEqual((p["settled"], p["evidence"]), (0, "earlier settled call contradicted"))
        # The screen applies the margin test alone, without the 40 us confirmation.
        screened = list(margin_screen.checkpoints(late, 3.3, VTH, 3e-5))
        self.assertEqual(({leaves for leaves, *_ in screened}, sum(slack > 0 for _, slack, _, _ in screened)),
                         ({True}, 16))
        held = list(margin_screen.checkpoints(rows(), 3.3, VTH, 3e-5))
        self.assertEqual(({leaves for leaves, *_ in held}, sum(slack > 0 for _, slack, _, _ in held)),
                         ({False}, 18))
        # Nothing is screened from the block in which a copy leaves its starting rail.
        # The first block has no earlier mean; the eighth holds cycle 100.
        early = self.blocks(n=34, voltage=lambda c: 1.565, rail=lambda c: "I" if c >= 100 else "O")
        self.assertEqual([(leaves, left) for leaves, _, _, left in margin_screen.checkpoints(early, 3.3, VTH, 3e-5)],
                         [(True, 477 - stop) for stop in range(29, 100, 14)])

    def test_margin_screen_can_take_the_measured_vwin_extreme_in_place_of_the_ripple_bound(self):
        def rows():
            return self.blocks(n=34, voltage=lambda c: 1.565 - .3 * math.exp(-c / 3.5e6 / 12e-6))

        def passing(blocks, **how):
            return [slack > 0 for _, slack, _, _ in margin_screen.checkpoints(blocks, 3.3, VTH, 3e-5, **how)]

        # These cycles ripple 10 mV about their mean, against a worst-case bound of 0.28 V. The candidate
        # passes every checkpoint that the bound passes, and two that it does not.
        bound, measured = passing(rows()), passing(rows(), measured=True)
        self.assertEqual((len(bound), sum(bound), sum(measured)), (20, 18, 20))
        self.assertTrue(all(m or not b for b, m in zip(bound, measured)))
        # It reads the recorded extreme: one within GUARD of the 1.9 V threshold fails, whatever the mean.
        near = rows()
        for row in near:
            row["vwin_max_v"] = "1.86"
        self.assertEqual((sum(passing(near)), sum(passing(near, measured=True))), (18, 0))
        # A checkpoint without a recorded extreme is left out. It does not fall back to the bound.
        bare = rows()
        bare[-1]["vwin_max_v"] = "NA"
        self.assertEqual((len(passing(bare)), len(passing(bare, measured=True))), (20, 19))

    def test_measured_margin_checks_both_vwin_bounds_on_either_rail(self):
        for start, rail in (("charged", "I"), ("discharged", "O")):
            first, last = self.blocks(n=2, voltage=lambda c: 1.5, rail=lambda c: rail, start=start)
            for field, outside in (("vwin_min_v", "1.501"), ("vwin_max_v", "1.499")):
                for value in (outside, "inf", "-inf", "nan"):
                    with self.subTest(start=start, field=field, value=value):
                        blocks = [first, dict(last, **{field: value})]
                        with self.assertRaisesRegex(ValueError, "inconsistent VWIN extrema"):
                            list(margin_screen.checkpoints(blocks, 3.3, VTH, 3e-5, measured=True))
                        # The original ripple bound uses neither measured extreme.
                        self.assertEqual(len(list(margin_screen.checkpoints(blocks, 3.3, VTH, 3e-5))), 1)

    def test_measured_margin_skips_only_the_checkpoint_missing_the_required_extreme(self):
        for start, rail, field in (("charged", "I", "vwin_min_v"), ("discharged", "O", "vwin_max_v")):
            with self.subTest(start=start):
                blocks = self.blocks(n=3, voltage=lambda c: 1.5, rail=lambda c: rail, start=start)
                blocks[1][field] = "NA"
                # The missing extreme does not erase the mean used for the next block's drift.
                points = margin_screen.checkpoints(blocks, 3.3, VTH, 3e-5, measured=True)
                self.assertEqual([left for _, _, _, left in points], [0])

    def test_measured_margin_encloses_every_recorded_mean(self):
        first, last = self.blocks(n=2, voltage=lambda c: 1.5)
        # The first cycle of the block contributes to neither of its two closing means.
        for outside in ("1.48", "1.52"):
            cycles = last["cycle_vwin_avg_v"].split()
            cycles[0] = outside
            blocks = [first, dict(last, cycle_vwin_avg_v=" ".join(cycles))]
            with self.subTest(cycle=outside), self.assertRaisesRegex(ValueError, "inconsistent VWIN extrema"):
                list(margin_screen.checkpoints(blocks, 3.3, VTH, 3e-5, measured=True))
        # Older records can omit the cycle history. Equality at either bound is valid.
        del last["cycle_vwin_avg_v"]
        last.update(vwin_min_v="1.5", vwin_max_v="1.5")
        self.assertEqual(len(list(margin_screen.checkpoints([first, last], 3.3, VTH, 3e-5, measured=True))), 1)
        for field in ("vwin_prev_avg_v", "vwin_final_avg_v"):
            blocks = [first, dict(last, **{field: "1.50005"})]
            with self.subTest(mean=field), self.assertRaisesRegex(ValueError, "inconsistent VWIN extrema"):
                list(margin_screen.checkpoints(blocks, 3.3, VTH, 3e-5, measured=True))

    def test_prefix_check_counts_a_call_that_its_continuation_contradicts(self):
        def voltage(c):
            return 1.2 - .001 * min(c, 14)

        rows = self.blocks(n=5, voltage=voltage, rail=lambda c: "I" if c >= 50 else "O")
        calls = list(prefix_check.prefixes(rows, 3.3, VTH, 3e-5))
        # Two and three blocks end on a settled OUT call that cycle 50 breaks.
        # The four-block prefix ends in the mixed block and makes no call.
        self.assertEqual(calls, [("moving away, sustained rail", False, 42),
                                 ("moving away, sustained rail", False, 28), (None, True, 14)])
        # Even a brief excursion in the middle of the continuation breaks the
        # prediction, though the block and the trace both finish OUT.
        excursion = self.blocks(n=5, voltage=voltage, rail=lambda c: "T" if c == 50 else "O")
        excursion[3].update(cycle_lock_rails="NA", cycle_vwin_avg_v="NA")
        self.assertEqual(list(prefix_check.prefixes(excursion, 3.3, VTH, 3e-5)), calls)
        steady = self.blocks(n=5, voltage=voltage)
        steady[-1].update(cycle_lock_rails="NA", cycle_vwin_avg_v="NA")
        self.assertEqual([held for _, held, _ in prefix_check.prefixes(steady, 3.3, VTH, 3e-5)], [True] * 3)

    def test_prefix_check_rejects_evidence_that_would_hide_a_contradiction(self):
        def rows(rail):
            return self.blocks(n=5, voltage=lambda c: 1.05 - .001 * min(c, 14), rail=rail)

        def switching(c):
            return "T" if c == 12 else "I" if c >= 58 else "O"

        def check(trace):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "checkpoints.csv"
                t.r3.write_csv(path, sustained.COLUMNS, [[r[c] for c in sustained.COLUMNS] for r in trace])
                return prefix_check.check(path)

        # Cycle 58, in the last block, leaves the rail of all three prefixes. The
        # first is too short for a cycle-boundary call; the other two make one.
        full = rows(switching)
        call = "moving away between checkpoints, no reverse on final rail"
        table, failures = check(full)
        self.assertEqual(failures, [("u", "pos", call)] * 2)
        self.assertEqual([r[2:8] for r in table], [[call, 3, 3, 2, 0, 2]])
        # The last block's extrema still disprove both calls when its exact
        # transition cycle is unknown, even without per-cycle VWIN samples.
        mixed = dict(full[-1], cycle_lock_rails="NA")
        for last in (mixed, dict(mixed, cycle_vwin_avg_v="NA")):
            with self.subTest(missing_vwin=last["cycle_vwin_avg_v"] == "NA"):
                self.assertEqual(check(full[:-1] + [last]), (table, failures))
        # A purportedly clean OUT block cannot end with two whole IN cycles.
        with self.assertRaisesRegex(ValueError, "inconsistent LOCK extrema"):
            check(full[:-1] + [dict(mixed, lock_min_v="3.25")])
        # The cumulative inputs may repeat a trace, in any order.
        self.assertEqual(check(full + full[::-1]), (table, failures))

        # Without the last block the trace stops one block short of its request.
        with self.assertRaisesRegex(ValueError, "incomplete successful trace"):
            check(full[:-1])
        with self.assertRaisesRegex(ValueError, "discontinuous"):
            check(full[:2] + full[3:])
        conflict = rows(lambda c: "T" if c == 12 else "O")[-1]
        for trace in (full + [conflict], [conflict] + full):
            with self.assertRaisesRegex(ValueError, "conflicting checkpoints"):
                check(trace)
        # A drive count that disagrees with the recorded duty cannot drop the trace.
        with self.assertRaisesRegex(ValueError, "inconsistent PFD"):
            check(full[:-1] + [dict(full[-1], bad_drive_cycles="1")])
        # Consistent wrong drive and aborted runs make no prediction to test.
        undriven = dict(full[-1], bad_drive_cycles="1", signed_pulses_min="0")
        self.assertEqual(check(full[:-1] + [undriven]), ([], []))
        self.assertEqual(check([dict(r, run_status="aborted") for r in full[:-1]]), ([], []))

    def test_nondecaying_resolved_tail_invalidates_the_time_bound(self):
        def voltage(c):
            return .95 - .32 * math.exp(-c / 42) + (.005 if c > 210 else 0)
        p = self.observation(self.blocks(voltage=voltage))
        self.assertEqual((p["settled"], p["max_effective_tau_us"]), (0, "nondecaying"))

    def test_short_window_prediction_is_checked_even_inside_a_mixed_block(self):
        p = self.observation(self.blocks(rail=lambda c: "T" if c < 13 else "I" if c < 15 else "O"))
        self.assertEqual((p["contradicted_calls"], p["settled"]), (1, 0))
        self.assertEqual(p["evidence"], "earlier settled call contradicted")

    def test_opposite_rail_dwell_inside_or_across_checkpoints(self):
        for first, last in [(17, 22), (23, 28), (28, 29)]:
            with self.subTest(first=first):
                p = self.observation(self.blocks(n=4, voltage=lambda c: 1.2 - .002*c,
                                                 rail=lambda c: "I" if first <= c <= last else "O"))
                self.assertGreater(p["contradicted_calls"], 0)
                self.assertEqual((p["rail_switches"], p["settled"]), (2, 0))

    def test_reverse_drift_between_checkpoints_and_across_their_boundary(self):
        # Two falling windows at the first checkpoint support an OUT call.
        # A later two-cycle rise must veto it even if the final mean falls.
        def voltage(c):
            return 1.2 - .001 * min(c, 14)
        for peak in (16, 23, 29):
            rows = self.blocks(n=3, voltage=lambda c: voltage(c) + (.001 if c in (peak, peak+1) else 0))
            self.assertEqual(self.observation(rows)["settled"], 0)
        self.assertEqual(self.observation(self.blocks(n=3, voltage=voltage))["settled"], 1)

    def test_repeated_rail_switching_reaches_the_trip_grade(self):
        def ladder(width, start, state):
            delta = .001 if state == "I" else -.001
            return self.blocks(n=3, width=width, start=start, voltage=lambda c: 1.5 + delta*c,
                               rail=lambda c: state)

        brackets = (ladder(.18, "discharged", "I") + ladder(.19, "discharged", "O")
                    + ladder(.29, "charged", "I") + ladder(.30, "charged", "O"))
        def grade(extra):
            with tempfile.TemporaryDirectory() as tmp:
                source, obs, grid = (Path(tmp) / f for f in ("checkpoints", "points", "trips"))
                with source.open("w", newline="") as fh:
                    writer = csv.DictWriter(fh, sustained.COLUMNS)
                    writer.writeheader()
                    writer.writerows(brackets + extra)
                sustained.replay(source, obs, grid)
                with grid.open() as fh:
                    return next(r for r in csv.DictReader(fh) if r["method"] == "PFD_LADDER")

        self.assertEqual(grade([])["steady"], "1")
        repeated, single = [], []
        for n in (10, 20):
            repeated.extend(self.blocks(n=n, width=.187, rail=lambda c: "IO"[((c-1)//4) % 2]))
            single.extend(self.blocks(n=n, width=.187, rail=lambda c: "O" if c < 14*n else "T"))
        g = grade(repeated)
        self.assertEqual((g["steady"], g["verdict"]), ("0", "miss"))
        self.assertIn("repeated LOCK switching", g["note"])
        g = grade(single)
        self.assertEqual((g["steady"], g["verdict"]), ("unresolved", "unresolved"))
        # A clean final checkpoint cannot erase switching under the same drive.
        early_switches = self.blocks(n=10, width=.187, rail=lambda c: "I" if 17 <= c <= 22 else "O")
        self.assertEqual(grade(early_switches)["steady"], "0")
        for row in early_switches:
            row["run_status"] = "aborted"
        self.assertEqual(grade(early_switches)["steady"], "1")

    def test_collector_binds_model_and_waveform_receipts(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            work = Path(tmp)
            points = work / "width.csv"
            points.write_text(f"{TAG},a,0.18,50000000,0.00002\n")
            args = argparse.Namespace(work=work, fref=50e6, netlist=t.SNAPSHOT, points=points, shard="0/1",
                                      shard_by_corner=False, split_signs=False, legacy_starts=False, stim="pfd", trace=True,
                                      trtol=1, gear=False, pwl=False, timeout=1800)
            t.cmd_ladder_build(args)
            (work / "pinned-request").symlink_to(work / "request", target_is_directory=True)
            uid, = json.loads((work / "meta.json").read_text())
            deck = work / "pinned-request" / (uid + ".sp")
            unit = work / "out" / uid
            unit.mkdir(parents=True)
            models = {"models/test.lib": "abc"}
            digest = sustained.sha(deck)
            key = dict(engine="ngspice", outputs=["trace.tsv"], inputs={}, includes=models, deck_sha256=digest)
            result = dict(id=uid, deck_sha256=digest, status="timeout", host_resolved=[])
            receipt = dict(key=key, result=result, output_sha256={})
            (unit / "unit.json").write_text(json.dumps(receipt))
            (unit / "stdout.txt").write_text("")
            rows = list(sustained.collect(work, models))
            self.assertEqual([r[sustained.COLUMNS.index("run_status")] for r in rows], ["timeout"] * 2)
            with self.assertRaisesRegex(ValueError, "model receipt mismatch"):
                list(sustained.collect(work, {"models/test.lib": "different"}))
            (unit / "trace.tsv").write_text("unbound waveform")
            with self.assertRaisesRegex(ValueError, "not produced by the request deck"):
                list(sustained.collect(work, models))
            (unit / "stdout.txt").write_text(t.request_stamp(work, uid))
            with self.assertRaisesRegex(ValueError, "trace digest mismatch"):
                list(sustained.collect(work, models))

    def test_cycle_split_preserves_pulse_width_and_polarity(self):
        # A mesh with samples on both sides of the period edge. One trapezoidal
        # pulse of 0.20 T area, plus a wrong-polarity copy with identical ERR.
        def trace():
            lines = ["time v(xpa.err) pa_drive v(xpa.vwin) v(lk_pa) "
                     "v(xna.err) na_drive v(xna.vwin) v(lk_na)"]
            for t in [0] + [(i + .5) / 40 for i in range(80)] + [2]:
                pulse = int(0.05 < t % 1 < 0.25)
                lines.append(f"{t} {3*pulse} {pulse} 1 3 {3*pulse} {-pulse} 1 3")
            return io.StringIO("\n".join(lines))
        (cycle, rows), = sustained.periods(trace(), ("pa", "na"), 1, 2)
        self.assertEqual((cycle, rows[0][0], rows[-1][0]), (1, 1, 2))
        single = io.StringIO("\n".join(" ".join(line.split()[:5]) for line in trace()))
        (cycle, isolated), = sustained.periods(single, ("pa",), 1, 2)
        self.assertEqual(isolated, [sample[:5] for sample in rows])
        good, bad = (sustained.cycle_stats(rows, i, 3, .2) for i in (1, 5))
        self.assertAlmostEqual(good[0], .2)
        self.assertTrue(good[-1])
        self.assertFalse(bad[-1])
        # A short pulse in the opposite direction can hide inside the duty tolerance.
        opposite = [r.copy() for r in isolated]
        opposite[len(opposite) // 2][2] = -.8
        extra = sustained.cycle_stats(opposite, 1, 3, .2)
        self.assertTrue(t.drive_ok(extra[1], .2))
        self.assertFalse(extra[-1])
        with self.assertRaisesRegex(ValueError, "does not end"):
            list(sustained.periods(trace(), ("pa", "na"), 1, 3))

    def test_interrupted_trace_drops_only_its_cut_last_row(self):
        rows = ["time v(xpa.err) pa_drive v(xpa.vwin) v(lk_pa)\n"]
        rows += [f"{t} 0 0 1 3\n" for t in [0] + [(i + .5) / 40 for i in range(80)]]
        cut = "".join(rows) + "2.0125 0 0 1 -2.4e-"
        self.assertEqual([c for c, _ in sustained.periods(io.StringIO(cut), ("pa",), 1)], [])
        whole = "".join(rows) + "2 0 0 1 3\n"
        self.assertEqual([c for c, _ in sustained.periods(io.StringIO(whole + "2.0125 0"), ("pa",), 1)], [1])
        with self.assertRaises(ValueError):
            list(sustained.periods(io.StringIO(cut), ("pa",), 1, 2))

class SettleReach(unittest.TestCase):
    def test_reach_is_required_margin_over_fitted_slope(self):
        freq, imax = 24.4e6, 4e-5
        points = {0.270: (1.60, 0.05), 0.280: (1.45, 0.05)}     # -15 V per T
        fit = settle_reach.reach(points, (1.8, 1.35), imax, freq, "charged")
        trip = 0.280 + (1.35 - 1.45) / -15
        margin = settle_reach.required_margin(imax, trip, freq)
        self.assertAlmostEqual(float(fit[-2]), margin / 15, places=5)
        self.assertAlmostEqual(float(fit[-1]), (margin - 0.05) / 15, places=5)
        self.assertIsNone(settle_reach.reach({0.270: (1.6, 0.05)}, (1.8, 1.35), imax, freq, "charged"))

    def test_required_margin_matches_the_settling_rule(self):
        freq, frac, imax, vth = 50e6, 0.25, 4e-5, (1.8, 1.35)
        margin = settle_reach.required_margin(imax, frac, freq)
        for extra, settled in ((1e-6, 1), (-1e-6, 0)):
            v = vth[1] + margin + extra
            g = dict(x_vwin1=v, x_vwin2=v, x_lock_min=0.0, x_lock_max=0.0)
            self.assertEqual(t.copy_state(g, "x", 3.3, vth, frac, freq, i_max=imax), ("IN", settled))


if __name__ == "__main__":
    unittest.main()
