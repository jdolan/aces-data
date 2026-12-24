#!/usr/bin/env python3
"""
Mends the Albatros C.III's upper wing at its ailerons' control slots, in the shipped wing-left.obj and
wing-right.obj. The source maps the panel inboard of each slot 6 to 12 texels out of step with the panel
outboard of it, and a sliver of wing across the slot takes the difference, so that the ribs and the paint
jog along it. The inboard panel is shifted back into step, its leading edge with its upper surface: by a few
centimetres at the slot, going to nothing toward the root, 2.6 m off.

    slot_uvs.py

Run with Python's -I; needs numpy. Run it again and nothing moves.
"""
import os
import numpy as np

WINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces',
                     'models', 'aircraft', 'albatros-c3')
SIZE = 2048
SLOT = (1.752, 1.458, 4.313)    # the slot's front corner, outboard, on the left wing (nose, up, out)
OUTBOARD = 4.29                 # the slot, out from the middle
ROOT = 1.0                      # inboard of this is the centre section, mapped of its own
PANEL_ROWS = 750                # the upper wing's panels lie this far down the atlas, in texels from its top


def mend(name, side):
    path = os.path.join(WINGS, name)
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    at = [i for i, l in enumerate(lines) if l.startswith('vt ')]
    vt = np.array([[float(a) for a in lines[i].split()[1:3]] for i in at])
    faces = [[[int(k) - 1 for k in c.split('/')] for c in l.split()[1:]] for l in lines if l.startswith('f ')]

    # the upper surface's mapping outboard of the slot, fitted over the strip of the atlas its corner lies in
    corner = int(np.argmin(np.linalg.norm(v - (SLOT[0], SLOT[1], side * SLOT[2]), axis=1)))
    strip = max(vt[c[1], 1] * SIZE for f in faces for c in f if c[0] == corner)
    upper = set()
    for f in faces:
        p = v[[c[0] for c in f]]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        high = vt[[c[1] for c in f], 1] * SIZE
        if n[1] / (np.linalg.norm(n) + 1e-12) > 0.5 and p[:, 1].min() > 1.0 and np.all((high < strip + 134) & (high > strip - 36)):
            upper |= {(c[0], c[1]) for c in f}
    q = np.array([(side * v[i, 2], v[i, 0], vt[j, 0] * SIZE) for i, j in upper])
    y, x, u = q.T
    plane = np.stack([y, x, np.ones_like(y)], 1)
    fit = np.linalg.lstsq(plane[y > OUTBOARD], u[y > OUTBOARD], rcond=None)[0]
    off = u - plane @ fit

    # how far out of step it is inboard, at each place along the span that it has corners
    inside = (y > ROOT) & (y < OUTBOARD)
    along = sorted(set(np.round(y[inside], 2)))
    steps = [ROOT] + along
    values = [0.0] + [float(np.median(off[inside & (np.abs(y - a) < 0.006)])) for a in along]
    if max(np.abs(values)) < 1.0:
        print('%s: its slot is in step' % name)
        return

    # take that off every face of the upper wing in the panels' part of the atlas, above and below: one
    # ramp along the span, so that nothing tears or bends
    moves = {}
    for f in faces:
        if v[[c[0] for c in f], 1].min() <= 1.0 or vt[[c[1] for c in f], 1].min() * SIZE <= SIZE - PANEL_ROWS:
            continue
        for k, m, *_ in f:
            span = side * v[k, 2]
            if ROOT < span < OUTBOARD:
                moves[m] = vt[m, 0] - np.interp(span, steps, values) / SIZE
    for m, to in moves.items():
        lines[at[m]] = 'vt %.6f %.6f' % (to, vt[m, 1])
    open(path, 'w').write('\n'.join(lines))
    print('%s: %d texture coordinates inboard of the slot moved, up to %.0f texels' % (name, len(moves), max(np.abs(values))))


mend('wing-left.obj', 1)
mend('wing-right.obj', -1)
