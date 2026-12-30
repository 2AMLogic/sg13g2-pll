# RECORD-012: rerun of RECORD-004's 11 uA fine-trim Icp points (issue #231)

- **Slug**: `sg13cmos5l-cp-icp-trim`
- **Issue**: #231 (split from #212, Part of #199, item 9 provenance
  migration). Append-only. Reruns `RECORD-004-issue79-finetrim-icp.md`
  (sha256 `03110e5c6dd4763fbf1d3feb48e094171ff5d3d017c5636b3c54c01d191bcd73`,
  verified unchanged) and is the `ADDENDUM-RERUN` target of
  `ADDENDUM-011-record-004-superseded.md`. No original record, CSV or script
  and no `../corners/*.csv` file was edited.
- **What was rerun**: RECORD-004's claim: one trim code (11 uA), three PVT
  points (`mos_ff`/-40 C, `mos_tt`/27 C, `mos_ss`/125 C, all 3.3 V), three
  switch states, icp at Vout = 1.65 V.
- **The original ran on a different host, disclosed**: RECORD-004
  was produced on an **arm64 macOS** host with **ngspice-47** and locally
  rebuilt `cap_cmomi`/`cap_cmomf` OSDI objects. This rerun ran on x86-64 Linux
  Spot instances with **ngspice-47** and the staged PSP/mosvar objects listed
  below. The ngspice version matches; the two are not the same environment, and agreement between them
  is evidence of reproducibility, not of identical conditions. This bench's DUT
  uses no `cap_cmom*` device.
- **DUT, the original and not today's design**:
  `../netlist-snapshots/cp.spice`, unchanged since RECORD-004's commit
  `a724ddd` (`git diff a724ddd HEAD -- netlist-snapshots/cp.spice
  testbench/tb_cp_dc.sp.tmpl` is empty). NOT the DR-010 `cp` of `RECORD-005`.
- **Testbench, with the deviation disclosed**: as RECORD-011 (three state
  instances of the unmodified `cp` in one deck, one-point DC at 1.65 V,
  `../testbench/tb_cp_finetrim_11u.sp` from
  `../testbench/gen_finetrim_rerun231.py`), one request per PVT point because
  `klt sim` corners are a process x temperature product and the original
  needs three specific pairs, not nine. `run_issue79_finetrim.sh` is untouched.
- **PDK revisions**: PDK ihp-sg13cmos5l revision f7bca32694fe3d58be0cc7d9df4b9f5db7161a14
  and PDK ihp-sg13g2 revision 5cccb161f7492697cfa52eb14dc03beb00bdca9e, the
  `sim/README.md` pins. The model and OSDI bytes were staged with each job
  (`options.stage_model_inputs`) from the submitting host's `ihp-sg13g2` tree
  (`.fetched-version` `0.3.0`); the eight HV-MOS model libraries and three
  OSDI objects are listed with sha256 in
  `../testbench/pinned-closure.finetrim_rerun231.csv` and match the set checked
  by `gen_otabuf_pvt_pinned.py`. At `f7bca326` this closure is symlinks into
  `ihp-sg13g2`; the eight libraries were also compared byte for byte with a
  checksum-verified upstream tarball extract of that commit. They were NOT
  taken from this host's `~/share/pdk/ihp-sg13cmos5l` artifact-broker install,
  whose copies of several model libraries differ from the pinned commit. Each
  report shows the runner read the 11 staged inputs (`pdk_stamp_comparison`:
  `match`, basis `staged_model_inputs`); `klt` rewrites include paths when
  staging, so some staged hashes differ from their source hashes, and the
  reports carry both. The OSDI objects are host-compiled binaries (not part of
  the upstream commit), identified by hash only.
- **Tools**: `klt 0.10.17.dev450+g30b6877839ee` (client); batch runner
  `klt 0.10.9` (`runner_compatibility: match`); `ngspice-47` on the runner
  (`/usr/local/bin/ngspice`, binary sha256
  `8b94cdad49b3cf0e3ff5ce20421ac44e9051e6aa4f1756d1d6144542ac3aaa3c`), Linux
  x86-64 Spot instances (`aws-batch-fleet`). OSDI list `psp103`, `psp103_nqs`,
  `mosvar` (`options.osdi_preload`), exactly as the original scripts.
  Each request specifies `set numdgt=12` and `set num_threads=1`. Each
  `batch_ngspice_init_unverified` warning says the runner reported the
  requested init digest. Whether ngspice applied either setting remains
  unverified.
- **Command / host**: `python3 -I testbench/gen_finetrim_rerun231.py
  --pinned-pdk <ihp-sg13g2 tree>` then, per PVT point, `klt sim
  testbench/finetrim_issue79_mos_<point>.rerun231.request.json --backend batch
  --wait-for-capacity 600 --report-out
  reports/sim.finetrim_issue79_mos_<point>.rerun231.json`. Batch jobs
  `klt-sim-d781e0b931c889fdec75f588b54f` (ff, `m6i.4xlarge`),
  `klt-sim-d8e2733293c8d57db5c49b92b6f9` (tt, `c7i.4xlarge`) and
  `klt-sim-3479b583417a25ab5b599254245b` (ss, `c7i.4xlarge`). The ss
  report's `capacity_wait` records `attempts: 1` and `waited_s: 20.8`.
  With no limits set, `pass` for all three jobs means they returned measurements.

## Result (rerun) against RECORD-004

| PVT | state | RECORD-004 `icp_a` | RECORD-012 `icp_a` |
|---|---|---|---|
| ff/-40 | up   | 1.100049e-05  | 1.100049e-05  |
| ff/-40 | dn   | -1.102240e-05 | -1.102240e-05 |
| ff/-40 | both | -2.191701e-08 | -2.191054e-08 |
| tt/27  | up   | 1.100050e-05  | 1.100050e-05  |
| tt/27  | dn   | -1.101848e-05 | -1.101847e-05 |
| tt/27  | both | -1.797570e-08 | -1.797012e-08 |
| ss/125 | up   | 1.100077e-05  | 1.100077e-05  |
| ss/125 | dn   | -1.101604e-05 | -1.101604e-05 |
| ss/125 | both | -1.529873e-08 | -1.529384e-08 |

Rerun CSV: `../corners/results_issue79_finetrim_rerun231.csv` (sha256
`44d51180e64dc70cea54ea092c703201de0c1fbb7e3d0f87f388eaaa0d76e817`).
All `up` currents are identical at the printed precision, `dn` differs by at
most 1e-11 A, and the `both` residuals by about 0.03% of themselves. The
`icp_a` values DR-008 cites are reproduced, so DR-008 and the
`sg13cmos5l-loop-bandwidth-pm` records are not edited.

## Limitations

An earlier attempt at this rerun (2026-11-11, never merged) read the batch
runner's own, unverified PDK tree; it was replaced by the staged-input run
above and none of its values are used here.

All three corners report `dc_homotopy_recovery`. Each one-point run used
dynamic gmin stepping to recover the DC operating point at 1.65 V. RECORD-004
reached 1.65 V from 1.60 V in its sweep. The different solution paths could
contribute to the shifts in the `both` residuals. A single run per corner at
this code leaves both the cause and the run-to-run spread undetermined.
