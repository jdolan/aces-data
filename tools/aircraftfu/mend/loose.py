"""loose.py MODELS AIRCRAFT [--rods] [--pieces] [--all]: what hangs loose on an aircraft as it stands at rest.

A rod is a wire, a strut or a leg: a closed tube of long narrow triangles, straight, as its source drew it. What a
rod's end is joined to at its corners is its fitting, if that is small (a block, a plate, a cap); a rod joined to
something large (a wing, a fuselage) is simply joined. For each end of each rod, says whether it, or its fitting,
lies in a body or on one, and if not, whether the rod has come out through a body to end in the air past it (it
pokes out) or stops in the air short of one (it is short). For each piece, the triangles of one part file that
are joined at their corners, says how far it lies from everything else, when that is more than a hair.

OBJ axes: nose x, up y, left z. Reads only; needs numpy and scipy, and acthin.py from the aces-data checkout named
by ACES_DATA_SCRIPTS (default ~/Coding/aces-data/tools/aircraftfu/convert)."""
import glob, os, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.expanduser(os.environ.get('ACES_DATA_SCRIPTS', '~/Coding/aces-data/tools/aircraftfu/convert')))
import acthin

NARROW = 0.035      # a rod's triangles are no wider than this, in metres
EDGE = 0.06         # and at least this long
THICK = 0.07        # a rod is no thicker than this about its axis
THIN = 0.012        # a wire is no thicker than this: no rod is meant to end on a wire
LONG = 0.10         # a rod is at least this long
SLENDER = 5         # and this many times longer than thick
REACH = 0.40        # how far past its end a rod looks for the body it should reach
BACK = 0.20         # how far back from its end the body it came out of may lie
FITTING = 0.20      # how far past a rod's end its fitting may carry on
BIG = 0.05          # a fitting with more surface than this, in square metres, is a body: the rod is joined to it
ON = 0.004          # an end this near a surface lies on it
STEP = 0.006        # the spacing of the points that stand for a surface
HAIR = 0.0015       # a piece this near another touches it


def joined(count, a, b):
    """The sets that the pairs (a, b) join `count` things into: each thing's set, numbered from 0."""
    _, label = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(count, count)), directed=False)
    return label


def load(directory):
    """Every part at rest but the airscrew, which is written about its own hub: the points (m, 3), the triangles
    as points (n, 3), each one's file and its material, the files' names, and each file's mesh with its points'
    numbers among all the points. Points at one place are one point, whichever files they are in: a wire that the
    break of the tail cut lengthwise is one tube again."""
    V, F, part, material, files, meshes = [], [], [], [], [], []
    base = 0
    for path in sorted(glob.glob(os.path.join(directory, '*.obj'))):
        name = os.path.basename(path)
        if name.startswith('propeller'):
            continue
        mesh = acthin.Mesh(path)
        if not len(mesh.f):
            continue
        V.append(mesh.v)
        F.append(mesh.points() + base)
        base += len(mesh.v)
        part.append(np.full(len(mesh.f), len(files)))
        material.append(np.array([mesh.material(g).split('/')[-1] for g in mesh.group]))
        files.append(name)
        meshes.append(mesh)
    V, one = np.unique(np.round(np.concatenate(V), 5), axis=0, return_inverse=True)
    one = one.reshape(-1)
    at, own = 0, []
    for mesh in meshes:
        own.append(one[at:at + len(mesh.v)])
        at += len(mesh.v)
    return V, one[np.concatenate(F)], np.concatenate(part), np.concatenate(material), files, list(zip(meshes, own))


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


class Rod:
    """A rod: its triangles (the tube's wall), its points, its middle c, its axis d, its reach along it (lo, hi),
    its thickness r about it, and the points of the ring at each end (by the sign of the end, +1 and -1)."""


