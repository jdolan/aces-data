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
scripts/aces/acocclusion.py zeppelin-l30. aircraft.json is written by hand: it must agree with this script's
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


ROD, WIRE, TILE = 'materials/casting', 'materials/gunsteel', 0.25     # the shared metals, and their tile in metres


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
            cylinder(mesh, 'metal', np.array((tip_x, 0.0, 0.0)) + 12.2 * out, root, 0.04, 4)


# ---------------------------------------------------------------------------------------------------
# The cars

# name: (centre, length, width, height, its chart of the cars' skin)
CARS = {
    'forward': ((58.0, 0.0, -15.4), 13.5, 3.0, 2.9, 'forward'),
    'after': ((-59.0, 0.0, -14.4), 12.0, 3.0, 2.9, 'after'),
    'port': ((-9.0, 12.6, -13.2), 7.0, 2.1, 2.3, 'wing'),
    'starboard': ((-9.0, -12.6, -13.2), 7.0, 2.1, 2.3, 'wing'),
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
GEARBOXES = [(-60.0, 13.6, -9.8), (-60.0, -13.6, -9.8)]


# the columns of a car's hull, of 32 from its stern, between which its windows are open
WINDOWS = {'forward': (14, 32), 'after': (11, 21), 'wing': (16, 20)}


def lofted(mesh, material, centre, length, width, height, chart, nose=2.6, tail=1.7):
    """A car's hull, as L 30's own at Brussels: slab sides and a flat floor with a round bilge, an arched roof, a
    blunt bow, and a stern drawn in to an upright stem about the propeller's shaft. A gearbox is a plain egg."""
    t = np.linspace(-1, 1, 33)
    f = np.where(t > 0, np.power(np.clip(1 - np.abs(t) ** nose, 0, 1), 1 / nose),
                 np.power(np.clip(1 - np.abs(t) ** tail, 0, 1), 1 / tail))
    a = np.linspace(0, 2 * math.pi, 33)
    if chart == 'gearbox':
        fw = fh = np.maximum(f, 0.14)
        ex = np.full(len(a), 3.0)
    else:
        # the stern ends in a flat oval plate about the shaft, as at Brussels; the control cabin's bow keeps its
        # height, so that its windows stay level with the commander's eye
        fw = np.maximum(np.where(t > 0, np.power(np.clip(1 - np.abs(t) ** 3.5, 0, 1), 1 / 3.5), f), np.where(t > 0, 0.10, 0.45))
        fh = np.maximum(f, np.where((t > 0) & (chart == 'forward'), 0.85, 0.5))
        ex = np.where(np.cos(a) > 0, 6.0, 3.0)            # the floor and bilge; the roof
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
        # control cabin's run round its bow, and higher there, where the roof comes down: the commander looks ahead
        i0, i1 = WINDOWS[chart]
        up = 1 - np.abs((a[:-1] + a[1:]) / 2 - math.pi) / math.pi
        band = (up > 0.5625) & (up < 0.75)
        for i in range(len(t) - 1):
            for j in range(len(a) - 1):
                if i0 <= i < i1 and (band[j] or (chart == 'forward' and i >= 26 and 0.5625 < up[j] < 0.875)):
                    continue
                for n in (N, -N):
                    mesh.quad(material, *[(P[k], UV[k], n[k]) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))])
        for j0 in (np.flatnonzero(band & (a[:-1] < math.pi)), np.flatnonzero(band & (a[:-1] > math.pi))):
            for i in range(i0, min(i1, len(t) - 1) + 1, 2):
                cylinder(mesh, 'metal', P[i, j0[0]], P[i, j0[-1] + 1], 0.03, 6)
    else:
        grid(mesh, material, P, UV, N)
    for end, sign in ((0, -1.0), (len(t) - 1, 1.0)):
        mid = np.array((X[end, 0], centre[1], centre[2]))
        normal = np.array((sign, 0.0, 0.0))
        for j in range(len(a) - 1):
            for n in (normal, -normal) if chart in WINDOWS else (normal,):
                mesh.tri(material, [(mid, tuple(chart_uv(chart, (sign + 1) / 2, 0.3)), n), (P[end, j], UV[end, j], n),
                                    (P[end, j + 1], UV[end, j + 1], n)])


