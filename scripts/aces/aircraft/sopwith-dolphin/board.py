#!/usr/bin/env python3
"""
The Sopwith Dolphin's instruments, where its pilot can read them. The source's four dials stand in a row under
the decking's lip, 6 cm high and three quarters of a metre below the pilot's eye, which is above the upper
wing: the lip hides every one of them, and the guns' breeches all but the middle of what is under it. The
only way clear from the eye is a gap 9 cm wide between the breeches, on the centre line. The middle two dials are
lifted into that gap, behind the windscreen, one above the other, made a little larger and tilted to face the eye, on a
narrow board of the shared pine. The outer two stay where they are.

    board.py

Run it after finishes.py and before acocclusion.py, with Python's -I; needs numpy. Run it again and nothing
moves: dials that are tilted already are left alone.
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                     'sopwith-dolphin', 'sopwith-dolphin.obj'))
DIALS, PINE = 'aircraft/sopwith-dolphin/dials', 'woods/pine'
X, UP, ACROSS = 0, 1, 2
MIDDLE = 0.095                  # the middle two dials are within this of the centre line, metres
TO = (1.84, 0.87)               # where the pair's centre goes: forward and up
APART = 0.045                   # each dial's centre from it, along the board
TILT = np.radians(56.0)         # back from upright, to face the eye
SIZE = 1.15                     # and how much larger
HALF = (0.048, 0.092)           # the board's half width and half height
BEHIND = 0.004                  # the board, behind the dials' faces


def main():
    lines = open(PATH).read().split('\n')
    at = [i for i, s in enumerate(lines) if s.startswith('v ')]
    v = np.array([[float(a) for a in lines[i].split()[1:4]] for i in at])
    count = dict(vt=sum(s.startswith('vt ') for s in lines), vn=sum(s.startswith('vn ') for s in lines))
    faces, material = [], None
    for i, s in enumerate(lines):
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f ') and material == DIALS:
            faces.append(i)
    corners = {i: [[int(a) for a in c.split('/')] for c in lines[i].split()[1:]] for i in faces}
    mine = sorted({c[0] - 1 for i in faces for c in corners[i] if abs(v[c[0] - 1, ACROSS]) < MIDDLE})
    if not mine:
        raise SystemExit('the Dolphin has no dials on its centre line')
    if np.ptp(v[mine, X]) > 0.03:
        print('the dials are on their board already')
        return
    normal = np.array([-np.cos(TILT), np.sin(TILT), 0.0])         # aft and up, toward the eye
    rise = np.array([np.sin(TILT), np.cos(TILT), 0.0])            # up the board
    to = np.array([TO[0], TO[1], 0.0])
    # each dial about its own centre: the left one above, the right one below
    centre, lift = {}, {}
    for side, apart in ((-1, -APART), (1, APART)):
        own = [k for k in mine if v[k, ACROSS] * side > 0]
        for k in own:
            centre[k], lift[k] = (v[own].min(0) + v[own].max(0)) / 2, apart

    def place(k):
        d = (v[k] - centre[k]) * SIZE
        return to + rise * (d[UP] + lift[k]) + normal * -d[X] / SIZE + np.array([0, 0, d[ACROSS]])

    for k in mine:
        tail = lines[at[k]].split()[4:]
        lines[at[k]] = ' '.join(['v'] + ['%.5f' % a for a in place(k)] + tail)
    moved, facing = set(mine), count['vn'] + 1
    for i in faces:
        if all(c[0] - 1 in moved for c in corners[i]):
            lines[i] = 'f ' + ' '.join('%d/%d/%d' % (c[0], c[1], facing) for c in corners[i])
    # the board behind them: four corners, two faces, of the shared pine
    quad = [to - normal * BEHIND + rise * b * HALF[1] + np.array([0, 0, a * HALF[0]])
            for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    uvs = [(0.0, 0.0), (2 * HALF[0] / 1.6, 0.0), (2 * HALF[0] / 1.6, 2 * HALF[1] / 1.6), (0.0, 2 * HALF[1] / 1.6)]
    last = max(i for i, s in enumerate(lines) if s.startswith('f '))
    n, t = len(v), count['vt']
    add = ['v %.5f %.5f %.5f' % tuple(p) for p in quad] + ['vt %.6f %.6f' % uv for uv in uvs]
    add += ['vn %.5f %.5f %.5f' % tuple(normal), 'usemtl ' + PINE]
    for a, b, c in ((0, 1, 2), (0, 2, 3)):
        add.append('f ' + ' '.join('%d/%d/%d' % (n + k + 1, t + k + 1, facing) for k in (a, b, c)))
    lines[last + 1:last + 1] = add
    open(PATH, 'w').write('\n'.join(lines))
    print('%d of the dials\' corners lifted to a board at %.2f, %.2f' % (len(mine), TO[0], TO[1]))


if __name__ == '__main__':
    main()
