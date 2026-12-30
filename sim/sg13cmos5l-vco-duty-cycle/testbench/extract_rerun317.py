#!/usr/bin/env python3
"""Turn a `klt sim` deck-list report directory (RECORD-002 rerun, #317) into
the two CSVs run.sh writes, byte-compatible in schema and number formatting.

    python3 -I extract_rerun317.py FLEET_OUTDIR DECKS_SHA256_CSV OUT_RESULTS OUT_TSTEP

Extraction is run.sh's own extract.py logic applied to each unit's
stdout.bin.  The shipped deck lists are in decks.sha256.csv (id order).
"""

import runpy
import sys
from pathlib import Path


if __name__ == "__main__":
    replay = runpy.run_path(str(Path(__file__).resolve().with_name("duty_cycle_replay.py")))
    replay["extract_results"](*map(Path, sys.argv[1:5]))
