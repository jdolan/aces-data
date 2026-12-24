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
import math, os, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
AIRCRAFT = os.path.join(DATA, 'target', 'aces', 'models', 'aircraft')
NAME = 'zeppelin-l30'
OUT = os.path.join(AIRCRAFT, NAME)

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
            faces.append('usemtl aircraft/%s/%s' % (NAME, material))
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


def cylinder(mesh, material, a, b, r, sides=8, uv=(0.5, 0.5)):
    """A rod from a to b, capped."""
    a, b = np.array(a, float), np.array(b, float)
    d = unit(b - a)
    u = unit(np.cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (1, 0, 0)))
    w = np.cross(d, u)
    ring = [math.cos(t) * u + math.sin(t) * w for t in np.linspace(0, 2 * math.pi, sides + 1)]
    for i in range(sides):
        n0, n1 = ring[i], ring[i + 1]
        mesh.quad(material, (a + r * n0, uv, n0), (b + r * n0, uv, n0), (b + r * n1, uv, n1), (a + r * n1, uv, n1))
        mesh.tri(material, [(a, uv, -d), (a + r * n1, uv, -d), (a + r * n0, uv, -d)])
        mesh.tri(material, [(b, uv, d), (b + r * n0, uv, d), (b + r * n1, uv, d)])


def box(mesh, material, lo, hi, uv=(0.5, 0.5)):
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
                pts.append((p, uv, n))
            mesh.quad(material, *pts)


# ---------------------------------------------------------------------------------------------------
# The hull

def sag(x):
    """How deep the fabric sags between girders, as a share of the radius: shallow at the frames."""
    bay = ((np.asarray(x) + 99.0) / FRAME) % 1.0
    return 0.006 + 0.012 * np.sin(math.pi * bay)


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


def hull(mesh):
    xs = np.unique(np.concatenate([np.arange(-99, 99.01, 1.25), np.arange(84, 99.01, 0.5), [0.0, STERN]]))
    xs = xs[xs >= STERN]
    for material, x0, part in (('hull_aft', -99.0, xs[xs <= 0]), ('hull_fore', 0.0, xs[xs >= 0])):
        for k in range(GIRDERS):
            s = np.linspace(0, 1, SUB + 1)
            X = np.repeat(part[:, None], len(s), 1)
            S = np.repeat(s[None, :], len(part), 0)
            P = hull_point(X, k, S)
            mid = 2 * math.pi * (k + S) / GIRDERS
            lean = np.where(X > 45, (X - 45) / 30.0, np.where(X < -33, (X + 33) / 150.0, 0.0))
            outward = unit(np.stack([lean, np.sin(mid), -np.cos(mid)], -1))
            N = grid_normals(P, outward)
            UV = np.stack([(X - x0) / 99.0, (k + S) / GIRDERS], -1)
            grid(mesh, material, P, UV, N)
    # the stern's end, closed
    astern = np.array((-1.0, 0.0, 0.0))
    for k in range(GIRDERS):
        s = np.linspace(0, 1, SUB + 1)
        rim = hull_point(np.full(len(s), STERN), k, s)
        for i in range(SUB):
            mesh.tri('metal', [((STERN, 0.0, 0.0), (0.5, 0.5), astern), (rim[i], (0.5, 0.5), astern),
                               (rim[i + 1], (0.5, 0.5), astern)])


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
            root = np.array((root_x, float(radius(root_x)) * math.sin(a), -float(radius(root_x)) * math.cos(a)))
            cylinder(mesh, 'metal', np.array((tip_x, 0.0, 0.0)) + 12.2 * out, root, 0.04, 4)


# ---------------------------------------------------------------------------------------------------
# The cars

# name: (centre, length, width, height, its band of the cars' skin (v from, v to))
CARS = {
    'forward': ((58.0, 0.0, -15.4), 13.5, 3.0, 2.9, (0.70, 1.0)),
    'after': ((-59.0, 0.0, -14.4), 12.0, 3.0, 2.9, (0.40, 0.70)),
    'port': ((-9.0, 12.6, -13.2), 7.0, 2.1, 2.3, (0.20, 0.40)),
    'starboard': ((-9.0, -12.6, -13.2), 7.0, 2.1, 2.3, (0.20, 0.40)),
}
# the outriggers' gearboxes, which their propellers turn on
GEARBOXES = [(-60.0, 13.6, -9.8), (-60.0, -13.6, -9.8)]


