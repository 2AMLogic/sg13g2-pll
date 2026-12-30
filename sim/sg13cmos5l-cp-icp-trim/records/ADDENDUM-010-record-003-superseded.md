# ADDENDUM-010: RECORD-003 evidence claim superseded by a same-bench rerun

Append-only provenance addendum (issue #231, child of #212, Part of #199,
item 9). It does not edit `RECORD-003-issue83-finetrim-icp.md`. Contract:
`sim/README.md` "Provenance addenda". RECORD-003 names no worker and cites no
PDK revision, and no contemporaneous evidence of the producing session's
environment was recovered. This addendum asserts nothing about the original
run's environment. It replaces the evidence claim with the measurement in
`RECORD-011-issue83-finetrim-icp-rerun.md`, which carries the PDK revisions
found, tool versions, batch job id and command, and states its limitations.

ADDENDUM-FOR: sg13cmos5l-cp-icp-trim/records/RECORD-003-issue83-finetrim-icp.md
ADDENDUM-KIND: superseded
ADDENDUM-SHA256: 482d9e84eba0c6ad27f27dda98c7615f58f9292f7a6247b6da4fb6c9a74f2ba6
ADDENDUM-RERUN: sg13cmos5l-cp-icp-trim/records/RECORD-011-issue83-finetrim-icp-rerun.md
ADDENDUM-EVIDENCE: the 3.75 uA mos_ss/125C/3.3V three-state measurement rerun through klt sim on the batch fleet (job klt-sim-7bbcd80b5c831ea6cf0d479761f8, runner klt 0.10.9, ngspice-47, pinned model bytes staged) against the unchanged cp.spice snapshot. The both-state residual differs by 0.02%.

The rerun reproduces the 3.750478 uA UP current cited by DR-007 at printed
precision. The rerun DN current of -3.758814e-06 A changes the 3.75 uA minimum
in `characterization/SUMMARY.md` from -3.75882e-06 A to -3.75881e-06 A.
