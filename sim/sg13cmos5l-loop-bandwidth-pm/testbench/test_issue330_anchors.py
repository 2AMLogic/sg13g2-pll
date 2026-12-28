"""Check RECORD-010's archived anchors and exercise its replay drivers offline."""
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

BENCH = Path(__file__).resolve().parents[1]
AB = BENCH / "reports/issue330/ab"


class AnchorSweeps(unittest.TestCase):
    def check_sweep(self, path, fc, pm):
        with self.subTest(sweep=path):
            result = subprocess.check_output(
                [sys.executable, "-I", str(AB / "pm.py"), path], cwd=AB, text=True
            )
            self.assertEqual(result.strip(), f"{path}: fc={fc} Hz PM={pm} deg")

    def test_archived_sweeps(self):
        # RECORD-009's table carries both the original RECORD-003/004 values
        # and the batch no-cp anchors for the replacement model inputs.
        with (BENCH / "corners/results_resized_issue203_ccp_bundles.csv").open() as f:
            rows = {row["tuple"]: row for row in csv.DictReader(f)}

        # Local and batch reductions agree on PM to the published precision.
        # The local crossover frequencies are reported separately in RECORD-010.
        local_fc = {
            "dr008_fast": "3.628450e+05",
            "dr008_slow": "4.519307e+05",
            "dr007_slow": "3.711725e+05",
        }
        for tag, fc in local_fc.items():
            row = rows[tag]
            self.check_sweep(f"pdk/{tag}_old/ac.dat", row["fc_hz_before"], row["pm_deg_before"])
            self.check_sweep(f"pdk/{tag}_cur/ac.dat", fc, row["pm_deg_anchor_nocp"])

        for variant in ("A_orig", "B_mosff", "C_mosff_dottemp"):
            self.check_sweep(f"ac_{variant}.dat", local_fc["dr008_fast"],
                             rows["dr008_fast"]["pm_deg_anchor_nocp"])


class ReplayDrivers(unittest.TestCase):
    drivers = {"run_ab.sh": 3, "run_pdk_ab.sh": 6}
    # This sweep crosses unity at 100 Hz with 50 degrees of margin.
    crossing = "10 10 10 -140\n1000 0.1 1000 -120\n2000 0 2000 -110\n"

    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.archive = self.root / "reference inputs"
        shutil.copytree(AB, self.archive)
        self.output = self.root / "replay outputs"
        self.output.mkdir()

        # Bash can read a simulated ngspice even on a noexec temporary mount.
        self.fixture = self.root / "ngspice.bash"
        self.fixture.write_text("""\
ngspice() {
    [[ $1 == -b && -s $2 ]] || return 90
    [[ -s .spiceinit && -s loop_filter_snap_resized.spice ]] || return 90
    if [[ -v ISSUE330_TRACE ]]; then
        local trace
        trace=$(awk '$1 == "wrdata" {print $2}' "$2")
        printf '%s' "$ISSUE330_TRACE" > "$trace"
    fi
    echo "simulated ngspice exit $ISSUE330_STATUS"
    return "$ISSUE330_STATUS"
}
""")

    def replay(self, driver, trace, status=0):
        env = {**os.environ, "BASH_ENV": str(self.fixture), "TMPDIR": str(self.output),
               "ISSUE330_STATUS": str(status)}
        if trace is None:
            env.pop("ISSUE330_TRACE", None)
        else:
            env["ISSUE330_TRACE"] = trace
        return subprocess.run(["bash", self.archive / driver], cwd=self.root,
                              env=env, text=True, capture_output=True)

    def test_each_variant_reports_its_own_fresh_crossing(self):
        for driver, count in self.drivers.items():
            with self.subTest(driver=driver):
                result = self.replay(driver, self.crossing)
                self.assertEqual(result.returncode, 0, result.stderr)
                lines = result.stdout.splitlines()
                self.assertEqual(len(lines), count)
                runs = set()
                for line in lines:
                    path, measurement = line.split(": fc=")
                    self.assertEqual(measurement, "1.000000e+02 Hz PM=50.000 deg")
                    trace = Path(path)
                    self.assertTrue(trace.is_file())
                    self.assertEqual(trace.parent.parent, self.output)
                    runs.add(trace.parent)
                self.assertEqual(len(runs), count)
        for trace in AB.rglob("*.dat"):
            self.assertEqual((self.archive / trace.relative_to(AB)).read_bytes(),
                             trace.read_bytes())

    def test_failed_or_missing_measurement_stops_replay(self):
        failures = (
            # A simulator failure is fatal even if it wrote a plausible trace.
            (self.crossing, 23, 23, "simulated ngspice exit 23"),
            (None, 0, 1, "No such file"),
            ("", 0, 1, "no descending unity-gain crossing"),
            ("10 3 10 -140\n1000 2 1000 -120\n", 0, 1, "no descending unity-gain crossing"),
            ("10 10 10 nan\n1000 0.1 1000 -120\n", 0, 1, "non-finite sample"),
        )
        for driver in self.drivers:
            for trace, simulator_status, expected_status, diagnostic in failures:
                with self.subTest(driver=driver, diagnostic=diagnostic, trace=trace):
                    result = self.replay(driver, trace, simulator_status)
                    self.assertEqual(result.returncode, expected_status, result.stderr)
                    self.assertEqual(result.stdout, "")
                    self.assertIn(diagnostic, result.stderr)


if __name__ == "__main__":
    unittest.main()
