#!/usr/bin/env python3
"""
Makes the Handley Page O/400's airliner the bomber of 1918, in the shipped OBJs, and gives its fuselage a skin of its
own, hull, at 4096.

The model is the transport that flew after the war: a closed cabin with windows and a door. This closes the windows and
the door with fabric, and opens the two gun positions aft of the wings: a hatch in the spine as wide as his gun's ring, where
the dorsal gunner stands on a platform, and a trapdoor in the floor aft of it, which the ventral gunner fires down and
aft through. The cabin's ceiling and floor are cut with the skin, so both are seen into.

The fuselage wore a strip of the Vimy's sheet that its top and underside sampled along one line, which smeared. Its
faces take the material hull, laid out by where they are at one scale, HULL_SCALE texels to the metre: each side seen
from abeam and the top and the underside from above, each in two lengths, fore and aft of SPLIT, where the faces are
cut. The paint is drawn in metres: doped linen over the frames aft, plywood about the cockpits, roundels.

    wartime.py

Run with Python's -I; needs numpy, scipy and Pillow, and the sources (ACES_SOURCES) the first time, to tell the
fuselage's faces from the rest. Run acocclusion.py after it. Run it again and nothing moves.
"""
import collections, os, sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces
from acmaps import noise, write_material

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'handley-page-o400'))
M = 'aircraft/handley-page-o400/'
OBJS = ('handley-page-o400.obj', 'tail.obj')
MARK = '# wartime.py: the gun positions are cut'

# The positions, in the OBJ's axes: x toward the nose, then up, then toward the left wing, in metres.
DORSAL = (2.0, 0.33)                            # the hatch in the spine: its centre along the fuselage, and its radius
VENTRAL = ((0.62, 1.10), 0.30, 0.07)            # the trapdoor: fore and aft, its half width, and its corners' chamfer
PLATFORM = ((1.72, 2.28), 0.30, -0.58)          # the dorsal gunner's: fore and aft, its half width, and its top

SIZE = 4096
HULL_SCALE = 296.0                              # texels to the metre
SPLIT = 0.1                                     # where the fuselage's two lengths meet
NOSE = 9.17                                     # forward of this the nose is round, and is unrolled
PLY = 5.87                                      # forward of this the fuselage is plywood
BLUE, WHITE, RED = (36, 52, 120), (238, 236, 230), (194, 38, 36)
ROUNDEL = (-4.2, -0.2, 0.48)                    # on each side: along, up, radius


class Obj:
    """An OBJ's lines: its corners' texts, and its faces by material, in order."""

    def __init__(self, path):
        self.path, self.v, self.vt, self.vn, self.head = path, [], [], [], []
        self.groups = collections.OrderedDict()
        material = None
        for line in open(path).read().split('\n'):
            if line.startswith('v '):
                self.v.append(line)
            elif line.startswith('vt '):
                self.vt.append(line)
            elif line.startswith('vn '):
                self.vn.append(line)
            elif line.startswith('usemtl '):
                material = line.split()[1]
                self.groups.setdefault(material, [])
            elif line.startswith('f '):
                self.groups[material].append([tuple(int(i) for i in c.split('/')) for c in line.split()[1:]])
            elif line.strip():
                self.head.append(line)
        self.p = [np.array([float(a) for a in l.split()[1:4]]) for l in self.v]
        self.t = [np.array([float(a) for a in l.split()[1:3]]) for l in self.vt]
        self.n = [np.array([float(a) for a in l.split()[1:4]]) for l in self.vn]
        self.found = {}

    def corner(self, p, t, n):
        """A corner at a place, with a texture coordinate and a normal, each made once."""
        key = tuple(np.round(p, 5))
        if key not in self.found:
            self.v.append('v %.6f %.6f %.6f 1 1 1' % tuple(p))
            self.p.append(np.array(p, float))
            self.found[key] = len(self.v)
        return (self.found[key], self.texture(t), self.normal(n))

    def texture(self, t):
        key = ('t',) + tuple(np.round(t, 6))
        if key not in self.found:
            self.vt.append('vt %.6f %.6f' % tuple(t))
            self.t.append(np.array(t, float))
            self.found[key] = len(self.vt)
        return self.found[key]

    def normal(self, n):
        key = ('n',) + tuple(np.round(n, 4))
        if key not in self.found:
            self.vn.append('vn %.4f %.4f %.4f' % tuple(n))
            self.n.append(np.array(n, float))
            self.found[key] = len(self.vn)
        return self.found[key]

    def facing(self, face):
        p = [self.p[c[0] - 1] for c in face]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        return n / (np.linalg.norm(n) + 1e-12)

    def write(self):
        """Its lines, with only the texture coordinates that its faces use, in the order that they use them."""
        used, lines = {}, []
        for material, faces in self.groups.items():
            if not faces:
                continue
            lines.append('usemtl ' + material)
            for face in faces:
                corners = []
                for v, t, n in face:
                    text = self.vt[t - 1]
                    used.setdefault(text, len(used) + 1)
                    corners.append('%d/%d/%d' % (v, used[text], n))
                lines.append('f ' + ' '.join(corners))
        text = '\n'.join(self.head + self.v + list(used) + self.vn + lines) + '\n'
        if text != open(self.path).read():
            open(self.path, 'w').write(text)
            return True
        return False