def lofted(mesh, material, centre, length, width, height, band, nose=2.6, tail=1.7):
    """A car's streamlined hull: a blunt bow, a tapered stern, its sides flattened."""
    t = np.linspace(-1, 1, 33)
    f = np.where(t > 0, np.power(np.clip(1 - np.abs(t) ** nose, 0, 1), 1 / nose),
                 np.power(np.clip(1 - np.abs(t) ** tail, 0, 1), 1 / tail))
    f = np.maximum(f, 0.14)
    a = np.linspace(0, 2 * math.pi, 33)
    ex = 3.0
    cy = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / ex)
    cz = -np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / ex)
    X = centre[0] + t[:, None] * length / 2 + 0 * a[None, :]
    Y = centre[1] + f[:, None] * width / 2 * cy[None, :]
    Z = centre[2] + f[:, None] * height / 2 * cz[None, :]
    P = np.stack([X, Y, Z], -1)
    outward = unit(np.stack([0.6 * t[:, None] ** 5 + 0 * X, (Y - centre[1]) / width, (Z - centre[2]) / height], -1))
    N = grid_normals(P, outward)
    UV = np.stack([(t[:, None] + 1) / 2 + 0 * X, band[0] + (band[1] - band[0]) * a[None, :] / (2 * math.pi) + 0 * X], -1)
    grid(mesh, material, P, UV, N)
    for end, sign in ((0, -1.0), (len(t) - 1, 1.0)):
        mid = np.array((X[end, 0], centre[1], centre[2]))
        normal = np.array((sign, 0.0, 0.0))
        for j in range(len(a) - 1):
            mesh.tri(material, [(mid, (0.99, band[0]), normal), (P[end, j], UV[end, j], normal),
                                (P[end, j + 1], UV[end, j + 1], normal)])


def roof(name, x):
    """The height of a car's roof at x, as lofted() draws it."""
    (cx, _, cz), length, _, height, _ = CARS[name]
    t = 2 * (x - cx) / length
    n = 2.6 if t > 0 else 1.7
    return cz + height / 2 * max(0.14, (1 - abs(t) ** n) ** (1 / n))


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
    for name, (c, length, width, height, band) in CARS.items():
        lofted(mesh, 'cars', c, length, width, height, band)
        cx, cy, cz = c
        # the struts up to the hull, and a wire crossing each pair
        for dx in (-0.3 * length, 0.3 * length):
            for dy in (-0.35 * width, 0.35 * width):
                foot = (cx + dx, cy + dy, cz + height / 2 - 0.15)
                cylinder(mesh, 'metal', foot, hull_at(cx + dx * 1.15, cy + 2 * dy, foot[2]), 0.11)
            cylinder(mesh, 'metal', (cx + dx, cy - 0.4 * width, cz + height / 2 - 0.2),
                     hull_at(cx - dx, cy + 0.6 * width, cz), 0.035, 4)
        # exhaust pipes along the engine cars, and a radiator over each engine's end
        if name != 'forward':
            for side in (-1, 1):
                cylinder(mesh, 'metal', (cx - 0.35 * length, cy + side * (width / 2 + 0.05), cz + 0.55),
                         (cx + 0.05 * length, cy + side * (width / 2 + 0.05), cz + 0.55), 0.09)
        rx = cx + (0.28 * length if name != 'forward' else -0.22 * length)
        box(mesh, 'radiator', (rx - 0.12, cy - 0.75, cz + height / 2 - 0.1), (rx + 0.12, cy + 0.75, cz + height / 2 + 0.95))
    # the propellers' shafts astern of the cars
    for x0, x1, y, z in ((51.6, 50.4, 0.0, -15.4), (-12.3, -13.0, 12.6, -13.2), (-12.3, -13.0, -12.6, -13.2),
                         (-64.8, -66.2, 0.0, -14.4)):
        cylinder(mesh, 'metal', (x0, y, z), (x1, y, z), 0.16)
    # the outriggers: a gearbox on struts from the hull's side, and its shaft from the after car
    for gx, gy, gz in GEARBOXES:
        side = 1 if gy > 0 else -1
        lofted(mesh, 'cars', (gx, gy, gz), 2.2, 0.9, 0.9, (0.0, 0.2))
        for dx, dz in ((-3.0, 1.5), (3.0, 1.5), (0.0, -3.0)):
            cylinder(mesh, 'metal', (gx, gy, gz), hull_at(gx + dx, gy, gz + dz), 0.14)
        cylinder(mesh, 'metal', (gx + 0.5, gy - side * 0.4, gz), (-56.0, side * 1.3, -13.9), 0.09)
        cylinder(mesh, 'metal', (gx, gy, gz), (gx - 1.45, gy, gz), 0.14)


