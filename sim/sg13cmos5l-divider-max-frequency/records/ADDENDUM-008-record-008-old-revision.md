# ADDENDUM-008: RECORD-008 cites the former `ihp-sg13cmos5l` pin

Append-only provenance addendum (issue #731; filed under #514). It does not edit
`RECORD-008-divider-coarse-brackets-and-sized-screen.md`, add a measurement, or change any claim in it. Contract:
`sim/README.md` "Provenance addenda", kind `old-revision`.

`sim/README.md`'s `PDK-PIN ihp-sg13cmos5l` moved from
`607e18d4bd9214a52575c194b4181ef449f9252f` to
`f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
(issue #731). This record cites the former pin, so the item-9 gate
(`manifests/check_testbench_coverage.py`) reports that citation as
old-revision instead of failing it against the new pin.

The mark acknowledges the former pin used for submit-side staging.
`testbench/maxfreq/staged_pdk.sha256.csv` identifies the eleven model and OSDI
files. The worker-side closure remains unverified for all five jobs, as
described in RECORD-008. The record also cites `ihp-sg13g2` at its current pin
(`5cccb161...`). Reruns on `f7bca326...` are tracked in #250.

ADDENDUM-FOR: sg13cmos5l-divider-max-frequency/records/RECORD-008-divider-coarse-brackets-and-sized-screen.md
ADDENDUM-KIND: old-revision
ADDENDUM-SHA256: f2a881d23b1c8fd87327f4f260cceb7fa0c5bdfb820cc273a6d09f7d81e9d364
ADDENDUM-PDK: ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f
ADDENDUM-EVIDENCE: the record's Provenance section (PDK bullet) names `PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f`, the former pin used for staging on the submit host. Issue #731 moved the `PDK-PIN ihp-sg13cmos5l` to `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`. The sha256 above binds this mark to the record's bytes.