# --- the fuselage's faces, and its windows -------------------------------------------------------------------------

def parts_at():
    """The source's parts that have a corner at each texture coordinate, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'handley-page-o400.py'))
    at = collections.defaultdict(set)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        for tri in tris:
            for u, v in tri:
                at[texel(u, v)].add(path.split('/')[-1])
    return at


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


def is_fuselage(at, uv):
    found = []
    for u, v in uv:
        x, y = texel(u, v)
        here = set()
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            here |= at.get((x + dx, y + dy), set())
        found.append(here)
    return bool(set.intersection(*found) & {'fuselage', 'porte'})


def take_fuselage(obj):
    """Moves the fuselage's faces, its door's and its windows' panes to hull, and the cabin's panes to its walls."""
    skin, glass, inner = M + 'texture', M + 'texture_glass', M + 'interior_glass'
    if glass not in obj.groups and not obj.path.endswith('tail.obj'):
        return 0
    if obj.path.endswith('tail.obj') and M + 'hull' in obj.groups:
        return 0
    at = parts_at()
    hull = obj.groups.setdefault(M + 'hull', [])
    kept = []
    for face in obj.groups.get(skin, []):
        (hull if is_fuselage(at, [obj.t[c[1] - 1] for c in face]) else kept).append(face)
    obj.groups[skin] = kept
    hull += obj.groups.pop(glass, [])
    walls = obj.groups.get(M + 'interior', [])
    corners = [c for face in walls for c in face if abs(obj.facing(face)[2]) > 0.95]
    places = np.array([obj.p[c[0] - 1] for c in corners])
    for face in obj.groups.pop(inner, []):
        # a pane takes the wall's paint, where the wall's own corners meet it
        near = [corners[int(np.argmin(np.linalg.norm(places - obj.p[v - 1], axis=1)))] for v, t, n in face]
        assert all(np.linalg.norm(obj.p[c[0] - 1] - obj.p[v[0] - 1]) < 0.03 for c, v in zip(near, face))
        walls.append([(v, c[1], n) for (v, t, n), c in zip(face, near)])
    return len(hull)


# --- cutting ----------------------------------------------------------------------------------------------------------

def clip(poly, plane):
    """The part of a polygon of (x, up, left, u, v) points where plane . (x, left, 1) is not negative."""
    out = []
    for i, a in enumerate(poly):
        b = poly[(i + 1) % len(poly)]
        da, db = plane @ (a[0], a[2], 1.0), plane @ (b[0], b[2], 1.0)
        if da >= 0:
            out.append(a)
        if (da < 0) != (db < 0) and da != db:
            out.append(a + (b - a) * (da / (da - db)))
    return out


def area(poly):
    return sum(np.linalg.norm(np.cross(poly[i] [:3] - poly[0][:3], poly[i + 1][:3] - poly[0][:3]))
               for i in range(1, len(poly) - 1)) / 2 if len(poly) > 2 else 0.0


def planes(outline):
    """A convex outline's half planes, each positive inside it. Its points are (x, left), in either order."""
    centre = np.mean(outline, axis=0)
    out = []
    for i, a in enumerate(outline):
        b = outline[(i + 1) % len(outline)]
        n = np.array([-(b[1] - a[1]), b[0] - a[0]])
        c = -n @ a
        if n @ centre + c < 0:
            n, c = -n, -c
        out.append(np.array([n[0], n[1], c]))
    return out


