#!/usr/bin/env python3
"""
Darkens the ring sight's card to gunmetal. Its ring was painted a middle grey, which its hardness lit to near white.

    acringsight.py

Run with Python's -I; needs numpy and Pillow. It takes every aircraft's ringsight.png, keeps its cut-out, and leaves
one already dark alone.
"""
import glob, os
import numpy as np
from PIL import Image

MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces', 'models', 'aircraft')


def main():
    for path in sorted(glob.glob(os.path.join(MODELS, '*', 'ringsight.png'))):
        a = np.array(Image.open(path).convert('RGBA'))
        solid = a[..., 3] >= 128
        if a[solid][:, :3].mean() < 60:
            continue
        a[..., :3] = (30, 32, 36)
        Image.fromarray(a).save(path, optimize=True)
        spec = os.path.splitext(path)[0] + '_spec.png'
        if os.path.exists(spec):
            s = np.array(Image.open(spec).convert('RGBA'))
            s[..., :3] = 40
            Image.fromarray(s).save(spec, optimize=True)
        print('darkened %s' % os.path.relpath(path, MODELS))


if __name__ == '__main__':
    main()
