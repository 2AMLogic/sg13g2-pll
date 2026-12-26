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
