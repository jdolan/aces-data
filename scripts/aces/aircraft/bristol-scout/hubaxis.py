#!/usr/bin/env python3
"""Moves the Bristol Scout's propeller hub's round parts onto the propeller's axis (the x axis through the model's
origin), as acaxes.py finds them off it by 1.6 and 2.4 mm. Each round mesh of propeller-hub.obj is moved whole, across
the axis, by the offset of its own circle's centre; its normals, uvs and faces are not touched.

Run once, from the worktree's root:  python3 -I -B scripts/aces/aircraft/bristol-scout/hubaxis.py
Then `acaxes.py bristol-scout` finds only the wheels. It is a one-off on the model: a second run moves nothing."""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import acaxes

PATH = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'bristol-scout', 'propeller-hub.obj')

verts, faces = acaxes.read_obj(PATH)
u, v = acaxes.across([1, 0, 0])
move = {}
for mesh in acaxes.meshes(verts, faces):
    found = acaxes.round_mesh(np.stack([mesh @ u, mesh @ v], axis=1))
    if found and np.linalg.norm(found[0]) > 1e-4:
        offset = found[0][0] * u + found[0][1] * v
        for p in mesh:
            move[tuple(np.round(p, 5))] = offset
        print('moved %d corners by %.1f mm' % (len(mesh), 1000 * np.linalg.norm(offset)))

lines = open(PATH).read().split('\n')
for i, line in enumerate(lines):
    if line.startswith('v '):
        parts = line.split()
        x, y, z = (float(w) for w in parts[1:4])
        p = np.array((x, z, y))                 # acaxes.read_obj swaps y and z, and so do the offsets
        key = tuple(np.round(p, 5))
        if key in move:
            q = p - move[key]
            parts[1:4] = ['%.5f' % w for w in (q[0], q[2], q[1])]
            lines[i] = ' '.join(parts)
open(PATH, 'w').write('\n'.join(lines))
