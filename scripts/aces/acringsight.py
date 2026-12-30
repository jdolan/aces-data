#!/usr/bin/env python3
"""
Paints the ring sight's card as black as a gun, with a hardness of 1. Its ring was a middle grey, which a hardness
of 2.5 lit to near white.

    acringsight.py [AIRCRAFT...]   (all of them, or those named)

Run with Python's -I; needs numpy and Pillow. It takes every aircraft's ringsight.png, and keeps its cut-out.
"""
import glob, os, re, sys
import numpy as np
from PIL import Image

MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces', 'models', 'aircraft')
BLACK = (10, 11, 12)


def main(names):
    for path in sorted(glob.glob(os.path.join(MODELS, names[0] if names else '*', 'ringsight.png')) if len(names) < 2 else [os.path.join(MODELS, n, 'ringsight.png') for n in names]):
        a = np.array(Image.open(path).convert('RGBA'))
        a[..., :3] = BLACK
        Image.fromarray(a).save(path, optimize=True)
        stem = os.path.splitext(path)[0]
        if os.path.exists(stem + '_spec.png'):
            s = np.array(Image.open(stem + '_spec.png').convert('RGBA'))
            s[..., :3] = 25
            Image.fromarray(s).save(stem + '_spec.png', optimize=True)
        mat = open(stem + '.mat').read()
        open(stem + '.mat', 'w').write(re.sub(r'hardness \S+', 'hardness 1', mat))
        print('blackened %s' % os.path.relpath(path, MODELS))


if __name__ == '__main__':
    main(sys.argv[1:])
