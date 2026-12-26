#!/usr/bin/env python3
"""
Sets the Gotha G.V's belly gun into its airframe, on its pivot in the tunnel of the floor, pointing down and aft (Jay,
26 December): the rear gunner's own Parabellum again (rear-gun.obj), turned about its grip, which is lifted so that its
muzzle is aircraft.json's belly mount's. It's no gunner's to hold, for the client draws only the gun of a gunner's
first mount: it is the gun that he swaps down to, left on its mounting.

    belly.py

Run it after acweapon.py and before acocclusion.py: run again it changes nothing. Run with Python's -I; needs numpy,
and what aclewis.py needs.
"""
import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import aclewis
from rewood import read_obj

FOLDER = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'gotha-g5')
MARK = '# gotha-g5/belly.py: the belly gun'
MUZZLE = np.array((1.10, -0.55, 0.0))       # the OBJ's axes (x forward, up, left): aircraft.json's belly mount's, in the shaft above its floor
DOWN = 30.0                                 # degrees below level, pointing aft
TIP = 0.706                                 # metres from the grip to the muzzle


def main():
    path = os.path.join(FOLDER, 'gotha-g5.obj')
    body, rest = read_obj(path)
    if MARK in body:
        print('the belly gun is in')
        return
    v, vt, vn, faces, material = [], [], [], [], None
    for s in open(os.path.join(FOLDER, 'rear-gun.obj')):
        if s.startswith('v '):
            v.append([float(a) for a in s.split()[1:4]])
        elif s.startswith('vt '):
            vt.append([float(a) for a in s.split()[1:3]])
        elif s.startswith('vn '):
            vn.append([float(a) for a in s.split()[1:4]])
        elif s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f '):
            faces.append((material, [[int(a) - 1 for a in c.split('/')] for c in s.split()[1:]]))
    # the gun lies along +x from its grip, 64 units to the metre; turned to point aft and down about its grip
    a = math.radians(DOWN)
    # turned half about the vertical to point aft, which swaps left and right, and then down by `a`
    turn = np.array(((-math.cos(a), -math.sin(a), 0.0), (-math.sin(a), math.cos(a), 0.0), (0.0, 0.0, -1.0)))
    grip = MUZZLE - turn @ np.array((TIP, 0.0, 0.0))
    fresh = {'v': [], 'vt': [], 'vn': []}
    groups = {}
    aclewis.emit.seen.clear()
    for material, corners in faces:
        for k in range(1, len(corners) - 1):
            tri = [corners[0], corners[k], corners[k + 1]]
            p = [turn @ (np.array(v[c[0]]) / 64.0) + grip for c in tri]
            n = [turn @ np.array(vn[c[2]]) for c in tri]
            t = [vt[c[1]] for c in tri]
            if np.dot(np.cross(p[1] - p[0], p[2] - p[0]), n[0] + n[1] + n[2]) < 0:
                p, n, t = [p[0], p[2], p[1]], [n[0], n[2], n[1]], [t[0], t[2], t[1]]
            groups.setdefault(material, []).extend(aclewis.emit([(p, n, t)], fresh, {'v': 0, 'vt': 0, 'vn': 0}))
    aclewis.write(path, body + [MARK], rest, fresh, groups)
    print('gotha-g5: %d faces of belly gun, its grip at %s' % (sum(len(f) for f in groups.values()), np.round(grip, 3)))


if __name__ == '__main__':
    main()
