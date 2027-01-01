#!/usr/bin/env python3
"""
Paints the ring sight's card as black as a gun, with a specularmap of a gun's own dull reflectance.

    acringsight.py [AIRCRAFT...]   (all of them, or those named)

Run with Python's -I; needs numpy and Pillow. It takes every aircraft's ringsight.png, and keeps its cut-out.
"""
import glob, os, sys
import numpy as np
from PIL import Image

MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces', 'models', 'aircraft')
BLACK = (10, 11, 12)
REFLECTANCE = 34   # its specularmap's rgb: a dull black metal's, 25 of 255 by the old scale, times 2 ** (1 / 2.2) for the metal


def main(names):
    for path in sorted(glob.glob(os.path.join(MODELS, names[0] if names else '*', 'ringsight.png')) if len(names) < 2 else [os.path.join(MODELS, n, 'ringsight.png') for n in names]):
        a = np.array(Image.open(path).convert('RGBA'))
        a[..., :3] = BLACK
        Image.fromarray(a).save(path, optimize=True)
        stem = os.path.splitext(path)[0]
        if os.path.exists(stem + '_spec.png'):
            s = np.array(Image.open(stem + '_spec.png').convert('RGBA'))
            s[..., :3] = REFLECTANCE
            Image.fromarray(s).save(stem + '_spec.png', optimize=True)
        print('blackened %s' % os.path.relpath(path, MODELS))


if __name__ == '__main__':
    main(sys.argv[1:])
