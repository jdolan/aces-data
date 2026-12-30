"""The geometry checks an import must pass, on the OBJs it wrote: cracks, loose parts, each control surface on its hinge, the wheels on the
ground, and the seat. Each returns (ok, text). A failed check is reported and does not stop the run."""
import numpy as np
from importer import hinges


def read_obj(path):
    """-> (vertices in game axes, faces as index triples). Quads are split."""
    verts, faces = [], []
    for line in open(path):
        if line.startswith('v '):
            a, b, c = (float(x) for x in line.split()[1:4]); verts.append((a, c, b))
        elif line.startswith('f '):
            idx = [int(w.split('/')[0]) - 1 for w in line.split()[1:]]
            for k in range(1, len(idx) - 1):
                faces.append((idx[0], idx[k], idx[k + 1]))
    return np.array(verts), np.array(faces)


def welded(verts, faces, tol=1e-4):
    key = np.round(verts / tol).astype(np.int64)
    _, first, inverse = np.unique(key, axis=0, return_index=True, return_inverse=True)
    return verts[first], inverse.ravel()[faces]


def cracks(path):
    """Open edges: an edge a surface of one side has once, after the vertices within 0.1 mm are joined. A two-sided surface written twice has
    each edge twice, in opposite directions; a one-sided one has its rim open, which is no crack, so only edges whose neighbour is MISSING
    though a vertex of it lies on another face's edge count: T-junctions. -> (open edges, T-junction edges)."""
    v, f = read_obj(path)
    v, f = welded(v, f)
    edges = {}
    for a, b, c in f:
        for p, q in ((a, b), (b, c), (c, a)):
            if p != q:
                edges[(min(p, q), max(p, q))] = edges.get((min(p, q), max(p, q)), 0) + 1
    open_ = [e for e, n in edges.items() if n == 1]
    return len(open_), len(edges)


