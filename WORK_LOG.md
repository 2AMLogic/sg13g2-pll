# Work Log

Chronological record of recently merged pull requests and closed issues. This file is maintained by the Loom Guide role.

## Archives

- [2026-10](work_log/WORK_LOG_2026-10.md)
- [2026-09](work_log/WORK_LOG_2026-09.md)

## Entries

### 2026-12-31

- **PR #816**: sim: cold FF extremum and 24.4 MHz corner PFD coverage for the ratio lock detector (part of #762)

### 2026-12-30

- **PR #815**: sim: qualify the compact DR-024 divider extraction across nine corners (612/612 exact)
- **PR #814**: sim: hot SS 24.4/50 MHz PFD evidence for the ratio lock detector (part of #762)
- **PR #810**: Recover the four DR-024 divider miscounts with tighter placement
- **Issue #218** (closed): Item 9 campaign: integrate resolved provenance and regenerate tier evidence
- **PR #809**: Item 9: integrate resolved provenance and cite tier evidence (#218)
- **PR #805**: Measure 50 MHz PFD trip bounds at the hot SS corners for the SG13G2 lock detector
- **Issue #743** (closed): Share waveform parsing and edge timing in the divider diagnostics
- **PR #806**: Share waveform parsing and clock timing in divider reports
- **Issue #734** (closed): Share the VCO duty-cycle replay generator and extractor
- **PR #807**: Share the VCO duty-cycle replay generator and extractor
- **Issue #744** (closed): Remove unused span bookkeeping between divider annealing rounds
- **PR #808**: refactor: drop redundant cost tracking in divider group annealing
- **PR #804**: fix(divider): minimum-length front end (DR-024); extracted endpoints exact, 4 of 576 codes still miss
- **Issue #801** (closed): Verify SG13G2 VCO worker inputs for item 9 row 37 after #237
- **PR #802**: Recover the worker inputs for the SG13G2 VCO batch grid
- **PR #783**: Measure cold-corner PFD trip bounds for the SG13G2 lock detector
- **Issue #550** (closed): Committed envelope content_hash for spec/target-spec.md serializes every open spec PR against main
- **PR #800**: docs: record the item-10 envelope merge decision (#550)
- **Issue #757** (closed): Consolidate the SG13G2 and SG13CMOS5L Kvco table sweep
- **PR #792**: refactor: share the Kvco table sweep across both PDKs
- **PR #796**: Item 9 campaign: integrate resolved provenance and attest tier evidence
- **Issue #771** (closed): Share the AC runner across SG13CMOS5L loop-bandwidth replays
- **PR #798**: Share the AC runner across SG13CMOS5L loop-bandwidth replays
- **PR #793**: sim: diagnose the DR-019 extracted low-voltage divider miss
- **Issue #760** (closed): Reuse the shared LVS wrapper reader in the ERC gate
- **PR #795**: Reuse the shared LVS wrapper reader in the ERC gate
- **Issue #785** (closed): Render lock-detector batch ladder decks in process
- **PR #794**: Render lock-detector batch ladder decks in process
- **Issue #784** (closed): Remove the unused nominal divisor from divider edge counting
- **PR #788**: Remove the unused nominal divisor from divider edge counting
- **Issue #775** (closed): Compare PEX schematic replay bytes without temporary netlists
- **PR #790**: Compare PEX schematic replay bytes directly
- **Issue #770** (closed): Share request-to-report reconciliation across DR-010 collectors
- **PR #789**: refactor: share request-to-report reconciliation across DR-010 collectors
- **Issue #212** (closed): Item 9 campaign: charge-pump and divider-retiming provenance
- **Issue #214** (closed): Item 9 campaign: loop-bandwidth and loop-filter provenance
- **Issue #320** (closed): Item 9 campaign (#214 part 2/3): supersede loop-bandwidth-pm RECORD-003/004 (close-gap grids)
- **PR #786**: fix: redraw the DR-019 divider and bind its extracted evidence
- **PR #781**: Supersede the historical loop-bandwidth fine-trim grids
- **Issue #231** (closed): Item 9 campaign (#212 part 2/4): supersede cp-icp-trim RECORD-003/004 (fine-trim grids)
- **PR #782**: sim: supersede cp fine-trim Icp RECORD-003/004 with pinned-PDK reruns (#231)
- **Issue #756** (closed): signoff: bump the klt pin from 0.8.0 to a release with --records/--resolve and re-grade
- **PR #774**: signoff: bump the klt pin to 0.10.15 and re-grade the T1 report
- **Issue #514** (closed): divider_chain: bracket exact-N limits of five SG13CMOS5L comparison front ends
- **PR #780**: sim: complete comparison divider frequency bounds (RECORD-011)
- **Issue #759** (closed): Re-floorplan the SG13CMOS5L pll_vco with the decoupling capacitor in place
- **PR #779**: sim: complete the 135-condition grid on the ring-first pll_vco (#759)
- **PR #777**: sim: partial frequency brackets for the five divider comparison front ends (#514)
- **PR #778**: layout: ring-first pll_vco row reaches 0.850 PEX/schematic; PVT grid partial (#759)
- **PR #776**: lock_detector ratio: bounded settling rule and partial PFD evidence (part of #762)
- **PR #761**: layout: re-floorplan SG13CMOS5L pll_vco with XCDECAP above the routing channel
- **Issue #764** (closed): sg13cmos5l cp: up/down mismatch and compliance degrade at the two highest trim codes
- **PR #772**: spec: record high-code cp mismatch and compliance as characterization (DR-023)

### 2026-12-29

- **PR #773**: sim: lock_detector ratio candidate delay pairs and partial PFD ladder (part of #762)
- **PR #767**: feat(sim): verify divider sweep inputs and replay comparison history
- **Issue #763** (closed): SG13CMOS5L loop filter and trim ladder miss PM >= 45 deg / f_c < f_ref/10 at 18 of 45 operating points (extracted filter, assumed cap spread)
- **PR #769**: Compare SG13CMOS5L loop-filter trims on the extracted-VCO grid
- **PR #766**: sim: partial ratio-current lock_detector candidate and bench (part of #762)
- **Issue #334** (closed): sim: joint R1/C1/C2 retune scan to close DR-008 fast on the current PDK tree
- **PR #765**: sim: joint R1/C1 retune for row 6a at band 00, 4.5 MHz (RECORD-012, DR-020)
- **PR #741**: sim: archive four divider coarse runs and the sized endpoint screen (#514)

