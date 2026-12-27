#!/usr/bin/env python3
"""
Thins an aircraft's models of the triangles that nobody can see, and of those that a flat area does not need
(Jay, 27 December, of the Sopwith Triplane, whose 1.36 million dragged the frame rate with three in view). No part
is dropped, nothing that shows moves by more than FLAT, a fifth of a millimetre, and each vertex keeps the occlusion
that was baked for it. Each OBJ of the aircraft is thinned alone, as a wing that has come away is seen alone, in
these steps:

  - the triangles with two corners at one point go, and of those that repeat another, corner for corner and wound
    the same way, the last stays: it is the one the game shows, as it draws over what lies at its own depth;
  - in the skin, which is the materials that acweld.py welds, a corner that lies along another triangle's open edge
    parts that edge in two, and two corners of open edges that all but touch are one, so that both surfaces meet in
    the same corners and no hairline shows between them. Nothing else is joined: the end of a wire is a ring of
    corners as close as a hairline is wide;
  - what can't be seen goes: the model is drawn from some hundreds of directions about it, and from the pilot's
    eye, as the game draws it, without the faces that are turned away. A triangle that is in front in none of them,
    such as the inner face of a closed wing's skin, is seen by nobody;
  - where a part's skin stops at the hinge of a control surface, a wing's at its aileron, its open edges are
    given a lip that runs on beneath the control surface's skin, so that no sky shows between the two, at rest
    or with the surface turned;
  - where the triangles about a corner lie in one plane, or in two that meet along a straight line through it, and
    the paint and the shading run evenly across them, the corner goes, and its triangles are drawn from its
    neighbour.

    acthin.py AIRCRAFT [PART.obj ...] [--report]

Run it last, after acocclusion.py, with Python's -I; needs numpy, scipy, Pillow, pygame and PyOpenGL. An OBJ thinned
once is marked, and isn't thinned again. --report counts and writes nothing. The control surfaces are thinned
first, as a lip is laid along what is left of them: thin an aircraft whole.

The occlusion is baked before, with the unseen faces in place, and acocclusion.py leaves a thinned OBJ as it is. A
face and its twin, wound the other way, share their vertexes, whose normals then cancel, so the bake leaves them in
full light: nine tenths of the Triplane's airframe. Baked afresh without the twins, its cockpit came out at half its
light, which is not how Jay tuned it.
"""
import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rewood import MODELS
from acweld import WELDS

THINNED = '# acthin.py: thinned'


class Mesh:
    """An OBJ's triangles: each corner's point, texture coordinate, normal and vertex, by their indices, and each
    triangle's group, which is a `usemtl` line of the file, in the file's order. Vertexes at one place are one point,
    which is what the triangles are joined by. A corner's vertex is the `v` line it was read from, which holds the
    occlusion baked for it, a grey: the corners that shared one still do."""

    def __init__(self, path):
        self.path = path
        self.head, v, grey, vt, vn, f, group, self.groups = [], [], [], [], [], [], [], []
        for line in open(path):
            if line.startswith('v '):
                fields = line.split()
                v.append(fields[1:4])
                grey.append(fields[4] if len(fields) > 4 else 1)
            elif line.startswith('vt '):
                vt.append(line.split()[1:3])
            elif line.startswith('vn '):
                vn.append(line.split()[1:4])
            elif line.startswith(('usemtl ', 'g ')):
                self.groups.append(line.rstrip('\n'))
            elif line.startswith('f '):
                c = [[int(x) if x else 0 for x in (p + '//').split('/')[:3]] for p in line.split()[1:]]
                for i in range(1, len(c) - 1):
                    f.append(c[0] + c[i] + c[i + 1])
                    group.append(len(self.groups) - 1)
            elif line.startswith('#'):
                self.head.append(line.rstrip('\n'))
        self.vt = np.array(vt, float).reshape(-1, 2)
        self.vn = np.array(vn, float).reshape(-1, 3)
        f = np.array(f, np.int64).reshape(-1, 3, 3) - 1
        self.group = np.array(group, np.int64)
        self.v, point = np.unique(np.round(np.array(v, float).reshape(-1, 3), 5), axis=0, return_inverse=True)
        self.f = np.concatenate([f, f[:, :, :1]], axis=2)         # [triangle, corner, (point, vt, vn, vertex)]
        self.f[:, :, 0] = point.reshape(-1)[f[:, :, 0]]
        self.grey = np.array(grey, float)                         # each vertex's
        self.baked = any(g != 1 for g in grey)

    def material(self, g):
        return self.groups[g].split(None, 1)[1].strip()

    def points(self):
        """Each triangle's corners, as points."""
        return self.f[:, :, 0]

    def normals(self):
        """Each triangle's own normal, by its winding, and twice its area."""
        p = self.v[self.f[:, :, 0]]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        size = np.linalg.norm(n, axis=1)
        return n / np.maximum(size, 1e-30)[:, None], size

    def keep(self, which):
        self.f, self.group = self.f[which], self.group[which]

    def write(self, path=None):
        # a vertex is written where its point is: two that were apart may now be at one place, as two lines still
        vertexes, corner = np.unique(self.f[:, :, [3, 0]].reshape(-1, 2), axis=0, return_inverse=True)
        used = [None] + [np.unique(self.f[:, :, k]) for k in (1, 2)]
        index = [None]
        for k in (1, 2):
            at = np.zeros((self.v, self.vt, self.vn)[k].shape[0] + 1, np.int64)
            at[used[k]] = np.arange(1, len(used[k]) + 1)
            index.append(at)
        out = [h for h in self.head if h != THINNED] + [THINNED]
        if self.baked:
            out += ['v %.5f %.5f %.5f %.2f %.2f %.2f' % (*p, g, g, g)
                    for p, g in zip(self.v[vertexes[:, 1]], self.grey[vertexes[:, 0]])]
        else:
            out += ['v %.5f %.5f %.5f' % tuple(p) for p in self.v[vertexes[:, 1]]]
        out += ['vt %.6f %.6f' % tuple(p) for p in self.vt[used[1]]]
        out += ['vn %.4f %.4f %.4f' % tuple(p) for p in self.vn[used[2]]]
        f = np.stack([corner.reshape(-1, 3) + 1] + [index[k][self.f[:, :, k]] for k in (1, 2)], axis=2)
        for g, name in enumerate(self.groups):
            mine = f[self.group == g]
            if len(mine):
                out.append(name)
                out += ['f %d/%d/%d %d/%d/%d %d/%d/%d' % tuple(t.reshape(-1)) for t in mine]
        with open(path or self.path, 'w') as file:
            file.write('\n'.join(out) + '\n')


