# ADDENDUM-002: RECORD-002 was made on the old `ihp-sg13cmos5l` revision

Append-only provenance addendum (issue #731). It does not edit
`RECORD-002-duty-cycle-and-vco-current-rerun-fleet.md`, add a measurement, or change any claim in it. Contract:
`sim/README.md` "Provenance addenda", kind `old-revision`.

`sim/README.md`'s `PDK-PIN ihp-sg13cmos5l` moved from
`607e18d4bd9214a52575c194b4181ef449f9252f` to
`f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
(issue #731). This record was made before that move and names the older
revision itself, so the item-9 gate (`manifests/check_testbench_coverage.py`)
reports the citation as old-revision instead of failing it against the new
pin. The mark asserts only which revision the record ran on: it does not
rerun, re-grade or re-stamp anything on `f7bca326...`, and it resolves no
other provenance defect.

ADDENDUM-FOR: sg13cmos5l-vco-duty-cycle/records/RECORD-002-duty-cycle-and-vco-current-rerun-fleet.md
ADDENDUM-KIND: old-revision
ADDENDUM-SHA256: 2d307256d877c8083871752cba091628346dbc399ebf10d5e4ca74e499bfe54e
ADDENDUM-PDK: ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f
ADDENDUM-EVIDENCE: the record's own text names `ihp-sg13cmos5l` at `607e18d4bd9214a52575c194b4181ef449f9252f`, the revision that was the `PDK-PIN ihp-sg13cmos5l` until #731 moved it to `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`; the sha256 above binds this mark to the record's unmodified bytes.
