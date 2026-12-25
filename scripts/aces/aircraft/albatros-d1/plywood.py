#!/usr/bin/env python3
"""
The Albatros D.I's fuselage sheets, varnished: the default's and each livery's upscale, with the plywood turned from
the source's salmon orange toward the amber of varnished birch, and the pale grey-green of the cowl, the spinner and
the fittings darkened, as the Albatros D.Va's plywood.py does. In the game's sun the source's wood read pink, and the
spinner near white.

    plywood.py [ACES_SOURCES]

Writes <sheet>_varnished.png beside each upscale in albatros-d1/up; the surfaces and livery recipes name those. The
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
    Image.fromarray(np.round(np.clip(out, 0, 1) * 255).astype(np.uint8)).save(os.path.join(UP, name + '_varnished.png'))
    print(name, 'wood %.2f metal %.2f' % (wood.mean(), metal.mean()))
