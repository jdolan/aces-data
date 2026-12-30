"""greys.py SHIPPED_DIR BAKED_DIR: how a fresh bake of an aircraft's occlusion differs from the bake that it ships with.
For each OBJ of both: whether the vertexes stand where they stood, how many greys differ by more than acthin's GREY,
the most that one differs, and the materials whose faces those vertexes are corners of, most first. CPU only."""
import glob
import os
import sys
from collections import Counter

sys.path[:0] = [os.environ.get('ACES_SCRIPTS', os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert'))]
import numpy as np
import acthin

GREY = acthin.GREY
shipped, baked = (a.rstrip('/') for a in sys.argv[1:3])
total = [0, 0]
for path in sorted(glob.glob(shipped + '/*.obj')):
    other = os.path.join(baked, os.path.basename(path))
    if not os.path.exists(other):
        continue
    a, b = acthin.Mesh(path), acthin.Mesh(other)
    name = os.path.basename(path)
    if len(a.grey) != len(b.grey) or a.f.shape != b.f.shape or not np.array_equal(a.v, b.v):
        print('%-28s NOT THE SAME MODEL: %d and %d vertexes, %d and %d triangles' % (name, len(a.grey), len(b.grey), len(a.f), len(b.f)))
        continue
    if acthin.THINNED in a.head:
        print('%-28s thinned already: left as it is' % name)
        continue
    off = np.abs(a.grey - b.grey)
    differ = off > GREY
    total[0] += len(off)
    total[1] += int(differ.sum())
    if not differ.any():
        print('%-28s %6d vertexes, 0 greys differ by over %.2f (the most %.3f)%s' % (name, len(off), GREY, off.max() if len(off) else 0, '' if a.baked else ', never baked'))
        continue
    faces = differ[a.f[:, :, 3]].any(axis=1)
    by = Counter(a.material(g).split('/')[-1] for g in a.group[faces])
    lighter = int((differ & (b.grey > a.grey)).sum())
    print('%-28s %6d vertexes, %d greys differ by over %.2f (%d lighter, the most %.2f, the mean of them %.2f): %s' % (
        name, len(off), differ.sum(), GREY, lighter, off.max(), off[differ].mean(),
        ', '.join('%s %d' % kv for kv in by.most_common(4))))
print('in all: %d of %d greys differ by over %.2f' % (total[1], total[0], GREY))
