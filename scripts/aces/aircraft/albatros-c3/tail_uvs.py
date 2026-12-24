#!/usr/bin/env python3
"""
Flattens the Albatros C.III's tail mapping, in the shipped tail.obj and elevator.obj. The source maps each
half of the tailplane and elevator as a fan of triangles that lie over one another in the skin by a few
texels, so that the relief and the weathering, baked through them, take a step along each edge: short dark
ticks across the fabric. Each half's mapping is set to the flat one that fits it, within a few centimetres,
and the faces that lie elsewhere in the skin are left.

    tail_uvs.py

Run with Python's -I; needs numpy. Run it again and nothing moves.
"""
import os
import numpy as np

TAIL = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces',
                    'models', 'aircraft', 'albatros-c3')
SIZE = 2048
SKIN = 'albatros_ciii_w'
NEAR = 24           # texels: a corner farther than this off its half's flat mapping is mapped elsewhere


def flatten(name):
    path = os.path.join(TAIL, name)
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    at = [i for i, l in enumerate(lines) if l.startswith('vt ')]
    vt = np.array([[float(a) for a in lines[i].split()[1:3]] for i in at])

    # each half's corners on the level faces of the skin: (vertex, texture coordinate), the OBJ's v x up left
    halves, material = {}, None
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split('/')[-1]
        elif line.startswith('f ') and material == SKIN:
            face = [tuple(int(k) - 1 for k in c.split('/')) for c in line.split()[1:]]
            p = v[[c[0] for c in face]]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            if abs(n[1]) < 0.5 * np.linalg.norm(n):
                continue
            halves.setdefault(bool(p[:, 2].mean() > 0), set()).update((c[0], c[1]) for c in face)

    moves, most = {}, 0.0
    for corners in halves.values():
        corners = sorted(corners)
        place = np.array([(v[i, 0], abs(v[i, 2]), 1.0) for i, _ in corners])
        uv = np.array([vt[j] * SIZE for _, j in corners])
        # fitted to those near it, starting from the middle of them all, until the same are near
        miss = np.linalg.norm(uv - np.median(uv, axis=0), axis=1)
        keep = miss <= np.percentile(miss, 90)
        for _ in range(100):
            fit = np.linalg.lstsq(place[keep], uv[keep], rcond=None)[0]
            miss = np.linalg.norm(place @ fit - uv, axis=1)
            near = miss < max(NEAR, np.percentile(miss, 50))
            if np.array_equal(near, keep):
                break
            keep = near
        flat = place @ fit
        print('  %d corners, %d near, their misses up to %.1f; the rest from %.1f' % (
            len(miss), (miss < NEAR).sum(), miss[miss < NEAR].max(), miss[miss >= NEAR].min() if (miss >= NEAR).any() else 0))
        for (i, j), to, off in zip(corners, flat, np.linalg.norm(flat - uv, axis=1)):
            if off < NEAR:
                moves[i, j] = to / SIZE
                most = max(most, off)

    if most < 0.6:
        print('%s: its mapping is flat' % name)
        return

    # a coordinate of its own to each corner: the source shares one among corners at different places, the
    # fan's points above all
    added, index, material = [], {}, None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split('/')[-1]
        elif line.startswith('f ') and material == SKIN:
            face = []
            for corner in line.split()[1:]:
                i, j, n = (int(a) - 1 for a in corner.split('/'))
                if (i, j) in moves:
                    if (i, j) not in index:
                        index[i, j] = len(vt) + len(added)
                        added.append('vt %.6f %.6f' % tuple(moves[i, j]))
                    j = index[i, j]
                face.append('%d/%d/%d' % (i + 1, j + 1, n + 1))
            lines[k] = 'f ' + ' '.join(face)
    lines[at[-1] + 1:at[-1] + 1] = added
    open(path, 'w').write('\n'.join(lines))
    print('%s: %d corners flattened, up to %.0f texels' % (name, len(added), most))


for name in ('tail.obj', 'elevator.obj'):
    flatten(name)
