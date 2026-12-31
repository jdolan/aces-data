#!/usr/bin/env python3
"""Check an aircraft's -lod and -lod2 models (#1367): no face may point against the full model's surface.

    checklod.py <aircraft>

For every face of every -lod*.obj, the twelve nearest faces of the full part (and of the control surfaces fused into it) within 0.3 m are found by their
centroids; the face is 'against' when its normal, from its winding, points the way of none of them. Prints the number
against and the number of faces, per part, and exits 1 if more than 2% of a part's faces are against.
Run with the python of ~/Coding/aces-sources/lod/venv (numpy, scipy).
"""
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def tris_of(path):
    v, f = [], []
    for l in open(path):
        w = l.split()
        if not w:
            continue
        if w[0] == 'v':
            v.append([float(x) for x in w[1:4]])
        elif w[0] == 'f':
            ids = [int(c.split('/')[0]) - 1 for c in w[1:]]
            for i in range(1, len(ids) - 1):
                f.append([ids[0], ids[i], ids[i + 1]])
    v = np.array(v, np.float64)
    f = np.array(f, np.int64).reshape(-1, 3)
    return v, f


def face_normals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    ln = np.linalg.norm(n, axis=1)
    return n / np.maximum(ln[:, None], 1e-12), ln / 2


def main():
    import json
    name = sys.argv[1]
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'target', 'aces', 'models', 'aircraft', name)
    aj = json.loads(''.join(l for l in open(os.path.join(d, 'aircraft.json')) if not l.strip().startswith('//')))
    fused = {name: [name + '.obj']}

    def walk(part, into):
        for c in part.get('parts', []):
            fused[into].append(c['model']); walk(c, into)
    for p in aj.get('parts', []):
        fused[p['model'][:-4]] = [p['model']]; walk(p, p['model'][:-4])
    for p in aj.get('propellers', []):
        fused[p['model']] = [p['model'] + '.obj']
        fused[p['model'] + '-hub'] = [p['model'] + '-hub.obj']
    bad = 0
    for base, files in fused.items():
        full = [tris_of(os.path.join(d, f)) for f in files if os.path.exists(os.path.join(d, f))]
        if not full:
            continue
        cen = np.vstack([v[f].mean(axis=1) for v, f in full if len(f)])
        nor = np.vstack([face_normals(v, f)[0] for v, f in full if len(f)])
        tree = cKDTree(cen)
        for suffix in ('-lod', '-lod2'):
            path = os.path.join(d, base + suffix + '.obj')
            if not os.path.exists(path):
                continue
            v, f = tris_of(path)
            n, area = face_normals(v, f)
            dist, j = tree.query(v[f].mean(axis=1), k=min(12, len(cen)), distance_upper_bound=0.3)
            j = np.where(j >= len(cen), 0, j)
            agree = (np.einsum('fd,fkd->fk', n, nor[j]) > 0.2) & (dist < 0.3)     # some neighbour faces the same way
            against = int(np.sum(~agree.any(axis=1) & (area > 1e-5)))
            print('%-22s %-24s %5d of %5d against' % (name, base + suffix, against, len(f)))
            if against > 0.02 * len(f):
                bad = 1
    sys.exit(bad)


main()
