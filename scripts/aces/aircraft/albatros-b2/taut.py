#!/usr/bin/env python3
"""
Draws the Albatros B.II's wings' cloth taut over their leading edges. The conversion sags the upper side between the
ribs all the way to the nose of the section, 1.4 cm deep a centimetre behind it, so the leading edge is a row of
lumps from ahead and from below. A leading edge is wood: Malmen's Sk 1 has a straight one, and the cloth sags only
behind the front spar.

Each point of a wing's upper side within FIRM of the leading edge goes up to the ribs' height at its place along the
chord; behind that the sag comes back in by SLOPE, so that further aft nothing moves. The moved points' normals are
made again from their faces.

    taut.py

Run it with Python's -I, after trailing.py; needs numpy. Run again it changes nothing.
"""
import glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-b2'))
SKIN = 'aircraft/albatros-b2/texture'
MARK = '# acleather.py'
X, UP, ACROSS = 0, 1, 2
WINGS = [(1.0, 2.0), (-1.0, 0.3)]       # the upper wing's heights and the lower's
FIRM, SLOPE = 0.08, 0.12                # metres behind the edge with no sag; the sag let in per metre aft of that
DEEPEST = 0.03                          # a point further under the ribs than this is not sagging cloth (a tip, a cut-out)
STATION = 0.0025                        # points this near along the chord are one station


def read(path):
    lines = open(path).read().split('\n')
    end = next((i for i, l in enumerate(lines) if l.startswith(MARK)), len(lines))
    where = [i for i, l in enumerate(lines) if l.startswith('v ')]
    v = np.array([[float(a) for a in lines[i].split()[1:4]] for i in where])
    faces, material = [], None
    for i, l in enumerate(lines[:end]):
        if l.startswith('usemtl '):
            material = l.split()[1]
        elif l.startswith('f ') and material == SKIN:
            faces.append((i, [c.split('/') for c in l.split()[1:]]))
    return lines, end, where, v, faces


def upper_side(v, used, lo, hi):
    """The points of one wing's upper side, forward of mid chord: their numbers, and the leading edge's place."""
    wing = [i for i in used if lo < v[i, UP] < hi and abs(v[i, ACROSS]) > 0.4]
    if not wing:
        return [], 0.0
    edge = max(v[i, X] for i in wing)
    nose = np.mean([v[i, UP] for i in wing if v[i, X] > edge - 0.004])
    return [i for i in wing if v[i, UP] > nose + 0.005 and v[i, X] > edge - 0.6], edge


def profile(v, top):
    """The ribs' height at each station along the chord: (x, up), from the highest point at each."""
    xs = sorted(set(round(v[i, X], 4) for i in top), reverse=True)
    stations = []
    for x in xs:
        if not stations or stations[-1][0] - x > STATION:
            stations.append([x, -9.0])
    for i in top:
        k = min(range(len(stations)), key=lambda j: abs(stations[j][0] - v[i, X]))
        stations[k][1] = max(stations[k][1], v[i, UP])
    return np.array(stations)


def main():
    lines, end, where, v, faces = read(os.path.join(FOLDER, 'wing-left.obj'))
    used = sorted({int(a[0]) - 1 for _, c in faces for a in c})
    profiles = []
    for lo, hi in WINGS:
        top, edge = upper_side(v, used, lo, hi)
        profiles.append((lo, hi, edge, profile(v, top)))
    total = 0
    for path in sorted(glob.glob(os.path.join(FOLDER, 'wing-*.obj'))) + [os.path.join(FOLDER, 'albatros-b2.obj')]:
        lines, end, where, v, faces = read(path)
        used = sorted({int(a[0]) - 1 for _, c in faces for a in c})
        moved = set()
        for lo, hi, edge, stations in profiles:
            top, _ = upper_side(v, used, lo, hi)
            for i in top:
                k = int(np.argmin(np.abs(stations[:, 0] - v[i, X])))
                if abs(stations[k, 0] - v[i, X]) > STATION:
                    continue
                ribs = stations[k, 1]
                to = ribs - max(edge - v[i, X] - FIRM, 0.0) * SLOPE
                if ribs - DEEPEST < v[i, UP] < to - 2e-4:
                    v[i, UP] = to
                    moved.add(i)
        if not moved:
            continue
        for i in moved:
            lines[where[i]] = 'v %.6f %.6f %.6f' % tuple(v[i]) + ''.join(' ' + a for a in lines[where[i]].split()[4:])
        # the moved points' normals again: the mean of their faces', by area, each face turned as its own normal says
        vn = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('vn ')])
        before = sum(l.startswith('vn ') for l in lines[:end])      # the new normals go after these, before the mark
        mean = {}
        for _, c in faces:
            q = v[[int(a[0]) - 1 for a in c]]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            n = n if n @ vn[int(c[0][2]) - 1] >= 0 else -n
            for a in c:
                if int(a[0]) - 1 in moved:
                    mean[int(a[0]) - 1] = mean.get(int(a[0]) - 1, 0) + n
        fresh, number = [], {}
        for i, c in faces:
            for a in c:
                k = int(a[0]) - 1
                if k in moved:
                    if k not in number:
                        fresh.append('vn %.4f %.4f %.4f' % tuple(mean[k] / max(np.linalg.norm(mean[k]), 1e-12)))
                        number[k] = before + len(fresh)
                    a[2] = str(number[k])
            lines[i] = 'f ' + ' '.join('/'.join(a) for a in c)
        for i in range(end, len(lines)):            # acleather.py's faces: their own normals are counted past the new ones
            if lines[i].startswith('f '):
                c = [a.split('/') for a in lines[i].split()[1:]]
                for a in c:
                    if len(a) > 2 and a[2] and int(a[2]) > before:
                        a[2] = str(int(a[2]) + len(fresh))
                lines[i] = 'f ' + ' '.join('/'.join(a) for a in c)
        last = max(i for i, l in enumerate(lines[:end]) if l.startswith('vn ')) + 1
        lines[last:last] = fresh
        open(path, 'w').write('\n'.join(lines))
        print('%s: %d points drawn up' % (os.path.basename(path), len(moved)))
        total += len(moved)
    if not total:
        print('the leading edges are taut')


if __name__ == '__main__':
    main()
