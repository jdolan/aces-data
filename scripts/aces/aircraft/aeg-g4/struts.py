#!/usr/bin/env python3
"""
Paints the AEG G.IV's struts, bearers, legs and bomb racks dark grey, in its clean skin. The source's palette gives
them near blacks, which the conversion bakes into the fittings' skin: in the game they are black slabs whose
roundness doesn't show. Steel tube in dark grey paint takes the light.

    struts.py

Run it after mgg8.py and before acsurfaces.py build. It changes only texels of those blacks, in the band of the
skin that holds the struts, and only while they are a twentieth of the band or more: run again it changes nothing. Run with Python's -I; needs numpy and Pillow.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
import acmaterials as am

CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'aeg-g4')
SHIPPED = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'aeg-g4')
# the palette's, for struts and wheel covers; and the markings' black, which the bombs on their racks wear
BLACKS = [(0x1b, 0x1d, 0x20), (0x19, 0x1b, 0x19), (0x12, 0x10, 0x12)]
GREY = (42.0, 44.0, 47.0)                               # near black, as the survivor's tubes are, and pale enough to keep their form
NEAR = 7.0                                              # a texel this near a black, each channel, is one of them


def main():
    x0, y0, x1, y1 = json.load(open(os.path.join(CLEAN, 'atlas.json')))['fittings']['strut']
    image = np.array(Image.open(os.path.join(CLEAN, 'fittings.jpg')).convert('RGB')).astype(float)
    band = image[y0:y1, x0:x1]
    black = np.zeros(band.shape[:2], bool)
    for rgb in BLACKS:
        black |= np.abs(band - np.array(rgb, float)).max(-1) < NEAR
    if black.mean() > 0.05:
        tone = band[black].mean(-1, keepdims=True) / np.mean(BLACKS)    # the conversion's mottle, kept
        band[black] = np.array(GREY) * tone
    if black.mean() > 0.05:                             # else it is painted already, but for a JPEG's stray texels
        out = Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8))
        for folder in (CLEAN, SHIPPED):
            am.save_jpeg(out, os.path.join(folder, 'fittings.jpg'))
    print('%d texels of the struts painted grey' % (black.sum() if black.mean() > 0.05 else 0))


if __name__ == '__main__':
    main()