def platforms(mesh):
    """The bow gunner's platform and its rail, the stern gunner's cockpit, the after car's hatch, and the
    keel's walk."""
    hatch(mesh)
    top = float(radius(70.0))
    box(mesh, 'metal', (68.2, -1.4, top - 0.45), (72.0, 1.4, top + 0.05))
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
            mesh.quad('cars', (p(a0, -0.7), (0.1, 0.05), n0), (p(a1, -0.7), (0.2, 0.05), n1),
                      (p(a1, 0.45), (0.2, 0.15), n1), (p(a0, 0.45), (0.1, 0.15), n0))
    # the tub's floor
    for i in range(20):
        a0, a1 = 2 * math.pi * i / 20, 2 * math.pi * (i + 1) / 20
        up = np.array((0.0, 0.0, 1.0))
        rim = [np.array((-98.05 + 0.8 * math.cos(a), 0.8 * math.sin(a), -0.7)) for a in (a0, a1)]
        for n in (up, -up):
            mesh.tri('metal', [((-98.05, 0.0, -0.7), (0.5, 0.5), n), (rim[0], (0.5, 0.5), n), (rim[1], (0.5, 0.5), n)])
    for x0 in np.arange(-70.0, 65.0, 5.0):
        x1 = x0 + 5.0
        cylinder(mesh, 'metal', (x0, 0.0, -float(radius(x0)) - 0.2), (x1, 0.0, -float(radius(x1)) - 0.2), 0.22, 6)


# ---------------------------------------------------------------------------------------------------
# The propeller: a two-bladed wooden Lorenzen, 5.5 m, about the x axis

def propeller():
    mesh = Mesh()
    radii = np.linspace(0.18, 2.75, 14)
    for turn in (0.0, math.pi):
        sections = []
        for r in radii:
            t = (r - 0.18) / 2.57
            chord = 0.16 + 0.3 * math.sin(math.pi * min(0.96, 0.08 + 0.9 * t)) ** 0.8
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