def turned(t):
    """Each triangle's corners turned so that its least comes first: two that are wound alike then read alike."""
    first = np.argmin(t, axis=1)
    return np.stack([np.take_along_axis(t, ((first + k) % 3)[:, None], 1)[:, 0] for k in range(3)], axis=1)


def repeats(mesh, see_through):
    """Drops the triangles with two corners at one point, and all but the last of those that repeat another, wound the
    same way. A see-through material's are left: each of its layers shows."""
    t = mesh.points()
    whole = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
    t = turned(t)
    solid = ~np.isin(mesh.group, [g for g in range(len(mesh.groups)) if mesh.material(g) in see_through])
    _, inverse = np.unique(t, axis=0, return_inverse=True)
    inverse = inverse.reshape(-1)
    last = np.full(inverse.max() + 1, -1)
    np.maximum.at(last, inverse[solid], np.nonzero(solid)[0])
    keep = whole & (~solid | (last[inverse] == np.arange(len(t))))
    counts = (int((~whole).sum()), int((whole & ~keep).sum()))
    mesh.keep(keep)
    return counts


def open_edges(mesh):
    """The edges that one surface alone comes to, where a surface drawn from both sides is one: each as its two points,
    with a triangle that holds it."""
    t = mesh.points()
    faces = np.sort(t, axis=1)
    _, first = np.unique(faces, axis=0, return_index=True)        # one of each surface, whichever way it is wound
    e = np.concatenate([t[first][:, [0, 1]], t[first][:, [1, 2]], t[first][:, [2, 0]]])
    owner = np.tile(first, 3)
    e = np.sort(e, axis=1)
    u, index, count = np.unique(e, axis=0, return_index=True, return_counts=True)
    return u[count == 1], owner[index[count == 1]], u, count


def edge_keys(a, b, n):
    """A number for each edge, whichever way it runs."""
    return np.minimum(a, b) * n + np.maximum(a, b)


def split(mesh, edges, at):
    """Parts each of the edges, a pair of points, at the point given for it: every triangle that holds the edge
    becomes two, which meet at that point, with the paint, the shading and the grey of the place along the edge where
    it lies.
    A triangle that would turn over is left. One edge of a triangle at a time: returns how many were parted."""
    n = len(mesh.v)
    keys = edge_keys(edges[:, 0], edges[:, 1], n)
    order = np.argsort(keys)
    keys, at = keys[order], at[order]
    t = mesh.f[:, :, 0]
    found = np.full(len(t), -1)
    which = np.zeros(len(t), np.int64)
    for k in (2, 1, 0):
        mine = edge_keys(t[:, k], t[:, (k + 1) % 3], n)
        i = np.minimum(np.searchsorted(keys, mine), len(keys) - 1)
        hit = keys[i] == mine
        found[hit], which[hit] = i[hit], k
    rows = np.nonzero(found >= 0)[0]
    if not len(rows):
        return 0
    k = which[rows]
    f = mesh.f[rows]
    take = np.arange(len(rows))
    a, b, c = f[take, k], f[take, (k + 1) % 3], f[take, (k + 2) % 3]        # each a corner
    p = mesh.v[at[found[rows]]]
    pa, pb, pc = mesh.v[a[:, 0]], mesh.v[b[:, 0]], mesh.v[c[:, 0]]
    ab = pb - pa
    s = np.clip(((p - pa) * ab).sum(axis=1) / np.maximum((ab * ab).sum(axis=1), 1e-30), 0, 1)
    was = np.cross(ab, pc - pa)
    ok = ((np.cross(p - pa, pc - pa) * was).sum(axis=1) > 0) & ((np.cross(pb - p, pc - p) * was).sum(axis=1) > 0)
    rows, a, b, c, s, p = rows[ok], a[ok], b[ok], c[ok], s[ok], at[found[rows]][ok]
    if not len(rows):
        return 0
    vt = mesh.vt[a[:, 1]] + s[:, None] * (mesh.vt[b[:, 1]] - mesh.vt[a[:, 1]])
    vn = mesh.vn[a[:, 2]] + s[:, None] * (mesh.vn[b[:, 2]] - mesh.vn[a[:, 2]])
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-30)
    # the triangles that shared their vertexes at both ends of the edge share the one made between them
    ends = np.stack([np.minimum(a[:, 3], b[:, 3]), np.maximum(a[:, 3], b[:, 3]), p], axis=1)
    _, first, vertex = np.unique(ends, axis=0, return_index=True, return_inverse=True)
    m = np.stack([p, len(mesh.vt) + np.arange(len(rows)), len(mesh.vn) + np.arange(len(rows)),
                  len(mesh.grey) + vertex.reshape(-1)], axis=1)
    grey = mesh.grey[a[:, 3]] + s * (mesh.grey[b[:, 3]] - mesh.grey[a[:, 3]])
    mesh.grey = np.concatenate([mesh.grey, grey[first]])
    mesh.vt, mesh.vn = np.concatenate([mesh.vt, vt]), np.concatenate([mesh.vn, vn])
    mesh.f[rows] = np.stack([a, m, c], axis=1)
    mesh.f = np.concatenate([mesh.f, np.stack([m, b, c], axis=1)])
    mesh.group = np.concatenate([mesh.group, mesh.group[rows]])
    return len(rows)