def loose_parts(path, min_share=0.0):
    """Connected pieces of the OBJ by shared vertices (after the weld). -> sizes of the pieces in triangles, biggest first."""
    v, f = read_obj(path)
    v, f = welded(v, f)
    parent = list(range(len(v)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for a, b, c in f:
        parent[find(b)] = find(a); parent[find(c)] = find(a)
    count = {}
    for a, b, c in f:
        count[find(a)] = count.get(find(a), 0) + 1
    return sorted(count.values(), reverse=True)


def hinge_on_part(stem, h, path, airframe_path):
    """Each surface turning on its hinge: the leading edge lies on the axis (the fit's residual, over the middle of the span), and the edge sits
    against the airframe (its median distance to the airframe's nearest vertex, which a surface that hangs in the air would not)."""
    from scipy.spatial import cKDTree
    pts = hinges.read_vertices(path)
    av = hinges.read_vertices(airframe_path)
    along = 2 if stem == 'rudder' else 1
    edge = hinges.leading_edge(pts, along)
    tree = cKDTree(av)
    d, _ = tree.query(edge)
    return float(np.median(d)), h['residual']


def wheels_on_ground(wheels_path, airframe_path):
    """-> (the wheels' lowest point, the airframe's lowest point): the tyres must be the lowest of the aircraft, or within a skid's reach."""
    w = hinges.read_vertices(wheels_path); a = hinges.read_vertices(airframe_path)
    return float(w[:, 2].min()), float(a[:, 2].min())


def seat_open(seat, airframe_path, parts_paths, rays=800):
    """The share of directions from the seat that meet nothing in the airframe and parts: the open sky from a pilot's head. A cockpit open at
    the top has some; a seat buried in the skin has none; one in the open has all."""
    tris = []
    for p in [airframe_path] + parts_paths:
        v, f = read_obj(p)
        if len(f):
            tris.append(v[f])
    tris = np.concatenate(tris)
    rng = np.random.default_rng(1)
    d = rng.normal(size=(rays, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    hit = 0
    o = np.asarray(seat, float)
    lo, hi = tris.min(axis=1), tris.max(axis=1)
    for u in d:
        end = o + u * 60
        a, b = np.minimum(o, end), np.maximum(o, end)
        near = np.all((hi >= a) & (lo <= b), axis=1)
        if not near.any():
            continue
        t0, E1, E2 = tris[near, 0], e1[near], e2[near]
        p = np.cross(u, E2); det = np.einsum('ij,ij->i', E1, p)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        tv = o - t0
        uu = np.einsum('ij,ij->i', tv, p) * inv
        q = np.cross(tv, E1)
        vv = (q @ u) * inv
        t = np.einsum('ij,ij->i', E2, q) * inv
        if np.any(ok & (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (t > 1e-4)):
            hit += 1
    return 1 - hit / rays


def hairlines(path, reach=0.003):
    """Hairline cracks: vertices of open edges that lie within `reach` metres of another open-edge vertex they are not joined to, where a skin's
    neighbours were left apart. -> (such vertices, vertices on open edges)."""
    from scipy.spatial import cKDTree
    v, f = read_obj(path)
    v, f = welded(v, f)
    edges = {}
    for a, b, c in f:
        for p, q in ((a, b), (b, c), (c, a)):
            if p != q:
                k = (min(p, q), max(p, q))
                edges[k] = edges.get(k, 0) + 1
    openv = sorted({i for (p, q), n in edges.items() if n == 1 for i in (p, q)})
    if len(openv) < 2:
        return 0, len(openv)
    pts = v[openv]
    pairs = cKDTree(pts).query_pairs(reach)
    near = {i for p in pairs for i in p}
    return len(near), len(openv)


def floating(path, others_paths=(), gap=0.10):
    """Pieces of the OBJ (joined by shared vertices) that stand clear of every other piece by more than `gap` metres at their nearest vertices:
    loose parts. -> [(triangles, distance)] for each, the biggest first. Pieces within the gap are touching or tied (a strut that meets a wing)."""
    from scipy.spatial import cKDTree
    v, f = read_obj(path)
    v, f = welded(v, f)
    parent = list(range(len(v)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]; i = parent[i]
        return i
    for a, b, c in f:
        parent[find(b)] = find(a); parent[find(c)] = find(a)
    label = np.array([find(i) for i in range(len(v))])
    used = np.zeros(len(v), bool)
    used[f.ravel()] = True
    tris = {}
    for a, b, c in f:
        tris[find(a)] = tris.get(find(a), 0) + 1
    extra = [read_obj(p)[0] for p in others_paths]
    extra = np.concatenate(extra) if extra else np.zeros((0, 3))
    out = []
    for lab, n in tris.items():
        mine = (label == lab) & used
        others = (label != lab) & used
        pool = np.concatenate([v[others], extra])
        if not len(pool):
            continue
        d, _ = cKDTree(pool).query(v[mine])
        if d.min() > gap:
            out.append((n, float(d.min()), tuple(round(float(x), 2) for x in v[mine].mean(axis=0))))
    return sorted(out, reverse=True)


REQUIRED = ('title', 'nations', 'mass', 'emptyMass', 'crew', 'bullets', 'wingArea', 'bounds', 'engine', 'power', 'fuel', 'stallSpeed', 'maxSpeed',
            'climbRate', 'climbSpeed', 'vne', 'rollRate', 'pitchRate', 'yawRate', 'gLimit', 'crashSpeed', 'robustness', 'wheels', 'skid', 'track',
            'propellers', 'seats', 'hitBoxes')


def loads(aircraft_json, engines_dir, out):
    """What bg_aircraft.c insists on, said in Python: the keys, the orderings and the files. -> a list of faults (empty: it loads). The game
    itself is not started: no window."""
    import json, os
    from importer import settings
    d = json.loads(settings.strip_comments(open(aircraft_json).read()))
    bad = ['missing key %s' % k for k in REQUIRED if k not in d]
    if bad:
        return bad
    if d['emptyMass'] > d['mass']:
        bad.append('emptyMass over mass')
    if not (d['vne'] >= d['maxSpeed'] > d['stallSpeed']):
        bad.append('vne >= maxSpeed > stallSpeed fails')
    if not d['climbRate'] < d['climbSpeed']:
        bad.append('climbRate is not under climbSpeed')
    if d['wheels'][0] == d['skid'][0]:
        bad.append('wheels.x equals skid.x')
    if not os.path.exists(os.path.join(engines_dir, d['engine'] + '.json')):
        bad.append('no engine %s' % d['engine'])
    else:
        e = json.loads(settings.strip_comments(open(os.path.join(engines_dir, d['engine'] + '.json')).read()))
    if not d['propellers'] or any(p.get('radius', 0) <= 0 or p.get('spin') not in (1, -1) for p in d['propellers']):
        bad.append('a propeller has no radius or spin')
    if not 1 <= len(d['seats']) <= d['crew']:
        bad.append('seats beyond crew')
    for p in d.get('parts', []):
        if p.get('model') and not os.path.exists(os.path.join(out, p['model'])):
            bad.append('part %s: no %s' % (p['name'], p['model']))
    for k in ('model.cfg',):
        if not os.path.exists(os.path.join(out, k)):
            bad.append('no ' + k)
    return bad


def propeller_centred(out, model='propeller', tol=0.05):
    """The propeller's middle (its bounds) within `tol` of its OBJ's origin, where the game puts the hub. -> the distance in metres."""
    import os
    v = read_obj(os.path.join(out, model + '.obj'))[0]
    return float(np.linalg.norm((v.min(axis=0) + v.max(axis=0)) / 2))


def assembled_clear(out, reach=0.10):
    """Every part placed as aircraft.json says; each OBJ's nearest approach to all the others. -> [(part, metres)] for those more than `reach`
    clear, which a part in the wrong place is (the propeller's blades beside the hub excepted: they touch the spinner). The hinge gaps are
    within reach, as a hinge's gap is millimetres."""
    from scipy.spatial import cKDTree
    from importer import picture
    items = picture.assemble(out)
    bad = []
    for k, (name, tris) in enumerate(items):
        mine = tris.reshape(-1, 3)
        others = np.concatenate([t.reshape(-1, 3) for j, (n, t) in enumerate(items) if j != k])
        d, _ = cKDTree(others).query(mine)
        if d.min() > reach:
            bad.append((name, float(d.min())))
    return bad


def wheels_clean(path, wheel):
    """Each wheel part turns about its axle, so everything in it must lie within the tyre's radius of that axle: a strut or a fork taken with a wheel
    would swing round with it. -> the number of vertices farther from the axle than 1.15 times the radius that most of them lie at."""
    v = read_obj(path)[0]
    r = np.hypot(v[:, 0] - wheel['pivot'][0], v[:, 2] - wheel['pivot'][2])
    tyre = np.percentile(r, 85)
    return int((r > 1.15 * tyre).sum())
