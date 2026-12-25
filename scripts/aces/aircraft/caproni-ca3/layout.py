"""Where each face of the Caproni Ca.3's wings and hull lies on their two sheets, for finishes.py, which lays them out,
and paint.py, which paints them. Positions are the OBJ's: x toward the nose, then up, then toward the left wing, metres."""
import numpy as np

G = 8
SIZE = 4096

# --- the wings' sheet ---------------------------------------------------------------------------------------------------
SCALE = 330.0
CHORD = int(2.44 * SCALE)                        # a wing with its aileron, from x 0.22 to 2.66
STATION = 0.22
WING_ROWS = ('upper-top', 'upper-under', 'lower-top', 'lower-under-left', 'lower-under-right')
WING_TOP = {name: G + i * (CHORD + G) for i, name in enumerate(WING_ROWS)}

# --- the hull's sheet: each chart's left edge, its top, its width and height in texels -----------------------------------
HS = 400.0
m = lambda metres: int(round(metres * HS))
ROWS = np.concatenate(([G], G + np.cumsum([m(0.98) + G, m(0.65) + G, m(0.65) + G, m(0.72) + G, m(0.72) + G, m(0.62) + G,
                                           m(0.62) + G, m(1.68) + G])))
CHARTS = {
    'nacelle-side': (G, ROWS[0], m(5.3), m(0.98)), 'nacelle-front': (2200, ROWS[0], m(1.3), m(0.98)),
    'nacelle-back': (2760, ROWS[0], m(1.3), m(0.98)), 'boom-end': (3320, ROWS[0], m(0.62), m(0.72)),
    'nacelle-top': (G, ROWS[1], m(5.3), m(0.65)), 'nacelle-under': (G, ROWS[2], m(5.3), m(0.65)),
    'boom-outer': (G, ROWS[3], m(7.1), m(0.72)), 'boom-inner': (G, ROWS[4], m(7.1), m(0.72)),
    'boom-top': (G, ROWS[5], m(7.1), m(0.62)), 'boom-under': (G, ROWS[6], m(7.1), m(0.62)),
    'tail-top': (G, ROWS[7], m(4.0), m(1.68)), 'tail-under': (1700, ROWS[7], m(4.0), m(1.68)),
    'rudder': (G, ROWS[8], m(2.3), m(1.31)), 'cover': (1000, ROWS[8], m(0.6), m(0.6)),
    # the nacelle's starboard side, apart from its port ('nacelle-side'), so that lettering reads on both
    'nacelle-starboard': (1300, ROWS[8], m(5.3), m(0.98)),
}
NACELLE = (-0.27, -0.64)                         # the nacelle's charts begin here: along, up
BOOM = (-4.35, -0.64, 1.77)                      # the booms': along, up, out
TAIL = -5.24
RUDDER = (-5.93, 0.13)

BLADE = (1.17, 0.26)                             # a blade's length and its width, in metres, across 2048 by 512