def zip_edges(mesh, near, skin, see_through=()):
    """Closes the hairlines between surfaces of the skin's materials that meet without sharing their corners: a corner
    of an open edge that lies along another open edge, no farther from it than `near`, parts that edge where it lies,
    and two such corners that close are one. Returns how many edges were parted and how many corners joined."""
    from scipy.spatial import cKDTree
    parted = joined = 0
    groups = [g for g in range(len(mesh.groups)) if mesh.material(g).split('/')[-1] in skin]
    for _ in range(40 if groups else 0):
        edges, owner = open_edges(mesh)[:2]
        edges = edges[np.isin(mesh.group[owner], groups)]
        if not len(edges):
            break
        nodes = np.unique(edges)
        tree = cKDTree(mesh.v[nodes])

        # corners of open edges that all but touch are one, where no triangle turns over for it
        pairs = tree.query_pairs(near, output_type='ndarray')
        moved = 0
        if len(pairs):
            pairs = nodes[pairs]
            linked = np.isin(edge_keys(pairs[:, 0], pairs[:, 1], len(mesh.v)),
                             edge_keys(mesh.f[:, :, 0], mesh.f[:, [1, 2, 0], 0], len(mesh.v)).reshape(-1))
            d = np.linalg.norm(mesh.v[pairs[:, 0]] - mesh.v[pairs[:, 1]], axis=1)
            pairs = pairs[np.argsort(d + linked * 10)]          # the nearest first; those that share an edge last
            to = np.arange(len(mesh.v))
            taken = np.zeros(len(mesh.v), bool)
            for a, b in pairs:
                if not taken[a] and not taken[b]:
                    taken[a] = taken[b] = True
                    to[b] = a
            normal, size = mesh.normals()
            t = to[mesh.f[:, :, 0]]
            p = mesh.v[t]
            now = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
            gone = (t[:, 0] == t[:, 1]) | (t[:, 1] == t[:, 2]) | (t[:, 0] == t[:, 2])
            turns = ~gone & ((now * normal).sum(axis=1) < 0.5 * np.linalg.norm(now, axis=1)) & (size > 1e-12)
            bad = np.unique(mesh.f[turns][:, :, 0])
            to[np.isin(to, bad) | np.isin(np.arange(len(to)), bad)] = np.arange(len(to))[np.isin(to, bad) | np.isin(np.arange(len(to)), bad)]
            moved = int((to != np.arange(len(to))).sum())
            if moved:
                mesh.f[:, :, 0] = to[mesh.f[:, :, 0]]
                repeats(mesh, see_through)
                joined += moved
                continue

        # a corner along another's open edge parts it
        a, b = mesh.v[edges[:, 0]], mesh.v[edges[:, 1]]
        ab = b - a
        length = np.linalg.norm(ab, axis=1)
        close = tree.query_ball_point((a + b) / 2, length / 2 + near)
        edge = np.repeat(np.arange(len(edges)), [len(c) for c in close])
        node = nodes[np.concatenate(close).astype(np.int64)] if len(edge) else np.zeros(0, np.int64)
        p = mesh.v[node] - a[edge]
        along = (p * ab[edge]).sum(axis=1) / np.maximum(length[edge], 1e-30)
        off = np.linalg.norm(p - (along / np.maximum(length[edge], 1e-30))[:, None] * ab[edge], axis=1)
        ok = (along > near) & (along < length[edge] - near) & (off <= near) & \
            (node != edges[edge, 0]) & (node != edges[edge, 1])
        edge, node, off = edge[ok], node[ok], off[ok]
        if not len(edge):
            break
        order = np.argsort(off)
        edge, node = edge[order], node[order]
        _, first = np.unique(edge, return_index=True)
        done = split(mesh, edges[edge[first]], node[first])
        if not done:
            break
        parted += done
    return parted, joined


def apart(p, a, b, c):
    """How far each point is from the triangle of the three corners given for it: arrays of points, of shapes that
    broadcast."""
    ab, ac, ap = b - a, c - a, p - a
    n = np.cross(ab, ac)
    size = np.linalg.norm(n, axis=-1)
    whole = size > 1e-14
    n = n / np.where(whole, size, 1)[..., None]
    h = (ap * n).sum(axis=-1)
    q = ap - h[..., None] * n
    d00, d01, d11 = (ab * ab).sum(axis=-1), (ab * ac).sum(axis=-1), (ac * ac).sum(axis=-1)
    d20, d21 = (q * ab).sum(axis=-1), (q * ac).sum(axis=-1)
    det = np.where(whole, d00 * d11 - d01 * d01, 1)
    v, w = (d11 * d20 - d01 * d21) / det, (d00 * d21 - d01 * d20) / det
    within = whole & (v >= 0) & (w >= 0) & (v + w <= 1)

    def edge(e, r):
        t = np.clip((r * e).sum(axis=-1) / np.maximum((e * e).sum(axis=-1), 1e-30), 0, 1)
        return np.linalg.norm(r - t[..., None] * e, axis=-1)
    return np.where(within, np.abs(h), np.minimum(np.minimum(edge(ab, ap), edge(ac, ap)), edge(c - b, p - b)))


def distances(points, triangles):
    """How far each point is from each triangle."""
    return apart(points[:, None], triangles[None, :, 0], triangles[None, :, 1], triangles[None, :, 2])


JOINT = 0.008            # how near a control surface an open edge is given a lip, in metres
LIP = 0.02               # how far the lip reaches: across the gap, and as far again as the surface's edge travels
SINK = 0.002             # and how deep beneath its own surface it ends, toward the hinge
ALONG = 0.85             # an edge runs along a hinge whose direction and its own make this cosine or more


def rims(mesh):
    """The open edges, each as the triangle it belongs to and which of that triangle's edges it is, so that its
    winding is known. An edge is open that one surface alone comes to; a surface drawn from both sides has an open
    edge to each."""
    t = mesh.points()
    _, surface = np.unique(np.sort(t, axis=1), axis=0, return_inverse=True)
    key = edge_keys(t.reshape(-1), t[:, [1, 2, 0]].reshape(-1), len(mesh.v))
    pairs = np.unique(np.stack([key, np.repeat(surface.reshape(-1), 3)], axis=1), axis=0)
    keys, count = np.unique(pairs[:, 0], return_counts=True)
    lone = np.nonzero(np.isin(key, keys[count == 1]))[0]
    return lone // 3, lone % 3


