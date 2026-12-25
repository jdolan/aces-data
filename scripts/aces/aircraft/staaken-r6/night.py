#!/usr/bin/env python3
"""
Converts the Zeppelin-Staaken R.VI as ../mgg8.py does, with its fabric painted afresh: the night bombers' dark
hexagons, laid by hand, each texel's colour from its place on the aircraft and not from the source's paint, which
has 48 texels to the metre and blurs at any size of sheet.

    night.py staaken-r6 OUT --src SRC       (mgg8.py's own arguments)

No R.VI survives. The finish is the one surviving night bomber's, the AEG G.IV 574/18 in Ottawa
(~/Coding/aces-sources/photos/aeg-g4/AEG_GIV_CASM_2012_8.jpg): irregular hexagons a foot or so across in dark
greys, blue greys and a brownish grey, hardly apart in tone, with a fine seam between them. The source's own paint
gives each texel its shade alone: its broad clouds, and its seams and panel lines.

The struts' near blacks become a dark grey paint that takes the light (as ../aeg-g4/struts.py), the pale grey of
the wires and fittings a darker steel, and the crosses' white a duller one: in the sun each read as stark white.

mgg8.py is not changed: its bake() is given a painter that wraps its own. Run with Python's -I; needs numpy, scipy.
"""
import os, sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import mgg8

# A hexagon across, in metres. The R.VI's were far larger than the AEG's foot or so: two or three to the depth of its
# fuselage, in the photographs of R.VIs outside their sheds (photos/staaken-r6/r25-16-tail-fuselage-hexagons.jpg).
HEX = 0.75
JITTER = 0.33                   # how far a hexagon's middle strays, of HEX
SEAM = 0.006                    # half the width of the seam between two, in metres
SEAM_DARK = 0.95                # the seam's tone: hardly a line, as the colours of painted cloth meet with none
# The hexagons' colours, far darker than the paint looks, as the viewer's sun is strong: slate blue, charcoal, grey,
# a brownish grey, a mauve grey; and how often each comes.
COLOURS = np.array([(38, 43, 51), (30, 32, 36), (50, 52, 55), (47, 44, 41), (45, 43, 49)], float)
OFTEN = np.array([0.26, 0.22, 0.20, 0.16, 0.16])
VARY = 0.07                     # each hexagon's own lightness, about its colour's
SOURCE = 43.0                   # the source paint's mean lightness
SHADE = 0.6                     # how much of the source's shade the new paint keeps
# The nacelles' sheet metal, in black paint with a satin sheen, as the one R.VI nacelle that survives, R.36/16's in Krakow
# (photos/staaken-r6/krakow-nacelle-r36-16.jpg): near black, and never blue.
NACELLE = (25.0, 26.0, 28.0)
# Its hoops of strap, in metres, in the aircraft as shipped (the front propellers' hubs are at x = 7.37, the nacelles'
# axes at y = +-4.05, z = 0): the first hoop's x and their spacing, the seam's height, a strap's width.
HOOP_FROM, HOOP_EVERY, SEAM_Z, NACELLE_Y, STRAP = 6.85, 0.8, 0.0, 4.05, 0.03
STRAP_COLOUR, RIVET_COLOUR = (33.0, 34.0, 36.0), (46.0, 47.0, 49.0)

# What the palette's colours become: near blacks of the struts to a dark grey, the wires' pale grey to steel, the
# radiators' to a darker one, the crosses' white to a duller one. (colour, to, how near in each channel)
REPAINT = [((0x28, 0x2f, 0x30), (50, 53, 57), 9), ((0x33, 0x34, 0x3c), (50, 53, 57), 9),
           ((0x20, 0x27, 0x2f), (50, 53, 57), 9), ((0x81, 0x7f, 0x84), (74, 76, 80), 12),
           ((0x6e, 0x6f, 0x78), (62, 64, 68), 9),          # the radiators' shells
           ((0xe5, 0xe3, 0xde), (196, 194, 186), 14)]


