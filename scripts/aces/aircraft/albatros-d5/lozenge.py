#!/usr/bin/env python3
"""
Draws the Albatros D.Va's wing fabric afresh: printed five-colour lozenge, its rib tapes and its crosses, at 4096
texels, in place of the package's, which was a 1024-texel picture upscaled and stayed soft beside the fuselage.

    lozenge.py [ACES_SOURCES]

For each wing skin it reads albatros-d5a/up/Albatros_DVa_<side>_wings_tapes_remacri-4x.png (tapes.py's) and writes
..._wings_lozenge.png beside it, which the surfaces recipe takes for the wings' diffuse map. Every texel of the wings'
fabric is drawn from its place on the model, so the pattern is as sharp as the skin's texels, runs unbroken from
panel to panel, and covers the pale bands that the package painted along the leading and trailing edges. What is not
fabric (the radiator, the centre-section plates, the sheet's ground) is kept.

The lozenge is the Pfalz D.III's (aircraft/pfalz-d3/skin.py, `lozenge`): irregular polygons on bolts of cloth 1.35 m
wide, laid chordwise. Colours after the Smithsonian's machine, darker above and paler below ("Albatros D.Va -
Ansicht von unten.jpg", "Albatros D.Va (10437095424).jpg" on Wikimedia Commons), at the depth of the Fokker D.VII's.
The tapes are a faint lightening over each rib, 0.34 m apart as the package painted them. Each cross is measured from the
package's and drawn anew on the model, with a white border.
Run with Python's -I, after finishes.py; needs numpy, scipy and Pillow. A rerun writes the same bytes.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import aclivery, acsurfaces

S = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
UP = os.path.join(S, 'albatros-d5a/up')
FOLDER = os.path.abspath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-d5'))
SIZE = 4096
# ochre, rust, mauve, green, blue: above, and below
TOP = [(112, 88, 50), (98, 60, 50), (76, 56, 78), (42, 62, 52), (46, 60, 84)]
UNDER = [(148, 126, 80), (142, 98, 90), (110, 94, 120), (88, 112, 92), (96, 108, 128)]
CELL = 0.14                     # the printed polygons' size, in metres (the Pfalz's are 0.19)
BOLT = 1.35                     # the width of a bolt of the cloth
TAPE = (206, 200, 184)          # a rib tape's cloth
TAPED = 0.08                    # how much of it shows
RIBS = 0.34                     # the ribs' spacing, as the package painted them
TAPE_WIDTH = 0.03
BLACK, WHITE = (40, 38, 36), (222, 220, 212)
BORDER = 0.045                  # a cross's white border, in metres
# each skin's crosses, as boxes in its 4096 texels (tapes.py's), and the plates' own square that is no fabric
CROSSES = dict(left=[(600, 110, 1620, 1110), (1620, 3300, 2330, 4010)],
               right=[(2160, 50, 3170, 1050), (490, 3310, 1200, 4010)])
PLATES = dict(left=None, right=(3860, 80, 4096, 340))


def hash_(*a):
    h = np.zeros(np.broadcast(*a).shape, np.int64)
    for v in a:
        h = (h * 1000003 + np.asarray(v, np.int64) * 2654435761 + 12345) & 0x7FFFFFFF
        h ^= h >> 13
        h = (h * 1274126177) & 0x7FFFFFFF
    return h


def lozenge(out, along, colours, seed):
    """Printed lozenge at each place (metres out along the span, and along the chord): the Pfalz D.III's."""
    # no join on the centre line, where it read as a line down the upper wing: the first bolt runs half its width past it
    bolt = np.where((out < 0) & (out >= -BOLT / 2), 0, np.floor(out / BOLT)).astype(np.int64)
    angle = (hash_(bolt, seed, 1) % 1000 / 1000.0 - 0.5) * 0.3
    u = out - bolt * BOLT + (hash_(bolt, seed, 2) % 1000) / 1000.0 * CELL * 3
    v = along + (hash_(bolt, seed, 3) % 1000) / 1000.0 * CELL * 3
    p = np.stack((u * np.cos(angle) - v * np.sin(angle), u * np.sin(angle) + v * np.cos(angle)), -1) / CELL
    base = np.floor(p).astype(np.int64)
    d1 = np.full(out.shape, 9.0, np.float32)
    d2 = np.full(out.shape, 9.0, np.float32)
    best = np.zeros(out.shape + (2,), np.int64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            cell = base + np.array((dx, dy))
            jx = hash_(cell[..., 0], cell[..., 1], seed, bolt) % 1000 / 1000.0
            jy = hash_(cell[..., 1], cell[..., 0], seed + 7, bolt) % 1000 / 1000.0
            sx, sy = cell[..., 0] + 0.5 + (jx - 0.5) * 0.85, cell[..., 1] + 0.5 + (jy - 0.5) * 0.85
            d = ((p[..., 0] - sx) ** 2 + (p[..., 1] - sy) ** 2).astype(np.float32)
            near = d < d1
            d2 = np.where(near, d1, np.minimum(d2, d))
            d1 = np.where(near, d, d1)
            best = np.where(near[..., None], cell, best)
    which = hash_(best[..., 0], best[..., 1], bolt, seed) % 5
    shade = hash_(best[..., 1], best[..., 0], bolt) % 1000 / 1000.0
    rgb = np.array(colours, np.float32)[which] * (0.95 + 0.10 * shade)[..., None].astype(np.float32)
    join = np.where(np.abs(out) < BOLT / 2, BOLT, np.abs((out % BOLT + BOLT / 2) % BOLT - BOLT / 2))
    seam = np.clip(1 - join / 0.012, 0, 1).astype(np.float32)
    return rgb * (1 + 0.06 * seam)[..., None]


def noise(shape, sigma, seed):
    n = ndimage.gaussian_filter(np.random.default_rng(seed).standard_normal(shape).astype(np.float32), sigma)
    return n / max(float(np.abs(n).max()), 1e-6)


def cross(P, N, old, box, fabric):
    """The package's cross within `box`, measured on the model and drawn anew: its black, and its cover with the
    border, over the surface it lies on."""
    x0, y0, x1, y1 = box
    part = old[y0:y1, x0:x1]
    lum, sat = part.mean(-1), part.max(-1) - part.min(-1)
    black = ndimage.binary_opening((sat < 40) & (lum < 90), iterations=4)
    lab, n = ndimage.label(black)
    black = lab == 1 + int(np.argmax(ndimage.sum(black, lab, range(1, n + 1))))
    dark = np.zeros(old.shape[:2], bool)
    dark[y0:y1, x0:x1] = black
    dark &= fabric
    (za, zb), (xa, xb) = np.percentile(P['z'][dark], [1, 99]), np.percentile(P['x'][dark], [1, 99])
    cz, cx, R = (za + zb) / 2, (xa + xb) / 2, (zb - za + xb - xa) / 4
    up = np.sign(np.mean(N['y'][dark]))
    level = float(np.median(P['y'][dark]))
    u, v = np.abs(P['z'] - cz), np.abs(P['x'] - cx)

    def arm(a, b):
        half = R * (0.15 + 0.33 * np.clip(a / R, 0, 1) ** 1.7)
        return np.minimum(R - a, half - b)
    d = np.nan_to_num(np.maximum(arm(u, v), arm(v, u)), nan=-1.0)
    on = fabric & (np.sign(N['y']) == up) & (np.abs(P['y'] - level) < 0.35)       # that wing, that face
    inner = np.clip(0.5 + d / 0.003, 0, 1) * on
    outer = np.clip(0.5 + (d + BORDER) / 0.003, 0, 1) * on
    return inner.astype(np.float32), outer.astype(np.float32)


def main():
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'albatros-d5.py'))
    for side in ('left', 'right'):
        skin = 'wings_' + side
        old = np.asarray(Image.open(os.path.join(UP, 'Albatros_DVa_%s_wings_remacri-4x.png' % side)).convert('RGB'),
                         np.float32)
        kept = np.asarray(Image.open(os.path.join(UP, 'Albatros_DVa_%s_wings_tapes_remacri-4x.png' % side))
                          .convert('RGB'), np.float32)
        painter = aclivery.Painter('albatros-d5', recipe, skin, FOLDER, SIZE, SIZE)
        P, N = painter.P, painter.N
        fabric = painter.used & painter.skin.objects(r'^wings$')
        if PLATES[side]:
            x0, y0, x1, y1 = PLATES[side]
            fabric[y0:y1, x0:x1] = False
        above = N['y'] > -0.5                       # the upper cloth wraps the edges
        upper = P['y'] > 0.6                        # the upper wing, and the lower
        # The package folds a few faces of one surface onto another's panel (the underside's leading edge onto a
        # strip of the upper surface's): there the place of a texel is some other face's, and its pattern a ragged
        # patch of the wrong cloth. Each panel is of one surface, the one most of its texels are of; the few texels
        # of the other take the panel's cloth, continued from the nearest texel that is the panel's own.
        panels, count = ndimage.label(fabric)
        sizes = ndimage.sum(fabric, panels, range(1, count + 1))
        own = np.zeros((SIZE, SIZE), bool)
        for i in np.flatnonzero(sizes > 0.05 * fabric.sum()) + 1:      # the wings' great panels
            m = panels == i
            top = above[m].mean() > 0.5
            high = upper[m].mean() > 0.5
            own |= m & (above == top) & (upper == high)
        own = ndimage.binary_opening(own, iterations=2)
        _, (ny, nx) = ndimage.distance_transform_edt(~own, return_indices=True)
        # a great panel's stray texels take its pattern from the nearest of its own; a small panel (an edge's strip,
        # which may be folded whole, and whose faces the rasteriser picks in no fixed order) keeps its own places
        # and takes the surface of the great panel beside it
        small = fabric & ~np.isin(panels, np.flatnonzero(sizes > 0.05 * fabric.sum()) + 1)
        z = np.where(small, np.nan_to_num(P['z']), np.nan_to_num(P['z'])[ny, nx])
        x = np.where(small, np.nan_to_num(P['x']), np.nan_to_num(P['x'])[ny, nx])
        above, upper = above[ny, nx], upper[ny, nx]
        print('%s: %d texels take their panel\'s cloth' % (skin, int((fabric & ~own).sum())))
        rgb = np.zeros((SIZE, SIZE, 3), np.float32)
        for wing in (True, False):
            for face, palette in ((True, TOP), (False, UNDER)):
                m = fabric & (upper == wing) & (above == face)
                rgb[m] = lozenge(z, x, palette, 11 + 2 * wing + face)[m]
        rgb = ndimage.gaussian_filter(rgb, (0.7, 0.7, 0))                           # a printed edge, not a cut one
        rgb *= (1 + 0.03 * noise((SIZE, SIZE), 60, 1917) + 0.015 * noise((SIZE, SIZE), 9, 1918))[..., None]
        # a tape over each rib, RIBS apart from the centre line: a faint lightening, which the relief's comb finds
        z = np.abs(np.nan_to_num(P['z']))
        off = np.abs((z + RIBS / 2) % RIBS - RIBS / 2)
        off = np.where(z < RIBS / 2, RIBS, off)     # none on the centre line: split between the halves, it read as a line
        tape = (np.clip(1.5 - off / (TAPE_WIDTH / 3), 0, 1) * fabric)[..., None].astype(np.float32) * TAPED
        rgb = rgb * (1 - tape) + np.array(TAPE, np.float32) * tape
        for box in CROSSES[side]:
            inner, outer = cross(P, N, old, box, fabric)
            rgb = rgb * (1 - outer[..., None]) + np.array(WHITE, np.float32) * outer[..., None]
            rgb = rgb * (1 - inner[..., None]) + np.array(BLACK, np.float32) * inner[..., None]
        # the fabric, and a margin of it about each panel so that no filtering fetches the old paint
        _, (iy, ix) = ndimage.distance_transform_edt(~fabric, return_indices=True)
        margin = ndimage.binary_dilation(fabric, iterations=12) & ~painter.used
        out = kept.copy()
        out[fabric] = rgb[fabric]
        out[margin] = rgb[iy[margin], ix[margin]]
        path = os.path.join(UP, 'Albatros_DVa_%s_wings_lozenge.png' % side)
        Image.fromarray(np.round(np.clip(out, 0, 255)).astype(np.uint8), 'RGB').save(path)
        print('%s: %d texels of fabric drawn' % (path, int(fabric.sum())))


if __name__ == '__main__':
    main()
