# Inputs to the RECORD-002 SG13G2 VCO measurement

ADDENDUM-FOR: sg13g2-vco-kvco-table/records/RECORD-002-kvco-band-code-table-rerun.md
ADDENDUM-KIND: note
ADDENDUM-SHA256: 93b3574f97550f986c1157bfe2365c78b01360c382ffb9673c9c0c6a030dc729
ADDENDUM-EVIDENCE: The expanded decks, AMI bake receipt, published artifact recipe and same-image file hashes identify the model and OSDI inputs to klt-sim-a102ccafc592. The per-file ledger is ../corners/record002-inputs.csv and the verification entry point is ../testbench/replay_record002.py.

**All 16 SG13G2 model files in the library closure match the pinned Git blobs.
All four rebuilt OSDI binaries match the bytes measured on the job image.**
This recovers the inputs to [RECORD-002-kvco-band-code-table-rerun.md](RECORD-002-kvco-band-code-table-rerun.md).
It applies to row 37 through the [existing supersession](ADDENDUM-001-superseded.md) of
[RECORD-001-kvco-band-code-table.md](RECORD-001-kvco-band-code-table.md).
The PDK installation on the original arm64 Mac remains unknown.

## From the VCO jobs to the files on the image

1. The probe `klt-sim-b0522cef1561` and grid `klt-sim-a102ccafc592` ran
   on separate instances of `ami-095c25ae241a4d360` in `us-east-1`.
   Each returned `.klt-expanded-<unit>.sp` opens the same three corner libraries
   and four OSDIs under `/opt/pdk/ihp-sg13g2/libs.tech/ngspice/`.
   Each `unit.json` identifies the submitted deck and the single staged include,
   `vco.spice`, SHA-256 `aab0e8f990bc051d8fa32b666ae782dbf7578c0b4e39417869cec3592bdf4955`.
   This matches the [frozen DUT](../netlist-snapshots/vco.spice).
   The reports identify ngspice-46, runner klt 0.9.0 and client
   0.9.2.dev661+g1de5c0432aad. [Probe report](../testbench/rerun/out-probe/report.json) · [Grid report](../testbench/rerun/out/report.json)
2. The November 6 bake console records the AMI creation, source commit
   `8473794531ebd6e0dd6ded3007b9c2077b0a9eb1` and image pin digest
   `0363b57ca1f7e7b9e407979f66746e153717e6f46aeb4eca2eb6794f97f49337`.
   Running `bash infra/aws/build-batch-image.sh digest` in a checkout of
   `2AMLogic/2am` at that commit reproduces the digest. It covers the pin file
   and provisioner. The provisioner checks the SG13G2 artifact's SHA-256
   `57405c669da987d81afa41e420170a85c108a3d3bc4738bc1085397081ebc28b`
   before unpacking it and copying its SG13G2 tree into the baked PDK root.
   [Bake console and AMI receipt](https://github.com/2AMLogic/2am/issues/6871#issuecomment-6675701227) · [Image pins](https://github.com/2AMLogic/2am/blob/8473794531ebd6e0dd6ded3007b9c2077b0a9eb1/infra/aws/batch-image-pins.env) · [Installation](https://github.com/2AMLogic/2am/blob/8473794531ebd6e0dd6ded3007b9c2077b0a9eb1/infra/aws/batch-image-provision.sh#L230-L259)
3. The October 1 publication receipt identifies that exact archive,
   `ngspice46-ihp-sg13g2-0.3.0-osdi-noble-x86_64.tar.gz`. Its build
   recipe verifies the IHP v0.3.0 release tarball, packages its SG13G2
   model files unchanged, and compiles the OSDIs from its Verilog-A
   sources. For this recovery the downloaded source tarball matched its
   recorded SHA-256, `f6afb7a8d2adf3e40acd3fd2c7892fc93510e6f760565409a8df2b5b242254fc`.
   [Publication receipt](https://github.com/2AMLogic/2am/commit/7c11b0a66050b46a0638b33d6db6ba04515f1376) · [Original build recipe](https://github.com/2AMLogic/2am/blob/7c11b0a66050b46a0638b33d6db6ba04515f1376/infra/aws/build-ihp-pdk-artifact.sh)
4. Two contemporaneous probes on that AMI independently ran `sha256sum` on
   files under the installed SG13G2 path. Jobs `klt-sim-11b2a47361c4` and
   `klt-sim-9777fe1427c3` returned identical `probe.out` files. The SG13G2
   rows give full digests for all four OSDIs and the MOS and resistor corner
   libraries. The same output also contains a distinct CMOS5L tree.
   [First report](../../sg13cmos5l-postlayout-pex-pvt/rerun325/pdk-probe/report.json) · [First output](../../sg13cmos5l-postlayout-pex-pvt/rerun325/pdk-probe/probe.out) · [Second report](../../sg13cmos5l-postlayout-pex-pvt/rerun326/pdk-probe/report.json) · [Second output](../../sg13cmos5l-postlayout-pex-pvt/rerun326/pdk-probe/probe.out)

## File comparison and scope

The [per-file ledger](../corners/record002-inputs.csv) names paths relative
to `ihp-sg13g2/libs.tech/ngspice/`. Starting from `cornerMOShv.lib`,
`cornerRES.lib` and `cornerCAP.lib`, the closure walk follows includes in
**every** library section. For the selected typ/slow/fast sections the
included cards are `sg13g2_moshv_mod.lib`, its nested
`sg13g2_moshv_parm.lib`, `sg13g2_svaricaphv_mod.lib`, `resistors_mod.lib`
and `capacitors_mod.lib`. The ledger also covers the unused statistical and
mismatch branches. All 16 files from the verified build input match the
corresponding Git blobs at IHP-Open-PDK `5cccb161f7492697cfa52eb14dc03beb00bdca9e`.

The recipe built `psp103.va` and `psp103_nqs.va` from `verilog-a/psp103/`,
and `mosvar.va` and `r3_cmc.va` from their respective directories under
`verilog-a/`. The extracted Verilog-A tree matches the checkout at the pin.
The original x86-64 Ubuntu 24.04 build used OpenVAF-Reloaded v24.0.1mob,
the pinned libLLVM 21 package and `-D__NGSPICE__`. The recipe leaves the CPU
target at its compiler default. An independent rebuild on an AMD x86-64
host with that default differed on all four binaries. Setting
`--target_cpu sapphirerapids` reproduced all four same-image SHA-256s.
This identifies a reproducible target. The build machine's CPU identity was
not recorded.

The VCO jobs did not emit their own PDK digests. Model identities come from
the image's verified artifact installation and its unmodified build inputs.
The binary identities also have direct same-image observations. The published
binary archive was not re-downloaded for this recovery.

## Handoff to #218

[Replay the checks and prepare the batch decks](../testbench/REPLAY-002.md).
Both archived requests regenerate exactly. The printed `per1` and derived
frequency agree with both historical CSVs at all 60 distinct bundle/band/VCTRL
keys, with zero missing, duplicate, errored or timed-out grid units. The
single probe agrees with the corresponding grid unit. The verification uses
the historical measurements. Row 37's withholding, inventory and tier
attestation are owned by #218.
