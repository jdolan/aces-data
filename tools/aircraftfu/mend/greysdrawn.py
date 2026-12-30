"""greysdrawn.py SHIPPED_DIR FRESH_DIR: as greys.py, but only for the vertexes that a face uses: how many of them differ
by over 0.02 between an aircraft's shipped bake and a fresh one, the area of the faces they stand on, and by material.
An OBJ may carry thousands of vertexes that no face uses (the Fokker Dr.I has 7,000), and those are never drawn."""
import glob
import os
import sys
sys.path[:0] = [os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert')]
import numpy as np
import acthin
total = drawn = 0
for path in sorted(glob.glob(sys.argv[1].rstrip('/') + '/*.obj')):
    name = os.path.basename(path)
    a, b = acthin.Mesh(path), acthin.Mesh(sys.argv[2].rstrip('/') + '/' + name)
    if not len(a.f):
        continue
    used = a.f[:, :, 3]
    off = np.abs(np.asarray(b.grey, float).ravel() - np.asarray(a.grey, float).ravel())
    faces = off[used].mean(axis=1)
    p = a.v[a.f[:, :, 0]]
    area = 0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    v = np.unique(used)
    n = int((off[v] > 0.02).sum())
    total, drawn = total + n, drawn + len(v)
    if n:
        by = {}
        for g in np.unique(a.group):
            m = (a.group == g) & (faces > 0.02)
            if m.any():
                k = a.material(g).split('/')[-1]
                by[k] = by.get(k, 0) + area[m].sum() * 1e4
        top = ', '.join('%s %.0f cm2' % (k, c) for k, c in sorted(by.items(), key=lambda i: -i[1])[:5])
        print('%-24s %6d drawn, %5d off, the most %.2f; %s' % (name, len(v), n, off[v].max(), top))
print('in all: %d of %d drawn greys differ by over 0.02' % (total, drawn))
