#!/usr/bin/env python3
"""
Mends the Zeppelin-Staaken R.VI's gunners' stations: the ring in its nose, the ring on its back and the hatch
beneath it.

The source cuts each ring's opening in the deck as a rectangle with stepped corners, and stands a round ring over
it. The corners lie outside the ring, four dark notches, and all round the opening a slit lies open between the
deck and the top of the well's lining, 5 cm under it. The hull's skin has one face, so through either the sky
shows from some way off. The hatch beneath is a box of six sheets that do not meet, in an opening of the belly's
skin that it does not fill: the sky shows as a line along each of the box's edges, and beside it.

    stations.py [airframe.obj]

For each ring it
- draws the corners of the opening that lie within the ring out to under its pad;
- fills the deck from the opening's edge in to under the ring's pad, in the skin's own paint, which each face of
  the skin carries on across its edge;
- hangs a throat from the pad's inner edge, a tube that reaches DEPTH under the deck, past the top of the well's
  lining, and wears the lining's paint.

For the hatch it
- brings the six sheets' edges to the box's planes, so that they meet;
- joins the opening's edge to the box's lower rim with a skirt of two faces, in the box's paint.

What it builds follows its mark, after the cabin's (cabin.py, which runs before it), and it leaves a file that has
its mark as it is. Run acocclusion.py after it: what it builds has no light baked. Needs numpy and scipy.
"""
import collections, math, os, sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
AIRCRAFT = 'staaken-r6'
FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT))
M = 'aircraft/%s/' % AIRCRAFT
MARK = '# staaken-r6/stations.py: the gunners\' stations, mended'
X, Y, Z = 0, 1, 2

WELD = 0.0001                   # corners this near are one corner
RING = (0.7, 1.2, 0.1)          # a ring's pad: no less and no more than this across, and no thicker than this
ROUND = 0.03                    # and as wide as it is long, to this part of its width
REACH = 0.15                    # the opening's corners lie no farther than this outside the pad
DEPTH = 0.16                    # how far under the deck the throat reaches: the lining's top is 5 cm under it
LIP = 0.005                     # how far outside the pad's inner edge the throat hangs, so that its top is in the pad
BEHIND = 0.01                   # how far behind the throat the opening's corners are drawn
STEP = 0.03                     # the longest piece of the opening's edge that is filled as one
SIDES = 32                      # the throat's sides
HATCH = ((-1.30, -1.70, -0.40), (0.05, -1.05, 0.40))        # where the hatch's box lies
SNAP = 0.012                    # a sheet's corner this near one of the box's planes is brought to it
BELLY = -1.45                   # the belly's opening lies under this