class Aircraft:
    def __init__(self, directory):
        self.V, self.F, self.part, self.material, self.files, self.meshes = load(directory)
        self.P = self.V[self.F]
        n = len(self.F)
        e1, e2 = self.P[:, 1] - self.P[:, 0], self.P[:, 2] - self.P[:, 0]
        self.area = np.linalg.norm(np.cross(e1, e2), axis=1) / 2
        self.piece = self.sets(np.arange(n))            # each triangle's piece: joined at corners
        self.rods = self.find_rods()
        self.wall = np.full(n, -1)                      # each triangle: the rod whose wall it is of, or -1
        for i, rod in enumerate(self.rods):
            self.wall[rod.tri] = i
        # what is left when the rods' walls are taken away: the bodies, the fittings and the rods' caps
        rest = np.nonzero(self.wall < 0)[0]
        self.rest = np.full(n, -1)
        self.rest[rest] = self.sets(rest)
        count = self.rest.max() + 1
        self.rest_area = np.bincount(self.rest[rest], self.area[rest], count)
        self.thin = np.array([rod.r <= THIN for rod in self.rods] + [False])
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
        for t in range(tube.max() + 1):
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
        return '%s %s' % (self.files[self.part[t]], self.material[t])

    def touches(self, points, mine):
        """How near the points come to any triangle that is not among `mine` (a mask), and that triangle, by the
        points that stand for the surfaces."""
        if self.tree is None:
            self.samples, self.sample_of = sampled(self.P)
            self.tree = cKDTree(self.samples)
        best, who, k = np.inf, -1, 16
        todo = np.arange(len(points))
        while len(todo) and k <= 4096:
            d, j = self.tree.query(points[todo], k=k, distance_upper_bound=min(best, 0.5))
            tri = self.sample_of[np.minimum(j, len(self.sample_of) - 1)]
            other = np.isfinite(d) & ~mine[tri]
            has = other.any(axis=1)
            first = np.argmax(other, axis=1)
            dd = np.where(has, d[np.arange(len(todo)), first], np.inf)
            if has.any():
                i = np.argmin(dd)
                if dd[i] < best:
                    best, who = float(dd[i]), int(tri[i, first[i]])
            todo = todo[~has & np.isfinite(d[:, -1]) & (d[:, -1] < best)]
            k *= 4
        return best, who

    def end(self, i, sign):
        """The end of rod i on the side `sign` of its middle: a dict with its point, the way out of the rod, the
        verdict and what it rests on. A body is a rod that is no wire, or whatever else has BIG of surface: a
        block, a plate or a cap is no body, but the rod's fitting if it lies at its end. The verdict is 'joined'
        (to a body, at its corners), 'on' (it or its fitting lies on a body's surface), 'in' (in a body), 'pokes'
        (it came out of a body and ends in the air: `by` metres past it, the body `through` metres thick there),
        'short' (it stops in the air `by` metres short of a body) or 'air' (no body near)."""
        rod = self.rods[i]
        ring = rod.ring[sign]
        end = rod.hi if sign > 0 else rod.lo
        point = rod.c + end * rod.d
        out = dict(rod=i, sign=sign, point=point, way=sign * rod.d, ring=ring, carry=0.0)
        small = (self.wall < 0) & (self.rest_area[np.maximum(self.rest, 0)] < BIG)
        body = ((self.wall < 0) & ~small) | ((self.wall >= 0) & (self.wall != i) & ~self.thin[self.wall])
        # what the ring's points are joined to, the rod's own wall apart
        uses = np.isin(self.F, ring).any(axis=1) & (self.wall != i)
        if (uses & body).any():
            return dict(out, verdict='joined', on=int(np.nonzero(uses & body)[0][0]))
        # its fitting: the small things joined to its end, and those that lie against them, a hand's width about
        near = small & (np.linalg.norm(self.P - point, axis=2).min(axis=1) <= FITTING)
        fitting = uses & small
        fitting = np.isin(self.rest, np.unique(self.rest[fitting])) & small
        sets = np.unique(self.rest[near])
        grown = True
        while grown and fitting.any():
            grown = False
            tree = cKDTree(self.P[fitting].reshape(-1, 3))
            for k in sets:
                mine = (self.rest == k) & near
                if (fitting & mine).any():
                    continue
                d, _ = tree.query(self.P[mine].reshape(-1, 3))
                if d.min() <= ON:
                    fitting |= mine
                    grown = True
        if not fitting.any():
            # an end with nothing joined to it: whatever small thing it stands in or on is its fitting
            tree = cKDTree(self.V[ring])
            for k in sets:
                mine = (self.rest == k) & near
                d, _ = tree.query(self.P[mine].reshape(-1, 3))
                if d.min() <= ON:
                    fitting |= mine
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
        gap, who = self.touches(probe, ~body)
        if gap <= ON:
            return dict(out, verdict='on', on=who)
        ahead = np.sort(s[s > carry + ON])
        behind = np.sort(-s[s < -ON])
        if len(ahead) % 2:
            return dict(out, verdict='in', on=int(index[which[s == ahead[0]][0]]), by=float(ahead[0]) - carry)
        if len(behind) >= 2 and behind[0] <= BACK:
            return dict(out, verdict='pokes', by=float(behind[0]) + carry, through=float(behind[1] - behind[0]),
                        on=int(index[which[-s == behind[0]][0]]))
        if len(ahead) and ahead[0] - carry <= REACH:
            deep = float(ahead[1] - ahead[0]) if len(ahead) > 1 else 0.0
            return dict(out, verdict='short', by=float(ahead[0]) - carry, through=deep,
                        on=int(index[which[s == ahead[0]][0]]))
        return dict(out, verdict='air', near=gap, on=who)

    def ends(self):
        return [self.end(i, sign) for i in range(len(self.rods)) for sign in (1, -1)]

    def gaps(self, least=6):
        """Each piece of at least `least` triangles: how far it lies from every other piece, and a triangle of the
        piece nearest it."""
        out = {}
        for k in range(self.piece.max() + 1):
            mine = self.piece == k
            if mine.sum() < least:
                continue
            out[k] = self.touches(np.unique(self.P[mine].reshape(-1, 3), axis=0), mine)
        return out


