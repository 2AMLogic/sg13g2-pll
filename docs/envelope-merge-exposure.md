# Item-10 envelope merge exposure (#550)

**Decision (#550, 2026-12-30): accept the recurring repair.** Item 10 keeps
every hash and stays in the classic envelope format. PRs that edit the same
attested file are not coordinated. A merge exercise on the pinned grader
(below) found that the record format removes none of these conflicts for item
10 and makes the same-file repair longer.

## Measurement

The snapshot is `main` at `94bc08cf` (2026-11-23). Item 10 binds nine hygiene
files in `attestation.checks` and the inventory itself in
`provenance.input.content_hash`.

| Attested file | Commits since Oct 1 | Before / at / after first binding | Also edited envelope | PRs after binding | Overlapping / possible PR pairs |
|---|---:|---:|---:|---:|---:|
| `.github/workflows/signoff.yml` | 19 | 8 / 1 / 10 | 7 | 10 | 0 / 45 |
| `spec/target-spec.md` | 12 | 2 / 0 / 10 | 2 | 12 | 24 / 66 |
| `manifests/inventories/item-10.json` | 9 | 0 / 1 / 8 | 9 | 8 | 0 / 28 |
| `scripts/run_gates.py` | 7 | 6 / 1 / 0 | 3 | 0 | 0 / 0 |
| `.github/workflows/netlist.yml` | 7 | 5 / 0 / 2 | 0 | 2 | 0 / 1 |
| `README.md` | 2 | 2 / 0 / 0 | 0 | 0 | 0 / 0 |
| `.github/workflows/artifact-manifests.yml` | 2 | 2 / 0 / 0 | 0 | 0 | 0 / 0 |
| `.github/workflows/layout-tests.yml` | 1 | 1 / 0 / 0 | 0 | 0 | 0 / 0 |
| `.github/scripts/install-xschem` | 1 | 1 / 0 / 0 | 0 | 0 | 0 / 0 |
| `LICENSE` | 0 | 0 / 0 / 0 | 0 | 0 | 0 / 0 |

**Commits.** Count distinct SHAs from `git log --no-merges
--since=2026-10-01T00:00:00Z --format=%H 94bc08cf -- <path>`. Intersect
that set with the envelope's set for the co-edit column. Classify each commit
by whether its parent already bound the file, it introduced the binding, or
neither tree contained the binding. The first envelope was `50801a8a` (#268,
Oct 17). Later additions were `install-xschem` in `32776fae` (#496),
`artifact-manifests.yml` in `567e522b` (#500), and `run_gates.py` in
`11497165` (#510). A file can acquire a hash without changing in that commit.

**Stale hashes fail CI for all ten files.** Using the workflow pins
(`klayout-tools==0.8.0`, `klayout==0.30.12`), the unchanged snapshot passed
the item-10 check. Appending a newline to the inventory alone produced exit 3
with drift only at `provenance.input.content_hash`. Appending a newline to
each of the nine hygiene files in a second run produced exit 3 with a hash
difference for all nine entries. The check compares the final tree, so a PR
can renew a hash in a later commit. For example, `4483627d` changed the spec
to `acf7261d…` while the envelope still held `b5588d29…`. Its next commit,
`287ecae6`, recorded `acf7261d…`.

## PR overlap and observed repairs

The window starts when #268 merged (2026-10-17 19:46:47 UTC) and ends when
#523 merged (2026-11-23 15:47:31 UTC). Of the 169 PRs targeting `main` open
during that interval, 28 changed at least one file after its binding landed.
For each file, the denominator is every unordered pair of those file-changing
PRs. The numerator counts pairs whose open intervals overlapped for positive
time after that file's binding merged. A row with zero writers has zero
possible pairs.

To reproduce, use GitHub's paginated pull requests with `base=main&state=all`
and their `created_at`, `closed_at` and `merged_at` timestamps. For a merged
PR, take its net paths from `git diff --name-only <merge>^1 <merge>`. For a
closed, unmerged PR, use its GitHub files list. Clip open intervals at the
cutoff and use `git diff --name-only 94bc08cf...<head>` for the six PRs then
open (#304 `55b234e4`, #332 `d12bfcaf`, #335 `102dd50d`, #354 `ff483648`,
#540 `44565aff`, #549 `f19b0a7a`). Count each pair once per shared path.

All 24 overlapping pairs shared the spec. Twenty involved #304 or #354.
Overlap measures an opportunity for conflict. A PR can edit the file late,
take an updated base, or encounter several main changes before one repair.
PR #304 documents the actual cost. Its Nov 17 repair included a spec conflict
and a decision-record renumber. On Nov 22 and 23 the spec merged cleanly,
and its hash alone conflicted. Each of those two repairs went back through
review. [Nov 17 repair](https://github.com/2AMLogic/sg13g2-pll/pull/304#issuecomment-6942888066) · [Nov 22 repair](https://github.com/2AMLogic/sg13g2-pll/pull/304#issuecomment-7085289992) · [Nov 23 repair](https://github.com/2AMLogic/sg13g2-pll/pull/304#issuecomment-7103442250)

## Merge exercise on klt 0.10.15

Run on 2026-12-30 from `ad8a0ea8`, with `klayout-tools==0.10.15` and
`klayout==0.30.14`, in a scratch clone. The record-format tree was made from
the same commit with `klt signoff --attest 10 --records
manifests/inventories/item-10.records`; its grade changed no row's status or
reason. Each branch made one edit, re-attested, regraded the tier report and
committed. The branches were then merged.

| Edits on the two branches | Classic (committed) | Record format |
|---|---|---|
| top of `spec/target-spec.md` / `LICENSE` | clean | clean |
| `netlist.yml` / `signoff.yml` | clean | clean |
| top / end of `spec/target-spec.md` | envelope conflicts | records file and tier report conflict |

After every clean merge, `--attest 10 --check` passed and the merged tier
report was byte-identical to a fresh grade.

The same-file repairs differed:

- **Classic:** review the merged spec, re-attest, stage the envelope. The tier
  report does not change. `--check` then exited 0.
- **Record format:** the conflicted tier report makes four audits fail, so
  `--resolve` exits 3 until one side of the report is checked out. It then
  exits 1, names `spec/target-spec.md` and writes nothing. After review,
  `--resolve --accept-member spec/target-spec.md` exited 0, `--check` exited
  0, and the tier report had to be regraded.

In the record format the tier report lists each member's hash, so every edit
to an attested file also changes that byte-compared report
([klayout-tools#12305](https://github.com/2AMLogic/klayout-tools/issues/12305)).
Classic envelopes leave it unchanged on such an edit.

## Decision and repair procedure

The record format ([klayout-tools#5945](https://github.com/2AMLogic/klayout-tools/issues/5945),
[#5946](https://github.com/2AMLogic/klayout-tools/issues/5946)) exists so that
edits to different covered files merge. Item 10's classic envelope already did
so in the two pairs above: a content edit changes only that file's entry. Two
PRs editing the same file renew the same hash in either format, and that
conflict is the check working. So item 10 is not migrated.

PRs are not coordinated either. The repair is one command plus review, and a
queue on `spec/target-spec.md` would delay PRs that may never conflict. The
cost that remains is one more commit and re-review for the PR that merges
second. Reconsider if the grader can merge same-file edits, or if conflicts
appear between PRs that edit different attested files. The exercise did not
cover adding or removing inventory entries, or the item-1 envelope.

A local `.gitattributes` merge driver needs a per-clone Git configuration and
`klt` on each worker, and GitHub's server-side merge would still encounter the
conflict. A union driver can preserve two competing hashes. Removing mutable
files would remove the byte-level check on the spec and on gate-defining files
such as `signoff.yml` and `scripts/run_gates.py`.

To repair, first resolve the source and inventory to the intended merged
contents. Review both sides even when Git merges the source cleanly. From the
repo root, regenerate the envelope from those bytes and verify it with the CI
pins before staging the resolution.

```sh
inventory=manifests/inventories/item-10.json
envelope=manifests/inventories/item-10.envelope.json
attest() {
    uvx --from klayout-tools==0.10.15 --with klayout==0.30.14 \
        klt signoff --attest 10 --inventory "$inventory" "$@"
}
attest -o "$envelope" && attest --check "$envelope" && git add -- "$envelope"
```

In an earlier scratch merge from `94bc08cf`, two branches edited opposite ends
of both the spec and the workflow and renewed their envelopes. Git combined
both source edits and conflicted only on the envelope. Regenerating it on the
merged tree made the check pass. The item-1 envelope also binds design
sources and netlists. Its PR overlap was outside this measurement.
