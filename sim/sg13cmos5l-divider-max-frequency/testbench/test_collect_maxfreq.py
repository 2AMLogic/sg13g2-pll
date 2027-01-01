"""Exercise partial campaigns and replay the archived divider frequency sweeps.

    python3 -B sim/sg13cmos5l-divider-max-frequency/testbench/test_collect_maxfreq.py

The full historical sweeps can replay from the phase CSVs alone. For an
overlapping refinement request, the generator manifest identifies outstanding
frequencies even if late coarse results move the observed bounds.
"""
import csv
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
COLLECTOR = HERE / "collect_maxfreq.py"
sys.path.insert(0, str(HERE))  # python3 -I: no script dir
sys.path.insert(0, str(BENCH.parent / "tools"))
from frontends.swallow_evidence import swallow_vectors  # noqa: E402
from comparison_evidence import ComparisonInputs  # noqa: E402
from gen_maxfreq_requests import frontend_units  # noqa: E402
from maxfreq_grid import comparison_refinements  # noqa: E402
from replay_record_008 import replay_job  # noqa: E402
from replay_record_010 import replay as replay_record_010  # noqa: E402
from replay_record_011 import replay as replay_record_011  # noqa: E402
from test_stage_pinned_pdk import make_synthetic_pdk  # noqa: E402
# Archived sweep -> (committed corners directory, committed generator directory).
SWEEPS = {
    "RECORD-001": (BENCH / "corners", HERE / "maxfreq"),
    "RECORD-003": (BENCH / "corners/repair", HERE / "maxfreq-repair"),
}


def run(collector, *args):
    return subprocess.run([sys.executable, "-IB", str(collector), *args],
                          capture_output=True, text=True, check=False)


def firstfail_points(brackets):
    return {(u["mos"], u["temp"], u["vdd"], u["n_nominal"]): u["fin_mhz"]
            for u in frontend_units("firstfail", brackets)}


def nominal_127_rows(phase):
    archive, _ = SWEEPS["RECORD-001"]
    with (archive / f"maxfreq-{phase}.csv").open() as f:
        return {float(r["fin_mhz"]): r for r in csv.DictReader(f)
                if (r["mos_corner"], float(r["temp_c"]), float(r["vdd_v"]), r["n_nominal"])
                == ("mos_tt", 27, 3.3, "127")}


def write_rows(path, rows):
    rows = list(rows)
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