def polygon(obj, face):
    return [np.concatenate((obj.p[v - 1], obj.t[t - 1])) for v, t, n in face]


def emit(obj, poly, n, faces):
    corners = [obj.corner(q[:3], q[3:5], obj.n[n - 1]) for q in poly]
    for i in range(1, len(corners) - 1):
        if len({corners[0][0], corners[i][0], corners[i + 1][0]}) == 3:
            faces.append([corners[0], corners[i], corners[i + 1]])


def cut_hole(obj, material, outline, test):
    """Takes a convex outline, seen from above, out of the material's faces that pass the test."""
    edges = planes(outline)
    lo, hi = np.min(outline, axis=0), np.max(outline, axis=0)
    out, cut = [], 0
    for face in obj.groups[material]:
        p = np.array([obj.p[c[0] - 1] for c in face])
        if not test(obj.facing(face), p) or p[:, 0].max() <= lo[0] or p[:, 0].min() >= hi[0] \
                or p[:, 2].max() <= lo[1] or p[:, 2].min() >= hi[1]:
            out.append(face)
            continue
        rest, pieces = polygon(obj, face), []
        for e in edges:
            outside = clip(rest, -e)
            if area(outside) > 1e-9:
                pieces.append(outside)
            rest = clip(rest, e)
            if area(rest) <= 1e-9:
                break
        if area(rest) <= 1e-9:
            out.append(face)
            continue
        cut += 1
        for piece in pieces:
            emit(obj, piece, face[0][2], out)
    obj.groups[material] = out
    return cut


def split(obj, material, x):
    """Cuts the material's faces that cross the station x, so that none lies on both sides of it."""
    fore, aft = np.array([1.0, 0.0, -x]), np.array([-1.0, 0.0, x])
    out = []
    for face in obj.groups[material]:
        p = np.array([obj.p[c[0] - 1] for c in face])
        if p[:, 0].min() >= x - 1e-6 or p[:, 0].max() <= x + 1e-6:
            out.append(face)
            continue
        for plane in (fore, aft):
            emit(obj, clip(polygon(obj, face), plane), face[0][2], out)
    obj.groups[material] = out


def ring(centre, radius, n=16):
    return [np.array([centre + radius * np.cos(2 * np.pi * (i + 0.5) / n), radius * np.sin(2 * np.pi * (i + 0.5) / n)])
            for i in range(n)]


def trapdoor():
    (a, b), w, c = VENTRAL
    return [np.array(q) for q in ((a + c, -w), (b - c, -w), (b, -w + c), (b, w - c), (b - c, w), (a + c, w),
                                  (a, w - c), (a, -w + c))]


def height_of(obj, material, test):
    """The height of the material's faces that pass the test, by where a point is: up = fit . (x, left, 1)."""
    rows, ups = [], []
    for face in obj.groups[material]:
        p = np.array([obj.p[c[0] - 1] for c in face])
        if test(obj.facing(face), p):
            rows += [[q[0], q[2], 1.0] for q in p]
            ups += [q[1] for q in p]
    return np.linalg.lstsq(np.array(rows), np.array(ups), rcond=None)[0]


def quad(obj, faces, corners, out, uv=None):
    """A flat panel of woodwork, drawn from the side that `out` points away from, its grain along its first edge."""
    p = [np.array(q, float) for q in corners]
    n = np.cross(p[1] - p[0], p[3] - p[0])
    n /= np.linalg.norm(n)
    if n @ np.array(out, float) < 0:
        p, n = [p[0], p[3], p[2], p[1]], -n
    e = p[1] - p[0]
    along = e / np.linalg.norm(e)
    across = np.cross(n, along)
    base = np.array(uv if uv is not None else (0.05, 0.05))
    c = [obj.corner(q, base + ((q - p[0]) @ along, (q - p[0]) @ across), n) for q in p]
    faces += [[c[0], c[1], c[2]], [c[0], c[2], c[3]]]


