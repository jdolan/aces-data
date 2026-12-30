#!/usr/bin/env python3
"""
Ties down what an aircraft's source left hanging in the air (Jay, 29 December, of mgg8's Sopwith Dolphin and Pup,
whose undercarriages stood clear of their fuselages, and whose wires came out under the lower wing or stopped short
of the fuselage; all eight of mgg8's models have such ends): a leg that ends in the air is carried into the body
nearest it, with the block it ends in and the wires made fast there; a wire that comes out of a body and ends in the
air past it is cut back into the body; one that stops in the air short of a body is carried on into it; one that
stops beside a horn, a lug or a plate is made fast to it; and one that ends in the air beside a body is led to it.

    acmend.py AIRCRAFT [--report] [--all]

A rod is a wire, a strut or a leg: a closed tube of long narrow triangles, straight, as its source drew it, whichever
part files its triangles lie in. A body is a rod that is no wire, or whatever else has BIG of surface. What a
rod's end is joined to at its corners, and the small things that lie against that, is its fitting: a block, a plate
or a cap is no body. Each end's verdict is 'joined' (to a body, at its corners), 'on' (it or its fitting lies on a
body, or a wire's end on a fitting that is none of its own), 'in' (in one), 'pokes', 'short', 'beside' (a fitting,
LATCH away at most) or 'air'. Only the rods of the materials in the aircraft's row of MENDS are mended, and of the
wires only those WIRE long or more and no thicker than the row's `thick`: an engine's pushrods and a gun's barrel
are left as they are. A wire that comes out of a skin with a fitting that carries it on is a control cable on its
way to a horn, and is left. The guns that swing on posts, and the posts, are left out: nothing is made fast to them.
--report mends nothing, and lists the ends that hang loose (of an aircraft with no row yet, those of every wire
WIRE long and of every thicker rod: read it to write the row); --all lists every end.

Run it after acweld.py and the aircraft's own mends, and before acocclusion.py and acthin.py, with Python's -I;
needs numpy and scipy. An OBJ mended once is marked, and isn't mended again. Look at each mended end in a picture
before a row is kept: a verdict is a measurement, and what the end was meant for is not in the model. OBJ axes:
nose x, up y, left z.
"""
import glob, os, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
import acthin
from rewood import MODELS

# Each aircraft's rods to mend, by the last part of their materials' names: its legs, and its wires; `thick`, the
# thickest wire, where a gun's barrel or a tube is of the wires' material; `far`, how far a short wire is carried.
MENDS = {
    'sopwith-dolphin': dict(legs=('tubes',), wires=('tubes',)),
    'sopwith-pup': dict(legs=('enamel',), wires=('casting',)),
    'aeg-g4': dict(legs=('fittings',), wires=('fittings',), thick=0.008),
    'rumpler-c4': dict(legs=(), wires=('wire', 'crankcase'), thick=0.008),
    'sopwith-snipe': dict(legs=(), wires=('gunsteel',), thick=0.008),
    'sopwith-strutter': dict(legs=('paint',), wires=('casting',), thick=0.008),
    'staaken-r6': dict(legs=(), wires=('fittings',), thick=0.012, far=0.30),
    'sopwith-triplane': dict(legs=('enamel',), wires=('gunsteel', 'cowl'), thick=0.008),
}

MENDED = '# acmend.py: mended'
NARROW = 0.035      # a rod's triangles are no wider than this, in metres
EDGE = 0.06         # and at least this long
THICK = 0.07        # a rod is no thicker than this about its axis
THIN = 0.012        # a wire is no thicker than this: no rod is meant to end on a wire
LONG = 0.10         # a rod is at least this long
SLENDER = 5         # and this many times longer than thick
WIRE = 0.40         # a wire shorter than this is some small part's, and is left alone
REACH = 0.40        # how far past its end a rod looks for the body it should reach
BACK = 0.20         # how far back from its end the body it came out of may lie
FITTING = 0.20      # how far past a rod's end its fitting may carry on
BIG = 0.05          # a thing with more surface than this, in square metres, is a body
ON = 0.004          # an end this near a surface lies on it
STEP = 0.006        # the spacing of the points that stand for a surface
SINK = 0.03         # how deep a leg's fitting is sunk in the body it is carried to
DEEP = 0.02         # how deep in a body a wire's end is left
SNAP = 0.15         # how far a wire's end is led sideways to a body
LATCH = 0.06        # how far from a fitting a wire's end may stop and still be meant for it
FAST = 0.002        # how deep in its fitting a wire's end is made fast
# the ways to look from a point to tell whether it is in a body, each looked along both ways: none along an axis,
# where a mirrored model's edges lie
WAYS = np.array([(1, 0.137, 0.071), (0.093, 1, 0.151), (0.117, 0.083, 1), (1, 1.07, 0.13), (1, -0.11, 1.09),
                 (0.09, 1, -1.13), (1, -0.93, 1.21), (-1, 1.17, 0.87), (1, 0.89, -1.19)])