class Model:
    """The OBJ: its corners, joined where they are at one point, and its faces."""

    def __init__(self, lines):
        self.rows, v, vt, vn, self.faces, material = [], [], [], [], [], None
        for k, line in enumerate(lines):
            if line.startswith('v '):
                v.append([float(a) for a in line.split()[1:4]])
                self.rows.append(k)
            elif line.startswith('vt '):
                vt.append([float(a) for a in line.split()[1:3]])
            elif line.startswith('vn '):
                vn.append([float(a) for a in line.split()[1:4]])
            elif line.startswith('usemtl '):
                material = line.split()[1]
            elif line.startswith('f '):
                self.faces.append((material, [[int(i) - 1 for i in c.split('/')] for c in line.split()[1:]]))
        self.v, self.vt, self.vn = np.array(v), np.array(vt), np.array(vn)
        self.same = np.arange(len(self.v))
        for a, b in sorted(cKDTree(self.v).query_pairs(WELD)):
            self.same[self.find(b)] = self.find(a)
        self.same = np.array([self.find(i) for i in range(len(self.v))])

    def find(self, a):
        while self.same[a] != a:
            self.same[a] = self.same[self.same[a]]
            a = self.same[a]
        return a

    def of(self, material):
        """The faces of a material, by their numbers."""
        return [k for k, (name, _) in enumerate(self.faces) if name == material]

    def corners(self, faces):
        """The corners of some faces, each once."""
        return np.array(sorted({c[0] for k in faces for c in self.faces[k][1]}))

    def pieces(self, faces):
        """The faces, parted into those that hang together."""
        parent = {}

        def find(a):
            while parent.setdefault(a, a) != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a
        for k in faces:
            at = [self.same[c[0]] for c in self.faces[k][1]]
            for a in at[1:]:
                parent[find(a)] = find(at[0])
        pieces = collections.defaultdict(list)
        for k in faces:
            pieces[find(self.same[self.faces[k][1][0][0]])].append(k)
        return list(pieces.values())

    def loops(self, faces):
        """The closed loops of the faces' open edges: each a list of (corner, next corner, face), in the faces'
        own winding."""
        count, edges = collections.Counter(), []
        for k in faces:
            corners = self.faces[k][1]
            for a, b in zip(corners, corners[1:] + corners[:1]):
                key = (self.same[a[0]], self.same[b[0]])
                if key[0] != key[1]:
                    count[tuple(sorted(key))] += 1
                    edges.append((key, a, b, k))
        after = collections.defaultdict(list)
        for key, a, b, k in edges:
            if count[tuple(sorted(key))] == 1:
                after[key[0]].append((key[1], a, b, k))
        loops, used = [], set()
        for start in list(after):
            for first in after[start]:
                if (start, first[0]) in used:
                    continue
                loop, at, step = [], start, first
                while step is not None and (at, step[0]) not in used:
                    used.add((at, step[0]))
                    loop.append(step[1:])
                    at = step[0]
                    step = next((s for s in after[at] if (at, s[0]) not in used), None) if at != start else None
                if at == start:
                    loops.append(loop)
        return loops


class Build:
    """What is built: triangles, each corner with a place in the skin's picture and a normal."""

    def __init__(self):
        self.v, self.vt, self.vn, self.faces = [], [], [], collections.defaultdict(list)

    def triangle(self, material, corners, uvs, normal):
        at = len(self.v)
        self.v += [tuple(p) for p in corners]
        self.vt += [tuple(t) for t in uvs]
        self.vn += [tuple(normal)] * 3
        self.faces[material].append((at, at + 1, at + 2))

    def polygon(self, material, corners, uvs, toward):
        """A flat polygon, as a fan, wound to face the way `toward` points."""
        corners, uvs = [np.asarray(p, dtype=float) for p in corners], list(uvs)
        keep = [k for k in range(len(corners)) if np.linalg.norm(corners[k] - corners[k - 1]) > 1e-6]
        corners, uvs = [corners[k] for k in keep], [uvs[k] for k in keep]
        if len(corners) < 3:
            return
        normal = sum(np.cross(corners[k] - corners[0], corners[k + 1] - corners[0]) for k in range(1, len(corners) - 1))
        if np.linalg.norm(normal) < 1e-10:
            return
        normal = normal / np.linalg.norm(normal)
        if normal @ np.asarray(toward, dtype=float) < 0:
            corners, uvs, normal = corners[::-1], uvs[::-1], -normal
        for k in range(1, len(corners) - 1):
            self.triangle(material, (corners[0], corners[k], corners[k + 1]), (uvs[0], uvs[k], uvs[k + 1]), normal)

    def count(self):
        return sum(len(t) for t in self.faces.values())


def carried(model, face):
    """The skin's picture, carried on past a face's edge: a function of a point, to its place in the picture."""
    corners = model.faces[face][1]
    p = model.v[[c[0] for c in corners]]
    t = model.vt[[c[1] for c in corners]]
    spans = np.array([p[k] - p[0] for k in range(1, len(p))]).T
    turns = np.array([t[k] - t[0] for k in range(1, len(t))]).T

    def place(point):
        along = np.linalg.lstsq(spans, np.asarray(point) - p[0], rcond=None)[0]
        return t[0] + turns @ along
    return place


