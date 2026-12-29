# Work Log Archive — 2026-10

Sections moved byte-for-byte from [WORK_LOG.md](../WORK_LOG.md) by `loom-daemon work-docs archive`.

### 2026-10-29

- **Issue #122** (closed): README: embed the fleet burndown chart (one line)

### 2026-10-27

- **PR #293**: build: pin klayout-tools to 0.8.0 and regenerate signoff evidence
- **Issue #292** (closed): Bump klayout-tools pin daf06a51afaf → 0.8.0
### 2026-10-24

- **PR #289**: chore(layout): prune superseded flow records, document retention policy
- **Issue #286** (closed): Prune unreferenced superseded layout flow records (~70 MB)

### 2026-10-23

- **PR #284**: fix: add third reset-chain inverter to top-level pfd for AND(UP,DN) reset
- **Issue #283** (closed): Fix pfd self-reset inverter-parity defect in top-level design/pfd.sch (sibling of #56)
- **PR #281**: characterization: repoint or drop gap rows citing closed trackers
- **Issue #279** (closed): characterization: re-audit the SUMMARY.md open-gaps table; five gap rows cite closed trackers (#148, #165, #168, #195, #196)
- **PR #280**: feat: keep new evidence bytes in the artifact store, commit manifests
- **Issue #278** (closed): Adopt the common artifact store for sim evidence (manifests in git, bytes via klt artifact)

### 2026-10-22

- **Issue #273** (closed): Remove unreferenced layout report dirs (~76 MB of superseded run records)

### 2026-10-20

- **PR #270**: feat(signoff): attest T1 item 1 with klt signoff --attest 1
- **Issue #267** (closed): T1 item 1: attest design sources with klt signoff --attest 1 (both partitions)

### 2026-10-17

- **PR #268**: feat(signoff): attest T1 item 10 with klt signoff --attest and bump the grading pin
- **Issue #266** (closed): T1 item 10: attest repo hygiene with klt signoff --attest (both partitions)
- **PR #263**: feat(layout): dedupe future layout report artifacts via content-addressed store
- **Issue #261** (closed): Prepare future layout-output deduplication while preserving historical runs and per-run provenance

### 2026-10-13

- **PR #259**: sim: rerun RECORD-005 nominal lock-detector window on pinned dual-tree PDK; superseded addendum
- **PR #258**: sim: supersede klt-pex-signoff RECORD-001 with pinned nominal rerun (Closes #255)
- **Issue #256** (closed): Item 9 (#213 child): supersede lock-detector-window RECORD-005 (nominal body-on-VSS)
- **Issue #255** (closed): Item 9 (#213 child): supersede klt-pex-signoff RECORD-001 (nominal 5-block PEX)

### 2026-10-12

- **PR #253**: chore(ci): adopt unified IHP-Open-PDK SG13CMOS5L pin for install and netlist CI
- **Issue #252** (closed): Adopt the unified IHP-Open-PDK SG13CMOS5L pin in install and netlist CI
- **Issue #211** (closed): Item 9 campaign: closed-loop lock and real-divider provenance

### 2026-10-11