def lips(mesh, hinges, skin=(), see_through=()):
    """Gives each open edge that runs along the hinge of a control surface, within JOINT of it, a lip: two triangles
    that carry its own surface on beneath the control surface's, LIP far and ending SINK deep, in the paint of the
    edge itself. A wing's skin stops where its aileron's begins, as the fin's does at the rudder's: edge to edge at
    best, some millimetres short at worst, and neither part is closed behind the edge. The sky shows between them as
    a hairline at rest, through the roundels on the Triplane, and as a slot once the surface turns and its edge
    swings away. The two can't share corners, as one of them moves.

    The hinges are the control surfaces that hang from this part: the mesh of each, a point on its hinge line and
    the line's direction. Of the materials, only the skin's take lips, where a skin is named. Returns how many edges
    were given one."""
    from scipy.spatial import cKDTree
    t, k = rims(mesh)
    names = [mesh.material(g).split('/')[-1] for g in range(len(mesh.groups))]
    takes = np.array([n not in see_through and (not skin or n in skin) for n in names], bool)
    normal, size = mesh.normals()
    which = takes[mesh.group[t]] & (size[t] > 1e-12)
    t, k = t[which], k[which]
    a, b = mesh.f[t, k], mesh.f[t, (k + 1) % 3]                    # each a corner
    pa, pb = mesh.v[a[:, 0]], mesh.v[b[:, 0]]
    out = np.cross(pb - pa, normal[t])                             # in the surface, away from the triangle
    long = np.linalg.norm(out, axis=1)                             # the normal is a unit, so the edge is as long
    points = np.concatenate([pa, pb, (pa + pb) / 2])               # an edge is near what its ends and middle are
    tree = cKDTree(points)
    under = np.zeros((len(t), 3))
    given = np.zeros(len(t), bool)
    for other, pivot, axis in hinges:
        axis = np.asarray(axis, float) / np.linalg.norm(axis)
        corners = other.v[other.points()]
        middle = corners.mean(axis=1)
        found = tree.query_ball_point(middle, np.linalg.norm(corners - middle[:, None], axis=2).max(axis=1) + JOINT)
        triangle = np.repeat(np.arange(len(found)), [len(f) for f in found])
        if not len(triangle):
            continue
        point = np.concatenate([np.asarray(f, np.int64) for f in found])
        close = np.zeros(len(points), bool)
        close[point[apart(points[point], corners[triangle, 0], corners[triangle, 1], corners[triangle, 2]) <= JOINT]] = True
        near = close.reshape(3, -1).all(axis=0) & ~given & (long > 1e-9)
        near &= np.abs((pb - pa) @ axis) >= ALONG * long
        to_hinge = np.asarray(pivot, float) - (pa + pb) / 2
        to_hinge -= (to_hinge @ axis)[:, None] * axis              # from the edge to the hinge line, squarely
        inward = np.sign((to_hinge * normal[t]).sum(axis=1))[:, None] * normal[t]
        under[near] = (LIP * out / np.maximum(long, 1e-9)[:, None] + SINK * inward)[near]
        given |= near
    if not given.any():
        return 0
    a, b, pa, pb, under = a[given], b[given], pa[given], pb[given], under[given]
    count = len(a)
    first = len(mesh.v)
    mesh.v = np.concatenate([mesh.v, np.round(pa + under, 5), np.round(pb + under, 5)])
    far_a, far_b = a.copy(), b.copy()                              # the edge's own paint, shading and grey
    far_a[:, 0], far_b[:, 0] = first + np.arange(count), first + count + np.arange(count)
    mesh.f = np.concatenate([mesh.f, np.stack([a, far_a, far_b], axis=1), np.stack([a, far_b, b], axis=1)])
    mesh.group = np.concatenate([mesh.group, mesh.group[t[given]], mesh.group[t[given]]])
    return count


def hinges(directory):
    """The control surfaces that hang from each model, by the aircraft.json: for a wing its ailerons, for the tail
    its rudder and elevators. Each is its model, a point on its hinge line and the line's direction, in an OBJ's
    axes."""
    import acjson
    path = acjson.aircraft_json(directory)
    if not os.path.exists(path):
        return {}
    flat = acjson.flatten(acjson.load(path)[0].get('parts') or [])
    model = {part['name']: part.get('model') for part in flat}
    hang = {}
    for part in flat:
        parent = model.get(part['parent']) if part['parent'] else os.path.basename(directory) + '.obj'
        if part.get('model') and parent and part.get('travel') and part.get('axis'):
            (x, y, z), (i, j, k) = part['pivot'], part['axis']     # x forward, y left, z up: an OBJ's are x, up, left
            hang.setdefault(parent, []).append((part['model'], (float(x), float(z), float(y)),
                                                (float(i), float(k), float(j))))
    return hang


DIRECTIONS = 600         # how many ways each model is looked at from outside
CELL = 0.00025           # the size of a cell of the picture it is drawn into, in metres, where the model allows it
CELLS = 4096             # the cells across a picture, and
TILES = 4                # the most pictures across the model: it is drawn in tiles, each a picture
EYE_CELLS = 2048         # the cells across each of the six ways the pilot looks
LEAN = 0.2               # how far the pilot's head leans from where the eye rests, in metres
SMALL = 4.0              # a triangle of fewer cells than this may show and yet never be drawn
RINGS = 3                # how many triangles deep the small ones are kept beside one that is drawn


def directions(count):
    """Directions spread evenly about a sphere."""
    i = np.arange(count) + 0.5
    polar, turn = np.arccos(1 - 2 * i / count), math.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.sin(polar) * np.cos(turn), np.cos(polar), np.sin(polar) * np.sin(turn)], axis=1)


