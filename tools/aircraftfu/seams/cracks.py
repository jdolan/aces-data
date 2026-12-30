"""The hull's skin's open edges that lie along another open edge of it, not their neighbour: a crack, and its width.
cracks.py OBJ [least]"""
import sys, collections
import numpy as np
from scipy.spatial import cKDTree

path, least = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 5000
lines = open(path).read().split('\n')
v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
key, node = np.unique(np.round(v, 5), axis=0, return_inverse=True)
node = node.ravel()
material, faces = None, []
for l in lines:
    if l.startswith('usemtl '):
        material = l.split()[1].split('/')[-1]
    elif l.startswith('f ') and material == 'fuselage':
        faces.append([int(node[int(c.split('/')[0]) - 1]) for c in l.split()[1:]])
parent = list(range(len(key)))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
count = collections.Counter()
for f in faces:
    for a, b in zip(f, f[1:] + f[:1]):
        if a != b:
            count[(min(a, b), max(a, b))] += 1
            parent[find(a)] = find(b)
size = collections.Counter(find(f[0]) for f in faces)
big = sorted((n for n in size.values() if n >= least), reverse=True)
edges = np.array([e for e, n in count.items() if n == 1 and size[find(e[0])] >= least])
a, b = key[edges[:, 0]], key[edges[:, 1]]
mid = (a + b) / 2
samples, owner = [], []
for k in range(len(edges)):
    n = max(int(np.linalg.norm(b[k] - a[k]) / 0.002), 1)
    for s in np.linspace(0, 1, n + 1):
        samples.append(a[k] + (b[k] - a[k]) * s); owner.append(k)
samples, owner = np.array(samples), np.array(owner)
tree = cKDTree(samples)
width = np.full(len(edges), np.inf)
for k in range(len(edges)):
    for j in tree.query_ball_point(mid[k], 0.004):
        o = owner[j]
        if o == k or set(edges[o]) & set(edges[k]):
            continue
        d = b[o] - a[o]
        t = np.clip(np.dot(mid[k] - a[o], d) / max(d @ d, 1e-12), 0, 1)
        width[k] = min(width[k], np.linalg.norm(mid[k] - (a[o] + d * t)))
print('the skin\'s pieces of %d faces or more: %s; %d open edges' % (least, big, len(edges)))
cracked = np.isfinite(width)
print('open edges whose middle lies within 4 mm of another open edge: %d, %.1f m in all' % (cracked.sum(), np.linalg.norm(b - a, axis=1)[cracked].sum()))
for lo, hi in ((0, 1e-4), (1e-4, 5e-4), (5e-4, 1e-3), (1e-3, 2e-3), (2e-3, 4e-3)):
    sel = (width >= lo) & (width < hi)
    if sel.any():
        p = mid[sel]
        print('  %.1f..%.1f mm: %4d edges, %.2f m; x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f' % (lo * 1e3, hi * 1e3, sel.sum(), np.linalg.norm(b - a, axis=1)[sel].sum(), *[c for ax in range(3) for c in (p[:, ax].min(), p[:, ax].max())]))