def hull_skin(material, x0):
    """The hull's paint over x0 to x0 + 99 m: black dope beneath and on its sides, its back left grey, its
    girders and frames, its crosses and number, and the soot of its engines."""
    W = H = 2048
    col, row = np.meshgrid((np.arange(W, dtype=np.float32) + 0.5) / W, (np.arange(H, dtype=np.float32) + 0.5) / H)
    x = x0 + col * 99.0
    v = 1.0 - row
    a = v * 2 * math.pi                                   # round from the underside toward port
    r = radius(x).astype(np.float32)
    height = -np.cos(a)
    girder = np.abs((v * GIRDERS + 0.5) % 1 - 0.5) * (2 * math.pi * r / GIRDERS)
    frame = np.abs(((x + 99.0) / FRAME + 0.5) % 1 - 0.5) * FRAME
    stringer = np.abs(((x + 99.0) / 2.5 + 0.5) % 1 - 0.5) * 2.5

    dope = smooth(0.42, 0.36, height + 0.03 * noise((H, W), (30, 90)))
    top = np.array((112, 106, 92), np.float32)
    belly = np.array((30, 31, 36), np.float32)
    rgb = top + (belly - top) * dope[..., None]
    # each panel of fabric its own shade, mottled, with rain's streaks running down from the back
    panel = RNG.random((21, GIRDERS + 1)).astype(np.float32)
    rgb *= (0.9 + 0.2 * panel[np.clip(((x + 99.0) / FRAME).astype(int), 0, 20), (v * GIRDERS).astype(int)])[..., None]
    rgb *= (1 + 0.08 * noise((H, W), (160, 160)) + 0.05 * noise((H, W), (20, 20)) + 0.035 * noise((H, W), (3, 3)))[..., None]
    streak = np.clip(noise((H, W), (220, 9)) - 0.35, 0, 1) * smooth(-0.9, 0.6, height)
    rgb *= (1 - 0.35 * streak)[..., None]
    for _ in range(70):                                   # patches
        cx, cy = RNG.random() * W, RNG.random() * H
        hw, hh = RNG.integers(8, 40), RNG.integers(8, 40)
        rgb[max(0, int(cy - hh)):int(cy + hh), max(0, int(cx - hw)):int(cx + hw)] *= 1.0 + 0.18 * (RNG.random() - 0.35)
    for ex, ea in SOOT:                                   # soot astern of the engines
        d = np.abs(np.angle(np.exp(1j * (a - ea))))
        soot = smooth(ex + 1, ex - 3, x) * np.exp(-np.clip(ex - x, 0, None) / 22.0) * near(d, math.radians(16))
        soot *= 0.75 + 0.25 * noise((H, W), (12, 120))
        rgb *= (1 - 0.55 * np.clip(soot, 0, 1))[..., None]
    # the girders and frames under the fabric, and the lacing along them
    thick = smooth(2.0, 7.0, r)                           # the lines fade where the hull is thin, and crowd them
    rgb *= (1 - thick * (0.3 * near(girder, 0.07) + 0.22 * near(frame, 0.08) + 0.07 * near(stringer, 0.04)))[..., None]
    rgb *= (1 + 0.22 * thick * near(girder - 0.16, 0.05) * (1 - 0.6 * dope))[..., None]

    # the crosses near the bow on either side, and its number ahead of them
    worn = 1 + 0.1 * noise((H, W), (25, 25))
    mask = lettering('L 30', (900, 300))
    for side, at in ((1, math.pi / 2), (-1, 3 * math.pi / 2)):
        dv = np.angle(np.exp(1j * (a - at))) * r
        white, black = cross(x - 56.0, dv, 3.6, 99.0 / W)
        rgb = paint(rgb, white, (176, 172, 160), worn)
        rgb = paint(rgb, black, (14, 14, 16), worn)
        # read from outside: on the port side the bow is to the reader's left, and up is round toward the back
        tu = (78.0 - x) / 10.0 if side > 0 else (x - 68.0) / 10.0
        tv = 0.5 - dv * side / 3.4
        inside = (tu >= 0) & (tu < 1) & (tv >= 0) & (tv < 1) & (np.abs(dv) < 3)
        m = np.zeros((H, W), np.float32)
        m[inside] = mask[(tv[inside] * 299).astype(int), (tu[inside] * 899).astype(int)]
        rgb = paint(rgb, m, (176, 172, 160), worn)
    save(rgb, material + '.jpg')

    bumps = (thick * (0.05 * near(girder, 0.09) + 0.035 * near(frame, 0.1) + 0.008 * near(stringer, 0.05)
                      + 0.0015 * noise((H, W), (2, 2)) + 0.004 * noise((H, W), (14, 40)))).astype(np.float32)
    normal_map(bumps, 99.0 / W, 2 * math.pi * np.maximum(r, 1.5) / H, os.path.join(OUT, material + '_norm.jpg'))


def fins_skin():
    """The fins and control surfaces, both faces alike: black dope, ribs, and a cross on each."""
    W = H = 1024
    col, row = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H)
    x = -97.0 + col * 37.0
    s = (1.0 - row) * 13.0
    rgb = np.broadcast_to(np.array((30, 31, 36), np.float32), (H, W, 3)).copy()
    rib = np.abs(((x + 97.0) / 1.5 + 0.5) % 1 - 0.5) * 1.5
    rgb *= (1 + 0.08 * noise((H, W), (80, 80)) + 0.05 * noise((H, W), (6, 6)))[..., None]
    rgb *= (1 - 0.3 * near(rib, 0.05) + 0.25 * near(rib - 0.12, 0.05) - 0.75 * near(x - HINGE, 0.12))[..., None]
    worn = 1 + 0.1 * noise((H, W), (20, 20))
    white, black = cross(x + 77.5, s - 9.0, 2.6, 37.0 / W)
    rgb = paint(rgb, white, (176, 172, 160), worn)
    rgb = paint(rgb, black, (14, 14, 16), worn)
    save(rgb, 'fins.jpg')
    bumps = (0.03 * near(rib, 0.07) + 0.001 * noise((H, W), (2, 2))).astype(np.float32)
    normal_map(bumps, 37.0 / W, 13.0 / H, os.path.join(OUT, 'fins_norm.jpg'))


