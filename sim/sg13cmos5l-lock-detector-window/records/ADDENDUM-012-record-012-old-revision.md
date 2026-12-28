# ADDENDUM-012: RECORD-012 cites the former `ihp-sg13cmos5l` pin

Append-only provenance addendum (issue #731). It does not edit
`RECORD-012-pinned-rerun-and-settling-checks.md`, add a measurement, or change any claim in it. Contract:
`sim/README.md` "Provenance addenda", kind `old-revision`.

RECORD-012 was run while `PDK-PIN ihp-sg13cmos5l` was
`607e18d4bd9214a52575c194b4181ef449f9252f`. Issue #731 moved the pin to
`f7bca32694fe3d58be0cc7d9df4b9f5db7161a14` before RECORD-012 merged.

The mark asserts only that the record cites that former pin. It does not rerun,
re-grade or re-stamp anything on `f7bca326...`.

ADDENDUM-FOR: sg13cmos5l-lock-detector-window/records/RECORD-012-pinned-rerun-and-settling-checks.md
ADDENDUM-KIND: old-revision
ADDENDUM-SHA256: fd5c3318967b5fb33a1c88716b921ab48937107c3a99b607d19f6c4f30eda5a8
ADDENDUM-PDK: ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f
ADDENDUM-EVIDENCE: the record's own text names `ihp-sg13cmos5l` at `607e18d4bd9214a52575c194b4181ef449f9252f` with staged models; `corners/staged_pdk_pinned303.sha256.csv` lists the staged files; the sha256 above binds this mark to the record's unmodified bytes.
