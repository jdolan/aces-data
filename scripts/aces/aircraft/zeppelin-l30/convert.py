#!/usr/bin/env python3
"""
Zeppelin L 30 (LZ 62), the R class, built for a night raid: its hull, fins, cars, propellers, its skins and
their normal maps.

The hull takes its proportions from Rasmus.Eist's "Zeppelin" (Sketchfab, CC BY 4.0), its radius sampled
along its length and scaled to the L 30's 198 m by 23.9 m, and is built again here with 24 girders, its
fabric sagging between them and between its frames, every 10 m. The cars are where the R class carried them:
the forward car, its engine astern with a pusher; a wing car amidships to each side, with a pusher each; and
the after car's three engines, one driving a pusher astern of it and two the propellers on outriggers from
the hull's sides. Gunners stand on the bow platform, in the stern and at the forward car's after end, with
the Rumpler's Parabellum. Rudders and elevators turn.

Usage: python3 -I convert.py
Writes target/aces/models/aircraft/zeppelin-l30/ (its OBJs, skins, .mat files and model.cfg), then run
tools/aircraftfu/convert/acocclusion.py zeppelin-l30. aircraft.json is written by hand: it must agree with this script's
places. Needs numpy, scipy and Pillow.
"""
import math, os, shutil, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
AIRCRAFT = os.path.join(DATA, 'target', 'aces', 'models', 'aircraft')
NAME = 'zeppelin-l30'
OUT = os.path.join(AIRCRAFT, NAME)
SRC = os.path.join(DATA, 'src', 'aces', 'aircraft', NAME)    # the gun's and its pillar's shapes, the Rumpler's once
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from acmaps import write_material  # noqa: E402

R = 11.95                   # half the 23.9 m through
STERN = -97.2               # where the hull ends, and the stern gunner's tub begins
GIRDERS = 24
SUB = 4                     # faces across each bay between girders
FRAME = 10.0                # a main frame every this many metres
RNG = np.random.default_rng(1916)

# the hull's radius astern of its parallel part, as Rasmus.Eist's has it (x, r), scaled to the L 30
TAIL = [(-99.0, 0.7), (-97.0, 1.6), (-93.0, 3.6), (-87.0, 5.9), (-81.0, 7.3), (-75.0, 8.5), (-69.0, 9.73),
        (-63.0, 10.29), (-57.0, 10.86), (-51.0, 11.24), (-45.0, 11.62), (-39.0, 11.81), (-33.0, R)]

# the engines' places: (x, angle round the hull from its underside toward port), where their soot streaks
SOOT = [(52.0, 0.0), (-12.0, math.radians(44)), (-12.0, math.radians(-44)), (-66.0, 0.0),
        (-60.0, math.radians(53)), (-60.0, math.radians(-53))]


def radius(x):
    """The hull's radius at x: an elliptical bow, a parallel middle and the tail's taper."""
    x = np.asarray(x, float)
    bow = R * np.power(np.clip(1 - np.power(np.clip((x - 45) / 54.0, 0, 1), 2.3), 0, 1), 1 / 2.3)
    r = np.where(x > 45, bow, R)
    tx, tr = zip(*TAIL)
    return np.where(x < -33, np.interp(x, tx, tr), r)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# ---------------------------------------------------------------------------------------------------
# Meshes

class Mesh:
    """Triangles in the aircraft's axes (x nose, y port, z up), by material; written as ac2obj.py does."""

    def __init__(self):
        self.tris = []

    def tri(self, material, corners):
        """corners: three of (position, uv, normal), turned so that the face fronts the way its normals point."""
        p = np.array([c[0] for c in corners], float)
        face = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(face) < 1e-9:
            return
        if np.dot(face, sum(np.asarray(c[2], float) for c in corners)) < 0:
            corners = [corners[0], corners[2], corners[1]]
        self.tris.append((material, corners))

    def quad(self, material, a, b, c, d):
        self.tri(material, [a, b, c])
        self.tri(material, [a, c, d])

    def write(self, name, comment):
        v, vt, vn, faces = {}, {}, {}, []
        by_material = {}
        for material, corners in self.tris:
            by_material.setdefault(material, []).append(corners)
        for material in sorted(by_material):
            faces.append('usemtl ' + (material if '/' in material else 'aircraft/%s/%s' % (NAME, material)))
            for corners in by_material[material]:
                corner = []
                # y up, as our OBJs are (v X Z Y), the face's order turned back in the mirrored axes
                for p, uv, n in (corners[0], corners[2], corners[1]):
                    n = unit(np.asarray(n, float))
                    a = v.setdefault('%.4f %.4f %.4f' % (p[0], p[2], p[1]), len(v) + 1)
                    b = vt.setdefault('%.5f %.5f' % tuple(uv), len(vt) + 1)
                    d = vn.setdefault('%.4f %.4f %.4f' % (n[0], n[2], n[1]), len(vn) + 1)
                    corner.append('%d/%d/%d' % (a, b, d))
                faces.append('f ' + ' '.join(corner))
        text = ['# ' + comment] + ['v ' + k for k in v] + ['vt ' + k for k in vt] + ['vn ' + k for k in vn] + faces
        with open(os.path.join(OUT, name + '.obj'), 'w') as f:
            f.write('\n'.join(t.replace('-0.0000 ', '0.0000 ') for t in text) + '\n')
        print('%s: %d triangles' % (name, len(self.tris)))


def grid(mesh, material, P, UV, N):
    """A surface from grids of positions, UVs and normals, (i, j, 3)."""
    for i in range(P.shape[0] - 1):
        for j in range(P.shape[1] - 1):
            corners = [(P[k], UV[k], N[k]) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            mesh.quad(material, *corners)


def grid_normals(P, outward):
    """A grid's normals, from its tangents, turned to agree with `outward`; where a grid closes to a point,
    `outward` itself."""
    n = np.cross(np.gradient(P, axis=0), np.gradient(P, axis=1))
    flat = np.linalg.norm(n, axis=-1) < 1e-9
    n = unit(n)
    n[flat] = unit(outward)[flat]
    flip = np.sum(n * outward, axis=-1) < 0
    n[flip] = -n[flip]
    return n


ROD, WIRE, TILE = 'aircraft/common/casting', 'aircraft/common/gunsteel', 0.25     # the shared metals, and their tile in metres


def cylinder(mesh, material, a, b, r, sides=8, fair=1.0):
    """A rod from a to b, capped, the shared metal's tile wrapped about it and run along it. A faired strut is
    `fair` times as deep fore and aft as it is thick."""
    if material == 'metal':
        material = WIRE if r <= 0.05 else ROD
    a, b = np.array(a, float), np.array(b, float)
    d = unit(b - a)
    u = unit(np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)))
    w = np.cross(d, u)
    angles = np.linspace(0, 2 * math.pi, sides + 1)
    ring = [math.cos(t) * u + math.sin(t) * w for t in angles]
    rim = ring
    if fair != 1.0:
        u = unit(np.array((1.0, 0, 0)) - d[0] * d)
        w = np.cross(d, u)
        rim = [fair * math.cos(t) * u + math.sin(t) * w for t in angles]
        ring = [unit(math.cos(t) * u / fair + math.sin(t) * w) for t in angles]
    round_ = max(1, round(2 * math.pi * r / TILE))
    along = float(np.linalg.norm(b - a)) / TILE
    cap = [(0.5 + r / TILE * math.cos(t), 0.5 + r / TILE * math.sin(t)) for t in angles]
    for i in range(sides):
        n0, n1, p0, p1 = ring[i], ring[i + 1], r * rim[i], r * rim[i + 1]
        u0, u1 = round_ * i / sides, round_ * (i + 1) / sides
        mesh.quad(material, (a + p0, (u0, 0.0), n0), (b + p0, (u0, along), n0), (b + p1, (u1, along), n1),
                  (a + p1, (u1, 0.0), n1))
        mesh.tri(material, [(a, (0.5, 0.5), -d), (a + p1, cap[i + 1], -d), (a + p0, cap[i], -d)])
        mesh.tri(material, [(b, (0.5, 0.5), d), (b + p0, cap[i], d), (b + p1, cap[i + 1], d)])


def box(mesh, material, lo, hi, tile=TILE):
    """A box, the material's tile laid flat on each face."""
    if material == 'metal':
        material = ROD
    lo, hi = np.array(lo, float), np.array(hi, float)
    for axis in range(3):
        for side, sign in ((0, -1.0), (1, 1.0)):
            u, v = [k for k in range(3) if k != axis]
            n = np.zeros(3)
            n[axis] = sign
            pts = []
            for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = np.zeros(3)
                p[axis] = (lo, hi)[side][axis]
                p[u] = (lo, hi)[du][u]
                p[v] = (lo, hi)[dv][v]
                pts.append((p, (p[u] / tile, p[v] / tile), n))
            mesh.quad(material, *pts)