def main():
    models, name = sys.argv[1], sys.argv[2]
    what = [a for a in sys.argv[3:] if a != '--all'] or ['--rods', '--pieces']
    everything = '--all' in sys.argv
    a = Aircraft(os.path.join(models, 'aircraft', name))
    wires = sum(r.r <= THIN for r in a.rods)
    print('%s: %d triangles in %d pieces; %d rods, %d of them wires' % (name, len(a.F), a.piece.max() + 1, len(a.rods), wires))
    if '--rods' in what:
        tally = {}
        for e in a.ends():
            rod = a.rods[e['rod']]
            tally[e['verdict']] = tally.get(e['verdict'], 0) + 1
            if e['verdict'] in ('pokes', 'short', 'air') or everything:
                extra = ''
                if e['verdict'] == 'pokes':
                    extra = '%.0f mm out of %s, %.0f mm through there' % (e['by'] * 1000, a.name(e['on']), e['through'] * 1000)
                elif e['verdict'] == 'short':
                    extra = '%.0f mm short of %s' % (e['by'] * 1000, a.name(e['on']))
                elif e['verdict'] == 'air':
                    extra = ('nearest %s, %.0f mm' % (a.name(e['on']), e['near'] * 1000)) if e['on'] >= 0 else 'nothing within half a metre'
                else:
                    extra = a.name(e['on'])
                print('  %s %3d%s (%s, %.2f m long, %.0f mm thick%s) ends at (%.3f, %.3f, %.3f): %s %s' % (
                    'wire' if rod.r <= THIN else 'rod ', e['rod'], '+' if e['sign'] > 0 else '-', a.name(rod.tri[0]),
                    rod.hi - rod.lo, rod.r * 2000, (', fitting carries %.0f mm' % (e['carry'] * 1000)) if e['carry'] else '',
                    *e['point'], e['verdict'], extra))
        print('  rod ends: ' + ', '.join('%d %s' % (n, v) for v, n in sorted(tally.items())))
    if '--pieces' in what:
        gaps = a.gaps()
        loose = sorted(((g, k, who) for k, (g, who) in gaps.items() if g > HAIR), key=lambda x: -(a.piece == x[1]).sum())
        for g, k, who in loose:
            mine = np.nonzero(a.piece == k)[0]
            p = a.P[mine].reshape(-1, 3)
            print('  piece %4d (%s, %d triangles) box (%.3f, %.3f, %.3f)..(%.3f, %.3f, %.3f): %s' % (
                k, a.name(mine[0]), len(mine), *p.min(0), *p.max(0),
                ('%.1f mm from %s' % (g * 1000, a.name(who))) if who >= 0 else 'nothing within half a metre'))
        print('  %d pieces of %d touch nothing' % (len(loose), len(gaps)))


if __name__ == '__main__':
    main()
