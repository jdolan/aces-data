#!/usr/bin/env python3
"""
Darkens the Albatros C.III's induction manifold on the engine's sheet. The source paints it a pale salmon, which the
sun turns to flesh pink beside the black cylinders: it is copper, tarnished, far darker than it looks.

    engine.py

Reads the upscale $ACES_SOURCES/albatros-c3/up/Mercedes160.png and writes Mercedes160-engine.png beside it, which
surfaces/albatros-c3.py takes as the engine's clean skin. Run with Python's -I, before acsurfaces.py; needs numpy,
scipy and Pillow. Run it again and it writes the same.
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage

UP = os.path.join(os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources')), 'albatros-c3', 'up')
BOX = (0.0, 0.38, 0.40, 0.62)           # the manifold on the sheet: left, top, right, bottom
COPPER = 0.42                           # how much of its light is left


def main():
    a = np.asarray(Image.open(os.path.join(UP, 'Mercedes160.png')).convert('RGB'), float)
    h, w = a.shape[:2]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    salmon = (r > 110) & (r > 1.25 * g) & (g >= b * 0.9)
    box = np.zeros((h, w), bool)
    box[int(BOX[1] * h):int(BOX[3] * h), int(BOX[0] * w):int(BOX[2] * w)] = True
    mask = ndimage.gaussian_filter((salmon & box).astype(float), 2.0)[..., None]
    out = a * (1 - mask * (1 - COPPER))
    Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(os.path.join(UP, 'Mercedes160-engine.png'))
    print('%d texels of the manifold to tarnished copper' % int((salmon & box).sum()))


if __name__ == '__main__':
    main()