def rings(model):
    """The rings' pads, the nose's first: each its centre, and its inner and outer radius."""
    found = []
    for piece in model.pieces(model.of(M + 'fittings')):
        p = model.v[model.corners(piece)]
        size = p.max(0) - p.min(0)
        if RING[0] < size[X] < RING[1] and abs(size[X] - size[Z]) < ROUND * size[X] and size[Y] < RING[2]:
            centre = (p.max(0) + p.min(0)) / 2
            r = np.hypot(p[:, X] - centre[X], p[:, Z] - centre[Z])
            found.append((centre, r.min(), r.max()))
    if len(found) != 2:
        sys.exit('stations.py: %d rings found, and the Staaken has two' % len(found))
    return sorted(found, key=lambda ring: -ring[0][X])


def opening(model, loops, within, least=12):
    """The one loop of the skin's open edges whose corners all satisfy `within`."""
    found = [loop for loop in loops if len(loop) >= least and all(within(model.v[a[0]]) for a, _, _ in loop)]
    if len(found) != 1:
        sys.exit('stations.py: %d openings found where one is' % len(found))
    return found[0]


def moved(model, lines, corner, to):
    """Moves a corner, and every corner at its point, and writes their lines again."""
    for i in np.nonzero(model.same == model.same[corner])[0]:
        model.v[i] = to
        lines[model.rows[i]] = ' '.join(['v'] + ['%.5f' % c for c in to] + lines[model.rows[i]].split()[4:])


def ring(build, model, lines, loops, centre, inner, outer):
    """One ring's station: the deck filled in to under its pad, and its throat."""
    def radius(p):
        return math.hypot(p[X] - centre[X], p[Z] - centre[Z])

    middle = (inner + outer) / 2
    loop = opening(model, loops, lambda p: radius(p) < outer + REACH and abs(p[Y] - centre[Y]) < 0.08)
    for a, _, _ in loop:
        p = model.v[a[0]]
        if radius(p) < inner + LIP + BEHIND:
            out = (inner + LIP + BEHIND) / radius(p)
            moved(model, lines, a[0], np.array((centre[X] + (p[X] - centre[X]) * out, p[Y],
                                                centre[Z] + (p[Z] - centre[Z]) * out)))

    def under(p):
        """A point of the deck, drawn in toward the ring's centre to the middle of its pad."""
        return np.array((centre[X] + (p[X] - centre[X]) * middle / radius(p), p[Y],
                         centre[Z] + (p[Z] - centre[Z]) * middle / radius(p)))

    for a, b, face in loop:
        place, up = carried(model, face), model.vn[[c[2] for c in model.faces[face][1]]].mean(0)
        start, end = model.v[a[0]], model.v[b[0]]
        pieces = max(1, math.ceil(np.linalg.norm(end - start) / STEP))
        for k in range(pieces):
            p, q = start + (end - start) * k / pieces, start + (end - start) * (k + 1) / pieces
            if radius(p) <= middle and radius(q) <= middle:
                continue
            if radius(p) < middle or radius(q) < middle:        # the piece crosses the pad's middle: cut it there
                inside, outside = (p, q) if radius(p) < middle else (q, p)
                for _ in range(40):
                    half = (inside + outside) / 2
                    inside, outside = (half, outside) if radius(half) < middle else (inside, half)
                p, q = (outside, q) if radius(p) < middle else (p, outside)
            corners = [p, q, under(q), under(p)]
            build.polygon(M + 'fuselage', corners, [place(c) for c in corners], up)
    # the throat, in the paint of the lining beneath: the piece of the skin that is the well's
    deck = min(model.v[a[0]][Y] for a, _, _ in loop)
    wells = [piece for piece in model.pieces(model.of(M + 'fuselage'))
             if all(radius(p) < outer + 0.6 for p in model.v[model.corners(piece)]) and len(piece) > 100]
    if len(wells) != 1:
        sys.exit('stations.py: %d linings found under a ring, where one is' % len(wells))
    paint = np.median(model.vt[[c[1] for k in wells[0] for c in model.faces[k][1]]], axis=0)
    top, bottom = centre[Y], deck - DEPTH
    for k in range(SIDES):
        around = [2 * math.pi * (k + d) / SIDES for d in (0, 1)]
        rim = [np.array((centre[X] + (inner + LIP) * math.cos(a), 0.0, centre[Z] + (inner + LIP) * math.sin(a)))
               for a in around]
        corners = [rim[0] + (0, top, 0), rim[1] + (0, top, 0), rim[1] + (0, bottom, 0), rim[0] + (0, bottom, 0)]
        build.polygon(M + 'fuselage', corners, [paint] * 4, centre - (rim[0] + rim[1]) / 2 * (1, 0, 1) - (0, centre[Y], 0))
    return len(loop)


