"""Check the top-up selection and merge without a fleet or a PDK installation."""
import gzip
import itertools
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import reduce
import topup


class TopupTests(unittest.TestCase):
    def test_cells_cover_exactly_the_missing_units(self):
        grid = list(itertools.product(("tt", "ss"), (-40, 27), (2.97, 3.3), (0.3, 2.7),
                                      ("00", "01", "10", "11")))
        missing = [u for i, u in enumerate(grid) if i < 11 or i % 7 == 0]
        rows = [dict(zip(("process", "temp_c", "vdd", "vctrl", "band"), u)) for u in missing]
        covered = [(p, t, vdd, vctrl, f"{b1}{b0}")
                   for processes, temps, params in topup.cells(rows)
                   for p in processes for t in temps for vdd, vctrl, b0, b1 in params]
        self.assertEqual(sorted(covered), sorted(missing))

    def test_a_topup_fills_only_incomplete_units(self):
        def unit(vctrl, late, finished=True):
            values = {"per4_s": late, "late4_s": late, "vhi_v": 3.3, "vlo_v": 0.0}
            return {"process": "tt", "temperature_c": 27, "status": "pass",
                    "engine_exit_code": 0 if finished else None,
                    "params": {"vsup": 3.3, "vc": vctrl, "b0on": 0, "b1on": 0},
                    "measurements": [{"name": k, "value": v} for k, v in values.items()]}

        lost = {**unit(0.9, None, finished=False), "measurements": []}
        request = {"corners": {"process": [{"name": "tt"}], "temperature_c": [27],
                               "params": {"vsup": [3.3] * 3, "vc": [0.3, 0.9, 1.5],
                                          "b0on": [0] * 3, "b1on": [0] * 3}}}
        with tempfile.TemporaryDirectory() as scratch:
            reports = Path(scratch)
            for arm, kind in itertools.product(reduce.ARMS, ("main", "fill")):
                (reports / f"{kind}_{arm}.request.json").write_text(json.dumps(request))
            for name, units in {
                # 0.3 oscillated nowhere (a measured failure); 0.9 was lost.
                "main_sch": [unit(0.3, None), lost],
                "topup00_main_sch": [unit(0.3, 4e-9), unit(0.9, 4e-9)],
            }.items():
                (reports / f"{name}.sim.json.gz").write_bytes(
                    gzip.compress(json.dumps({"corners": units}).encode()))
            with mock.patch.object(reduce, "REPORTS", reports):
                rows = [r for r in reduce.load() if r["arm"] == "sch" and r["kind"] == "main"]
        self.assertEqual([(r["verdict"], r["report"]) for r in rows],
                         [("no-oscillation", "main_sch"), ("ok", "topup00_main_sch"),
                          ("incomplete", None)])


if __name__ == "__main__":
    unittest.main()
