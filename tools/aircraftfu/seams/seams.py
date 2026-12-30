import os
"""Lists the open edges of the hull's skin, and how far each of their corners is from another piece's open edge.
seams.py OBJ [material …]"""
import sys, collections
import numpy as np
from scipy.spatial import cKDTree

path, materials = sys.argv[1], set(sys.argv[2:]) or {'fuselage'}
lines = open(path).read().split('\n')
v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
key, node = np.unique(np.round(v, 4), axis=0, return_inverse=True)
node = node.ravel()
material, faces = None, []
for l in lines:
    if l.startswith('usemtl '):
        material = l.split()[1].split('/')[-1]
    elif l.startswith('f '):
        faces.append((material, [int(node[int(c.split('/')[0]) - 1]) for c in l.split()[1:]]))
count, mat, seen = collections.Counter(), {}, set()
parent = list(range(len(key)))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
for m, f in faces:
    if frozenset(f) in seen: continue
    seen.add(frozenset(f))
    for a, b in zip(f, f[1:] + f[:1]):
        if a != b:
            count[(min(a, b), max(a, b))] += 1
            mat[(min(a, b), max(a, b))] = m
            parent[find(a)] = find(b)
edges = np.array([e for e, n in count.items() if n == 1 and mat[e] in materials])
print(len(faces), 'faces;', len(edges), 'open edges of', sorted(materials))
nodes = np.unique(edges)
piece = np.array([find(n) for n in nodes])
# each open corner: the nearest point on an open edge of another piece
a, b = key[edges[:, 0]], key[edges[:, 1]]
samples, owner = [], []
for k in range(len(edges)):
    n = max(int(np.linalg.norm(b[k] - a[k]) / 0.005), 1)
    for s in np.linspace(0, 1, n + 1):
        samples.append(a[k] + (b[k] - a[k]) * s); owner.append(k)
samples, owner = np.array(samples), np.array(owner)
tree = cKDTree(samples)
gap = np.full(len(nodes), np.inf)
for i, n in enumerate(nodes):
    for j in tree.query_ball_point(key[n], 0.05):
        k = owner[j]
        if find(int(edges[k, 0])) == piece[i]: continue
        d = b[k] - a[k]
        t = np.clip(np.dot(key[n] - a[k], d) / max(d @ d, 1e-12), 0, 1)
        gap[i] = min(gap[i], np.linalg.norm(key[n] - (a[k] + d * t)))
print('corners on open edges:', len(nodes), '; with another piece\'s open edge within 5 cm:', int(np.isfinite(gap).sum()))
for lo, hi in ((0, 1e-4), (1e-4, 5e-4), (5e-4, 1e-3), (1e-3, 2e-3), (2e-3, 5e-3), (5e-3, 0.01), (0.01, 0.02), (0.02, 0.05)):
    sel = (gap >= lo) & (gap < hi)
    if sel.any():
        p = key[nodes[sel]]
        print('  gap %.1f..%.1f mm: %4d corners; x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f' % (lo * 1e3, hi * 1e3, sel.sum(), *[c for ax in range(3) for c in (p[:, ax].min(), p[:, ax].max())]))
np.save(os.path.join(os.environ.get('ACES_SCRATCH', '/tmp/aircraftfu'), 'seam-corners.npy'), np.column_stack((key[nodes], gap)))
# the pieces of the skin that have open edges, by size
sizes = collections.Counter(find(f[0]) for m, f in faces)
for root, n in collections.Counter(piece.tolist()).most_common(24):
    p = key[nodes[piece == root]]
    g = gap[piece == root]
    print('  piece of %5d faces: %4d open corners, %4d within 5 mm of another; x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f' % (sizes[root], n, int((g < 0.005).sum()), *[c for ax in range(3) for c in (p[:, ax].min(), p[:, ax].max())]))
