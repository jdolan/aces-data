#!/usr/bin/env python3
"""
Fills the Zeppelin-Staaken R.VI's instrument board. Its conversion stands three small dials on a plank before the
right-hand pilot, and leaves the source's own board, 1.3 m across the cabin behind it, bare. Here the plank goes, for
it stood before the board and hid the dials beside it; the three dials grow to a size that can be read, move onto the
board itself, and are copied along it: three at its middle, for the engines, and three before the left-hand pilot.
The copies keep the dials' material and texture coordinates, so they are the same faces.

    board.py [airframe.obj]

Run it after metals.py and before acocclusion.py. A file that holds the copies already is left as it is. Run with
Python's -I; needs numpy.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'staaken-r6'))
DIALS = 'aircraft/staaken-r6/dials'
MARK = '# staaken-r6/board.py: the dials grown, and copied onto the board'
GROW = 1.4                      # the dials' size, of the conversion's
BOARD_X = 9.227                 # just aft of the source's board's face to the pilots, in the OBJ's x
COPIES = (0.36, 0.72)           # how far toward the left each copy of the three stands, in metres
PLANK = 0.07                    # how far the plank reaches past the dials, across and up, and its depth behind them


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FOLDER, 'staaken-r6.obj')
    lines = open(path).read().split('\n')
    if MARK in lines:
        print('the board has its dials')
        return
    while lines and not lines[-1]:
        lines.pop()
    where = [k for k, l in enumerate(lines) if l.startswith('v ')]
    v = np.array([[float(a) for a in lines[k].split()[1:4]] for k in where])
    material, faces, others = None, [], []
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == DIALS:
            faces.append([c.split('/') for c in line.split()[1:]])
        elif line.startswith('f ') and material and material.endswith('/fittings'):
            others.append(k)
    if not faces:
        sys.exit('board.py: %s has no dials' % path)
    mine = sorted({int(c[0]) - 1 for f in faces for c in f})
    # the plank: the fittings' faces wholly within its reach about the dials, and a little behind them
    lo, hi = v[mine].min(0) - PLANK, v[mine].max(0) + PLANK
    lo[0], hi[0] = v[mine, 0].min() - 0.01, v[mine, 0].max() + 0.04
    plank = [k for k in others
             if all(np.all((v[int(c.split('/')[0]) - 1] >= lo) & (v[int(c.split('/')[0]) - 1] <= hi))
                    for c in lines[k].split()[1:])]
    for k in plank:
        lines[k] = None
    # each dial is the corners about one middle: the three stand apart across the cabin (the OBJ's third axis)
    across = v[mine, 2]
    order = np.argsort(across)
    gaps = np.nonzero(np.diff(across[order]) > 0.03)[0]
    groups = np.split(np.array(mine)[order], gaps + 1)
    for group in groups:
        middle = (v[group].min(0) + v[group].max(0)) / 2
        v[group] = middle + (v[group] - middle) * (1.0, GROW, GROW)
    v[mine, 0] = BOARD_X
    for i in mine:                                      # the grown dials, in place, each line's colour kept
        parts = lines[where[i]].split()
        lines[where[i]] = ' '.join(['v'] + ['%.5f' % a for a in v[i]] + parts[4:])
    added, copied = [], []
    for shift in COPIES:
        index = {}
        for i in mine:
            index[i] = len(v) + len(added) + 1
            parts = lines[where[i]].split()
            added.append(' '.join(['v', '%.5f' % BOARD_X, '%.5f' % v[i, 1], '%.5f' % (v[i, 2] + shift)] + parts[4:]))
        for f in faces:
            copied.append('f ' + ' '.join('/'.join([str(index[int(c[0]) - 1])] + c[1:]) for c in f))
    lines = [l for l in lines if l is not None] + [MARK] + added + ['usemtl ' + DIALS] + copied
    open(path, 'w').write('\n'.join(lines) + '\n')
    print('%d faces of plank gone, %d dials grown %.1f times and on the board, and %d copied along it'
          % (len(plank), len(groups), GROW, len(groups) * len(COPIES)))


if __name__ == '__main__':
    main()
