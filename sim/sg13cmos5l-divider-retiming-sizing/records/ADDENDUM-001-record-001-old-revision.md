# ADDENDUM-001: RECORD-001 cites the former `ihp-sg13cmos5l` pin

Append-only provenance addendum (issue #731). It does not edit
`RECORD-001-xfrt-latch-sizing-sweep.md`, add a measurement, or change any claim in it. Contract:
`sim/README.md` "Provenance addenda", kind `old-revision`.

`sim/README.md`'s `PDK-PIN ihp-sg13cmos5l` moved from
`607e18d4bd9214a52575c194b4181ef449f9252f` to
`f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`
(issue #731). This record cites the former pin, so the item-9 gate
(`manifests/check_testbench_coverage.py`) reports that citation as
old-revision instead of failing it against the new pin.

The mark asserts only that the record cites that former pin. It does **not**
say which tree the run read: for that, the record's own text is the only
authority. It does not rerun, re-grade or re-stamp anything on
`f7bca326...`, and it resolves no other provenance defect.

**About the tree that ran:** the record says its ran-on revision was inferred, not measured, as `f7bca326...`, not the revision it names as the README pin.

ADDENDUM-FOR: sg13cmos5l-divider-retiming-sizing/records/RECORD-001-xfrt-latch-sizing-sweep.md
ADDENDUM-KIND: old-revision
ADDENDUM-SHA256: 98e4cdd24e44c7be51f7d000a97aba43bf67b24d9b838814172838bdd6ed7f8a
ADDENDUM-PDK: ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f
ADDENDUM-EVIDENCE: the record's own text names `ihp-sg13cmos5l` at `607e18d4bd9214a52575c194b4181ef449f9252f`, the revision that was the `PDK-PIN ihp-sg13cmos5l` until #731 moved it to `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`; the sha256 above binds this mark to the record's unmodified bytes.
