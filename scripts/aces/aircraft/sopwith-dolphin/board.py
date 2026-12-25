#!/usr/bin/env python3
"""
The Sopwith Dolphin's instruments, where its pilot can read them. The source's four dials stand in a row under
the decking's lip, 6 cm high and three quarters of a metre below the pilot's eye, which is above the upper
wing: the lip hides every one of them, and the guns' breeches all but the middle of what is under it. The
only way clear from the eye is between the breeches: a window 13 cm wide and 8 cm high behind the windscreen, and
under it a gap 6 cm wide on the centre line, which a rod crosses 10 cm down. All four dials are lifted there, tilted
to face the eye, on a board of the shared pine in the shape of a T: two side by side in the window, one under them
and one below the rod.

    board.py

Run it after finishes.py and before acocclusion.py, with Python's -I; needs numpy. Run it again and nothing
moves: once no dial is left under the lip, they are on their board.
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                     'sopwith-dolphin', 'sopwith-dolphin.obj'))
DIALS, PINE = 'aircraft/sopwith-dolphin/dials', 'woods/pine'
X, UP, ACROSS = 0, 1, 2
LIP = 0.6                       # a dial lower than this is still under the decking's lip, metres up
TO = (1.84, 0.87)               # the board's datum: forward and up
TILT = np.radians(56.0)         # back from upright, to face the eye
# where each dial goes, outermost left first: up the board from the datum, and across
SLOTS = ((0.032, -0.033), (-0.03, 0.0), (-0.152, 0.0), (0.032, 0.033))
# the board's two planks: from and to up the board, and the half width
PLANKS = ((-0.002, 0.066, 0.066), (-0.186, -0.002, 0.034))
BEHIND = 0.004                  # the board, behind the dials' faces


def main():
    lines = open(PATH).read().split('\n')
    at_line = [i for i, s in enumerate(lines) if s.startswith('v ')]
    v = np.array([[float(a) for a in lines[i].split()[1:4]] for i in at_line])
    count = dict(vt=sum(s.startswith('vt ') for s in lines), vn=sum(s.startswith('vn ') for s in lines))
    faces, material = [], None
    for i, s in enumerate(lines):
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f ') and material == DIALS:
            faces.append(i)
    corners = {i: [[int(a) for a in c.split('/')] for c in lines[i].split()[1:]] for i in faces}
    mine = sorted({c[0] - 1 for i in faces for c in corners[i]})
    if not mine:
        raise SystemExit('the Dolphin has no dials')
    if v[mine, UP].min() > LIP:
        print('the dials are on their board already')
        return
    normal = np.array([-np.cos(TILT), np.sin(TILT), 0.0])         # aft and up, toward the eye
    rise = np.array([np.sin(TILT), np.cos(TILT), 0.0])            # up the board
    to = np.array([TO[0], TO[1], 0.0])
    # the dials, by where they stand across: each about its own centre
    order = sorted(mine, key=lambda k: v[k, ACROSS])
    groups = [g for g in np.split(np.array(order), np.where(np.diff(v[order, ACROSS]) > 0.02)[0] + 1)]
    if len(groups) != len(SLOTS):
        raise SystemExit('the Dolphin has %d dials, not %d' % (len(groups), len(SLOTS)))
    for own, (lift, across) in zip(groups, SLOTS):
        centre = (v[own].min(0) + v[own].max(0)) / 2
        for k in own:
            d = v[k] - centre
            at = to + rise * (d[UP] + lift) + normal * -d[X] + np.array([0, 0, d[ACROSS] + across])
            tail = lines[at_line[k]].split()[4:]
            lines[at_line[k]] = ' '.join(['v'] + ['%.5f' % a for a in at] + tail)
    facing = count['vn'] + 1
    for i in faces:
        lines[i] = 'f ' + ' '.join('%d/%d/%d' % (c[0], c[1], facing) for c in corners[i])
    # the board behind them: two planks of the shared pine
    last = max(i for i, s in enumerate(lines) if s.startswith('f '))
    n, t = len(v), count['vt']
    add = []
    for lo, hi, half in PLANKS:
        add += ['v %.5f %.5f %.5f' % tuple(to - normal * BEHIND + rise * b + np.array([0, 0, a * half]))
                for a, b in ((-1, lo), (1, lo), (1, hi), (-1, hi))]
        add += ['vt %.6f %.6f' % ((a * half + 0.07) / 1.6, b / 1.6) for a, b in ((-1, lo), (1, lo), (1, hi), (-1, hi))]
    add += ['vn %.5f %.5f %.5f' % tuple(normal), 'usemtl ' + PINE]
    for q in range(len(PLANKS)):
        for a, b, c in ((0, 1, 2), (0, 2, 3)):
            add.append('f ' + ' '.join('%d/%d/%d' % (n + 4 * q + k + 1, t + 4 * q + k + 1, facing) for k in (a, b, c)))
    lines[last + 1:last + 1] = add
    open(PATH, 'w').write('\n'.join(lines))
    print('%d dials lifted to a board at %.2f, %.2f' % (len(groups), TO[0], TO[1]))


if __name__ == '__main__':
    main()