WAYS = WAYS / np.linalg.norm(WAYS, axis=1)[:, None]


def joined(count, a, b):
    """The sets that the pairs (a, b) join `count` things into: each thing's set, numbered from 0."""
    _, label = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(count, count)), directed=False)
    return label


def shape(points):
    """A set of points' middle, its longest axis, its reach along that axis (low, high) and its greatest distance
    from it."""
    c = points.mean(0)
    _, _, vt = np.linalg.svd(points - c, full_matrices=False)
    d = vt[0]
    along = (points - c) @ d
    across = np.linalg.norm(points - c - along[:, None] * d, axis=1)
    return c, d, along.min(), along.max(), across.max()


def crossings(o, d, tri):
    """Where the line o + t d crosses the triangles: t and the triangle, for each it crosses (Moller and
    Trumbore)."""
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    h = np.cross(d, e2)
    a = np.einsum('ij,ij->i', e1, h)
    ok = np.abs(a) > 1e-12
    f = np.where(ok, 1.0 / np.where(ok, a, 1), 0)
    s = o - tri[:, 0]
    u = f * np.einsum('ij,ij->i', s, h)
    q = np.cross(s, e1)
    v = f * (q @ d)
    t = f * np.einsum('ij,ij->i', e2, q)
    hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9)
    return t[hit], np.nonzero(hit)[0]


def sampled(tri, step=STEP):
    """Points that stand for the triangles: their corners, and more over the large ones. Returns the points and
    each one's triangle."""
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    area = np.linalg.norm(np.cross(e1, e2), axis=1) / 2
    count = np.minimum(np.ceil(area / (step * step)).astype(int), 4000)
    rng = np.random.default_rng(1917)
    which = np.repeat(np.arange(len(tri)), count)
    u, v = rng.random(len(which)), rng.random(len(which))
    over = u + v > 1
    u[over], v[over] = 1 - u[over], 1 - v[over]
    inner = tri[which, 0] + u[:, None] * e1[which] + v[:, None] * e2[which]
    return np.concatenate([tri.reshape(-1, 3), inner]), np.concatenate([np.repeat(np.arange(len(tri)), 3), which])


def read(directory):
    """The aircraft's part files at rest, as meshes, but the airscrew's, which are written about their own hub, and
    the guns that swing on posts and the posts: nothing is made fast to those."""
    return [acthin.Mesh(path) for path in sorted(glob.glob(os.path.join(directory, '*.obj')))
            if not os.path.basename(path).startswith('propeller')
            and not os.path.basename(path)[:-4].endswith(('gun', 'post'))]


def marked(mesh, mark=MENDED):
    return mark in mesh.head


def write(mesh, mark=MENDED):
    """Writes the mesh as acthin.py does, but marked as mended and not as thinned."""
    if mark not in mesh.head:
        mesh.head.append(mark)
    mesh.write()
    lines = open(mesh.path).read().split('\n')
    lines.remove(acthin.THINNED)
    with open(mesh.path, 'w') as file:
        file.write('\n'.join(lines))