def box(obj, faces, lo, hi):
    """A box of woodwork between two corners."""
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    quad(obj, faces, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0))
    quad(obj, faces, [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0))
    quad(obj, faces, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1))
    quad(obj, faces, [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)], (0, 0, -1))
    quad(obj, faces, [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], (1, 0, 0))
    quad(obj, faces, [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)], (-1, 0, 0))


def gun_positions(obj):
    """Cuts the hatch and the trapdoor through the skin and the cabin, and builds the hatch's wall, the well and the platform."""
    hull, cabin = M + 'hull', M + 'interior'
    top = lambda n, p: n[1] > 0.9 and p[:, 1].min() > 0.3
    ceiling = lambda n, p: n[1] < -0.9 and p[:, 1].min() > 0.3
    belly = lambda n, p: n[1] < -0.9 and p[:, 1].min() < -1.1 and p[:, 0].min() < 0
    floor = lambda n, p: n[1] > 0.9 and p[:, 1].max() < -1.1 and np.ptp(p[:, 0]) > 0.5
    roof, under = height_of(obj, cabin, ceiling), height_of(obj, hull, belly)
    deck = height_of(obj, cabin, lambda n, p: floor(n, p) and p[:, 0].max() < 2.1)
    hatch, door = ring(*DORSAL), trapdoor()
    counts = [cut_hole(obj, hull, hatch, top), cut_hole(obj, cabin, hatch, ceiling),
              cut_hole(obj, hull, door, belly), cut_hole(obj, cabin, door, floor)]
    assert all(counts), 'a hatch met no skin: %s' % counts

    wood = obj.groups.setdefault(M + 'woodwork', [])
    at = lambda fit, q: fit @ (q[0], q[1], 1.0)
    # the hatch's wall, from the ceiling up to the skin: the gunner's ring, which is as wide, stands on the skin about it
    skin = height_of(obj, hull, lambda n, p: top(n, p) and p[:, 0].min() > 1.0 and p[:, 0].max() < 3.0)
    centre = np.array([DORSAL[0], 0.0])
    for i, a in enumerate(hatch):
        b = hatch[(i + 1) % len(hatch)]
        inward = np.append(centre - (a + b) / 2, 0)[[0, 2, 1]]
        quad(obj, wood, [(a[0], at(roof, a), a[1]), (b[0], at(roof, b), b[1]), (b[0], at(skin, b), b[1]),
                         (a[0], at(skin, a), a[1])], inward)
    # the trapdoor's well, from the skin up to the floor
    centre = np.mean(door, axis=0)
    for i, a in enumerate(door):
        b = door[(i + 1) % len(door)]
        inward = np.append(centre - (a + b) / 2, 0)[[0, 2, 1]]
        quad(obj, wood, [(a[0], at(under, a), a[1]), (b[0], at(under, b), b[1]), (b[0], at(deck, b), b[1]),
                         (a[0], at(deck, a), a[1])], inward)
    # the dorsal gunner's platform, on four legs
    (x0, x1), w, z = PLATFORM
    box(obj, wood, (x0, z - 0.03, -w), (x1, z, w))
    for x in (x0, x1 - 0.04):
        for y in (-w, w - 0.04):
            box(obj, wood, (x, at(deck, (x, y)), y), (x + 0.04, z - 0.03, y + 0.04))
    obj.head.append(MARK)


# --- the hull's layout ------------------------------------------------------------------------------------------------

def nose_arc(objs):
    """How far round the nose a point is, by how far off the centre line: the nose's outline, from above."""
    points = {(0.0, 9.563)}
    for obj in objs:
        for face in obj.groups.get(M + 'hull', []):
            for c in face:
                p = obj.p[c[0] - 1]
                if p[0] >= NOSE - 0.005 and abs(obj.facing(face)[1]) < 0.3:
                    points.add((round(abs(p[2]), 3), round(p[0], 3)))
    points = sorted(points, reverse=True)                       # from the widest, at NOSE, to the centre line
    across = np.array([q[0] for q in points])
    along = np.array([q[1] for q in points])
    arc = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(across), np.diff(along)))))
    return across[::-1].copy(), (along[0] + arc)[::-1].copy()