class Pictures:
    """Draws triangles as the game does, the faces turned away left out, each in a colour that is its number, and
    reads back which were drawn."""

    def __init__(self, cells):
        # the window is hidden, but without this the program comes to the front, and takes the keys from whoever types
        os.environ.setdefault('SDL_MAC_BACKGROUND_APP', '1')
        import pygame
        from OpenGL import GL
        self.GL, self.cells = GL, cells
        if not pygame.get_init() or not pygame.display.get_surface():
            pygame.init()
            pygame.display.set_mode((64, 64), pygame.OPENGL | pygame.HIDDEN)
        self.buffer = GL.glGenFramebuffers(1)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.buffer)
        self.colour, self.depth = GL.glGenTextures(1), GL.glGenRenderbuffers(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, self.colour)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, cells, cells, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST)
        GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, self.colour, 0)
        GL.glBindRenderbuffer(GL.GL_RENDERBUFFER, self.depth)
        GL.glRenderbufferStorage(GL.GL_RENDERBUFFER, GL.GL_DEPTH_COMPONENT24, cells, cells)
        GL.glFramebufferRenderbuffer(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_RENDERBUFFER, self.depth)
        assert GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
        GL.glViewport(0, 0, cells, cells)
        for off in (GL.GL_LIGHTING, GL.GL_DITHER, GL.GL_BLEND, GL.GL_MULTISAMPLE, GL.GL_TEXTURE_2D):
            GL.glDisable(off)
        GL.glShadeModel(GL.GL_FLAT)
        GL.glEnable(GL.GL_DEPTH_TEST)
        GL.glDepthFunc(GL.GL_LESS)
        GL.glFrontFace(GL.GL_CCW)
        GL.glCullFace(GL.GL_BACK)
        GL.glEnable(GL.GL_CULL_FACE)
        GL.glClearColor(1, 1, 1, 1)
        GL.glPixelStorei(GL.GL_PACK_ALIGNMENT, 1)
        GL.glEnableClientState(GL.GL_VERTEX_ARRAY)
        GL.glEnableClientState(GL.GL_COLOR_ARRAY)
        self.at, self.ids = GL.glGenBuffers(1), GL.glGenBuffers(1)
        self.count = self.most = 0

    def load(self, corners, numbers, most):
        """The triangles that are drawn, by their corners' positions, and each one's number, below `most`."""
        GL = self.GL
        at = np.ascontiguousarray(corners, np.float32)
        ids = np.ascontiguousarray(np.repeat(numbers.astype('<u4'), 3)).view(np.uint8)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.at)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, at.nbytes, at, GL.GL_STATIC_DRAW)
        GL.glVertexPointer(3, GL.GL_FLOAT, 0, None)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.ids)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, ids.nbytes, ids, GL.GL_STATIC_DRAW)
        GL.glColorPointer(4, GL.GL_UNSIGNED_BYTE, 0, None)
        self.count, self.most = at.size // 3, most
        self.drawn = np.zeros(most + 1, bool)

    def draw(self, matrix):
        """Draws the triangles under a matrix that takes a point to the cube from -1 to 1, and marks those in front.
        The depths are drawn first, nine times over, a cell to every side, so that each triangle hides a cell more
        all round than it covers, and a hairline between two is shut; they are set back by their slope, so that
        none hides itself or its neighbour. Then each triangle is drawn where no depth is nearer."""
        GL = self.GL
        GL.glMatrixMode(GL.GL_MODELVIEW)
        GL.glLoadIdentity()
        GL.glMatrixMode(GL.GL_PROJECTION)
        GL.glDepthMask(True)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
        GL.glColorMask(False, False, False, False)
        GL.glDepthFunc(GL.GL_LESS)
        GL.glEnable(GL.GL_POLYGON_OFFSET_FILL)
        GL.glPolygonOffset(2.5, 4.0)
        step = 2.0 / self.cells
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                moved = self.shifted(matrix, i * step, j * step)
                GL.glLoadMatrixf(np.ascontiguousarray(moved.T, np.float32))
                GL.glDrawArrays(GL.GL_TRIANGLES, 0, self.count)
        GL.glDisable(GL.GL_POLYGON_OFFSET_FILL)
        GL.glColorMask(True, True, True, True)
        GL.glDepthMask(False)
        GL.glDepthFunc(GL.GL_LEQUAL)
        GL.glLoadMatrixf(np.ascontiguousarray(matrix.T, np.float32))
        GL.glDrawArrays(GL.GL_TRIANGLES, 0, self.count)
        got = GL.glReadPixels(0, 0, self.cells, self.cells, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
        self.drawn[np.minimum(np.frombuffer(got, '<u4'), self.most)] = True

    @staticmethod
    def shifted(matrix, x, y):
        """The view moved across the picture: by each point's own depth, which divides it in a view from an eye."""
        moved = matrix.copy()
        moved[0] += x * matrix[3]
        moved[1] += y * matrix[3]
        return moved

    def close(self):
        GL = self.GL
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, 0)
        GL.glDeleteFramebuffers(1, [self.buffer])
        GL.glDeleteTextures([self.colour])
        GL.glDeleteRenderbuffers(1, [self.depth])
        GL.glDeleteBuffers(2, [self.at, self.ids])


def outside(direction, centre, radius, deep):
    """The matrix of a view from far off, looking against the direction, that holds what is within the radius of
    the centre across it, and within `deep` of it along it."""
    d = direction / np.linalg.norm(direction)
    right = np.cross((0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0), d)
    right /= np.linalg.norm(right)
    up = np.cross(d, right)
    m = np.eye(4)
    m[0, :3], m[1, :3], m[2, :3] = right / radius, up / radius, -d / deep
    m[:3, 3] = -m[:3, :3] @ centre
    return m


def inside(eye, forward, up, near, far):
    """The matrix of a view from the eye, a quarter of a turn wide."""
    right = np.cross(forward, up)
    view = np.eye(4)
    view[0, :3], view[1, :3], view[2, :3] = right, up, -np.asarray(forward, float)
    view[:3, 3] = -view[:3, :3] @ eye
    lens = np.zeros((4, 4))
    lens[0, 0] = lens[1, 1] = 1
    lens[2, 2], lens[2, 3] = -(far + near) / (far - near), -2 * far * near / (far - near)
    lens[3, 2] = -1
    return lens @ view


