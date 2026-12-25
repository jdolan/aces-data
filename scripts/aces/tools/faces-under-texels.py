#!/usr/bin/env python3
"""
Lists the faces of an aircraft's OBJs that sample a rectangle of a skin: for a hard-edged shape in a texture that the
clean sheet does not have, which is usually another part's faces (an aileron's upright edge, an axle) lying on those
texels. Prints, for each OBJ, how many faces have their UV centre in the rectangle, by rounded normal and position.

    faces-under-texels.py TARGET/aces/models/aircraft/NAME SKIN X0 Y0 X1 Y1 [SIZE]

SKIN is part of the material's name (camel_plan); the rectangle is in texels from the top left, of a sheet SIZE wide
(2048). OBJ vertices are x, up, left. Run with Python's -I; needs numpy.
"""
import glob, os, sys
import numpy as np

folder, skin = sys.argv[1], sys.argv[2]
x0, y0, x1, y1 = (float(a) for a in sys.argv[3:7])
size = float(sys.argv[7]) if len(sys.argv) > 7 else 2048.0
for path in sorted(glob.glob(os.path.join(folder, '*.obj'))):
    v, vt, material, hits = [], [], None, {}
    for line in open(path):
        if line.startswith('v '):
            v.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('vt '):
            vt.append([float(a) for a in line.split()[1:3]])
        elif line.startswith('usemtl'):
            material = line.split()[1]
        elif line.startswith('f ') and material and skin in material:
            corners = [c.split('/') for c in line.split()[1:]]
            uv = np.array([vt[int(c[1]) - 1] for c in corners]).mean(0)
            p = np.array([v[int(c[0]) - 1] for c in corners])
            if x0 < uv[0] * size < x1 and y0 < (1 - uv[1]) * size < y1:
                n = np.cross(p[1] - p[0], p[2] - p[0])
                n /= max(np.linalg.norm(n), 1e-12)
                key = (tuple(float(a) for a in np.round(np.abs(n), 0)), tuple(float(a) for a in np.round(p.mean(0), 1)))
                hits[key] = hits.get(key, 0) + 1
    if hits:
        print(os.path.basename(path))
        for key, count in sorted(hits.items(), key=lambda kv: -kv[1])[:25]:
            print('  %4d faces, normal %s, at %s' % (count, key[0], key[1]))