def shift(mesh, old, mark=MENDED):
    """Writes the mesh's points that have moved from `old`, each where its line stands in the file, and the mark
    after the comments at the file's top. Every other line stays as it is and where it is: some aircraft's scripts
    go by where things stand in the file (the Staaken's cabin is what follows cabin.py's mark)."""
    lines = open(mesh.path).read().split('\n')
    rows = [k for k, line in enumerate(lines) if line.startswith('v ')]
    v = np.array([lines[k].split()[1:4] for k in rows], float).reshape(-1, 3)
    points, point = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    if len(points) != len(old):
        sys.exit('%s: its points are not those that were read' % mesh.path)
    by = (mesh.v - old)[point.reshape(-1)]
    for k, at, d in zip(rows, v, by):
        if np.abs(d).max() > 1e-6:
            lines[k] = ' '.join(['v'] + ['%.5f' % x for x in at + d] + lines[k].split()[4:])
    if mark not in lines:
        lines.insert(next(k for k, line in enumerate(lines) if not line.startswith('#')), mark)
    with open(mesh.path, 'w') as file:
        file.write('\n'.join(lines))


class Rod:
    """A rod: its triangles (the tube's wall), its points, its middle c, its axis d, its reach along it (lo, hi),
    its thickness r about it, and the points of the ring at each end (by the sign of the end, +1 and -1)."""