### 2026-12-28

- **Issue #330** (closed): sim: measure fast/slow phase margin with the DR-010 Amendment 1 pump on the replacement PDK
- **PR #758**: sim: measure fast/slow phase margin with the DR-010 Amendment 1 pump (RECORD-011)
- **PR #335**: sim: attribute fast/slow anchor offset to PDK resistor model drift (RECORD-010)
- **Issue #753** (closed): Classify each gate once in resolve_commands
- **PR #755**: run_gates: classify each gate once in resolve_commands
- **PR #639**: sim: measure the lock detector's trips over full PVT at 3.5, 24.4 and 50 MHz for both phase-error signs
- **PR #332**: sim: record measured fast/slow PM with real cp on VCTRL
- **Issue #303** (closed): sim: full-PVT 50 MHz lock_detector bench plus 3.5/24.4 MHz range-end re-runs (part of #296)
- **Issue #203** (closed): loop-bandwidth-pm: DR-008 fast tuple projected below 45 deg PM once the real cp VOUT capacitance is in the loop; run the fast/slow grid and re-close

### 2026-12-27

- **PR #752**: sim: one OUTDIR redaction script for both period-jitter replay drivers (#749)
- **PR #751**: sim: share the staged-PDK report check across the DR-010 collectors
- **PR #748**: sim: complete row 7 across PVT on the amended cp and DR-018 divider (RECORD-005)
- **PR #747**: sim: archive broker period-jitter and supply-ripple fleet results
- **PR #745**: sim: measure row 7 across PVT on the amended cp and DR-018 divider (partial, 7 of 17)
- **Issue #749** (closed): Deduplicate OUTDIR redaction in period-jitter run scripts
- **Issue #746** (closed): Share staged-PDK report validation across DR-010 dump-buffer collectors
- **Issue #672** (closed): DR-010 row 7: measure closed-loop lock and static phase across 17 PVT conditions at 600 MHz
- **Issue #518** (closed): sim: transient-noise period-jitter method bench for the free-running vco (row 8 method gap, R-7; depends on klayout-tools#5772)

### 2026-12-26

- **PR #742**: refactor: share phase() across lock-detector batch drivers
- **PR #740**: fix: verify recorded PDK hashes before staging divider decks
- **PR #733**: sim: move the ihp-sg13cmos5l PDK pin to f7bca326 and mark older records as old-revision (#731)
- **PR #737**: feat(design): land the tspc_mstg_xd2 divider front end for #514 (every N exact at 1562 MHz at all 9 corners)
- **Issue #739** (closed): Share phase execution across the three SG13CMOS5L lock-detector batch drivers
- **Issue #738** (closed): pinned-PDK staging: the artifact-broker ihp-sg13cmos5l install (f7bca326) ships dereferenced model/symbol bytes that differ from the 607e18d4 pin
- **Issue #731** (closed): sim: move the ihp-sg13cmos5l PDK pin to f7bca326 and mark older records as old-revision
- **PR #732**: chore: remove unused imports, dead locals and the uncalled run_local from live Python tooling
- **Issue #356** (closed): vco layout redraw + PEX sibling refresh after XBUF1 PMOS split (PR #354 / #188)
- **Issue #730** (closed): Remove unused imports, dead locals and the uncalled run_local from live Python tooling

### 2026-12-25

- **PR #354**: fix: narrow vco output-buffer PMOS to 8.5u to meet row 13 duty bound
- **PR #728**: Locate the Cold start section by its unique heading instead of scanning Markdown blocks
- **PR #729**: Retire the unused PEX report withholding path
- **Issue #188** (closed): vco: close spec row 13 duty-cycle shortfall at -40 C by sizing (R-8, T1 item 5)
- **Issue #721** (closed): Locate the Cold start section by its unique heading instead of scanning Markdown blocks
- **Issue #704** (closed): Retire the unused PEX report withholding path

### 2026-12-24

- **PR #725**: feat(design): add the #514 candidate's divider cells and per-corner resume requests
- **PR #724**: feat(sim): score the mixed XD0 divider front end on the fleet
- **PR #723**: feat(sim): screen XD0 divider candidates on the DR-018 chain

### 2026-12-23

- **PR #703**: Bump Repo Skills 0.29.20 -> 0.29.29

### 2026-12-22

- **PR #720**: docs: clarify signoff gates and item 9 provenance status
- **Issue #718** (closed): Describe each offline gate once in manifests/README.md and drop the stale item 9 count
- **PR #717**: test: assert the in-section revision in the item 9 pin-boundary test
- **PR #716**: refactor: use one frequency list for lock-detector model grades
- **PR #715**: feat(sim): prepare closed-loop row-7 measurements on the sized divider
- **PR #712**: fix: merge divider frequency sweeps without the generator manifest
- **PR #711**: test: reuse the bench index reader in the item 9 fixture
- **Issue #714** (closed): Remove the second README copy from the item 9 pin test
- **Issue #713** (closed): Use one frequency list for lock-detector model grades and CSV headers
- **Issue #708** (closed): Remove the unused manifest read from the divider frequency merge
- **Issue #709** (closed): Reuse the bench index reader in the item 9 test fixture
- **PR #705**: sim: measure charge per switching pulse on the amended cp
- **PR #707**: refactor: one erc_coverage check for analog and digital ERC reports
- **PR #706**: fix: print external output paths in DR-010 collector status lines
- **Issue #699** (closed): Share common ERC coverage checks between analog and digital reports
- **Issue #700** (closed): Fix DR-010 evidence collectors exiting 1 for external output directories
- **PR #697**: test: add dump-buffer VDUMP Monte Carlo and post-layout tracking
- **PR #698**: fix: skip fenced code blocks when locating the Cold start section
- **PR #695**: fix: bind cp PEX envelopes to their committed bench netlists
- **Issue #694** (closed): Ignore fenced example headings when locating Cold start PDK pins
- **Issue #693** (closed): PEX coverage: bind nominal charge-pump results to their testbench netlists
- **PR #692**: refactor: read Cold start PDK pins through one shared reader
- **PR #688**: feat: redraw pll_cp for DR-010 Amendment 1 and refresh cp PEX evidence
- **PR #691**: test: preserve stub argument boundaries in the netlist export test
- **Issue #686** (closed): Use one Cold start PDK pin reader for staging and Item 9
- **Issue #683** (closed): layout: redraw pll_cp for the DR-010 Amendment 1 dump-buffer sizing; refresh cp LVS/ERC/PEX evidence
- **Issue #689** (closed): Preserve argument boundaries in the klt netlist test stub
- **PR #687**: feat: route netlist.sh exports through klt netlist with --klt
- **PR #684**: fix: widen cp_dumpbuf mirror loads and PMOS pair for 80 uA tracking
- **Issue #685** (closed): design/netlist.sh invokes raw xschem, which the worker host rules forbid: add a --klt netlisting mode
- **Issue #671** (closed): cp_dumpbuf: idle tracking offset exceeds the 100 mV DR-010 bound at the 80 uA trim code at mos_ss/125 C and mos_sf/125 C (RECORD-008); bounded re-sizing