# Each chart: where its lower left corner is in the texture, in texels from its top left, and what lies there in metres.
G = 8
ROW = [int(round(m * HULL_SCALE)) + G for m in (2.16, 2.16, 1.80, 1.80, 1.46, 1.46, 1.32, 1.32)]
TOPS = np.concatenate(([G], G + np.cumsum(ROW)))
CHARTS = {
    'fore-left': (0, SPLIT, -1.70), 'fore-right': (1, SPLIT, -1.70),
    'aft-left': (2, -9.57, -1.40), 'aft-right': (3, -9.57, -1.40),
    'fore-top': (4, SPLIT, -0.73), 'fore-under': (5, SPLIT, -0.73),
    'aft-top': (6, -9.57, -0.66), 'aft-under': (7, -9.57, -0.66),
}
CROSS = (3200, 3000, 2.2)                         # the faces that stand across the fuselage: their corner, and their width


def chart_of(n, p):
    """The chart that a face lies in, by the way it faces and where it is."""
    end = 'fore' if p[:, 0].mean() > SPLIT else 'aft'
    if abs(n[0]) > 0.75 and p[:, 0].min() < NOSE - 0.01 and p[:, 0].min() > -8.9:
        return 'cross'
    if abs(n[1]) >= 0.6:
        return end + ('-top' if n[1] > 0 else '-under')
    side = n[2] if abs(n[2]) > 0.15 else p[:, 2].mean()
    return end + ('-left' if side > 0 else '-right')


def place(chart, p, arc):
    """A point's texel in its chart."""
    if chart == 'cross':
        x0, y0, w = CROSS
        return x0 + (p[2] + w / 2) * HULL_SCALE, y0 - (p[1] + 1.75) * HULL_SCALE
    row, along0, across0 = CHARTS[chart]
    bottom = TOPS[row] + ROW[row] - G
    if chart.endswith('left') or chart.endswith('right'):
        along = p[0] if p[0] <= NOSE else float(np.interp(abs(p[2]), arc[0], arc[1]))
        return G + (along - along0) * HULL_SCALE, bottom - (p[1] - across0) * HULL_SCALE
    return G + (p[0] - along0) * HULL_SCALE, bottom - (p[2] - across0) * HULL_SCALE


def lay_out(obj, arc):
    for face in obj.groups.get(M + 'hull', []):
        p = np.round(np.array([obj.p[c[0] - 1] for c in face]), 6)      # as they are written, so that a second run agrees
        chart = chart_of(obj.facing(face), p)
        for i, (v, t, n) in enumerate(face):
            x, y = place(chart, p[i], arc)
            assert 0 <= x <= SIZE and 0 <= y <= SIZE, (chart, p[i], x, y)
            face[i] = (v, obj.texture((x / SIZE, 1 - y / SIZE)), n)


# --- the paint --------------------------------------------------------------------------------------------------------

def edges():
    """The fuselage's upper and lower edges, seen from abeam, by station."""
    top = np.array([(-9.6, 0.37), (-8.84, 0.38), (2.01, 0.40), (4.59, 0.41), (5.87, 0.37), (7.64, -0.06), (8.36, -0.17),
                    (8.64, -0.20), (8.84, -0.23), (9.17, -0.29), (10.0, -0.29)])
    bottom = np.array([(-9.6, -0.09), (-8.84, -0.12), (2.01, -1.64), (4.59, -1.68), (5.87, -1.61), (7.67, -1.31),
                       (8.36, -1.21), (8.67, -1.16), (9.18, -1.07), (10.0, -1.0)])
    return top, bottom


def ridge(d, width):
    """A soft ridge about d = 0, as high as 1."""
    return np.exp(-0.5 * (d / width) ** 2)


