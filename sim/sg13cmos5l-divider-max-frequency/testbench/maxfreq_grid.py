"""The requested coarse frequency grid for the divider campaign."""

COARSE_STEP_MHZ = 64
COARSE_MHZ = tuple(range(640, 1537, COARSE_STEP_MHZ)) + (1562,)
BOTTOM_MHZ, TOP_MHZ = COARSE_MHZ[0], COARSE_MHZ[-1]