### 2026-12-21

- **PR #682**: fix: relabel buffer loop-gain set points as VOUT, not VDUMP
- **PR #681**: docs: add note addendum qualifying RECORD-008's ngspice init claim
- **PR #680**: fix: match recovered addenda against tree-qualified PDK citations
- **PR #676**: docs: refresh the roadmap to 2026-12-21
- **Issue #677** (closed): characterization: RECORD-005 dataset labels the buffer loop-gain set points as VDUMP (they are VOUT)
- **Issue #678** (closed): Qualify the ngspice initialization claim in the RECORD-008 provenance
- **Issue #674** (closed): Honor tree-qualified PDK revisions in recovery addenda
- **PR #675**: feat(sim): run DR-010 dump-buffer PVT/supply grids on pinned closure
- **PR #673**: fix: validate item-9 rerun targets with the shared record-path check
- **PR #669**: fix(design): put SG13G2 lock_detector RPU body on VSS, not sub!
- **Issue #517** (closed): sim: run the owed DR-010 cp tracking dump-buffer PVT and supply grids on the batch fleet (cp-icp-trim RECORD-005 is nominal-only)
- **Issue #670** (closed): Use the shared record-path check for provenance reruns
- **Issue #667** (closed): lock_detector (SG13G2): RPU body on the floating global sub! -- the drawn rhigh cannot match under LVS
- **PR #666**: chore(signoff): promote sized divider record, restore digital rows
- **Issue #519** (closed): Refresh the divider layout, LVS and PEX for the registered modulus gate
- **PR #664**: refactor(divider): share wave-dump reader and short vector order
- **Issue #659** (closed): Share positional waveform parsing across divider diagnostics
- **Issue #309** (closed): design/sg13cmos5l: committed netlists stale vs installed PDK (mm_ok=1 missing); netlist.sh --check fails on main
- **PR #661**: feat(divider): size XD0's swallow path and match its width-variant chunks in the floorplan
- **PR #663**: docs(divider): note how RECORD-008's hot-bracket decks re-render
- **Issue #660** (closed): sim: archived r8 non-640 MHz probe decks no longer re-render byte for byte (drive_at field width)
- **PR #658**: refactor: give wave_deck caller-supplied nodes and transient window
- **PR #656**: feat(divider): size the first stage's toggle flop and verify its extraction
- **Issue #657** (closed): Render divider modulus-path probes directly through the shared waveform renderer

### 2026-12-20

- **PR #655**: feat(divider): anneal the group order and bracket the hot extracted stage
- **PR #654**: test: single-source the gate-runner golden expectations
- **PR #653**: Diagnose the divider's extracted 640 MHz loading and place it by schematic cell
- **PR #652**: feat(signoff): add the 640 MHz divider schematic-vs-PEX comparison
- **Issue #640** (closed): Define each golden gate expectation once in test_run_gates.py
- **PR #650**: fix: encode SG13CMOS5L LVS references for the klt 0.8.0 reader
- **PR #647**: signoff: regenerate divider layout, ERC and PEX evidence for the div23_cell_first repair
- **PR #649**: refactor: share the provenance-addendum grammar between both gates
- **PR #643**: fix(divider): repair the hot-corner odd-N off-by-one in the first ÷2/3 cell and re-verify all 9 corners
- **PR #642**: test: release superseded temp fixtures in LVS and DRC coverage tests
- **PR #637**: feat: re-size lock_detector for 50 MHz and record trip-band refutation
- **Issue #646** (closed): klt 0.8.0 regresses LVS match on loop_filter, vco and lock_detector in the SG13CMOS5L layout flow
- **Issue #645** (closed): Share the basic provenance-addendum parser between the two evidence gates
- **Issue #515** (closed): divider_chain divides by 126 instead of 127 at mos_tt/125 C from 640 MHz (bottom of band): isolate the stage and fix the modulus path (row 3)
- **Issue #641** (closed): Release superseded temporary GDS fixtures in LVS and DRC coverage tests
- **Issue #302** (closed): lock_detector: rework trips to be reachable at 50 MHz across full PVT without regressing 3.5-24.4 MHz (part of #296)

### 2026-12-19

- **PR #636**: sim(divider-max-frequency): diagnose hot N=127 divide-by-126 as XD0 modulus-launch setup violation
- **PR #635**: docs(spec): note DR-006's row-16 premise is superseded by DR-015
- **PR #634**: docs(spec): date row 16's GF180 miss and cite its conditional result
- **Issue #391** (closed): test_cpdiag_metrics.py is a stdlib test no workflow runs
- **Issue #524** (closed): [title redacted]
- **Issue #625** (closed): DR-006's "row 16 is fully met" premise goes stale when DR-015 demotes row 16 to open
- **Issue #632** (closed): spec: update the GF180 lock-detector comparison in porting-plan row 16
- **PR #304**: docs(spec): DR-015 lock_detector 50 MHz range, trip band, active-low LOCK
- **PR #631**: refactor: reuse one stdout lookup per row in lock-detector reducers
- **Issue #301** (closed): DR: extend f_ref to 50 MHz, state LOCK polarity and trip band for lock_detector (amends DR-005; part of #296)
- **Issue #630** (closed): Reuse stdout reads when recording lock-detector solver retries

