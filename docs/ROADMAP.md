# Roadmap — sg13g2-pll

An integer-N charge-pump PLL, ported on purpose from the fleet's proven PLLs to IHP SG13G2
and SG13CMOS5L with open tools (xschem, ngspice, klayout-tools), so that what breaks is the
PDK, the deck or the tools, and is filed upstream ([`README.md`](../README.md)). It is driving
toward T1 sim-validated on the klayout-tools design-evidence ladder: all 22 graded items `met`
in the committed tier report (#6), which needs a ratified `spec/target-spec.md` with every row
closed or ruled on. The same evidence backs the Chipalooza Challenge #6 entry on SG13CMOS5L (#16).

Status as of 2026-12-21, `main` @ `560315bd`. Verified against that tree and the tracker as
read the same day. The verdict of record stays in [`manifests/README.md`](../manifests/README.md)
and the [tier report](../manifests/sg13g2-pll.tier-report.json); `WORK_PLAN.md` stays the
generated label-state view. This file says what comes next and why.

## Where it stands

Tier report: `tier: null`, **11 of 22 T1 items met** (11 items x analog and digital partition),
graded by `klt signoff` 0.8.0 and byte-compared in CI (`.github/workflows/signoff.yml`).
Tracker: #6.

| T1 item | Analog | Digital | State behind it |
|---|---|---|---|
| 1 Design sources | met | met | attested envelope, `manifests/inventories/item-1.envelope.json` (70 schematics since #514's landing) |
| 2 Layout | met | met | SG13CMOS5L record `20261222-020503-1db2f293`, six composed blocks, sized divider (#519), DR-010 Amendment 1 `cp` redraw (#683) |
| 3 DRC clean | met | met | curated `sg13cmos5l` deck; coverage gaps disclosed in `manifests/README.md` |
| 4 LVS clean | met | unmet | analog: same record; no chip-level top exists (DR-004). digital: withheld since #514 landed the `tspc_mstg_xd2` front end ahead of `pll_divider_chain.gds` (`STALE_PENDING`, redraw and LVS under #735) |
| 5 Corners vs ratified spec | unmet | unmet | `spec/target-spec.md` is DRAFT; no ratified table to grade against |
| 6 Monte Carlo | unmet | unmet | analog: 1500-sample `cp` campaign cited, `undersized_sample`; digital: no statistical row, uncited |
| 7 Post-layout | met | unmet | analog: `sim/sg13cmos5l-klt-pex-signoff`; the cp bench observes `VDUMP` tracking at the nominal point (#683), its PVT campaign is #672. digital: the divider's PEX leg describes the sized chain, not the landed one; refresh under #735 |
| 8 Characterization report | unmet | unmet | `characterization/SUMMARY.md` exists, deliberately not cited |
| 9 Testbenches shipped | unmet | unmet | `check_testbench_coverage.py`: 37 grandfathered records, 4 still unresolved |
| 10 Repo hygiene | met | met | attested envelope |
| 11 Power delivery | met | unmet | analog: `klt erc` supply-spec records. digital: the divider's `[erc, lvs]` pair describes the sized chain's GDS; refresh under #735 |

Design facts that shape the plan, each from a committed record:

- **The closed loop meets its dual-lock criterion at the divider-compatible point on 16 of 17
  real PVT corners** (N=64, band `00`, `f_ref` = 9.375 MHz; schematic-level, pre-layout;
  `sim/sg13cmos5l-closed-loop-real-divider` RECORD-003). The one failure, `mos_ss`/125 C, is a
  `divider_chain` miscount in-loop. RECORD-003 is still the latest closed-loop record: the
  divider sized since then (DR-016 to DR-018, #515, #519) has not been re-run in the loop.
  Rows 7, 10 and 11 depend on closed-loop lock (target-spec R-2).
- **Row 3 at schematic level: the landed front end divides exactly at the 1562 MHz top of band
  for every N** (#514; DR-019, proposed). `tspc_mstg_xd2` -- XD0 as `swallow_aoi31` + `dff_tspc`
  + `and_tg` + `dff_dynamic_tg`, XD1 and XD2 as `div23_cell_fast` -- is exact for all 64 codes at
  all nine corners at 1562.0 MHz (576 of 576 units) and for N=64 and N=127 at every swept
  frequency from 640 to 1562 MHz at the 5 coarse corners the fleet admitted (`sim/sg13cmos5l-divider-max-frequency`
  RECORD-007), where the
  earlier revisions measured 880 to 1312 MHz (RECORD-001, DR-016 to DR-018). R-3 is unchanged and
  not relaxed: what remains is the extracted chain (#735: redraw, LVS, ERC, PEX and the
  extracted nine-corner sweep, which flips items 4, 7 and 11 digital back to met when it lands)
  and the ratification of the k+1/k+2 retiming of `FB` at 1562 MHz (DR-012).
- **Row 13 duty cycle** misses 45 to 55 % at -40 C (R-8; PR #354).
- **Row 6a at `fast` depends on which PDK tree is read.** With no `cp` on VCTRL, DR-008 `fast`
  holds 45.592 deg on `ihp-sg13cmos5l` `607e18d4`, the tree `sim/README.md` pins, and falls to
  44.345 deg on the tree that replaced that checkout on 2026-10-15, which has no git revision
  and is identified by file hashes: opposite sides of the 45 deg floor. #334's retune targets
  the replacement tree. The per-tree attribution and the 44.345 deg figure are from the
  records in PRs #332 and #335, not yet on `main`.
- **Row 16** is open for the 50 MHz lock-detector work (DR-015, proposed; #296). The rework
  landed (`sim/sg13g2-lock-detector-window` RECORD-003); the full-PVT bench has not (#303).
- **Item 9** is down to 4 unresolved records: `cp-icp-trim` RECORD-003/004 (#231) and
  `loop-bandwidth-pm` RECORD-003/004 (#320).
- The spec has 18 rows: 4 measured, 3 proposed, 2 not specified, 9 open. Of the 20 decision
  records only DR-004 and DR-006 (lock-detector threshold) are ratified.

## Now

In progress or approved by label on the tracker:

1. **`XD0` front-end redesign so the chain divides exactly at 1562 MHz across the 9-corner
   star** (#514, very important). Two candidates are on the issue's branch and both count 64
   at the single local diagnostic point; ranking and the nine-corner bounds need batch-fleet
   results, and the issue is held on that submission. Done when a record closes row 3 at top
   of band. If no candidate closes it, done when the record states the best bound per corner
   with the limiting stage and mechanism, DR-012 carries an appended update, and a follow-up
   issue names the next candidate. Neither outcome lowers the top of band or edits R-3.
2. **Full-PVT lock-detector bench at 3.5, 24.4 and 50 MHz, both phase-error signs** (#303,
   PR #639, changes requested). Done when the record carries a verdict per corner, misses
   included, for both PDK flavors as DR-015 asks. Parent: #296.
3. **DR-010 `cp` dump-buffer PVT and supply grids** (#517, PR #675, in review). The four grids
   and a one-corner probe ran on the batch fleet and are submitted in that PR as
   `sim/sg13cmos5l-cp-icp-trim` RECORD-008, not yet on `main`. Done when the record is on
   `main` and the `characterization/SUMMARY.md` gap row is updated. Its follow-ups are already
   filed and wait on it: the 80 uA tracking-bound miss at two 125 C corners (#671) and the
   evidence still owed (#672).
4. **Evidence-gate upkeep**: tree-qualified PDK revisions in recovery addenda (#674, proposed,
   not yet approved).

## Next

- **Re-verify the closed loop on the sized divider**, `mos_ss`/125 C included (no issue).
  Done when a record after RECORD-003 re-runs the PVT set on the current `divider_chain`.
- **Close DR-008 `fast` on the replacement PDK tree** (#203, #330, then #334): a joint R1/C1/C2
  retune stated in a new decision record, with row 6a holding at fast, typ and slow on that
  hash-identified tree, where `fast` measures 44.345 deg. It is not the `607e18d4` pin, where
  `fast` holds at 45.592 deg. Waits on PRs #332 and #335.
- **Row 13 by sizing, then the `vco` layout redraw and PEX refresh** (#188 and PR #354, then
  #356).
- **Finish item 9** (#231, #320, then #218 under #199 and #182): done when the coverage gate
  prints zero unresolved records and item 9 is cited. #231 and #320 wait on the pin question
  below.
- **Seeded period-jitter and supply-ripple grids for rows 8 and 12** (#518). The method and
  the per-point calibration are committed (`sim/sg13cmos5l-vco-period-jitter`); the fleet grid
  is parked on the batch runner image (`characterization/SUMMARY.md` gap table).

## Later

- **Ratify the spec** (two-key, `ratification/`; not agent work). Unlocks items 5, 6 (digital,
  as not applicable) and 8, and the Chipalooza Challenge #6 bar (#16) sits behind the same
  evidence. First: rulings R-0 to R-13 in `spec/target-spec.md`; no tracking issue exists.
- **Which VCO band the spec binds to.** First: does the post-layout band stand after a
  considered `vco` route, and does DR-005 need a superseding record (R-1)?
- **A `pll_top` or wrapper.** First: what the wrapper's I/O boundary is (DR-004). Row 15
  (area) and any chip-level DRC, LVS or power total need it.
- **Item 6 to `met`.** First: whether a `cp` mismatch limit must exist at all and which row
  owns it (R-12, DR-013); a larger sample alone would grade against nothing. Rows 13 and 16
  have no Monte Carlo evidence and no tracking issue (`characterization/SUMMARY.md`).
- **The SG13G2 (BiCMOS) target.** `layout/pll/` composes, but its README states it is not
  DRC-clean or LVS-clean, and its sim evidence is five `sim/sg13g2-*` benches. See the open
  questions.

## Blocked and waiting

- **PDK pin re-stamp, #250.** `sim/README.md` pins `ihp-sg13cmos5l` at `607e18d4`; the
  klayout-tools fetch script moved to IHP-Open-PDK `f7bca326`. #231 and #320 are parked on
  #250 while #250 is parked on their campaigns (#212, #214, #218): a cycle that needs a
  decision on which side moves first.
- **Operator holds:** PR #332 (#203) and PR #354 (#188), both with CI failing. PR #335 (#330)
  is in review and carries a blocked label.
- **Batch-fleet access:** #514's candidate runs and #518's seeded grid wait on fleet-side
  fixes (recorded on #514 and in the `characterization/SUMMARY.md` gap table), not on work
  in this repo.
- **Spec envelope hash** (#550): the committed `content_hash` for `spec/target-spec.md`
  conflicts every open spec PR against `main`; blocked.

## Not planned

- An LC-tank VCO (rejected for v1 in DR-001), a power-down mode (row 17, waived) and an
  integrated phase-noise number (row 9, not specified).
- Relaxing any spec row to match a result. Unmet rows stay visible until redesigned or ruled on.
- Silicon measurements: `measurements/` stays empty until tape-out.

## Open direction questions

1. Which side of the #250 cycle moves first: re-stamp the SG13CMOS5L pin to `f7bca326` and
   re-run evidence on it, or finish the item-9 reruns (#231, #320) on `607e18d4` and re-stamp
   afterwards?
2. Row 3 (R-3): is #514's redesign to 1562 MHz the only accepted outcome, or would a lower
   top of band be ratified if the redesign leaves a residual?
3. PRs #332 and #354 have been on an operator hold with CI failing since November: should
   each be repaired and landed, superseded by new work, or closed?
4. Is the SG13G2 (BiCMOS) target to be carried to the same T1 evidence as the SG13CMOS5L
   port, and are the deferred HBT options (DR-002, DR-009) to be exercised, or does it stay
   the thinner trail the README describes?
5. Should the R-0 to R-13 rulings get a tracking issue and an order, given that ratification
   gates items 5, 6 and 8 and nothing tracks it today?
