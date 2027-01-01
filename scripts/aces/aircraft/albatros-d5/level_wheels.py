#!/usr/bin/env python3
"""
Levels the Albatros D.Va's two wheels in wheels.obj. One tyre sat 8.6 mm higher than the other, either side of the
part's pivot, so that no pivot served both and each wheel wobbled 4.3 mm as it turned.

    level_wheels.py

Each wheel, the vertices on its side of the centre line, is moved by half the difference, so that both tyres are round
about one axle: the pivot in aircraft.json, which lies midway already and is not changed. Check with acaxes.py.
Run with Python's -I; needs numpy. Run it again and nothing moves.
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                    'albatros-d5', 'wheels.obj'))
TYRES = 'aircraft/common/rubber'


def main():
    lines = open(PATH).read().split('\n')
    rows = [i for i, l in enumerate(lines) if l.startswith('v ')]
    v = np.array([[float(a) for a in lines[i].split()[1:4]] for i in rows])
    tyre, material = set(), None
    for l in lines:
        if l.startswith('usemtl '):
            material = l.split()[1]
        elif l.startswith('f ') and material == TYRES:
            tyre.update(int(c.split('/')[0]) - 1 for c in l.split()[1:])
    tyre = np.isin(np.arange(len(v)), sorted(tyre))
    sides = [v[:, 2] > 0, v[:, 2] < 0]
    centres = [(v[s & tyre, :2].min(0) + v[s & tyre, :2].max(0)) / 2 for s in sides]
    axle = (centres[0] + centres[1]) / 2
    moved = 0.0
    for side, centre in zip(sides, centres):
        shift = axle - centre
        if np.abs(shift).max() < 2e-5:              # the file's own precision
            continue
        v[side, :2] += shift
        moved = max(moved, float(np.abs(shift).max()))
    if not moved:
        print('the wheels are level')
        return
    for i, p in zip(rows, v):
        rest = lines[i].split()[4:]                 # a vertex's colour, kept
        lines[i] = ' '.join(['v %.5f %.5f %.5f' % tuple(p)] + rest)
    open(PATH, 'w').write('\n'.join(lines))
    print('each wheel moved %.1f mm to the axle at (%.5f, %.5f)' % (moved * 1000, axle[0], axle[1]))


if __name__ == '__main__':
    main()
