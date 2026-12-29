"""Replay the recorded VCO period measurement with the caller's PDK."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


REPO = Path(__file__).resolve().parents[3]
TEMPLATE = REPO / "sim/sg13cmos5l-klt-pex-signoff/requests/vco.request.json"
GDS = REPO / "layout/sg13cmos5l-pll/reports/20261229-035409-668b02bd-vco/pll_vco.gds"


def main():
    if not os.environ.get("PDK_ROOT"):
        sys.exit("Set PDK_ROOT to the parent of ihp-sg13cmos5l/")
    root = Path(os.environ["PDK_ROOT"]).resolve()
    request = json.loads(TEMPLATE.read_text())
    models = request["models"]
    models["pdk_root"] = str(root)
    # klt resolves the body relative to the request file, and OSDI paths
    # independently of models.pdk_root. Keep the recorded preload order.
    request["netlist"] = str((TEMPLATE.parent / request["netlist"]).resolve())
    osdi = root / models["pdk"] / "libs.tech/ngspice/osdi"
    options = request["options"]
    options["osdi_preload"] = [
        str(osdi / Path(path).name) for path in options["osdi_preload"]
    ]

    # Keep extraction and simulator output out of the committed layout record.
    with tempfile.TemporaryDirectory() as scratch:
        replay = Path(scratch) / TEMPLATE.name
        replay.write_text(json.dumps(request))
        work = Path(os.environ.get("PEX_WORK", scratch)).resolve()
        work.mkdir(parents=True, exist_ok=True)
        return subprocess.call([
            os.environ.get("KLT", REPO / "layout/.venv/bin/klt"), "pex", GDS, replay,
            "--deck", "sg13cmos5l", "--top", "pll_vco",
            "--pdk", models["pdk"], "--pdk-root", root,
            "--pins", "B0,B1,CLK,GND_VCO,VCTRL,VDD_VCO",
            "--outdir", work, "-o", work / "pll_vco.pex.spice",
            "--backend", "local", "--format", "json",
        ])


if __name__ == "__main__":
    sys.exit(main())