class Field:
    """Hexagons over a plane, each strayed from its place: for a point, its hexagon and how near its edge is."""

    def __init__(self, seed, reach=24.0):
        rng = np.random.default_rng(seed)
        dx, dy = HEX, HEX * np.sqrt(3) / 2
        j, i = np.meshgrid(np.arange(-int(reach / dy), int(reach / dy) + 1),
                           np.arange(-int(reach / dx), int(reach / dx) + 1))
        sites = np.column_stack([(i + 0.5 * (j % 2)).ravel() * dx, j.ravel() * dy])
        self.sites = sites + rng.uniform(-JITTER, JITTER, sites.shape) * HEX
        self.tree = cKDTree(self.sites)
        self.colour = COLOURS[rng.choice(len(COLOURS), len(sites), p=OFTEN)] \
            * (1 + rng.uniform(-VARY, VARY, len(sites)))[:, None]

    def paint(self, q):
        d, k = self.tree.query(q, k=2, workers=-1)
        between = np.linalg.norm(self.sites[k[:, 0]] - self.sites[k[:, 1]], axis=1)
        edge = (d[:, 1] ** 2 - d[:, 0] ** 2) / (2 * np.maximum(between, 1e-6))
        seam = np.clip(edge / SEAM, 0, 1)
        return self.colour[k[:, 0]] * (SEAM_DARK + (1 - SEAM_DARK) * seam)[:, None]


FIELDS = [Field(61), Field(62), Field(63)]      # for faces that look along x, along y, up or down
ROUND = Field(64)                               # for the fuselage, unrolled about its length
HULL = None                                     # the fuselage's sections, while its skin is painted: see hull()
# Off: unrolled, the fuselage's polygons ran over its corners, but the cabin's sides came out in tall slivers (the
# sections that hull() measures there are too deep or too wide), worse than the flat fields' break at each corner.
UNROLL = False


def hull(tris):
    """The fuselage's sections, from the faces that wear its paint: at each quarter metre of its length, the height
    of its middle and its half height and half width. None for a skin that holds no fuselage. Its fins, which wear
    the same paint, stand off its sides or on its centre line, and are left out."""
    points = []
    for t in tris:
        if not str(t.role).startswith('rvi_fus_'):
            continue
        if np.abs(t.p[:, 1]).max() > 1.0 or (np.abs(t.p[:, 1]).max() < 0.06 and abs(t.n[0][1]) > 0.7):
            continue
        points.append(t.p)
    if not points:
        return None
    q = np.concatenate(points)
    if np.ptp(q[:, 0]) < 10:
        return None
    edges = np.arange(q[:, 0].min(), q[:, 0].max() + 0.25, 0.25)
    which = np.clip(np.digitize(q[:, 0], edges) - 1, 0, len(edges) - 2)
    xs, mid, half, wide = [], [], [], []
    for k in range(len(edges) - 1):
        mine = q[which == k]
        if len(mine) < 3:
            continue
        xs.append((edges[k] + edges[k + 1]) / 2)
        mid.append((mine[:, 2].min() + mine[:, 2].max()) / 2)
        half.append(max(np.ptp(mine[:, 2]) / 2, 0.05))
        wide.append(max(np.abs(mine[:, 1]).max(), 0.05))
    return tuple(np.array(a) for a in (xs, mid, half, wide))


def unrolled(p):
    """Places on the fuselage as (x, the way round its section): each section is taken as a box of its own half
    width and half height, and a place lies where the ray to it from the section's middle leaves that box, measured
    round the box from the middle of its underside. The hexagons then run on over its corners, unbroken but at its
    lower left edge."""
    xs, mid, half, wide = HULL
    h, w = np.interp(p[:, 0], xs, half), np.interp(p[:, 0], xs, wide)
    y, z = p[:, 1], p[:, 2] - np.interp(p[:, 0], xs, mid)
    t = 1.0 / np.maximum(np.maximum(np.abs(y) / w, np.abs(z) / h), 1e-6)
    y, z = y * t, z * t
    side = np.abs(y) / w >= np.abs(z) / h
    s = np.where(side & (y > 0), w + (z + h),
                 np.where(side, 3 * w + 2 * h + (h - z),
                          np.where(z > 0, w + 2 * h + (w - y), y)))
    return np.column_stack([p[:, 0], s])


