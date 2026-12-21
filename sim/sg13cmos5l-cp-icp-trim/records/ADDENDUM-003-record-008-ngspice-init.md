# ADDENDUM-003: RECORD-008's "the init applied" is not confirmed by the retained worker evidence

Append-only non-provenance note (issue #678, follow-on from PR #675). It does
not edit `RECORD-008-issue517-tracking-dumpbuf-pvt-pinned.md`, the five
`sim.otabuf_*.pinned-batch.json` reports or any request file. Contract:
`sim/README.md` "Provenance addenda". This addendum asserts nothing about any
run's PDK revision, tool or host, replaces no evidence claim, resolves no
provenance defect, and recovers no worker setting. It qualifies one sentence
of RECORD-008's "Diagnostics, disclosed" section so that the written
provenance matches what the committed reports retain.

## What is annotated

RECORD-008, "Diagnostics, disclosed", second bullet: after naming the
`batch_ngspice_init_unverified` warning, it says the stored values carry
RECORD-005's `numdgt=12` values "matched to the last digit, which the default
`numdgt` 6 could not have produced; the init applied", and that per-unit
runtimes "are consistent with one solver thread". The sentence reads as a
confirmation that the worker applied `options.ngspice_init`. The retained
worker evidence does not confirm that, for either setting.

## Requested settings

All five `.pinned` request files
(`../testbench/otabuf_{probe,pvt,supply,cin_pvt,lg_pvt}.pinned.request.json`)
carry `options.ngspice_init = ["set numdgt=12", "set num_threads=1"]`, the
value the committed requests RECORD-005 wrote hold as well (RECORD-008's
generator asserts every field but the two model paths equal). That is what
the client asked the fleet worker to pass to ngspice.

## What the worker retained

In each of the five committed reports:

- `environment.ngspice_init` is `{"source": "runner", "lines": null,
  "sha256": null}`. The worker returned no init lines and no hash of them, so
  nothing in the report records which settings reached the simulator.
- one top-level warning, `batch_ngspice_init_unverified`, with `feature:
  options.ngspice_init`, `simulator_application: "unverified"` and the job's
  `request_identity: "digest_reported"`. Per the warning's own message,
  `digest_reported` means the worker reported the requested init contents, so
  the request identity is known; `simulator_application: "unverified"` means
  the worker does not confirm that ngspice applied them.

The request identity being known does not make the application verified. The
two are reported separately, and only the first is settled.

## What the nominal agreement establishes, and what it does not

RECORD-008's probe and the `mos_tt`/27 C units of the three grids reproduce
RECORD-005's local nominal values digit for digit
(`../corners/otabuf-pvt/nominal-crosscheck.json`: 45/45, 45/45, 14/14,
15/15). That agreement is a property of the stored measurement values, it is
consistent with `numdgt` having been 12, and RECORD-008's results and the
probe's cross-engine reproduction stand as recorded. It is not a worker
confirmation that `set numdgt=12` was applied, and it says nothing about
`set num_threads=1`: a thread count leaves no trace in a stored value, and a
per-unit runtime "consistent with one solver thread" does not establish one.
No applied setting is recovered here.

**The settings ngspice actually ran with, including the thread count, remain
unverified for these five runs.** RECORD-008's measurements, grades and
failure are unchanged; only the "the init applied" sentence is qualified. A
record that needs a worker-confirmed init needs a report whose diagnostics do
not carry this warning.

## How to check

Run from the repository root. Every report returns `source="runner"`,
`lines=null`, `sha256=null` and exactly one `batch_ngspice_init_unverified`
code:

```sh
jq '{file: input_filename, init: .environment.ngspice_init, warning: [.diagnostics[] | select(.code == "batch_ngspice_init_unverified") | .code]}' sim/sg13cmos5l-cp-icp-trim/reports/sim.otabuf_*.pinned-batch.json
```

Verified on `main` at `9ceb8b4d` (2026-12-21). The five report sha256 values
are the ones RECORD-008's "Command" section records.

ADDENDUM-FOR: sg13cmos5l-cp-icp-trim/records/RECORD-008-issue517-tracking-dumpbuf-pvt-pinned.md
ADDENDUM-KIND: note
ADDENDUM-SHA256: e4e6a8b543cb45aaa4afb5d6be3d37c8809ccccf1aebce478e1f795b9d37aae7
ADDENDUM-EVIDENCE: all five committed reports (sim.otabuf_{probe,pvt,supply,cin_pvt,lg_pvt}.pinned-batch.json) carry environment.ngspice_init with source runner, lines null and sha256 null, and one batch_ngspice_init_unverified warning (simulator_application unverified, request_identity digest_reported), so the worker did not confirm that options.ngspice_init (set numdgt=12, set num_threads=1) was applied; RECORD-008's "the init applied" rests on the stored values matching RECORD-005's numdgt=12 values to the last digit (nominal-crosscheck.json 45/45, 45/45, 14/14, 15/15), which is consistent with numdgt=12 but is not a worker confirmation and does not bear on the thread count; the applied settings including the thread count remain unverified for these runs, no worker setting is recovered, and the record, the reports and the requests are unchanged.
