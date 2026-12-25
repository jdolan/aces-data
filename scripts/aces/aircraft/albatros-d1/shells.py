#!/usr/bin/env python3
"""
The Albatros D.I's fuselage is drawn from both sides, and the inside's faces used the outside's vertices. The
occlusion bake keeps one grey a vertex, so the dark of the cockpit's inside came out onto the top deck behind the
cockpit, as a hard dark patch with the faces' own edges. Here each face that looks inward takes vertices of its own
(welded among themselves), so that a bake shades the two shells apart. Run acocclusion.py after it.

Usage: shells.py [aces-data root]
"""
import os
import sys

import numpy as np

DATA = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))))))
OBJ = os.path.join(DATA, 'target/aces/models/aircraft/albatros-d1/albatros-d1.obj')
MATERIAL = 'albd2_f'


def main():
    lines = open(OBJ).read().split('\n')
    where = [i for i, l in enumerate(lines) if l.startswith('v ')]
    verts = np.array([[float(a) for a in lines[i].split()[1:4]] for i in where])
    faces, material = {}, None
    for i, l in enumerate(lines):
        if l.startswith('usemtl '):
            material = l.split()[1].split('/')[-1]
        elif l.startswith('f ') and material == MATERIAL:
            faces[i] = [c.split('/') for c in l.split()[1:]]
    # The inside's face lies in the outside's plane, wound against it, on two or more of its vertices (not always
    # all three: the two shells' quads are not cut along the same diagonal). Of such a pair the inward one is the
    # one whose normal looks at the fuselage's centre line.
    normal, inward, edges = {}, {}, {}
    for i, corners in faces.items():
        index = [int(c[0]) for c in corners]
        p = verts[[k - 1 for k in index]]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        normal[i] = n / max(np.linalg.norm(n), 1e-12)
        c = p.mean(0) - CENTRE
        inward[i] = n[1] * c[1] + n[2] * c[2] < 0
        for a in range(len(index)):
            edges.setdefault(frozenset((index[a], index[a - 1])), []).append(i)
    doubled = set()
    for shared in edges.values():
        for i in shared:
            if inward[i] and any(not inward[j] and normal[i] @ normal[j] < -0.95 for j in shared):
                doubled.add(i)
    inner, copies, added = 0, {}, []
    for i in sorted(doubled):
        for c in faces[i]:
            old = int(c[0])
            if old not in copies:
                copies[old] = len(where) + len(added) + 1
                added.append(lines[where[old - 1]])
            c[0] = str(copies[old])
        lines[i] = 'f ' + ' '.join('/'.join(c) for c in faces[i])
        inner += 1
    if added:
        last = where[-1]
        lines[last + 1:last + 1] = added
        open(OBJ, 'w').write('\n'.join(lines))
    print('shells: %d inward faces on %d vertices of their own' % (inner, len(added)))


# the fuselage's centre line, about which its sections are drawn: y is up
CENTRE = np.array([0.0, 0.3, 0.0])

if __name__ == '__main__':
    main()