def hexagons(p, n, how=''):
    """The fabric's colour at places p whose faces look along n: the fuselage's unrolled about its length, so that
    its hexagons run over its corners; anything else, and the fuselage's ends, flat across the axis it most faces."""
    out = np.zeros((len(p), 3))
    axis = np.argmax(np.abs(n), axis=1)
    done = np.zeros(len(p), bool)
    if UNROLL and HULL is not None and how.startswith('rvi_fus_'):
        fin = (np.abs(p[:, 1]) > 1.0) | ((np.abs(p[:, 1]) < 0.06) & (np.abs(n[:, 1]) > 0.7))
        done = ~fin & (np.abs(n[:, 0]) < 0.7)
        if done.any():
            out[done] = ROUND.paint(unrolled(p[done]))
    for a in range(3):
        at = (axis == a) & ~done
        if at.any():
            out[at] = FIELDS[a].paint(p[at][:, [i for i in range(3) if i != a]])
    return out


def nacelle(p, n):
    """A nacelle's black sheet at places p: its panels are joined under hoops of strap every 0.8 m and along a seam
    at mid height on either side, each with a row of fasteners, as the Krakow nacelle's are."""
    out = np.tile(np.array(NACELLE), (len(p), 1))
    along = (HOOP_FROM - p[:, 0]) / HOOP_EVERY
    hoop = np.abs(along - np.rint(along)) * HOOP_EVERY
    seam = np.where(np.abs(n[:, 1]) > 0.5, np.abs(p[:, 2] - SEAM_Z), 1.0)
    d = np.minimum(hoop, seam)
    strap = d < STRAP / 2
    out[strap] = STRAP_COLOUR
    out[(d >= STRAP / 2) & (d < STRAP / 2 + 0.006)] *= 0.7             # the strap's edge, in shadow
    # the fasteners: one every 12 cm along a strap, round its hoop or along its seam
    run = np.where(hoop < seam, np.hypot(np.abs(p[:, 1]) - NACELLE_Y, p[:, 2] - SEAM_Z) * np.arctan2(
        p[:, 2] - SEAM_Z, np.abs(p[:, 1]) - NACELLE_Y), p[:, 0])
    head = strap & (np.hypot(d, np.abs(run / 0.12 - np.rint(run / 0.12)) * 0.12) < 0.009)
    out[head] = RIVET_COLOUR
    return out


def painter(texels):
    def paint(how, p, n, at):
        rgb = np.asarray(texels(how, p, n, at), float)
        if how.startswith('rvi_'):
            shade = np.clip(rgb.mean(-1) / SOURCE, 0.7, 1.25) ** SHADE
            if how.startswith('rvi_nac_'):
                return nacelle(p, n) * shade[:, None]
            return hexagons(p, n, how) * shade[:, None]
        if how == 'colour':
            for colour, to, near in REPAINT:
                mine = np.abs(rgb - np.array(colour, float)).max(-1) < near
                rgb[mine] = np.array(to, float) * (rgb[mine].mean(-1, keepdims=True) / np.mean(colour))
        return rgb
    return paint


def main():
    bake = mgg8.bake

    def flat(t):
        # each face's own normal at its three corners: a leading edge's one strip of faces looks ahead, though its
        # corners' smoothed normals look up and down, and hexagons laid by those are drawn out along the chord
        n = np.cross(t.p[1] - t.p[0], t.p[2] - t.p[0])
        n = n / max(np.linalg.norm(n), 1e-12)
        return t._replace(n=np.tile(n if (n @ t.n.mean(0)) >= 0 else -n, (3, 1)))

    def baked(tris, px, uvm, size, paint):
        global HULL
        tris = [flat(t) for t in tris]
        HULL = hull(tris) if UNROLL else None
        return bake(tris, px, uvm, size, painter(paint))

    mgg8.bake = baked
    mgg8.main()


if __name__ == '__main__':
    main()