class FrequencyMerge(unittest.TestCase):
    def assert_matches_archive(self, corners, out, archive_corners, archive_gen):
        for name in ("maxfreq.csv", "max-freq-by-corner.csv"):
            self.assertEqual((corners / name).read_bytes(),
                             (archive_corners / name).read_bytes(), name)
        self.assertEqual((out / "brackets.json").read_bytes(),
                         (archive_gen / "brackets.json").read_bytes(), "brackets.json")

    def test_two_stage_replay_matches_the_archive(self):
        """RECORD-003's replay command: the coarse table alone (the refine
        request's input), then coarse+refine, with --manifestdir naming a
        directory that holds no manifest."""
        for record, (archive_corners, archive_gen) in SWEEPS.items():
            with self.subTest(record=record), tempfile.TemporaryDirectory() as tmp:
                out, corners = Path(tmp) / "out", Path(tmp) / "corners"
                out.mkdir()
                corners.mkdir()
                merge = ("--merge", str(out), "--manifestdir", str(out),
                         "--outdircorners", str(corners))

                shutil.copy(archive_corners / "maxfreq-coarse.csv", corners)
                result = run(COLLECTOR, *merge)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual((corners / "maxfreq.csv").read_bytes(),
                                 (corners / "maxfreq-coarse.csv").read_bytes())
                bounds = (corners / "max-freq-by-corner.csv").read_text().splitlines()[1:]
                brackets = json.loads((out / "brackets.json").read_text())["cells"]
                self.assertEqual(len(bounds), 18)
                self.assertEqual(len(brackets), len(bounds))
                firstfail = firstfail_points(out / "brackets.json")
                self.assertEqual(firstfail["mos_tt", 27, 3.3, 64], 1152)
                if record == "RECORD-001":
                    # This complete, one-sided cell fails even at the band floor.
                    self.assertEqual(firstfail["mos_tt", 125, 3.3, 127], 640)

                shutil.copy(archive_corners / "maxfreq-refine.csv", corners)
                result = run(COLLECTOR, *merge)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assert_matches_archive(corners, out, archive_corners, archive_gen)
                firstfail = firstfail_points(out / "brackets.json")
                self.assertEqual(firstfail["mos_tt", 27, 3.3, 64], 1136)
                self.assertFalse((out / "manifest.json").exists())

    def test_interrupted_coarse_run_has_no_measured_bound(self):
        dut = HERE / "frontends/tspc_mstg_xd2"
        archive = dut / "corners"
        with (archive / "maxfreq-coarse.csv").open() as f:
            evidence = list(csv.DictReader(f))
        self.assertEqual(Counter(row["verdict"] for row in evidence),
                         {"exact": 160, "engine-error": 32})
        report = json.loads((dut / "coarse_tt27c.report.json").read_text())
        receipt = json.loads((dut / "run-coarse_tt27c/batch-receipt.json").read_text())
        self.assertEqual(receipt["job_id"], "klt-sim-47a1f0ec9e1f")
        self.assertEqual(report["environment"]["remote"]["job_id"], receipt["job_id"])
        self.assertEqual(report["errored"], 32)
        self.assertEqual({row["unit"] for row in evidence if row["verdict"] == "engine-error"},
                         {unit["id"] for unit in report["units"]})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            shutil.copy(archive / "maxfreq-coarse.csv", out)
            result = run(COLLECTOR, "--merge", str(out), "--outdircorners", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_matches_archive(out, out, archive, archive.parent)
            with (out / "max-freq-by-corner.csv").open() as f:
                rows = list(csv.DictReader(f))
            nominal = [r for r in rows if (r["mos_corner"], r["temp_c"], r["vdd_v"])
                       == ("mos_tt", "27", "3.3")]
            self.assertEqual({r["n_nominal"] for r in nominal}, {"64", "127"})
            for row in nominal:
                self.assertEqual(row["bound"], "unmeasured")
                for field in ("last_exact_fin_mhz", "first_fail_fin_mhz", "resolution_mhz"):
                    self.assertEqual(row[field], "NA")
            self.assertEqual(sum(r["last_exact_fin_mhz"] == "1562" for r in rows), 10)
            self.assertEqual(frontend_units("firstfail", out / "brackets.json"), [])
            brackets = json.loads((out / "brackets.json").read_text())["cells"]
            unmeasured = [(c["mos"], c["temp"], c["vdd"], c["n_nominal"]) for c in brackets
                          if c["last_exact_mhz"] is None and c["first_fail_mhz"] is None]
            self.assertEqual(unmeasured, [("mos_tt", 27, 3.3, 64), ("mos_tt", 27, 3.3, 127)])

    def test_complete_coarse_grid_is_one_sided_at_every_corner(self):
        """Recount RECORD-008 and merge its observations for all nine corners."""
        archive = HERE / "frontends/tspc_mstg_xd2/record-008/corners"
        replay = run(HERE / "replay_record_008.py", "coarse")
        self.assertEqual(replay.returncode, 0, replay.stderr)
        self.assertEqual(replay.stdout.encode(), (archive / "maxfreq-coarse.csv").read_bytes())
        self.assertEqual(Counter(row["verdict"] for row in csv.DictReader(replay.stdout.splitlines())),
                         {"exact": 288})
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "maxfreq-coarse.csv").write_text(replay.stdout)
            result = run(COLLECTOR, "--merge", str(out), "--outdircorners", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_matches_archive(out, out, archive, archive.parent)
            with (out / "max-freq-by-corner.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 18)
            for row in rows:
                self.assertEqual(row["bound"], "exact at every swept frequency (up to 1562 MHz)")
                self.assertEqual(row["last_exact_fin_mhz"], "1562")
                self.assertEqual(row["first_fail_fin_mhz"], "NA")
                self.assertEqual(row["resolution_mhz"], "64")
            self.assertEqual({(r["mos_corner"], r["temp_c"], r["vdd_v"]) for r in rows},
                             {("mos_tt", "27", "3.3"), ("mos_ss", "27", "3.3"), ("mos_ff", "27", "3.3"),
                              ("mos_sf", "27", "3.3"), ("mos_fs", "27", "3.3"), ("mos_tt", "-40", "3.3"),
                              ("mos_tt", "125", "3.3"), ("mos_tt", "27", "2.97"), ("mos_tt", "27", "3.63")})
            self.assertEqual(frontend_units("firstfail", out / "brackets.json"), [])
            brackets = json.loads((out / "brackets.json").read_text())["cells"]
            unmeasured = [(c["mos"], c["temp"], c["vdd"], c["n_nominal"]) for c in brackets
                          if c["last_exact_mhz"] is None and c["first_fail_mhz"] is None]
            self.assertEqual(unmeasured, [])

    def test_sized_endpoint_replay_and_swallow_attribution(self):
        archive = HERE / "frontends/dynamic_tg_sized/corners"
        result = run(HERE / "replay_record_008.py", "detail")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.encode(), (archive / "maxfreq-detail.csv").read_bytes())
        rows = list(csv.DictReader(result.stdout.splitlines()))
        self.assertEqual(Counter(row["verdict"] for row in rows), {"exact": 28, "miscount": 8})
        periods = Counter()
        for row in rows:
            self.assertEqual(row["scored_periods"], "5")
            if row["verdict"] == "miscount":
                self.assertEqual((row["n_nominal"], row["fin_mhz"]), ("127", "1562"))
                art = json.loads((archive / f"edges_{row['unit']}.json").read_text())
                self.assertEqual(art["stage_counts"]["ck"], [int(n) for n in row["counts"].split()])
                periods.update((n, tuple(vec)) for n, vec in
                               zip(art["stage_counts"]["ck"], swallow_vectors(art["stage_counts"])))
        self.assertEqual(periods, {(125, (1, 0, 1, 1, 1)): 30, (128, (2, 1, 1, 1, 1)): 10})

    def test_sized_endpoint_rejects_report_from_unit_width_design(self):
        frontends = HERE / "frontends"
        sized = frontends / "dynamic_tg_sized"
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp)
            shutil.copytree(sized / "run-detail", archive / "run-detail")
            (archive / "corners").symlink_to(sized / "corners", target_is_directory=True)
            report_path = archive / "detail.report.json"
            shutil.copyfile(frontends / "dynamic_tg/detail.report.json", report_path)

            with self.subTest(mismatch="job ID"):
                with self.assertRaisesRegex(ValueError, "report job ID .* does not match receipt job ID"):
                    list(replay_job(sized, archive, "detail", "detail"))

            with self.subTest(mismatch="unit duration"):
                # Even with the expected job ID, the unit metadata identifies a different run.
                receipt = json.loads((archive / "run-detail/batch-receipt.json").read_text())
                report = json.loads(report_path.read_text())
                report["environment"]["remote"]["job_id"] = receipt["job_id"]
                report_path.write_text(json.dumps(report))
                with self.assertRaisesRegex(ValueError, "edge artifact disagrees with the job report"):
                    list(replay_job(sized, archive, "detail", "detail"))

    def test_interruption_does_not_turn_a_partial_sweep_into_a_full_sweep(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            (out / "maxfreq-coarse.csv").write_text(
                "mos_corner,temp_c,vdd_v,n_nominal,p_word,fin_mhz,verdict\n"
                "mos_tt,27,3.3,64,000000,640,exact\n"
                "mos_tt,27,3.3,64,000000,704,engine-error\n"
                "mos_tt,27,3.3,127,111111,640,engine-error\n"
                "mos_tt,27,3.3,127,111111,704,miscount\n")
            result = run(COLLECTOR, "--merge", str(out), "--outdircorners", str(out))
            self.assertEqual(result.returncode, 0, result.stderr)
            with (out / "max-freq-by-corner.csv").open() as f:
                exact, failed = csv.DictReader(f)
            self.assertEqual((exact["last_exact_fin_mhz"], exact["first_fail_fin_mhz"]),
                             ("640", "NA"))
            self.assertEqual(exact["bound"], "exact at every measured frequency (up to 640 MHz)")
            self.assertEqual((failed["last_exact_fin_mhz"], failed["first_fail_fin_mhz"]),
                             ("NA", "704"))
            self.assertEqual(failed["bound"], "no measured exact point (failure observed at 704 MHz)")
            self.assertEqual(frontend_units("firstfail", out / "brackets.json"), [])

    def test_missing_coarse_rows_limit_the_bound_to_measured_points(self):
        archive, _ = SWEEPS["RECORD-001"]
        with (archive / "maxfreq-coarse.csv").open() as f:
            reader = csv.DictReader(f)
            columns = reader.fieldnames
            nominal = [r for r in reader if (r["mos_corner"], r["temp_c"], r["vdd_v"])
                       == ("mos_tt", "27", "3.3") and r["n_nominal"] == "64"]
        by_freq = {float(row["fin_mhz"]): row for row in nominal}
        for freq, bound in (
            (640, "exact at every measured frequency (up to 640 MHz)"),
            (1562, "no measured exact point (failure observed at 1562 MHz)"),
        ):
            with self.subTest(freq=freq), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                with (out / "maxfreq-coarse.csv").open("w", newline="") as f:
                    writer = csv.DictWriter(f, fieldnames=columns)
                    writer.writeheader()
                    writer.writerow(by_freq[freq])
                result = run(COLLECTOR, "--merge", str(out), "--outdircorners", str(out))
                self.assertEqual(result.returncode, 0, result.stderr)
                with (out / "max-freq-by-corner.csv").open() as f:
                    row, = csv.DictReader(f)
                self.assertEqual(row["bound"], bound)
                self.assertEqual(row["resolution_mhz"], "NA")
                self.assertEqual(row["first_fail_fin_mhz"], "1562" if freq == 1562 else "NA")
                bracket_path = out / "brackets.json"
                cell, = json.loads(bracket_path.read_text())["cells"]
                self.assertIsNone(cell["first_fail_mhz"])
                if freq == 1562:
                    self.assertEqual(cell["observed_fail_mhz"], 1562)
                    self.assertEqual(cell["missing_lower_mhz"], sorted(by_freq.keys() - {1562}))
                result = run(HERE / "gen_maxfreq_requests.py", "firstfail",
                             "--brackets", bracket_path, "--outdir", out,
                             "--pinned-pdk", make_synthetic_pdk(out),
                             "--dut-snapshot", BENCH / "netlist-snapshots/divider_chain.spice")
                self.assertEqual(result.returncode, 0, result.stderr)
                request = json.loads((out / "firstfail.request.json").read_text())
                self.assertEqual(request["decks"], [])

    def test_only_missing_frequencies_below_failure_defer_diagnosis(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            header = "mos_corner,temp_c,vdd_v,n_nominal,p_word,fin_mhz,verdict\n"
            prefix = "mos_tt,27,3.3,64,000000,"
            coarse = out / "maxfreq-coarse.csv"
            coarse.write_text(header + prefix + "640,exact\n" + prefix + "704,miscount\n")
            refine = out / "maxfreq-refine.csv"
            brackets = out / "brackets.json"
            merge = ("--merge", str(out), "--outdircorners", str(out))
            result = run(COLLECTOR, *merge)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(firstfail_points(brackets), {("mos_tt", 27, 3.3, 64): 704})

            # A partial collection lacks the upper coarse row as well as two lower
            # refinement points (656 MHz interrupted, 672 MHz absent).
            coarse.write_text(header + prefix + "640,exact\n")
            refine.write_text(header + prefix + "656,engine-error\n" + prefix + "688,miscount\n")
            result = run(COLLECTOR, *merge)
            self.assertEqual(result.returncode, 0, result.stderr)
            cell, = json.loads(brackets.read_text())["cells"]
            self.assertEqual((cell["last_exact_mhz"], cell["observed_fail_mhz"]), (640, 688))
            self.assertEqual(cell["missing_lower_mhz"], [656, 672])
            self.assertEqual(frontend_units("firstfail", brackets), [])

            # A completed lower prefix establishes 672 MHz, even with 688 MHz missing.
            refine.write_text(header + prefix + "656,exact\n" + prefix + "672,miscount\n")
            result = run(COLLECTOR, *merge)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(firstfail_points(brackets), {("mos_tt", 27, 3.3, 64): 672})

    def test_late_coarse_measurements_and_overlapping_refinement(self):
        coarse = nominal_127_rows("coarse")
        refine = nominal_127_rows("refine")
        self.assertEqual(coarse[768]["counts"].split(), ["126"] * 5)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            # Write brackets separately from the generated requests.
            inputs = out / "inputs"
            brackets = out / "brackets.json"
            pdk = make_synthetic_pdk(out)

            def merge():
                result = run(COLLECTOR, "--merge", out, "--manifestdir", inputs,
                             "--outdircorners", out)
                self.assertEqual(result.returncode, 0, result.stderr)
                return json.loads(brackets.read_text())["cells"][0]

            def generate(phase):
                result = run(HERE / "gen_maxfreq_requests.py", phase, "--brackets", brackets,
                             "--pinned-pdk", pdk, "--outdir", inputs,
                             "--dut-snapshot", BENCH / "netlist-snapshots/divider_chain.spice")
                self.assertEqual(result.returncode, 0, result.stderr)
                request = json.loads((inputs / f"{phase}.request.json").read_text())
                manifest = json.loads((inputs / "manifest.json").read_text())
                return [manifest[d["id"]]["fin_mhz"] for d in request["decks"]]

            write_rows(out / "maxfreq-coarse.csv", [coarse[640], coarse[832]])
            cell = merge()
            self.assertEqual(cell["missing_lower_mhz"], [704, 768])
            self.assertEqual(generate("refine"), [])

            write_rows(out / "maxfreq-coarse.csv", [coarse[640], coarse[704], coarse[768]])
            self.assertEqual(merge()["first_fail_mhz"], 768)
            self.assertEqual(generate("refine"), [720, 736, 752])

            # An older campaign could already have issued a wide request from
            # these two observations. Recreate it with the original bracket format.
            legacy_cell = {k: v for k, v in cell.items()
                           if k not in ("observed_fail_mhz", "missing_lower_mhz")}
            legacy_cell["first_fail_mhz"] = 832
            brackets.write_text(json.dumps({"cells": [legacy_cell]}))
            self.assertEqual(generate("refine"), list(range(656, 832, 16)))

            write_rows(out / "maxfreq-coarse.csv", coarse.values())
            cell = merge()
            self.assertEqual(cell["observed_fail_mhz"], 768)
            self.assertEqual(cell["missing_lower_mhz"], [656, 672, 688, 720, 736, 752])
            self.assertEqual(generate("firstfail"), [])

            # The archived 720, 736 and 752 MHz passes cover the narrower
            # bracket. An interrupted 768 MHz retry adds no measurement.
            point = {k: coarse[768][k] for k in
                     ("mos_corner", "temp_c", "vdd_v", "p_word", "n_nominal")}
            interrupted = dict(point, phase="refine", unit="n127_mos_tt_27v0c_3v3_f0768_r",
                               fin_mhz=768, verdict="engine-error", unit_status="timeout")
            rows = [*refine.values(), interrupted]
            write_rows(out / "maxfreq-refine.csv", rows)
            cell = merge()
            self.assertEqual(cell["last_exact_mhz"], 752)
            self.assertEqual(cell["observed_fail_mhz"], 768)
            self.assertEqual(cell["missing_lower_mhz"], [656, 672, 688])
            self.assertEqual(generate("firstfail"), [])
            with (out / "max-freq-by-corner.csv").open() as f:
                bound, = csv.DictReader(f)
            self.assertEqual(bound["first_fail_fin_mhz"], "768")

            self.assertEqual(generate("refine"), [656, 672, 688])
            # Model the three outstanding lower points returning exact.
            rows.extend(dict(point, phase="refine", unit=f"n127_mos_tt_27v0c_3v3_f{f:04d}_r",
                             fin_mhz=f, verdict="exact", unit_status="pass") for f in (656, 672, 688))
            write_rows(out / "maxfreq-refine.csv", rows)
            self.assertEqual(merge()["first_fail_mhz"], 768)
            self.assertEqual(generate("firstfail"), [768])

    def test_conflicting_measurements_at_the_same_frequency_are_reported(self):
        row = nominal_127_rows("coarse")[768]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            write_rows(out / "maxfreq-coarse.csv", [row])
            write_rows(out / "maxfreq-refine.csv", [dict(row, verdict="exact")])
            result = run(COLLECTOR, "--merge", out, "--outdircorners", out)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("768", result.stderr)
            self.assertIn("inconsistent bounds", result.stderr)

    def test_recovery_above_failure_keeps_the_first_bracket(self):
        coarse = nominal_127_rows("coarse")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            recovered = dict(coarse[832], verdict="exact", counts="127 127 127 127 127")
            write_rows(out / "maxfreq-coarse.csv", [coarse[640], coarse[704], coarse[768], recovered])
            merge = (COLLECTOR, "--merge", out, "--outdircorners", out)
            result = run(*merge)
            self.assertEqual(result.returncode, 0, result.stderr)
            bracket = out / "brackets.json"
            cell, = json.loads(bracket.read_text())["cells"]
            self.assertEqual((cell["last_exact_mhz"], cell["first_fail_mhz"]), (704, 768))
            self.assertEqual(cell["recovered_exact_mhz"], [832])

            # A refinement failure can itself be followed by an exact point.
            # In a CSV-only replay the required prefix still starts at 704 MHz.
            rows = nominal_127_rows("refine")
            write_rows(out / "maxfreq-refine.csv",
                       [dict(rows[736], verdict="miscount", counts="126 126 126 126 126"), rows[752]])
            result = run(*merge)
            self.assertEqual(result.returncode, 0, result.stderr)
            cell, = json.loads(bracket.read_text())["cells"]
            self.assertEqual(cell["recovered_exact_mhz"], [752, 832])
            self.assertEqual(cell["missing_lower_mhz"], [720])
            self.assertEqual(firstfail_points(bracket), {})
            write_rows(out / "maxfreq-refine.csv",
                       [rows[720], dict(rows[736], verdict="miscount"), rows[752]])
            result = run(*merge)
            self.assertEqual(result.returncode, 0, result.stderr)
            cell, = json.loads(bracket.read_text())["cells"]
            self.assertEqual((cell["last_exact_mhz"], cell["first_fail_mhz"]), (720, 736))
            self.assertEqual(firstfail_points(bracket), {("mos_tt", 27, 3.3, 127): 736})

    def test_floor_failure_can_recover(self):
        row = nominal_127_rows("coarse")[640]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            write_rows(out / "maxfreq-coarse.csv",
                       [dict(row, verdict="miscount"), dict(row, fin_mhz=704)])
            result = run(COLLECTOR, "--merge", out, "--outdircorners", out)
            self.assertEqual(result.returncode, 0, result.stderr)
            cell, = json.loads((out / "brackets.json").read_text())["cells"]
            self.assertIsNone(cell["last_exact_mhz"])
            self.assertEqual(cell["first_fail_mhz"], 640)
            self.assertEqual(cell["recovered_exact_mhz"], [704])
            self.assertNotIn("no measured exact point", (out / "max-freq-by-corner.csv").read_text())

    def test_refinement_covers_each_transition_including_recovery(self):
        self.assertEqual(comparison_refinements({640, 768}, {704, 832}, set()),
                         [656, 672, 688, 720, 736, 752, 784, 800, 816])
        # 704 MHz is missing. The 768-832 MHz transition is still measurable.
        self.assertEqual(comparison_refinements({640, 832}, {768}, {704}), [784, 800, 816])

    def test_comparison_stage_diagnostic_waits_for_resolution(self):
        cell = {"mos": "mos_tt", "temp": 27, "vdd": 3.3, "n_nominal": 127}
        with tempfile.TemporaryDirectory() as tmp:
            brackets = Path(tmp) / "brackets.json"
            for fail, width, expected in ((704, 64, []), (704, 16, [704]),
                                          (640, None, [640]), (None, None, [])):
                with self.subTest(fail=fail, width=width):
                    bracket = dict(cell, first_fail_mhz=fail, resolution_mhz=width)
                    brackets.write_text(json.dumps({"cells": [bracket]}))
                    self.assertEqual(list(firstfail_points(brackets).values()), expected)

    def test_bare_merge_uses_the_bench_directories(self):
        """`--merge` alone writes beside the collector: brackets.json into
        testbench/maxfreq/, the tables into ../corners/ (RECORD-001's layout)."""
        archive_corners, archive_gen = SWEEPS["RECORD-001"]
        with tempfile.TemporaryDirectory() as tmp:
            testbench, corners = Path(tmp) / "bench/testbench", Path(tmp) / "bench/corners"
            (testbench / "maxfreq").mkdir(parents=True)
            corners.mkdir()
            collector = shutil.copy(COLLECTOR, testbench)
            shutil.copy(HERE / "maxfreq_grid.py", testbench)
            for phase in ("coarse", "refine"):
                shutil.copy(archive_corners / f"maxfreq-{phase}.csv", corners)
            result = run(collector, "--merge")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assert_matches_archive(corners, testbench / "maxfreq",
                                        archive_corners, archive_gen)


class ComparisonEvidence(unittest.TestCase):
    """Use historical stdout with synthetic worker digests only in temporary fixtures."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.out = Path(tmp.name)
        self.inputs = HERE / "frontends/committed"
        self.reference = HERE / "maxfreq/staged_pdk.sha256.csv"
        archive = BENCH.parent / "sg13cmos5l-klt-pex-signoff/compare640-r10"
        source = archive / "schematic"
        self.run_dir = self.out / "run"
        shutil.copytree(source / "run-coarse", self.run_dir)
        self.report = json.loads((source / "coarse.report.json").read_text())
        self.units = self.report["units"]
        for unit in self.units:
            log = self.run_dir / unit["stdout"]
            log.parent.mkdir()
            shutil.copyfile(archive / "results/schematic" / f"stdout-{unit['id']}.txt", log)
        self.includes = ComparisonInputs(self.inputs, self.reference).includes
        self.args = ("--manifestdir", self.inputs, "--comparison-pdk", self.reference,
                     "--outdircorners", self.out)

    def collect(self):
        path = self.out / "report.json"
        path.write_text(json.dumps(self.report))
        return run(COLLECTOR, self.run_dir, path, "--phase", "coarse", *self.args)

    def test_worker_closure_then_offline_merge(self):
        # The real report has no worker digests. The staged manifest alone cannot admit it.
        result = self.collect()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no worker include hashes", result.stderr)
        self.assertFalse((self.out / "maxfreq-coarse.csv").exists())
        for unit in self.units:
            unit["include_sha256"] = self.includes.copy()
        last = self.units[-1]
        record = {"key": {"includes": self.includes.copy(), "deck_sha256": last["deck_sha256"]},
                  "result": last.copy()}
        proof = self.run_dir / last["id"] / "unit.json"
        last["include_sha256"] = None
        for mutation in ("wrong job", "missing OSDI", "different DUT", "stale completion"):
            with self.subTest(mutation=mutation):
                damaged = json.loads(json.dumps(record))
                reported_job = self.report["environment"]["remote"]["shards"][0]
                original_job = reported_job["job_id"]
                if mutation == "wrong job":
                    reported_job["job_id"] = "different-job"
                elif mutation == "missing OSDI":
                    del damaged["key"]["includes"]["osdi/psp103.osdi"]
                elif mutation == "different DUT":
                    damaged["key"]["includes"]["divider_chain.spice"] = "0" * 64
                else:
                    damaged["result"]["duration_s"] += 1
                proof.write_text(json.dumps(damaged))
                self.assertNotEqual(self.collect().returncode, 0)
                self.assertFalse((self.out / "maxfreq-coarse.csv").exists())
                self.assertFalse(list(self.out.glob("edges_*.json")))
                reported_job["job_id"] = original_job
        proof.write_text(json.dumps(record))
        result = self.collect()
        self.assertEqual(result.returncode, 0, result.stderr)
        edge = self.out / f"edges_{last['id']}.json"
        art = json.loads(edge.read_text())
        self.assertEqual(art["worker_inputs"]["source"], "unit.json")
        self.assertEqual(art["worker_inputs"]["job_id"], "klt-sim-e5bdeeae4264")
        merge = (COLLECTOR, "--merge", self.out, *self.args)
        result = run(*merge)
        self.assertEqual(result.returncode, 0, result.stderr)
        cells = json.loads((self.out / "brackets.json").read_text())["cells"]
        self.assertEqual(len(cells), 18)
        self.assertEqual(sum(len(c["missing_coarse_mhz"]) for c in cells), 288 - 4)
        for c in cells:
            self.assertIsNone(c["first_fail_mhz"])
            self.assertIsNone(c["resolution_mhz"])
        damaged = dict(art, n_fb_edges_found=art["n_fb_edges_found"] - 1)
        edge.write_text(json.dumps(damaged))
        self.assertIn("edge totals disagree", run(*merge).stderr)
        del art["worker_inputs"]["include_sha256"]["osdi/mosvar.osdi"]
        edge.write_text(json.dumps(art))
        result = run(*merge)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("worker hashes", result.stderr)

    def test_log_differing_from_the_worker_digest_is_rejected(self):
        for unit in self.units:
            unit["include_sha256"] = self.includes
        unit, other = self.units[0], self.units[-1]
        log = self.run_dir / unit["stdout"]
        original = log.read_bytes()
        digest = hashlib.sha256(original).hexdigest()
        record = {"result": {"stdout_sha256": digest}}
        proof = self.run_dir / unit["id"] / "unit.json"
        log.write_bytes((self.run_dir / other["stdout"]).read_bytes())
        for source in ("report", "unit.json"):
            with self.subTest(source=source):
                if source == "report":
                    unit["stdout_sha256"] = digest
                else:
                    del unit["stdout_sha256"]
                    proof.write_text(json.dumps(record))
                result = self.collect()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"stdout digest in the {source}", result.stderr)
                self.assertFalse((self.out / "maxfreq-coarse.csv").exists())
                self.assertFalse(list(self.out.glob("edges_*.json")))
        log.write_bytes(original)
        result = self.collect()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_resumed_units_keep_their_originating_job(self):
        for unit in self.units:
            unit["include_sha256"] = self.includes
        cached = self.units[0]
        cached["resumed"] = True
        result = self.collect()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no original job identity", result.stderr)
        self.assertFalse((self.out / "maxfreq-coarse.csv").exists())
        self.assertFalse(list(self.out.glob("edges_*.json")))

        # Collect the originating job, then a retry that reuses one of its units.
        del cached["resumed"]
        result = self.collect()
        self.assertEqual(result.returncode, 0, result.stderr)
        edge = self.out / f"edges_{cached['id']}.json"
        table = self.out / "maxfreq-coarse.csv"
        before = edge.read_bytes(), table.read_bytes()
        remote = self.report["environment"]["remote"]
        retry = "klt-sim-retry"
        for shard in remote["shards"]:
            shard["job_id"] = retry
        receipt_path = self.run_dir / "batch-shards.json"
        receipt = json.loads(receipt_path.read_text())
        for shard in receipt["shards"]:
            shard["job_id"] = retry
        receipt_path.write_text(json.dumps(receipt))
        cached["resumed"] = True
        for unit in self.units[1:]:
            unit["resumed"] = False
        result = self.collect()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((edge.read_bytes(), table.read_bytes()), before)
        cached["duration_s"] += 1
        result = self.collect()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("differs from the originally collected", result.stderr)

    def test_retry_map_covers_only_the_dispatched_units(self):
        for unit in self.units:
            unit["include_sha256"] = self.includes
        self.assertEqual(self.collect().returncode, 0)
        edges = [self.out / f"edges_{u['id']}.json" for u in self.units]
        table = self.out / "maxfreq-coarse.csv"
        cached, fresh = self.units[:2], self.units[2:]
        before = [p.read_bytes() for p in edges[:2]]
        # Two units are cached; each of the other two is new, in its own shard.
        for path in edges[2:]:
            path.unlink()
        rows = table.read_text().splitlines(keepends=True)
        table.write_text("".join(r for r in rows if not any(f",{u['id']}," in r for u in fresh)))
        for unit in cached:
            unit["resumed"] = True
        for unit in fresh:
            unit["resumed"] = False
        shards = [{"index": i, "job_id": f"retry-{i}", "unit_ids": [u["id"]]}
                  for i, u in enumerate(fresh)]
        self.report["environment"]["remote"].update(shards=shards, shard_count=2)
        receipt_path = self.run_dir / "batch-shards.json"
        receipt = json.loads(receipt_path.read_text())
        receipt["shards"] = [{"index": s["index"], "job_id": s["job_id"]} for s in shards]
        receipt["deck_slices"] = [s["unit_ids"] for s in shards]
        receipt_path.write_text(json.dumps(receipt))
        result = self.collect()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([p.read_bytes() for p in edges[:2]], before)
        self.assertEqual([json.loads(p.read_text())["worker_inputs"]["job_id"] for p in edges[2:]],
                         ["retry-0", "retry-1"])
        # A fully cached retry launches nothing and so has no launch identity.
        for unit in fresh:
            unit["resumed"] = True
        del self.report["environment"]["remote"]
        receipt_path.unlink()
        collected = [p.read_bytes() for p in (*edges, table)]
        result = self.collect()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([p.read_bytes() for p in (*edges, table)], collected)

    def test_waveform_differing_from_the_worker_digest_is_rejected(self):
        for unit in self.units:
            unit["include_sha256"] = self.includes
        unit = self.units[0]
        waves = self.run_dir / unit["id"] / "waves.txt"
        waves.write_text("another corner's trace\n")
        digests = {"waves.txt": hashlib.sha256(b"this unit's trace\n").hexdigest()}
        proof = self.run_dir / unit["id"] / "unit.json"
        for source in ("report", "unit.json"):
            for status in ("pass", "timeout"):
                with self.subTest(source=source, status=status):
                    unit["status"] = status
                    if source == "report":
                        unit["output_sha256"] = digests
                    else:
                        unit.pop("output_sha256", None)
                        proof.write_text(json.dumps({"output_sha256": digests, "result": {}}))
                    result = self.collect()
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(f"waves.txt digest in the {source}", result.stderr)
                    self.assertFalse((self.out / "maxfreq-coarse.csv").exists())
                    self.assertFalse(list(self.out.glob("edges_*.json")))

    def test_four_correct_periods_leave_the_coarse_point_incomplete(self):
        for unit in self.units:
            unit["include_sha256"] = self.includes
        unit = self.units[0]
        log = self.run_dir / unit["stdout"]
        # Retain four complete FB periods inside the actual scoring window.
        lines = log.read_text().splitlines(keepends=True)
        log.write_text("".join(line for line in lines if not line.startswith(("tfb_8 ", "tfb_9 "))))
        result = self.collect()
        self.assertEqual(result.returncode, 0, result.stderr)
        art = json.loads((self.out / f"edges_{unit['id']}.json").read_text())
        self.assertEqual((art["verdict"], art["counts"]), ("insufficient-periods", [64] * 4))
        result = run(COLLECTOR, "--merge", self.out, *self.args)
        self.assertEqual(result.returncode, 0, result.stderr)
        cells = json.loads((self.out / "brackets.json").read_text())["cells"]
        self.assertEqual(sum(len(c["missing_coarse_mhz"]) for c in cells), 288 - 3)

    def test_historical_replay(self):
        result = run(HERE / "replay_comparison_history.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        table = BENCH / "corners/frontends/comparison-history.csv"
        self.assertEqual(result.stdout.encode(), table.read_bytes())
        rows = list(csv.DictReader(result.stdout.splitlines()))
        self.assertEqual({r["worker_closure"] for r in rows}, {"provisional"})
        self.assertEqual({r["scored_periods"] for r in rows if r["verdict"] == "exact"}, {"5"})
        self.assertEqual(len([r for r in rows if r["phase"] == "detail"]), 180)
        coarse = [r for r in rows if r["phase"] == "coarse"]
        self.assertEqual(len(coarse), 8)
        self.assertEqual(len({r["unit"] for r in coarse}), 4)
        self.assertEqual(len({r["job_id"] for r in rows}), 9)
        self.assertEqual(Counter(r["design"] for r in rows if r["verdict"] == "miscount"),
                         {"dynamic_tg": 8, "tspc": 8, "dynamic_tg_xd2": 2, "tspc_xd2": 3,
                          "committed": 18})


class PartialComparisonArchive(unittest.TestCase):
    def test_record_010_replay_defers_unissued_refinements(self):
        result = run(HERE / "replay_record_010.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        table = BENCH / "corners/frontends/record-010-cells.csv"
        self.assertEqual(result.stdout.encode(), table.read_bytes())
        rows = list(csv.DictReader(result.stdout.splitlines()))
        # This cell has all 16 coarse measurements. Its three interior
        # refinement points have never been issued.
        cell, = [r for r in rows if (r["design"], r["mos_corner"], r["n_nominal"])
                 == ("tspc", "mos_fs", "127")]
        self.assertEqual((cell["missing_coarse"], cell["pending_refine"]), ("0", "3"))
        self.assertEqual((cell["first_fail_mhz"], cell["observed_fail_mhz"],
                          cell["resolution_mhz"]), ("", "1408.0", ""))
        self.assertEqual(sum(bool(r["first_fail_mhz"]) for r in rows), 17)

    def test_record_010_replay_checks_worker_reports_and_launch_assignments(self):
        uid = "n64_mos_tt_27c_3v3_f0640"
        for design, mutation in (("dynamic_tg", "report hash"), ("dynamic_tg", "edge job"),
                                 ("committed", "edge job")):
            with self.subTest(design=design, mutation=mutation), tempfile.TemporaryDirectory() as tmp:
                frontends = Path(tmp) / "frontends"
                archive = frontends / design / "record-010"
                shutil.copytree(HERE / "frontends" / design / "record-010", archive)
                if mutation == "report hash":
                    path = archive / "coarse.report.json"
                    data = json.loads(path.read_bytes())
                    unit = next(u for u in data["units"] if u["id"] == uid)
                    unit["include_sha256"]["divider_chain.spice"] = "0" * 64
                else:
                    path = archive / "corners" / f"edges_{uid}.json"
                    data = json.loads(path.read_bytes())
                    data["worker_inputs"]["job_id"] = "unrelated-job"
                path.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError, uid):
                    list(replay_record_010(design, Path(tmp) / "scratch", frontends=frontends))

    def test_record_010_refinement_must_belong_to_the_receipted_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            frontends = Path(tmp) / "frontends"
            archive = frontends / "tspc/record-010"
            shutil.copytree(HERE / "frontends/tspc/record-010", archive)
            path = archive / "refine.batch-receipt.json"
            receipt = json.loads(path.read_bytes())
            uid = "n127_mos_tt_27c_2v97_f1232_r"
            del receipt["deck_inputs"][uid]
            path.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError, uid):
                list(replay_record_010("tspc", Path(tmp) / "scratch", frontends=frontends))

    def test_record_010_client_versions_match_archived_reports(self):
        record = BENCH / "records/RECORD-010-comparison-partial-brackets.md"
        provenance = record.read_text().split("## Provenance", 1)[1]
        documented = []
        for line in provenance.splitlines():
            if line.startswith("| `"):
                version, reports = line.strip("|").split("|")
                documented.extend((report.strip(" `"), version.strip(" `"))
                                  for report in reports.split(","))

        archived = []
        paths = list((HERE / "frontends").glob("*/record-010/*.report.json"))
        self.assertEqual(len(paths), 7)
        for path in paths:
            report = f"{path.parent.parent.name}/{path.name.removesuffix('.report.json')}"
            remote = json.loads(path.read_bytes())["environment"]["remote"]
            if "shards" in remote:
                clients = {shard["remote"]["client_klt_version"] for shard in remote["shards"]}
            else:
                clients = {remote["client_klt_version"]}
            archived.extend((report, client) for client in clients)
        self.assertCountEqual(documented, archived)


class AllCodeArchive(unittest.TestCase):
    def test_offline_replay_matches_the_committed_table(self):
        archived = HERE / "frontends/tspc_mstg_xd2/corners-record-007/maxfreq-alln.csv"
        result = run(HERE / "replay_record_007.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.encode(), archived.read_bytes())

    def test_completed_table_contains_each_requested_unit_with_its_source_evidence(self):
        dut = HERE / "frontends/tspc_mstg_xd2"
        expected = {}
        for directory in ("corners", "corners-hot"):
            with (dut / directory / "maxfreq-alln.csv").open() as f:
                for row in csv.DictReader(f):
                    if row["verdict"] != "engine-error":
                        expected.setdefault(row["unit"], row)
        self.assertEqual(len(expected), 320)  # RECORD-006 at its cutoff

        completed = dut / "corners-record-007"
        with (completed / "maxfreq-alln.csv").open() as f:
            rows = list(csv.DictReader(f))
        by_unit = {r["unit"]: r for r in rows}
        request = json.loads((dut / "alln.request.json").read_text())
        self.assertEqual(len(rows), 576)
        self.assertEqual(set(by_unit), {d["id"] for d in request["decks"]})
        for uid, original in expected.items():
            self.assertEqual(by_unit[uid], original, uid)

        new_edges = list(completed.glob("edges_*_alln.json"))
        self.assertEqual({p.stem.removeprefix("edges_") for p in new_edges},
                         by_unit.keys() - expected.keys())
        for path in new_edges:
            art = json.loads(path.read_text())
            row = by_unit[art["unit"]]
            self.assertEqual(row["deck_sha256"], art["deck_sha256"])
            self.assertEqual(row["counts"], " ".join(map(str, art["counts"])))
        for row in rows:
            self.assertEqual((row["verdict"], row["counts"].split()),
                             ("exact", [row["n_nominal"]] * 5), row["unit"])


class UnitCollectionNeedsManifest(unittest.TestCase):
    def test_receipt_only_retry_preserves_coarse_and_all_code_measurements(self):
        dut = HERE / "frontends/tspc_mstg_xd2"
        for phase, shard, archive in (("coarse", "coarse_ff27c", dut / "corners"),
                                      ("alln", "alln_rest_ff", dut / "corners-record-007")):
            with self.subTest(phase=phase), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                report = dut / f"{shard}.report.json"
                uid = json.loads(report.read_text())["units"][0]["id"]
                csv_name = f"maxfreq-{phase}.csv"
                edge_name = f"edges_{uid}.json"
                for name in (csv_name, edge_name):
                    shutil.copy(archive / name, out)
                result = run(COLLECTOR, dut / f"run-{shard}", report, "--phase", phase,
                             "--manifestdir", dut, "--outdircorners", out)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(f"{uid}/stdout.bin", result.stderr)
                self.assertEqual({p.name for p in out.iterdir()}, {csv_name, edge_name})
                for name in (csv_name, edge_name):
                    self.assertEqual((out / name).read_bytes(), (archive / name).read_bytes())
                if phase == "coarse":
                    result = run(COLLECTOR, "--merge", out, "--outdircorners", out)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual((out / "brackets.json").read_bytes(),
                                     (dut / "brackets.json").read_bytes())
                    self.assertEqual(firstfail_points(out / "brackets.json"), {})

    def test_incomplete_log_and_measured_stopped_feedback(self):
        # These four extracted runs have a measured CKIN and no FB rises.
        archive = BENCH.parent / "sg13cmos5l-klt-pex-signoff/compare640"
        stage = archive / "extracted"
        report = stage / "coarse.report.json"
        saved = archive / "results/extracted"
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            units = json.loads(report.read_text())["units"]
            for unit in units:
                log = out / unit["stdout"]
                log.parent.mkdir()
                shutil.copy(saved / f"stdout-{unit['id']}.txt", log)
            # Damage only the final unit. No earlier unit should be published
            # separately from the phase table.
            last_log = out / units[-1]["stdout"]
            full_log = last_log.read_text()
            clocks = [line for line in full_log.splitlines(keepends=True) if line.startswith("tck_")]
            collect = (out, report, "--phase", "coarse", "--manifestdir", stage, "--outdircorners", out)
            merge = ("--merge", out, "--outdircorners", out)
            for text, error in (("", "CKIN"), ("".join(clocks[:2]), "CKIN"),
                                (full_log.replace(clocks[10], ""), "CKIN"), ("".join(clocks), "FB")):
                with self.subTest(error=error, log_bytes=len(text)):
                    last_log.write_text(text)
                    result = run(COLLECTOR, *collect)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(str(last_log), result.stderr)
                    self.assertIn(error, result.stderr)
                    self.assertFalse((out / "maxfreq-coarse.csv").exists())
                    self.assertEqual(list(out.glob("edges_*.json")), [])
                    result = run(COLLECTOR, *merge)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(firstfail_points(out / "brackets.json"), {})

            last_log.write_text(full_log)
            result = run(COLLECTOR, *collect)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((out / "maxfreq-coarse.csv").read_bytes(),
                             (saved / "maxfreq-coarse.csv").read_bytes())
            result = run(COLLECTOR, *merge)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(firstfail_points(out / "brackets.json"),
                             {("mos_tt", temp, 3.3, n): 640 for temp in (27, 125) for n in (64, 127)})

            # ngspice can put the explicit missing crossing in stderr.
            last_log.write_text("".join(clocks))
            last_log.with_name("stderr.bin").write_text(".meas tran tfb_1 when v(fb)=1.65 rise=1 failed!\n")
            result = run(COLLECTOR, *collect)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((out / "maxfreq-coarse.csv").read_bytes(),
                             (saved / "maxfreq-coarse.csv").read_bytes())

    def test_interrupted_retry_preserves_completed_phase_evidence(self):
        row = nominal_127_rows("coarse")[768]
        archive, manifestdir = SWEEPS["RECORD-001"]
        uid = row["unit"]
        for have_edges in (True, False):
            with self.subTest(have_edges=have_edges), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp)
                phase_csv = out / "maxfreq-coarse.csv"
                write_rows(phase_csv, [row])
                edges = out / f"edges_{uid}.json"
                if have_edges:
                    shutil.copy(archive / edges.name, edges)
                report = out / "retry.report.json"
                report.write_text(json.dumps({"mode": "decks", "units": [
                    {"id": uid, "status": "timeout"}]}))
                result = run(COLLECTOR, out, report, "--phase", "coarse",
                             "--manifestdir", manifestdir, "--outdircorners", out)
                self.assertEqual(result.returncode, 0, result.stderr)
                with phase_csv.open() as f:
                    self.assertEqual(list(csv.DictReader(f)), [row])
                if have_edges:
                    self.assertEqual(edges.read_bytes(), (archive / edges.name).read_bytes())
                else:
                    self.assertFalse(edges.exists())

    def test_missing_manifest_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            run_dir, corners = root / "run-coarse", root / "corners"
            run_dir.mkdir()
            corners.mkdir()
            result = run(COLLECTOR, str(run_dir),
                         str(HERE / "maxfreq-repair/coarse.report.json"),
                         "--phase", "coarse", "--manifestdir", str(root),
                         "--outdircorners", str(corners))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(str(root / "manifest.json"), result.stderr)
            self.assertEqual(list(corners.iterdir()), [])


class ExtractedDividerDeck(unittest.TestCase):
    def test_record_012_replays_measured_and_unmeasured_units(self):
        result = run(HERE / "replay_record_012.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (BENCH / "corners/pex-dr019/results.csv").read_text())
        rows = list(csv.DictReader(result.stdout.splitlines()))
        self.assertEqual(Counter(r["phase"] for r in rows), {"detail": 36, "alln": 576})
        self.assertEqual(Counter(r["local_verdict"] for r in rows),
                         {"unmeasured": 610, "exact": 1, "miscount": 1})

    def test_record_016_recounts_the_compact_divider_diagnostics(self):
        archive = BENCH / "corners/pex-dr024-compact"
        raw = BENCH.parent / "sg13cmos5l-klt-pex-signoff/reports/refresh735/compact-lmin/pll_divider_chain.pex.spice"
        result = run(HERE / "replay_record_012.py", "--local-dir", archive / "local", "--dut", raw)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (archive / "results.csv").read_text())
        rows = list(csv.DictReader(result.stdout.splitlines()))
        self.assertEqual(Counter(row["local_verdict"] for row in rows),
                         {"unmeasured": 606, "exact": 6})

    def test_record_017_replays_every_fleet_unit_as_exact(self):
        archive = BENCH / "corners/pex-dr024-compact-fleet"
        result = run(HERE / "replay_record_017.py")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (archive / "results.csv").read_text())
        rows = list(csv.DictReader(result.stdout.splitlines()))
        self.assertEqual(Counter(row["phase"] for row in rows), {"detail": 36, "alln": 576})
        for row in rows:
            self.assertEqual((row["verdict"], row["counts"]), ("exact", " ".join([row["n"]] * 5)))
        power = [float(row["vdd_div_power_w"]) for row in rows if row["phase"] == "detail"]
        self.assertAlmostEqual(sum(power) / 36, 6.0924768758e-3, places=12)

    def test_raw_extraction_reaches_the_staged_deck_and_internal_probes(self):
        raw = BENCH.parent / "sg13cmos5l-klt-pex-signoff/reports/refresh735/pll_divider_chain.pex.spice"
        uid = "n64_mos_tt_27c_3v3_f1562_detail"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = ("detail", "--pinned-pdk", make_synthetic_pdk(root), "--outdir", root / "request",
                    "--units", uid, "--pex", "--dut-snapshot")
            generate = HERE / "gen_maxfreq_requests.py"
            result = run(generate, *args, raw)
            self.assertEqual(result.returncode, 0, result.stderr)
            decks = root / "request" / "decks"
            self.assertEqual((decks / "divider_chain.spice").read_bytes(), raw.read_bytes())
            text = (decks / f"{uid}.sp").read_text()
            self.assertIn("Xdiv ck ck divout fb p0 p1 p2 p3 p4 p5 vdd 0 pll_divider_chain", text)
            self.assertIn("Vsubstrate vsubs 0 0", text)
            self.assertIn("v(xdiv.xd0_xdffq_m)", text)
            self.assertIn("v(xdiv.xfrt_m)", text)
            self.assertNotIn("xdiv.xd0.", text)
            wrong = root / "swapped.spice"
            wrong.write_text(raw.read_text().replace("DIVOUT FB P0", "FB DIVOUT P0"))
            result = run(generate, *args, wrong)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("pin order", result.stderr)


class SupplyCurrent(unittest.TestCase):
    """A `supply_current` unit carries the sign-corrected mean VDD_DIV current."""

    def setUp(self):
        spec = importlib.util.spec_from_file_location("collect_maxfreq", COLLECTOR)
        self.collector = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.collector)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.res = Path(tmp.name)
        self.uid = "n4_detail"
        (self.res / self.uid).mkdir()
        lines = [f"tck_{k}               =   {(k - 1) * 1e-9:.5e}" for k in range(1, 17)]
        lines += [f"tfb_{j}               =   {(j - 1) * 4e-9:.5e}" for j in range(1, 5)]
        self.stdout = "\n".join(lines) + "\n"
        self.meas = "i_vdd_avg           =  -2.62849e-03 from=  0.0 to=  1.2e-08\n"
        self.manifest = {"phase": "detail", "mos": "mos_tt", "temp": 27, "vdd": 3.3,
                         "p_word": "000000", "n_nominal": 4, "fin_mhz": 1562.0,
                         "tstep_ps": 20.0, "tstop_s": 1.2e-8, "t_settle_s": 0.0,
                         "t_score_end_s": 1.2e-8, "reltol": "0.001", "k_ck": 16, "k_fb": 4,
                         "supply_current": True}

    def collect(self, stdout, status="pass"):
        (self.res / self.uid / "stdout.bin").write_text(stdout)
        return self.collector.collect_unit(self.res, {"id": self.uid, "status": status},
                                           self.manifest)

    def test_four_exact_extracted_periods_are_incomplete(self):
        self.manifest.update(pex=True, k_ck=17, k_fb=5, tstop_s=16e-9, t_score_end_s=16e-9)
        (self.res / "manifest.json").write_text(json.dumps({self.uid: self.manifest}))
        (self.res / self.uid / "stdout.bin").write_text(
            self.stdout + "tck_17 = 1.6e-8\ntfb_5 = 1.6e-8\n" + self.meas)
        report = {"backend": "local", "units": [{"id": self.uid, "status": "pass"}]}
        self.collector.do_collect(self.res, report, "detail", self.res, self.res)
        art = json.loads((self.res / f"edges_{self.uid}.json").read_text())
        self.assertEqual(art["counts"], [4, 4, 4, 4])
        self.assertEqual(art["verdict"], "insufficient-periods")
        report["backend"] = "batch"
        with self.assertRaisesRegex(ValueError, "verify worker inputs"):
            self.collector.do_collect(self.res, report, "detail", self.res, self.res)

    def test_extracted_power_uses_the_measured_current_and_supply_voltage(self):
        self.manifest.update(pex=True, vdd=2.97)
        art = self.collect(self.stdout + self.meas)
        self.assertAlmostEqual(art["vdd_div_power_w"], 2.97 * 2.62849e-3)

    def test_passing_unit_reports_the_sign_corrected_current(self):
        art = self.collect(self.stdout + self.meas)
        self.assertAlmostEqual(art["vdd_div_draw_a"], 2.62849e-03)

    def test_passing_unit_without_the_measurement_is_refused(self):
        with self.assertRaises(ValueError):
            self.collect(self.stdout)

    def test_failed_unit_without_the_measurement_records_none(self):
        art = self.collect("", status="timeout")
        self.assertIsNone(art["vdd_div_draw_a"])

    def test_unit_without_the_flag_carries_no_current(self):
        manifest = dict(self.manifest)
        del manifest["supply_current"]
        (self.res / self.uid / "stdout.bin").write_text(self.stdout + self.meas)
        art = self.collector.collect_unit(self.res, {"id": self.uid, "status": "pass"}, manifest)
        self.assertNotIn("vdd_div_draw_a", art)


import pathlib  # noqa: E402

class Record011ReplayTest(unittest.TestCase):
    def test_replay_matches_archived_cell_table(self):
        here = pathlib.Path(__file__).resolve().parent
        out = subprocess.check_output([sys.executable, "-IB", str(here / "replay_record_011.py")],
                                      stderr=subprocess.DEVNULL)
        table = here.parent / "corners/frontends/record-011-cells.csv"
        self.assertEqual(out, table.read_bytes())

    def test_replay_rejects_contradictory_inputs(self):
        design, uid = "dynamic_tg_xd2", "n64_mos_tt_125c_3v3_f1472_firstfail"

        def edit_json(path, change):
            data = json.loads(path.read_bytes())
            change(data)
            path.write_text(json.dumps(data))

        def other_deck(archive):
            # The N=127 diagnostic's deck, in the worker report and artifact only.
            other = "04b4a7a1249a7279db077cd1d912e3ff4bc259f5f6ff873ebd3c0c7d45684060"
            edit_json(archive / "corners" / f"edges_{uid}.json",
                      lambda art: art.update(deck_sha256=other))
            for path in archive.glob("firstfail-*.report.json"):
                edit_json(path, lambda report: [u.update(deck_sha256=other)
                                                for u in report["units"] if u["id"] == uid])

        def exact_row(archive):
            path = archive / "corners/maxfreq-firstfail.csv"
            with path.open(newline="") as f:
                rows = list(csv.DictReader(f))
            row, = [r for r in rows if r["unit"] == uid]
            row.update(verdict="exact", counts="64 64 64 64 64", first_bad_period="NA")
            write_rows(path, rows)

        def stage(node, values):
            return lambda archive: edit_json(
                archive / "corners" / f"edges_{uid}.json",
                lambda art: art["stage_counts"].update({node: values}))

        def duplicate(archive):
            path = archive / "corners/maxfreq-coarse.csv"
            with path.open(newline="") as f:
                rows = list(csv.DictReader(f))
            unit = "n127_mos_tt_125c_3v3_f1152"
            row, = [r for r in rows if r["unit"] == unit]
            write_rows(path, [{**row, "verdict": "miscount"}, *rows])

        for name, mutate, message in (
                ("deck hash", other_deck, "row disagrees with archived edge evidence"),
                ("exact row", exact_row, "row disagrees with archived edge evidence"),
                ("CK stage", stage("ck", [66] * 5), "stage counts disagree"),
                ("FB stage", stage("fb", [2] * 5), "stage counts disagree"),
                ("short stage", stage("ck3", [8] * 4), "stage counts disagree"),
                ("duplicate row", duplicate, "duplicate unit")):
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                frontends = Path(tmp) / "frontends"
                for record in ("record-010", "record-011"):
                    shutil.copytree(HERE / "frontends" / design / record,
                                    frontends / design / record)
                mutate(frontends / design / "record-011")
                with self.assertRaisesRegex(ValueError, message):
                    list(replay_record_011(design, Path(tmp) / "scratch", frontends=frontends))

    @staticmethod
    def copy_archives(tmp, design):
        frontends = Path(tmp) / "frontends"
        for record in ("record-010", "record-011"):
            shutil.copytree(HERE / "frontends" / design / record, frontends / design / record)
        return frontends

    def test_each_replay_requires_its_own_archived_bounds(self):
        # Both entry points share the merge check. Only the named record is altered.
        design = "tspc_xd2"
        for record, replay in (("record-010", replay_record_010),
                               ("record-011", replay_record_011)):
            for name in ("max-freq-by-corner.csv", "maxfreq.csv", "brackets.json"):
                with self.subTest(record=record, name=name), tempfile.TemporaryDirectory() as tmp:
                    frontends = self.copy_archives(tmp, design)
                    with (frontends / design / record / "corners" / name).open("ab") as f:
                        f.write(b"\n")
                    with self.assertRaisesRegex(ValueError, f"replayed {name} differs"):
                        list(replay(design, Path(tmp) / "scratch", frontends=frontends))

    def test_replay_runs_record_010_checks_before_the_overlay(self):
        design, uid = "dynamic_tg", "n64_mos_tt_27c_3v3_f0640"

        def other_job(archive):
            # The merge accepts any job ID. Only RECORD-010's launch check rejects this.
            path = archive / "corners" / f"edges_{uid}.json"
            art = json.loads(path.read_bytes())
            art["worker_inputs"]["job_id"] = "unrelated-job"
            path.write_text(json.dumps(art))

        def stale_bounds(archive):
            # The overlay replay never reads RECORD-010's merged bounds itself.
            with (archive / "corners/brackets.json").open("ab") as f:
                f.write(b"\n")

        for name, mutate, message in (
                ("launch", other_job, f"{uid}: collected job ID disagrees"),
                ("bounds", stale_bounds, "replayed brackets.json differs")):
            with self.subTest(name), tempfile.TemporaryDirectory() as tmp:
                frontends = self.copy_archives(tmp, design)
                mutate(frontends / design / "record-010")
                with self.assertRaisesRegex(ValueError, message):
                    list(replay_record_011(design, Path(tmp) / "scratch", frontends=frontends))
                self.assertFalse((Path(tmp) / "scratch" / f"{design}-overlay").exists())


if __name__ == "__main__":
    unittest.main()
