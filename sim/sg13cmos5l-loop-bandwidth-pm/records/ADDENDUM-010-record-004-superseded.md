# ADDENDUM-010: band 00 low-interval fine-trim rerun

The original 11 µA claim passed at all three corners. The rerun passes
both limits only at the typical corner on the staged broker models.
The original arm64 macOS environment was not reproduced.

ADDENDUM-FOR: sg13cmos5l-loop-bandwidth-pm/records/RECORD-004-issue79-close-band00-low-fref4p5-pm-gap.md
ADDENDUM-KIND: superseded
ADDENDUM-SHA256: 372d1e4c99234dfa7357c6e608b95d6dc130461109f58a0400465d997785f060
ADDENDUM-RERUN: sg13cmos5l-loop-bandwidth-pm/records/RECORD-015-issue79-close-gap-rerun.md
ADDENDUM-EVIDENCE: Batch probe klt-sim-6ccf414a19e7 followed by grid klt-sim-8682d469bfe8. Fast PM is 44.345° (45° floor) and slow crossover is 451.931 kHz (450 kHz ceiling) at the original operating points.