def cars_skin():
    """The cars' sheet metal, riveted, with windows in the forward and after cars."""
    W, H = 2048, 1024
    col, row = np.meshgrid((np.arange(W) + 0.5) / W, (np.arange(H) + 0.5) / H)
    v = 1.0 - row
    rgb = np.broadcast_to(np.array((84, 86, 90), np.float32), (H, W, 3)).copy()
    rgb *= (1 + 0.12 * noise((H, W), (60, 120)) + 0.05 * noise((H, W), (5, 5)))[..., None]
    seams = np.abs((col * 14 + 0.5) % 1 - 0.5) * (W / 14)
    rgb *= (1 - 0.3 * near(seams, 1.5))[..., None]
    rivets = near(seams - 6, 1.4) * near(np.abs((row * 90 + 0.5) % 1 - 0.5) * (H / 90), 1.4)
    rgb *= (1 + 0.5 * rivets)[..., None]
    bumps = 0.004 * near(seams, 3) + 0.003 * rivets + 0.0008 * noise((H, W), (3, 3))
    glass = np.zeros((H, W), bool)
    for band, spans, length in (((0.70, 1.0), (0.42, 0.93), 13.5), ((0.40, 0.70), (0.35, 0.65), 12.0)):
        t = (v - band[0]) / (band[1] - band[0])          # round the car, from its underside
        inband = (t >= 0) & (t < 1)
        for side in (t, 1 - t):
            pane = inband & (side > 0.29) & (side < 0.37) & (col > spans[0]) & (col < spans[1])
            pane &= np.abs((col * length / 0.9 + 0.5) % 1 - 0.5) > 0.07
            glass |= pane
    frames = ndimage.binary_dilation(glass, iterations=4) & ~glass
    rgb[frames] *= 0.45
    rgb[glass] = np.array((58, 70, 84), np.float32) + (40 * noise((H, W), (8, 60))[glass])[..., None]
    bumps[glass] -= 0.004
    # soot toward the after ends
    rgb *= (1 - 0.45 * np.clip(1 - col / 0.35, 0, 1) * (0.7 + 0.3 * noise((H, W), (30, 100))))[..., None]
    save(rgb, 'cars.jpg')
    normal_map(bumps.astype(np.float32), 0.006, 0.009, os.path.join(OUT, 'cars_norm.jpg'))


def small_skins():
    W = 256
    col, row = np.meshgrid(np.arange(W) / W, np.arange(W) / W)
    lamina = np.abs((row * 9 + 0.04 * noise((W, W), (40, 8))) % 1 - 0.5)
    wood = np.array((104, 66, 34), np.float32) * (0.78 + 0.5 * lamina + 0.1 * noise((W, W), (3, 60)))[..., None]
    save(wood, 'wood.jpg')
    save(np.array((40, 42, 46), np.float32) * (1 + 0.12 * noise((W, W), (9, 9)))[..., None], 'metal.jpg')
    core = np.abs((col * 40) % 1 - 0.5)
    save(np.array((96, 92, 84), np.float32) * (0.35 + 1.2 * core)[..., None], 'radiator.jpg')


def material(name, normal=False, roughness=2, specularity=1.0):
    lines = ['diffusemap aircraft/%s/%s' % (NAME, name), 'roughness %g' % roughness, 'hardness 1.5',
             'specularity %g' % specularity]
    if normal:
        lines.append('normalmap aircraft/%s/%s_norm' % (NAME, name))
    with open(os.path.join(OUT, name + '.mat'), 'w') as f:
        f.write('{\n' + ''.join('\t%s\n' % l for l in lines) + '}\n')


def main():
    os.makedirs(OUT, exist_ok=True)
    for old in ('texture.jpg', 'texture.mat', 'gondola.jpg', 'gondola.mat'):
        if os.path.exists(os.path.join(OUT, old)):
            os.remove(os.path.join(OUT, old))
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

    # the gunners' Parabellum, the Rumpler's, on its pillar
    for src, dst in (('observer-gun.obj', 'gun.obj'), ('observer-post.obj', 'post.obj')):
        shutil.copyfile(os.path.join(AIRCRAFT, 'rumpler-c4', src), os.path.join(OUT, dst))

    hull_skin('hull_fore', 0.0)
    hull_skin('hull_aft', -99.0)
    fins_skin()
    cars_skin()
    small_skins()
    material('hull_fore', normal=True, specularity=0.6)
    material('hull_aft', normal=True, specularity=0.6)
    material('fins', normal=True, specularity=0.6)
    material('cars', normal=True, specularity=1.0)
    material('wood', specularity=2.0)
    material('metal', specularity=1.0)
    material('radiator', roughness=3)
    with open(os.path.join(OUT, 'model.cfg'), 'w') as f:
        f.write('{\n"type" "eye"\n"origin" "59 0 -14.7"\n}\n')


if __name__ == '__main__':
    main()
