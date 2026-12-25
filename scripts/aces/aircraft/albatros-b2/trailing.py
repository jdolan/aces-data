#!/usr/bin/env python3
"""
Straightens the Albatros B.II's wings' trailing edges. The conversion's edge is a wave of 3 cm drawn with four points
to a period, which reads as saw teeth from any near view: each wing's edge points go to the mean of their own edge
(upper wing and lower wing apart), so the edge is straight and its ribs' bays flat.

    trailing.py

Run it with Python's -I; needs nothing else. Run again it changes nothing.
"""
import glob, os

FOLDER = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..',
                                       'target', 'aces', 'models', 'aircraft', 'albatros-b2'))
# (up from, up to, x from, x to): the points of each wing's edge, found by their height and by lying at the edge
EDGES = [(1.0, 2.0, 0.78, 0.83), (-1.0, 0.3, 0.81, 0.86)]


def main():
    moved = 0
    for path in sorted(glob.glob(os.path.join(FOLDER, 'wing-*.obj'))):
        lines = open(path).read().split('\n')
        for lo, hi, a, b in EDGES:
            pick = []
            for i, l in enumerate(lines):
                if l.startswith('v '):
                    p = l.split()
                    if lo < float(p[2]) < hi and a < float(p[1]) < b and abs(float(p[3])) > 0.45:
                        pick.append(i)
            if not pick:
                continue
            mean = sum(float(lines[i].split()[1]) for i in pick) / len(pick)
            for i in pick:
                p = lines[i].split()
                new = '%.5f' % mean
                if p[1] != new:
                    p[1] = new
                    lines[i] = ' '.join(p)
                    moved += 1
        open(path, 'w').write('\n'.join(lines))
    print('%d points of the trailing edges straightened' % moved)


if __name__ == '__main__':
    main()