def roof(name, x):
    """The height of a car's roof at x, as lofted() draws it."""
    (cx, _, cz), length, _, height, _ = CARS[name]
    t = 2 * (x - cx) / length
    n = 2.6 if t > 0 else 1.7
    return cz + height / 2 * max(0.5, (1 - abs(t) ** n) ** (1 / n))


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
                foot = (cx + dx, cy + dy, top - 0.03)
                cylinder(mesh, 'metal', foot, hull_at(cx + dx * 1.15, cy + 3.2 * dy, top), 0.06, 10, 3.5)
            cylinder(mesh, 'metal', (cx + dx, cy - 0.25 * width, top - 0.03),
                     hull_at(cx - dx, cy + 0.6 * width, cz), 0.035, 4)
        # exhaust pipes along the engine cars, and a radiator over each engine's end
        if name != 'forward':
            for side in (-1, 1):
                cylinder(mesh, 'metal', (cx - 0.35 * length, cy + side * (width / 2 + 0.09), cz + 0.3),
                         (cx + 0.05 * length, cy + side * (width / 2 + 0.09), cz + 0.3), 0.15, 10)
        # a radiator over each engine: a honeycomb core in a frame, on two legs
        rx = cx + (0.28 * length if name != 'forward' else -0.22 * length)
        z0 = roof(name, rx) + 0.12
        box(mesh, 'materials/radiator', (rx - 0.07, cy - 0.68, z0 + 0.06), (rx + 0.07, cy + 0.68, z0 + 0.94), 0.098)
        for lo, hi in (((-0.74, 0.0), (0.74, 0.06)), ((-0.74, 0.94), (0.74, 1.0)), ((-0.74, 0.0), (-0.68, 1.0)),
                       ((0.68, 0.0), (0.74, 1.0))):
            box(mesh, WIRE, (rx - 0.1, cy + lo[0], z0 + lo[1]), (rx + 0.1, cy + hi[0], z0 + hi[1]))
        for dy in (-0.45, 0.45):
            cylinder(mesh, 'metal', (rx, cy + dy, z0 + 0.03), (rx, cy + dy, z0 - 0.45), 0.05, 6)
    # the control cabin's inside: a planked floor, the rudder wheel at the bow and the elevator wheel to port, each
    # on its pedestal, and the chart table
    (cx, cy, cz), length = CARS['forward'][0], CARS['forward'][1]
    floor = cz - 1.0
    box(mesh, 'woods/spruce', (cx - 0.30 * length, -1.1, floor - 0.05), (cx + 0.40 * length, 1.1, floor), 1.0)
    for hub, axis in (((cx + 0.36 * length, 0.0, floor + 1.05), np.array((1.0, 0, 0))),
                      ((cx + 0.22 * length, 0.95, floor + 1.05), np.array((0.0, 1.0, 0)))):
        hub = np.array(hub)
        cylinder(mesh, 'metal', (hub[0], hub[1], floor), hub, 0.05, 6)
        for k in range(12):
            a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            e, g = (np.array((0.0, 1.0, 0)), np.array((0.0, 0, 1.0))) if axis[0] else (np.array((1.0, 0, 0)), np.array((0.0, 0, 1.0)))
            cylinder(mesh, 'woods/spruce', hub + 0.32 * (math.cos(a0) * e + math.sin(a0) * g),
                     hub + 0.32 * (math.cos(a1) * e + math.sin(a1) * g), 0.02, 5)
        for k in range(4):
            a0 = math.pi * k / 4
            cylinder(mesh, 'metal', hub - 0.32 * (math.cos(a0) * e + math.sin(a0) * g),
                     hub + 0.32 * (math.cos(a0) * e + math.sin(a0) * g), 0.012, 4)
    box(mesh, 'woods/spruce', (cx - 0.02 * length, -1.2, floor + 0.85), (cx + 0.07 * length, -0.5, floor + 0.9), 1.0)
    # the propellers' shafts astern of the cars
    for x0, x1, y, z in ((51.6, 50.4, 0.0, -15.4), (-12.3, -13.0, 12.6, -13.2), (-12.3, -13.0, -12.6, -13.2),
                         (-64.8, -66.2, 0.0, -14.4)):
        cylinder(mesh, 'metal', (x0, y, z), (x1, y, z), 0.16)
    # the outriggers: a gearbox on struts from the hull's side, and its shaft from the after car
    for gx, gy, gz in GEARBOXES:
        side = 1 if gy > 0 else -1
        lofted(mesh, 'cars', (gx, gy, gz), 2.2, 0.9, 0.9, 'gearbox')
        for dx, dz in ((-3.0, 1.5), (3.0, 1.5), (0.0, -3.0)):
            cylinder(mesh, 'metal', (gx, gy, gz), hull_at(gx + dx, gy, gz + dz), 0.07, 10, 3.0)
        cylinder(mesh, 'metal', (gx + 0.5, gy - side * 0.4, gz), (-56.0, side * 1.3, -13.9), 0.09)
        cylinder(mesh, 'metal', (gx, gy, gz), (gx - 1.45, gy, gz), 0.14)


