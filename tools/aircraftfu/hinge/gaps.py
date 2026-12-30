"""The gap at each hinge with the surface level: how far the fixed part's skin stops from the control surface, along
the hinge line, now and before a change.  gaps.py AIRCRAFT [BEFORE_MODELS]
For each control surface: the fixed part's open edges that run along the hinge within 60 mm of the surface, and the
distance from each to the surface's nearest face; and the surface's own open edges along the hinge (it is an open
shell if it has them), with their distance to the fixed part."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert'))
import acthin
from scipy.spatial import cKDTree

NOW = os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'target', 'aces', 'models')


def along(mesh, axis):
    t, k = acthin.rims(mesh)
    a, b = mesh.v[mesh.f[t, k, 0]], mesh.v[mesh.f[t, (k + 1) % 3, 0]]
    long = np.linalg.norm(b - a, axis=1)
    ok = (long > 1e-6) & (np.abs((b - a) @ axis) >= 0.85 * long)
    return (a[ok] + b[ok]) / 2, long[ok]


def nearest(points, mesh):
    """Each point's distance to the mesh's nearest face."""
    corners = mesh.v[mesh.f[:, :, 0]]
    middle = corners.mean(axis=1)
    reach = np.linalg.norm(corners - middle[:, None], axis=2).max(axis=1)
    tree = cKDTree(middle)
    out = np.full(len(points), np.inf)
    for i, p in enumerate(points):
        ids = tree.query_ball_point(p, 0.06 + reach.max())
        if ids:
            ids = np.asarray(ids)
            out[i] = acthin.apart(np.repeat(p[None], len(ids), axis=0), corners[ids, 0], corners[ids, 1], corners[ids, 2]).min()
    return out


def measure(models, name):
    acthin.MODELS = models
    d = os.path.join(models, 'aircraft', name)
    rows = {}
    for parent, hang in sorted(acthin.hinges(d).items()):
        fixed = acthin.Mesh(os.path.join(d, parent))
        for model, pivot, axis, driver, travel in hang:
            if not os.path.exists(os.path.join(d, model)):
                continue
            surface = acthin.Mesh(os.path.join(d, model))
            axis = np.asarray(axis, float) / np.linalg.norm(axis)
            mid, long = along(fixed, axis)
            gap = nearest(mid, surface)
            near = gap < 0.015
            own, own_long = along(surface, axis)
            back = nearest(own, fixed) if len(own) else np.array([])
            own_near = back < 0.015
            rows[model] = (parent, gap[near], long[near], back[own_near], own_long[own_near], len(surface.f))
    return rows


def say(g, long):
    if not len(g):
        return 'none'
    order = np.argsort(g)
    cum = np.cumsum(long[order]) / long.sum()
    med = g[order][np.searchsorted(cum, 0.5)]
    return '%.1f mm (%.1f to %.1f) over %.2f m' % (med * 1e3, g.min() * 1e3, g.max() * 1e3, long.sum())


name = sys.argv[1]
now = measure(NOW, name)
old = measure(sys.argv[2], name) if len(sys.argv) > 2 else {}
print(name)
for model, (parent, gap, long, back, own_long, faces) in now.items():
    print('  %-22s on %-16s the fixed skin stops %s from it' % (model, parent, say(gap, long)))
    print('  %-22s    %-16s its own open edges along the hinge: %s from the fixed part; %d triangles' % ('', '', say(back, own_long), faces))
    if model in old:
        _, gap, long, back, own_long, faces = old[model]
        print('  %-22s    %-16s BEFORE: the fixed skin stopped %s; its own open edges %s; %d triangles' % ('', '', say(gap, long), say(back, own_long), faces))