def hatch(build, model, lines):
    """The hatch beneath: its six sheets brought together, and a skirt from the belly's opening to its rim."""
    lo, hi = np.array(HATCH[0]), np.array(HATCH[1])
    skin = model.of(M + 'fuselage')
    sheets = []
    for piece in model.pieces(skin):
        p = model.v[model.corners(piece)]
        if np.all(p >= lo) and np.all(p <= hi) and (p.max(0) - p.min(0)).min() < 0.01:
            sheets.append(piece)
    if len(sheets) != 6:
        sys.exit('stations.py: the hatch has %d sheets, and its box has six' % len(sheets))
    corners = model.corners([k for piece in sheets for k in piece])
    low, high = model.v[corners].min(0), model.v[corners].max(0)
    brought = 0
    for i in corners:
        p = model.v[i].copy()
        for axis in (X, Y, Z):
            for plane in (low[axis], high[axis]):
                if abs(p[axis] - plane) < SNAP:
                    p[axis] = plane
        if np.any(p != model.v[i]):
            brought += 1
            moved(model, lines, i, p)
    sheet = {k for piece in sheets for k in piece}
    loop = opening(model, model.loops([k for k in skin if k not in sheet]),
                   lambda p: np.all(p[[X, Z]] >= lo[[X, Z]]) and np.all(p[[X, Z]] <= hi[[X, Z]]) and p[Y] < BELLY)
    paint = np.median(model.vt[[c[1] for k in sheet for c in model.faces[k][1]]], axis=0)

    def rim(p):
        return np.array((min(max(p[X], low[X]), high[X]), low[Y], min(max(p[Z], low[Z]), high[Z])))

    middle = (low + high) / 2
    for a, b, _ in loop:
        p, q = model.v[a[0]], model.v[b[0]]
        corners = [p, q, rim(q), rim(p)]
        inward = (middle - (p + q) / 2) * (1, 0, 1) + (0, -1, 0)
        for toward in (inward, -inward):
            build.polygon(M + 'fuselage', corners, [paint] * 4, toward)
    return brought


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FOLDER, AIRCRAFT + '.obj')
    lines = open(path).read().split('\n')
    if MARK in lines:
        print('the stations are mended')
        return
    while lines and not lines[-1]:
        lines.pop()
    model = Model(lines)
    build = Build()
    loops = model.loops(model.of(M + 'fuselage'))
    edges = [ring(build, model, lines, loops, *found) for found in rings(model)]
    brought = hatch(build, model, lines)
    counts = [len(model.v), len(model.vt), len(model.vn)]
    out = lines + [MARK]
    out += ['v %.5f %.5f %.5f' % p for p in build.v]
    out += ['vt %.5f %.5f' % t for t in build.vt]
    out += ['vn %.4f %.4f %.4f' % n for n in build.vn]
    for material, triangles in build.faces.items():
        out.append('usemtl ' + material)
        out += ['f ' + ' '.join('%d/%d/%d' % (i + counts[0] + 1, i + counts[1] + 1, i + counts[2] + 1) for i in t)
                for t in triangles]
    open(path, 'w').write('\n'.join(out) + '\n')
    print('the rings\' openings of %d and %d edges filled and given throats, %d corners of the hatch\'s sheets '
          'brought together: %d triangles built' % (edges[0], edges[1], brought, build.count()))


if __name__ == '__main__':
    main()
