"""Turns the SPAD S.XIII's long exhaust pipes right side out.

About 57% of those pipes' side faces point into the tube, so the pipe reads near-black with no form. Each such face
has its winding reversed and takes the negated normal, written as new `vn` lines after the last existing one (so no
other index moves, and acleather's block at the file's end is untouched). End caps (faces along the axis) stay. A
second run finds nothing to turn.

Run from scripts/aces: python3 -I -B aircraft/spad-s13/exhaust_normals.py
"""
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OBJ = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                    'spad-s13', 'spad-s13.obj'))
ELONGATED = 8.0     # a piece this much longer than it is wide is a straight pipe
SIDE = 0.5          # a face turned this much towards the axis' perpendicular is a side face


def main():
    lines = open(OBJ).read().split('\n')
    verts, normals, faces, mat = [], [], [], None
    last_vn = -1
    for i, l in enumerate(lines):
        if l.startswith('v '):
            verts.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('vn '):
            normals.append([float(x) for x in l.split()[1:4]])
            last_vn = i
        elif l.startswith('usemtl'):
            mat = l.split()[1]
        elif l.startswith('f ') and mat.endswith('/exhaust'):
            faces.append((i, [tuple(int(x) for x in t.split('/')) for t in l.split()[1:]]))
    verts, normals = np.array(verts), np.array(normals)

    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for _, c in faces:
        for t in c[1:]:
            parent[find(t[0])] = find(c[0][0])
    pieces = {}
    for f in faces:
        pieces.setdefault(find(f[1][0][0]), []).append(f)

    added, cache, turned = [], {}, 0

    def flipped(index):
        if index not in cache:
            cache[index] = len(normals) + len(added) + 1
            added.append(-normals[index - 1])
        return cache[index]

    for piece in pieces.values():
        ids = sorted({t[0] for _, c in piece for t in c})
        p = verts[[j - 1 for j in ids]]
        mid = p.mean(0)
        _, s, vt = np.linalg.svd(p - mid)
        if s[0] / max(s[1], 1e-9) < ELONGATED:
            continue
        axis = vt[0]
        for i, c in piece:
            q = verts[[t[0] - 1 for t in c[:3]]]
            g = np.cross(q[1] - q[0], q[2] - q[0])
            n = np.linalg.norm(g)
            centre = q.mean(0) - mid
            radial = centre - axis * np.dot(centre, axis)
            if n < 1e-12 or np.linalg.norm(radial) < 1e-9:
                continue
            if abs(np.dot(g, radial)) / (n * np.linalg.norm(radial)) < SIDE or np.dot(g, radial) > 0:
                continue
            c = [c[0], c[2], c[1]] + c[3:]
            lines[i] = 'f ' + ' '.join('%d/%d/%d' % (a, b, flipped(d)) for a, b, d in c)
            turned += 1
    if added:
        lines[last_vn + 1:last_vn + 1] = ['vn %.6f %.6f %.6f' % tuple(a) for a in added]
        open(OBJ, 'w').write('\n'.join(lines))
    print('%d exhaust faces turned right side out' % turned)


main()
