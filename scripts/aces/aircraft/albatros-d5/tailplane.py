#!/usr/bin/env python3
"""
Closes the hole under the Albatros D.Va's tailplane. The package's model lacks one triangle of the port half's
underside, beside the fuselage, where the starboard half has it: from below, the sky showed through a wedge from
the leading edge to the sternpost. The triangle is added to tail.obj, between the half's root at the sternpost, its
leading edge, and a new corner under the upper skin's own, with texture coordinates that continue its neighbours'.

    tailplane.py

Run with Python's -I, before acsurfaces.py; needs numpy. Run it again and nothing is added.
"""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                    'albatros-d5', 'tail.obj'))
CORNER = (-1.61, 0.2389, 0.218)         # the upper skin's corner at the root's leading edge, to port
ROOT = (-3.2112, 0.1904, 0.0274)        # the underside's root at the sternpost
LEAD = (-1.6766, 0.1832, 0.3757)        # the underside's leading edge, where its fan of triangles meets


def main():
    lines = open(PATH).read().split('\n')
    vi = [i for i, l in enumerate(lines) if l.startswith('v ')]
    ti = [i for i, l in enumerate(lines) if l.startswith('vt ')]
    ni = [i for i, l in enumerate(lines) if l.startswith('vn ')]
    v = np.array([[float(a) for a in lines[i].split()[1:4]] for i in vi])
    vt = np.array([[float(a) for a in lines[i].split()[1:3]] for i in ti])

    def nearest(p):
        d = np.linalg.norm(v - np.array(p), axis=1)
        if d.min() > 0.002:
            raise SystemExit('tailplane.py: no vertex at %s; the model has changed' % (p,))
        return int(np.argmin(d))
    root, lead, top = nearest(ROOT), nearest(LEAD), nearest(CORNER)
    under = np.array([v[top][0], v[lead][1], v[top][2]])
    if np.linalg.norm(v - under, axis=1).min() < 0.002:
        print('the tailplane is whole')
        return
    # the underside's faces about its leading-edge corner: their texture coordinates are flat across the half
    fan, at = [], None
    for i, l in enumerate(lines):
        if l.startswith('f '):
            c = [[int(a) for a in k.split('/')] for k in l.split()[1:]]
            if lead + 1 in [k[0] for k in c] and v[[k[0] - 1 for k in c], 1].max() < 0.2:
                fan.append(c)
                at = i
    P = np.array([[v[k[0] - 1][0], v[k[0] - 1][2], 1] for c in fan for k in c])
    UV = np.array([vt[k[1] - 1] for c in fan for k in c])
    fit = np.linalg.lstsq(P, UV, rcond=None)[0]
    uv = np.array([under[0], under[2], 1]) @ fit
    corner = {k[0]: k for c in fan for k in c}
    shade = ' '.join(lines[vi[lead]].split()[4:])
    lines.insert(ni[-1] + 1, 'vn 0.00000 -1.00000 0.00000')
    lines.insert(ti[-1] + 1, 'vt %.5f %.5f' % tuple(uv))
    lines.insert(vi[-1] + 1, ('v %.5f %.5f %.5f %s' % (*under, shade)).rstrip())
    new = '%d/%d/%d' % (len(vi) + 1, len(ti) + 1, len(ni) + 1)
    a, b = ['%d/%d/%d' % tuple(corner[k + 1]) for k in (root, lead)]
    n = np.cross(v[lead] - v[root], under - v[root])
    face = 'f %s %s %s' % ((a, b, new) if n[1] < 0 else (a, new, b))          # facing down
    lines.insert(at + 4, face)                                                  # after the fan's last face
    open(PATH, 'w').write('\n'.join(lines))
    print('the tailplane\'s underside closed with one triangle')


if __name__ == '__main__':
    main()