class Aircraft:
    """The meshes as one: the points (points at one place are one point, whichever files they are in, so that a
    wire that the break of the tail cut lengthwise is one tube again), the triangles as points, and each
    triangle's file and material."""

    def __init__(self, meshes):
        self.meshes = [m for m in meshes if len(m.f)]
        V = np.concatenate([m.v for m in self.meshes])
        self.V, one = np.unique(np.round(V, 5), axis=0, return_inverse=True)
        one = one.reshape(-1)
        at, self.own, F, part, material = 0, [], [], [], []
        for i, m in enumerate(self.meshes):
            self.own.append(one[at:at + len(m.v)])
            at += len(m.v)
            F.append(self.own[-1][m.points()])
            part.append(np.full(len(m.f), i))
            material.append(np.array([m.material(g).split('/')[-1] for g in m.group]))
        self.F, self.part, self.material = np.concatenate(F), np.concatenate(part), np.concatenate(material)
        self.P = self.V[self.F]
        n = len(self.F)
        e1, e2 = self.P[:, 1] - self.P[:, 0], self.P[:, 2] - self.P[:, 0]
        self.area = np.linalg.norm(np.cross(e1, e2), axis=1) / 2
        self.rods = self.find_rods()
        self.wall = np.full(n, -1)                      # each triangle: the rod whose wall it is of, or -1
        for i, rod in enumerate(self.rods):
            self.wall[rod.tri] = i
        # what is left when the rods' walls are taken away: the bodies, the fittings and the rods' caps
        rest = np.nonzero(self.wall < 0)[0]
        self.rest = np.full(n, -1)
        self.rest[rest] = self.sets(rest)
        self.rest_area = np.bincount(self.rest[rest], self.area[rest], self.rest.max() + 1)
        self.thin = np.array([rod.r <= THIN for rod in self.rods] + [False])
        self.small = (self.wall < 0) & (self.rest_area[np.maximum(self.rest, 0)] < BIG)
        self.body = ((self.wall < 0) & ~self.small) | ((self.wall >= 0) & ~self.thin[self.wall])
        # the wires' own caps: small things joined to a wire's end, which no other wire is made fast to
        ends = [rod.ring[sign] for rod in self.rods if rod.r <= THIN and rod.hi - rod.lo >= WIRE for sign in (1, -1)]
        capped = np.isin(self.F, np.concatenate(ends)).any(axis=1) & self.small if ends else np.zeros(len(self.F), bool)
        self.cap = np.isin(self.rest, np.unique(self.rest[capped])) & self.small
        self.tree = None

    def sets(self, tri):
        """Each of the triangles' set, numbered from 0: triangles that share a point are of one set."""
        f = self.F[tri]
        label = joined(len(self.V), np.concatenate([f[:, 0], f[:, 1]]), np.concatenate([f[:, 1], f[:, 2]]))
        return np.unique(label[f[:, 0]], return_inverse=True)[1]

    def find_rods(self):
        edge = np.linalg.norm(self.P - self.P[:, [1, 2, 0]], axis=2)
        longest = edge.max(axis=1)
        narrow = np.nonzero((longest >= EDGE) & (2 * self.area / np.maximum(longest, 1e-12) <= NARROW))[0]
        f = self.F[narrow]
        # the narrow triangles that share an edge are of one tube
        a = np.minimum(f, f[:, [1, 2, 0]]).reshape(-1)
        b = np.maximum(f, f[:, [1, 2, 0]]).reshape(-1)
        key = a * len(self.V) + b
        owner = np.repeat(np.arange(len(narrow)), 3)
        order = np.argsort(key, kind='stable')
        same = key[order][1:] == key[order][:-1]
        tube = joined(len(narrow), owner[order][:-1][same], owner[order][1:][same])
        uses = np.unique(key, return_counts=True)
        once = set(uses[0][uses[1] == 1].tolist())
        rods = []
        for t in range(tube.max() + 1 if len(narrow) else 0):
            mine = np.nonzero(tube == t)[0]
            if len(mine) < 6:
                continue
            points = np.unique(f[mine])
            c, d, lo, hi, r = shape(self.V[points])
            if r > THICK or hi - lo < max(LONG, SLENDER * r):
                continue
            # a tube is closed about its axis: the edges that only one of its triangles has lie at its two ends
            keys = key.reshape(-1, 3)[mine].reshape(-1)
            open_edges = np.array([k in once for k in keys.tolist()])
            pa, pb = a.reshape(-1, 3)[mine].reshape(-1)[open_edges], b.reshape(-1, 3)[mine].reshape(-1)[open_edges]
            if not len(pa):
                continue
            ring = np.unique(np.concatenate([pa, pb]))
            along = (self.V[ring] - c) @ d
            slack = max(0.08 * (hi - lo), 4 * r)
            high, low = along >= hi - slack, along <= lo + slack
            if (high | low).mean() < 0.97 or high.sum() < 3 or low.sum() < 3:
                continue
            rod = Rod()
            rod.tri, rod.points, rod.c, rod.d, rod.lo, rod.hi, rod.r = narrow[mine], points, c, d, lo, hi, r
            rod.ring = {1: ring[high], -1: ring[low]}
            rods.append(rod)
        return rods

    def name(self, t):
        return '%s %s' % (os.path.basename(self.meshes[self.part[t]].path), self.material[t])

    def touches(self, points, mine):
        """How near the points come to any triangle that is not among `mine` (a mask), by the points that stand
        for the surfaces: the distance, that triangle, which of the points it is and where the surface is."""
        if self.tree is None:
            self.samples, self.sample_of = sampled(self.P)
            self.tree = cKDTree(self.samples)
        best, who, which, where, k = np.inf, -1, -1, None, 16
        todo = np.arange(len(points))
        while len(todo) and k <= 4096:
            d, j = self.tree.query(points[todo], k=k, distance_upper_bound=min(best, 0.5))
            j = np.minimum(j, len(self.sample_of) - 1)
            tri = self.sample_of[j]
            other = np.isfinite(d) & ~mine[tri]
            has = other.any(axis=1)
            first = np.argmax(other, axis=1)
            dd = np.where(has, d[np.arange(len(todo)), first], np.inf)
            if has.any():
                i = np.argmin(dd)
                if dd[i] < best:
                    best, who, which = float(dd[i]), int(tri[i, first[i]]), int(todo[i])
                    where = self.samples[j[i, first[i]]]
            todo = todo[~has & np.isfinite(d[:, -1]) & (d[:, -1] < best)]
            k *= 4
        return best, who, which, where

    def end(self, i, sign):
        """The end of rod i on the side `sign` of its middle, as a dict: its point, the way out of the rod, its
        ring, its fitting (a mask of triangles), how far the fitting carries on past the end, the verdict, and with
        it `by` (how far it pokes out, or stops short), `through` (how thick the body is there) or `near` and
        `where` (the nearest body, for an end in the air)."""
        rod = self.rods[i]
        ring = rod.ring[sign]
        end = rod.hi if sign > 0 else rod.lo
        point = rod.c + end * rod.d
        out = dict(rod=i, sign=sign, point=point, way=sign * rod.d, ring=ring, carry=0.0, fitting=None)
        body = self.body & (self.wall != i)
        # what the ring's points are joined to, the rod's own wall apart
        uses = np.isin(self.F, ring).any(axis=1) & (self.wall != i)
        if (uses & body).any():
            return dict(out, verdict='joined', on=int(np.nonzero(uses & body)[0][0]))
        # its fitting: the small things joined to its end, and those that lie against them, a hand's width about
        near = self.small & (np.linalg.norm(self.P - point, axis=2).min(axis=1) <= FITTING)
        sets = np.unique(self.rest[near])
        fitting = np.isin(self.rest, np.unique(self.rest[uses & self.small])) & self.small
        # and whatever small thing its end stands in or on, or that stands in or on those: by their boxes, since
        # a plate set through a block shares no corner with it
        boxes = {k: (self.P[(self.rest == k) & near].reshape(-1, 3).min(0) - ON,
                     self.P[(self.rest == k) & near].reshape(-1, 3).max(0) + ON) for k in sets}
        held = [(self.V[ring].min(0), self.V[ring].max(0))]
        held += [boxes[k] for k in np.unique(self.rest[fitting]) if k in boxes]
        grown = True
        while grown:
            grown = False
            for k in sets:
                mine = (self.rest == k) & near
                if (fitting & mine).any():
                    continue
                low, high = boxes[k]
                if any((low <= h).all() and (high >= l).all() for l, h in held):
                    fitting |= mine
                    held.append(boxes[k])
                    grown = True
        carry = 0.0
        if fitting.any():
            t, _ = crossings(rod.c, rod.d, self.P[fitting])
            s = (t - end) * sign
            s = s[(s >= 0) & (s <= FITTING)]
            carry = float(s.max()) if len(s) else 0.0
        out.update(fitting=fitting, carry=carry)
        index = np.nonzero(body)[0]
        t, which = crossings(rod.c, rod.d, self.P[body])
        s = (t - end) * sign
        within = (s >= -ON) & (s <= carry + ON)
        if within.any():
            return dict(out, verdict='on', on=int(index[which[within][0]]))
        # or the fitting, or the end, rests against a body sideways
        probe = np.concatenate([self.V[ring], self.P[fitting].reshape(-1, 3)]) if fitting.any() else self.V[ring]
        gap, who, which_probe, where = self.touches(probe, ~body)
        out.update(near=gap, where=where, at=probe[which_probe] if which_probe >= 0 else None)
        if gap <= ON:
            return dict(out, verdict='on', on=who)
        if self.inside(point, body):
            return dict(out, verdict='in', on=who)
        ahead = np.sort(s[s > carry + ON])
        behind = np.sort(-s[s < -ON])
        # it pokes out of a body if it is in one a little way back, behind the last skin it came through
        if len(behind) and behind[0] <= BACK:
            deep = float(behind[1] - behind[0]) if len(behind) > 1 else 0.0
            if self.inside(point - out['way'] * (behind[0] + min(deep / 2, 0.005)), body):
                return dict(out, verdict='pokes', by=float(behind[0]) + carry, through=deep,
                            on=int(index[which[-s == behind[0]][0]]))
        if len(ahead) and ahead[0] - carry <= REACH:
            deep = float(ahead[1] - ahead[0]) if len(ahead) > 1 else 0.0
            return dict(out, verdict='short', by=float(ahead[0]) - carry, through=deep,
                        on=int(index[which[s == ahead[0]][0]]))
        # or it stops beside a fitting that is none of its own: a horn, a lug, a plate
        joined = np.isin(self.rest, np.unique(self.rest[uses & self.small])) & self.small
        wire = np.array([r.r <= THIN and r.hi - r.lo >= WIRE for r in self.rods] + [False])
        other = ~body & ~joined & ~self.cap & (self.wall != i) & ~wire[self.wall]
        if rod.r <= THIN and other.any():
            beside, what, _, spot = self.touches(self.V[ring], ~other)
            if beside <= ON:
                return dict(out, verdict='on', on=what)
            if beside <= LATCH and beside <= gap + ON:
                return dict(out, verdict='beside', on=what, near=beside, where=spot, at=point)
        return dict(out, verdict='air', on=who)

    def inside(self, point, body):
        """Whether the point is in a body: by how many of the bodies' skins lie each way of it, an odd count
        meaning in, as most of WAYS have it. An open cowling, or a wing open at its root, misleads a few of them,
        and not most."""
        tri = self.P[body]
        votes = 0
        for d in WAYS:
            t, _ = crossings(point, d, tri)
            votes += int((t > 1e-7).sum() % 2) + int((t < -1e-7).sum() % 2)
        return votes > len(WAYS)

    def ends(self, which=None):
        return [self.end(i, sign) for i in (range(len(self.rods)) if which is None else which) for sign in (1, -1)]

    def says(self, e):
        rod = self.rods[e['rod']]
        v = e['verdict']
        if v == 'pokes':
            extra = '%.0f mm out of %s, %.0f mm through there' % (e['by'] * 1000, self.name(e['on']), e['through'] * 1000)
        elif v == 'short':
            extra = '%.0f mm short of %s' % (e['by'] * 1000, self.name(e['on']))
        elif v == 'beside':
            extra = '%s, %.0f mm' % (self.name(e['on']), e['near'] * 1000)
        elif v == 'air':
            extra = ('nearest %s, %.0f mm' % (self.name(e['on']), e['near'] * 1000)) if e['on'] >= 0 else 'no body within half a metre'
        else:
            extra = self.name(e['on'])
        return '%s %3d%s (%s, %.2f m long, %.0f mm thick%s) ends at (%.3f, %.3f, %.3f): %s %s' % (
            'wire' if rod.r <= THIN else 'rod ', e['rod'], '+' if e['sign'] > 0 else '-', self.name(rod.tri[0]),
            rod.hi - rod.lo, rod.r * 2000, (', fitting carries %.0f mm' % (e['carry'] * 1000)) if e['carry'] else '',
            *e['point'], v, extra)

    def move(self, by):
        """Moves the points by `by` (one row a point), in every mesh that holds them."""
        for mesh, own in zip(self.meshes, self.own):
            mesh.v = mesh.v + by[own]


