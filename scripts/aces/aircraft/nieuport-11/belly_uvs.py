#!/usr/bin/env python3
"""
Gives the Nieuport 11's belly a part of the skin of its own, flat, in the shipped OBJs. The source maps the
fuselage's underside onto the sides' edge, so that it is stretched along it. The faces of the fuselage that
look down are laid out flat, seen from below, in the free band below the sides' art (mend_skin.py paints it).

    belly_uvs.py

Run with Python's -I; needs numpy. Run it again and nothing moves.
"""
import os
import numpy as np

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces',
                   'models', 'aircraft', 'nieuport-11')
SKIN = 'aircraft/nieuport-11/texture'
SIZE = 2048
BELLY = (4, 629, 500, 749)      # the band, in texels of the sheet, columns x0..x1 and rows y0..y1
SIDES = 765                     # the fuselage's sides and decking lie above this row


def main():
    meshes = {}
    for name in ('nieuport-11.obj', 'tail.obj'):
        lines = open(os.path.join(DIR, name)).read().split('\n')
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
        chosen, material = [], None
        for k, line in enumerate(lines):
            if line.startswith('usemtl '):
                material = line.split()[1]
            elif line.startswith('f ') and material == SKIN:
                face = [[int(a) - 1 for a in c.split('/')] for c in line.split()[1:]]
                p = v[[c[0] for c in face]][:, (0, 2, 1)]   # v x up left, taken as x, left, up
                n = np.cross(p[2] - p[0], p[1] - p[0])      # and the file's faces are wound reversed
                length = np.linalg.norm(n)
                if length < 1e-12 or n[2] / length > -0.6 or p[:, 2].max() > 0.3 or np.abs(p[:, 1]).max() > 0.5:
                    continue
                rows = (1.0 - vt[[c[1] for c in face], 1] % 1.0) * SIZE
                if rows.min() >= SIDES:
                    continue
                chosen.append((k, face))
        meshes[name] = (lines, v, vt, chosen)

    points = np.concatenate([v[[c[0] for _, f in chosen for c in f]] for _, v, _, chosen in meshes.values() if chosen])
    x0, x1 = points[:, 0].min(), points[:, 0].max()
    z0, z1 = points[:, 2].min(), points[:, 2].max()         # left of the centre line
    bx0, by0, bx1, by1 = BELLY
    moved = 0
    for name, (lines, v, vt, chosen) in meshes.items():
        added, index = [], {}
        for k, face in chosen:
            rows = (1.0 - vt[[c[1] for c in face], 1] % 1.0) * SIZE
            columns = (vt[[c[1] for c in face], 0] % 1.0) * SIZE
            if (rows.min() >= by0 - 4 and rows.max() <= by1 + 4
                    and columns.min() >= bx0 - 4 and columns.max() <= bx1 + 4):
                continue                                    # it is there already
            out = []
            for i, j, n in face:
                if i not in index:
                    u = bx0 + (v[i, 0] - x0) / (x1 - x0) * (bx1 - bx0)
                    row = by0 + (v[i, 2] - z0) / (z1 - z0) * (by1 - by0)
                    index[i] = len(vt) + len(added)
                    added.append('vt %.6f %.6f' % (u / SIZE, 1.0 - row / SIZE))
                out.append('%d/%d/%d' % (i + 1, index[i] + 1, n + 1))
            lines[k] = 'f ' + ' '.join(out)
            moved += 1
        if added:
            last = max(k for k, l in enumerate(lines) if l.startswith('vt '))
            lines[last + 1:last + 1] = added
            # the faces' lines moved down below the new coordinates, which they were written after
            open(os.path.join(DIR, name), 'w').write('\n'.join(lines))
    if moved:
        print('%d faces of the belly laid flat, %.2f by %.2f m in %d by %d texels' % (moved, x1 - x0, z1 - z0,
                                                                                   bx1 - bx0, by1 - by0))
    else:
        print('the belly is flat')


if __name__ == '__main__':
    main()
