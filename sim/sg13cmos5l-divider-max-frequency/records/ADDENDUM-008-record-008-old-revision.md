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

The mark asserts only that the record cites that former pin. It does **not**
say which tree the run read: for that, the record's own text is the only
authority. It does not rerun, re-grade or re-stamp anything on
`f7bca326...`, and it resolves no other provenance defect.

Where the record's own text differs from the bare citation: RECORD-008 was
measured after the pin moved and cites `607e18d4...` on purpose, as every
record of this bench does, so that its decks read the same model closure as
RECORD-001 to RECORD-007 and the results compare like for like. Its "The
pinned closure on this host" section says how: the eleven model and OSDI
files were staged byte-exact from the `607e18d4...` closure beside the decks,
and were not read from the worker's `f7bca326` install, which differs from
the pin in all eleven files. Reproducing RECORD-008 therefore means staging
the same `607e18d4...` closure, not the `f7bca326...` tree; the staged bytes
are pinned per file in `testbench/maxfreq/staged_pdk.sha256.csv`. The
record's `ihp-sg13g2` citation (`5cccb161...`) is that tree's pin today and
is not marked here. Reruns on `f7bca326...` are tracked in #250.

ADDENDUM-FOR: sg13cmos5l-divider-max-frequency/records/RECORD-008-divider-coarse-brackets-and-sized-screen.md
ADDENDUM-KIND: old-revision
ADDENDUM-SHA256: f46ee42b86d8c520d90449c323f3b37b849bbd1694b29d44496b93328dfceae5
ADDENDUM-PDK: ihp-sg13cmos5l 607e18d4bd9214a52575c194b4181ef449f9252f
ADDENDUM-EVIDENCE: the record's Provenance section (PDK bullet) names `PDK ihp-sg13cmos5l revision 607e18d4bd9214a52575c194b4181ef449f9252f`, the revision that was the `PDK-PIN ihp-sg13cmos5l` until #731 moved it to `f7bca32694fe3d58be0cc7d9df4b9f5db7161a14`; the record also says those bytes, staged beside the decks, were what the decks read and not the host's `f7bca326` install; the sha256 above binds this mark to the record's unmodified bytes.
