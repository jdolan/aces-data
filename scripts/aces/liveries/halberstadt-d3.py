"""The Halberstadt D.III's liveries, over the clean skins of its conversion, a plain machine of the Fliegertruppe.
See aclivery.py; acdetail.py paints and wears them.

- althaus: Lt. Ernst Freiherr von Althaus of Jasta 4, late 1916, marked his with a yellow "A" on each side of the
  fuselage, aft of the cross's white field. The letter is the only difference, so the livery repaints the fuselage
  alone. It is drawn here as an outline of this recipe's own, a roman capital, from each texel's place on the
  model: nothing of it is in the clean skin, so nothing of it lies under the default."""
import numpy as np

AIRCRAFT = 'halberstadt-d3'

YELLOW = np.array((222, 190, 58), np.float32) / 255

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


LIVERIES = {
    'althaus': {'fuselage': [dict(op='draw', draw=letter(A, LETTER_X, LETTER_Y, LETTER_HEIGHT))]},
}

# What each livery is, for its <livery>.skin.
ABOUT = {
    'althaus': "Lt. Ernst von Althaus's Halberstadt D.III of Jasta 4, late 1916: a yellow A on the fuselage, "
               "aft of the cross.",
}