def legs(a, materials, tell):
    """Carries each leg that ends in the air into the body nearest its fitting, SINK deep: the fitting, the leg's
    end and the end of every rod that lies in the fitting go together, so that the wires made fast there stay so.
    Returns each point's move."""
    by = np.zeros_like(a.V)
    moved = np.zeros(len(a.V), bool)
    rings = [(rod.ring[sign], j) for j, rod in enumerate(a.rods) for sign in (1, -1)]
    for i, rod in enumerate(a.rods):
        if rod.r <= THIN or a.material[rod.tri[0]] not in materials:
            continue
        for e in a.ends([i]):
            if e['verdict'] not in ('short', 'air') or e.get('where') is None or e['near'] > SNAP:
                continue
            way = e['where'] - e['at']
            step = way / np.linalg.norm(way) * (e['near'] + SINK)
            points = np.unique(np.concatenate([e['ring'], a.F[e['fitting']].reshape(-1)]))
            low, high = a.V[points].min(0) - 3 * ON, a.V[points].max(0) + 3 * ON
            for ring, j in rings:
                if j != i and ((a.V[ring] >= low) & (a.V[ring] <= high)).all():
                    points = np.union1d(points, ring)
            points = points[~moved[points]]
            by[points], moved[points] = step, True
            tell('  ' + a.says(e) + ': carried %.0f mm, by (%.0f, %.0f, %.0f) mm, with %d points' % (
                np.linalg.norm(step) * 1000, *(step * 1000), len(points)))
    return by