### 2026-12-17

- **PR #628**: Bump Repo Skills 0.27.8 -> 0.29.20

### 2026-12-13

- **Issue #216** (closed): Item 9 campaign: SG13CMOS5L VCO-family provenance

### 2026-12-10

- **PR #624**: sim: land vco-decap-momcap batch rerun with inferred PDK attribution
- **Issue #316** (closed): Item 9: supersede sg13cmos5l-vco-decap-momcap provenance (child of #216)

### 2026-12-07

- **Issue #619** (closed): Share lock-detector retry deck preparation so rerun328 logs the solver settings it actually applies

### 2026-12-06

- **PR #621**: fix: report unchanged extraction decks in the second solver retry
- **Issue #580** (closed): ratify:key=ee review comments are truncated on the forge, so their later rows are unactionable

### 2026-12-05

- **PR #606**: Install Repo Skills 0.27.8
- **PR #616**: fix: write sg13g2 rc_extract capacitor rows from the batch manifest
- **PR #614**: fix: read sg13g2 schmitt and tstep CSV rows from the batch manifest
- **PR #611**: fix: resubmit errored extraction decks unchanged in batch retry
- **Issue #615** (closed): Use saved capacitor units to write the SG13G2 lock-detector RC extraction CSV
- **Issue #612** (closed): Read Schmitt and timestep CSV rows from the SG13G2 lock-detector batch manifest
- **Issue #610** (closed): Phase-zero retry stops before resubmitting an errored lock-detector extraction deck

### 2026-12-04

- **PR #609**: refactor: share batch submit() across lock-detector batch drivers
- **Issue #607** (closed): Share the batch submission function across the three SG13CMOS5L lock-detector drivers

### 2026-12-03

- **PR #604**: fix: route rerun328 lock-detector decks through one template lookup
- **PR #602**: refactor: share item 9 provenance test fixtures so each test runs once
- **Issue #603** (closed): Use one template lookup for the lock-detector RECORD-010 rerun
- **Issue #601** (closed): Run each item 9 provenance test once by sharing fixtures without inheriting tests
- **Issue #577** (closed): create-issue.sh is dead on loom-worker hosts: config-resolver.sh passes the 208KB defaults.json as one jq argv entry, exceeding Linux MAX_ARG_STRLEN (128KB)

### 2026-12-02

- **PR #598**: refactor: consolidate closed-loop proposal diagnostic drivers
- **Issue #597** (closed): Consolidate the three duplicated closed-loop proposal diagnostic drivers and reuse cpdiag_metrics.lock_trace

### 2026-12-01

- **PR #594**: refactor: collapse the two divider-repair testbench drivers onto sim/tools/divider-repair-run.sh
- **Issue #593** (closed): Consolidate the duplicated divider-repair testbench run.sh drivers into sim/tools/
- **PR #591**: fix: submit the PVT and ripple units as separate batch-sets in run_pvt.sh
- **PR #590**: chore: inventory vco-period-jitter test_extract.py in item-10
- **PR #589**: refactor: unify vco period-jitter campaign emit and extract plumbing
- **Issue #588** (closed): vco-period-jitter test_extract.py is not in the item-10 inventory: run_gates.py, pnpm test and the signoff records job never run it
- **Issue #587** (closed): run_pvt.sh step 4 feeds the whole grid report to extract.py ripple, which refuses every pvt-kind member
- **Issue #586** (closed): Simplify vco-period-jitter gen_campaign.py and extract.py: remove dead ripple emit path, unused constants, and duplicated calibration/report plumbing
- **PR #584**: docs: drop stale pass count from layout-tests workflow header
- **Issue #583** (closed): Remove the stale pass count from the layout test workflow header

### 2026-11-30

- **PR #582**: refactor: remove dead DRAWABLE_KINDS, Builder.write, origins local
- **Issue #581** (closed): Remove dead DRAWABLE_KINDS, Builder.write, and unused probe placement read in SG13CMOS5L layout modules
- **Issue #576** (closed): Guide docs tick hand-renders the WORK_PLAN plan-body region and appends prose to the machine receipt line, making the Judge docs-only fast path unreachable

### 2026-11-25

- **PR #558**: chore: remove inert artifact-store writer and record evidence-storage decision
- **Issue #563** (closed): WORK_PLAN generated region drops hold status: 4 of 6 "Important" items are held but render as actionable
- **Issue #416** (closed): Artifact-store writer from #278 is inert: zero manifests in 3 weeks while 75.7 MB of raw evidence went to git
- **PR #549**: chore(loom): resync installed Loom to v0.20.20
- **Issue #543** (closed): Guide hand-edits the WORK_PLAN.md generated region instead of running render_plan_body; installed guide.md predates the upstream splice/provenance guards

### 2026-11-24

- **PR #567**: refactor: return only the error list from check_hash_bound
- **PR #566**: sim: land #518 seeded-campaign machinery, per-op fleet calibration; park the grid on the runner re-bake
- **PR #564**: refactor(manifests): one envelope-open and hash-bound check for all four gates
- **Issue #565** (closed): manifests/_common.py: check_hash_bound's recorded-hash return is unused while ERC/PEX recompute it
- **Issue #410** (closed): Deduplicate the manifests/ gate envelope checks: four spellings of hash-bound-to-adjacent-GDS, plus one unexercised fallback
- **PR #560**: fix: fail closed on .noise/.ac frequency join loss in VCO jitter extractor
- **Issue #559** (closed): sim: vco-period-jitter extractor still drops .noise rows whose .ac frequency is absent or zero, without a diagnostic
- **PR #555**: fix: fail extract on unparseable trip point and commit per-device noise rows
- **PR #554**: docs: measure item-10 envelope merge exposure and record decision
- **Issue #553** (closed): sim: two evidence-hygiene gaps in the vco-period-jitter extractor (silent trip-point fallback; per-device noise split not committed)

### 2026-11-23

