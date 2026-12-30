"""Exercise period parsing in the shared Kvco sweep without a PDK."""

import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SWEEP = Path(__file__).with_name("vco-kvco-sweep.sh").resolve()


class KvcoSweepTest(unittest.TestCase):
    def test_nonfinite_period_stops_before_appending_row(self):
        for period in ("inf", "-inf", "nan", "1e999"):
            with self.subTest(period=period), TemporaryDirectory() as work:
                (Path(work) / "tb_vco_kvco.sp.tmpl").touch()
                result = subprocess.run(
                    ["bash", "-c", """
                    set -euo pipefail
                    HERE=$PWD WORK=$PWD OUT_CSV=results.csv
                    DUT=vco.spice PDK_ROOT=$PWD PDK=stub
                    BUNDLES=("typ mos_tt res_typ 27")
                    ngspice() {
                        if [[ $2 == *_0.3.sp ]]; then
                            echo "per1 = 2e-6"
                        else
                            echo "per1 = $invalid"
                        fi
                    }
                    invalid=$1
                    source "$2"
                    """, "bash", period, SWEEP],
                    cwd=work, capture_output=True, text=True,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("non-finite period", result.stderr)
                self.assertEqual(
                    (Path(work) / "results.csv").read_text(),
                    "typ,mos_tt,res_typ,27,00,0.3,2e-6,500000.0\n",
                )


if __name__ == "__main__":
    unittest.main()
