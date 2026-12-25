#!/usr/bin/env python3
"""
Gives the Nieuport 11's decking a part of the skin of its own, flat, in the shipped OBJs, as belly_uvs.py gives the
belly one. The source maps the fuselage's top onto the upper edge of each side's art, a few texels deep, so that it
is smeared across. The faces of the fuselage that look up are laid out flat, seen from above: those aft of the
cockpit along the band that the cabane's and the undercarriage's tubes left free, and those ahead of it in the
square that the cowling left (finishes.py took both to materials of their own). mend_skin.py paints the two.

Where each of those faces lay on the sides' art is written to deck.json beside this script, the first time: the
camouflage of the decking is carried up from there.

    deck_uvs.py

Run with Python's -I, after finishes.py; needs numpy. Run it again and nothing moves.
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DIR = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'nieuport-11')
EDGES = os.path.join(HERE, 'deck.json')
SKIN = 'aircraft/nieuport-11/texture'
SIZE = 2048
AFT = (1048, 1856, 1726, 2026)      # the decking aft of the cockpit: x along the columns, the left side lowest
FORE = (1504, 1528, 1732, 1772)     # and ahead of it: x down the rows, the left side rightmost
SPLIT = 1.1                         # metres toward the nose: where the cockpit parts the two
HALF = 0.42                         # half the fuselage's width, which each band spans
SIDES = 765                         # the fuselage's sides lie above this row of the sheet


def inside(box, columns, rows):
    return (columns.min() >= box[0] - 4 and columns.max() <= box[2] + 4
            and rows.min() >= box[1] - 4 and rows.max() <= box[3] + 4)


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
                if length < 1e-12 or n[2] / length < 0.5 or p[:, 2].min() < 0.3 or np.abs(p[:, 1]).max() > 0.5:
                    continue
                rows = (1.0 - vt[[c[1] for c in face], 1] % 1.0) * SIZE
                columns = (vt[[c[1] for c in face], 0] % 1.0) * SIZE
                if rows.max() >= SIDES and not (inside(AFT, columns, rows) or inside(FORE, columns, rows)):
                    continue
                chosen.append((k, face, inside(AFT, columns, rows) or inside(FORE, columns, rows)))
        meshes[name] = (lines, v, vt, chosen)

    points = np.concatenate([v[[c[0] for _, f, _ in chosen for c in f]] for _, v, _, chosen in meshes.values() if chosen])
    x0, x1 = points[:, 0].min(), points[:, 0].max()
    moved, edges = 0, []
    for name, (lines, v, vt, chosen) in meshes.items():
        added, index = [], {}
        for k, face, there in chosen:
            if there:
                continue
            fore = v[[c[0] for c in face], 0].mean() >= SPLIT
            out = []
            for i, j, n in face:
                edges.append([round(float(v[i, 0]), 4), round(float(v[i, 2]), 4),
                              round(float(vt[j, 0] % 1.0 * SIZE), 2), round(float((1.0 - vt[j, 1] % 1.0) * SIZE), 2)])
                if (i, fore) not in index:
                    across = (v[i, 2] + HALF) / (2 * HALF)
                    if fore:
                        column = FORE[0] + across * (FORE[2] - FORE[0])
                        row = FORE[1] + (v[i, 0] - SPLIT) / (x1 - SPLIT) * (FORE[3] - FORE[1])
                    else:
                        column = AFT[0] + (v[i, 0] - x0) / (SPLIT - x0) * (AFT[2] - AFT[0])
                        row = AFT[3] - across * (AFT[3] - AFT[1])
                    index[(i, fore)] = len(vt) + len(added)
                    added.append('vt %.6f %.6f' % (column / SIZE, 1.0 - row / SIZE))
                out.append('%d/%d/%d' % (i + 1, index[(i, fore)] + 1, n + 1))
            lines[k] = 'f ' + ' '.join(out)
            moved += 1
        if added:
            last = max(k for k, l in enumerate(lines) if l.startswith('vt '))
            lines[last + 1:last + 1] = added
            open(os.path.join(DIR, name), 'w').write('\n'.join(lines))
    if moved:
        json.dump(dict(x0=round(float(x0), 4), x1=round(float(x1), 4), split=SPLIT, half=HALF, aft=AFT, fore=FORE,
                       edges=edges), open(EDGES, 'w'))
        print('%d faces of the decking laid flat, from %.2f to %.2f m' % (moved, x0, x1))
    else:
        print('the decking is flat')


if __name__ == '__main__':
    main()