- **PR #557**: refactor: route remaining pinned-PDK closure and resolver copies through stage_pinned_pdk
- **Issue #556** (closed): Consolidate the three remaining pinned-PDK model-closure and resolver copies into sim/tools/stage_pinned_pdk.py
- **PR #552**: docs: cite RECORD-003's 16/17-corner PVT lock in ROADMAP, narrow item 4 to the ss/125C divider miscount
- **Issue #551** (closed): docs: ROADMAP.md lines 38/72/74 still cite #516 as unmeasured now that RECORD-003 is on main
- **PR #548**: docs: cite RECORD-003 PVT lock in chipalooza proposal
- **Issue #547** (closed): docs: three chipalooza 'PVT campaign tracked in #516' passages are stale now that RECORD-003 is on main
- **PR #546**: docs: record RECORD-003's 16/17-corner PVT lock in R-2 and manifests
- **PR #545**: sim: consolidate pinned-PDK deck staging into sim/tools/stage_pinned_pdk.py
- **Issue #544** (closed): Consolidate the four per-bench copies of pinned-PDK model and OSDI deck staging into sim/tools
- **PR #542**: refactor: collapse lock-detector run_rerun256.sh into an OUT_TAG wrapper
- **Issue #541** (closed): WORK_PLAN 'In Progress' section omitted a loom:building issue (#398) that predated generation by 2h36m
- **PR #539**: sim: ignore .klt/ scratch caches and annotate the rerun-324 klt cache as not evidence
- **PR #533**: sim(closed-loop-real-divider): RECORD-003 PVT campaign — 19/20 dual-lock, ss/125C fails in the divider
- **Issue #531** (closed): docs: R-2 evidence paragraph and manifests/README 'does not acquire' sentence still describe RECORD-001
- **PR #523**: sim: transient-noise period-jitter method bench for the free-running vco (steps 1-3; campaign parked on klayout-tools#5772)
- **Issue #516** (closed): sim: closed-loop PVT campaign on the real blocks at the divider-compatible operating point (lock, static phase error, per-domain current; rows 7, 11, 16, R-2)
- **Issue #398** (closed): Gitignore .klt/ and annotate committed rerun-324 klt scratch cache as non-evidence
- **Issue #384** (closed): Collapse run_rerun256.sh (921-line copy of the lock-detector run.sh, one functional line differs) into a thin wrapper
- **Issue #396** (closed): Collapse run_rerun256.sh into a run.sh output-suffix knob: 906 duplicated lines, one line of real difference

### 2026-11-22

- **PR #535**: docs(chipalooza): disclose the DR-010 cp delta and drop single-axis attribution in the RECORD-002 update notes
- **PR #532**: docs(chipalooza): qualify the remaining two 'does not acquire' passages per RECORD-002
- **Issue #534** (closed): docs: three chipalooza RECORD-002 notes say 'the same N = 64 loop' and attribute the lock to the operating point; RECORD-002 discloses a cp delta and declines that attribution
- **Issue #530** (closed): docs: two more pre-RECORD-002 'does not acquire' passages in the chipalooza proposal (:316 sign-off row, :429 unmet list)

### 2026-11-21

- **PR #528**: docs: restate the real-divider nominal lock per RECORD-002 in ROADMAP, chipalooza and spec row 7
- **Issue #525** (closed): docs: three more 'real-divider loop does not acquire' texts outside #521's scope (ROADMAP, chipalooza proposal, spec row-7 evidence cell)
- **PR #522**: docs: cite RECORD-002's nominal real-divider lock in the R-2, manifests and sim README passages
- **Issue #521** (closed): docs: refresh the stale 'loop does not acquire' texts that RECORD-002/#516 supersede (R-2 paragraph, manifests README, sim README bench row

### 2026-11-18

- **PR #510**: manifests: attest scripts/run_gates.py in item-10's hygiene inventory
- **Issue #507** (closed): Decide whether scripts/run_gates.py belongs in item-10's hygiene list (the osdi-arch gate's invocation left an attested file in #503)
- **PR #508**: docs: complete the item-10 audit-command enumeration (24 checks, was 22)
- **Issue #506** (closed): manifests/README.md: the item-10 "Twenty-four audit commands" enumeration lists only 22
- **PR #505**: ci: single-source the item-10 gate list — signoff.yml runs run_gates.py
- **Issue #503** (closed): Single-source the item-10 gate list: signoff.yml and the item-10 inventory share one list

### 2026-11-17

- **PR #501**: sim: report an unresolved stdout as NOT COLLECTED, not a measured NA
- **PR #500**: manifests: attest artifact-manifests.yml in item-10's hygiene inventory
- **Issue #498** (closed): manifests/README.md item-10 defers the artifact-manifests.yml hygiene gap to "its own issue" that was never filed
- **PR #497**: ci: drop the xschem banner exclusion from the netlist drift gate
- **PR #496**: manifests: attest the xschem pin script in item-10's hygiene inventory
- **Issue #495** (closed): item-10 hygiene inventory does not cover .github/scripts/install-xschem, so the xschem pin is no longer hash-attested
- **Issue #494** (closed): netlist gate: the `-I'^* xschem XSCHEM V'` banner exclusion is redundant once the gate is pinned to 3.4.7
- **Issue #453** (closed): sim: the 125 C VCO collector's NA diagnostic reports a missing stdout file as "no per1 line"
- **Issue #117** (closed): renovate.json5: drop invalid 'uv' matchManagers entry and deprecated fetchReleaseNotes key
- **PR #491**: ci: install fleet-pinned xschem 3.4.7 in the netlist gate
- **Issue #490** (closed): xschem pin migration: migrate sg13g2-pll to the fleet 3.4.7
- **PR #489**: docs: state only measured facts for the osdi-arch TAIL reason in run_gates.py
- **PR #375**: sim: supersede loop-bandwidth-pm RECORD-001/002/002-r1 with batch-fleet reruns
- **Issue #488** (closed): ci: consider widening the signoff inventory parity gate to require the bash osdi-arch gate (klt attest proven capable)
- **Issue #486** (closed): ci: run_gates.py's TAIL reason asserts `klt signoff --attest` cannot attest a non-python3 argv — unmeasured
- **PR #485**: run_gates: mirror signoff.yml's bash osdi-arch self-test via a TAIL entry
- **PR #482**: ci: run check-osdi-arch.sh self-test in signoff workflow
- **Issue #483** (closed): ci: run_gates.py's local/CI mirror invariant covers python3 gates only — the new bash self-test is outside it
- **Issue #464** (closed): ci: check-osdi-arch.sh --self-test (27 assertions) is not run by any workflow
- **Issue #319** (closed): Item 9 campaign (#214 part 1/3): supersede loop-bandwidth-pm RECORD-001/002/002b
- **PR #481**: feat: gate docs/ROADMAP.md's accounting sentence against the spec Row table
- **PR #480**: docs: annotate landed postlayout-pex-pvt reruns and past-tense the #221 gate bullet in provenance-migration.md
- **PR #475**: fix: strip unquoted inline comments before scanning signoff.yml gates
- **Issue #466** (closed): check_signoff_inventory_parity.py: an *inline* trailing comment containing python3 still produces a false FAIL
- **Issue #449** (closed): docs: gate docs/ROADMAP.md's spec-accounting figures against spec/target-spec.md §Accounting
- **Issue #447** (closed): Two residual stale statements in sim/provenance-migration.md left by #429's nine-site scope

