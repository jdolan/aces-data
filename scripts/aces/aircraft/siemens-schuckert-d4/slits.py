#!/usr/bin/env python3
"""
Closes the two slits in the Siemens-Schuckert D.IV's horizontal tail.

The X-Plane model cuts its tailplane and its elevator in three across the span, a centre and two ends, and the
pieces stand 3.0 mm apart at 0.4407 and 0.4437 m to each side of the centre line: a slit clean through the tail,
top to bottom and the whole chord, that showed a line of sky to whoever looked along it (the survey of 28 December:
2.3 m of it in the elevator alone). The two rows of corners across each slit match, corner for corner, within half
a millimetre in the elevator and three in the tailplane. Each pair is brought to its middle, so that the pieces
meet.

    slits.py                      # tail.obj and elevator.obj, in place

Moves corners and nothing else: no face, normal, grey or texture coordinate changes, so it runs on the model
before or after acthin.py, and a second run moves nothing.
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                       'siemens-schuckert-d4'))
ROWS = (0.4407, 0.4437)      # where the rows of corners stand, to each side, in metres
WITHIN = 0.00006             # how near its figure a corner of a row lies
PAIR = 0.003                 # how far apart, along and across the chord, the two corners of a pair may be


def close(path):
    lines = open(path).read().split('\n')
    at = [i for i, line in enumerate(lines) if line.startswith('v ')]
    points = [[float(x) for x in lines[i].split()[1:4]] for i in at]
    moved = 0
    for side in (1, -1):
        rows = [[k for k, p in enumerate(points) if abs(p[2] * side - z) < WITHIN] for z in ROWS]
        free = set(rows[1])
        for k in rows[0]:                                        # each corner and the nearest across the slit
            p = points[k]
            far = {m: max(abs(points[m][0] - p[0]), abs(points[m][1] - p[1])) for m in free}
            mate = min(far, key=far.get) if far else None
            if mate is None or far[mate] > PAIR:
                continue
            free.discard(mate)
            middle = [(p[c] + points[mate][c]) / 2 for c in range(3)]
            for m in (k, mate):
                points[m] = list(middle)
                lines[at[m]] = ' '.join(['v'] + ['%.5f' % c for c in middle] + lines[at[m]].split()[4:])
                moved += 1
    if moved:
        open(path, 'w').write('\n'.join(lines))
    return moved


if __name__ == '__main__':
    for part in ('tail.obj', 'elevator.obj'):
        print('%s: %d corners moved' % (part, close(os.path.join(MODELS, part))))
