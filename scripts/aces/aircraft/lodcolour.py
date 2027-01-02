#!/usr/bin/env python3
"""Check an aircraft's -lod and -lod2 models for a lost colour (a rudder gone black): no place may be much darker or lighter than the full model.

    lodcolour.py <aircraft> ... | --all

Each model's faces are coloured as the game draws them, the texture at the face's centre times its vertices' shade, and the
colour is averaged per cell of CELL metres, weighted by area, in the full model's parts and in each -lod / -lod2 model. A cell
where the two differ by more than LIMIT (on a 0-1 scale) and which holds more than MIN_AREA square metres of the lod model is
listed; the exit status is 1 if any is. A texture that cannot be found is left out of both sides.
Run with the python of ~/Coding/aces-sources/lod/venv (numpy, PIL).
"""
import collections
import glob
import os
import sys

import numpy as np
from PIL import Image

CELL, LIMIT, MIN_AREA = 1.0, 0.25, 0.2
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'target', 'aces', 'models', 'aircraft')
TEX = {}


def texture(d, mat):
    name = mat.split('/')[-1]
    for base in (d, os.path.join(ROOT, 'common')):
        for ext in ('.jpg', '.png'):
            p = os.path.join(base, name + ext)
            if os.path.exists(p):
                if p not in TEX:
                    im = Image.open(p).convert('RGB')
                    im.thumbnail((256, 256))
                    TEX[p] = np.asarray(im, float) / 255
                return TEX[p]
    return None


def load(path, d):
    """-> (centroids, areas, colours) of an OBJ's faces."""
    v, vc, vt, faces = [], [], [], []
    mat = None
    for l in open(path):
        w = l.split()
        if not w:
            continue
        if w[0] == 'v':
            v.append([float(x) for x in w[1:4]])
            vc.append([float(x) for x in w[4:7]] if len(w) >= 7 else [1, 1, 1])
        elif w[0] == 'vt':
            vt.append([float(w[1]), float(w[2])])
        elif w[0] == 'usemtl':
            mat = w[1]
        elif w[0] == 'f':
            ids = [[int(x) if x else 0 for x in c.split('/')[:2]] for c in w[1:]]
            for i in range(1, len(ids) - 1):
                faces.append((ids[0], ids[i], ids[i + 1], mat))
    v, vc, vt = np.array(v), np.array(vc), np.array(vt)
    P, A, C = [], [], []
    for mat in set(f[3] for f in faces):
        t = texture(d, mat) if mat else None
        if t is None:
            continue
        fs = [f for f in faces if f[3] == mat]
        vi = np.array([[f[k][0] - 1 for k in range(3)] for f in fs])
        ti = np.array([[f[k][1] - 1 for k in range(3)] for f in fs])
        tri = v[vi]
        area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1) / 2
        uv = vt[ti].mean(axis=1) if len(vt) and ti.min() >= 0 else np.zeros((len(fs), 2))
        h, w = t.shape[:2]
        x = np.clip((uv[:, 0] % 1) * w, 0, w - 1).astype(int)
        y = np.clip((1 - (uv[:, 1] % 1)) * h, 0, h - 1).astype(int)
        col = t[y, x] * vc[vi].mean(axis=1)
        P.append(tri.mean(axis=1)); A.append(area); C.append(col)
    if not P:
        return np.zeros((0, 3)), np.zeros(0), np.zeros((0, 3))
    return np.vstack(P), np.concatenate(A), np.vstack(C)


def cells(P, A, C):
    out = collections.defaultdict(lambda: [np.zeros(3), 0.0])
    key = np.floor(P / CELL).astype(int)
    for k, a, c in zip(map(tuple, key), A, C):
        o = out[k]; o[0] += c * a; o[1] += a
    return {k: (o[0] / o[1], o[1]) for k, o in out.items() if o[1] > 0}


def check(name):
    d = os.path.join(ROOT, name)
    full = [f for f in glob.glob(os.path.join(d, '*.obj')) if '-lod' not in os.path.basename(f) and not os.path.basename(f).startswith('propeller')]
    parts = [load(f, d) for f in full]
    parts = [p for p in parts if len(p[1])]
    if not parts:
        return []
    fc = cells(np.vstack([p[0] for p in parts]), np.concatenate([p[1] for p in parts]), np.vstack([p[2] for p in parts]))
    bad = []
    for f in sorted(glob.glob(os.path.join(d, '*-lod.obj')) + glob.glob(os.path.join(d, '*-lod2.obj'))):
        if os.path.basename(f).startswith(('propeller', 'wheels')):
            continue
        P, A, C = load(f, d)
        if not len(A):
            continue
        for k, (c, a) in cells(P, A, C).items():
            if a < MIN_AREA or k not in fc:
                continue
            diff = float(c.mean() - fc[k][0].mean())
            if abs(diff) > LIMIT:
                bad.append((os.path.basename(f), tuple(round(x * CELL, 1) for x in k), round(diff, 2), round(a, 2)))
    return bad


if __name__ == '__main__':
    names = sys.argv[1:]
    if names == ['--all']:
        names = sorted(os.listdir(ROOT))
    status = 0
    for n in names:
        if not os.path.isdir(os.path.join(ROOT, n)):
            continue
        b = check(n)
        for x in b[:6]:
            print('%-22s %-28s at %s  colour %+.2f  area %.2f' % (n, x[0], x[1], x[2], x[3]))
        print('%-22s %d cells differ' % (n, len(b)))
        status |= bool(b)
    sys.exit(status)
