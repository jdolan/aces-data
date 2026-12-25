#!/usr/bin/env python3
"""
Draws the Albatros D.Va's rudder back from the fin's wood, in its texture coordinates. The package laid the rudder's
linen against the fin's plywood in the fuselage's sheet with no margin, so that where the rudder's two pieces meet,
each one's edge fetched a little of the wood beside it: an orange line down through the cross. Each of the rudder's
corners that lies within MARGIN texels (of 1024) of wood is moved that far from it.

    rudder_seam.py [ACES_SOURCES]

Reads albatros-d5a/up/Albatros_DVa_fuselage_plywood.png (plywood.py's) for where the wood is. Run with Python's -I,
after plywood.py and before acsurfaces.py; needs numpy, scipy and Pillow. Run it again and nothing moves.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
PATH = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                    'albatros-d5', 'rudder.obj'))
MARGIN = 3.0
SLIVER = 0.001     # a face narrower than this, in metres, is a sliver


def main():
    rgb = np.asarray(Image.open(os.path.join(S, 'albatros-d5a/up/Albatros_DVa_fuselage_plywood.png')).convert('RGB'),
                     np.float32) / 255
    mx, mn = rgb.max(-1), rgb.min(-1)
    wood = ((mx - mn) / np.maximum(mx, 1e-6) > 0.3) & (rgb[..., 0] > rgb[..., 2])
    dist, (iy, ix) = ndimage.distance_transform_edt(~wood, return_indices=True)
    n = rgb.shape[0]
    lines = open(PATH).read().split('\n')
    moved = 0
    for i, line in enumerate(lines):
        if not line.startswith('vt '):
            continue
        u, v = [float(a) for a in line.split()[1:3]]
        x, y = u * n - 0.5, (1 - v) * n - 0.5
        xi, yi = int(np.clip(round(x), 0, n - 1)), int(np.clip(round(y), 0, n - 1))
        d = float(dist[yi, xi])
        if d >= MARGIN or d == 0:                   # clear of the wood, or a corner that is the wood's own
            continue
        away = np.array([xi - ix[yi, xi], yi - iy[yi, xi]], np.float64)
        away /= max(np.linalg.norm(away), 1e-9)
        x, y = np.array([x, y]) + away * (MARGIN + 0.5 - d)
        lines[i] = 'vt %.5f %.5f' % ((x + 0.5) / n, 1 - (y + 0.5) / n)
        moved += 1
    # The line itself: slivers a fifth of a millimetre wide, along the rudder's edges and across its faces, whose
    # corners all sample the sheet's corner texel. They cover nothing, and go.
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    kept, slivers = [], 0
    for line in lines:
        if line.startswith('f '):
            p = v[[int(c.split('/')[0]) - 1 for c in line.split()[1:]]]
            longest = max(np.linalg.norm(p[a] - p[b]) for a, b in ((0, 1), (1, 2), (2, 0)))
            if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) / max(longest, 1e-9) < SLIVER:
                slivers += 1
                continue
        kept.append(line)
    if moved or slivers:
        open(PATH, 'w').write('\n'.join(kept))
    if slivers:
        print('%d slivers removed from the rudder' % slivers)
    print('%d of the rudder\'s corners drawn back from the wood' % moved if moved else 'the rudder is clear of the wood')


if __name__ == '__main__':
    main()