# ---------------------------------------------------------------------------------------------------
# The hull

def sag(x):
    """How deep the fabric sags between girders, as a share of the radius: shallow at the frames. The cover was
    taut, its facets nearly flat: a deeper hollow shadows itself in lens shapes where the sun grazes it."""
    bay = ((np.asarray(x) + 99.0) / FRAME) % 1.0
    return 0.002 + 0.004 * np.sin(math.pi * bay)


def hull_point(x, k, s):
    """The hull at x, in the bay after girder k (round from the underside toward port), s across it."""
    r = radius(x)
    a0, a1 = 2 * math.pi * k / GIRDERS, 2 * math.pi * (k + 1) / GIRDERS
    y = r * ((1 - s) * math.sin(a0) + s * math.sin(a1))
    z = -r * ((1 - s) * math.cos(a0) + s * math.cos(a1))
    d = np.hypot(y, z)
    deep = sag(x) * r * np.sin(math.pi * s)
    scale = np.where(d > 1e-9, (d - deep) / np.maximum(d, 1e-9), 1.0)
    return np.stack([x, y * scale, z * scale], axis=-1)


BAYS = 20                   # the bays between main frames, from the stern
BLACK = 8                   # the bays between girders, up either side from the keel, that the black livery dopes: to 120 degrees
PW, PH, COLS, ROWS = 1024, 256, 2, 8     # a panel of the fabrics' atlases, 10 m by a bay between girders, and their grid
TABLE = np.random.default_rng(30).integers(0, 1 << 16, (BAYS, GIRDERS))
TONES = [int(t) for t in np.random.default_rng(62).permutation(np.arange(BAYS) % 4)]
for _b in range(1, BAYS):   # no two rings alike side by side
    if TONES[_b] == TONES[_b - 1]:
        TONES[_b] = (TONES[_b] + 1 + (_b % 2)) % 4
# the crosses and the number: three bays along and three round, on each side (port, starboard)
MARK_X, MARK_BAY, MARK_K = 51.0, 15, (5, 16)


