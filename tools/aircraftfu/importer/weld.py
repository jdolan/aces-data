"""Closing hairline cracks, generally: the vertices of open edges that lie within 3 mm of one another are moved to their middle. Positions only:
no face, UV or normal changes, so no face can turn over; the largest move is half of 3 mm. Hinge gaps are far wider and stay open. (The
finished aircraft's own weld is scripts/aces/acweld.py, which needs a table of the aircraft's materials; this is what any import gets.)"""
import numpy as np
from importer import checks


def weld(path, reach=0.003):
    """-> (vertices moved, the largest move in metres)."""
    from scipy.spatial import cKDTree
    lines = open(path).read().split('\n')
    vidx = [i for i, l in enumerate(lines) if l.startswith('v ')]
    v, f = checks.read_obj(path)
    wv, wf = checks.welded(v, f)
    edges = {}
    for a, b, c in wf:
        for p, q in ((a, b), (b, c), (c, a)):
            if p != q:
                k = (min(p, q), max(p, q))
                edges[k] = edges.get(k, 0) + 1
    openv = sorted({i for (p, q), n in edges.items() if n == 1 for i in (p, q)})
    if len(openv) < 2:
        return 0, 0.0
    pts = wv[openv]
    parent = list(range(len(openv)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for a, b in cKDTree(pts).query_pairs(reach):
        parent[find(a)] = find(b)
    groups = {}
    for k in range(len(openv)):
        groups.setdefault(find(k), []).append(k)
    # the welded position -> where it goes
    target = {}
    for g in groups.values():
        if len(g) > 1:
            mid = pts[g].mean(axis=0)
            for k in g:
                target[tuple(np.round(pts[k], 5))] = mid
    moved, largest = 0, 0.0
    for i, line in zip(vidx, [lines[i] for i in vidx]):
        a, b, c = (float(x) for x in line.split()[1:4])
        key = tuple(np.round(np.array([a, c, b]), 5))                      # the file's v X Z Y is game (X, Y, Z)
        # welded() rounded to 0.1 mm: look the vertex up by the same rounding
        t = None
        for kk in (key,):
            t = target.get(kk)
        if t is None:
            continue
        d = float(np.linalg.norm(np.array([a, c, b]) - t))
        if d > 1e-7:
            lines[i] = 'v %.5f %.5f %.5f' % (t[0], t[2], t[1])
            moved += 1
            largest = max(largest, d)
    open(path, 'w').write('\n'.join(lines))
    return moved, largest
