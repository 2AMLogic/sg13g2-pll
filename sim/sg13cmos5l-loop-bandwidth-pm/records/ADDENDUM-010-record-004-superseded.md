# ADDENDUM-010: band 00 low-interval fine-trim rerun

The original 11 µA claim passed at all three corners. The rerun on the
cold-start resistor cards passes all three and reproduces the original
figures. The original arm64 macOS environment was not reproduced.

ADDENDUM-FOR: sg13cmos5l-loop-bandwidth-pm/records/RECORD-004-issue79-close-band00-low-fref4p5-pm-gap.md
ADDENDUM-KIND: superseded
ADDENDUM-SHA256: 372d1e4c99234dfa7357c6e608b95d6dc130461109f58a0400465d997785f060
ADDENDUM-RERUN: sg13cmos5l-loop-bandwidth-pm/records/RECORD-015-issue79-close-gap-rerun.md
ADDENDUM-EVIDENCE: Batch probe klt-sim-9c9936562bf6 followed by grid klt-sim-115ade96ec77. Fast PM is 45.592° (45° floor) and slow crossover is 435.243 kHz (450 kHz ceiling) at the original operating points.
