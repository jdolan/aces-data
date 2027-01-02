#!/usr/bin/env python3
"""Puts a plain box for each car (gondola) of an airship into its 768 m model, where the collapse left none.

    lodbox.py <aircraft>

Each piece of the -lod model in a material named `cars` or `cabin` that is longer than MIN metres, and that no larger one holds, is one box,
its own size, with its material's picture at the piece's middle. Run with the python of ~/Coding/aces-sources/lod/venv (numpy).
"""
import collections
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lod2gen as G
import lodsym as S

MIN = 1.0
MATS = ('cars', 'cabin')


def run(name):
    d = os.path.join(S.ROOT, name)
    src = S.read(os.path.join(d, name + '-lod.obj'))
    boxes = []
    for idx in S.components(src.T):
        c = src.take(idx)
        m = collections.Counter(x.split('/')[-1] for x in c.M).most_common(1)[0][0]
        p = c.T.reshape(-1, 3)
        if m in MATS and (p.max(0) - p.min(0)).max() > MIN:
            boxes.append((p.min(0), p.max(0), collections.Counter(c.M).most_common(1)[0][0], c.U.reshape(-1, 2).mean(0)))
    boxes = [b for b in boxes if not any(o is not b and (o[0] <= b[0] + 1e-6).all() and (o[1] >= b[1] - 1e-6).all() for o in boxes)]
    out = []
    for lo, hi, mat, uv in boxes:
        V = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
        tris = [(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 6, 7), (2, 7, 3), (0, 4, 6), (0, 6, 2), (1, 3, 7), (1, 7, 5)]
        out.append(G.tris_to_soup(V, tris, mat, uv))
    target = os.path.join(d, name + '-lod2.obj')
    S.write(target, S.Soup.cat([S.read(target)] + out), '# far version for 768 m\n')
    return len(boxes)


if __name__ == '__main__':
    for n in sys.argv[1:]:
        print('%-20s boxes added: %d' % (n, run(n)))