### 2026-11-16

- **PR #476**: fix: classify python3 value flags (-X, -W, --check-hash-based-pycs) by arity in run_gates script_token
- **Issue #470** (closed): run_gates.py: script_token() drops the gate file after a value-taking interpreter flag (-X/-W), silently excluding such a gate from `--tests`
- **PR #472**: fix(sim): disclose pfd-input-threshold's never-applied res_corner column
- **PR #471**: docs: cite the landed NWell-rule PRs in the sg13cmos5l friction row
- **PR #467**: fix: reject non-plain PEX_SNAP_SUBDIR values in run-pex.sh
- **PR #441**: build: derive package.json's stdlib gate chains from item-10.json
- **PR #465**: fix: guard accounting status row width in check_accounting
- **PR #469**: docs: correct ROADMAP decision-record count to sixteen
- **Issue #454** (closed): sim: pfd-input-threshold publishes a res_corner column its decks never apply
- **Issue #460** (closed): Friction table cites klayout-tools#3573 (closed not_planned) as the source of the NW.c/d/e/f rules; name the landed PRs
- **Issue #458** (closed): run-pex.sh: PEX_SNAP_SUBDIR="." (or "..") still reaches the subset in-place roll-up the #438 guard blocks
- **Issue #393** (closed): Nothing guards package.json's stdlib gate chain against drift from .github/workflows/
- **Issue #462** (closed): run_gates.py pin test: retire the one-shot pre-rewrite snapshot when the next gate lands
- **Issue #457** (closed): check_spec_citations.py: check_accounting() raises IndexError instead of a clean error on a short §Accounting table row
- **Issue #456** (closed): docs/ROADMAP.md:42 says "fifteen decision records" but there are sixteen DR-*.md files
- **PR #463**: spec: name row 6/6a, row 16 and R-2's row 2-derived figures in R-13
- **PR #461**: fix: stop the backslash-continuation join at a shell comment line
- **PR #455**: docs: correct closed klayout-tools#3012/#2726 gap status to the 0.8.0 pin
- **PR #452**: sim: resolve flat <id>.out stdout layout in the 125C acquisition collector
- **PR #451**: sim: send check-osdi-arch.sh usage() to stderr and add retired-flag self-test guard
- **PR #450**: fix: hard-fail PEX_BLOCKS without PEX_SNAP_SUBDIR in run-pex.sh
- **PR #448**: spec: reconcile Accounting total to 18 rows and gate it
- **PR #446**: bench: pfd REF-input switching thresholds across the row-2 operating box
- **PR #445**: docs: mark closed klt#2727/#221/#139 blockers resolved in provenance-migration
- **PR #430**: refactor: dedupe the two layout-flow drivers onto layout/bin/layout-flow.sh, fix the cross-flow -dirty record-id stamp
- **Issue #444** (closed): spec: rows 6/6a and 16 still derive their figures from row 2's union range — name them in R-13
- **Issue #439** (closed): sim: RECORD-015's offline reproduce path for the 125 C VCO CSV needs a layout the committed raw files do not have
- **Issue #438** (closed): run-pex.sh: PEX_BLOCKS without PEX_SNAP_SUBDIR truncates the committed snapshot roll-up
- **Issue #436** (closed): check_signoff_inventory_parity.py: a comment line joined by a \-continuation can produce a false FAIL
- **Issue #432** (closed): Correct stale klayout-tools#3012 / #2726 'open' status in sg13cmos5l README, manifests/README.md and challenge-6 proposal
- **Issue #429** (closed): Correct stale klayout-tools#2727 'open/blocking' status in provenance-migration.md and characterization/SUMMARY.md
- **Issue #419** (closed): check-osdi-arch.sh: usage() prints the USAGE block to stdout, blocking an rc-only self-test guard for retired flags
- **Issue #415** (closed): Dedupe the two layout-flow drivers onto a shared lib (28 of 33 lines identical), and fix the cross-flow -dirty stamp they both carry
- **Issue #407** (closed): spec: target-spec.md Accounting says "17 rows" but its own status table lists 18
- **Issue #403** (closed): sim: reference-input switching-threshold bench for pfd (target-spec R-5)

### 2026-11-15

