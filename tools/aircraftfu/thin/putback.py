"""putback.py SEEN_DIR SHIPPED_DIR [--write]: puts back into an aircraft's thinned OBJs what they should not have lost.

SEEN_DIR holds the aircraft thinned from its unthinned models by acthin.py as it is now, triangles taken out alone: all
that anybody can see of it. SHIPPED_DIR's were thinned with --join, which also closed its cracks and moved corners by up
to 2 mm, so the two can't be compared triangle for triangle: a triangle of SEEN_DIR is there if every place on it lies
within NEAR of a triangle of the shipped part that faces the same way. One that isn't goes back whole, with its own
paint, normals and shade. Nothing else changes. Without --write it says what it would do."""
import glob, os, sys
import numpy as np
from collections import Counter
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'scripts', 'aces'))   # acweapon
sys.path.insert(0, os.environ.get('ACES_SCRIPTS', os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert')))
import acthin

NEAR = 0.003                    # metres: what --join may have moved a corner by, and half as much again
STEP = float(os.environ.get('STEP', 0.015))   # metres: how closely both are sampled; 0.004 took hours on the fleet and found 1 to 8% more
seen, shipped = sys.argv[1:3]
write = '--write' in sys.argv
total = Counter()


def missing(a, b, metre):
    """The triangles of the mesh a whose surface the mesh b hasn't."""
    na, sa = a.normals()
    nb, sb = b.normals()
    pa, pb = a.v[a.f[:, :, 0]], b.v[b.f[:, :, 0]]
    key = lambda p: [tuple(sorted(map(tuple, t))) for t in np.round(p, 4).tolist()]
    there = set(key(pb))
    ask = np.nonzero(np.array([k not in there for k in key(pa)]) & (sa > 1e-10))[0]
    if not len(ask):
        return ask, 0
    q, whose = acthin.sampled(pa[ask], STEP * metre, 40)
    q = np.concatenate([q, pa[ask].reshape(-1, 3) * 0.98 + np.repeat(pa[ask].mean(axis=1), 3, axis=0) * 0.02])
    whose = np.concatenate([whose, np.repeat(np.arange(len(ask)), 3)])
    # the triangles of b near each place, by their own box in a grid of balls: those whose ball reaches it
    middle = pb.mean(axis=1)
    reach = np.linalg.norm(pb - middle[:, None], axis=2).max(axis=1)
    held = np.zeros(len(q), bool)
    order = np.argsort(reach)
    for part in np.array_split(order, max(1, len(order) // 2000)):          # by size, so that a ball is no larger than need be
        tree = cKDTree(middle[part])
        left = np.nonzero(~held)[0]
        for i in range(0, len(left), 4000):
            mine = left[i:i + 4000]
            lists = tree.query_ball_point(q[mine], reach[part].max() + NEAR * metre)
            n = np.array([len(x) for x in lists])
            if not n.sum():
                continue
            at = np.repeat(mine, n)
            t = part[np.concatenate([np.asarray(x, int) for x in lists if x])]
            same = (na[ask[whose[at]]] * nb[t]).sum(axis=1) > 0.7
            at, t = at[same], t[same]
            plane = np.abs(((q[at] - pb[t, 0]) * nb[t]).sum(axis=1)) < NEAR * metre
            at, t = at[plane], t[plane]
            for j in range(0, len(at), 500000):
                d = acthin.apart(q[at[j:j + 500000]], pb[t[j:j + 500000], 0], pb[t[j:j + 500000], 1], pb[t[j:j + 500000], 2])
                held[at[j:j + 500000][d < NEAR * metre]] = True
    bare = np.zeros(len(ask), bool)
    np.logical_or.at(bare, whose, ~held)
    return ask[bare], len(ask)


guns = acthin.gunners(shipped)
for path in sorted(glob.glob(os.path.join(shipped, os.environ.get('PART', '*.obj')))):
    name = os.path.basename(path)
    other = os.path.join(seen, name)
    if not os.path.exists(other):
        print('  %s: not in %s' % (name, seen))
        continue
    a, b = acthin.Mesh(other), acthin.Mesh(path)
    import acweapon
    gone, asked = missing(a, b, acweapon.UNITS if name in guns else 1.0)
    total['now'] += len(b.f)
    total['back'] += len(gone)
    if not len(gone):
        continue
    p = a.v[a.f[gone][:, :, 0]]
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
    what = Counter(a.material(g).split('/')[-1] for g in a.group[gone])
    print('  %-22s %6d triangles, %5d to put back (of %d not there as they were), %.1f cm2: %s' % (
        name, len(b.f), len(gone), asked, area.sum() * 1e4, ', '.join('%s %d' % x for x in what.most_common(5))))
    if not write:
        continue
    f = a.f[gone].copy()
    f += np.array([len(b.v), len(b.vt), len(b.vn), len(b.grey)])
    group = np.zeros(len(gone), int)
    names = [b.material(g) for g in range(len(b.groups))]
    for g in np.unique(a.group[gone]):
        m = a.material(g)
        if m not in names:
            names.append(m)
            b.groups.append(a.groups[g])
        group[a.group[gone] == g] = names.index(m)
    b.v = np.concatenate([b.v, a.v]); b.vt = np.concatenate([b.vt, a.vt]); b.vn = np.concatenate([b.vn, a.vn])
    b.grey = np.concatenate([b.grey, a.grey]); b.baked = b.baked or a.baked
    b.f = np.concatenate([b.f, f]); b.group = np.concatenate([b.group, group])
    b.write(path)
print('%s: %d triangles, %d put back%s' % (os.path.basename(os.path.normpath(shipped)), total['now'], total['back'], '' if write else ' if written'))
