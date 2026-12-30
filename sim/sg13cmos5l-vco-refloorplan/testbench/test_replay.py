"""Exercise the replay entry points without a fleet or a PDK installation."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


HERE = Path(__file__).resolve().parent


class ReplayTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name)
        self.client = self.root / "klt"
        self.client.write_text("""#!/bin/sh
set -eu
printf '%s\n' "$@" > "$CALL"
if [ "$1" = pex ]; then
    cat "$3"
else
    printf '%s\\n' "$PDK_ROOT" > "$CLIENT_PDK_ROOT"
    if [ "$STATUS" != 2 ]; then
        echo '{"requests": 5}'
    fi
fi
exit "$STATUS"
""")
        self.client.chmod(0o755)
        self.pdk = self.root / "pdk"
        self.model_dir = self.pdk / "ihp-sg13cmos5l/libs.tech/ngspice"
        (self.model_dir / "models").mkdir(parents=True)
        (self.model_dir / "osdi").mkdir()
        for library in ("cornerMOShv.lib", "cornerRES.lib", "cornerCAP.lib"):
            (self.model_dir / "models" / library).write_text(library)
        for binary in ("psp103", "psp103_nqs", "mosvar", "r3_cmc", "cap_cmomi"):
            (self.model_dir / "osdi" / f"{binary}.osdi").touch()
        self.env = dict(os.environ, KLT=str(self.client), PDK_ROOT="pdk",
                        CALL=str(self.root / "call"), PEX_WORK="scratch",
                        CLIENT_PDK_ROOT=str(self.root / "client-pdk-root"))

    def test_grid_workdirs_and_client_status(self):
        cases = [("relative", 0), (self.root / "absolute", 4), ("error", 2)]
        for workdir, status in cases:
            with self.subTest(workdir=workdir, status=status):
                result = subprocess.run(
                    [HERE / "run.sh", workdir], cwd=self.root,
                    env=dict(self.env, STATUS=str(status)), capture_output=True,
                )
                self.assertEqual(result.returncode, status, result.stderr)
                work = self.root / workdir
                client_pdk = (self.root / "client-pdk-root").read_text().strip()
                self.assertEqual(client_pdk, str(self.pdk))
                args = (self.root / "call").read_text().splitlines()
                self.assertEqual(args[:2], ["sim", "--batch-set"])
                self.assertEqual(args[7:], [
                    "-o", "out", "--max-in-flight", "5", "--capacity-retries", "6",
                    "--format", "json",
                ])
                for name in args[2:7]:
                    request = json.loads((work / name).read_text())
                    self.assertEqual(request["batch"]["capacity_wait_s"], 600)
                    self.assertTrue((work / request["netlist"]).is_file())
                    models = request["models"]
                    # The batch runner reads its own PDK install; no host path.
                    self.assertNotIn("pdk_root", models)
                    libraries = {models["lib"]}
                    for bundle in request["corners"]["process"]:
                        libraries.update(
                            section["lib"] for section in bundle["sections"]
                            if isinstance(section, dict)
                        )
                    self.assertEqual({Path(path).name for path in libraries},
                                     {"cornerMOShv.lib", "cornerRES.lib", "cornerCAP.lib"})
                    for path in libraries:
                        library = Path(client_pdk) / models["pdk"] / path
                        self.assertEqual(library.read_text(), library.name)
                    for path in request["options"]["osdi_preload"]:
                        self.assertEqual(Path(path).parent, self.model_dir / "osdi")
                        self.assertTrue(Path(path).is_file())
                report = work / "batch-set.json"
                if status == 2:
                    self.assertFalse(report.exists())
                else:
                    self.assertEqual(json.loads(report.read_text()), {"requests": 5})

    def test_nominal_rebases_only_installation_paths(self):
        result = subprocess.run(
            [sys.executable, HERE / "run_nominal.py"], cwd=self.root,
            env=dict(self.env, STATUS="0"), capture_output=True, check=True,
        )
        args = (self.root / "call").read_text().splitlines()
        self.assertEqual(args[0], "pex")
        self.assertTrue(Path(args[1]).is_file())
        root = self.root / "pdk"
        self.assertEqual(args[args.index("--pdk-root") + 1], str(root))
        template = HERE.parents[1] / "sg13cmos5l-klt-pex-signoff/requests/vco.request.json"
        expected = json.loads(template.read_text())
        expected["netlist"] = str((template.parent / expected["netlist"]).resolve())
        expected["models"]["pdk_root"] = str(root)
        osdi = root / "ihp-sg13cmos5l/libs.tech/ngspice/osdi"
        expected["options"]["osdi_preload"] = [
            str(osdi / name) for name in (
                "psp103.osdi", "psp103_nqs.osdi", "mosvar.osdi", "cap_cmomi.osdi", "r3_cmc.osdi",
            )
        ]
        self.assertEqual(json.loads(result.stdout), expected)


if __name__ == "__main__":
    unittest.main()
