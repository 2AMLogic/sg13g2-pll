# Replay the RECORD-002 input and result checks

Run from the repository root in Bash on x86-64 Ubuntu 24.04 with Python 3,
Git, curl, GNU tar, dpkg-deb, sha256sum and the system linker. Set
`REPLAY_SCRATCH` to an existing absolute directory with 1 GiB free if
`/tmp` is too small. The checks use public build inputs and the committed
job outputs. They require no batch credentials.

```bash
set -euo pipefail
bench="$PWD/sim/sg13g2-vco-kvco-table"
work=$(mktemp -d "${REPLAY_SCRATCH:-/tmp}/record002.XXXXXXXX")
cd "$work"
pin=5cccb161f7492697cfa52eb14dc03beb00bdca9e
upstream=https://github.com/IHP-GmbH/IHP-Open-PDK
git init -q pin
git -C pin remote add origin "$upstream"
git -C pin sparse-checkout set ihp-sg13g2/libs.tech/ngspice ihp-sg13g2/libs.tech/verilog-a
git -C pin fetch --depth=1 --filter=blob:none origin "$pin"
git -C pin checkout --detach FETCH_HEAD

curl -fsSL "$upstream/archive/refs/tags/v0.3.0.tar.gz" -o ihp.tgz
curl -fsSL https://github.com/OpenVAF/OpenVAF-Reloaded/releases/download/v24.0.1mob/openvaf-r-v24.0.1mob-linux-x86_64.tar.gz -o openvaf.tgz
curl -fsSL 'https://apt.llvm.org/noble/pool/main/l/llvm-toolchain-21/libllvm21_21.1.8~++20251221032922+2078da43e25a-1~exp1~20251221153059.70_amd64.deb' -o llvm.deb
sha256sum -c <<'SUMS'
f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc  ihp.tgz
3297e32f68becf5e0d4709d7f731d7d26f87f88dc136041334677d3ab36279e3  openvaf.tgz
f1f058fff19f9d711c32b9efe5cd473dd2f0e7d5338d082fa5a25858322048cd  llvm.deb
SUMS
mkdir release compiler
tar -xzf ihp.tgz -C release --strip-components=1 \
  IHP-Open-PDK-0.3.0/ihp-sg13g2/libs.tech/{ngspice,verilog-a}
tar -xzf openvaf.tgz -C compiler --strip-components=1
dpkg-deb -x llvm.deb llvm
pdk="$work/release/ihp-sg13g2"
va="$pdk/libs.tech/verilog-a"
diff -rq "$work/pin/ihp-sg13g2/libs.tech/verilog-a" "$va"
osdi="$pdk/libs.tech/ngspice/osdi"
mkdir -p "$osdi"
for entry in psp103:psp103 psp103_nqs:psp103 r3_cmc:r3_cmc mosvar:mosvar; do
  model=${entry%:*}
  (cd "$va/${entry#*:}" && LD_LIBRARY_PATH="$work/llvm/usr/lib/x86_64-linux-gnu" \
    "$work/compiler/bin/openvaf-r" -D__NGSPICE__ --target_cpu sapphirerapids \
    -o "$osdi/$model.osdi" "$model.va")
done
python3 -I "$bench/testbench/replay_record002.py" "$work/pin" "$pdk" "$work/replay"
```

The final command compares the closure with the [20 input hashes](../corners/record002-inputs.csv),
regenerates the historical requests and verifies the archived probe and all 60 grid
units against the worker-expanded decks, DUT and raw periods. It reports the
comparison with each historical CSV on stdout. Its output directory contains
`probe.request.json`, `rerun.request.json`, and the probe and grid decks with
verified relative model and OSDI paths. It requires a new output directory.
The [input recovery note](../records/ADDENDUM-002-worker-inputs.md) identifies
the jobs, image, published artifact and build recipe.

If you have the original fleet artifact, you can also check the 20 files
directly against it. Set `RUNNER_ARCHIVE` to its absolute path and use the
same Git checkout and verifier.

```bash
echo "57405c669da987d81afa41e420170a85c108a3d3bc4738bc1085397081ebc28b  $RUNNER_ARCHIVE" | sha256sum -c -
mkdir "$work/image-inputs"
tar -xzf "$RUNNER_ARCHIVE" -C "$work/image-inputs" ihp-sg13g2/libs.tech/ngspice
python3 -I "$bench/testbench/replay_record002.py" "$work/pin" \
  "$work/image-inputs/ihp-sg13g2" "$work/image-replay"
```

## Repeat the simulation on the batch fleet

The replay above completes the historical verification. To take a **new**
measurement, use a batch submit host with klt, its configured provisioner and
submit profile, and a worker compatible with the x86-64 OSDIs. RECORD-002
used ngspice-46. From the same shell, check the staging plan and run one probe.

```bash
cd "$work/replay"
klt sim probe.request.json --backend batch --dry-run --format json > probe-plan.json
klt sim rerun.request.json --backend batch --dry-run --format json > grid-plan.json
klt sim probe.request.json --backend batch --wait-for-capacity 600 \
  -o out-probe --format json > probe-report.json
```

Check that the probe passed and printed a positive `per1` in
`out-probe/typ_b00_v1p5/stdout.bin`. Its `unit.json` should identify
`vco.spice` and all 20 model and OSDI inputs by their matching hashes,
with no worker-resolved dependencies. Only after verifying the probe,
submit the grid. A failed probe's report and raw output stay in this
scratch directory.

```bash
klt sim rerun.request.json --backend batch --wait-for-capacity 600 \
  -o out --format json > grid-report.json
```

The new run's identity and unit outcomes are in `$work/replay/grid-report.json`,
and raw outputs are under `$work/replay/out/<unit>/`.