def platforms(mesh):
    """The bow gunner's platform and its rail, the stern gunner's cockpit, and the after car's hatch. The R class's
    keel ran inside the hull, so nothing hangs below it."""
    hatch(mesh)
    top = float(radius(70.0))
    box(mesh, WIRE, (68.2, -1.4, top - 0.45), (72.0, 1.4, top + 0.05))
    for x in (68.4, 71.8):
        for y in (-1.3, 1.3):
            cylinder(mesh, 'metal', (x, y, top), (x, y, top + 0.95), 0.05, 6)
        cylinder(mesh, 'metal', (x, -1.3, top + 0.95), (x, 1.3, top + 0.95), 0.05, 6)
    for y in (-1.3, 1.3):
        cylinder(mesh, 'metal', (68.4, y, top + 0.95), (71.8, y, top + 0.95), 0.05, 6)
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
            chord = 0.22 + 0.46 * math.sin(math.pi * min(0.96, 0.08 + 0.9 * t)) ** 0.8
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
        t *= 1 - detail * 0.09 * np.clip(noise((PH, PW), (120, 5)) - 0.2, 0, 1) * smooth(0.0, 0.5, ex)       # streaks, round the hull
        for _ in range(int(RNG.integers(0, 3))):                                                     # patches
            cx, cy, hw, hh = RNG.random() * PW, RNG.random() * PH, RNG.integers(12, 40), RNG.integers(10, 30)
            t[max(0, int(cy - hh)):int(cy + hh), max(0, int(cx - hw)):int(cx + hw)] *= 1.0 + 0.07 * (RNG.random() - 0.4)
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
        if windows:
            glass = (up > 0.56) & (up < 0.74) & (col > windows[0]) & (col < windows[1])
            glass &= np.abs((xm / 0.9 + 0.5) % 1 - 0.5) > 0.07
            frames = ndimage.binary_dilation(glass, iterations=5) & ~glass
            part[frames] *= 0.55
            part[glass] = np.array((30, 35, 40), np.float32) * (1 + 0.25 * noise((h, w), (20, 90))[glass])[..., None]
            hi[glass | frames] = 0
            hi[frames] += 0.6
            sh[glass] = 10                                # a bright glass flares white in the sun
        rgb[y0:y0 + h, x0:x0 + w] = part
        high[y0:y0 + h, x0:x0 + w] = hi
        shine[y0:y0 + h, x0:x0 + w] = sh
    high = ndimage.gaussian_filter(high, 0.7)
    write_material(OUT, 'aircraft/%s/' % NAME, 'cars', rgb, high, shine, 120, finish)


def small_skins():
    """The propeller's laminated walnut: seven plies across each face of a blade, close in colour, the grain along it."""
    W = 256
    col, row = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(W) + 0.5) / W)
    ply = np.floor(np.abs(row - 0.5) / 0.4 * 7).astype(int)
    edge = np.abs((np.abs(row - 0.5) / 0.4 * 7 + 0.5) % 1 - 0.5)
    tone = np.where(ply % 2 == 0, 1.0, 1.18) * (1 + 0.05 * np.sin(ply * 2.4))
    grain = 1 + 0.07 * noise((W, W), (4, 90)) + 0.04 * noise((W, W), (2, 40))
    wood = np.array((46, 29, 18), np.float32) * (tone * grain * (1 - 0.18 * near(edge, 0.06)))[..., None]
    write_material(OUT, 'aircraft/%s/' % NAME, 'wood', wood, 0.15 * noise((W, W), (4, 90)), np.full((W, W), 40, np.float32),
                   150, (1.0, 1.5, 2.0))


def material(name, normal=False, roughness=2, specularity=1.0):
    lines = ['diffusemap aircraft/%s/%s' % (NAME, name), 'roughness %g' % roughness, 'hardness 1.5',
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
        f.write('\n'.join(head + ['usemtl materials/gunsteel'] + steel + ['usemtl woods/spruce'] + stock) + '\n')
    shutil.copyfile(os.path.join(SRC, 'post.obj'), os.path.join(OUT, 'post.obj'))

    # the default is L 30 as she was delivered in 1916: clear-doped cotton all over, the cross and a dark number on
    # the bare cloth. The hull below the widest line is a material of its own, wearing the same picture, so that a
    # livery can dope it.
    cotton = fabric('hull', COTTON, -0.16, (1.0, 1.5, 0.8), 36, 90)
    for end in ('.mat', '_norm.jpg', '_spec.png'):        # its maps are found by the material's name
        shutil.copyfile(os.path.join(OUT, 'hull' + end), os.path.join(OUT, 'hull_lower' + end))
    markings_skin('markings', cotton, (1.0, 1.5, 0.8), 90, None, (30, 30, 32))
    fins_skin('fins', COTTON, (1.0, 1.5, 0.8), 36, 90, None)
    # the livery of the night raiders of 1917: dull black dope from the keel to above the widest line, and the fins
    black = fabric('hull_black', DOPE, 0.22, (1.0, 1.5, 0.6), 14, 110)
    markings_skin('markings-black', black, (1.0, 1.5, 0.6), 110)
    fins_skin('fins-black', DOPE, (1.0, 1.5, 0.6), 14, 110)
    with open(os.path.join(OUT, 'black.skin'), 'w') as f:
        f.write('# The L 30 as the night raiders of 1917 were doped: dull black from the keel to above the widest line '
                'and over the fins, the cotton left clear on top, with the cross on a pale field and a pale number.\n')
        for old, new in (('hull_lower', 'hull_black'), ('markings', 'markings-black'), ('fins', 'fins-black')):
            f.write('aircraft/%s/%s,aircraft/%s/%s\n' % (NAME, old, NAME, new))
    cars_skin((1.0, 1.0, 1.0))
    small_skins()
    with open(os.path.join(OUT, 'model.cfg'), 'w') as f:
        f.write('{\n"type" "eye"\n"origin" "59 0 -14.7"\n}\n')


if __name__ == '__main__':
    main()
