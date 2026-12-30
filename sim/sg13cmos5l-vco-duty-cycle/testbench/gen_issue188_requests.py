#!/usr/bin/env python3
"""Render the RECORD-003 grid (#188, XBUF1 P=8.5u) as a `klt sim` deck-list request.

    python3 -I gen_issue188_requests.py OUTDIR

Writes OUTDIR/request.json, OUTDIR/decks/<id>.sp (308 decks: the 300-point
grid of run.sh plus its 8 timestep-convergence points), OUTDIR/decks/vco_open.spice
(the XCDECAP-stripped copy of the frozen snapshot, same derivation as
run.sh) and OUTDIR/decks.sha256.csv.  Decks are the original
tb_vco_duty.sp.tmpl with the substitutions run.sh makes; the only changes
are PDK-relative ($PDK_ROOT, expanded by the fleet runner) library paths and
a `.control` block of `pre_osdi` lines after the title (run.sh's
.spiceinit has no deck-list equivalent).  Submit with:

    klt sim OUTDIR/request.json --backend batch --wait-for-capacity 600 -o RESULTS
"""

import runpy
import sys
from pathlib import Path


if __name__ == "__main__":
    replay = runpy.run_path(str(Path(__file__).resolve().with_name("duty_cycle_replay.py")))
    replay["generate_requests"]("vco_issue188.spice", Path(sys.argv[1]))