def wires(a, materials, tell, thick=2 * THIN, far=SNAP):
    """Cuts back each wire that pokes out of a body, carries on each that stops short of one, makes fast each
    that stops beside a fitting, and leads to a body each that ends in the air beside one. Returns each point's
    move. A rod thicker than `thick` is no wire: a gun's barrel is of the wires' steel. A wire that stops more than
    `far` short is left: it is meant for something that is not there."""
    by = np.zeros_like(a.V)
    for i, rod in enumerate(a.rods):
        if rod.r > THIN or 2 * rod.r > thick or rod.hi - rod.lo < WIRE or a.material[rod.tri[0]] not in materials:
            continue
        for e in a.ends([i]):
            v = e['verdict']
            if v == 'pokes' and e['carry'] > ON:
                # its fitting carries it on from the skin it comes out of, to a horn: a control cable, as it should be
                continue
            elif v == 'pokes':
                step = -e['way'] * (e['by'] - e['carry'] + min(e['through'] / 2, DEEP))
                how = 'cut back'
            elif v == 'short' and e['by'] <= far:
                step = e['way'] * (e['by'] + (min(e['through'] / 2, DEEP) if e['through'] else DEEP))
                how = 'carried on'
            elif v == 'beside':
                way = e['where'] - a.V[e['ring']].mean(0)
                step = way / np.linalg.norm(way) * (e['near'] + FAST)
                how = 'made fast'
            elif v == 'air' and e.get('where') is not None and e['near'] <= SNAP:
                way = e['where'] - e['at']
                step = way / np.linalg.norm(way) * (e['near'] + DEEP)
                how = 'led'
            else:
                continue
            # a cap goes with its ring; a fitting any larger stays where it is
            points = e['ring']
            fitting = e['fitting']
            if fitting is not None and fitting.any() and a.area[fitting].sum() <= 4e-4:
                points = np.union1d(points, a.F[fitting].reshape(-1))
            by[points] = step
            tell('  ' + a.says(e) + ': %s %.0f mm' % (how, np.linalg.norm(step) * 1000))
    return by


