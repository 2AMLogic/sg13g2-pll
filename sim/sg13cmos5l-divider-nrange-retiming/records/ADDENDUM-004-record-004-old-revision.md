# ADDENDUM-004: RECORD-004 was made on the old `ihp-sg13cmos5l` revision

Append-only provenance addendum (issue #731). It does not edit
`RECORD-004-divider-repair-reverification-rerun-pinned.md`, add a measurement, or change any claim in it. Contract:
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

ADDENDUM-FOR: sg13cmos5l-divider-nrange-retiming/records/RECORD-004-divider-repair-reverification-rerun-pinned.md
ADDENDUM-KIND: old-revision
ADDENDUM-SHA256: 30148aabfce4da67f252f34b993d8fcedaf5c0cf8f6d845ae10a0e9da17d5b9e
ADDENDUM-PDK: ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f
ADDENDUM-EVIDENCE: the record's own text names `ihp-sg13cmos5l` at `607e18d4bd9214a52575c194b4181ef449f9252f`, the revision that was the `PDK-PIN ihp-sg13cmos5l` until #731 moved it to `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`; the sha256 above binds this mark to the record's unmodified bytes.
