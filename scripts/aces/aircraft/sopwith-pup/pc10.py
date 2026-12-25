#!/usr/bin/env python3
"""
Paints the Sopwith Pup's khaki as the chocolate brown that PC10 is on the Pups that fly, in its clean skins. The
source paints its upper surfaces an olive green; the Shuttleworth Collection's 9917, the machine that this model
wears, is brown above (photos/sopwith-pup/shuttleworth-9917-a.jpg and -c.jpg).

    pc10.py

Run it after mgg8.py and before acsurfaces.py build. It changes only texels of the source's olive, each keeping its
own lightness, so the tape lines and the mottle stay; the linen, the markings and the metal are left. Run again it
changes nothing: the brown is not the olive. Run with Python's -I; needs numpy, scipy and Pillow.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
import acmaterials as am

CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-pup')
SHIPPED = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-pup')
OLIVE = (87.0, 81.0, 48.0)                              # the source's khaki
WEAVE = 0.35                                            # how much of the tail's painted weave stays
TAPES = 0.45                                            # and of the wings' painted tapes
BROWN = (68.0, 49.0, 33.0)                              # PC10 as the photographs have it, darker than the olive: in the game's light the olive's own value read as tan


def olive(a):
    """The texels of the source's khaki: dark, red and green nearly alike, blue well under them."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (np.abs(r - g) < 14) & (g - b > 14) & (a.max(-1) < 135) & (a.max(-1) > 25)


def main():
    total = 0
    for name in ('wings', 'tail', 'fuselage'):
        a = np.array(Image.open(os.path.join(CLEAN, name + '.jpg')).convert('RGB')).astype(float)
        mine = olive(a)
        if mine.mean() < 0.01:                          # painted already, but for a JPEG's stray texels
            continue
        light = a.mean(-1)
        # the source's painted tapes and mottle, which draw as a dark grid, mostly go; and the fin's and the
        # tailplane's weave, coarse as sacking, with the fin's darker tone
        soft = ndimage.gaussian_filter(np.where(mine, light, np.mean(OLIVE)), 10)
        if name == 'tail':
            light = np.mean(OLIVE) + WEAVE * (light - soft)
        elif name == 'wings':
            light = np.mean(OLIVE) + 0.3 * (soft - np.mean(OLIVE)) + TAPES * (light - soft)
        a[mine] = np.array(BROWN) * (light[mine, None] / np.mean(OLIVE))
        out = Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8))
        for folder in (CLEAN, SHIPPED):
            am.save_jpeg(out, os.path.join(folder, name + '.jpg'))
        total += int(mine.sum())
    print('%d texels of khaki painted brown' % total)


if __name__ == '__main__':
    main()