- **PR #247**: sim: partial rerun of RECORD-006 (control_probe, ideal_dump) on pinned dual-tree PDK; superseded addendum (Closes #239)
- **PR #246**: sim: rerun RECORD-004 ideal-cp diagnostic on pinned dual-tree PDK; superseded addendum (Closes #228)
- **PR #245**: sim: supersede RECORD-005 provenance by pinned dual-tree nominal rerun (Closes #229)
- **PR #244**: sim: supersede closed-loop RECORD-001 provenance by pinned dual-tree rerun (Closes #225)
- **Issue #239** (closed): Item 9: supersede closed-loop RECORD-006 provenance by rerun
- **Issue #229** (closed): Item 9: supersede closed-loop RECORD-005 provenance by rerun
- **Issue #228** (closed): Item 9: supersede closed-loop RECORD-004 provenance by rerun
- **Issue #225** (closed): Item 9: supersede closed-loop RECORD-001 provenance by rerun
- **PR #242**: sim: supersede RECORD-003 provenance by pinned dual-tree rerun (Closes #227)
- **PR #241**: sim: supersede RECORD-002 provenance by dual-tree rerun (Closes #226)
- **PR #240**: sim: recover real-divider RECORD-001 provenance; RECORD-006 fails validation
- **PR #238**: manifests: multi-tree PDK revision citations in records (Closes #221)
- **Issue #227** (closed): Item 9: supersede closed-loop RECORD-003 provenance by rerun
- **Issue #226** (closed): Item 9: supersede closed-loop RECORD-002 provenance by rerun
- **Issue #224** (closed): Item 9: recover provenance for closed-loop RECORD-006 and real-divider RECORD-001
- **Issue #221** (closed): Item 9 gate: rerun records in sg13cmos5l benches cannot cite the ihp-sg13g2 revision their symlinked models resolve to
- **Issue #220** (closed): Item 9 campaign: integrate resolved provenance and regenerate tier evidence
- **Issue #219** (closed): Item 9 campaign: SG13G2 divider, lock-detector, and VCO provenance

### 2026-10-10

- **PR #222**: sim: inventory 37 grandfathered records and pin ihp-sg13g2 (item 9 campaign phase 1)
- **Issue #210** (closed): Item 9 campaign: inventory 37 grandfathered records and pin ihp-sg13g2

- **PR #208**: Item 9: validate append-only provenance addenda and superseding reruns
- **Issue #198** (closed): Item 9: validate append-only provenance addenda and superseding reruns
- **PR #205**: layout: redraw pll_cp for DR-010; refresh cp LVS/ERC/PEX evidence and re-pin the manifest (#195)
- **PR #204**: loop-bandwidth-pm: real idle cp on VCTRL in PM bench; re-check DR-007/DR-008 tuples (#196)
- **PR #202**: Burn down records_baseline.json: cite 5 historical records (19 -> 14)
- **Issue #196** (closed): loop-bandwidth-pm: PM bench omits cp's VOUT capacitance on the 100 fF C2 node; re-check the sub-1-degree PM tuples
- **Issue #195** (closed): layout: redraw pll_cp for the DR-010 tracking dump buffer; refresh cp LVS/ERC/PEX evidence
- **Issue #185** (closed): Burn down characterization/records_baseline.json grandfathered exceptions

### 2026-10-09

- **PR #197**: cp_dumpbuf: VDUMP tracks VOUT via unity-gain 5T OTA pair (DR-010); row 7 0.78% at nominal
- **Issue #165** (closed): cp: make VDUMP track VOUT at DC to remove dump-node charge sharing (row 7 static phase error)
- **Issue #161** (closed): Auditor guard review: worktree-write-confinement-unresolved-var (retain safety pending replay)
- **PR #193**: manifests: spec row-table citation gate
- **PR #192**: sim: npn13G2 r_o/matching vs cp CMOS cascode, klt bipolar extract/LVS probe, DR-009 (Closes #181)
- **PR #191**: sim: Monte Carlo bench for cp up/dn mismatch (controls; campaign blocked) (Part of #178)
- **PR #183**: ci: validate sim evidence records and enforce append-only
- **PR #184**: signoff: gate testbench coverage and PDK-revision pinning (T1 item 9)
- **PR #177**: spec: draft target-spec.md from porting plan and DR-005 to DR-008
- **Issue #186** (closed): spec: CI gate resolving target-spec.md row citations (T1 item 5)
- **Issue #181** (closed): sim: SG13G2 npn13G2 characterization to test DR-002's deferred HBT cascode trigger, plus klt bipolar extract/LVS probe
- **Issue #180** (closed): ci: validate sim evidence records and enforce append-only (T1 item 10)
- **Issue #179** (closed): signoff: gate testbench coverage and PDK-revision pinning across sim benches (T1 item 9)
- **Issue #148** (closed): spec: draft spec/target-spec.md from the porting plan and DR-005 to DR-008 (prerequisite for T1 item 5, both partitions)
- **PR #175**: signoff: validate DRC coverage and freshness for all six composed PLL blocks
- **PR #174**: characterization: generated, CI-checked summary of committed sim evidence (#171)
- **PR #173**: signoff: gate sibling PEX reports and flattened schematic provenance
- **PR #172**: sim: retain divider-speed evidence, index real-divider bench, fix extract window end (#168)
- **Issue #171** (closed): characterization: derive a revision-qualified PLL evidence summary for T1 item 8
- **Issue #170** (closed): signoff: gate sibling PEX reports and flattened schematic provenance
- **Issue #169** (closed): signoff: validate DRC coverage and freshness for all six composed PLL blocks
- **Issue #168** (closed): Follow-on from PR #167: retain divider-speed evidence and index the nominal bench
- **PR #167**: sim: nominal closed-loop with repaired divider_chain does not acquire (#159)
- **Issue #159** (closed): sim: verify nominal closed-loop acquisition with the repaired transistor-level divider

