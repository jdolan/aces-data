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

HEX = 0.34                      # a hexagon across, in metres
JITTER = 0.30                   # how far a hexagon's middle strays, of HEX
SEAM = 0.006                    # half the width of the seam between two, in metres
SEAM_DARK = 0.80
# The hexagons' colours, far darker than the paint looks, as the viewer's sun is strong: slate blue, charcoal, grey,
# a brownish grey, a mauve grey; and how often each comes.
COLOURS = np.array([(38, 43, 52), (29, 31, 35), (50, 52, 55), (51, 47, 43), (46, 44, 51)], float)
OFTEN = np.array([0.26, 0.22, 0.20, 0.16, 0.16])
VARY = 0.07                     # each hexagon's own lightness, about its colour's
SOURCE = 43.0                   # the source paint's mean lightness
SHADE = 0.6                     # how much of the source's shade the new paint keeps
NACELLE = (36.0, 40.0, 46.0)    # the nacelles' sheet metal, in one dark paint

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


def hexagons(p, n):
    """The fabric's colour at places p whose faces look along n: each is painted flat across the axis it most faces."""
    out = np.zeros((len(p), 3))
    axis = np.argmax(np.abs(n), axis=1)
    for a in range(3):
        at = axis == a
        if at.any():
            out[at] = FIELDS[a].paint(p[at][:, [i for i in range(3) if i != a]])
    return out


def painter(texels):
    def paint(how, p, n, at):
        rgb = np.asarray(texels(how, p, n, at), float)
        if how.startswith('rvi_'):
            shade = np.clip(rgb.mean(-1) / SOURCE, 0.7, 1.25) ** SHADE
            if how.startswith('rvi_nac_'):
                return np.array(NACELLE) * shade[:, None]
            return hexagons(p, n) * shade[:, None]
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

    mgg8.bake = lambda tris, px, uvm, size, paint: bake([flat(t) for t in tris], px, uvm, size, painter(paint))
    mgg8.main()


if __name__ == '__main__':
    main()