def loose(a, row, everything=False):
    """The ends that still hang loose, of the legs and wires of the aircraft's row of MENDS (with no row, of every
    rod that is no wire and every wire WIRE long; or of every rod), as lines, and the count of each verdict."""
    lines, tally = [], {}
    for e in a.ends():
        rod = a.rods[e['rod']]
        name = a.material[rod.tri[0]]
        if row is None:
            mine = rod.r > THIN or rod.hi - rod.lo >= WIRE
        else:
            mine = name in row['legs'] if rod.r > THIN else (
                name in row['wires'] and rod.hi - rod.lo >= WIRE and 2 * rod.r <= row.get('thick', 2 * THIN))
        if not (mine or everything):
            continue
        tally[e['verdict']] = tally.get(e['verdict'], 0) + 1
        if e['verdict'] in ('pokes', 'short', 'air', 'beside') or everything:
            lines.append('  ' + a.says(e))
    return lines, tally


def mend(directory, report=False, everything=False):
    name = os.path.basename(os.path.normpath(directory))
    row = MENDS.get(name)
    meshes = read(directory)
    a = Aircraft(meshes)
    print('%s: %d triangles; %d rods, %d of them wires' % (name, len(a.F), len(a.rods), sum(r.r <= THIN for r in a.rods)))
    if report:
        lines, tally = loose(a, row, everything)
        print('\n'.join(lines + ['  rod ends: ' + ', '.join('%d %s' % (n, v) for v, n in sorted(tally.items()))]))
        return
    if name not in MENDS:
        sys.exit('%s has no row in MENDS' % name)
    for m in meshes:
        if marked(m):
            sys.exit('%s is mended already' % m.path)
        if acthin.thinned(m.path):
            sys.exit('%s is thinned: bring back the OBJs from before the thinning, mend them, and thin again' % m.path)
    before = [m.v.copy() for m in a.meshes]
    for _ in range(2):  # twice: a rod carried by its end alone turns a little, and may still stop short
        by = legs(a, row['legs'], print)
        if not by.any():
            break
        a.move(by)
        a = Aircraft(a.meshes)
    for _ in range(2):  # twice: an end a hair short of a skin is read as on it one time, and short the next
        by = wires(a, row['wires'], print, row.get('thick', 2 * THIN), row.get('far', SNAP))
        if not by.any():
            break
        a.move(by)
        a = Aircraft(a.meshes)
    lines, tally = loose(a, row)
    print('  left loose:' if lines else '  nothing left loose')
    print('\n'.join(lines + ['  rod ends: ' + ', '.join('%d %s' % (n, v) for v, n in sorted(tally.items()))]))
    for m, old in zip(a.meshes, before):
        changed = int((np.abs(m.v - old) > 1e-6).any(axis=1).sum())
        if changed:
            shift(m, old)
            print('  %s: %d points moved' % (os.path.basename(m.path), changed))


def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    if len(args) != 1:
        sys.exit(__doc__)
    directory = args[0] if os.sep in args[0] else os.path.join(MODELS, 'aircraft', args[0])
    mend(directory, '--report' in sys.argv or '--all' in sys.argv, '--all' in sys.argv)


if __name__ == '__main__':
    main()
