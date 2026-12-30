#!/usr/bin/env python3
"""
Thins an aircraft's models of the triangles that nobody can see (Jay, 27 December, of the Sopwith Triplane, whose
1.36 million dragged the frame rate with three in view). No part is dropped, and each vertex keeps the occlusion that
was baked for it.

As it runs now (Jay, 29 December), it only takes triangles out, and it looks at each part alone: a triangle goes if
the part itself hides it from 600 directions outside it; from beside it, 0.5 to 4 m off, wherever something was not
seen from far off; and from the pilot's eye and the bomb sight: the eye from where it rests and from places about it,
as the seat and the head move, but for a part that spins. No other part is counted on to hide anything, so a wing that
is torn off or a control surface hard over uncovers nothing that went; and no corner is moved or taken out, so every
triangle that is left is the one that was read, with its paint and its shading. What shows through a crack or a slot
is seen, and stays. An aircraft takes a few minutes: the Camel two and a quarter, the Caproni five. Of the steps below
it does the first, the look and the mirrored twins, and none of the others.

--join runs every step, as the fleet's first thirteen were thinned (the AEG G.IV, the Caudron G.4, the Nieuports 17
and 28, the Pfalz, the Rumpler, the Siemens-Schuckert, the Staaken and the Sopwith Dolphin, Pup, Snipe, Strutter and
Triplane): each part is looked at among the others, with the control surfaces at rest and hard over, the skin's
sheets are joined and seated, and the corners that a flat area does not need are taken out. Those steps move what
shows, and two of them left marks: flatten() lit long triangles a few degrees off, and seat() pushed the Rumpler's
stacked sheets of paint through one another, a thin white streak in the black of its cross. With --join, each OBJ of the
aircraft is thinned in these steps:

  - the triangles with two corners at one point go, and of those that repeat another, corner for corner and wound
    the same way, the last stays: it is the one the game shows, as it draws over what lies at its own depth;
  - in the skin, which is the materials that acweld.py welds and those that SKIN names for the aircraft, a corner
    that lies along another triangle's open edge parts that edge in two, and two corners of open edges that all but
    touch are one, so that both surfaces meet in the same corners and no hairline shows between them. Nothing else
    is joined: the end of a wire is a ring of corners as close as a hairline is wide, and a wire that has one of the
    skin's materials is left out of this step and the next, wires(). It is done before the unseen go, within NEAR,
    and again after, within SEAM: a sheet with an inner face upon it has no open edge until then;
  - where a sheet of the skin laps another and its edge ends in the air above it, within SEAT, its corners are
    moved down onto the sheet beneath. Neither step moves a corner that meets another part of the aircraft, as a
    wing's edge meets its aileron's where the two were cut apart, meets(), nor the edge between two such corners: a
    step would open between the parts;
  - what can't be seen goes: the model is drawn from some hundreds of directions about it, and from the pilot's
    eye, as the game draws it, without the faces that are turned away, and without what stands within 5 cm of that
    eye, which the game cuts away. A triangle that is in front in none of them, such as the inner face of a closed
    wing's skin, is seen by nobody. A part is drawn with its company, the parts it is fixed to and the control
    surfaces that hang from it, at rest and at each end of their travel: a wing with the fuselage that closes its
    root, an aileron with its wing, and each once more without the other, as what shows through a hinge's gap is
    seen from too few ways to be found. The airframe is drawn alone, as a wing can be torn from it. A triangle of
    10 cm2 or more that lies beside a seen one, in the same surface, is seen: it shows from too few ways as well,
    and shows much. What is seen on one side of the aircraft is seen on the other, mirrored(): the slot under the
    edge of a lapped panel is another gap that few ways look into. What shows through a hairline stays for as long
    as the hairline does: where the skin's sheets were joined once the unseen had gone, the model is looked at
    again, and what showed through those hairlines alone goes. (Until 28 December nothing was seen through a
    hairline in the skin of two millimetres or less, joined or not. The Siemens-Schuckert's tail is closed bodies
    that stand half a millimetre apart, which nothing joins: it lost what lay behind those gaps, and showed the sky
    through them. seen() can still shut the hairlines of a skin that it is given, and thin() gives it none.) A
    sheet that is drawn from both sides, as an `alpha_test` material's is, the game lights by its own normal from
    either side: its back is dark. Where such a sheet has a twin upon it, each is seen from its own side alone, and
    the one whose side nobody looks at goes: a pipe keeps the wall that faces out;
  - with --lips alone, where a part's skin stops at the hinge of a control surface, a wing's at its aileron, its
    open edges are given a lip that runs on beneath the control surface's skin, so that no sky shows between the
    two, at rest or with the surface turned. Without it a hinge is left as it is modelled: a control surface
    stands a little off what it hangs from, and the gap is to be seen (Jay, 28 December). What shows through the
    gap, at rest or with the surface held full over, is seen, and stays;
  - where the triangles about a corner lie in one plane, or in two that meet along a straight line through it, and
    the paint and the shading run evenly across them, the corner goes, and its triangles are drawn from its
    neighbour. The surface stays within FLAT, a fifth of a millimetre, of where it was read, both ways and all over
    each new triangle, and each new triangle faces within TURN of the surface that was read beneath it: see
    flatten(). A corner that meets another part stays, so that the two go on sharing their corners. (Until
    28 December a corner was measured against the surface as it lay when the corner went, and over the rounds a
    sheet that curves gently was drawn flatter: the Sopwith Triplane's fuselage behind the cockpit lay up to 9 mm
    inside where it was, under a triangle more than a metre long.)

A wing that is torn away is seen from its root as it never was while it flew, and nothing is kept inside it for
that: there the eye looks through it.

    acthin.py AIRCRAFT [PART.obj ...] [--report] [--lips] [--drift=REVISION]

Run it last, after acocclusion.py, with Python's -I; needs numpy, scipy, Pillow, pygame and PyOpenGL. An OBJ thinned
once is marked, and isn't thinned again. --report counts and writes nothing. With --join the airframe is thinned
first, then what the control surfaces hang from, and the surfaces last, as each is seen with what is left of the part
it is fixed to: thin an aircraft whole.

Each run says how far its flattening brought the surface from where it was read, and fails beyond FLAT.
--drift=REVISION thins nothing: it says how far each thinned OBJ's surface lies from the one that git holds at that
revision, which is the model before it was thinned. The corners that were joined or seated there have moved by up to
SEAM, so a model thinned before 28 December reads a millimetre or two at its seams, and more only where its
flattening drifted.

The occlusion is baked before, with the unseen faces in place, and acocclusion.py leaves a thinned OBJ as it is. A
face and its twin, wound the other way, share their vertexes, whose normals then cancel, so the bake leaves them in
full light: nine tenths of the Triplane's airframe. Baked afresh without the twins, its cockpit came out at half its
light, which is not how Jay tuned it.
"""
import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, '..', '..', '..', 'scripts', 'aces')                      # rewood, acweld, acmend, acweapon: the finishing scripts that stayed
sys.path[:0] = [HERE, SCRIPTS]
from rewood import MODELS
from acweld import WELDS

THINNED = '# acthin.py: thinned'


def thinned(path):
    """Whether the OBJ is marked as thinned: the mark is among the comments at its head, which may be long."""
    for line in open(path):
        if line.startswith(THINNED):
            return True
        if line.startswith(('v ', 'f ')):
            return False
    return False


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


def wires(mesh, skin):
    """Which of the mesh's points are a wire's that has one of the skin's materials: a thin rod, as acmend.py
    measures one. A wire is six-sided and 2 mm a side, which is a hairline's width, and its end is open once its cap,
    inside the body that it is made fast in, has gone as unseen. Two wires that are made fast at one place end in two
    such rings, each within SEAM of the other: joined, the corners of one came to the other's, up to 1.3 mm, and each
    of the wire's long triangles that ends in such a corner turned by up to 30 degrees along its whole length, so
    that half a face showed its back from some ways (the Sopwith Triplane's cabane and tail wires, of its cowl's
    material: a line of sky a pixel wide down each, from close by)."""
    out = np.zeros(len(mesh.v), bool)
    groups = [g for g in range(len(mesh.groups)) if mesh.material(g).split('/')[-1] in skin]
    if not groups or not len(mesh.f):
        return out
    import acmend
    whole = acmend.Aircraft([mesh])
    for rod in whole.rods:
        if rod.r <= acmend.THIN and whole.material[rod.tri[0]] in skin:
            out |= np.isin(whole.own[0], rod.points)
    return out


def zip_edges(mesh, near, skin, see_through=(), others=None, leave=None):
    """Closes the hairlines between surfaces of the skin's materials that meet without sharing their corners: a corner
    of an open edge that lies along another open edge, no farther from it than `near`, parts that edge where it lies,
    and two such corners that close are one, unless an edge joins them already and they are over NEAR apart. A corner
    that meets another part of the aircraft, one of `others` by
    meets(), stays where it is: the other of the two comes to it, two such are left apart, and an edge between two
    such is the other part's edge too, and is parted by a third alone that lies upon it, within MEET. Parted by one a
    millimetre off, the Sopwith Pup's wing had a notch at each rib along its ailerons, which showed the sky with an
    aileron held over. An open edge with a corner among the points of `leave`, which are the wires' by wires(), is no
    hairline's: it is neither parted nor joined. Returns how many edges were parted and how many corners joined."""
    from scipy.spatial import cKDTree
    parted = joined = 0
    groups = [g for g in range(len(mesh.groups)) if mesh.material(g).split('/')[-1] in skin]
    held = meets(mesh, others) if groups else None
    for _ in range(40 if groups else 0):
        edges, owner = open_edges(mesh)[:2]
        edges = edges[np.isin(mesh.group[owner], groups)]
        if leave is not None:
            edges = edges[~leave[edges].any(axis=1)]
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
            # two corners that an edge joins are of one surface, and no hairline lies between them: they are one only
            # where they all but touch, however wide the seam. A wire that has the skin's material is six-sided and
            # 2 mm a side, and its end is open once its cap, inside the fuselage, has gone as unseen: joined at SEAM,
            # each lost a side there and half a face along its whole length (the Sopwith Triplane's cabane and tail
            # wires, of its cowl's material: a line of sky a pixel wide down each, from the seat)
            ok = ~linked | (d <= NEAR)
            pairs, d, linked = pairs[ok], d[ok], linked[ok]
            pairs = pairs[np.argsort(d + linked * 10)]          # the nearest first; those that share an edge last
            to = np.arange(len(mesh.v))
            taken = np.zeros(len(mesh.v), bool)
            for a, b in pairs:
                if not taken[a] and not taken[b] and not (held[a] and held[b]):
                    taken[a] = taken[b] = True
                    if held[b]:
                        a, b = b, a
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
        shared = held[edges[edge, 0]] & held[edges[edge, 1]]
        ok = (along > near) & (along < length[edge] - near) & (off <= near) & \
            (node != edges[edge, 0]) & (node != edges[edge, 1]) & (~shared | (held[node] & (off <= MEET)))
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


