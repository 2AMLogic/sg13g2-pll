"""The requested coarse and refinement frequencies for the divider campaign."""

COARSE_STEP_MHZ = 64
COARSE_MHZ = tuple(range(640, 1537, COARSE_STEP_MHZ)) + (1562,)
BOTTOM_MHZ, TOP_MHZ = COARSE_MHZ[0], COARSE_MHZ[-1]
REFINE_STEP_MHZ = 16.0


def refine_frequencies(lo, hi):
    """Interior points of a two-sided bracket, in MHz."""
    if lo is None or hi is None:
        return
    freq = lo + REFINE_STEP_MHZ
    while freq < hi - 1e-9:
        yield round(freq, 3)
        freq += REFINE_STEP_MHZ


def comparison_refinements(exact, failures, missing):
    """Refine every observed change of verdict between measured coarse points."""
    measured = sorted(exact | failures)
    pending = set()
    for lo, hi in zip(measured, measured[1:]):
        if (lo in exact) == (hi in exact):
            continue
        if any(lo < f < hi for f in missing if f in COARSE_MHZ):
            continue
        pending.update(refine_frequencies(lo, hi))
    # Earlier issued refinements below the first observed failure must return
    # even if a subsequent measurement has narrowed the apparent boundary.
    if failures:
        pending.update(f for f in missing if f < min(failures) and f not in COARSE_MHZ)
    return sorted(pending)