### 2026-10-08

- **PR #164**: sim: RECORD-006 -- isolate cp dump-node charge sharing as row 7's 8.2% static phase error
- **PR #163**: docs: refresh README status to match landed design, layout and evidence
- **PR #162**: signoff: klt erc supply evidence for the five analog blocks; T1 item 11.analog met (#147)
- **PR #158**: signoff: audit PEX body-bias and cite T1 item 7 (post-layout) (#152)
- **PR #156**: ci: run layout generator unit tests (layout-tests job)
- **PR #155**: signoff: cite T1 items 1 and 2 and gate netlist regeneration in CI
- **Issue #150** (closed): Close spec row 7: isolate the dynamic charge-mismatch cause of the 8.2% static phase error
- **Issue #160** (closed): docs: reconcile README pre-plan status with landed PLL design and verification evidence
- **Issue #147** (closed): layout: klt erc supply specs and reports for the five analog blocks (T1 item 11, analog partition)
- **Issue #152** (closed): signoff: audit PEX body-bias binding and cite T1 item 7 (post-layout) per block
- **Issue #153** (closed): ci: run the layout generator unit tests in a workflow (T1 item 10)
- **Issue #151** (closed): signoff: cite T1 items 1 and 2 (design sources, layout) and gate netlist regeneration in CI
- **PR #149**: signoff: cite T1 item 4 (LVS clean) for both partitions (record 20261003-183059-dc5644a)
- **Issue #146** (closed): signoff: cite T1 item 4 (LVS clean) for both partitions now that all six blocks match (record 20261003-183059-dc5644a)
- **Issue #100** (closed): Post-layout PVT needs a representative floorplan (and post-layout arms for pfd/lock_detector) — the open risk #30 recorded and left unowned

### 2026-10-07

- **PR #143**: Consolidate gen_ladder.py copies into sim/tools/gen_lock_ladder.py
- **Issue #127** (closed): Consolidate the two gen_ladder.py copies (sg13g2 / sg13cmos5l lock-detector-window) into one shared sim/tools script

### 2026-10-03

- **PR #142**: docs: refresh stale layout/sim README sections to LATEST record (#140)
- **PR #141**: docs: refresh Challenge 6 proposal against closed #112-#115/#136 evidence
- **PR #138**: fix: close SG13CMOS5L lock_detector LVS (RPU body on VSS + contact the w=0.25u XMPD)
- **Issue #140** (closed): layout README + postlayout sim README carry pre-#114/#136 stale sections contradicting their own LATEST records
- **Issue #137** (closed): Refresh Challenge 6 proposal against completed port follow-ups and final LVS evidence
- **Issue #136** (closed): Fix SG13CMOS5L lock_detector LVS substrate-split mismatch
- **Issue #63** (closed): chore: report the tracked-x86-64-ELF cap_cmomi/cap_cmomf OSDI packaging gap upstream to IHP-GmbH/ihp-sg13cmos5l