def nearest(p, a, b, c):
    """The place on each triangle that is nearest its point, and how far off it is."""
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
    best, far = np.where(within[..., None], p - h[..., None] * n, a), np.where(within, np.abs(h), np.inf)
    for start, e in ((a, ab), (a, ac), (b, c - b)):
        r = p - start
        t = np.clip((r * e).sum(axis=-1) / np.maximum((e * e).sum(axis=-1), 1e-30), 0, 1)
        place = start + t[..., None] * e
        d = np.linalg.norm(p - place, axis=-1)
        closer = d < far
        best, far = np.where(closer[..., None], place, best), np.where(closer, d, far)
    return best, far


SEAT = 0.002             # how far the corner of an open edge is moved, to sit on the skin that it stops over
GRAIN = 0.006            # how closely a triangle is sampled, to find what lies near it
RINGS_OFF = 3            # a corner is not seated on its own surface: on no triangle within so many of it


def stops(mesh, near, skin):
    """Where the skin's open edges stop over the skin: for each corner of an open edge that lies within `near` of
    another part of the skin, one that is no neighbour of its own and lies about as its own surface does, the
    nearest place on that part. Returns the corners, as points, their places and how far off those are."""
    from scipy.spatial import cKDTree
    none = np.zeros(0, np.int64), np.zeros((0, 3)), np.zeros(0)
    groups = [g for g in range(len(mesh.groups)) if mesh.material(g).split('/')[-1] in skin]
    if not groups:
        return none
    edges, owner = open_edges(mesh)[:2]
    nodes = np.unique(edges[np.isin(mesh.group[owner], groups)])
    mine = np.nonzero(np.isin(mesh.group, groups))[0]
    tri = mesh.f[mine][:, :, 0]
    c = mesh.v[tri]
    normal = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
    size = np.linalg.norm(normal, axis=1)
    normal /= np.maximum(size, 1e-30)[:, None]
    whole = np.nonzero(size > 1e-12)[0]
    if not len(nodes) or not len(whole):
        return none
    # the skin, as points no farther apart than GRAIN, each of a triangle
    long = np.linalg.norm(c - c[:, [1, 2, 0]], axis=2).max(axis=1)
    steps = np.clip(np.ceil(long / GRAIN), 1, 96).astype(int)
    samples, of = [], []
    for k in np.unique(steps[whole]):
        which = whole[steps[whole] == k]
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing='ij')
        w = np.stack([i[i + j <= k], j[i + j <= k], k - i[i + j <= k] - j[i + j <= k]], axis=1) / k
        samples.append(np.einsum('mk,tkd->tmd', w, c[which]).reshape(-1, 3))
        of.append(np.repeat(which, len(w)))
    samples, of = np.concatenate(samples), np.concatenate(of)
    found = cKDTree(samples).query_ball_point(mesh.v[nodes], near + GRAIN * 0.7)
    # each point's triangles, to tell a corner's own surface
    order = np.argsort(tri.reshape(-1), kind='stable')
    at = tri.reshape(-1)[order]
    first = np.searchsorted(at, np.arange(len(mesh.v) + 1))
    holds = order // 3

    def about(points):
        return np.unique(np.concatenate([holds[first[q]:first[q + 1]] for q in points]))

    who, where = [], []
    for k, point in enumerate(nodes):
        if not found[k]:
            continue
        own = about([point])
        if not len(own):
            continue
        for _ in range(RINGS_OFF - 1):
            own = about(np.unique(tri[own]))
        lead = own[np.argmax(size[own])] if len(own) else -1
        there = np.setdiff1d(np.unique(of[found[k]]), own)
        there = there[np.abs(normal[there] @ normal[lead]) > 0.5]
        who.append(np.full(len(there), k))
        where.append(there)
    if not who:
        return none
    who, where = np.concatenate(who), np.concatenate(where)
    if not len(who):
        return none
    place, far = nearest(mesh.v[nodes[who]], c[where, 0], c[where, 1], c[where, 2])
    order = np.lexsort((far, who))                                  # each corner's nearest first
    lead = order[np.concatenate([[True], who[order][1:] != who[order][:-1]])]
    lead = lead[far[lead] <= near]
    return nodes[who[lead]], place[lead], far[lead]


MEET = 0.0003            # a corner this near another part of the aircraft meets it there, in metres: FLAT and half


def meets(mesh, others):
    """Which of the model's points meet another part of the aircraft, `others` as its triangles' corners: those of
    the model's open edges that lie on it, within MEET. Where two parts were cut from one surface, as a wing and its
    aileron were at the hinge, their edges still meet point for point, and a corner that is moved from there opens
    a step between the two, through which the sky shows: the Sopwith Pup's upper wing had its edge seated on its own
    under sheet, a millimetre below its aileron's, and showed a line of sky along each aileron (28 December)."""
    from scipy.spatial import cKDTree
    out = np.zeros(len(mesh.v), bool)
    if others is None or not len(others) or not len(mesh.f):
        return out
    nodes = np.unique(open_edges(mesh)[0])
    if not len(nodes):
        return out
    middle = others.mean(axis=1)
    reach = np.linalg.norm(others - middle[:, None], axis=2).max(axis=1)
    found = cKDTree(mesh.v[nodes]).query_ball_point(middle, reach + MEET)
    count = np.array([len(f) for f in found])
    if not count.sum():
        return out
    which = np.repeat(np.arange(len(others)), count)
    node = nodes[np.concatenate([f for f in found if f]).astype(np.int64)]
    far = apart(mesh.v[node], others[which, 0], others[which, 1], others[which, 2])
    out[node[far <= MEET]] = True
    return out


