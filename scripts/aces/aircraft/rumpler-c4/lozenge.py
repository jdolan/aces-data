#!/usr/bin/env python3
"""
Paints the Rumpler C.IV as the Deutsches Museum's machine is (aces-sources/photos/rumpler-c4, sources.md): printed
five-colour lozenge on its wings, its tail and the fuselage aft of the pilot, dark above and pale beneath, and a dull
olive-grey nose. The source's paint was a soft-edged green and mauve with a brick-red fuselage.

    lozenge.py [OUT]         OUT: where to write the skins instead of the clean and the shipped folders, to look at

It repaints the clean skins that mgg8.py has just written (wings, tail, fuselage), and the shipped copies of them:
every texel that is not a marking (the crosses' white and black, the serial) is drawn from its place on the model, so
the pattern is as sharp as the skin's texels and runs unbroken from panel to panel. The fuselage keeps the source's
own light and dark (its stitching and panel lines) under the new paint. The lozenge is the Pfalz D.III's and the
Albatros D.Va's (aircraft/albatros-d5/lozenge.py): irregular polygons on bolts of cloth 1.35 m wide, at their depth.
A faint tape lies over each wing rib, 0.322 m apart, where the surfaces recipe raises them.
Run with Python's -I, after mgg8.py and struts.py, before acsurfaces.py build; needs numpy, scipy and Pillow. Every
texel is computed, so a rerun writes the same bytes.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.normpath(os.path.join(SCRIPTS, '..', '..'))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import aclivery
import acmaterials as am

NAME = 'rumpler-c4'
CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', NAME)
SHIPPED = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', NAME)
# ochre, rust, mauve, green, blue: above, and below (the D.Va's below)
TOP = [(90, 70, 38), (78, 46, 38), (60, 43, 60), (32, 49, 40), (35, 46, 66)]        # the D.Va's, darker by a quarter: in the sun
# those read as bright as the pale set, and the museum's upper surfaces are dark (dm-Deutsches_Museum_Oct_2020...jpeg)
UNDER = [(186, 158, 98), (179, 121, 112), (137, 116, 151), (109, 139, 114), (119, 135, 160)]    # the D.Va's, a step lighter (x1.16)
SIDE = [tuple((a + b) // 2 for a, b in zip(t, u)) for t, u in zip(TOP, UNDER)]     # the fuselage's cloth, between them
OLIVE = (76, 78, 62)            # the nose and the decking: dull olive-grey, darker than it looks, for the sun is strong
CELL = 0.16                     # the printed polygons' size, in metres
BOLT = 1.35                     # the width of a bolt of the cloth
TAPE = (206, 200, 184)          # a rib tape's cloth
TAPED = 0.025                   # how much of it shows: at 0.10 the tapes were white strokes on the dark cloth
RIBS, RIB_OFFSET = 0.322, 0.248                 # the wings' ribs, as the surfaces recipe has them
TAPE_WIDTH = 0.03
NOSE = 0.75                     # the olive nose ends here, about the pilot's seat back, and slopes aft as it rises


def hash_(*a):
    h = np.zeros(np.broadcast(*a).shape, np.int64)
    for v in a:
        h = (h * 1000003 + np.asarray(v, np.int64) * 2654435761 + 12345) & 0x7FFFFFFF
        h ^= h >> 13
        h = (h * 1274126177) & 0x7FFFFFFF
    return h


def lozenge(out, along, colours, seed):
    """Printed lozenge at each place (metres across the bolts, and along them): the Pfalz D.III's."""
    bolt = np.floor(out / BOLT).astype(np.int64)
    angle = (hash_(bolt, seed, 1) % 1000 / 1000.0 - 0.5) * 0.3
    u = out - bolt * BOLT + (hash_(bolt, seed, 2) % 1000) / 1000.0 * CELL * 3
    v = along + (hash_(bolt, seed, 3) % 1000) / 1000.0 * CELL * 3
    p = np.stack((u * np.cos(angle) - v * np.sin(angle), u * np.sin(angle) + v * np.cos(angle)), -1) / CELL
    base = np.floor(p).astype(np.int64)
    d1 = np.full(out.shape, 9.0, np.float32)
    best = np.zeros(out.shape + (2,), np.int64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            cell = base + np.array((dx, dy))
            jx = hash_(cell[..., 0], cell[..., 1], seed, bolt) % 1000 / 1000.0
            jy = hash_(cell[..., 1], cell[..., 0], seed + 7, bolt) % 1000 / 1000.0
            sx, sy = cell[..., 0] + 0.5 + (jx - 0.5) * 0.85, cell[..., 1] + 0.5 + (jy - 0.5) * 0.85
            d = ((p[..., 0] - sx) ** 2 + (p[..., 1] - sy) ** 2).astype(np.float32)
            near = d < d1
            d1 = np.where(near, d, d1)
            best = np.where(near[..., None], cell, best)
    which = hash_(best[..., 0], best[..., 1], bolt, seed) % 5
    shade = hash_(best[..., 1], best[..., 0], bolt) % 1000 / 1000.0
    rgb = np.array(colours, np.float32)[which] * (0.95 + 0.10 * shade)[..., None].astype(np.float32)
    join = np.abs((out % BOLT + BOLT / 2) % BOLT - BOLT / 2)
    seam = np.clip(1 - join / 0.012, 0, 1).astype(np.float32)
    return rgb * (1 + 0.06 * seam)[..., None]


def noise(shape, sigma, seed):
    n = ndimage.gaussian_filter(np.random.default_rng(seed).standard_normal(shape).astype(np.float32), sigma)
    return n / max(float(np.abs(n).max()), 1e-6)


def markings(old):
    """The texels of the source's markings: the crosses' white and black, and the serial."""
    return (old.min(-1) > 212) | (old.max(-1) < 44)


def wings(P, N, on):
    rgb = np.zeros(on.shape + (3,), np.float32)
    z, x = np.nan_to_num(P['z']), np.nan_to_num(P['x'])
    above, upper = N['y'] > -0.5, P['y'] > 0.7          # the upper cloth wraps the edges; the upper wing, and the lower
    for wing in (True, False):
        for face, palette in ((True, TOP), (False, UNDER)):
            m = on & (upper == wing) & (above == face)
            rgb[m] = lozenge(z, x, palette, 11 + 2 * wing + face)[m]
    off = np.abs((np.abs(z) - RIB_OFFSET + RIBS / 2) % RIBS - RIBS / 2)
    tape = (np.clip(1.5 - off / (TAPE_WIDTH / 3), 0, 1) * on)[..., None].astype(np.float32) * TAPED
    return rgb * (1 - tape) + np.array(TAPE, np.float32) * tape


def tail(P, N, on):
    rgb = np.zeros(on.shape + (3,), np.float32)
    x, y, z = (np.nan_to_num(P[k]) for k in 'xyz')
    upright = np.abs(N['z']) > np.abs(N['y'])           # the fin and the rudder
    rgb[on & upright] = lozenge(x, y, TOP, 31)[on & upright]
    for face, palette in ((True, TOP), (False, UNDER)):
        m = on & ~upright & ((N['y'] > -0.5) == face)
        rgb[m] = lozenge(z, x, palette, 33 + face)[m]
    return rgb


def fuselage(P, N, on, old):
    x, y, z = (np.nan_to_num(P[k]) for k in 'xyz')
    girth = np.where(np.abs(N['y']) > 0.75, z, y)       # across the top and the belly, and up the sides
    cloth = np.where((N['y'] < -0.6)[..., None], lozenge(x, girth, UNDER, 41), lozenge(x, girth, SIDE, 43))
    nose = np.clip((x - (NOSE - 0.35 * y)) / 0.06 + 0.5, 0, 1)[..., None].astype(np.float32)   # a painted edge
    rgb = cloth * (1 - nose) + np.array(OLIVE, np.float32) * nose
    # the source's own light and dark, stitching and panel lines, under the new paint
    lum = old.mean(-1)
    smooth = ndimage.gaussian_filter(np.where(on, lum, 0), 24) / np.maximum(ndimage.gaussian_filter(on.astype(np.float32), 24), 1e-3)
    return rgb * np.clip(lum / np.maximum(smooth, 1), 0.7, 1.15)[..., None]


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else None
    for skin, paint in (('wings', wings), ('tail', tail), ('fuselage', fuselage)):
        old = np.asarray(Image.open(os.path.join(CLEAN, skin + '.jpg')).convert('RGB'), np.float32)
        h, w = old.shape[:2]
        painter = aclivery.Painter(NAME, None, skin, SHIPPED, w, h)
        P, N = painter.P, painter.N
        on = painter.used & ~markings(old)
        rgb = paint(P, N, on, old) if paint is fuselage else paint(P, N, on)
        rgb = ndimage.gaussian_filter(rgb, (0.7, 0.7, 0))                           # a printed edge, not a cut one
        rgb *= (1 + 0.03 * noise((h, w), 60, 1917) + 0.015 * noise((h, w), 9, 1918))[..., None]
        new = old.copy()
        new[on] = rgb[on]
        # a margin about each panel, so that no filtering fetches the old paint
        _, (iy, ix) = ndimage.distance_transform_edt(~painter.used, return_indices=True)
        margin = ~painter.used
        new[margin] = new[iy[margin], ix[margin]]
        image = Image.fromarray(np.round(np.clip(new, 0, 255)).astype(np.uint8), 'RGB')
        for folder in ([out_dir] if out_dir else [CLEAN, SHIPPED]):
            am.save_jpeg(image, os.path.join(folder, skin + '.jpg'))
        print('%s: %d texels painted' % (skin, int(on.sum())))


if __name__ == '__main__':
    main()