- **PR #443**: sim: remove dead klt() submit helper and stale transport claims from sg13g2 run_batch
- **PR #440**: spec: restate row 2's f_ref window as the PVT intersection (DR-014)
- **PR #437**: sim: bound divider_chain max exact-N input frequency per corner (880-1328 MHz, N=64)
- **PR #434**: fix: cite klayout-tools#1962 as the live block-routing gap in the cmos5l record renderer
- **PR #433**: fix: see backslash-continued and -X/-W-flagged python3 gates in signoff parity parser
- **PR #428**: sim: lock the real-divider loop at a divider-compatible operating point (RECORD-002)
- **Issue #426** (closed): spec: row 2's f_ref window is a corner union on a worst-case row — supersede DR-005's derivation (found by the band-11 125 C shortfall)
- **Issue #414** (closed): Remove the dead klt() transport from the sg13g2 lock-detector-window batch driver
- **Issue #409** (closed): check_signoff_inventory_parity.py misses backtick-continued and -X-flagged python3 gates (false pass)
- **Issue #402** (closed): sim: divider_chain maximum input frequency per corner (the untracked "Divider speed evidence" gap)
- **Issue #401** (closed): sim: real-divider closed loop at a VCO frequency inside the divider's measured exact-N range
- **Issue #397** (closed): render-pll-cmos5l-record.py still blames klayout-tools#1467 for the block-routing gap, which closed upstream and is fixed at this pin (the live gap is #1962)
- **PR #424**: docs: mark klayout-tools #1157/#2145/#2355 closed at the 0.8.0 pin
- **PR #423**: layout: retire the mom_cap lift/splice workaround for klayout-tools#2327
- **PR #427**: sim: 125C non-acquisition is the vco band-11 range ceiling; seeded mm_p12 negative control reads detected at both yield limit sets
- **PR #435**: pex: re-extract lock_detector from the post-#136 GDS, add its klt pex envelope, re-measure on batch
- **PR #425**: docs: align manifests item 6 / item 8 and summary gap rows with RECORD-011, DR-013 and open trackers
- **PR #413**: fix: derive the record's second-routing-plane sentence from its own probe
- **Issue #422** (closed): Correct stale 'open' status for klayout-tools#1157/#2145/#2355: all closed and fixed at the 0.8.0 pin
- **Issue #421** (closed): Retire the klayout-tools#2327 lift/splice workaround in mom_cap_reference: the gap closed and is at this repo's pin
- **Issue #389** (closed): sim: the closed-loop proposal deck does not acquire lock at 125 C, and the cp mismatch campaign still has no negative control (follow-ups from #385)
- **Issue #412** (closed): Verify epic #6 deliverable before closing: tracker reads 14/22 T1 items met, tier null
- **Issue #157** (closed): pex: re-extract lock_detector from the post-#136 GDS and run klt pex (withheld from T1 item 7 in #152)
- **Issue #404** (closed): docs: bring manifests/README.md item 6 and item 8 text and the summary gap table in line with DR-013 and closed trackers
- **Issue #381** (closed): render-pll-cmos5l-record.py asserts the second routing plane "cannot be selected" regardless of the two-layer probe result
- **PR #408**: refactor(manifests): share the record resolver, sha256_file and JSON loader across the four signoff gates
- **Issue #405** (closed): Deduplicate manifests/ gate helpers: one record resolver, one sha256_file, one JSON loader

### 2026-11-14

- **PR #399**: ci: guard item-10's checks inventory against signoff.yml gate drift
- **PR #418**: refactor: drop check-osdi-arch.sh --warn-only, the blanket exit-0 downgrade
- **Issue #395** (closed): item-10 hygiene inventory's `checks` list has drifted from signoff.yml's actual gate set (5 gates missing)
- **Issue #417** (closed): render-pll-cmos5l-record.py: a two-layer attempt with both an error and a nonzero routed count renders a bullet and a paragraph that contradict each other
- **Issue #406** (closed): Remove check-osdi-arch.sh --warn-only: a never-called flag that downgrades a known-unloadable deck to exit 0
- **Issue #411** (closed): Remove the dead klt() transport and consolidate the duplicated klt-sim deck-list machinery in the two lock-detector-window batch drivers
- **PR #400**: docs: roadmap as of 2026-11-13
- **PR #394**: ci: gate the two testbench metric-extraction self-tests
- **PR #377**: refactor: split the SG13CMOS5L record renderer into per-section helpers
- **Issue #376** (closed): Split render-pll-cmos5l-record.py's 525-line main() into testable section renderers
- **PR #392**: build: run the repo's stdlib test and check gates from package.json
- **Issue #388** (closed): Wire package.json test/check:ci to the real checks: the stubs exit 0 without running anything

### 2026-11-13

- **PR #390**: sim+spec: measure the cp mismatch-to-phase-error gain on the DR-010 cp and retire the +/-3.5% screening limit
- **Issue #385** (closed): spec+sim: re-measure the cp mismatch-to-phase-error gain on the DR-010 cp and propose a cp mismatch limit (T1 item 6 follow-up to #178)
- **PR #387**: feat(probes): tally each gen-compose attempt's own Metal1/Via1/Metal2 shapes
- **Issue #383** (closed): Measure whether the two-layer gen-compose route draws on a second metal (klayout-tools#1474 no longer rejects 'metal2')
- **PR #386**: sim: run the cp mismatch Monte Carlo campaign and wire T1 item 6
- **Issue #178** (closed): sim: Monte Carlo bench for cp up/dn mirror mismatch with klt yield report (T1 item 6)
- **PR #382**: docs: cite the LATEST record for cp's gen-compose probe figures
- **Issue #379** (closed): Stale `cp` block counts quoted in cmos5l layout prose (8 groups / 14 devices vs 13 / 28 in the latest record)
- **PR #378**: refactor: move the klt-gen capability probes into cmos5l_probes.py
- **Issue #372** (closed): Split the klt-gen capability probes out of pll_cmos5l_layout.py into a sibling module
- **PR #374**: sim: supersede vco-kvco-table RECORD-001 with a fleet rerun on the pinned PDK
- **Issue #318** (closed): Item 9: supersede sg13cmos5l-vco-kvco-table provenance (child of #216)
- **Issue #360** (closed): Migrate three pre-#261 layout records into the objects dedupe store (~100 MB)

### 2026-11-12

- **PR #370**: sim: rerun loop_filter momcap records on batch fleet, add superseded addenda
- **Issue #321** (closed): Item 9 campaign (#214 part 3/3): supersede loop-filter-momcap RECORD-001/002
- **Issue #215** (closed): Item 9 campaign: post-layout PEX/PVT provenance
- **PR #367**: sim: rerun RECORD-004 loop-filter and divider-chain arms on the batch fleet
- **PR #366**: sim: run retry2 tier in run_rerun328.sh and tolerate all-tier failure
- **PR #363**: sim: waveform check of retimed XFRT capture edge at 1562 MHz (RECORD-003)
- **Issue #362** (closed): divider_chain: waveform-level check of retimed capture edge at 1562 MHz (RECORD-002 Finding 4)
- **Issue #350** (closed): run_rerun328.sh does not invoke the retry2 tier its record relies on
- **Issue #326** (closed): Item 9 campaign (#215 part 4/4): supersede postlayout-pex-pvt RECORD-004 (loop filter + divider chain)
- **Issue #213** (closed): Item 9 campaign: PEX-signoff and lock-detector provenance
- **PR #361**: sim: 9-corner retime and opposite-edge retiming evidence for row-3 closure (RECORD-002)
- **Issue #189** (closed): divider_chain: size to close row 3 retiming at 1562 MHz (R-3, T1 item 5)