def seat(mesh, near, skin, see_through=(), others=None, leave=None):
    """Seats the skin's open edges on the skin they stop over. Its sheets lap in places, as the fabric of one bay
    does over the next at a rib: the edge of the upper one ends in the air, a millimetre above the lower, and between
    the two the eye looks into the wing, at the inner faces, or at the sky where those are gone. A corner of an open
    edge that stops within `near` of the skin, by stops(), is moved onto it; but not one that meets another part of
    the aircraft, of `others` by meets(), which ends in no air, nor one among the points of `leave`, the wires' by
    wires(): the open end of a wire is no sheet's edge. Returns how many were moved."""
    nodes, place, far = stops(mesh, near, skin)
    move = far > 1e-7
    if move.any():
        move &= ~meets(mesh, others)[nodes]
    if leave is not None:
        move &= ~leave[nodes]
    mesh.v[nodes[move]] = place[move]
    return int(move.sum())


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
    axes, what drives it, and its travel: the degrees it turns at each deflection."""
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
                                                (float(i), float(k), float(j)), part.get('driver'),
                                                [(float(at), float(degrees)) for at, degrees in part['travel']]))
    return hang


def standing(directory):
    """The triangles that hide, of the airframe and of every part that is fixed to it, at rest: the aircraft as its
    pilot sits in it. A part that spins is not among them."""
    name = os.path.basename(directory)
    models = [name + '.obj'] + sorted(stands_on(directory))
    return np.concatenate([hiding(Mesh(os.path.join(directory, m))) for m in models
                           if os.path.exists(os.path.join(directory, m))])


def open_air(triangles, rest, places):
    """Which of the places an eye stands at in open air, having come there from where it rests: the line from
    there to the place passes through no triangle, and no triangle that faces the place comes within CLIP of it.
    The game draws nothing within CLIP of the eye, so a skin that near is cut away before it, and from inside a
    wall, the decking or a gun's breech there is no skin at all: the view is broken, with the aircraft as it was
    and as it is, and nothing is kept for it (Jay's coordinating session, 29 December)."""
    from scipy.spatial import cKDTree
    rest, places = np.asarray(rest, float), np.asarray(places, float).reshape(-1, 3)
    ok = np.ones(len(places), bool)
    if not len(places):
        return ok
    low, high = np.minimum(rest, places.min(axis=0)) - CLIP, np.maximum(rest, places.max(axis=0)) + CLIP
    t = triangles[(triangles.max(axis=1) >= low).all(axis=1) & (triangles.min(axis=1) <= high).all(axis=1)]
    if not len(t):
        return ok
    a, e1, e2 = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    normal = np.cross(e1, e2)
    normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-30)[:, None]
    # no triangle that faces it within CLIP: by places over each triangle a few millimetres apart, and its corners
    points, whose = sampled(t, 0.004, 128)
    points, whose = np.concatenate([points, t.reshape(-1, 3)]), np.concatenate([whose, np.repeat(np.arange(len(t)), 3)])
    for i, near in enumerate(cKDTree(points).query_ball_point(places, CLIP)):
        if near and (((places[i] - points[near]) * normal[whose[near]]).sum(axis=1) > 0).any():
            ok[i] = False
    # through no triangle: each line from where the eye rests against every triangle
    left = np.nonzero(ok)[0]
    s, q = rest - a, np.cross(rest - a, e1)
    along = (e2 * q).sum(axis=1)
    some = max(1, 3000000 // len(t))
    for i in range(0, len(left), some):
        mine = left[i:i + some]
        d = places[mine] - rest
        h = np.cross(d[:, None, :], e2[None, :, :])
        det = (h * e1[None]).sum(axis=2)
        with np.errstate(divide='ignore', invalid='ignore'):
            u, v, w = (h * s[None]).sum(axis=2) / det, (d @ q.T) / det, along[None] / det
            hit = (np.abs(det) > 1e-14) & (u >= 0) & (v >= 0) & (u + v <= 1) & (w > 0) & (w < 1)
        ok[mine] &= ~hit.any(axis=1)
    return ok


def eye_places(triangles, at, lean):
    """Where an eye is looked from, as (corners, others). The corners are where it rests, first, and then the
    corners, the edges and the faces of the box that reaches `lean` from there each way. The others fill the box
    evenly, no two at one height, reach or lean, so that each looks through a slot from a line of its own: SEAT_ROUNDS
    times SEAT_EYES of them. With `triangles`, the aircraft as it stands, only places in open air are among them, by
    open_air(): where the eye rests always is, as that is where the game puts the player."""
    at = np.asarray(at, float)
    most = SEAT_ROUNDS * SEAT_EYES
    corners = np.array([(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1) if i or j or k], float)
    corners = corners * lean + at
    if triangles is None:
        others = np.array([[halton(n, 2), halton(n, 3), halton(n, 5)] for n in range(1, most + 1)])
        return np.concatenate([at[None], corners]), (2 * others - 1) * lean + at
    corners, others, n = corners[open_air(triangles, at, corners)], [], 1
    while sum(len(o) for o in others) < most and n < 16 * most:
        some = np.array([[halton(k, 2), halton(k, 3), halton(k, 5)] for k in range(n, n + most // 2)])
        some = (2 * some - 1) * lean + at
        others.append(some[open_air(triangles, at, some)])
        n += most // 2
    return np.concatenate([at[None], corners]), np.concatenate(others)[:most]


def places_beside(triangles, hidden, metre=1.0, turn=0):
    """Where someone beside a part stands to look at those of its triangles that were not seen from far off: about each
    half metre of them, BESIDE metres away, 32 ways round, in the open. A place that a skin comes within CLEAR of is
    left out, and one inside the structure, from which nine ways in ten meet it. From far off a hull hides the cars
    that hang beside it, and a fuselage its nacelles, from ways that are open from two metres: the Zeppelin's wing cars
    lost the wall that shows through their windows, the Gotha some of its engines, in their open nacelles (30
    December). Each `turn` gives other places. Returns them, and the middle of each half metre."""
    from scipy.spatial import cKDTree
    from scipy.spatial.transform import Rotation
    points = sampled(hidden, 0.1 * metre, 32)[0]
    cubes, which = np.unique(np.floor(points / (0.5 * metre)).astype(int), axis=0, return_inverse=True)
    middle = np.stack([np.bincount(which.ravel(), points[:, k]) for k in range(3)], axis=1) / np.bincount(which.ravel())[:, None]
    ways = np.array([d for d in directions(32)], float) @ Rotation.random(random_state=turn).as_matrix()
    places = (middle[:, None, None] + ways[None, :, None] * np.array(BESIDE)[None, None, :, None] * metre).reshape(-1, 3)
    # one of those that all but share a place
    _, first = np.unique(np.floor(places / (0.25 * metre)).astype(int), axis=0, return_index=True)
    places = places[np.sort(first)]
    skin = cKDTree(np.concatenate([sampled(triangles, 0.05 * metre, 64)[0], triangles.reshape(-1, 3)]))
    places = places[skin.query(places)[0] > CLEAR * metre]
    a, e1, e2 = triangles[:, 0], triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    axes, round_ = np.concatenate([np.eye(3), -np.eye(3)]), np.array([d for d in directions(64)], float)

    def meets_it(q, along, to_a, d):
        h = np.cross(d, e2)
        det = (h * e1).sum(axis=1)
        with np.errstate(divide='ignore', invalid='ignore'):
            u, v, w = (h * to_a).sum(axis=1) / det, (q @ d) / det, along / det
            return ((np.abs(det) > 1e-14) & (u >= 0) & (v >= 0) & (u + v <= 1) & (w > 0)).any()

    low, high = triangles.reshape(-1, 3).min(axis=0), triangles.reshape(-1, 3).max(axis=0)
    ok = np.ones(len(places), bool)
    for i in np.nonzero((places > low).all(axis=1) & (places < high).all(axis=1))[0]:
        to_a = places[i] - a
        q = np.cross(to_a, e1)
        along = (e2 * q).sum(axis=1)
        if all(meets_it(q, along, to_a, d) for d in axes):
            ok[i] = np.mean([meets_it(q, along, to_a, d) for d in round_]) < 0.9
    return places[ok], middle


def bomb_sight(directory):
    """Where the aircraft's bomb sight looks from, by the aircraft.json, in an OBJ's axes; None if it has none."""
    import acjson
    path = acjson.aircraft_json(directory)
    at = acjson.load(path)[0].get('bombSight') if os.path.exists(path) else None
    return (float(at[0]), float(at[2]), float(at[1])) if at else None


def turned_about(corners, pivot, axis, degrees):
    """The corners turned about the hinge by an angle of the aircraft.json, whose axes are an OBJ's with two of them
    changed about: so the turn is the other way round here."""
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    t = -math.radians(degrees)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    r = np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * (k @ k)
    return (corners - pivot) @ r.T + pivot


def hiding(mesh):
    """The corners of a model's triangles that hide what is behind them, those seen from both sides each way."""
    casts, both = materials(mesh)
    corners = mesh.v[mesh.f[:, :, 0]]
    return np.concatenate([corners[casts], corners[casts & both][:, ::-1]])


def gunners(directory):
    """The models of the gunners' weapons and posts, by the aircraft.json: they are in the gunner's own axes, at
    acweapon.py's UNITS to the metre."""
    import acjson
    path = acjson.aircraft_json(directory)
    if not os.path.exists(path):
        return set()
    data = acjson.load(path)[0]
    named = {s.get(k) for group in ('mounts', 'seats') for s in data.get(group) or [] for k in ('weapon', 'post')}
    return {os.path.basename(n).removesuffix('.obj') + '.obj' for n in named if n}


def stands_on(directory):
    """The model that each part's model is fixed to, by the aircraft.json: a wing's is the airframe's, an aileron's
    its wing's. A part that spins, as the wheels do, is fixed to nothing, and the airframe is in no part."""
    import acjson
    path = acjson.aircraft_json(directory)
    if not os.path.exists(path):
        return {}
    flat = acjson.flatten(acjson.load(path)[0].get('parts') or [])
    model = {part['name']: part.get('model') for part in flat}
    on = {}
    for part in flat:
        parent = model.get(part['parent']) if part['parent'] else os.path.basename(directory) + '.obj'
        if part.get('model') and parent and not (part.get('axis') and not part.get('travel')):
            on[part['model']] = parent
    return on


def company(directory, model, hang):
    """What a model is seen with, in each pose the two take: the parts it is fixed to, up to the airframe, and the
    control surfaces that hang from it. A wing is seen with the fuselage that closes its root and with its ailerons,
    at rest and at each end of their travel; an aileron with its wing, as the wing stands to it at rest and at each
    end of its own travel. Drivers are taken each alone and together: the tail is seen with its rudder and its
    elevators in nine poses. The airframe is seen alone, as a wing or the tail can be torn from it, and what they
    covered then shows; a part that spins is seen alone, as what stands before it now does not a moment later.

    Each side of a hinge is seen once more without the other: the wing with no aileron, and the aileron with no
    wing. What shows through a hinge's gap is seen from few ways, too few to be found among those the model is
    looked at from, and all of it shows with the other side gone. An inner face that was missed there showed the
    sky through the wing, a line of it, with the aileron hard over.

    A wing that is torn away is therefore seen as it never was while it flew, from its root, and nothing is kept
    inside it for that: there the eye looks through it. Its inner faces were half its triangles.

    Returns the poses, each the corners of the triangles that hide, in the model's own place."""
    import itertools
    on = stands_on(directory)
    fixed, at = [], model
    while at in on:                                               # what it is fixed to, up to the airframe
        at = on[at]
        if os.path.exists(os.path.join(directory, at)):
            fixed.append(hiding(Mesh(os.path.join(directory, at))))
    own = next(((pivot, axis, travel) for surfaces in hang.values() for m, pivot, axis, _, travel in surfaces
                if m == model), None)
    if own:                                                       # a control surface: the rest turns about it
        if not fixed:
            return []
        fixed = np.concatenate(fixed)
        pivot, axis, travel = own
        return [turned_about(fixed, pivot, axis, -degrees) if degrees else fixed
                for degrees in (0.0, travel[0][1], travel[-1][1])] + [fixed[:0]]
    surfaces = [(hiding(Mesh(os.path.join(directory, m))), pivot, axis, driver, travel)
                for m, pivot, axis, driver, travel in hang.get(model, ()) if os.path.exists(os.path.join(directory, m))]
    if not surfaces:
        return [np.concatenate(fixed)] if fixed else []
    drivers = sorted({driver for _, _, _, driver, _ in surfaces}, key=str)
    poses = []
    for state in itertools.product((0, -1, 1), repeat=len(drivers)):
        pose = list(fixed)
        for corners, pivot, axis, driver, travel in surfaces:
            which = state[drivers.index(driver)]
            degrees = 0.0 if not which else (travel[0][1] if which < 0 else travel[-1][1])
            pose.append(turned_about(corners, pivot, axis, degrees) if degrees else corners)
        poses.append(np.concatenate(pose))
    poses.append(np.concatenate(fixed) if fixed else np.zeros((0, 3, 3)))
    return poses


DIRECTIONS = 600         # how many ways each model is looked at from outside
CELL = 0.00025           # the size of a cell of the picture it is drawn into, in metres, where the model allows it
CELLS = 4096             # the cells across a picture, and
TILES = 4                # the most pictures across the model: it is drawn in tiles, each a picture
EYE_CELLS = 4096         # the cells across each of the six ways the pilot looks: 36 to a degree in the middle
LEAN = 0.2               # how far the pilot's eye is taken from where it rests, each way, in metres: the seat
                         # moves, and the head leans
SEAT_EYES = 128          # how many places in that box the eye is put at a time
SEAT_ROUNDS = 32         # and how many times at most: it stops when a time finds no more than
SEAT_FEW = 4             # this many triangles
ALONE = {'cell': 0.001, 'rounds': 4, 'few': 32, 'hairlines': False}    # a part looked at alone: cells of a
                         # millimetre from far off, as nobody outside an aircraft sees less; no hairline shut, as no
                         # sheets are joined, so what shows through a crack is seen and stays; and the eye put in its
                         # box at most four times, 512 places, or until a time finds 32 triangles: a whole aircraft
                         # in a minute or two (Jay, 29 December). `sphere` looks from where the eye rests alone,
                         # every way: the Camel in 45 s and not 82, but from 49 other places of the seat the sky
                         # then showed through its cockpit in 197 pictures of 4,050, a hole 484 pixels wide in the
                         # worst
BESIDE = (0.5, 1, 2, 4)  # how far off someone beside a part stands, in metres, and
CLEAR = 0.25             # how near a skin may come to him
SIGHT = 0.02             # how far the bomb sight's eye is taken from where it is fixed, each way, in metres
CLIP = 0.05              # the game draws nothing nearer to the pilot's eye than this, in metres (CG_COCKPIT_NEAR)
ZOOM = 3                 # the pictures across each way from where the eye rests: 107 cells to a degree, as the
                         # game's zoom of 30 degrees shows on a screen 3840 wide
LENSES = (0.01, 0.05, 0.075, 0.1)   # how near the pilot's eye a picture begins, in metres: see seen()
SHUT = 0.001             # a hairline in the skin is shut that is no wider than twice this, in metres
SLACK = 0.0001           # how far behind a shut hairline's level a triangle may lie and still be seen, in metres
SMALL = 4.0              # a triangle of fewer cells than this may show and yet never be drawn
RINGS = 3                # how many triangles deep the small ones are kept beside one that is drawn, and the large
LARGE = 0.001            # a triangle of this area or more, in square metres, is large: 10 cm2


def halton(i, base):
    """The i-th of the numbers from 0 to 1 that fill it evenly in the order they come."""
    f, r = 1.0, 0.0
    while i:
        f /= base
        r += f * (i % base)
        i //= base
    return r


def directions(count):
    """Directions spread evenly about a sphere."""
    i = np.arange(count) + 0.5
    polar, turn = np.arccos(1 - 2 * i / count), math.pi * (1 + 5 ** 0.5) * i
    return np.stack([np.sin(polar) * np.cos(turn), np.cos(polar), np.sin(polar) * np.sin(turn)], axis=1)


MARKS = 2048             # the width of the picture in which the triangles that were drawn are marked
RUN = 1024               # how many triangles are drawn or left out together
BLOCK = 128              # and how many cells across are marked or left out together
BEHIND = 2e-6            # how far behind itself a triangle's back is drawn, of the picture's depth: some micrometres


class Pictures:
    """Draws triangles as the game does, the faces turned away left out, each in a colour that is its number, and
    tells which were drawn. The telling is done where the drawing is: a point for each cell of the picture is
    drawn into a second picture, at the place that is the number in its cell, and that one is read back when asked
    for. To read each picture back and look through it took nine tenths of the time."""

    PAINTER = ('''
        uniform float behind;
        void main() {
            gl_Position = gl_ModelViewProjectionMatrix * gl_Vertex;
            gl_Position.z += gl_Color.a * behind * gl_Position.w;
            gl_FrontColor = gl_Color;
        }''', '''
        uniform sampler2D shut, skin; uniform float cells, slack;
        void main() {
            vec2 at = gl_FragCoord.xy / cells;
            if (gl_FragCoord.z > min(texture2D(shut, at).r, texture2D(skin, at).r) + slack) discard;
            gl_FragColor = vec4(gl_Color.rgb, 0.0);
        }''')
    CLOSER = ('''
        void main() { gl_Position = vec4(gl_Vertex.xy, 0.0, 1.0); }''', '''
        uniform sampler2D depths; uniform vec2 step; uniform float nearest;
        void main() {
            vec2 at = gl_FragCoord.xy * abs(step.x + step.y);
            float z = texture2D(depths, at).r;
            for (int i = 1; i <= REACH; i++) {
                float a = texture2D(depths, at + step * float(i)).r, b = texture2D(depths, at - step * float(i)).r;
                z = nearest > 0.0 ? min(z, min(a, b)) : max(z, max(a, b));
            }
            gl_FragDepth = z;
        }''')
    MARKER = ('''
        uniform sampler2D numbers; uniform float cells; uniform vec2 marks;
        void main() {
            vec4 c = texture2DLod(numbers, (gl_Vertex.xy + 0.5) / cells, 0.0);
            float n = floor(c.r * 255.0 + 0.5) + floor(c.g * 255.0 + 0.5) * 256.0 + floor(c.b * 255.0 + 0.5) * 65536.0;
            float y = floor(n / marks.x), x = n - y * marks.x;
            gl_Position = c.a > 0.5 ? vec4(2.0, 2.0, 2.0, 1.0)
                                    : vec4((x + 0.5) / marks.x * 2.0 - 1.0, (y + 0.5) / marks.y * 2.0 - 1.0, 0.0, 1.0);
        }''', '''
        void main() { gl_FragColor = vec4(1.0); }''')

    def __init__(self, cells):
        # the window is hidden, but without this the program comes to the front, and takes the keys from whoever types
        os.environ.setdefault('SDL_MAC_BACKGROUND_APP', '1')
        import pygame
        from OpenGL import GL
        self.GL, self.cells = GL, cells
        if not pygame.get_init() or not pygame.display.get_surface():
            pygame.init()
            pygame.display.set_mode((64, 64), pygame.OPENGL | pygame.HIDDEN)

        def depths():
            texture = GL.glGenTextures(1)
            GL.glBindTexture(GL.GL_TEXTURE_2D, texture)
            GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_DEPTH_COMPONENT32F, cells, cells, 0, GL.GL_DEPTH_COMPONENT,
                            GL.GL_FLOAT, None)
            for name, value in ((GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST), (GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST),
                                (GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE), (GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)):
                GL.glTexParameteri(GL.GL_TEXTURE_2D, name, value)
            return texture

        # the picture: the numbers, and the depths of what is drawn
        self.buffer = GL.glGenFramebuffers(1)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.buffer)
        self.colour = GL.glGenTextures(1)
        GL.glBindTexture(GL.GL_TEXTURE_2D, self.colour)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, cells, cells, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST)
        GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, self.colour, 0)
        self.depth = depths()
        GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_TEXTURE_2D, self.depth, 0)
        assert GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
        # and pictures of depths alone: of the skin by itself, and two pairs in which the hairlines are shut
        self.only, self.shut, self.tight = [], [], []
        for held in (self.only, self.shut, self.shut, self.tight, self.tight):
            buffer, texture = GL.glGenFramebuffers(1), depths()
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, buffer)
            GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_TEXTURE_2D, texture, 0)
            GL.glDrawBuffer(GL.GL_NONE)
            GL.glReadBuffer(GL.GL_NONE)
            assert GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
            held.append((buffer, texture))
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.buffer)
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
        self.count = self.skin = self.most = 0
        self.uniforms = {}
        # one program draws the depths and then the numbers, so that a triangle is as deep both times
        self.painter = self.program(*self.PAINTER)
        self.closers = {}
        # a point for each cell, for the program that puts it where its cell's number says: block by block of the
        # picture, so that the cells of a box are a few runs of them
        blocks = -(-cells // BLOCK)
        grid = np.stack(np.meshgrid(np.arange(blocks * BLOCK, dtype=np.int16),
                                    np.arange(blocks * BLOCK, dtype=np.int16)), axis=2)
        grid = grid.reshape(blocks, BLOCK, blocks, BLOCK, 2).transpose(0, 2, 1, 3, 4).reshape(-1, 2)
        grid = grid[(grid[:, 0] < cells) & (grid[:, 1] < cells)]
        wide = np.minimum(BLOCK, cells - np.arange(blocks) * BLOCK)
        self.blocks = wide[:, None] * wide[None, :]                       # how many cells each block holds
        self.block = np.concatenate([[0], np.cumsum(self.blocks.reshape(-1))[:-1]]).reshape(blocks, blocks)
        self.cell, self.sheet = GL.glGenBuffers(1), GL.glGenBuffers(1)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.cell)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, grid.nbytes, np.ascontiguousarray(grid), GL.GL_STATIC_DRAW)
        whole = np.array([-1, -1, 3, -1, -1, 3], np.float32)       # one triangle over the whole picture
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.sheet)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, whole.nbytes, whole, GL.GL_STATIC_DRAW)
        self.marker = self.program(*self.MARKER)
        self.marks = self.marked = None

    def uniform(self, program, name):
        if (program, name) not in self.uniforms:
            self.uniforms[program, name] = self.GL.glGetUniformLocation(program, name)
        return self.uniforms[program, name]

    def program(self, vertex, fragment):
        from OpenGL.GL import shaders
        GL = self.GL
        return shaders.compileProgram(shaders.compileShader(vertex, GL.GL_VERTEX_SHADER),
                                      shaders.compileShader(fragment, GL.GL_FRAGMENT_SHADER), validate=False)

    def load(self, corners, numbers, most, skin=0, backs=None):
        """The triangles that are drawn, by their corners' positions, and each one's number, below `most`: a number
        may be `most`, for what hides and is not looked for, as the model's company is. The first `skin` of them are
        the skin, whose wider hairlines are shut. `backs` tells which are the backs of triangles seen from both
        sides: each is drawn a hair behind where it is, so that a face lying upon it, turned to the eye, is the
        one that is drawn. The game lights a triangle by its own normal from either side: a back is dark."""
        GL = self.GL
        assert most < 1 << 24
        at = np.ascontiguousarray(corners, np.float32)
        ids = np.ascontiguousarray(np.repeat(numbers.astype('<u4'), 3)).view(np.uint8).reshape(-1, 4)
        if backs is not None:
            ids[np.repeat(np.asarray(backs, bool), 3), 3] = 255
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.at)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, at.nbytes, at, GL.GL_STATIC_DRAW)
        GL.glVertexPointer(3, GL.GL_FLOAT, 0, None)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.ids)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, ids.nbytes, ids, GL.GL_STATIC_DRAW)
        GL.glColorPointer(4, GL.GL_UNSIGNED_BYTE, 0, None)
        self.count, self.skin, self.most = at.size // 3, skin * 3, most
        # the triangles in runs, in the order they are drawn in, and the ball that holds each run: a picture of a
        # box draws the runs that reach it, and no others. The skin's runs end where the skin does
        starts = np.unique(np.concatenate([np.arange(0, skin, RUN), np.arange(skin, len(numbers), RUN)]))
        ends = np.append(starts[1:], len(numbers))[:len(starts)]
        self.first, self.size = (starts * 3).astype(np.int32), ((ends - starts) * 3).astype(np.int32)
        points = at.reshape(-1, 3)
        self.middle = np.array([points[a * 3:b * 3].mean(axis=0) for a, b in zip(starts, ends)]).reshape(-1, 3)
        self.radius = np.array([np.linalg.norm(points[a * 3:b * 3] - m, axis=1).max()
                                for a, b, m in zip(starts, ends, self.middle)])
        self.skins = int(np.searchsorted(starts, skin))
        # the picture of the marks, cleared: a cell for each number
        if self.marks is not None:
            GL.glDeleteFramebuffers(1, [self.marks])
            GL.glDeleteTextures([self.marked])
        self.high = (most + MARKS) // MARKS
        self.marks, self.marked = GL.glGenFramebuffers(1), GL.glGenTextures(1)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.marks)
        GL.glBindTexture(GL.GL_TEXTURE_2D, self.marked)
        GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, MARKS, self.high, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
        GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST)
        GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, self.marked, 0)
        assert GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
        GL.glClearColor(0, 0, 0, 0)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT)
        GL.glClearColor(1, 1, 1, 1)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.buffer)
        GL.glBindTexture(GL.GL_TEXTURE_2D, self.colour)

    @property
    def drawn(self):
        """Which numbers were drawn since the triangles were loaded."""
        GL = self.GL
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.marks)
        got = GL.glReadPixels(0, 0, MARKS, self.high, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.buffer)
        return np.frombuffer(got, np.uint8)[::4][:self.most + 1] > 0

    def draw(self, matrix, reach=1, slack=1e-6, box=None, hairlines=True):
        """Draws the triangles under a matrix that takes a point to the cube from -1 to 1, and marks those in front.
        `box` is the part of the picture, in cells (x0, y0, x1, y1), that holds every triangle that is looked for:
        nothing is drawn or marked outside it, and what it gives within is the same. A wing fills a strip of its
        picture, and the cells beside it took most of the time.
        The depths are drawn first. Then the hairlines in them are shut: each cell takes the nearest depth within
        a cell of it, and then the farthest of those within a cell, which leaves a flat or a rounded surface as deep
        as it was, however it is turned, and fills a crack of two cells to the level of its edges. The skin is
        drawn by itself too, and shut `reach` cells wide: what lies between its sheets where they lap or all but
        meet is not seen through them, and the gap between two fins of an engine is left open. Then each triangle
        is drawn where it is in front, and no more than `slack` of the depth behind either shut picture.
        Without `hairlines` nothing is shut, and a triangle is drawn wherever it is in front, as the game draws it:
        through every crack and slot, however narrow."""
        GL = self.GL
        GL.glMatrixMode(GL.GL_MODELVIEW)
        GL.glLoadIdentity()
        GL.glMatrixMode(GL.GL_PROJECTION)
        GL.glLoadMatrixf(np.ascontiguousarray(matrix.T, np.float32))
        GL.glUseProgram(self.painter)
        GL.glUniform1i(self.uniform(self.painter, 'shut'), 0)
        GL.glUniform1i(self.uniform(self.painter, 'skin'), 1)
        GL.glUniform1f(self.uniform(self.painter, 'cells'), float(self.cells))
        GL.glUniform1f(self.uniform(self.painter, 'slack'), 2.0)
        GL.glUniform1f(self.uniform(self.painter, 'behind'), BEHIND)
        GL.glDepthMask(True)
        GL.glDepthFunc(GL.GL_LESS)
        wide = reach > 1 and self.skin
        # each shutting reads `reach` cells beyond what the one before it wrote, four times: so much more is drawn
        if box is not None:
            more = 4 * (reach if wide else 1) + 2
            x0, y0 = max(0, int(box[0]) - more), max(0, int(box[1]) - more)
            x1, y1 = min(self.cells, int(box[2]) + more), min(self.cells, int(box[3]) + more)
            # the runs whose balls reach that much of the picture: the matrix is of a view from far off
            at = (self.middle @ matrix[:2, :3].T + matrix[:2, 3] + 1) / 2 * self.cells
            ball = self.radius * np.linalg.norm(matrix[0, :3]) / 2 * self.cells + 1
            near = (at[:, 0] + ball >= x0) & (at[:, 0] - ball <= x1) & \
                   (at[:, 1] + ball >= y0) & (at[:, 1] - ball <= y1)

            def joined(which, first, size):
                """The runs chosen, those that follow one another as one."""
                step = np.diff(np.concatenate([[0], which.astype(np.int8), [0]]))
                begin, end = np.nonzero(step == 1)[0], np.nonzero(step == -1)[0] - 1
                return np.ascontiguousarray(first[begin]), np.ascontiguousarray(first[end] + size[end] - first[begin])

            runs = joined(near, self.first, self.size)
            skins = joined(near[:self.skins], self.first[:self.skins], self.size[:self.skins])

        def triangles(skin=False):
            if box is None:
                GL.glDrawArrays(GL.GL_TRIANGLES, 0, self.skin if skin else self.count)
            else:
                first, size = skins if skin else runs
                if len(first):
                    GL.glMultiDrawArrays(GL.GL_TRIANGLES, first, size, len(first))

        if wide:
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.only[0][0])
            GL.glClear(GL.GL_DEPTH_BUFFER_BIT)
            if box is not None:
                GL.glEnable(GL.GL_SCISSOR_TEST)
                GL.glScissor(x0, y0, x1 - x0, y1 - y0)
            triangles(skin=True)
            GL.glDisable(GL.GL_SCISSOR_TEST)
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.buffer)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
        if box is not None:
            GL.glEnable(GL.GL_SCISSOR_TEST)
            GL.glScissor(x0, y0, x1 - x0, y1 - y0)
        GL.glColorMask(False, False, False, False)
        triangles()
        if hairlines:
            # shut the hairlines
            GL.glDepthFunc(GL.GL_ALWAYS)
            GL.glDisable(GL.GL_CULL_FACE)
            GL.glDisableClientState(GL.GL_COLOR_ARRAY)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.sheet)
            GL.glVertexPointer(2, GL.GL_FLOAT, 0, None)
            shut = self.closed(self.depth, self.shut, 1)
            tight = self.closed(self.only[0][1], self.tight, reach) if wide else shut
            GL.glEnable(GL.GL_CULL_FACE)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.at)
            GL.glVertexPointer(3, GL.GL_FLOAT, 0, None)
            GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.ids)
            GL.glEnableClientState(GL.GL_COLOR_ARRAY)
            # the numbers, of what is in front and no farther than the shut depths
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.buffer)
            GL.glUseProgram(self.painter)
            GL.glUniform1f(self.uniform(self.painter, 'slack'), slack)
            GL.glActiveTexture(GL.GL_TEXTURE1)
            GL.glBindTexture(GL.GL_TEXTURE_2D, tight)
            GL.glActiveTexture(GL.GL_TEXTURE0)
            GL.glBindTexture(GL.GL_TEXTURE_2D, shut)
        # else the numbers of what is in front: the slack is still the whole depth, which sets no triangle aside
        GL.glColorMask(True, True, True, True)
        GL.glDepthMask(False)
        GL.glDepthFunc(GL.GL_LEQUAL)
        triangles()
        # mark the numbers in the picture: a point for each of its cells, into the picture of the marks
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.marks)
        GL.glViewport(0, 0, MARKS, self.high)
        GL.glDisable(GL.GL_DEPTH_TEST)
        GL.glDisableClientState(GL.GL_COLOR_ARRAY)
        GL.glUseProgram(self.marker)
        GL.glUniform1i(self.uniform(self.marker, 'numbers'), 0)
        GL.glUniform1f(self.uniform(self.marker, 'cells'), float(self.cells))
        GL.glUniform2f(self.uniform(self.marker, 'marks'), float(MARKS), float(self.high))
        GL.glBindTexture(GL.GL_TEXTURE_2D, self.colour)
        GL.glDisable(GL.GL_SCISSOR_TEST)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.cell)
        GL.glVertexPointer(2, GL.GL_SHORT, 0, None)
        if box is None:
            GL.glDrawArrays(GL.GL_POINTS, 0, self.cells * self.cells)
        else:                                       # the blocks that hold the box's cells, a row of them at a time
            across, down = slice(x0 // BLOCK, (x1 - 1) // BLOCK + 1), slice(y0 // BLOCK, (y1 - 1) // BLOCK + 1)
            first = np.ascontiguousarray(self.block[down, across.start], np.int32)
            GL.glMultiDrawArrays(GL.GL_POINTS, first, np.ascontiguousarray(self.blocks[down, across].sum(axis=1),
                                                                           np.int32), len(first))
        GL.glUseProgram(0)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.at)
        GL.glVertexPointer(3, GL.GL_FLOAT, 0, None)
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, self.ids)
        GL.glEnableClientState(GL.GL_COLOR_ARRAY)
        GL.glEnable(GL.GL_DEPTH_TEST)
        GL.glViewport(0, 0, self.cells, self.cells)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, self.buffer)

    def closed(self, source, pair, reach):
        """The picture of depths with its hairlines shut, in one of the pair: along the rows and then the columns,
        the nearest within the reach and then the farthest. The whole picture is drawn over, as one triangle."""
        GL = self.GL
        if reach not in self.closers:
            self.closers[reach] = self.program(self.CLOSER[0], '#define REACH %d\n' % reach + self.CLOSER[1])
        closer = self.closers[reach]
        GL.glUseProgram(closer)
        GL.glUniform1i(self.uniform(closer, 'depths'), 0)
        step = 1.0 / self.cells
        for k, (across, nearest) in enumerate((((step, 0.0), 1.0), ((0.0, step), 1.0),
                                               ((step, 0.0), -1.0), ((0.0, step), -1.0))):
            buffer, texture = pair[k % 2]
            GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, buffer)
            GL.glBindTexture(GL.GL_TEXTURE_2D, source)
            GL.glUniform2f(self.uniform(closer, 'step'), *across)
            GL.glUniform1f(self.uniform(closer, 'nearest'), nearest)
            GL.glDrawArrays(GL.GL_TRIANGLES, 0, 3)
            source = texture
        return source

    def close(self):
        GL = self.GL
        GL.glUseProgram(0)
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, 0)
        others = self.only + self.shut + self.tight
        GL.glDeleteFramebuffers(1 + len(others), [self.buffer] + [buffer for buffer, _ in others])
        GL.glDeleteTextures([self.colour, self.depth] + [texture for _, texture in others])
        GL.glDeleteBuffers(4, [self.at, self.ids, self.cell, self.sheet])
        for program in [self.marker, self.painter] + list(self.closers.values()):
            GL.glDeleteProgram(program)
        if self.marks is not None:
            GL.glDeleteFramebuffers(1, [self.marks])
            GL.glDeleteTextures([self.marked])


