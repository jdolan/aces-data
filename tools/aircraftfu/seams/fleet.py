"""Measures the cracks in every aircraft's parts: open edges of the mesh that lie along another open edge, not their
neighbour, 0.1 to 4 mm away. A face drawn from both sides counts once. Reads only.
fleet.py [AIRCRAFT …]   writes out/cracks.json and prints a table, worst first."""
import collections, glob, json, os, sys
import numpy as np
from scipy.spatial import cKDTree

A = os.environ.get('SEAMS_MODELS', os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'target', 'aces', 'models', 'aircraft'))
OUT = os.path.join(os.environ.get('ACES_SCRATCH', '/tmp/aircraftfu'), 'seams', 'out')
TAG = os.environ.get('SEAMS_TAG', '')
names = sys.argv[1:] or sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(A + '*/'))


def cracks(path):
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    if not len(v):
        return 0, []
    scale = 64.0 if os.path.basename(path).endswith('-gun.obj') else 1.0
    v = v / scale
    key, node = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    node = node.ravel()
    material, count, of, seen, n, normal = None, collections.Counter(), {}, set(), 0, {}
    parent = list(range(len(key)))

    def find(x):
        while parent[x] != x:
            parent[x] = x = parent[parent[x]]
        return x
    for l in lines:
        if l.startswith('usemtl '):
            material = l.split()[1].split('/')[-1]
        elif l.startswith('f '):
            ids = [int(node[int(c.split('/')[0]) - 1]) for c in l.split()[1:]]
            n += len(ids) - 2
            if frozenset(ids) in seen:
                continue
            seen.add(frozenset(ids))
            for a, b in zip(ids, ids[1:] + ids[:1]):
                if a != b:
                    e = (min(a, b), max(a, b))
                    count[e] += 1
                    of[e] = (material, ids)
                    parent[find(a)] = find(b)
    edges = np.array([e for e, k in count.items() if k == 1])
    if not len(edges):
        return n, []
    # a broad piece is a surface: its second extent is 0.3 m or more. Wires, struts, dials and guns are not.
    roots = np.array([find(x) for x in range(len(key))])
    order = np.argsort(roots, kind='stable')
    starts = np.nonzero(np.diff(roots[order], prepend=-1))[0]
    broad = {}
    for i, s in enumerate(starts):
        members = order[s:starts[i + 1] if i + 1 < len(starts) else len(order)]
        if len(members) < 4:
            continue
        p = key[members] - key[members].mean(0)
        extent = np.ptp(p @ np.linalg.svd(p, full_matrices=False)[2].T, axis=0)
        broad[int(roots[members[0]])] = bool(extent[1] >= 0.3)
    a, b = key[edges[:, 0]], key[edges[:, 1]]
    mid, length = (a + b) / 2, np.linalg.norm(b - a, axis=1)
    samples, owner = [], []
    for k in range(len(edges)):
        steps = max(int(length[k] / 0.002), 1)
        for s in np.linspace(0, 1, steps + 1):
            samples.append(a[k] + (b[k] - a[k]) * s)
            owner.append(k)
    samples, owner = np.array(samples), np.array(owner)
    tree = cKDTree(samples)
    found = []
    for k, near in enumerate(tree.query_ball_point(mid, 0.004)):
        best = np.inf
        for o in set(owner[near].tolist()):
            if o == k or edges[o, 0] in edges[k] or edges[o, 1] in edges[k]:
                continue
            d = b[o] - a[o]
            t = np.clip(np.dot(mid[k] - a[o], d) / max(d @ d, 1e-12), 0, 1)
            best = min(best, np.linalg.norm(mid[k] - (a[o] + d * t)))
        if 1e-4 <= best < 0.004:
            material, ids = of[tuple(edges[k])]
            p = key[ids]
            face = np.cross(p[1] - p[0], p[2] - p[0])
            norm = np.linalg.norm(face)
            found.append(dict(material=material, width=float(best), length=float(length[k]), at=[float(c) for c in mid[k]],
                              broad=broad.get(int(roots[edges[k, 0]]), False),
                              out=[float(c) for c in (face / norm if norm > 1e-12 else (0, 1, 0))]))
    return n, found


table = {}
for name in names:
    parts = [p for p in sorted(glob.glob(A + name + '/*.obj')) if 'propeller' not in os.path.basename(p) and not p.endswith('-post.obj')]
    if not parts:
        continue
    row = dict(triangles=0, parts={})
    for p in parts:
        n, found = cracks(p)
        row['triangles'] += n
        if found:
            row['parts'][os.path.basename(p)] = found
    table[name] = row
    every = [c for found in row['parts'].values() for c in found if c['broad']]
    by = collections.Counter()
    for part, found in row['parts'].items():
        for c in found:
            if c['broad']:
                by[part[:-4] + ':' + c['material']] += c['length']
    wide = sum(c['length'] for c in every if c['width'] >= 0.0005)
    print('%-20s %7d tris  %7.1f m of crack (%6.1f m of it 0.5 mm or wider)  %s' % (name, row['triangles'], sum(c['length'] for c in every) / 2, wide / 2,
          ', '.join('%s %.1f' % (k, m / 2) for k, m in by.most_common(4))), flush=True)
json.dump(table, open(OUT + 'cracks%s.json' % TAG, 'w'))
