# ADDENDUM-015: RECORD-008 cites the former `ihp-sg13cmos5l` pin

Append-only provenance addendum (issue #731). It does not edit
`RECORD-008-divider-640mhz-order-search-forward-weights-hot-bracket.md`, add a measurement, or change any claim in it. Contract:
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

**About the tree that ran:** the record says its comparison model bytes were staged from the `607e18d4...` pin, while other steps used an `f7bca326...` install. It did not run on one tree only.

ADDENDUM-FOR: sg13cmos5l-klt-pex-signoff/records/RECORD-008-divider-640mhz-order-search-forward-weights-hot-bracket.md
ADDENDUM-KIND: old-revision
ADDENDUM-SHA256: 1b1fc62c4ae7d8d8b5b55699df84b6c5a1f9bc39b2e23eaf5a2022470f411ea7
ADDENDUM-PDK: ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f
ADDENDUM-EVIDENCE: the record's own text names `ihp-sg13cmos5l` at `607e18d4bd9214a52575c194b4181ef449f9252f`, the revision that was the `PDK-PIN ihp-sg13cmos5l` until #731 moved it to `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`; the sha256 above binds this mark to the record's unmodified bytes.