def atlas_uv(b, k, U, S):
    """Where a panel of the hull (bay b along, k round; U along it from its after frame, S across it) lies on the
    fabrics' atlas: each ring of panels is one of four tones, as each was doped apart, and each panel one of that
    tone's four, turned either way."""
    h = int(TABLE[b, k])
    idx = TONES[b] * 4 + h % 4
    u = 1 - U if (h >> 2) & 1 else U
    s = 1 - S if (h >> 3) & 1 else S
    mu, mv = 1.5 / PW, 1.5 / PH
    return np.stack([(idx % COLS + mu + u * (1 - 2 * mu)) / COLS, (idx // COLS + mv + s * (1 - 2 * mv)) / ROWS], -1)


def marked(b, k):
    """The side (0 port, 1 starboard) whose markings the panel is under, or None."""
    for side, k0 in enumerate(MARK_K):
        if MARK_BAY <= b < MARK_BAY + 3 and k0 <= k < k0 + 3:
            return side
    return None


def hull(mesh):
    xs = np.unique(np.concatenate([np.arange(-99, 99.01, 1.25), np.arange(84, 99.01, 0.5), [0.0, STERN]]))
    xs = xs[xs >= STERN]
    for k in range(GIRDERS):
        s = np.linspace(0, 1, SUB + 1)
        X = np.repeat(xs[:, None], len(s), 1)
        S = np.repeat(s[None, :], len(xs), 0)
        P = hull_point(X, k, S)
        mid = 2 * math.pi * (k + S) / GIRDERS
        lean = np.where(X > 45, (X - 45) / 30.0, np.where(X < -33, (X + 33) / 150.0, 0.0))
        outward = unit(np.stack([lean, np.sin(mid), -np.cos(mid)], -1))
        N = grid_normals(P, outward)
        for b in range(BAYS):
            x0 = -99.0 + 10.0 * b
            rows = np.where((xs >= x0 - 1e-6) & (xs <= x0 + 10.0 + 1e-6))[0]
            if len(rows) < 2:
                continue
            U = np.clip((X[rows] - x0) / 10.0, 0, 1)
            side = marked(b, k)
            if side is None:
                material = 'hull_lower' if min(k, GIRDERS - 1 - k) < BLACK else 'hull'
                UV = atlas_uv(b, k, U, S[rows])
            else:
                material = 'markings'
                UV = np.stack([(X[rows] - MARK_X) / 30.0, (side + (k - MARK_K[side] + S[rows]) / 3.0) / 2.0], -1)
            grid(mesh, material, P[rows], UV, N[rows])
    # the stern's end, closed
    astern = np.array((-1.0, 0.0, 0.0))
    for k in range(GIRDERS):
        s = np.linspace(0, 1, SUB + 1)
        rim = hull_point(np.full(len(s), STERN), k, s)
        for i in range(SUB):
            mesh.tri(ROD, [((STERN, 0.0, 0.0), (0.5, 0.5), astern), (rim[i], tuple(0.5 + rim[i][1:] / TILE), astern),
                           (rim[i + 1], tuple(0.5 + rim[i + 1][1:] / TILE), astern)])


# ---------------------------------------------------------------------------------------------------
# The fins

HINGE = -89.0
FINS = (('rudder', math.pi), ('rudder-2', 0.0), ('elevator', math.pi / 2), ('elevator-2', -math.pi / 2))


def fin_outer(x):
    """The fin's outer edge: the leading edge's sweep, the tip, and the control surface's rounded corner."""
    return np.interp(x, [-97.0, -96.5, -95.5, -93.0, -89.0, -79.0, -72.0, -66.0, -60.0],
                     [2.0, 8.5, 11.2, 12.45, 12.5, 12.5, 11.6, 10.6, float(radius(-60.0))])


def fin(mesh, angle, x_from, x_to):
    """A fin's part between x_from and x_to, standing out at the angle from the underside toward port."""
    out = np.array((0.0, math.sin(angle), -math.cos(angle)))
    side = np.array((0.0, math.cos(angle), math.sin(angle)))
    xs = np.unique(np.concatenate([np.linspace(x_from, x_to, 16), [-96.5, -95.5, -93.0]]))
    xs = xs[(xs >= x_from) & (xs <= x_to)]
    inner = radius(xs) - 0.3
    outer = np.maximum(fin_outer(xs), inner + 0.05)
    s = np.linspace(0, 1, 7)
    D = inner[:, None] + (outer - inner)[:, None] * s[None, :]
    thick = 0.22 - 0.17 * s
    X = np.repeat(xs[:, None], len(s), 1)

    def at(x, d, t):
        return np.array((x, 0.0, 0.0)) + d * out + t * side

    def uv(x, d):
        return ((x + 97.0) / 37.0, d / 13.0)

    for sign in (1.0, -1.0):
        P = np.array([[at(X[i, j], D[i, j], sign * thick[j]) for j in range(len(s))] for i in range(len(xs))])
        N = np.broadcast_to(sign * side, P.shape)
        UV = np.stack([(X + 97.0) / 37.0, D / 13.0], -1)
        grid(mesh, 'fins', P, UV, N)
    # the outer edge, and the ends
    t = thick[-1]
    for i in range(len(xs) - 1):
        x0, x1, o0, o1 = xs[i], xs[i + 1], outer[i], outer[i + 1]
        mesh.quad('fins', (at(x0, o0, t), uv(x0, o0), out), (at(x1, o1, t), uv(x1, o1), out),
                  (at(x1, o1, -t), uv(x1, o1), out), (at(x0, o0, -t), uv(x0, o0), out))
    for i, n in ((0, np.array((-1.0, 0, 0))), (len(xs) - 1, np.array((1.0, 0, 0)))):
        x = xs[i]
        for j in range(len(s) - 1):
            d0, d1 = D[i, j], D[i, j + 1]
            mesh.quad('fins', (at(x, d0, thick[j]), uv(x, d0), n), (at(x, d1, thick[j + 1]), uv(x, d1), n),
                      (at(x, d1, -thick[j + 1]), uv(x, d1), n), (at(x, d0, -thick[j]), uv(x, d0), n))


def bracing(mesh):
    """The wires from the fins to the hull."""
    for _, angle in FINS:
        out = np.array((0.0, math.sin(angle), -math.cos(angle)))
        for tip_x, root_x, turn in ((-78, -64, 0.5), (-87, -84, -0.5), (-78, -64, -0.5), (-87, -84, 0.5)):
            a = angle + turn
            inside = float(radius(root_x)) - 0.25              # within the fabric, which lies inside the girders' circle
            root = np.array((root_x, inside * math.sin(a), -inside * math.cos(a)))
            cylinder(mesh, 'metal', np.array((tip_x, 0.0, 0.0)) + 12.2 * out, root, 0.02, 4)


# ---------------------------------------------------------------------------------------------------
# The cars

# name: (centre, length, width, height, its chart of the cars' skin)
CARS = {
    'forward': ((58.0, 0.0, -15.4), 13.5, 3.0, 2.9, 'forward'),
    'after': ((-59.0, 0.0, -14.4), 12.0, 3.0, 2.9, 'after'),
    # the wing cars hang close under the flanks, as L 30's picture has them: their propellers just clear of the cloth
    'port': ((-9.0, 10.2, -11.3), 7.0, 2.1, 2.3, 'wing'),
    'starboard': ((-9.0, -10.2, -11.3), 7.0, 2.1, 2.3, 'wing'),
}
# The cars' skin, 2048 square, at some 150 texels a metre: a chart to each car, from its keel (the chart's foot) up one
# side to the middle of its roof, which both its sides wear. name: (left, top, width, height in texels; the car's
# length and half its girth in metres; where its windows are along it, from its stern, or None)
SHEET = 2048
CHARTS = {
    'forward': (8, 8, 2025, 700, 13.5, 4.7, (0.42, 0.93)),
    'after': (8, 716, 1800, 700, 12.0, 4.7, (0.35, 0.65)),
    'wing': (8, 1424, 1050, 525, 7.0, 3.5, (0.52, 0.60)),
    'gearbox': (1100, 1424, 330, 210, 2.2, 1.4, None),
    'tub': (1500, 1424, 300, 200, 2.0, 1.3, None),
}


def chart_uv(chart, along, up):
    """The cars' skin at `along` a chart from its stern, 0 to 1, and `up` it from the keel to the roof's middle."""
    x0, y0, w, h = CHARTS[chart][:4]
    return np.stack([(x0 + along * w) / SHEET, 1 - (y0 + (1 - up) * h) / SHEET], -1)


# the outriggers' gearboxes, which their propellers turn on
GEARBOXES = [(-60.0, 11.1, -8.05), (-60.0, -11.1, -8.05)]


# the columns of a car's hull, of 32 from its stern, between which its windows are open
WINDOWS = {'forward': (14, 32), 'after': (11, 21), 'wing': (16, 20)}


ALUMINIUM, BRASS, BLACK_RUBBER = 'aircraft/common/aluminium', 'aircraft/common/brass', 'aircraft/common/rubber'
CABIN_FLOOR = CARS['forward'][0][2] - 1.0             # the control cabin's floor
CABIN_WALL = 14                                       # the column of the forward car at which its bulkhead stands


def taper(t, chart, nose=2.6, tail=1.7):
    """How wide and how high a car is at t along it (-1 its stern, 1 its bow), as shares of its beam and depth. As at
    Brussels the stern draws in evenly, from before the middle, to a flat oval plate about the shaft: no neck."""
    t = np.asarray(t, float)
    f = np.where(t > 0, np.power(np.clip(1 - np.abs(t) ** nose, 0, 1), 1 / nose),
                 np.power(np.clip(1 - np.abs(t) ** tail, 0, 1), 1 / tail))
    if chart == 'gearbox':
        return np.maximum(f, 0.14), np.maximum(f, 0.14)
    g = 1 - np.clip((-t - 0.15) / 0.85, 0, 1) ** 1.7
    blunt = np.power(np.clip(1 - np.abs(t) ** 3.5, 0, 1), 1 / 3.5)
    fw = np.where(t > 0, np.maximum(blunt, 0.10), 0.42 + 0.58 * g)
    if chart == 'wing':                                   # the wing car's front is a flat bulkhead, as at Brussels
        bluff = np.power(np.clip(1 - np.abs(t) ** 8, 0, 1), 1 / 8)
        return np.where(t > 0, np.maximum(bluff, 0.8), fw), np.where(t > 0, np.maximum(bluff, 0.8), 0.55 + 0.45 * g)
    # the control cabin's bow keeps its height, so that its windows stay level with the commander's eye
    fh = np.where(t > 0, np.maximum(f, 0.85 if chart == 'forward' else 0.5), 0.55 + 0.45 * g)
    return fw, fh


def cabin_uv(x, z=None, rel=None, band='wall'):
    """The control cabin's inside, on its own sheet, which repeats every metre along the car: its wall by height from
    the floor to the roof's crown, its floor across the car, its roof from the windows' heads to the crown."""
    if band == 'wall':
        v = 0.42 * np.clip((z - CABIN_FLOOR) / 2.5, 0.01, 0.99)
    elif band == 'floor':
        v = 0.44 + 0.26 * np.clip(rel, 0.02, 0.98)
    else:
        v = 0.72 + 0.28 * np.clip(rel, 0.02, 0.98)
    return np.stack([np.asarray(x, float) + 0.0, v + 0 * np.asarray(x, float)], -1)


def lofted(mesh, material, centre, length, width, height, chart):
    """A car's hull, as L 30's own at Brussels: slab sides and a flat floor with a round bilge, an arched roof, a
    blunt bow, and a stern drawn in to a flat plate about the propeller's shaft. A gearbox is a plain egg."""
    t = np.linspace(-1, 1, 33)
    a = np.linspace(0, 2 * math.pi, 33)
    fw, fh = taper(t, chart)
    ex = np.full(len(a), 3.0) if chart == 'gearbox' else np.where(np.cos(a) > 0, 6.0, 3.0)   # the floor and bilge; the roof
    cy = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / ex)
    cz = -np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / ex)
    X = centre[0] + t[:, None] * length / 2 + 0 * a[None, :]
    Y = centre[1] + fw[:, None] * width / 2 * cy[None, :]
    Z = centre[2] + fh[:, None] * height / 2 * cz[None, :]
    P = np.stack([X, Y, Z], -1)
    outward = unit(np.stack([0.6 * t[:, None] ** 5 + 0 * X, (Y - centre[1]) / width, (Z - centre[2]) / height], -1))
    N = grid_normals(P, outward)
    UV = chart_uv(chart, (t[:, None] + 1) / 2 + 0 * X, 1 - np.abs(a[None, :] - math.pi) / math.pi + 0 * X)
    if chart in WINDOWS:
        # the windows are open bays between duralumin posts, and the hull has an inside to be seen through them; the
        # control cabin's run round its bow
        i0, i1 = WINDOWS[chart]
        up = 1 - np.abs((a[:-1] + a[1:]) / 2 - math.pi) / math.pi
        band = (up > 0.5625) & (up < 0.75)
        cabin = chart == 'forward'
        rel = 1 - np.abs(a - math.pi) / (0.25 * math.pi)             # up the roof, from the windows' heads to its crown
        for i in range(len(t) - 1):
            for j in range(len(a) - 1):
                if i0 <= i < i1 and band[j]:
                    continue
                ks = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
                mesh.quad(material, *[(P[k], UV[k], N[k]) for k in ks])
                if not cabin:
                    mesh.quad(material, *[(P[k], UV[k], -N[k]) for k in ks])
                elif i >= CABIN_WALL:
                    # the cabin's own inside: a lining below the sill, the roof's cloth on its arches above
                    if up[j] > 0.75:
                        uv = {k: cabin_uv(P[k][0], rel=rel[k[1]], band='roof') for k in ks}
                    else:
                        uv = {k: cabin_uv(P[k][0], z=P[k][2]) for k in ks}
                    mesh.quad('cabin', *[(P[k], uv[k], -N[k]) for k in ks])
        for j0 in (np.flatnonzero(band & (a[:-1] < math.pi)), np.flatnonzero(band & (a[:-1] > math.pi))):
            lo, hi = j0[0], j0[-1] + 1
            for i in range(i0, min(i1, len(t) - 1) + 1, 2):
                cylinder(mesh, ALUMINIUM, P[i, lo], P[i, hi], 0.022, 6)
            for i in range(i0, min(i1, len(t) - 1)):                 # the sill's rail and the head's
                for j in (lo, hi):
                    cylinder(mesh, ALUMINIUM, P[i, j], P[i + 1, j], 0.022, 6)
        if cabin:
            # its floor, from wall to wall, and the bulkhead behind the commander, with the radio room's door in it
            port = []
            for i in range(CABIN_WALL, len(t)):
                j = int(np.flatnonzero(P[i, :9, 2] <= CABIN_FLOOR)[-1])
                w = (CABIN_FLOOR - P[i, j, 2]) / (P[i, j + 1, 2] - P[i, j, 2])
                port.append((P[i, j, 0], P[i, j, 1] + w * (P[i, j + 1, 1] - P[i, j, 1])))
            upward = np.array((0.0, 0.0, 1.0))
            for (x0, y0), (x1, y1) in zip(port, port[1:]):
                mesh.quad('cabin', *[((x, y, CABIN_FLOOR), cabin_uv(x, rel=0.5 + y / 3.0, band='floor'), upward)
                                     for x, y in ((x0, -y0), (x1, -y1), (x1, y1), (x0, y0))])
            ahead = np.array((1.0, 0.0, 0.0))
            mid = np.array((X[CABIN_WALL, 0] + 0.01, centre[1], centre[2]))
            for j in range(len(a) - 1):
                q = [P[CABIN_WALL, j] + 0.01 * ahead, P[CABIN_WALL, j + 1] + 0.01 * ahead]
                mesh.tri('cabin', [(k, cabin_uv(0.5 + k[1] / 2.0, z=k[2]), ahead) for k in (mid, q[0], q[1])])
    else:
        grid(mesh, material, P, UV, N)
    for end, sign in ((0, -1.0), (len(t) - 1, 1.0)):
        mid = np.array((X[end, 0], centre[1], centre[2]))
        normal = np.array((sign, 0.0, 0.0))
        for j in range(len(a) - 1):
            for n in (normal, -normal) if chart in WINDOWS and not (chart == 'forward' and end == 0) else (normal,):
                mesh.tri(material, [(mid, tuple(chart_uv(chart, (sign + 1) / 2, 0.3)), n), (P[end, j], UV[end, j], n),
                                    (P[end, j + 1], UV[end, j + 1], n)])


def roof(name, x):
    """The height of a car's roof at x, as lofted() draws it."""
    (cx, _, cz), length, _, height, chart = CARS[name]
    return cz + height / 2 * float(taper(2 * (x - cx) / length, chart)[1])


def strut(mesh, foot, head, r, fair):
    """A faired strut from a car to within the hull."""
    cylinder(mesh, 'metal', foot, hull_at(*head), r, 10, fair)


HATCH = -62.0              # the after car's gunner's hatch


def hatch(mesh):
    """The coaming about the hatch in the after car's roof."""
    z = roof('after', HATCH)
    a = np.linspace(0, 2 * math.pi, 17)
    ring = [np.array((HATCH + 0.55 * math.cos(t), 0.55 * math.sin(t), z + 0.14)) for t in a]
    for p, q in zip(ring, ring[1:]):
        cylinder(mesh, 'metal', p, q, 0.07, 6)
    for p in ring[::4]:
        cylinder(mesh, 'metal', p, p - (0, 0, 0.35), 0.04, 4)


def hull_at(x, y, z, inset=0.3):
    """The point of the hull at x nearest, round it, to (y, z)."""
    a = math.atan2(y, -z)
    r = float(radius(x)) - inset
    return np.array((x, r * math.sin(a), -r * math.cos(a)))


def cars(mesh):
    for name, (c, length, width, height, chart) in CARS.items():
        lofted(mesh, 'cars', c, length, width, height, chart)
        cx, cy, cz = c
        # the struts up to the hull from within the roof, and a wire crossing each pair
        for dx in (-0.3 * length, 0.3 * length):
            top = roof(name, cx + dx)
            for dy in (-0.22 * width, 0.22 * width):
                strut(mesh, (cx + dx, cy + dy, top + 0.02), (cx + dx * 1.15, cy + 3.2 * dy, top), 0.04, 2.2)
            cylinder(mesh, 'metal', (cx + dx, cy - 0.25 * width, top + 0.02),
                     hull_at(cx - dx, cy + 0.6 * width, cz), 0.035, 4)
        # the exhaust: a fat open sleeve slung low on the side by two straps, a stub from the engine into it
        ex = cx - (0.30 if name == 'forward' else 0.05) * length
        for side in ((-1,) if name == 'forward' else (-1, 1)):
            wall = width / 2 * float(taper(2 * (ex - cx) / length, chart)[0])
            y, z = cy + side * (wall + 0.24), cz - 0.2 * height
            cylinder(mesh, ROD, (ex - 1.2, y, z), (ex + 1.2, y, z), 0.16, 12)
            for end, d in ((ex - 1.2, -1), (ex + 1.2, 1)):
                cylinder(mesh, BLACK_RUBBER, (end, y, z), (end + 0.004 * d, y, z), 0.135, 12)
            cylinder(mesh, ROD, (ex + 0.3, cy + side * (wall - 0.05), z + 0.3), (ex + 0.3, y, z), 0.09)
            for dx in (-0.7, 0.8):
                for k in range(8):
                    a0, a1 = math.pi * (k / 8 - 0.5) * side, math.pi * ((k + 1) / 8 - 0.5) * side
                    cylinder(mesh, WIRE, (ex + dx, y + 0.17 * math.sin(a0), z - 0.17 * math.cos(a0)),
                             (ex + dx, y + 0.17 * math.sin(a1), z - 0.17 * math.cos(a1)), 0.015, 4)
                cylinder(mesh, WIRE, (ex + dx, y + side * 0.17, z), (ex + dx, cy + side * wall, z + 0.75), 0.015, 4)
        # a radiator over each engine: a honeycomb core in a frame, on two legs
        rx = cx + (0.28 * length if name != 'forward' else -0.22 * length)
        z0 = roof(name, rx) + 0.12
        box(mesh, 'aircraft/common/radiator', (rx - 0.06, cy - 0.5, z0 + 0.05), (rx + 0.06, cy + 0.5, z0 + 0.6), 0.098)
        for lo, hi in (((-0.55, 0.0), (0.55, 0.05)), ((-0.55, 0.6), (0.55, 0.65)), ((-0.55, 0.0), (-0.5, 0.65)),
                       ((0.5, 0.0), (0.55, 0.65))):
            box(mesh, WIRE, (rx - 0.08, cy + lo[0], z0 + lo[1]), (rx + 0.08, cy + hi[0], z0 + hi[1]))
        for dy in (-0.35, 0.35):
            cylinder(mesh, 'metal', (rx, cy + dy, z0 + 0.03), (rx, cy + dy, z0 - 0.45), 0.05, 6)
    # the control cabin's fittings: the rudder wheel at the bow and the elevator wheel to port, each on its pedestal;
    # the compass beside the helmsman; the engine telegraphs to starboard; the board of instruments under the bow's
    # windows; the chart table against the bulkhead
    (cx, cy, cz), length = CARS['forward'][0], CARS['forward'][1]
    floor = CABIN_FLOOR
    X_, Y_, Z_ = np.array((1.0, 0, 0)), np.array((0.0, 1.0, 0)), np.array((0.0, 0, 1.0))
    for hub, e in ((np.array((cx + 0.36 * length, 0.0, floor + 1.05)), Y_), (np.array((cx + 0.22 * length, 1.0, floor + 1.05)), X_)):
        cylinder(mesh, ROD, (hub[0], hub[1], floor), hub, 0.045, 8)
        for k in range(28):
            a0, a1 = 2 * math.pi * k / 28, 2 * math.pi * (k + 1) / 28
            cylinder(mesh, 'wood', hub + 0.30 * (math.cos(a0) * e + math.sin(a0) * Z_),
                     hub + 0.30 * (math.cos(a1) * e + math.sin(a1) * Z_), 0.02, 6)
        for k in range(4):
            a0 = math.pi * k / 4
            cylinder(mesh, BRASS, hub - 0.30 * (math.cos(a0) * e + math.sin(a0) * Z_),
                     hub + 0.30 * (math.cos(a0) * e + math.sin(a0) * Z_), 0.009, 4)
        cylinder(mesh, BRASS, hub - 0.04 * np.cross(e, Z_), hub + 0.04 * np.cross(e, Z_), 0.045, 8)
    # the compass: a brass bowl on its pedestal, its card black under the glass
    bowl = np.array((cx + 0.33 * length, -0.45, floor + 0.95))
    cylinder(mesh, ROD, (bowl[0], bowl[1], floor), bowl, 0.035, 8)
    cylinder(mesh, BRASS, bowl, bowl + 0.09 * Z_, 0.11, 12)
    cylinder(mesh, BLACK_RUBBER, bowl + 0.09 * Z_, bowl + 0.093 * Z_, 0.095, 12)
    # the engine telegraphs: a brass drum on a pedestal, its face to the commander, its handle up
    for x in (cx + 0.16 * length, cx + 0.22 * length):
        head = np.array((x, -1.05, floor + 1.05))
        cylinder(mesh, ROD, (x, -1.05, floor), head, 0.035, 8)
        cylinder(mesh, ROD, head - 0.05 * Y_, head + 0.05 * Y_, 0.13, 16)
        cylinder(mesh, 'aircraft/common/enamel', head + 0.05 * Y_, head + 0.053 * Y_, 0.11, 14)
        cylinder(mesh, BRASS, head, head + 0.24 * unit(Z_ + 0.4 * X_), 0.012, 5)
    # the board: altimeter, variometer, inclinometer and the gas cells' thermometers, brass-rimmed, facing aft
    bx = cx + 0.40 * length
    box(mesh, 'wood', (bx, 0.25, floor + 0.98), (bx + 0.03, 1.3, floor + 1.45), 1.0)
    for y, z, r in ((0.45, 1.3, 0.11), (0.75, 1.3, 0.11), (1.08, 1.29, 0.13), (0.42, 1.08, 0.065), (0.62, 1.08, 0.065),
                    (0.82, 1.08, 0.065), (1.02, 1.08, 0.065)):
        dial = np.array((bx, y, floor + z))
        cylinder(mesh, BRASS, dial, dial - 0.02 * X_, r, 12)
        cylinder(mesh, 'aircraft/common/enamel', dial - 0.02 * X_, dial - 0.022 * X_, 0.82 * r, 12)
    # the chart table, on two legs
    tx = float(cx - 0.125 * length) + 0.05
    box(mesh, 'wood', (tx, -1.25, floor + 0.86), (tx + 1.0, -0.45, floor + 0.9), 1.0)
    for x in (tx + 0.08, tx + 0.92):
        cylinder(mesh, ROD, (x, -0.52, floor), (x, -0.52, floor + 0.86), 0.025, 6)
    # the propellers' shafts astern of the cars
    for x0, x1, y, z in ((51.6, 50.4, 0.0, -15.4), (-12.3, -13.0, 10.2, -11.3), (-12.3, -13.0, -10.2, -11.3),
                         (-64.8, -66.2, 0.0, -14.4)):
        cylinder(mesh, 'metal', (x0, y, z), (x1, y, z), 0.16)
    # the outriggers: a gearbox on struts from the hull's side, and its shaft from the after car
    for gx, gy, gz in GEARBOXES:
        side = 1 if gy > 0 else -1
        lofted(mesh, 'cars', (gx, gy, gz), 2.2, 0.9, 0.9, 'gearbox')
        for dx, dz in ((-3.0, 1.5), (3.0, 1.5), (-2.0, -3.0), (2.0, -3.0)):
            strut(mesh, (gx, gy, gz), (gx + dx, gy, gz + dz), 0.09, 2.5)
        cylinder(mesh, 'metal', (gx + 0.5, gy - side * 0.4, gz), (-56.0, side * 1.3, -13.9), 0.09)
        cylinder(mesh, 'metal', (gx, gy, gz), (gx - 1.45, gy, gz), 0.14)


def platforms(mesh):
    """The bow gunner's platform and its rail, the stern gunner's cockpit, and the after car's hatch. The R class's
    keel ran inside the hull, so nothing hangs below it."""
    hatch(mesh)
    # the bow platform: a boarded deck laid along the hull's back, a skirt to the cloth, and a light rail of two bars
    xs = np.linspace(68.2, 72.0, 6)
    zs = np.array([float(radius(x)) + 0.03 for x in xs])
    upward = np.array((0.0, 0.0, 1.0))
    for (x0, z0), (x1, z1) in zip(zip(xs, zs), zip(xs[1:], zs[1:])):
        mesh.quad('cabin', *[((x, y, z), cabin_uv(x, rel=0.5 + y / 3.0, band='floor'), upward)
                             for x, y, z in ((x0, -1.4, z0), (x1, -1.4, z1), (x1, 1.4, z1), (x0, 1.4, z0))])
        for y in (-1.4, 1.4):
            n = np.array((0.0, np.sign(y), 0.0))
            mesh.quad('cabin', *[((x, y, z), cabin_uv(x, rel=r_, band='floor'), n)
                                 for x, z, r_ in ((x0, z0 - 0.3, 0.2), (x1, z1 - 0.3, 0.2), (x1, z1, 0.3), (x0, z0, 0.3))])
        for y in (-1.3, 1.3):
            for h in (0.5, 0.95):
                cylinder(mesh, ALUMINIUM, (x0, y, z0 + h), (x1, y, z1 + h), 0.022, 6)
    for x, z, n in ((xs[0], zs[0], -1.0), (xs[-1], zs[-1], 1.0)):
        n = np.array((n, 0.0, 0.0))
        mesh.quad('cabin', *[((x, y, zz), cabin_uv(y, rel=r_, band='floor'), n)
                             for y, zz, r_ in ((-1.4, z - 0.3, 0.2), (1.4, z - 0.3, 0.2), (1.4, z, 0.3), (-1.4, z, 0.3))])
        for h in (0.5, 0.95):
            cylinder(mesh, ALUMINIUM, (x, -1.3, z + h), (x, 1.3, z + h), 0.022, 6)
    for x, z in zip(xs[::5].tolist() + [xs[2], xs[3]], zs[::5].tolist() + [zs[2], zs[3]]):
        for y in (-1.3, 1.3):
            cylinder(mesh, ALUMINIUM, (x, y, z), (x, y, z + 0.95), 0.025, 6)
    # the stern cockpit, a tub open to the sky at the tail's point
    for i in range(20):
        a0, a1 = 2 * math.pi * i / 20, 2 * math.pi * (i + 1) / 20
        for r, sign in ((0.85, 1.0), (0.75, -1.0)):
            def p(a, z, r=r):
                return np.array((-98.05 + r * math.cos(a), r * math.sin(a), z))
            n0, n1 = (np.array((math.cos(a), math.sin(a), 0.0)) * sign for a in (a0, a1))
            u0, u1 = (tuple(chart_uv('tub', (i + d) % 5 / 5 if (i + d) % 5 or not d else 1.0, 0.0)) for d in (0, 1))
            mesh.quad('cars', (p(a0, -0.7), u0, n0), (p(a1, -0.7), u1, n1),
                      (p(a1, 0.45), (u1[0], u1[1] + 190 / SHEET), n1), (p(a0, 0.45), (u0[0], u0[1] + 190 / SHEET), n0))
    # the tub's floor
    for i in range(20):
        a0, a1 = 2 * math.pi * i / 20, 2 * math.pi * (i + 1) / 20
        up = np.array((0.0, 0.0, 1.0))
        rim = [np.array((-98.05 + 0.8 * math.cos(a), 0.8 * math.sin(a), -0.7)) for a in (a0, a1)]
        for n in (up, -up):
            mesh.tri(ROD, [((-98.05, 0.0, -0.7), (0.5, 0.5), n), (rim[0], tuple(0.5 + (rim[0][:2] + (98.05, 0)) / TILE), n),
                           (rim[1], tuple(0.5 + (rim[1][:2] + (98.05, 0)) / TILE), n)])


# ---------------------------------------------------------------------------------------------------
# The propeller: a two-bladed wooden Lorenzen, 5.5 m, about the x axis

def propeller():
    mesh = Mesh()
    radii = np.linspace(0.18, 2.75, 14)
    for turn in (0.0, math.pi):
        sections = []
        for r in radii:
            t = (r - 0.18) / 2.57
            chord = 0.26 + 0.62 * math.sin(math.pi * min(0.96, 0.08 + 0.9 * t)) ** 0.8
            thick = max(0.015, 0.13 * (1 - t) ** 1.5)
            beta = math.atan2(3.2, 2 * math.pi * r)          # the pitch angle, from the disc
            ca, sa = math.cos(beta), math.sin(beta)
            pts = []
            # (axial, tangential) of the section: leading edge, back, trailing edge, face
            for ax, tg in ((0.0, chord / 2), (thick / 2, 0.05 * chord), (0.0, -chord / 2), (-thick / 2, 0.05 * chord)):
                x, y = ax * ca + tg * sa, -ax * sa + tg * ca
                pts.append(np.array((x, y * math.cos(turn) - r * math.sin(turn), y * math.sin(turn) + r * math.cos(turn))))
            sections.append(pts)

        def uv(k, m):
            return (0.05 + 0.9 * k / 13, 0.1 + 0.2 * m)

        for i in range(len(sections) - 1):
            centre = (np.mean(sections[i], 0) + np.mean(sections[i + 1], 0)) / 2
            for j in range(4):
                a, b = sections[i][j], sections[i][(j + 1) % 4]
                c, d = sections[i + 1][(j + 1) % 4], sections[i + 1][j]
                n = unit((a + b + c + d) / 4 - centre)
                mesh.quad('wood', (a, uv(i, j), n), (b, uv(i, j + 1), n), (c, uv(i + 1, j + 1), n), (d, uv(i + 1, j), n))
        out = np.array((0.0, -math.sin(turn), math.cos(turn)))
        mesh.quad('wood', *[(p, (0.9, 0.5), out) for p in sections[-1]])
    cylinder(mesh, 'metal', (-0.22, 0, 0), (0.22, 0, 0), 0.24, 12)
    cylinder(mesh, 'metal', (0.22, 0, 0), (0.34, 0, 0), 0.1, 8)
    mesh.write('propeller', 'the L 30\'s propeller, its hub at the origin, by scripts/aces/aircraft/zeppelin-l30/convert.py')


# ---------------------------------------------------------------------------------------------------
# Paint

def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def noise(shape, scale):
    """Smooth noise from -1 to 1, with features of about `scale` texels (rows, columns)."""
    small = (max(2, int(shape[0] / scale[0]) + 2), max(2, int(shape[1] / scale[1]) + 2))
    a = RNG.random(small).astype(np.float32) * 2 - 1
    big = ndimage.zoom(a, ((shape[0] + 1) / small[0], (shape[1] + 1) / small[1]), order=1)
    return big[:shape[0], :shape[1]]


def near(d, width):
    return np.exp(-np.square(d / width))


def cross(du, dv, half, texel):
    """A black pattee cross on a white square, `half` metres from its middle to its edge: how much of each
    texel, `texel` metres across, the square covers, and how much the cross."""
    k = half * 0.9
    white, black = np.zeros(du.shape, np.float32), np.zeros(du.shape, np.float32)
    for a in (-0.375, -0.125, 0.125, 0.375):
        for b in (-0.375, -0.125, 0.125, 0.375):
            u, v = np.abs(du + a * texel), np.abs(dv + b * texel)
            square = (u < half) & (v < half)
            arms = (u < k) & (v < k) & ((v <= 0.14 * half + 0.4 * u) | (u <= 0.14 * half + 0.4 * v))
            white += square
            black += square & arms
    return white / 16, black / 16


def lettering(text, size):
    """The text's mask, (rows, columns), 0 to 1."""
    w, h = size
    img = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype('/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf', int(h * 1.15))
    box_ = d.textbbox((0, 0), text, font=font)
    d.text(((w - box_[2] - box_[0]) / 2, (h - box_[3] - box_[1]) / 2), text, fill=255, font=font)
    return np.asarray(img, np.float32) / 255


def normal_map(height, mpp_col, mpp_row, path):
    """A normal map of a height in metres, encoded as acsurfaces.py encodes its own."""
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 / mpp_col
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 / mpp_row
    n = unit(np.stack([-gx, -gy, np.ones_like(gx)], -1))
    Image.fromarray(np.clip(np.round((n * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)).save(path, quality=98, subsampling=0)


def save(rgb, name):
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name), quality=92, subsampling=0)


def paint(rgb, mask, colour, worn):
    """Lays a colour over `rgb` where `mask`, worn as `worn` has it."""
    return rgb + (np.array(colour, np.float32) * worn[..., None] - rgb) * mask[..., None].astype(np.float32)


COTTON = (112, 106, 92)     # clear-doped cotton, by day
# the black dope of the night raiders, dull: a very dark grey, so that the girders' polygon shows in the shade
DOPE = (33, 34, 36)         # the black dope of the night raiders, dull


def fabric(name, base, strip, finish, shine, gloss):
    """An atlas of the hull's fabric: sixteen panels, each 10 m between two frames by the bay between two girders,
    in four tones. Each has the doped strip over its lacing at either frame, the intermediate ring's faint line, the
    girders' shadow along its edges, streaks running down it and a patch or two. Returns its colour, relief (in
    texels), shine and gloss for the markings to be painted over."""
    W, H = PW * COLS, PH * ROWS
    colour = np.zeros((H, W, 3), np.float32)
    height = np.zeros((H, W), np.float32)
    shiny = np.zeros((H, W), np.float32)
    col, row = np.meshgrid((np.arange(PW, dtype=np.float32) + 0.5) / PW, (np.arange(PH, dtype=np.float32) + 0.5) / PH)
    xm, ym = col * 10.0, row * 3.13
    ex, ey = np.minimum(xm, 10.0 - xm), np.minimum(ym, 3.13 - ym)
    lacing = smooth(0.09, 0.06, ex)
    detail = 1.0 if strip < 0 else 1.2
    for idx in range(COLS * ROWS):
        t = (0.965, 0.99, 1.01, 1.035)[idx // 4] * (1 + 0.015 * (RNG.random() - 0.5))     # more, and the hull is a quilt
        t = t * (1 + detail * 0.035 * noise((PH, PW), (90, 220)) + 0.02 * noise((PH, PW), (6, 6)))
        t *= 1 - detail * 0.035 * np.clip(noise((PH, PW), (120, 5)) - 0.2, 0, 1) * smooth(0.0, 0.5, ex)       # streaks, round the hull
        for _ in range(int(RNG.integers(0, 3))):                                                     # patches
            cx, cy, hw, hh = RNG.random() * PW, RNG.random() * PH, RNG.integers(12, 40), RNG.integers(10, 30)
            patch = np.zeros((PH, PW), np.float32)
            patch[max(0, int(cy - hh)):int(cy + hh), max(0, int(cx - hw)):int(cx + hw)] = 1.0
            t *= 1.0 + 0.03 * (RNG.random() - 0.4) * ndimage.gaussian_filter(patch, 2.0)     # more, and they read as pale rectangles
        t *= 1 + strip * lacing
        t *= 1 - 0.04 * near(xm - 5.0, 0.03)
        t *= 1 - 0.22 * near(ey, 0.06)                    # the longitudinals, as plain as the rings in L 30's picture
        if strip < 0:
            t *= 1 + 0.03 * near(ey - 0.13, 0.05)
        x0, y0 = (idx % COLS) * PW, (ROWS - 1 - idx // COLS) * PH
        colour[y0:y0 + PH, x0:x0 + PW] = np.array(base, np.float32) * t[..., None]
        # flipped panels must still meet their neighbours: the relief is the same from either edge
        height[y0:y0 + PH, x0:x0 + PW] = 0.5 * lacing + 1.0 * near(ey, 0.06) + 0.2 * near(xm - 5.0, 0.05)
        shiny[y0:y0 + PH, x0:x0 + PW] = shine
    write_material(OUT, 'aircraft/%s/' % NAME, name, colour, height, shiny, gloss, finish)
    return colour, height, shiny


def markings_skin(name, black, finish, gloss, field=(150, 147, 138), ink=(150, 147, 138)):
    """The three bays by three on either side that carry the cross and the number: the black fabric's own panels,
    as the hull lays them, and the paint over them. Port is the upper half. With no `field` the cross lies on the
    bare cloth, and `ink` is the number's colour."""
    colour, height, shiny = black
    W = H = 2048
    AH, AW = height.shape
    col, row = np.meshgrid((np.arange(W, dtype=np.float32) + 0.5) / W, (np.arange(H, dtype=np.float32) + 0.5) / H)
    v = 1.0 - row
    side = (v >= 0.5).astype(int)
    U3, V3 = col * 3, (v * 2 - side) * 3
    i, j = np.minimum(U3.astype(int), 2), np.minimum(V3.astype(int), 2)
    ax, ay = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for sd in (0, 1):
        for ii in range(3):
            for jj in range(3):
                m = (side == sd) & (i == ii) & (j == jj)
                uv = atlas_uv(MARK_BAY + ii, MARK_K[sd] + jj, (U3 - ii)[m], (V3 - jj)[m])
                ax[m], ay[m] = uv[:, 0] * AW - 0.5, (1 - uv[:, 1]) * AH - 0.5
    at = lambda a: ndimage.map_coordinates(a, [ay, ax], order=1, mode='nearest')
    rgb = np.dstack([at(colour[..., c]) for c in range(3)])
    high, shine = at(height), at(shiny)

    x = MARK_X + col * 30.0
    r = radius(x).astype(np.float32)
    worn = 1 + 0.06 * noise((H, W), (40, 40))
    mask = lettering('L 30', (900, 300))
    for sd in (0, 1):
        k0 = MARK_K[sd]
        a = (k0 + V3) * 2 * math.pi / GIRDERS
        dv = (a - (k0 + 1.5) * 2 * math.pi / GIRDERS) * r
        white, blackened = cross(x - 56.0, dv, 3.6, 30.0 / W)
        white, blackened = white * (side == sd), blackened * (side == sd)
        if field:                                         # a pale outline about the cross, as L 48 wore on the black
            rgb = paint(rgb, np.maximum(ndimage.maximum_filter(blackened, 33), blackened), field, worn)
        rgb = paint(rgb, blackened, (12, 12, 13), worn)
        shine = shine * (1 - 0.7 * blackened)             # black paint on bright cloth must not take its shine
        # read from outside: on the port side the bow is to the reader's left, and up is round toward the back
        up = 1 if sd == 0 else -1
        tu = (78.0 - x) / 10.0 if sd == 0 else (x - 68.0) / 10.0
        tv = 0.5 - (dv * up + 2.9) / 3.4                  # low on the flank, by the widest line, as L 30 wore it
        inside = (side == sd) & (tu >= 0) & (tu < 1) & (tv >= 0) & (tv < 1)
        m = np.zeros((H, W), np.float32)
        m[inside] = mask[(tv[inside] * 299).astype(int), (tu[inside] * 899).astype(int)]
        rgb = paint(rgb, m, ink, worn)
        if field is None:
            shine = shine * (1 - 0.7 * m)
    write_material(OUT, 'aircraft/%s/' % NAME, name, rgb, high, shine, gloss, finish)


def fins_skin(name, base, finish, shine, gloss, field=(150, 147, 138)):
    """The fins and control surfaces, both faces alike: black dope, ribs, and a cross on each."""
    W, H = 2048, 1024
    col, row = np.meshgrid((np.arange(W, dtype=np.float32) + 0.5) / W, (np.arange(H, dtype=np.float32) + 0.5) / H)
    x = -97.0 + col * 37.0
    s = (1.0 - row) * 13.0
    rgb = np.broadcast_to(np.array(base, np.float32), (H, W, 3)).copy()
    rib = np.abs(((x + 97.0) / 1.5 + 0.5) % 1 - 0.5) * 1.5
    rgb *= (1 + 0.06 * noise((H, W), (160, 160)) + 0.03 * noise((H, W), (8, 8)))[..., None]
    rgb *= (1 - 0.12 * near(rib, 0.05) + 0.08 * near(rib - 0.12, 0.05) - 0.6 * near(x - HINGE, 0.12))[..., None]
    worn = 1 + 0.06 * noise((H, W), (40, 40))
    white, black = cross(x + 77.5, s - 9.0, 2.6, 37.0 / W)
    if field:
        rgb = paint(rgb, np.maximum(ndimage.maximum_filter(black, 27), black), field, worn)
    rgb = paint(rgb, black, (12, 12, 13), worn)
    shine = np.full((H, W), shine, np.float32) * (1 - 0.7 * black)
    # an upright surface shows its ribs four times as strongly as a wing: keep them faint
    write_material(OUT, 'aircraft/%s/' % NAME, name, rgb, 0.6 * near(rib, 0.09), shine,
                   gloss, finish)


PAINT = (86, 93, 98)         # the cars' blue-grey paint, as L 30's own wing car wears it at Brussels


def cars_skin(finish):
    """The cars' riveted duralumin sheet, painted grey: plain plates below the waist, stiffening beads along the
    upper side, a doped fabric roof, windows in the forward and after cars, and soot toward their sterns."""
    W = H = SHEET
    rgb = np.broadcast_to(np.array(PAINT, np.float32), (H, W, 3)).copy()
    rgb *= (1 + 0.08 * noise((H, W), (200, 200)) + 0.04 * noise((H, W), (14, 14)))[..., None]
    high = np.zeros((H, W), np.float32)
    shine = np.full((H, W), 12, np.float32)             # more, and a searchlight turns the cars brighter than the hull
    for name, (x0, y0, w, h, length, girth, windows) in CHARTS.items():
        col, row = np.meshgrid((np.arange(w, dtype=np.float32) + 0.5) / w, (np.arange(h, dtype=np.float32) + 0.5) / h)
        xm, up = col * length, 1.0 - row                  # metres from the stern; from the keel up to the roof
        zm = up * girth
        px = length / w                                   # metres a texel
        t = np.ones((h, w), np.float32)
        hi = np.zeros((h, w), np.float32)
        side, top = smooth(0.44, 0.46, up) * smooth(0.80, 0.78, up), smooth(0.80, 0.82, up)
        # plates below the waist: a seam and its rivets every metre, and a row of rivets along the waist and the keel
        seam = np.abs((xm + 0.5) % 1.0 - 0.5)
        t *= 1 - 0.16 * near(seam, 1.2 * px) * (1 - top)
        dots = near(np.abs((zm / 0.06 + 0.5) % 1 - 0.5) * 0.06, 1.3 * px)
        rivets = near(seam - 0.03, 1.3 * px) * dots * (1 - top) * (1 - side)
        along = near(np.abs((xm / 0.06 + 0.5) % 1 - 0.5) * 0.06, 1.3 * px)
        rivets += (near(up - 0.44, 0.006) + near(up - 0.8, 0.006) + near(up - 0.03, 0.006)) * along
        # the beads along the upper side, 7 cm apart
        bead = near(np.abs((zm / 0.07 + 0.5) % 1 - 0.5) * 0.07, 2.0 * px) * side * smooth(0.02, 0.06, col) * smooth(0.98, 0.94, col)
        t *= 1 + 0.07 * bead - 0.05 * near(np.abs((zm / 0.07 + 0.3) % 1 - 0.5) * 0.07, 2.0 * px) * side
        hi += 0.8 * bead + 0.5 * rivets + 0.3 * near(seam, 2 * px) * (1 - top)
        t *= 1 + 0.25 * rivets
        # the roof: doped fabric over its frames, a little paler
        frame = np.abs((xm / 0.5 + 0.5) % 1 - 0.5) * 0.5
        t *= 1 - top * (0.04 + 0.08 * near(frame, 2 * px))
        hi += 0.4 * top * near(frame, 3 * px)
        # chipped and rubbed paint, and soot toward the stern
        t *= 1 + 0.10 * np.clip(noise((h, w), (26, 40)) - 0.45, 0, 1) * (1 - top)
        t *= 1 - 0.4 * np.clip(1 - col / 0.3, 0, 1) * (0.7 + 0.3 * noise((h, w), (30, 100)))
        part = rgb[y0:y0 + h, x0:x0 + w] * t[..., None]
        sh = np.full((h, w), 12, np.float32) * (1 - 0.5 * top)
        if name == 'forward':                             # the radio room's two portholes, abaft the open bays
            for px0 in (0.20, 0.31):
                hole = np.hypot((col - px0) * length, (up - 0.62) * girth) < 0.14
                rim = ndimage.binary_dilation(hole, iterations=4) & ~hole
                part[rim] *= 0.6
                part[hole] = (28, 32, 36)
                hi[rim] += 0.6
        rgb[y0:y0 + h, x0:x0 + w] = part
        high[y0:y0 + h, x0:x0 + w] = hi
        shine[y0:y0 + h, x0:x0 + w] = sh
    high = ndimage.gaussian_filter(high, 0.7)
    # the shine is a reflectance
    write_material(OUT, 'aircraft/%s/' % NAME, 'cars', rgb, high, shine * 1.086, 120, finish)


def cabin_skin():
    """The control cabin's inside, 2 m of it along the car, in three bands up the sheet: the wall from the floor to
    the crown (plywood in duralumin frames to the sill, as at Brussels, painted sheet above it); the floor's boards;
    the roof's cloth on its arches."""
    W, H = 1024, 2048
    col, row = np.meshgrid((np.arange(W, dtype=np.float32) + 0.5) / W, (np.arange(H, dtype=np.float32) + 0.5) / H)
    xm, v = col * 1.0, 1.0 - row
    signed = ((xm / 0.5 + 0.5) % 1 - 0.5) * 0.5           # metres from the nearest frame, one every half metre
    post = np.abs(signed)

    def lattice(along):
        """A duralumin girder up the sheet: two rails and the zigzag between them, as the cars' frames are at Brussels."""
        zig = 2 * np.abs((along / 0.07) % 1 - 0.5) * 2 - 1
        return np.clip(near(post - 0.02, 0.004) + near(signed / 0.02 - zig, 0.22) * (post < 0.02), 0, 1)

    rgb = np.zeros((H, W, 3), np.float32)
    hi = np.zeros((H, W), np.float32)
    shine = np.full((H, W), 8, np.float32)
    dural = np.array((112, 117, 119), np.float32)
    # the wall
    zm = v / 0.42 * 2.5
    ply = np.array((104, 74, 46), np.float32) * (1 + 0.10 * noise((H, W), (5, 300)) + 0.06 * noise((H, W), (60, 60)))[..., None]
    sheet = np.array(PAINT, np.float32) * 1.15 * (1 + 0.05 * noise((H, W), (40, 40)))[..., None]
    wall = np.where((zm < 1.5)[..., None], ply, sheet)
    frame = np.maximum.reduce([np.where(zm < 1.5, near(post, 0.014), lattice(zm)), near(zm - 0.04, 0.03), near(zm - 0.78, 0.014), near(zm - 1.47, 0.03),
                               near(zm - 2.1, 0.014)])
    frame = np.clip(frame * 1.5, 0, 1)
    wall *= (1 - 0.3 * near(post - 0.032, 0.006) * (zm >= 1.5))[..., None]
    wall = wall * (1 - frame[..., None]) + dural * frame[..., None]
    rivet = near(post, 0.004) * near(np.abs((zm / 0.08 + 0.5) % 1 - 0.5) * 0.08, 0.005)
    wall *= (1 - 0.35 * rivet - 0.25 * np.clip(near(post, 0.03) - frame, 0, 1) * (zm < 1.5))[..., None]
    wall *= (0.82 + 0.18 * smooth(0.0, 0.5, zm))[..., None]                       # the dirt of boots at its foot
    # the floor: boards along the car, 14 cm wide over 3 m
    ym = (v - 0.44) / 0.26 * 3.0
    board = np.abs((ym / 0.14 + 0.5) % 1 - 0.5) * 0.14
    tone = 1 + 0.07 * np.sin(np.floor(ym / 0.14) * 7.3)
    boards = np.array((92, 80, 64), np.float32) * (tone * (1 + 0.09 * noise((H, W), (4, 200)) + 0.08 * noise((H, W), (50, 80)))
                                                   * (1 - 0.45 * near(board, 0.006)))[..., None]
    nail = near(np.abs(xm % 0.5 - 0.25), 0.006) * near(board - 0.035, 0.006)
    boards *= (1 - 0.5 * nail)[..., None]
    # the roof: cloth on arches every half metre, three stringers along it
    rm = (v - 0.72) / 0.28
    cloth = np.array(COTTON, np.float32) * 0.95 * (1 + 0.04 * noise((H, W), (30, 30)) + 0.02 * noise((H, W), (3, 3)))[..., None]
    arch = np.clip(1.5 * np.maximum.reduce([lattice(rm * 1.3), near(rm - 0.33, 0.006), near(rm - 0.66, 0.006),
                                            near(rm - 0.985, 0.008), near(rm - 0.02, 0.012)]), 0, 1)
    cloth *= (1 - 0.3 * near(post - 0.032, 0.006))[..., None]                     # each girder's shade on the cloth
    cloth = cloth * (1 - arch[..., None]) + dural * arch[..., None]
    rgb[:] = np.where((v < 0.43)[..., None], wall, np.where((v < 0.71)[..., None], boards, cloth))
    hi[:] = np.where(v < 0.43, 0.8 * frame + 0.4 * rivet, np.where(v < 0.71, -0.6 * near(board, 0.008), 0.7 * arch))
    shine[:] = np.where(v < 0.43, 8 + 14 * frame, np.where(v < 0.71, 6, 5 + 14 * arch))
    # the shine is a reflectance
    write_material(OUT, 'aircraft/%s/' % NAME, 'cabin', rgb, ndimage.gaussian_filter(hi, 0.8), shine * 1.241, 80, (1.0, 1.0))


def small_skins():
    """The propeller's laminated walnut: seven plies across each face of a blade, close in colour, the grain along it."""
    W = 256
    col, row = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(W) + 0.5) / W)
    ply = np.floor(np.abs(row - 0.5) / 0.4 * 7).astype(int)
    edge = np.abs((np.abs(row - 0.5) / 0.4 * 7 + 0.5) % 1 - 0.5)
    tone = np.where(ply % 2 == 0, 1.0, 1.18) * (1 + 0.05 * np.sin(ply * 2.4))
    grain = 1 + 0.07 * noise((W, W), (4, 90)) + 0.04 * noise((W, W), (2, 40))
    wood = np.array((46, 29, 18), np.float32) * (tone * grain * (1 - 0.18 * near(edge, 0.06)))[..., None]
    # the shine is a reflectance (carries the finish's old gain of 1.5)
    write_material(OUT, 'aircraft/%s/' % NAME, 'wood', wood, 0.15 * noise((W, W), (4, 90)), (np.full((W, W), 40, np.float32)) * 0.903,
                   150, (1.0, 2.0))


def material(name, normal=False, roughness=2, specularity=1.0):
    lines = ['diffusemap aircraft/%s/%s' % (NAME, name), 'roughness %g' % roughness,
             'specularity %g' % specularity]
    if normal:
        lines.append('normalmap aircraft/%s/%s_norm' % (NAME, name))
    with open(os.path.join(OUT, name + '.mat'), 'w') as f:
        f.write('{\n' + ''.join('\t%s\n' % l for l in lines) + '}\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    for old in ('hull_fore', 'hull_aft', 'metal', 'radiator'):
        for end in ('.jpg', '.mat', '_norm.jpg', '_spec.png'):
            if os.path.exists(os.path.join(OUT, old + end)):
                os.remove(os.path.join(OUT, old + end))
    by = 'by scripts/aces/aircraft/zeppelin-l30/convert.py'

    body = Mesh()
    hull(body)
    for _, angle in FINS:
        fin(body, angle, HINGE, -60.0)
    bracing(body)
    cars(body)
    platforms(body)
    body.write(NAME, 'Zeppelin L 30, its hull\'s proportions from Rasmus.Eist\'s "Zeppelin" (CC BY 4.0), %s' % by)

    for name, angle in FINS:
        part = Mesh()
        fin(part, angle, -96.6, HINGE - 0.15)
        part.write(name, 'the L 30\'s %s, %s' % (name, by))
    propeller()

    # the gunners' Parabellum, a shape of its own in src/, on its pillar: in the shared gunsteel, its stock (all that lies
    # behind the receiver) in spruce, so that it wears no other aircraft's picture
    with open(os.path.join(SRC, 'parabellum.obj')) as f:
        lines = f.read().splitlines()
    xs = [float(line.split()[1]) for line in lines if line.startswith('v ')]
    head = [line for line in lines if not line.startswith(('f ', 'usemtl '))]
    faces = [line for line in lines if line.startswith('f ')]
    stock = [line for line in faces if all(xs[int(c.split('/')[0]) - 1] < 12.0 for c in line.split()[1:])]
    steel = [line for line in faces if line not in stock]
    with open(os.path.join(OUT, 'gun.obj'), 'w') as f:
        f.write('\n'.join(head + ['usemtl aircraft/common/gunsteel'] + steel + ['usemtl aircraft/common/spruce'] + stock) + '\n')
    shutil.copyfile(os.path.join(SRC, 'post.obj'), os.path.join(OUT, 'post.obj'))

    # the default is L 30 as she was delivered in 1916: clear-doped cotton all over, the cross and a dark number on
    # the bare cloth. The hull below the widest line is a material of its own, wearing the same picture, so that a
    # livery can dope it.
    # the shines are reflectances
    cotton = fabric('hull', COTTON, -0.16, (1.0, 0.8), 68.7, 90)
    for end in ('.mat', '_norm.jpg', '_spec.png'):        # its maps are found by the material's name
        shutil.copyfile(os.path.join(OUT, 'hull' + end), os.path.join(OUT, 'hull_lower' + end))
    markings_skin('markings', cotton, (1.0, 0.8), 90, None, (30, 30, 32))
    fins_skin('fins', COTTON, (1.0, 0.8), 68.7, 90, None)
    # the livery of the night raiders of 1917: dull black dope from the keel to above the widest line, and the fins
    black = fabric('hull_black', DOPE, 0.22, (1.0, 0.6), 27.2, 110)
    markings_skin('markings-black', black, (1.0, 0.6), 110)
    fins_skin('fins-black', DOPE, (1.0, 0.6), 27.2, 110)
    with open(os.path.join(OUT, 'black.skin'), 'w') as f:
        f.write('# The L 30 as the night raiders of 1917 were doped: dull black from the keel to above the widest line '
                'and over the fins, the cotton left clear on top, with the cross on a pale field and a pale number.\n')
        for old, new in (('hull_lower', 'hull_black'), ('markings', 'markings-black'), ('fins', 'fins-black')):
            f.write('aircraft/%s/%s,aircraft/%s/%s\n' % (NAME, old, NAME, new))
    cars_skin((1.0, 1.0))
    cabin_skin()
    small_skins()
    with open(os.path.join(OUT, 'model.cfg'), 'w') as f:
        f.write('{\n"type" "eye"\n"origin" "59 0 -14.7"\n}\n')


if __name__ == '__main__':
    main()