def materials(mesh):
    """How each triangle is drawn, by its material's .mat: whether it hides what is behind it, and whether it is
    seen from both sides. A `blend_` surface hides nothing. An `alpha_test` one is drawn from both sides, and hides
    only where its picture is solid: a triangle with a clear texel in it hides nothing."""
    from PIL import Image
    import re
    casts, both = np.ones(len(mesh.f), bool), np.zeros(len(mesh.f), bool)
    here = os.path.dirname(mesh.path)
    for g in range(len(mesh.groups)):
        name = mesh.material(g)
        text = next((open(q).read() for q in (os.path.join(MODELS, name + '.mat'),
                                              os.path.join(here, os.path.basename(name) + '.mat'))
                     if os.path.exists(q)), '')
        mine = np.nonzero(mesh.group == g)[0]
        if re.search(r'^\s*surface\s.*blend_', text, re.M):
            casts[mine] = False
            both[mine] = True
        elif re.search(r'alpha_test', text):
            both[mine] = True
            picture = re.search(r'^\s*diffusemap\s+(\S+)', text, re.M)
            path = picture and next((q for q in (os.path.join(MODELS, picture[1] + e) for e in ('.tga', '.png'))
                                     if os.path.exists(q)), None)
            if not path:
                casts[mine] = False
                continue
            least = re.search(r'^\s*alpha_test\s+([\d.]+)', text, re.M)
            alpha = np.asarray(Image.open(path).convert('RGBA'))[:, :, 3] >= 255 * (float(least[1]) if least else 0.5)
            # the least of the picture over each cell of a coarse grid, and the triangle's box of cells
            n = 256
            coarse = alpha[:alpha.shape[0] // n * n, :alpha.shape[1] // n * n] \
                .reshape(n, alpha.shape[0] // n, n, alpha.shape[1] // n).min(axis=(1, 3))
            uv = mesh.vt[mesh.f[mine][:, :, 1]] % 1.0
            x, y = uv[:, :, 0] * n, (1 - uv[:, :, 1]) * n
            x0, x1 = np.floor(x.min(axis=1)).astype(int), np.minimum(np.floor(x.max(axis=1)).astype(int), n - 1)
            y0, y1 = np.clip(np.floor(y.min(axis=1)).astype(int), 0, n - 1), np.minimum(np.floor(y.max(axis=1)).astype(int), n - 1)
            total = np.zeros((n + 1, n + 1), np.int64)
            total[1:, 1:] = np.cumsum(np.cumsum(~coarse, axis=0), axis=1)
            clear = total[y1 + 1, x1 + 1] - total[y0, x1 + 1] - total[y1 + 1, x0] + total[y0, x0]
            casts[mine] = clear == 0
    return casts, both


def seen(mesh, own=(), eye=None):
    """Which triangles anybody can see: from far off in every direction, and from the pilot's eye, as the game
    draws the model, where a face that is turned away is neither drawn nor hides anything. A triangle is seen if it
    is drawn in any of the pictures. One too small for that to be sure is seen if it lies beside one that is, in the
    same surface. The materials that only the aircraft's own pilot is shown, `own`, are left out of a second round:
    the others see what they'd hide."""
    casts, both = materials(mesh)
    hidden = np.isin(mesh.group, [g for g in range(len(mesh.groups)) if mesh.material(g).split('/')[-1] in own])
    corners = mesh.v[mesh.f[:, :, 0]]
    centre = (mesh.v.max(axis=0) + mesh.v.min(axis=0)) / 2
    radius = np.linalg.norm(mesh.v - centre, axis=1).max() * 1.02
    visible = ~casts                                    # what hides nothing is kept
    numbers = np.arange(len(mesh.f))
    everything = np.ones(len(mesh.f), bool)

    def load(pictures, which):
        """The casting triangles among these, those seen from both sides drawn once each way."""
        one, two = which & casts, which & casts & both
        pictures.load(np.concatenate([corners[one], corners[two][:, ::-1]]),
                      np.concatenate([numbers[one], numbers[two]]), len(mesh.f))

    tiles = int(np.clip(np.ceil(2 * radius / CELL / CELLS), 1, TILES))
    cells = int(np.clip(2 * radius / CELL / tiles, 512, CELLS))
    pictures = Pictures(cells)
    for which in [everything] + ([~hidden] if hidden.any() else []):
        load(pictures, which)
        for d in directions(DIRECTIONS):
            whole = outside(d, centre, radius, radius)
            for i in range(tiles):
                for j in range(tiles):
                    tile = np.diag([tiles, tiles, 1.0, 1.0])
                    tile[0, 3], tile[1, 3] = tiles - 1 - 2 * i, tiles - 1 - 2 * j
                    pictures.draw(tile @ whole)
        visible |= pictures.drawn[:-1]
    pictures.close()
    cells *= tiles

    if eye is not None:
        pictures = Pictures(EYE_CELLS)
        load(pictures, everything)
        ways = [((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, 1, 0)), ((0, 1, 0), (0, 0, 1)), ((0, -1, 0), (0, 0, 1)),
                ((0, 0, 1), (0, 1, 0)), ((0, 0, -1), (0, 1, 0))]
        for lean in [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]:
            at = np.asarray(eye, float) + np.array(lean) * LEAN
            for forward, up in ways:
                pictures.draw(inside(at, np.array(forward, float), np.array(up, float), 0.01, 4 * radius))
        visible |= pictures.drawn[:-1]
        pictures.close()

    # the small ones beside a seen one: across an edge that both run along, each its own way, and not folded back
    normal, size = mesh.normals()
    small = size / 2 < SMALL * (2 * radius / cells) ** 2
    t = mesh.f[:, :, 0]
    n = len(mesh.v)
    forth = np.concatenate([t[:, k] * n + t[:, (k + 1) % 3] for k in range(3)])
    back = np.concatenate([t[:, (k + 1) % 3] * n + t[:, k] for k in range(3)])
    owner = np.tile(numbers, 3)
    order = np.argsort(forth, kind='stable')
    forth_sorted, forth_owner = forth[order], owner[order]
    lo, hi = np.searchsorted(forth_sorted, back, 'left'), np.searchsorted(forth_sorted, back, 'right')
    pairs = []
    for k in range(int((hi - lo).max()) if len(lo) else 0):
        has = lo + k < hi
        pairs.append(np.stack([owner[has], forth_owner[lo[has] + k]], axis=1))
    pairs = np.concatenate(pairs) if pairs else np.zeros((0, 2), np.int64)
    flat = (size[pairs] < 1e-12).any(axis=1)
    pairs = pairs[flat | ((normal[pairs[:, 0]] * normal[pairs[:, 1]]).sum(axis=1) > -0.2)]
    for _ in range(RINGS):
        beside = np.zeros(len(t), bool)
        beside[pairs[visible[pairs[:, 1]], 0]] = True
        more = beside & small & ~visible
        if not more.any():
            break
        visible |= more
    return visible


FLAT = 0.0002            # how far the surface may come from where it was, in metres
PAINT = 0.00012          # how far a texture coordinate may come from where it was: a quarter of a texel of 2048
SHADE = 0.009            # and a normal: half a degree
GREY = 0.02              # and the occlusion baked for a vertex, of 1


def flatten(mesh, flat=FLAT, paint=PAINT, shade=SHADE, grey=GREY, rounds=8):
    """Takes out each corner that its surface does not need: one whose triangles can be drawn from a neighbour and
    leave every point that the surface went through within `flat` of it, with the paint, the shading and the baked
    occlusion where they were. A corner on an edge of the surface, or on a line where its paint, its shading or its material parts, goes
    only along that line, and only if the line stays within `flat` too; one where three such lines meet stays.
    Returns how many corners went."""
    V = mesh.v
    F = mesh.f
    count = len(F)
    # the corners of one point that share their paint, their shading and their grey are one corner
    order = np.lexsort((F[:, :, 2].reshape(-1), F[:, :, 1].reshape(-1), F[:, :, 0].reshape(-1)))
    flat_p, flat_t, flat_n, flat_v = (F[:, :, k].reshape(-1) for k in range(4))
    wedge = np.zeros(count * 3, np.int64)
    kinds = []                                    # each: (vt, vn, vertex), the vertex its first corner's
    start = 0
    position = flat_p[order]
    bounds = np.concatenate([[0], np.nonzero(np.diff(position))[0] + 1, [len(order)]])
    for lo, hi in zip(bounds[:-1], bounds[1:]):
        mine = []
        for i in order[lo:hi]:
            uv, nn, lit = mesh.vt[flat_t[i]], mesh.vn[flat_n[i]], mesh.grey[flat_v[i]]
            for k, (uv2, nn2, lit2) in mine:
                if abs(uv[0] - uv2[0]) <= paint and abs(uv[1] - uv2[1]) <= paint and abs(lit - lit2) <= grey and \
                        abs(nn[0] - nn2[0]) + abs(nn[1] - nn2[1]) + abs(nn[2] - nn2[2]) <= shade:
                    wedge[i] = k
                    break
            else:
                wedge[i] = len(kinds)
                mine.append((len(kinds), (uv, nn, lit)))
                kinds.append((flat_t[i], flat_n[i], flat_v[i]))
    wedge = wedge.reshape(-1, 3)
    kinds = np.array(kinds)
    uvs, shades, greys = mesh.vt[kinds[:, 0]], mesh.vn[kinds[:, 1]], mesh.grey[kinds[:, 2]][:, None]

    # the lines: an edge that is not shared by just two surfaces that run on across it, alike
    surface = np.unique(np.sort(F[:, :, 0], axis=1), axis=0, return_inverse=True)[1].reshape(-1)
    n = len(V)
    a = np.concatenate([F[:, k, 0] for k in range(3)])
    b = np.concatenate([F[:, (k + 1) % 3, 0] for k in range(3)])
    wa = np.concatenate([wedge[:, k] for k in range(3)])
    wb = np.concatenate([wedge[:, (k + 1) % 3] for k in range(3)])
    g, sf = np.tile(mesh.group, 3), np.tile(surface, 3)
    key = np.minimum(a, b) * n + np.maximum(a, b)
    by = np.argsort(key, kind='stable')
    edges, first, size = np.unique(key[by], return_index=True, return_counts=True)
    lines = set()
    for e, lo, m in zip(edges.tolist(), first.tolist(), size.tolist()):
        rows = by[lo:lo + m]
        smooth = m in (2, 4) and len(set(sf[rows].tolist())) == 2
        if smooth:
            for i in rows:
                if not any(a[j] == b[i] and sf[j] != sf[i] and g[j] == g[i] and wa[j] == wb[i] and wb[j] == wa[i]
                           for j in rows):
                    smooth = False
                    break
        if not smooth:
            lines.add(e)

    fp = F[:, :, 0].tolist()
    fw = wedge.tolist()
    alive = [True] * count
    at = [set() for _ in range(n)]
    for i, t in enumerate(fp):
        for q in t:
            at[q].add(i)
    lined = [set() for _ in range(n)]              # each point's neighbours along lines
    for e in lines:
        x, y = divmod(e, n)
        lined[x].add(y)
        lined[y].add(x)
    taken = {}                                    # a triangle's points that the surface went through
    along = {}                                    # and a line's
    gone = 0

    def attempt(v):
        ring = at[v]
        if not ring:
            return False
        if len(lined[v]) == 0:
            near = set()
            for f in ring:
                near.update(fp[f])
            near.discard(v)
            near = sorted(near, key=lambda q: ((V[q] - V[v]) ** 2).sum())[:6]
        elif len(lined[v]) == 2:
            near = sorted(lined[v], key=lambda q: ((V[q] - V[v]) ** 2).sum())
        else:
            return False
        for u in near:
            if len(at[u]) > 48:
                continue
            leave = [f for f in ring if u in fp[f]]
            stay = [f for f in ring if u not in fp[f]]
            if not stay or not leave:
                continue
            # the points beside both must be just those of the triangles that go
            mine, theirs, third = set(), set(), set()
            for f in ring:
                mine.update(fp[f])
            for f in at[u]:
                theirs.update(fp[f])
            for f in leave:
                third.update(fp[f])
            if (mine & theirs) - {u, v} != third - {u, v}:
                continue
            # each corner at the point takes the corner at the neighbour that it runs on to
            to = {}
            ok = True
            for f in leave:
                t = fp[f]
                wv, wu = fw[f][t.index(v)], fw[f][t.index(u)]
                if to.setdefault(wv, wu) != wu:
                    ok = False
                    break
            if not ok or any(fw[f][fp[f].index(v)] not in to for f in stay):
                continue
            old = np.array([[V[q] for q in fp[f]] for f in stay])
            new = old.copy()
            where = [fp[f].index(v) for f in stay]
            new[np.arange(len(stay)), where] = V[u]
            was = np.cross(old[:, 1] - old[:, 0], old[:, 2] - old[:, 0])
            now = np.cross(new[:, 1] - new[:, 0], new[:, 2] - new[:, 0])
            size_was, size_now = np.linalg.norm(was, axis=1), np.linalg.norm(now, axis=1)
            real = size_was > 1e-13
            if (size_now[real] <= 1e-13).any() or \
                    ((was * now).sum(axis=1)[real] < 0.5 * size_was[real] * size_now[real]).any():
                continue
            # the paint and the shading run evenly over the triangles about the point, corner by corner of it
            sides = {}
            for f in ring:
                t, w = fp[f], fw[f]
                rows = sides.setdefault(w[t.index(v)], {})
                for q, c in zip(t, w):
                    rows[c] = q
            for rows in sides.values():
                if len(rows) < 4:
                    continue
                c = list(rows)
                where_ = V[[rows[k] for k in c]]
                where_ = np.concatenate([where_ - where_.mean(axis=0), np.ones((len(c), 1))], axis=1)
                held = np.concatenate([uvs[c], shades[c], greys[c]], axis=1)
                fit = where_ @ np.linalg.lstsq(where_, held, rcond=1e-6)[0] - held
                if np.abs(fit[:, :2]).max() > paint or np.abs(fit[:, 2:5]).sum(axis=1).max() > shade or \
                        np.abs(fit[:, 5]).max() > grey:
                    ok = False
                    break
            if not ok:
                continue
            # every point that the surface went through here stays within reach of it
            points = [v]
            for f in ring:
                points += taken.get(f, ())
            far = distances(V[points], new)
            nearest = far.argmin(axis=1)
            if far[np.arange(len(points)), nearest].max() > flat:
                continue
            if lined[v]:
                w_ = next(q for q in lined[v] if q != u)
                through = [v] + along.get((min(u, v), max(u, v)), []) + along.get((min(w_, v), max(w_, v)), [])
                p0, p1 = V[u], V[w_]
                e = p1 - p0
                r = V[through] - p0
                s_ = np.clip(r @ e / max(e @ e, 1e-30), 0, 1)
                if np.linalg.norm(r - s_[:, None] * e, axis=1).max() > flat:
                    continue
            # it goes
            for f in leave:
                alive[f] = False
                for q in fp[f]:
                    at[q].discard(f)
                taken.pop(f, None)
            for f in stay:
                taken.pop(f, None)
            for i, f in enumerate(stay):
                k = where[i]
                fw[f][k] = to[fw[f][k]]
                fp[f][k] = u
                at[u].add(f)
            for i, q in zip(nearest.tolist(), points):
                taken.setdefault(stay[i], []).append(q)
            if lined[v]:
                along[(min(u, w_), max(u, w_))] = through
                along.pop((min(u, v), max(u, v)), None)
                along.pop((min(w_, v), max(w_, v)), None)
                lined[u].discard(v)
                lined[w_].discard(v)
                lined[u].add(w_)
                lined[w_].add(u)
                lined[v] = set()
            at[v] = set()
            return True
        return False

    for _ in range(rounds):
        went = 0
        for v in np.argsort([len(x) for x in at]).tolist():
            if attempt(v):
                went += 1
        gone += went
        if went < 0.01 * max(1, sum(1 for x in at if x)):
            break

    live = np.nonzero(alive)[0]
    out = np.zeros((len(live), 3, 4), np.int64)
    out[:, :, 0] = np.array([fp[i] for i in live]).reshape(-1, 3)
    w = np.array([fw[i] for i in live]).reshape(-1, 3)
    out[:, :, 1], out[:, :, 2], out[:, :, 3] = kinds[w, 0], kinds[w, 1], kinds[w, 2]
    mesh.f, mesh.group = out, mesh.group[live]
    return gone


NEAR = 0.0005            # how near an open edge a corner parts it, before the unseen go, in metres
SEAM = 0.002             # and after, when only what shows is left to be joined


def config(directory):
    """The materials that the model's `model.cfg` shows the aircraft's own pilot alone, and the pilot's eye, in an
    OBJ's axes."""
    import re
    own, eye = set(), None
    path = os.path.join(directory, 'model.cfg')
    if os.path.exists(path):
        for block in re.findall(r'\{([^{}]*)\}', open(path).read()):
            fields = re.findall(r'"([^"]*)"\s+"([^"]*)"', block)
            kind = dict(fields).get('type')
            if kind == 'internal':
                own.update(v for k, v in fields if k == 'face')
            elif kind == 'eye':
                forward, left, up = (float(x) for x in dict(fields)['origin'].split())
                eye = (forward, up, left)
    return own, eye


def thin(directory, only=(), report=False):
    """Thins the OBJs of an aircraft's directory, or those named."""
    import fnmatch, time
    name = os.path.basename(directory)
    skin = WELDS.get(name, {}).get('materials', ())
    patterns, eye = config(directory)
    hang = hinges(directory)
    total = [0, 0]
    # the control surfaces first, as the parts that they hang from take lips along them
    order = sorted((f for f in os.listdir(directory) if f.endswith('.obj') and (not only or f in only)),
                   key=lambda f: (f in hang, f))
    for model in order:
        began = time.time()
        mesh = Mesh(os.path.join(directory, model))
        if THINNED in mesh.head and not report:
            continue
        names = {mesh.material(g).split('/')[-1] for g in range(len(mesh.groups))}
        own = {n for n in names if any(fnmatch.fnmatch(n.lower(), q.lower()) for q in patterns)}
        casts, both = materials(mesh)
        clear = {mesh.material(g).split('/')[-1] for g in np.unique(mesh.group[both & ~casts])}
        was = len(mesh.f)
        gone, again = repeats(mesh, clear)
        parted, joined = zip_edges(mesh, NEAR, skin, clear)
        shows = seen(mesh, own, eye if model == name + '.obj' else None)
        mesh.keep(shows)
        more = zip_edges(mesh, SEAM, skin, clear)
        repeats(mesh, clear)
        left = len(mesh.f)
        lipped = lips(mesh, [(Mesh(os.path.join(directory, m)), pivot, axis) for m, pivot, axis in hang.get(model, ())
                             if os.path.exists(os.path.join(directory, m))], skin, clear)
        corners = flatten(mesh)
        total[0] += was
        total[1] += len(mesh.f)
        print('%s: %d triangles; %d with two corners at one point and %d repeats gone; %d edges parted and %d corners '
              'joined; %d unseen gone, %d left; %d edges given a lip; %d corners merged: %d triangles (%.0f s)'
              % (model, was, gone, again, parted + more[0], joined + more[1], int((~shows).sum()), left, lipped,
                 corners, len(mesh.f), time.time() - began), flush=True)
        if not report:
            mesh.write()
    if total[0]:
        print('%s: %d triangles of %d' % (name, total[1], total[0]), flush=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        sys.exit(__doc__)
    thin(os.path.join(MODELS, 'aircraft', args[0]), args[1:], '--report' in sys.argv)


if __name__ == '__main__':
    main()
