#!/usr/bin/env python3
"""
The Albatros D.I's fuselage sheets, varnished: the default's and each livery's upscale, with the plywood turned from
the source's salmon orange toward the amber of varnished birch, and the pale grey-green of the cowl, the spinner and
the fittings darkened, as the Albatros D.Va's plywood.py does. In the game's sun the source's wood read pink, and the
spinner near white.

    plywood.py [ACES_SOURCES]

Writes <sheet>_varnished.png beside each upscale in albatros-d1/up; the livery recipe names those. It also writes
the bare airframe, the default's sheet with its four crosses painted out (albd2_F_bare.png, and albd2_F_bare_source.png
at the source's 1024 texels): the surfaces recipe makes the clean skin and the relief from those, so that no livery
shows the default's crosses through its paint, in the normal and specular maps either. The default's crosses are then
a livery step (liveries/albatros-d1.py, DEFAULT), as the Albatros D.Va's are. The
flying D.II replicas (photos/albatros-d1) and the surviving D.Vas (photos/albatros-d5) are amber to honey under a
clear gloss, their metal a mid grey-green. Run with Python's -I; needs numpy, scipy and Pillow. A rerun writes the same.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

SOURCES = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
UP = os.path.join(SOURCES, 'albatros-d1', 'up')
SHEETS = ('albd2_F', '460-16F', '1782-16F', '1773-16F', '910-16F')
VARNISH = (0.94, 1.05, 0.72)        # the wood: (152, 91, 55) to about (143, 96, 40), amber toward the honey of the D.II
METAL = 0.74                        # the grey-green: the spinner's (129, 131, 108) to about (95, 97, 80)
# the default's crosses with their white fields, in the upscale's 2048 texels from its top left: the fuselage's two,
# and the two on the fin and rudder
CROSSES = ((578, 818, 778, 1020), (578, 1374, 778, 1573), (52, 1086, 272, 1301), (280, 1714, 497, 1930))


def bare(rgb):
    """A sheet without the default's crosses: each column of a cross's box runs from the texel above it to the one
    below, so that wood stays wood and the rudder's cloth stays cloth either side of its hinge, which stands upright
    on the sheet."""
    out = rgb.astype(np.float32)
    scale = rgb.shape[0] / 2048
    for x0, y0, x1, y1 in CROSSES:
        x0, y0, x1, y1 = (int(round(c * scale)) for c in (x0, y0, x1, y1))
        top, foot = out[y0 - 3:y0].mean(0), out[y1:y1 + 3].mean(0)
        t = ((np.arange(y0, y1) - y0 + 0.5) / (y1 - y0))[:, None, None]
        out[y0:y1, x0:x1] = top[None, x0:x1] * (1 - t) + foot[None, x0:x1] * t
    return np.round(out).astype(np.uint8)


def ramp(x, a, b):
    return np.clip((x - a) / (b - a), 0, 1)


for name in SHEETS:
    img = np.asarray(Image.open(os.path.join(UP, name + '.png')).convert('RGB'), np.float32) / 255
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = (img.max(-1) - img.min(-1)) / np.maximum(img.max(-1), 1e-6)
    # wood: orange, red over green over blue, well saturated
    wood = ramp(r - b, 0.12, 0.24) * ramp(r - g, 0.04, 0.10) * ramp(g - b, 0.02, 0.06)
    wood = ndimage.gaussian_filter(wood, 1.0)[..., None]
    out = img * (1 - wood) + img * np.array(VARNISH, np.float32) * wood
    # grey-green paint: hardly saturated, no bluer than green, between dark and pale: not the crosses' white
    metal = (1 - ramp(sat, 0.18, 0.26)) * ramp(g - b, -0.01, 0.02) * ramp(lum, 0.25, 0.35) * (1 - ramp(lum, 0.62, 0.74))
    metal = ndimage.gaussian_filter(metal, 1.0)[..., None] * (1 - wood)
    out = out * (1 - metal) + out * METAL * metal
    out = np.round(np.clip(out, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(out).save(os.path.join(UP, name + '_varnished.png'))
    if name == SHEETS[0]:
        Image.fromarray(bare(out)).save(os.path.join(UP, name + '_bare.png'))
        small = Image.open(os.path.join(UP, name + '.png')).convert('RGB').resize((1024, 1024), Image.LANCZOS)
        Image.fromarray(bare(np.asarray(small))).save(os.path.join(UP, name + '_bare_source.png'))
    print(name, 'wood %.2f metal %.2f' % (wood.mean(), metal.mean()))
