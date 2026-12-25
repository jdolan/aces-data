"""The Halberstadt D.III's liveries, over the clean skins of its conversion, a plain machine of the Fliegertruppe.
See aclivery.py; acdetail.py paints and wears them.

- althaus: Lt. Ernst Freiherr von Althaus of Jasta 4, late 1916. His fuselage was one dark brown, with a yellow
  "A" on each side aft of the cross's white field, and the rudder's cross stood on a white octagon. The livery
  repaints the fuselage's skin alone: its camouflage, the fuselage's, the rudder's and the top of the elevator's
  (the aircraft has no fin or tailplane), becomes the brown, and the pale blue beneath stays, as the wings do.
  The cowl's panels take the brown in a material of their own (SWAPS).
  The letter is drawn as an outline of this recipe's own, a roman capital, and it and the octagon from each
  texel's place on the model: nothing of them is in the clean skin, so nothing of them lies under the default."""
import numpy as np

AIRCRAFT = 'halberstadt-d3'

YELLOW = np.array((236, 204, 60), np.float32) / 255
WHITE = np.array((230, 228, 220), np.float32) / 255             # the conversion's white, the crosses' fields
# Althaus's dark brown: a grey umber, as his profile is painted, which the sun warms. The conversion's
# cowl-althaus (convert.py's PAINTS) is the same paint.
BROWN = (70, 62, 58)

# The rudder's cross, in the OBJ's axes: its middle, and half the white octagon about it across its flats. The
# cross is 0.36 m by 0.42 m, and the rudder ends 0.03 m aft of the octagon.
RUDDER_CROSS, OCTAGON = (-3.24, 0.795), 0.25

# The letter, in the OBJ's axes (x toward the nose, y up), on each flank: the fuselage cross's white field ends
# at x -0.756, and the flank there runs from y -0.03 to 0.435. As tall as the cross (0.40 m) less a little.
LETTER_X, LETTER_Y, LETTER_HEIGHT = -1.10, 0.015, 0.36
# A texel of the fuselage's skin on the model, in metres: the width of the letter's antialiased edge.
TEXEL = 0.0026

# A roman capital A as convex pieces, each a polygon counter-clockwise in (u, v): u to the right as it is read,
# v up, the capital 1 tall and its foot at v 0. The left stroke is thin and the right thick, as a pen draws them.
A = [
    [(-0.38, 0.0), (-0.29, 0.0), (-0.01, 1.0), (-0.10, 1.0)],       # the thin stroke
    [(0.23, 0.0), (0.42, 0.0), (0.09, 1.0), (-0.10, 1.0)],          # the thick stroke
    [(-0.25, 0.30), (0.20, 0.30), (0.20, 0.37), (-0.25, 0.37)],     # the bar
    [(-0.50, 0.0), (-0.17, 0.0), (-0.17, 0.06), (-0.50, 0.06)],     # the feet
    [(0.11, 0.0), (0.54, 0.0), (0.54, 0.06), (0.11, 0.06)],
]


def inside(u, v, pieces):
    """How far inside the pieces' union each place (u, v) lies, negative outside: within a convex piece, the
    least of its distances from its edges."""
    best = np.full(u.shape, -np.inf, np.float32)
    for piece in pieces:
        d = np.full(u.shape, np.inf, np.float32)
        for (u0, v0), (u1, v1) in zip(piece, piece[1:] + piece[:1]):
            du, dv = u1 - u0, v1 - v0
            d = np.minimum(d, ((u - u0) * -dv + (v - v0) * du) / np.hypot(du, dv))
        best = np.maximum(best, d)
    return best


def letter(pieces, x, y, height):
    """A letter drawn on each flank of the fuselage as seen from that side, its foot's middle at (x, y) and
    `height` metres tall, to be read from either side: the nose is to the left of who reads the left flank, and
    to the right of who reads the right."""
    def draw(P, N):
        side = np.sign(np.nan_to_num(N['z']))
        u = np.nan_to_num(-side * (P['x'] - x) / height, nan=9.0)
        v = np.nan_to_num((P['y'] - y) / height, nan=9.0)
        near = (np.abs(u) < 0.7) & (v > -0.1) & (v < 1.1) & (np.abs(np.nan_to_num(N['z'])) > 0.5)
        cover = np.zeros(u.shape, np.float32)
        cover[near] = np.clip(0.5 + inside(u[near], v[near], pieces) * height / TEXEL, 0, 1)
        return np.broadcast_to(YELLOW, u.shape + (3,)), cover
    return draw


def camouflage(rgb):
    """The texels the conversion sprayed in its green and its rust brown: dark and coloured, as the pale blue
    beneath, the white fields and the black crosses are not."""
    mx, mn = rgb.max(-1), rgb.min(-1)
    return (mx > 0.16) & (mx < 0.5) & (mx - mn > 0.2 * mx)


def not_black(rgb):
    """All but the black of the crosses, which are plates of their own over the cloth."""
    return rgb.max(-1) > 0.16


def octagon(at, half):
    """A white octagon on each side of the rudder, `half` metres from its middle `at` to its flats: the field
    of the rudder's cross. The rudder lies in the centre plane, and nothing else that faces sideways does."""
    def draw(P, N):
        dx = np.nan_to_num(np.abs(P['x'] - at[0]), nan=9.0)
        dy = np.nan_to_num(np.abs(P['y'] - at[1]), nan=9.0)
        d = half - np.maximum(np.maximum(dx, dy), (dx + dy) / 2 ** 0.5)
        on = (np.abs(np.nan_to_num(P['z'], nan=9.0)) < 0.05) & (np.abs(np.nan_to_num(N['z'])) > 0.5)
        return np.broadcast_to(WHITE, dx.shape + (3,)), (np.clip(0.5 + d / TEXEL, 0, 1) * on).astype(np.float32)
    return draw


LIVERIES = {
    'althaus': {'fuselage': [
        # one even paint: nothing of the camouflage's light and dark is kept
        dict(op='fill', to=BROWN, contrast=0, select=camouflage),
        dict(op='draw', draw=octagon(RUDDER_CROSS, OCTAGON), select=not_black),
        dict(op='draw', draw=letter(A, LETTER_X, LETTER_Y, LETTER_HEIGHT)),
    ]},
}

# The materials a livery swaps that are no skin of the detail recipe, each for its `<material>-<livery>`: the
# cowl's panels are a paint of the conversion's own. acdetail.py writes a .skin from the LIVERIES' skins alone,
# so the conversion adds these lines after it (convert.sh).
SWAPS = {
    'althaus': ['cowl'],
}

# What each livery is, for its <livery>.skin.
ABOUT = {
    'althaus': "Lt. Ernst von Althaus's Halberstadt D.III of Jasta 4, late 1916: a dark brown fuselage with a "
               "yellow A aft of its cross, and the rudder's cross on a white octagon.",
}