def paint_hull():
    rng_seed = 1918
    colour = np.empty((SIZE, SIZE, 3), np.float32)
    height = np.zeros((SIZE, SIZE), np.float32)
    shine = np.empty((SIZE, SIZE), np.float32)
    gloss = np.empty((SIZE, SIZE), np.float32)
    cloud = noise((SIZE, SIZE), 60, rng_seed).astype(np.float32)
    mottle = noise((SIZE, SIZE), 14, rng_seed + 1).astype(np.float32)
    weave = noise((SIZE, SIZE), 1.6, rng_seed + 3).astype(np.float32)
    linen = np.array((67.0, 64.0, 50.0), np.float32)            # PC10, as the wings wear it
    ply = np.array((62.0, 59.0, 45.0), np.float32)
    colour[:] = linen
    shine[:] = 25
    gloss[:] = 72
    top, bottom = edges()
    m = 1.0 / HULL_SCALE

    for name, (row, along0, across0) in CHARTS.items():
        y0, h = TOPS[row], ROW[row] - G
        ys, xs = np.mgrid[y0 - G // 2:y0 + h + G // 2, 0:SIZE]
        along = (along0 + (xs - G + 0.5) * m).astype(np.float32)
        across = (across0 + (y0 + h - ys - 0.5) * m).astype(np.float32)
        area = (slice(y0 - G // 2, y0 + h + G // 2), slice(0, SIZE))
        side = name.endswith('left') or name.endswith('right')
        wooden = np.clip((along - PLY) / 0.01, 0, 1)             # plywood forward, linen aft
        # the clouding by where a place is on the fuselage, not in the picture, so that it runs on across the charts
        face = {'left': 0, 'right': 0, 'top': 700, 'under': 1400}[name.split('-')[1]]
        here = (np.clip(((across + 2.0) * 148).astype(int) + face, 0, SIZE - 1),
                np.clip(((along + 10.0) * 148).astype(int), 0, SIZE - 1))
        calm = 0.4 if name.split('-')[1] == 'under' else 1.0       # in the shade the clouding reads as blotches
        tone = 1 + calm * (0.045 * cloud[here] + 0.03 * mottle[here])
        c = (linen[None, None] * (1 - wooden[..., None]) + ply[None, None] * wooden[..., None]) * tone[..., None]
        z = 0.03 * weave[area] * (1 - wooden)
        s = 25 + 9 * wooden + 2.5 * cloud[here]
        g = 72 + 30 * wooden
        fabric = 1 - wooden

        # the frames under the linen, and the plywood's seams
        d = np.abs((along + 8.84 + 0.31) % 0.62 - 0.31) + 9.0 * ((along > PLY - 0.3) | (along < -8.9))
        z += 0.35 * ridge(d, 0.016) * fabric
        c *= (1 + 0.012 * ridge(d, 0.012) * fabric)[..., None]
        for seam in (PLY, 7.64, 8.36):
            line = ridge(along - seam, 0.004)
            z -= 0.5 * line
            c *= (1 - 0.22 * line)[..., None]
        if side:
            up, low = np.interp(along, top[:, 0], top[:, 1]), np.interp(along, bottom[:, 0], bottom[:, 1])
            for edge, sign in ((up, -1), (low, 1)):              # the longerons, and their tapes
                d = across - (edge + sign * 0.045)
                z += 0.3 * ridge(d, 0.018) * fabric
                c *= (1 + 0.015 * ridge(d, 0.02) * fabric)[..., None]
            for part in (0.36, 0.68):                            # the stringers between them
                d = across - (low + (up - low) * part)
                z += 0.28 * ridge(d, 0.014) * fabric * (along < 2.0)
            grime = np.clip(1 - (across - low) / 0.45, 0, 1) ** 2
            c *= (1 - 0.22 * grime * (0.7 + 0.3 * np.clip(mottle[here], -1, 1)))[..., None]
            x, y, r = ROUNDEL
            d = np.hypot(along - x, across - y)
            for radius, paint in ((r, BLUE), (r * 0.62, WHITE), (r * 0.30, RED)):
                cover = np.clip((radius - d) / (1.5 * m), 0, 1)[..., None]
                worn = (0.72 if paint is WHITE else 1.0) * (0.9 + 0.06 * cloud[area] + 0.04 * mottle[area])
                c = c * (1 - cover) + np.array(paint, np.float32) * worn[..., None] * cover
            g = np.where(d < r, 80, g)
        else:
            half = np.interp(along, [-9.6, -8.84, 2.01, 4.59, 5.87, 7.64, 8.6, 9.6], [0.5, 0.54, 0.65, 0.71, 0.70, 0.58, 0.52, 0.3])
            for sign in (-1, 1):                                 # the longerons
                d = across - sign * (half - 0.045)
                z += 0.3 * ridge(d, 0.018) * fabric
            lace = ridge(across, 0.006) * fabric * (along < 1.5 if name.endswith('top') else along < PLY)
            z -= 0.45 * lace                                     # the seam along the middle, laced
            c *= (1 - 0.18 * lace)[..., None]
            if name.endswith('under'):
                oil = np.clip(0.5 + 0.5 * cloud[here], 0, 1) * np.clip((along + 2.0) / 6.0, 0.25, 1)
                c *= (1 - 0.2 * oil)[..., None]
                s = s + 6 * oil
        colour[area], height[area], shine[area], gloss[area] = c, z, s, g

    # the faces that stand across the fuselage: plain painted plywood
    x0, y0, w = CROSS
    area = (slice(y0 - int(2.3 * HULL_SCALE), y0 + G), slice(x0 - G, min(SIZE, x0 + int(w * HULL_SCALE) + G)))
    colour[area] = ply[None, None] * (1 + 0.07 * cloud[area] + 0.035 * mottle[area])[..., None]
    shine[area], gloss[area] = 34, 102
    shine = np.round(shine / 2) * 2                              # which compresses the better
    shine = shine * (8 / ((1 + 3.25 * gloss / 255) ** 4 + 2)) ** (1 / 2.2)        # a reflectance
    write_material(FOLDER, M, 'hull', colour, height, np.dstack((shine,) * 3), gloss, (1.5, 3.25))
    with open(os.path.join(FOLDER, 'hull.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %shull\n\troughness 1.5\n\tspecularity 3.25\n\tnormalmap %shull_norm\n'
                '\tspecularmap %shull_spec\n}\n' % (M, M, M))


def paint_woodwork():
    """Spruce, varnished: a metre of it, its grain along u."""
    n = 512
    grain = noise((n, n), (1.2, 40), 1915)
    fine = noise((n, n), (0.7, 12), 1916)
    broad = noise((n, n), 40, 1917)
    v = (np.arange(n) + 0.5)[:, None] / n * np.ones((1, n))
    rings = np.sin((v * 46 + 1.6 * grain + 0.6 * broad) * 2 * np.pi)
    tone = 1 + 0.10 * rings * 0.5 + 0.08 * grain + 0.05 * fine + 0.06 * broad
    colour = np.array((92.0, 62.0, 33.0)) * tone[..., None]
    height = 0.25 * rings + 0.2 * grain
    shine = 20 * (1 + 0.08 * grain)          # dull: a brighter one shows the sky in the hatch, like a hole
    shine = shine * (8 / ((1 + 1 * 80 / 255) ** 4 + 2)) ** (1 / 2.2)        # a reflectance
    write_material(FOLDER, M, 'woodwork', colour, height, np.dstack((shine,) * 3), 80, (1.5, 1.0))
    with open(os.path.join(FOLDER, 'woodwork.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %swoodwork\n\troughness 1.5\n\tspecularity 1\n\tnormalmap %swoodwork_norm\n'
                '\tspecularmap %swoodwork_spec\n}\n' % (M, M, M))


def main():
    objs = [Obj(os.path.join(FOLDER, name)) for name in OBJS]
    said = []
    for obj in objs:
        taken = take_fuselage(obj)
        if taken:
            said.append('%d faces of %s to hull' % (taken, os.path.basename(obj.path)))
    airframe = objs[0]
    if MARK not in airframe.head:
        gun_positions(airframe)
        said.append('the gun positions cut')
    arc = nose_arc(objs)
    for obj in objs:
        split(obj, M + 'hull', SPLIT)
        lay_out(obj, arc)
        if obj.write():
            said.append('%s written' % os.path.basename(obj.path))
    for stale in ('texture_glass', 'interior_glass'):
        for end in ('.mat', '.png', '_norm.jpg', '_spec.png'):
            path = os.path.join(FOLDER, stale + end)
            if os.path.exists(path):
                os.remove(path)
    paint_hull()
    paint_woodwork()
    print(', '.join(said) or 'the fuselage is the bomber\'s')


if __name__ == '__main__':
    main()
