#!/usr/bin/env python3
"""
Gives the Gotha G.V's fuselage a top and a bottom of their own in its skin. The source model paints the
whole fuselage from its two side views, so the faces that look up or down are slivers of them, a few texels
across a deck a metre wide: whatever the skin has there is smeared into streaks across the fuselage.

    deck.py

Run with Python's -I; needs numpy. Each such face of gotha-g5.obj and tail.obj is laid flat, as seen from
above or below, in the free band along the skin's top, which repaint.py leaves as plain fabric: the top
at 176 texels a metre and the bottom at 128 (the sides have 244, the wings 124). The surfaces recipe's
SPLITS name the two rectangles, so that they are fabric. Run it again and nothing moves: a face it moved is
no longer in the side views.
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'gotha-g5'))
FILES = ['gotha-g5.obj', 'tail.obj']
SKIN = 'aircraft/gotha-g5/texture'
SIZE = 4096
SIDES = (360, 460, 3600, 1260)      # the two side views, in the skin's texels: x0, y0, x1, y1
STEEP = 0.7                         # a face looks up or down where its normal's y is beyond this
SMEARED = 150.0                     # and is a sliver where it has fewer texels a metre than this
NOSE, TAIL, HALF = 6.12, -5.72, 0.67        # the fuselage's ends and half its width, in metres
# Where each goes: its corner in the skin's texels, and its texels a metre. Also in surfaces/gotha-g5.py.
TOP = dict(at=(6, 4), scale=176.0)
BOTTOM = dict(at=(6, 244), scale=128.0)


def main():
    total = 0
    for name in FILES:
        path = os.path.join(MODEL, name)
        lines = open(path).read().split('\n')
        v = np.array([[float(x) for x in l.split()[1:4]] for l in lines if l.startswith('v ')])
        vt = [[float(x) for x in l.split()[1:3]] for l in lines if l.startswith('vt ')]
        vn = np.array([[float(x) for x in l.split()[1:4]] for l in lines if l.startswith('vn ')])
        last = max(i for i, l in enumerate(lines) if l.startswith('vt '))
        added, moved, material = [], 0, None
        for i, l in enumerate(lines):
            if l.startswith('usemtl'):
                material = l.split()[1]
            if not l.startswith('f ') or material != SKIN:
                continue
            corners = [[int(a) for a in c.split('/')] for c in l.split()[1:]]
            p = v[[c[0] - 1 for c in corners]]
            t = np.array([vt[c[1] - 1] for c in corners])
            at = t.mean(0) * (SIZE, -SIZE) + (0, SIZE)
            if not (SIDES[0] < at[0] < SIDES[2] and SIDES[1] < at[1] < SIDES[3]):
                continue
            normal = np.cross(p[1] - p[0], p[2] - p[0])
            area = np.linalg.norm(normal) / 2
            if area < 1e-12 or abs(normal[1]) / (2 * area) <= STEEP:
                continue
            e1, e2 = t[1] - t[0], t[2] - t[0]
            texels = np.sqrt(abs(e1[0] * e2[1] - e1[1] * e2[0]) / 2 * SIZE * SIZE / area)
            if texels >= SMEARED:
                continue
            up = vn[[c[2] - 1 for c in corners], 1].mean() > 0
            place = TOP if up else BOTTOM
            new = []
            for c, q in zip(corners, p):
                x = place['at'][0] + (NOSE - q[0]) * place['scale']
                y = place['at'][1] + (q[2] + HALF) * place['scale']
                added.append('vt %.5f %.5f' % (x / SIZE, 1 - y / SIZE))
                new.append('%d/%d/%d' % (c[0], len(vt) + len(added), c[2]))
            lines[i] = 'f ' + ' '.join(new)
            moved += 1
        if moved:
            lines[last + 1:last + 1] = added
            open(path, 'w').write('\n'.join(lines))
        print('%s: %d faces laid flat' % (name, moved))
        total += moved
    return total


if __name__ == '__main__':
    main()