### 2026-11-11

- **PR #359**: sim: add 3.0/3.3/3.6 V supply-range sweep for vco, lock_detector, divider_chain
- **PR #358**: docs: reword bodyfix-pvt gap to point at RECORD-011 full-grid evidence
- **PR #357**: sim: dff_tg_hv sizing sweep vs row-3 retiming closure (partial)
- **PR #353**: sim: add SG13CMOS5L vco output-levels bench for spec row 14
- **PR #352**: sim: full-grid batch rerun of XRPU-bulk-on-VSS lock detector vs RECORD-004 (RECORD-009)
- **PR #351**: sim: batch-fleet rerun of SG13G2 lock-detector RECORD-001 with superseded addendum
- **PR #349**: sim: rerun RECORD-001 92-point lock_detector grid via klt sim batch on db36732 files
- **PR #348**: sim: rerun RECORD-002 resized lock-detector grid on batch fleet at 07e1866; superseded addendum
- **PR #347**: sim: rerun RECORD-003 pfd and lock-detector arms on the batch fleet; superseded addendum
- **PR #346**: sim: rerun postlayout-pex-pvt RECORD-002 on pinned dual-tree PDK; superseded addendum
- **PR #345**: sim: fleet rerun of vco-duty-cycle RECORD-001 grid; superseded addendum
- **PR #344**: sim: rerun pre-repair divider RECORD-001/002 on batch fleet, superseded addenda
- **PR #343**: sim: rerun RECORD-001 post-layout PEX PVT matrices on batch fleet; superseded addendum
- **PR #342**: sim: rerun RECORD-004 crowbar grid on the batch fleet at the pinned PDK revisions; superseded addendum
- **PR #341**: sim: rerun historical cp Icp-trim grids on batch fleet and supersede RECORD-001/002
- **PR #340**: sim: rerun RECORD-003 divider repair re-verification on the batch fleet; superseded addendum
- **PR #338**: sim: re-measure SG13G2 divider repair opconv/hold/func on batch fleet; superseded addendum
- **PR #337**: sim: rerun RECORD-003 schmitt_rewire grid on batch fleet with pinned provenance
- **PR #333**: sim: rerun sg13g2 VCO Kvco table on batch fleet, supersede RECORD-001
- **Issue #355** (closed): Follow-on from PR #352: refresh stale text in RECORD-011 and sources.json bodyfix-pvt gap
- **Issue #331** (closed): sim: rerun lock-detector-window RECORD-004-crowbar-current-mitigation on batch fleet (provenance migration)
- **Issue #329** (closed): sim: rerun lock-detector-window RECORD-003-hysteresis-fix on batch fleet (provenance migration)
- **Issue #328** (closed): sim: rerun lock-detector-window RECORD-002-resized-window-hysteresis-chatter on batch fleet (provenance migration)
- **Issue #327** (closed): sim: rerun lock-detector-window RECORD-001-window-hysteresis-chatter on batch fleet (provenance migration)
- **Issue #325** (closed): Item 9 campaign (#215 part 3/4): supersede postlayout-pex-pvt RECORD-003 (PFD + lock detector)
- **Issue #324** (closed): Item 9 campaign (#215 part 2/4): supersede postlayout-pex-pvt RECORD-002 (floorplan-aware VCO route)
- **Issue #323** (closed): Item 9 campaign (#215 part 1/4): supersede postlayout-pex-pvt RECORD-001 (VCO + CP)
- **Issue #317** (closed): Item 9: supersede sg13cmos5l-vco-duty-cycle provenance (child of #216)
- **Issue #257** (closed): Item 9 (#213 child): supersede lock-detector-window RECORD-001..004 (historical grids; needs batch route)
- **Issue #237** (closed): Item 9: supersede SG13G2 VCO Kvco RECORD-001
- **Issue #236** (closed): Item 9: supersede SG13G2 lock detector RECORD-001
- **Issue #235** (closed): Item 9: supersede SG13G2 divider repair RECORD-001
- **Issue #233** (closed): Item 9 campaign (#212 part 4/4): supersede divider-nrange-retiming RECORD-003 (repaired divider re-verification)
- **Issue #232** (closed): Item 9 campaign (#212 part 3/4): supersede divider-nrange-retiming RECORD-001/002 (pre-repair divider)
- **Issue #230** (closed): Item 9 campaign (#212 part 1/4): supersede cp-icp-trim RECORD-001/002 (historical Icp-trim grids)
- **Issue #190** (closed): sim: SG13CMOS5L vco output-levels bench for spec row 14 (T1 item 5)
- **Issue #187** (closed): sim: supply-range 3.0/3.3/3.6 V sweep beyond cp for spec row 18 (T1 item 5)
- **Issue #139** (closed): sim: run the owed full-PVT lock_detector grid for the #136 bodyfix DUT (RECORD-005 is nominal-only)
- **PR #336**: sim: add klt sim batch deck-list driver for the lock_detector grid
- **Issue #322** (closed): sim: batch-request driver for the sg13cmos5l lock_detector full grid (klt sim route)

### 2026-11-10

- **PR #313**: docs(spec): state row 14 output swing as single-ended per node, add DR-011
- **Issue #312** (closed): spec: state clock output swing and load for a downstream TX mux
- **PR #308**: docs(design): annotate LOCK opin as active-low in lock_detector schematics
- **Issue #307** (closed): lock_detector: add (active-low) note to source schematic LOCK pin

### 2026-11-06

- **PR #298**: test: add static pfd reset-chain parity guard
- **Issue #297** (closed): Add a static netlist guard for pfd reset-chain parity in both committed pfd netlists