def outside(direction, centre, radius, deep, along=None):
    """The matrix of a view from far off, looking against the direction, that holds what is within the radius of
    the centre across it, and within `deep` of it along it. Its rows run along `along`, if given, as far as the
    direction lets them: a long model then lies along the picture and not across its corners."""
    d = direction / np.linalg.norm(direction)
    right = None
    if along is not None:
        right = along - (along @ d) * d
        right = right / np.linalg.norm(right) if np.linalg.norm(right) > 0.2 else None
    if right is None:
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
            # the least of the picture over each cell of a coarse grid, and the triangle's box of cells. A picture
            # of under 256 texels a side is its own grid.
            high, wide = alpha.shape
            ny, nx = min(256, high), min(256, wide)
            coarse = alpha[:high // ny * ny, :wide // nx * nx].reshape(ny, high // ny, nx, wide // nx).min(axis=(1, 3))
            uv = mesh.vt[mesh.f[mine][:, :, 1]] % 1.0
            x, y = uv[:, :, 0] * nx, (1 - uv[:, :, 1]) * ny
            x0, x1 = np.floor(x.min(axis=1)).astype(int), np.minimum(np.floor(x.max(axis=1)).astype(int), nx - 1)
            y0, y1 = np.clip(np.floor(y.min(axis=1)).astype(int), 0, ny - 1), np.minimum(np.floor(y.max(axis=1)).astype(int), ny - 1)
            total = np.zeros((ny + 1, nx + 1), np.int64)
            total[1:, 1:] = np.cumsum(np.cumsum(~coarse, axis=0), axis=1)
            clear = total[y1 + 1, x1 + 1] - total[y0, x1 + 1] - total[y1 + 1, x0] + total[y0, x0]
            casts[mine] = clear == 0
    return casts, both


def seen(mesh, own=(), eye=None, poses=(), skin=(), seats=(), sights=(), tell=None, cell=CELL, rounds=SEAT_ROUNDS,
         few=SEAT_FEW, sphere=False, hairlines=True):
    """Which triangles anybody can see: from far off in every direction, and from the pilot's eye, as the game
    draws the model, where a face that is turned away is neither drawn nor hides anything. A triangle is seen if it
    is drawn in any of the pictures. One too small for that to be sure is seen if it lies beside one that is, in the
    same surface, and so is a large one: the model is looked at from some hundreds of directions, and a large
    triangle that is hidden but for a corner shows from fewer than those find, and shows much when it does. The
    Nieuport 17's rudder is two sheets of fabric, each drawn on both faces and open beneath, whose inner faces are
    fans of a few triangles: those that went showed the sky in a line of dots, from below, with the rudder held
    over. The materials that only the aircraft's own pilot is shown, `own`, are left out of a second round:
    the others see what they'd hide. `poses` are the model's company, by company(): it is drawn once with each,
    which hides what it hides and is not itself looked for; with none, the model is drawn alone. `skin` names the
    materials of the skin: nothing is seen through a hairline between its sheets that is no wider than twice SHUT,
    from far off; the pilot's eye is too near for that.

    The game draws nothing that stands within 5 cm of the pilot's eye, measured along his view (CG_COCKPIT_NEAR): a
    sheet nearer than that is cut away, toward the edge of the screen one up to twice as far, and what lay behind
    it shows. So the pilot's eye looks through several lenses, LENSES, the nearest for what is close to him and the
    rest for what the game shows behind it. The Nieuport 17's eye rests 16 mm above the decking behind the cockpit:
    looking back, its pilot sees the sheet under that decking, which went while one lens was looked through.

    The pilot's eye is not at one place. The seat moves by half a metre each way (CG_SEAT_RANGE), the head leans as
    it is tracked, and the view zooms to 30 degrees. What lies behind a slot shows from a line of places and from no
    other: the inner faces of the Snipe's gun jackets, behind their louvres, were seen from none of 27 places 20 cm
    apart, and from the seat as it was filmed the sky showed through the jackets in three slivers. So `eye`, where
    the eye rests, is looked from at each of those 27, and at the zoom's scale from where it rests, and then from
    SEAT_EYES places at a time, anywhere within LEAN of it each way, until a time finds next to nothing more:
    whatever one of them draws is seen. Only a place in open air is looked from, by open_air(), but for where the
    eye rests: `eye` is those places, by eye_places(). `tell`, a list, is told how many it took. `seats` are
    (places, company) for a part that is not the airframe: the eye's places as they stand to the part in a pose,
    and what hides the part from them in that pose.

    From an eye no hairline is shut. Far off, a crack of half a millimetre is a fault of the model's that nobody
    sees through. But the pictures from the eye are of 36 cells to a degree, where two cells are a millimetre and
    a half at the guns: the slots between the louvres of the Snipe's jackets were shut as cracks are, and that, more
    than the places of the eye, is why the jackets' inner faces went. From an eye a crack shows what the game shows
    through it, and that is kept.

    `sights` are (places, company) too, for the bomb sight (`bombSight` in the aircraft.json), which looks from a
    place fixed under the floor at where a bomb would fall, with the aircraft drawn as others see it, without
    `own`: it is looked from as the pilot's eye is, all round, from every place within SIGHT of it."""
    casts, both = materials(mesh)
    hidden = np.isin(mesh.group, [g for g in range(len(mesh.groups)) if mesh.material(g).split('/')[-1] in own])
    corners = mesh.v[mesh.f[:, :, 0]]
    # by the corners that its triangles use: the Gotha's gun posts, of 20 triangles, carry the whole aircraft's
    # points, and were drawn as large as it is
    used = mesh.v[np.unique(mesh.f[:, :, 0])] if len(mesh.f) else mesh.v
    centre = (used.max(axis=0) + used.min(axis=0)) / 2
    radius = np.linalg.norm(used - centre, axis=1).max() * 1.02
    visible = ~casts                                    # what hides nothing is kept
    tight = np.isin(mesh.group, [g for g in range(len(mesh.groups)) if mesh.material(g).split('/')[-1] in skin])
    numbers = np.arange(len(mesh.f))
    everything = np.ones(len(mesh.f), bool)

    def load(pictures, which, others=None):
        """The casting triangles among these, those seen from both sides drawn once each way, and the company. A
        sheet seen from both sides often has a twin upon it that faces the other way, as a pipe's wall has: from
        each side the one that faces the eye is seen, and its twin's back, which the game would draw dark, is not.
        Where the twin's own side is never looked at, as inside the pipe, the twin goes."""
        one, two = which & casts, which & casts & both
        order = [(one & tight, 1), (two & tight, -1), (one & ~tight, 1), (two & ~tight, -1)]
        some = [corners[w][:, ::way] for w, way in order] + ([others] if others is not None else [])
        count = 0 if others is None else len(others)
        pictures.load(np.concatenate(some), np.concatenate([numbers[w] for w, _ in order] + [np.full(count, len(mesh.f))]),
                      len(mesh.f), int((one & tight).sum() + (two & tight).sum()),
                      np.concatenate([np.full(int(w.sum()), way < 0) for w, way in order] + [np.zeros(count, bool)]))

    # of the company, what stands within the model's own reach: the rest hides it from no more than some directions
    near, deep = [], radius
    for others in poses:
        middle = others.mean(axis=1)
        reach = np.linalg.norm(others - middle[:, None], axis=2).max(axis=1)
        others = others[np.linalg.norm(middle - centre, axis=1) < radius + reach]
        near.append(others)
        if len(others):
            deep = max(deep, np.linalg.norm(others.reshape(-1, 3) - centre, axis=1).max() * 1.02)

    tiles = int(np.clip(np.ceil(2 * radius / cell / CELLS), 1, TILES))
    cells = int(np.clip(2 * radius / cell / tiles, 512, CELLS))
    pictures = Pictures(cells)
    reach = max(1, int(np.ceil(SHUT / (2 * radius / cells / tiles))))
    # the way the model is longest, for the pictures to lie along
    spread = mesh.v[np.unique(mesh.f[:, :, 0])] - centre
    along = np.linalg.eigh(spread.T @ spread)[1][:, -1]
    for which in [everything] + ([~hidden] if hidden.any() else []):
        looked = corners[which & casts]
        for others in near or [None]:
            load(pictures, which, others)
            for d in directions(DIRECTIONS):
                whole = outside(d, centre, radius, deep, along)
                # where each triangle that is looked for lies in the picture, in cells of all its tiles
                flat = ((looked @ whole[:2, :3].T + whole[:2, 3]) + 1) / 2 * (cells * tiles)
                low, high = flat.min(axis=1), flat.max(axis=1)
                for i in range(tiles):
                    for j in range(tiles):
                        x0, y0 = i * cells, j * cells
                        mine = (high[:, 0] >= x0) & (low[:, 0] <= x0 + cells) & \
                               (high[:, 1] >= y0) & (low[:, 1] <= y0 + cells)
                        if not mine.any():
                            continue
                        box = (max(low[mine, 0].min() - x0, 0), max(low[mine, 1].min() - y0, 0),
                               min(high[mine, 0].max() - x0 + 1, cells), min(high[mine, 1].max() - y0 + 1, cells))
                        tile = np.diag([tiles, tiles, 1.0, 1.0])
                        tile[0, 3], tile[1, 3] = tiles - 1 - 2 * i, tiles - 1 - 2 * j
                        pictures.draw(tile @ whole, reach, SLACK / (2 * deep), box, hairlines)
            visible |= pictures.drawn[:-1]
    pictures.close()
    cells *= tiles

    ways = [((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, 1, 0)), ((0, 1, 0), (0, 0, 1)), ((0, -1, 0), (0, 0, 1)),
            ((0, 0, 1), (0, 1, 0)), ((0, 0, -1), (0, 1, 0))]
    points = mesh.v[np.unique(mesh.f[casts][:, :, 0])] if casts.any() else np.zeros((0, 3))

    def looks(pictures, at, near, far, across=1, cull=False):
        """The six ways from an eye, each `across` pictures wide; with `cull`, only the ways that hold some of the
        model, or come near to. Returns how many pictures it drew."""
        drew = 0
        for forward, up in ways:
            whole = inside(at, np.array(forward, float), np.array(up, float), near, far)
            if cull:
                c = points @ whole[:, :3].T + whole[:, 3]
                if not ((c[:, 3] > 0) & (np.abs(c[:, 0]) <= 2 * c[:, 3]) & (np.abs(c[:, 1]) <= 2 * c[:, 3])).any():
                    continue
            for i in range(across):
                for j in range(across):
                    tile = np.diag([across, across, 1.0, 1.0])
                    tile[0, 3], tile[1, 3] = across - 1 - 2 * i, across - 1 - 2 * j
                    pictures.draw(tile @ whole, hairlines=False)
                    drew += 1
        return drew

    def gaze(which, others, places, lenses):
        """Looks at the model from an eye, and adds what any picture draws to what is seen. `places` are where the
        eye is put, by eye_places(): where it rests, from which it looks at the zoom's scale too, with the corners,
        the edges and the faces of its box; and the many others in the box, which are looked from SEAT_EYES at a
        time until a time finds no more than SEAT_FEW, or they are all done. Returns how many of those were looked
        from, and what each time found."""
        corners, more = places
        pictures = Pictures(EYE_CELLS)
        load(pictures, which, others)
        away = np.linalg.norm(np.concatenate([corners, more]) - centre, axis=1)
        far = 1.1 * (away.max() + deep)
        cull = away.min() > radius                                      # an eye within the model looks every way
        for near in lenses:
            looks(pictures, corners[0], near, far, ZOOM, cull)
            for at in corners:
                looks(pictures, at, near, far, 1, cull)
        visible[:] |= pictures.drawn[:-1]
        was, eyes, found = int(visible.sum()), 0, []
        while eyes < len(more) and (not found or found[-1] > few) and len(found) < rounds:
            for at in more[eyes:eyes + SEAT_EYES]:
                eyes += 1
                looks(pictures, at, (lenses[1:] or lenses)[eyes % max(1, len(lenses) - 1)], far, 1, cull)
            visible[:] |= pictures.drawn[:-1]
            found.append(int(visible.sum()) - was)
            was += found[-1]
        pictures.close()
        return eyes, found

    found = []
    while not hairlines and (casts & ~visible).any() and len(found) < rounds and (not found or found[-1][1] > few):
        # from beside the part, for what was not seen yet: from other places each time, until a time finds next to
        # nothing
        metre = cell / ALONE['cell']
        places, middle = places_beside(corners[casts], corners[casts & ~visible], metre, len(found))
        pictures = Pictures(EYE_CELLS // 2)
        load(pictures, everything, None)
        was = int(visible.sum())
        for at in places:
            some = middle[np.linalg.norm(middle - at, axis=1) < (max(BESIDE) + 1) * metre]
            far = 1.1 * (np.linalg.norm(at - centre) + radius)
            for forward, up in ways:
                whole = inside(at, np.array(forward, float), np.array(up, float), CLIP * metre, far)
                c = some @ whole[:, :3].T + whole[:, 3]
                if ((c[:, 3] > 0) & (np.abs(c[:, 0]) <= 1.5 * c[:, 3]) & (np.abs(c[:, 1]) <= 1.5 * c[:, 3])).any():
                    pictures.draw(whole, hairlines=False)
        visible |= pictures.drawn[:-1]
        pictures.close()
        found.append((len(places), int(visible.sum()) - was))
    if found and tell is not None:
        tell.append('it was looked at from %d places beside it, which found %s more' % (
            sum(n for n, _ in found), ', '.join(str(n) for _, n in found)))

    def around(which, others, at):
        """Looks every way from one place: as many views as the model is looked at from outside, each a quarter of
        a turn wide and turned its own way, so that each way is looked along through many grids of cells; nothing
        nearer than the game draws, CLIP. Returns how many more triangles that found."""
        pictures = Pictures(EYE_CELLS)
        load(pictures, which, others)
        far = 1.1 * (np.linalg.norm(at - centre) + deep)
        for d in directions(DIRECTIONS):
            d = np.asarray(d, float)
            up = np.array([0.0, 1.0, 0.0]) if abs(d[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
            up -= d * (up @ d)
            pictures.draw(inside(at, d, up / np.linalg.norm(up), CLIP, far), hairlines=False)
        was = int(visible.sum())
        visible[:] |= pictures.drawn[:-1]
        pictures.close()
        return int(visible.sum()) - was

    if eye is not None and sphere:
        found = around(everything, None, np.asarray(eye[0][0], float))
        if tell is not None:
            tell.append('the eye looked every way from where it rests, which found %d more' % found)
    elif eye is not None:
        # the airframe, from the pilot's eye, alone: what a wing or the tail hid from him shows when it is torn off
        eyes, found = gaze(everything, None, eye, LENSES)
        if tell is not None:
            tell.append('the eye looked from %d places in its box, %d at a time, which found %s more' % (
                eyes, SEAT_EYES, ', '.join(str(n) for n in found)))
    # another part, from the pilot's eye, behind its company: the airframe hides most of it from him. And any part,
    # the airframe too, from the bomb sight
    for each, which, whose in ((seats, everything, 'the eye'), (sights, ~hidden, 'the bomb sight')):
        eyes, more = 0, 0
        for places, others in each:
            if sphere:
                eyes, more = eyes + 1, more + around(which, None, np.asarray(places[0][0], float))
                continue
            n, found = gaze(which, others if others is not None and len(others) else None, places, LENSES[1:2])
            eyes, more = eyes + n, more + sum(found)
        if each and tell is not None:
            tell.append('%s looked at it from %d places, which found %d more' % (whose, eyes, more))

    # the small ones beside a seen one, and the large: across an edge that both run along, each its own way, and not
    # folded back
    normal, size = mesh.normals()
    small, large = size / 2 < SMALL * (2 * radius / cells) ** 2, size / 2 >= LARGE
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
        more = beside & (small | large) & ~visible
        if not more.any():
            break
        visible |= more
    return visible


FLAT = 0.0002            # how far the surface may come from where it was, in metres
PAINT = 0.00012          # how far a texture coordinate may come from where it was: a quarter of a texel of 2048
SHADE = 0.009            # and a normal: half a degree
GREY = 0.02              # and the occlusion baked for a vertex, of 1
TURN = 0.2               # how far a new triangle may face from the surface that was read beneath it, in radians
SOUND = 0.0001           # a triangle lower than this, in metres, faces no way that can be held to
STEP = 0.006             # how closely a triangle is sampled, to measure it against the surface as it was read
STEPS = 12               # and the most samples along a new triangle's side; along one that was read, CLOUD
CLOUD = 64
NEIGHBOURS = 12          # how many of the nearest places of the surface as it was read are looked at, for each sample
GRID = 0.00002           # two triangles this near a place are both at it: a vertex is read to a hundredth of a millimetre


def sampled(triangles, step=STEP, steps=STEPS):
    """Places over each triangle, a grid of them no wider than `step` or of `steps` to a side, without its corners,
    and which triangle each is on."""
    out, whose = [], []
    sides = np.linalg.norm(triangles - np.roll(triangles, 1, axis=1), axis=2).max(axis=1)
    count = np.clip(np.ceil(sides / step), 2, steps).astype(int)
    for n in np.unique(count):
        if n not in GRIDS:
            GRIDS[n] = np.array([[i, j, n - i - j] for i in range(n + 1) for j in range(n + 1 - i)
                                 if max(i, j, n - i - j) < n], float) / n
        mine = np.nonzero(count == n)[0]
        out.append(np.einsum('gk,tkx->tgx', GRIDS[n], triangles[mine]).reshape(-1, 3))
        whose.append(np.repeat(mine, len(GRIDS[n])))
    if not out:
        return np.zeros((0, 3)), np.zeros(0, np.int64)
    return np.concatenate(out), np.concatenate(whose)


GRIDS = {}


class Surface:
    """A surface as it was read: its triangles, the way each faces, and a cloud of places over them, by which the
    triangles near any place are found."""

    def __init__(self, corners):
        from scipy.spatial import cKDTree
        self.corners = corners
        cloud, of = sampled(corners, STEP, CLOUD)
        self.of = np.concatenate([of, np.repeat(np.arange(len(corners)), 3)])
        self.tree = cKDTree(np.concatenate([cloud, corners.reshape(-1, 3)]))
        n = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        twice = np.linalg.norm(n, axis=1)
        self.faced = n / np.maximum(twice, 1e-30)[:, None]
        sides = np.linalg.norm(corners - np.roll(corners, 1, axis=1), axis=2).max(axis=1)
        self.sound = twice > SOUND * np.maximum(sides, 1e-30)
        # no place on a triangle is farther than this from one of the cloud that is on it
        self.spread = float((sides / np.clip(np.ceil(sides / STEP), 2, CLOUD)).max()) if len(sides) else 0.0

    def off(self, places, ways=None, turn=TURN):
        """How far each place is from the surface: from the nearest of the triangles found near it, so never less
        than it truly is. Given the way that a new surface faces at each place, also whether the surface faced
        within `turn` of that there: the triangle nearest the place, or one of them where several meet."""
        if not len(places):
            return (np.zeros(0), np.zeros(0, bool)) if ways is not None else np.zeros(0)
        owners = self.of[self.tree.query(places, min(NEIGHBOURS, len(self.of)))[1]].reshape(len(places), -1)
        t = self.corners[owners]
        far = apart(places[:, None], t[:, :, 0], t[:, :, 1], t[:, :, 2])
        least = far.min(axis=1)
        if ways is None:
            return least
        alike = ((ways[:, None] * self.faced[owners]).sum(axis=2) >= math.cos(turn)) | ~self.sound[owners]
        return least, ((far <= least[:, None] + GRID) & alike).any(axis=1)

    def exactly(self, places, beyond):
        """How far each place is from the surface, truly so for each that off() puts farther than `beyond`."""
        far = self.off(places)
        for i in np.nonzero(far > beyond)[0]:
            owners = np.unique(self.of[self.tree.query_ball_point(places[i], far[i] + self.spread)])
            far[i] = distances(places[i:i + 1], self.corners[owners]).min()
        return far


def weights(p, t):
    """A point's weights of a triangle's three corners, at the place in the triangle that is nearest it or nearly."""
    e1, e2, r = t[1] - t[0], t[2] - t[0], p - t[0]
    d11, d12, d22 = e1 @ e1, e1 @ e2, e2 @ e2
    den = max(d11 * d22 - d12 * d12, 1e-30)
    b, c = (d22 * (r @ e1) - d12 * (r @ e2)) / den, (d11 * (r @ e2) - d12 * (r @ e1)) / den
    w = np.clip([1 - b - c, b, c], 0, 1)
    return w / w.sum()


def flatten(mesh, flat=FLAT, paint=PAINT, shade=SHADE, grey=GREY, rounds=8, turn=TURN, keep=None):
    """Takes out each corner that its surface does not need: one whose triangles can be drawn from a neighbour and
    leave every point that the surface went through within `flat` of it, with the paint, the shading and the baked
    occlusion where they were, each measured at the point itself as well. A corner on an edge of the
    surface, or on a line where its paint, its shading or its material parts, goes only along that line, and only if
    the line stays within `flat` too; one where three such lines meet stays.

    The surface is held to where it was read, both ways: each point that it went through stays within `flat` of the
    triangles that are drawn now, and those triangles lie within `flat` of the ones that were read, all over, and
    not at their corners alone. A triangle a metre long, drawn across a hull that is round, has every corner on the
    hull and its middle well inside it. Nor does a triangle face more than `turn` away from the surface that was
    read at any place on it: within `flat` alone a wire of 3 mm, round in eighteen sides, keeps six, and is an eighth
    narrower from where the pilot sits. With `turn` it keeps nine, and its width to a thirtieth.

    The points that `keep` marks stay: those that meet another part of the aircraft, by meets(). Two parts that
    were cut from one surface share the corners along the cut, and each is flattened alone: where one lost a corner
    that the other kept, the two edges lay up to `flat` apart there, and the sky showed between them in dots, as it
    did from the Sopwith Pup's seat between its upper wing and the centre section.
    Returns how many corners went."""
    V = mesh.v
    F = mesh.f
    count = len(F)
    read = Surface(V[F[:, :, 0]])                 # the surface as it was read, which every new triangle is held to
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
        if not ring or (keep is not None and keep[v]):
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
            # and the occlusion baked at the point, its paint and its shading are what the triangles drawn over it
            # give there. The fit above is over three dimensions: where the surface bends by a degree or two beside
            # the point, it takes the bend for the cause of a step there, and the step was drawn out over the next
            # triangle (in the occlusion, the Sopwith Snipe's centre section beside the trim of its cut-out: a shadow
            # 3 cm wide where a line was; in the shading, the Sopwith Camel's tailplane, flat beneath to 3 mm from
            # its hinge and round from there: the corner where the round begins went, and a triangle a metre long
            # was lit 8 degrees off at that end)
            for i in np.nonzero(far[0] <= flat)[0]:
                if size_now[i] <= 1e-13:
                    continue
                kind = list(fw[stay[i]])
                own = kind[where[i]]
                kind[where[i]] = to[own]
                share = weights(V[v], new[i])
                faces = share @ shades[kind]
                if abs(share @ greys[kind, 0] - greys[own, 0]) > grey or \
                        np.abs(share @ uvs[kind] - uvs[own]).max() > paint or \
                        np.abs(faces / max(np.linalg.norm(faces), 1e-30) - shades[own]).sum() > shade:
                    ok = False
                    break
            if not ok:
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
            # and the triangles that are drawn now lie within reach of the surface as it was read, all over, and face
            # as it did there
            drawn = size_now > 1e-13
            samples, on = sampled(new[drawn])
            least, alike = read.off(samples, (now[drawn] / size_now[drawn][:, None])[on], turn)
            if len(least) and (least.max() > flat or not alike.all()):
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


# The skin of an aircraft that acweld.py does not weld, or more of it than acweld.py welds: the materials of sheets
# whose edges meet without sharing their corners. Where each sheet has an inner face too, as the Siemens-Schuckert's
# bays of fabric have, the inner faces hide the hairlines between the sheets, and go: then the sheets must be joined,
# or the sky shows along every rib. A gap between two closed bodies is not the skin's: its cowl stands 1 to 2.5 mm
# from its hull, no edge of either is open, and named as skin they lost what shows through that gap.
SKIN = {
    'nieuport-17': ('ali',),
    'pfalz-d3': ('wings',),
    'rumpler-c4': ('wings',),
    'siemens-schuckert-d4': ('wings',),
}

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


MIRROR = 0.0005    # how near a triangle's mirror image lies to the surface that is it, in metres


def mirrored(mesh, shows):
    """Which of the triangles that are not seen are the mirror image, left for right, of a surface that is. An
    aircraft is the same to left and to right, and the directions that it is looked at from are not: the sheet under
    a lapped panel is seen through the slot under the panel's edge, from one direction in a thousand, and it went
    from the left of the Dolphin's fuselage and stayed on the right, and the sky showed where it had been. What is
    seen on one side is seen on the other. The two sides are not cut into the same triangles, so it is the middle
    of the triangle whose image must lie in a seen triangle that faces as the image does: the other face of a sheet
    does not. A part that is all to one side, as a wing is, has no image in itself."""
    from scipy.spatial import cKDTree
    out = np.zeros(len(shows), bool)
    normal, size = mesh.normals()
    lit, dark = np.flatnonzero(shows & (size > 1e-12)), np.flatnonzero(~shows & (size > 1e-12))
    if not len(lit) or not len(dark):
        return out
    flip = np.array((1, 1, -1))
    p = mesh.v[mesh.f[:, :, 0]]
    middle = p.mean(axis=1)
    reach = 1.5 * np.linalg.norm(p - p[:, [1, 2, 0]], axis=2).max(axis=1)
    tree = cKDTree(middle[lit])
    image = middle[dark] * flip
    for k, at, near in zip(dark, image, tree.query_ball_point(image, reach[dark])):
        j = lit[near]
        j = j[normal[j] @ (normal[k] * flip) > 0.9]
        if not len(j):
            continue
        a, u, v, w = p[j, 0], p[j, 1] - p[j, 0], p[j, 2] - p[j, 0], at - p[j, 0]
        uu, uv, vv, wu, wv = (u * u).sum(1), (u * v).sum(1), (v * v).sum(1), (w * u).sum(1), (w * v).sum(1)
        den = uu * vv - uv * uv
        s, t = (vv * wu - uv * wv) / den, (uu * wv - uv * wu) / den
        off = np.abs((w * normal[j]).sum(1))
        out[k] = bool(((s >= -0.01) & (t >= -0.01) & (s + t <= 1.01) & (off < MIRROR)).any())
    return out


def thin(directory, only=(), report=False, lay=False, join=False):
    """Thins the OBJs of an aircraft's directory, or those named: each alone, of the triangles that it hides itself.
    `join` looks at each among the others instead, joins and seats the skin's sheets and flattens what is left; `lay`
    lays a lip under each hinge line besides."""
    join = join or lay
    import fnmatch, time, types
    name = os.path.basename(directory)
    skin = tuple(WELDS.get(name, {}).get('materials', ())) + SKIN.get(name, ())
    patterns, eye = config(directory)
    hang = hinges(directory)
    # where the pilot's eye and the bomb sight are looked from: the places in open air about where each rests
    sight = bomb_sight(directory)
    sight = eye_places(None, sight, SIGHT) if sight is not None else None
    if eye is not None:
        eye = eye_places(standing(directory), eye, LEAN)
        print("the pilot's eye is looked from where it rests, %d of the 26 corners of its box and %d places in it, "
              "all in open air" % (len(eye[0]) - 1, len(eye[1])), flush=True)
    total = [0, 0]
    import acweapon
    guns = gunners(directory)
    on = stands_on(directory)
    placed = set(on) | set(on.values())          # the parts that stand in the aircraft's own axes
    read = {}

    def others(model):
        """The other parts that the model stands among, as their triangles' corners, for meets(): each as it is
        now. A part that spins, or a gunner's, has axes of its own, and meets nothing."""
        if model not in placed:
            return None
        found = []
        for m in sorted(placed - {model}):
            if m not in read and os.path.exists(os.path.join(directory, m)):
                part = Mesh(os.path.join(directory, m))
                read[m] = part.v[part.f[:, :, 0]]
            if m in read:
                found.append(read[m])
        return np.concatenate(found) if found else None

    def shown(model, alone=False):
        """The model with what can't be seen gone: alone, or with its company. None if it is thinned already."""
        mesh = Mesh(os.path.join(directory, model))
        if THINNED in mesh.head and not report:
            return None
        names = {mesh.material(g).split('/')[-1] for g in range(len(mesh.groups))}
        own = {n for n in names if any(fnmatch.fnmatch(n.lower(), q.lower()) for q in patterns)}
        casts, both = materials(mesh)
        clear = {mesh.material(g).split('/')[-1] for g in np.unique(mesh.group[both & ~casts])}
        was = len(mesh.f)
        gone, again = repeats(mesh, clear)
        parted = joined = seated = 0
        beside = rods = None
        if join:
            beside = others(model)
            rods = wires(mesh, skin)             # by the model as it is read: a wire is whole then, and capped
            parted, joined = zip_edges(mesh, NEAR, skin, clear, beside, rods)
            seated = seat(mesh, SEAT, skin, clear, beside, rods)
        alone = alone or not join                # no pose and no company: nor, then, any look from the seat at a part
        where, poses = eye if model == name + '.obj' else None, () if alone else company(directory, model, hang)
        # the pilot's eye looks at the airframe alone, and at each part that is fixed to it behind the part's company:
        # a control surface's company is turned about it, and the eye with it. A part that spins is not looked at
        # from the seat: where it stands to the eye changes as it turns.
        seats, sights, said = [], [], []
        mine = next(((pivot, axis, travel) for surfaces in hang.values() for m, pivot, axis, _, travel in surfaces
                     if m == model), None)

        def stood(places):
            """The places of an eye that is fixed to the airframe, as they stand to this part with its company in
            each pose."""
            if mine:
                pivot, axis, travel = mine
                return [(tuple(turned_about(p, pivot, axis, -degrees) if degrees else p for p in places), pose)
                        for degrees, pose in zip((0.0, travel[0][1], travel[-1][1]), poses) if len(pose)]
            return [(places, pose) for pose in poses if len(pose)]

        if model in on:
            seats = stood(eye) if eye is not None else []
            sights = stood(sight) if sight is not None else []
        elif model == name + '.obj' and sight is not None:
            sights = [(sight, None)]
        if not join and model in on:
            # alone, a part is still looked at from the pilot's eye and from the bomb sight, as it stands at rest,
            # with nothing before it: from outside it is looked at from 600 ways, eight degrees apart, and what
            # shows between two of them shows to the pilot, whose eye is level with it. The undersides of the pipes
            # on the Caproni's engines went, and from the seat the sky showed under them in slivers
            seats = [(eye, None)] if eye is not None else []
            sights = [(sight, None)] if sight is not None else []
        look = {} if join else dict(ALONE)
        if look and model in guns:
            look['cell'] *= acweapon.UNITS
        shows = seen(mesh, own, where, poses, seats=seats, sights=sights, tell=said, **look)
        shows |= mirrored(mesh, shows)
        mesh.keep(shows)
        unseen = int((~shows).sum())
        more = zip_edges(mesh, SEAM, skin, clear, beside, rods) if join else (0, 0)
        if more[0] or more[1]:
            # the sheets are joined now: what showed through the hairlines between them alone is seen no more
            shows = seen(mesh, own, where, poses, seats=seats, sights=sights)
            shows |= mirrored(mesh, shows)
            mesh.keep(shows)
            unseen += int((~shows).sum())
        repeats(mesh, clear)
        return mesh, clear, (was, gone, again, parted + more[0], joined + more[1], unseen, seated, '; '.join(said))

    # the airframe first, then what control surfaces hang from, and the surfaces last: each is seen with what it
    # is fixed to, which is less by then, and has its lips, and hides as it will
    order = sorted((f for f in os.listdir(directory) if f.endswith('.obj') and (not only or f in only)),
                   key=lambda f: (f != name + '.obj', f not in hang, f))
    # but a lip is laid along what shows of a control surface, and not along what is inside it: so each surface is
    # looked at once alone, before the part it hangs from
    rest = {}
    for model in order if lay else ():
        if model in hang and not thinned(os.path.join(directory, model)):
            for m, _, _, _, _ in hang[model]:
                if os.path.exists(os.path.join(directory, m)):
                    got = shown(m, alone=True)
                    rest[m] = got[0] if got else Mesh(os.path.join(directory, m))
    for model in order:
        began = time.time()
        got = shown(model)
        if not got:
            continue
        mesh, clear, (was, gone, again, parted, joined, unseen, seated, said) = got
        left = len(mesh.f)
        lipped = lips(mesh, [(rest[m], pivot, axis) for m, pivot, axis, _, _ in hang.get(model, ()) if m in rest],
                      skin, clear) if lay else 0
        before = types.SimpleNamespace(v=mesh.v, f=mesh.f.copy())
        corners = flatten(mesh, keep=meets(mesh, others(model))) if join else 0
        far = drift(before, mesh)[0][0] if corners else 0.0
        total[0] += was
        total[1] += len(mesh.f)
        print('%s: %d triangles; %d with two corners at one point and %d repeats gone; %d edges parted and %d corners '
              'joined; %d corners seated; %d unseen gone, %d left%s; %d edges given a lip; %d corners merged, the '
              'surface within %.2f mm: %d triangles (%.0f s)' % (model, was, gone, again, parted, joined, seated,
                                                                 unseen, left, said and ' (%s)' % said, lipped,
                                                                 corners, far * 1e3, len(mesh.f),
                                                                 time.time() - began), flush=True)
        assert far <= FLAT + GRID, 'the surface came %.2f mm from where it was read' % (far * 1e3)
        if not report:
            mesh.write()
            read.pop(model, None)
    if total[0]:
        print('%s: %d triangles of %d' % (name, total[1], total[0]), flush=True)


def drift(old, new, flat=FLAT):
    """How far the surface of `new` lies from that of `old`, the model before it was thinned, over the triangles that
    are drawn anew between corners that were there: which is what flatten() does, and what it is held to. A corner
    that was seated or joined has moved, by up to SEAT or SEAM, and a lip is new: their triangles are measured
    apart. Returns, for each of the two kinds, the farthest of the places sampled over them, where that is, how many
    are beyond `flat`, and how many places there are."""
    was, now = np.round(old.v[old.f[:, :, 0]], 5), np.round(new.v[new.f[:, :, 0]], 5)
    points = {tuple(p) for p in was.reshape(-1, 3).tolist()}
    held = {tuple(sorted(map(tuple, t))) for t in was.tolist()}
    fresh = np.array([tuple(sorted(map(tuple, t))) not in held for t in now.tolist()], bool)
    there = np.array([all(tuple(p) in points for p in t) for t in now.tolist()], bool)
    surface = Surface(was) if fresh.any() else None
    out = []
    for which in (fresh & there, fresh & ~there):
        if not which.any():
            out.append((0.0, np.zeros(3), 0, 0))
            continue
        places = np.concatenate([sampled(now[which])[0], now[which].reshape(-1, 3)])
        off = surface.exactly(places, flat / 2)
        worst = int(off.argmax())
        out.append((float(off[worst]), places[worst], int((off > flat).sum()), len(off)))
    return out


def drifts(directory, only, revision):
    """Says how far each thinned OBJ of the directory, or of those named, lies from itself at a git revision."""
    import subprocess, tempfile
    top = subprocess.run(['git', '-C', directory, 'rev-parse', '--show-toplevel'], capture_output=True, text=True,
                         check=True).stdout.strip()
    for model in sorted(f for f in os.listdir(directory) if f.endswith('.obj') and (not only or f in only)):
        path = os.path.join(directory, model)
        if not thinned(path):
            continue
        before = subprocess.run(['git', '-C', top, 'show', '%s:%s' % (revision, os.path.relpath(path, top))],
                                capture_output=True, text=True)
        if before.returncode:
            print('%s: not at %s' % (model, revision), flush=True)
            continue
        with tempfile.NamedTemporaryFile('w', suffix='.obj') as held:
            held.write(before.stdout)
            held.flush()
            old = Mesh(held.name)
        if THINNED in old.head:
            print('%s: thinned at %s already' % (model, revision), flush=True)
            continue
        (far, where, beyond, places), (moved, _, _, others) = drift(old, Mesh(path))
        print('%s: the triangles drawn anew between its corners lie up to %.2f mm from where its surface was at %s, '
              'at %.3f %.3f %.3f: %d of %d places are beyond %.1f mm; those with a corner that was moved or is new, '
              'up to %.2f mm (%d places)' % (model, far * 1e3, revision, *where, beyond, places, FLAT * 1e3,
                                             moved * 1e3, others), flush=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        sys.exit(__doc__)
    revision = next((a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--drift=')), None)
    if revision:
        drifts(os.path.join(MODELS, 'aircraft', args[0]), args[1:], revision)
    else:
        thin(os.path.join(MODELS, 'aircraft', args[0]), args[1:], '--report' in sys.argv, '--lips' in sys.argv,
             '--join' in sys.argv)


if __name__ == '__main__':
    main()
