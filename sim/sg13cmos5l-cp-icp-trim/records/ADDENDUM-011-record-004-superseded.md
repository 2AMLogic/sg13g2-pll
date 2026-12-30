# ADDENDUM-011: RECORD-004 evidence claim superseded by a same-bench rerun

Append-only provenance addendum (issue #231, child of #212, Part of #199,
item 9). It does not edit `RECORD-004-issue79-finetrim-icp.md`. Contract:
`sim/README.md` "Provenance addenda". RECORD-004 ran on arm64 macOS with
ngspice-47 and locally rebuilt `cap_cmom*` objects, names no PDK revision, and
no contemporaneous evidence of that environment was recovered. This addendum
asserts nothing about it. It replaces the evidence claim with the measurement
in `RECORD-012-issue79-finetrim-icp-rerun.md`, which discloses that the rerun
host differs (x86-64 Linux batch fleet; the ngspice-47 version matches).

ADDENDUM-FOR: sg13cmos5l-cp-icp-trim/records/RECORD-004-issue79-finetrim-icp.md
ADDENDUM-KIND: superseded
ADDENDUM-SHA256: 03110e5c6dd4763fbf1d3feb48e094171ff5d3d017c5636b3c54c01d191bcd73
ADDENDUM-RERUN: sg13cmos5l-cp-icp-trim/records/RECORD-012-issue79-finetrim-icp-rerun.md
ADDENDUM-EVIDENCE: the 11 uA three-PVT-point measurement rerun through klt sim on the batch fleet (jobs klt-sim-d781e0b931c889fdec75f588b54f, klt-sim-d8e2733293c8d57db5c49b92b6f9, klt-sim-3479b583417a25ab5b599254245b, runner klt 0.10.9, ngspice-47, pinned model bytes staged) against the unchanged cp.spice snapshot. The both-state residuals differ by about 0.03%. The original ran on arm64 macOS with ngspice-47.

The rerun reproduces the UP currents cited by DR-008 at printed precision.
The 11 uA extrema in `characterization/SUMMARY.md` agree at its displayed
precision.
