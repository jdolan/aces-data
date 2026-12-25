#!/usr/bin/env python3
"""
The Albatros D.I's tailplane, elevator, rudder and aileron edges: the faces that close a surface's edge have no
width on the sheet, and lie along the very border of the surface's island, where the picture runs out into the
sheet's ground: the edge showed as a bar code of light and dark streaks. Each such face's texture coordinates are
drawn a few texels in from the border, toward the middle of its island, onto the surface's own paint.

    edges.py

Works on the shipped OBJs, after finishes.py; a file it has done is marked, and a rerun moves nothing. New texture
coordinates are appended; no vertex and no face is added or dropped. Run with Python's -I; needs numpy and scipy.
"""
import glob, os
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                      'albatros-d1'))
SKINS = ('aircraft/albatros-d1/albd2_w', 'aircraft/albatros-d1/albd2_f')
FILES = ('tail.obj', 'elevator.obj', 'rudder.obj', 'aileron-left.obj', 'aileron-right.obj')
MARK = '# edges.py: the edge faces\' texture coordinates are drawn in from their island\'s border'
SIZE, INSET = 2048, 7           # the sheet's texels, and how many of them an edge is drawn in


def islands(tris):
    """Each triangle's island: triangles that share a texture coordinate, to a tenth of a texel."""
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    keys = [[tuple(np.round(uv * SIZE * 10).astype(int)) for uv in t] for t in tris]
    for k in keys:
        for a in k[1:]:
            parent[find(a)] = find(k[0])
    return [find(k[0]) for k in keys]


def main():
    for name in FILES:
        path = os.path.join(FOLDER, name)
        lines = open(path).read().split('\n')
        if MARK in lines:
            continue
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
        fresh, moved = [], 0
        for skin in SKINS:
            faces, material = [], None                  # (line index, corners)
            for i, line in enumerate(lines):
                if line.startswith('usemtl '):
                    material = line.split()[1]
                if line.startswith('f ') and material == skin:
                    faces.append((i, [c.split('/') for c in line.split()[1:]]))
            if not faces:
                continue
            uv = np.array([[vt[int(c[1]) - 1] for c in cs] for _, cs in faces])
            p = np.array([[v[int(c[0]) - 1] for c in cs] for _, cs in faces])
            e = uv[:, 1:] - uv[:, :1]
            texels = np.abs(e[:, 0, 0] * e[:, 1, 1] - e[:, 0, 1] * e[:, 1, 0]) / 2 * SIZE * SIZE
            area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
            thin = (texels < 0.5 * area * 100 * 100) & (area > 1e-5)     # under half a texel a square centimetre
            if not thin.any() or thin.all():
                continue
            # the middle of each island of the surface's own faces
            wide = np.flatnonzero(~thin)
            label = islands(uv[wide])
            middle = {l: uv[wide][[x == l for x in label]].reshape(-1, 2).mean(0) for l in set(label)}
            tree = cKDTree(uv[wide].reshape(-1, 2))
            for k in np.flatnonzero(thin):
                i, cs = faces[k]
                for c, at in zip(cs, uv[k]):
                    near = tree.query(at)[1] // 3
                    to = middle[label[near]] - at
                    d = np.linalg.norm(to) * SIZE
                    if d < 1e-6:
                        continue
                    new = at + to / d * min(INSET, d / 2)
                    fresh.append('vt %.5f %.5f' % tuple(new))
                    c[1] = str(len(vt) + len(fresh))
                lines[i] = 'f ' + ' '.join('/'.join(c) for c in cs)
                moved += 1
        if not moved:
            continue
        while lines and not lines[-1]:
            lines.pop()
        open(path, 'w').write('\n'.join(lines + fresh + [MARK]) + '\n')
        print('%s: %d edge faces drawn in' % (name, moved))


if __name__ == '__main__':
    main()
