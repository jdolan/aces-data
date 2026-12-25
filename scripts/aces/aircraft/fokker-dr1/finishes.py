#!/usr/bin/env python3
"""
The Fokker Dr.I's parts that wore FlightGear's pale untinted tile, onto the materials the aircraft share: its wires,
the stub tubes on the fuselage's sides, the firewall, the plate under the guns, the wing skids' brackets, the axle's
caps and the tail skid to cast metal, which reads as grey steel on thin parts, and its tyres to rubber. And the crosses
under the lower wing, which shared the upper wing's white field, take the right half of dr1trans.png, where crosses.py
draws a cross with a white border and nothing about it. Run after a conversion, before acsurfaces.py; run again it
moves nothing.

    finishes.py

Run with Python's -I; needs numpy, scipy and Pillow.
"""
import os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import materials

AIRCRAFT = 'fokker-dr1'
MOVES = [('dirtmap', 'casting'), ('dirtmap_1a1511', 'rubber')]

FOLDER = os.path.join(materials.MODELS, 'aircraft', AIRCRAFT)


def under_crosses():
    """Moves the faces of dr1trans that lie under the lower wing half the sheet to the right."""
    for name in ('wing-left.obj', 'wing-right.obj'):
        path = os.path.join(FOLDER, name)
        lines = open(path).read().split('\n')
        v = [l.split() for l in lines if l.startswith('v ')]
        vt = [l.split() for l in lines if l.startswith('vt ')]
        added, moved, material = [], 0, None
        for n, line in enumerate(lines):
            if line.startswith('usemtl '):
                material = line.split()[1]
            if not line.startswith('f ') or material != 'aircraft/%s/dr1trans' % AIRCRAFT:
                continue
            corners = [c.split('/') for c in line.split()[1:]]
            if max(float(v[int(c[0]) - 1][2]) for c in corners) > 0.0 or \
                    max(float(vt[int(c[1]) - 1][1]) for c in corners) > 0.5:
                continue                # the upper wing's, or moved already
            for c in corners:
                u, w = vt[int(c[1]) - 1][1:3]
                added.append('vt %.5f %s' % (float(u) + 0.5, w))
                c[1] = str(len(vt) + len(added))
            lines[n] = 'f ' + ' '.join('/'.join(c) for c in corners)
            moved += 1
        if moved:
            while lines and not lines[-1]:
                lines.pop()
            open(path, 'w').write('\n'.join(lines + added) + '\n')
        print('%s: %d faces of the crosses under the lower wing moved' % (name, moved))


if __name__ == '__main__':
    for source, name in MOVES:
        materials.assign(AIRCRAFT, 'aircraft/%s/%s' % (AIRCRAFT, source), name)
    under_crosses()
