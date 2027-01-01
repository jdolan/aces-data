#!/usr/bin/env python3
"""
The Lewis gun that every aircraft wears: this repository's own model, built here from its published shape, as the air
services flew it: the barrel bare over its gas cylinder, no radiator or casing, a spade grip behind, and the pan of
97 rounds, or of 47 on the early aircraft. One closed mesh, wound to be seen from outside, on one material,
aircraft/common/lewis, whose pictures are painted here too.

    aclewis.py --paint          paints target/aces/models/aircraft/common/lewis
    aclewis.py AIRCRAFT [...]   sets the gun at each of the aircraft's muzzles, in place of its own

A gun's own frame is (s, u, w): metres aft of its muzzle, up from its barrel's axis, and to the left. Run it after an
aircraft's other steps and before acocclusion.py, with Python's -I; needs numpy, scipy and Pillow. Run it again and
nothing moves: an airframe that wears the gun is left.
"""
import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
import acjson
from rewood import MODELS, pieces, read_obj

MATERIAL = 'aircraft/common/lewis'
UNITS = 64                          # to the metre, a gunner's gun's
SIZE = 1024

# the picture's regions, in pixels from its top left
METAL = (0, 0, 1024, 400)          # plain blued steel: u along a part, v about it
SIDE = (0, 400, 704, 668)          # the receiver's sides, flat: s from SIDE_S, u from SIDE_U
FLUTES = (0, 672, 1024, 768)       # the pan's wall: once about it
TOP = (0, 772, 252, 1024)          # the pan's lid, flat
WOOD = (260, 772, 516, 1024)
DARK = (524, 772, 588, 836)        # the bore
RIGHT = (596, 772, 1020, 936)      # the receiver's right side, as it is seen from the right
SIDE_S, SIDE_U = (0.63, 0.99), (-0.088, 0.050)
METRES = 0.55                      # of a part's length across METAL
FLUTE_COUNT = 40
DRUM = {97: 0.070, 47: 0.040}      # the pan's height, its rounds
DRUM_R, DRUM_S, DRUM_U = 0.104, 0.765, 0.042

# the receiver's side, (s, u)
RECEIVER = [(0.66, -0.050), (0.672, -0.062), (0.90, -0.062), (0.936, -0.048), (0.936, 0.018), (0.905, 0.034),
            (0.70, 0.034), (0.66, 0.026)]
SCREWS = [(0.690, 0.010), (0.690, -0.036), (0.905, 0.004), (0.918, -0.034), (0.812, -0.046), (0.752, 0.018)]


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


class Gun:
    """The triangles of a gun in its own frame, each corner its point, normal and place in the picture."""

    def __init__(self):
        self.tris = []

    def tri(self, p, n, t):
        p = [np.asarray(a, float) for a in p]
        if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) < 1e-12:
            return
        self.tris.append((p, [np.asarray(a, float) for a in n], list(t)))

    def quad(self, p, n, t):
        self.tri([p[0], p[1], p[2]], [n[0], n[1], n[2]], [t[0], t[1], t[2]])
        self.tri([p[0], p[2], p[3]], [n[0], n[2], n[3]], [t[0], t[2], t[3]])

    def lathe(self, origin, axis, side, profile, segments=20, region=METAL, shade=0.0):
        """Turns a profile of (along, radius) about an axis. A profile runs from front to back along the outside:
        its normals then stand out of it, and a step or a bore faces as it is drawn."""
        o, a, e1 = np.asarray(origin, float), unit(axis), unit(side)
        e2 = np.cross(a, e1)
        radial = lambda k: e1 * math.cos(2 * math.pi * k / segments) + e2 * math.sin(2 * math.pi * k / segments)
        length = 0.0
        for (h0, r0), (h1, r1) in zip(profile, profile[1:]):
            d = math.hypot(h1 - h0, r1 - r0)
            if d < 1e-9:
                continue
            na, nr = -(r1 - r0) / d, (h1 - h0) / d
            rect = DARK if region == DARK else region
            for k in range(segments):
                e, f = radial(k), radial(k + 1)
                p = [o + a * h0 + e * r0, o + a * h1 + e * r1, o + a * h1 + f * r1, o + a * h0 + f * r0]
                n = [a * na + e * nr, a * na + e * nr, a * na + f * nr, a * na + f * nr]
                if rect == METAL:
                    u0, u1 = (shade + length) / METRES, (shade + length + d) / METRES
                    v0, v1 = 0.05 + 0.9 * k / segments, 0.05 + 0.9 * (k + 1) / segments
                    t = [at(METAL, u0 % 1.0, v0), at(METAL, u0 % 1.0 + (u1 - u0), v0),
                         at(METAL, u0 % 1.0 + (u1 - u0), v1), at(METAL, u0 % 1.0, v1)]
                else:
                    c = [(0.15, 0.15), (0.85, 0.2), (0.85, 0.85), (0.15, 0.8)]
                    t = [at(rect, *x) for x in c]
                self.quad(p, n, t)
            length += d

    def prism(self, outline, half, chamfer=0.004, region=METAL, centre=0.0):
        """A plate of a side outline of (s, u), so thick to either side, its edges chamfered."""
        pts = np.array(outline, float)
        area = 0.5 * np.sum(pts[:, 0] * np.roll(pts[:, 1], -1) - np.roll(pts[:, 0], -1) * pts[:, 1])
        if area < 0:
            pts = pts[::-1]
        n = len(pts)
        edge = np.array([unit(pts[(i + 1) % n] - pts[i]) for i in range(n)])
        out = np.array([(e[1], -e[0]) for e in edge])
        inner = []
        for i in range(n):
            a, b = out[i - 1], out[i]
            m = unit(a + b)
            inner.append(pts[i] - m * chamfer / max(np.dot(m, b), 0.35))
        inner = np.array(inner)
        lo, hi = pts.min(0), pts.max(0)

        def flat(q):
            if region == SIDE:
                return at(SIDE, (q[0] - SIDE_S[0]) / (SIDE_S[1] - SIDE_S[0]),
                          (SIDE_U[1] - q[1]) / (SIDE_U[1] - SIDE_U[0]))
            if region == METAL:
                return at(METAL, 0.3 + (q[0] - lo[0]) / METRES, 0.05 + (q[1] - lo[1]) * 2.0)
            return at(region, 0.05 + 0.9 * (q[0] - lo[0]) / max(hi[0] - lo[0], 1e-6),
                      0.05 + 0.9 * (q[1] - lo[1]) / max(hi[1] - lo[1], 1e-6))

        def p3(q, w):
            return (q[0], q[1], centre + w)

        def facing(q, sign):
            if region == SIDE and sign < 0:
                return at(RIGHT, 1.0 - (q[0] - SIDE_S[0]) / (SIDE_S[1] - SIDE_S[0]),
                          (SIDE_U[1] - q[1]) / (SIDE_U[1] - SIDE_U[0]))
            return flat(q)

        for sign in (1.0, -1.0):
            face = (0.0, 0.0, sign)
            for i, j, k in ears(inner):
                self.tri([p3(inner[x], sign * half) for x in (i, j, k)], [face] * 3,
                         [facing(inner[x], sign) for x in (i, j, k)])
            for i in range(n):
                j = (i + 1) % n
                nn = unit((out[i][0], out[i][1], sign))
                self.quad([p3(inner[i], sign * half), p3(pts[i], sign * (half - chamfer)),
                           p3(pts[j], sign * (half - chamfer)), p3(inner[j], sign * half)], [nn] * 4,
                          [facing(inner[i], sign), facing(pts[i], sign), facing(pts[j], sign), facing(inner[j], sign)])
        for i in range(n):
            j = (i + 1) % n
            nn = (out[i][0], out[i][1], 0.0)
            self.quad([p3(pts[i], half - chamfer), p3(pts[i], -(half - chamfer)),
                       p3(pts[j], -(half - chamfer)), p3(pts[j], half - chamfer)], [nn] * 4,
                      [flat(pts[i]), flat(pts[i] + 0.004), flat(pts[j] + 0.004), flat(pts[j])])

    def rod(self, path, radius, segments=8, region=METAL):
        """A round bar along a path of (s, u, w), capped."""
        path = [np.array(p, float) for p in path]
        rings, side = [], None
        for i, p in enumerate(path):
            d = unit(path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)])
            ref = side if side is not None else np.array((0.0, 0.0, 1.0))
            if abs(np.dot(ref, d)) > 0.9:
                ref = np.array((0.0, 1.0, 0.0))
            side = unit(ref - d * np.dot(ref, d))
            other = np.cross(d, side)
            rings.append([(p, side * math.cos(2 * math.pi * k / segments) + other * math.sin(2 * math.pi * k / segments))
                          for k in range(segments)])
        for i in range(len(rings) - 1):
            for k in range(segments):
                j = (k + 1) % segments
                c = [rings[i][k], rings[i + 1][k], rings[i + 1][j], rings[i][j]]
                t = [at(region, 0.1 + 0.8 * x / len(rings), 0.1 + 0.8 * y / segments)
                     for x, y in ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))]
                self.quad([p + e * radius for p, e in c], [e for _, e in c], t)
        for ring, d in ((rings[0], unit(path[0] - path[1])), (rings[-1], unit(path[-1] - path[-2]))):
            middle = ring[0][0]
            for k in range(segments):
                j = (k + 1) % segments
                self.tri([middle, ring[k][0] + ring[k][1] * radius, ring[j][0] + ring[j][1] * radius], [d] * 3,
                         [at(region, 0.5, 0.5), at(region, 0.4, 0.4), at(region, 0.6, 0.4)])

    def pan(self, rounds):
        """The magazine: a drum on its post, its wall fluted a round's width, its lid flat with a raised boss."""
        h, r = DRUM[rounds], DRUM_R
        u0, u1 = DRUM_U, DRUM_U + h
        steps = []
        for k in range(FLUTE_COUNT):
            steps += [(k + a, b) for a, b in ((0.00, 0.0), (0.30, 0.0), (0.42, 1.0), (0.88, 1.0))]
        steps.append((FLUTE_COUNT, 0.0))
        angle = lambda x: 2 * math.pi * x / FLUTE_COUNT
        point = lambda a, rr, u: (DRUM_S + rr * math.cos(a), u, rr * math.sin(a))
        deep = 0.0065
        lip = 0.006
        for (x0, t0), (x1, t1) in zip(steps, steps[1:]):
            a0, a1 = angle(x0), angle(x1)
            r0, r1 = r - deep + deep * t0, r - deep + deep * t1
            p = [point(a0, r0, u0 + lip), point(a1, r1, u0 + lip), point(a1, r1, u1 - lip), point(a0, r0, u1 - lip)]
            nn = unit(np.cross(np.subtract(p[1], p[0]), np.subtract(p[3], p[0])))
            mid = np.mean(p, axis=0) - (DRUM_S, 0, 0)
            if nn[0] * mid[0] + nn[2] * mid[2] < 0:
                nn = -nn
            t = [at(FLUTES, x0 / FLUTE_COUNT, 0.9), at(FLUTES, x1 / FLUTE_COUNT, 0.9),
                 at(FLUTES, x1 / FLUTE_COUNT, 0.1), at(FLUTES, x0 / FLUTE_COUNT, 0.1)]
            self.quad(p, [nn] * 4, t)
            # the rims above and below the flutes, and the ledges that the flutes are cut into
            for ua, ub, up in ((u0, u0 + lip, False), (u1 - lip, u1, True)):
                q = [point(a0, r, ua), point(a1, r, ua), point(a1, r, ub), point(a0, r, ub)]
                nn = [unit((math.cos(a), 0, math.sin(a))) for a in (a0, a1, a1, a0)]
                self.quad(q, nn, [at(FLUTES, x0 / FLUTE_COUNT, 0.05), at(FLUTES, x1 / FLUTE_COUNT, 0.05),
                                  at(FLUTES, x1 / FLUTE_COUNT, 0.02), at(FLUTES, x0 / FLUTE_COUNT, 0.02)])
                ledge = ub if not up else ua
                face = (0.0, 1.0 if not up else -1.0, 0.0)
                q = [point(a0, r0, ledge), point(a0, r, ledge), point(a1, r, ledge), point(a1, r1, ledge)]
                self.quad(q, [face] * 4, [at(FLUTES, x0 / FLUTE_COUNT, 0.04)] * 4)
            # the lid and the floor
            for u, face, order in ((u1, (0.0, 1.0, 0.0), 1), (u0, (0.0, -1.0, 0.0), -1)):
                corners = [(DRUM_S, u, 0.0), point(a0, r, u), point(a1, r, u)]
                t = [at(TOP, 0.5, 0.5)] + [at(TOP, 0.5 - 0.5 * math.sin(a), 0.5 + 0.5 * math.cos(a)) for a in (a0, a1)]
                self.tri(corners, [face] * 3, t)
        self.lathe((DRUM_S, u1 + 0.011, 0), (0, -1, 0), (1, 0, 0),
                   [(0, 0), (0, 0.017), (0.003, 0.022), (0.011, 0.023)], 24)
        self.lathe((DRUM_S, u1 + 0.019, 0), (0, -1, 0), (1, 0, 0), [(0, 0), (0, 0.007), (0.009, 0.008)], 12)
        # the post under it, and the catch at its front
        self.lathe((DRUM_S, u0 + 0.002, 0), (0, -1, 0), (1, 0, 0), [(0, 0), (0, 0.033), (0.014, 0.033), (0.014, 0)], 20)
        self.prism([(DRUM_S - DRUM_R - 0.012, 0.030), (DRUM_S - DRUM_R + 0.012, 0.030),
                    (DRUM_S - DRUM_R + 0.012, u0), (DRUM_S - DRUM_R - 0.012, u0)], 0.009, 0.002)


def ears(pts):
    """A simple counterclockwise outline's triangles."""
    left = list(range(len(pts)))
    out = []
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    guard = 0
    while len(left) > 3 and guard < 500:
        guard += 1
        for k in range(len(left)):
            i, j, m = left[k - 1], left[k], left[(k + 1) % len(left)]
            if cross(pts[i], pts[j], pts[m]) <= 0:
                continue
            if any(cross(pts[i], pts[j], pts[x]) >= 0 and cross(pts[j], pts[m], pts[x]) >= 0
                   and cross(pts[m], pts[i], pts[x]) >= 0 for x in left if x not in (i, j, m)):
                continue
            out.append((i, j, m))
            left.pop(k)
            break
    out.append(tuple(left))
    return out


def at(rect, x, y):
    """A place in the picture, x and y across a region from its top left, as an OBJ's vt."""
    x0, y0, x1, y1 = rect
    return ((x0 + x * (x1 - x0)) / SIZE, 1.0 - (y0 + y * (y1 - y0)) / SIZE)


def build(rounds=97, sight=False):
    """The gun, with its pan of so many rounds; a gunner's has the ring and bead that he aims by."""
    g = Gun()
    s, up, back = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)
    # the barrel, bored at the muzzle, with its mouthpiece and bands
    g.lathe((0, 0, 0), s, up, [(0.032, 0.0), (0.032, 0.0065)], 20, DARK)
    g.lathe((0, 0, 0), s, up, [(0.032, 0.0065), (0.0, 0.0065)], 20, DARK)
    g.lathe((0, 0, 0), s, up, [(0.0, 0.0065), (0.0, 0.0135), (0.022, 0.0145), (0.022, 0.012), (0.66, 0.012),
                               (0.66, 0.0)])
    g.lathe((0, 0, 0), s, up, [(0.36, 0.012), (0.362, 0.017), (0.388, 0.017), (0.39, 0.012)], shade=0.2)
    g.lathe((0, 0, 0), s, up, [(0.585, 0.012), (0.59, 0.024), (0.615, 0.024), (0.62, 0.029), (0.662, 0.029),
                               (0.662, 0.0)], 24, shade=0.3)
    # the gas cylinder under it, and the block at the muzzle that joins them
    g.lathe((0, -0.033, 0), s, up, [(0.075, 0.0), (0.075, 0.0135), (0.088, 0.015), (0.66, 0.015), (0.66, 0.0)],
            shade=0.1)
    g.prism([(0.068, -0.052), (0.112, -0.052), (0.112, -0.016), (0.098, 0.017), (0.068, 0.017)], 0.017, 0.004)
    g.lathe((0.09, -0.062, 0), up, s, [(0.0, 0.0), (0.0, 0.007), (0.012, 0.007)], 10)
    # the receiver, its plates, and the gear casing under it
    g.prism(RECEIVER, 0.026, 0.006, SIDE)
    g.prism([(0.70, -0.020), (0.885, -0.020), (0.885, 0.014), (0.70, 0.014)], 0.0295, 0.0025, SIDE)
    g.prism([(0.70, 0.033), (0.875, 0.033), (0.86, 0.045), (0.71, 0.045)], 0.015, 0.003)
    g.lathe((0.800, -0.082, -0.024), back, up, [(0.0, 0.0), (0.0, 0.027), (0.006, 0.035), (0.042, 0.035),
                                               (0.048, 0.027), (0.048, 0.0)], 28)
    g.lathe((0.800, -0.082, -0.030), back, up, [(0.0, 0.0), (0.0, 0.009), (0.060, 0.009), (0.060, 0.0)], 12)
    # the cocking handle, on the right
    g.rod([(0.835, -0.006, -0.026), (0.835, -0.006, -0.050)], 0.0055)
    g.lathe((0.835, -0.006, -0.064), back, up, [(0.0, 0.0), (0.0, 0.008), (0.004, 0.0105), (0.014, 0.0105),
                                               (0.016, 0.0)], 12)
    # the trigger, its guard, and the wooden pistol grip
    g.rod([(0.852, -0.060, 0), (0.856, -0.092, 0), (0.874, -0.104, 0), (0.902, -0.102, 0), (0.914, -0.064, 0)], 0.0035)
    g.prism([(0.874, -0.060), (0.884, -0.060), (0.880, -0.086), (0.872, -0.088)], 0.0035, 0.001)
    g.prism([(0.906, -0.060), (0.944, -0.058), (0.980, -0.142), (0.972, -0.156), (0.946, -0.154)], 0.0135, 0.008, WOOD)
    # the spade grip: a neck, its loop, and the wood that the hand takes
    g.prism([(0.934, -0.030), (0.978, -0.026), (0.978, 0.006), (0.934, 0.012)], 0.016, 0.004)
    g.rod([(0.972, 0.000, 0), (0.996, 0.018, 0), (1.026, 0.018, 0), (1.040, 0.002, 0), (1.040, -0.070, 0),
           (1.026, -0.086, 0), (0.996, -0.084, 0), (0.972, -0.055, 0), (0.940, -0.050, 0)], 0.0072)
    g.lathe((1.040, -0.008, 0), (0, -1, 0), (1, 0, 0), [(0.0, 0.0), (0.0, 0.0125), (0.052, 0.0125), (0.052, 0.0)], 14,
            WOOD)
    g.pan(rounds)
    # the bead at the muzzle, and a gunner's ring behind it
    top = 0.056 if sight else 0.040
    g.rod([(0.090, 0.012, 0), (0.090, top, 0)], 0.0028, 6)
    g.lathe((0.085, top + 0.004, 0), s, up, [(0.0, 0.0), (0.0, 0.0045), (0.010, 0.0045), (0.010, 0.0)], 8)
    if sight:
        g.rod([(0.648, 0.026, 0), (0.648, 0.040, 0)], 0.0028, 6)
        g.rod([(0.648, 0.056 + 0.022 * math.cos(a), 0.022 * math.sin(a))
               for a in np.linspace(math.pi, -math.pi, 21)], 0.0022, 6)
    return g


def placed(gun, origin, turn, scale=1.0):
    """The gun's triangles in an OBJ's axes (nose, up, left), its muzzle at `origin`, turned by `turn`, each wound so
    that the OBJ draws it from outside."""
    mirror = np.array((-1.0, 1.0, 1.0))
    out = []
    for p, n, t in gun.tris:
        q = [(turn @ (a * mirror) + origin) * scale for a in p]
        m = [unit(turn @ (a * mirror)) for a in n]
        if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), m[0] + m[1] + m[2]) < 0:
            q, m, t = [q[0], q[2], q[1]], [m[0], m[2], m[1]], [t[0], t[2], t[1]]
        out.append((q, m, t))
    return out


# Each aircraft that takes it at a fixed muzzle: the materials its own gun is drawn with, by the last part of their
# names, the box about each muzzle in which a whole piece of them is its gun (metres aft, to either side, and above or
# below), its pan, and with `butt`, the metres aft of the muzzle behind which every face on the gun's line goes too. With
# `source`, the muzzles and the line of the model's own guns, where the new ones are aimed otherwise.
FIXED = {
    'airco-dh2':       dict(materials=('gunsteel',), box=(1.3, 0.16, 0.22), rounds=47),
    'bristol-scout':   dict(materials=('gunsteel', 'walnut', 'casting'), box=(1.35, 0.16, 0.22), rounds=47),
    'nieuport-11':     dict(materials=('gunsteel',), box=(1.3, 0.16, 0.22), rounds=47, butt=0.74),
    'raf-be12':        dict(materials=('lewis3',), box=(1.4, 0.16, 0.25), rounds=97,
                            source=(((2.777, 0.136, 1.019), (2.777, -0.128, 1.019)), (0.857, 0, 0.515))),
    'raf-se5a':        dict(materials=('gunsteel', 'wood1'), box=(1.3, 0.15, 0.2), rounds=97),
    'sopwith-dolphin': dict(materials=('gunsteel', 'pine'), box=(1.4, 0.16, 0.25), rounds=97, through=True),
}
CREDIT = ('The Lewis %s this repository\'s own, built by scripts/aces/aclewis.py and painted by it: no other work '
          'is in it.\n')


def muzzles(name, guns=None):
    """An aircraft's Lewis muzzles, in the OBJ's axes, and the turn that points a level gun as each one does: its
    aircraft.json's, or of the `guns` given."""
    table = {'guns': guns} if guns else acjson.load(os.path.join(MODELS, 'aircraft', name, 'aircraft.json'))[0]
    out = []
    for g in table['guns']:
        if g['gun'] == 'lewis':
            x, left, up = (float(a) for a in g['muzzle'])
            d = g.get('direction', (1, 0, 0))
            flat = math.hypot(float(d[0]), float(d[1]))
            e = math.atan2(float(d[2]), flat)
            yaw = math.atan2(float(d[1]), float(d[0]))
            c, s = math.cos(e), math.sin(e)
            cy, sy = math.cos(yaw), math.sin(yaw)
            pitch = np.array(((c, -s, 0), (s, c, 0), (0, 0, 1)))
            swing = np.array(((cy, 0, -sy), (0, 1, 0), (sy, 0, cy)))
            out.append((np.array((x, up, left)), swing @ pitch))
    return out


def install(name):
    if mounted(name) and name not in FIXED:
        return
    cfg = FIXED[name]
    path = os.path.join(MODELS, 'aircraft', name, name + '.obj')
    body, rest = read_obj(path)
    if 'usemtl ' + MATERIAL in body + rest:
        print('%s: the Lewis is there' % name)
        return

    # its own gun may lie on either side of acleather.py's mark, as other tools have left it
    both = body + rest
    at_ = np.array([[float(a) for a in s.split()[1:4]] for s in both if s.startswith('v ')])
    mine, material = [], None
    for i, s in enumerate(both):
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f ') and material.split('/')[-1] in cfg['materials']:
            mine.append((i, s.split()[1:]))
    aft, side, height = cfg['box']
    found = muzzles(name)
    if 'source' in cfg:
        found = muzzles(name, [{'gun': 'lewis', 'muzzle': m, 'direction': cfg['source'][1]} for m in cfg['source'][0]])
    gone = set()
    for part in pieces([f for _, f in mine], at_):
        ids = sorted({int(c.split('/')[0]) - 1 for k in part for c in mine[k][1]})
        for muzzle, turn in found:
            q = (at_[ids] - muzzle) @ turn
            if (q[:, 0].min() > -aft and q[:, 0].max() < 0.1 and np.abs(q[:, 2]).max() < side
                    and np.abs(q[:, 1]).max() < height
                    and (not cfg.get('through') or (q[:, 2].min() < 0.005 and q[:, 2].max() > -0.005))):
                gone.update(mine[k][0] for k in part)
                break
    # a butt that is welded to a leg of its mount goes face by face
    for muzzle, turn in found if 'butt' in cfg else []:
        for i, corners in mine:
            q = (at_[[int(c.split('/')[0]) - 1 for c in corners]] - muzzle) @ turn
            if q[:, 0].max() < -cfg['butt'] and np.abs(q[:, 2]).max() < 0.04 and np.abs(q[:, 1]).max() < 0.3:
                gone.add(i)
    if not gone:
        raise SystemExit('%s: no gun of its own found at its muzzles' % name)

    def without(lines, offset):
        """Lines less the gun's faces, and less a material switch that has none left after it."""
        out = [s for i, s in enumerate(lines) if i + offset not in gone]
        switches = [i for i, s in enumerate(out) if s.startswith('usemtl ')] + [len(out)]
        empty = {i for i, after in zip(switches, switches[1:]) if not any(s.startswith('f ') for s in out[i:after])}
        return [s for i, s in enumerate(out) if i not in empty]

    out, rest = without(body, 0), without(rest, len(body))
    lines = {'v': [], 'vt': [], 'vn': []}
    faces = []
    emit.seen.clear()
    for muzzle, turn in muzzles(name):
        faces += emit(placed(build(cfg['rounds']), muzzle, turn), lines, {'v': 0, 'vt': 0, 'vn': 0})
    write(path, out, rest, lines, {MATERIAL: faces})
    credit(name, len(muzzles(name)))
    print('%s: %d faces of its own out, %d guns of %d faces in' % (
        name, len(gone), len(muzzles(name)), len(faces) // len(muzzles(name))))


def write(path, body, rest, fresh, groups):
    """Writes the OBJ with new corners' lines and, by material, new faces, which number those lines from 1, before
    acleather.py's mark, renumbering every face: the mark's block may hold lines of its own, whose numbers the new
    ones would otherwise take."""
    kinds = ('v', 'vt', 'vn')
    ahead = {k: sum(1 for s in body if s.startswith(k + ' ')) for k in kinds}

    def renumbered(s):
        corners = [c.split('/') for c in s.split()[1:]]
        for c in corners:
            for i, k in enumerate(kinds):
                n = int(c[i])
                if n > ahead[k]:
                    c[i] = str(n + len(fresh[k]))
        return 'f ' + ' '.join('/'.join(c) for c in corners)

    def new(s):
        corners = [c.split('/') for c in s.split()[1:]]
        return 'f ' + ' '.join('/'.join(str(int(n) + ahead[k]) for n, k in zip(c, kinds)) for c in corners)

    out = [renumbered(s) if s.startswith('f ') else s for s in body]
    out += fresh['v'] + fresh['vt'] + fresh['vn']
    for material, faces in groups.items():
        out += ['usemtl ' + material] + [new(s) for s in faces]
    out += [renumbered(s) if s.startswith('f ') else s for s in rest]
    with open(path, 'w') as f:
        f.write('\n'.join(out) + '\n')


def emit(tris, lines, counts):
    """Adds triangles' corners to an OBJ's new lines, shared where alike, and returns their faces."""
    seen = emit.seen.setdefault(id(lines), {})
    faces = []
    for p, n, t in tris:
        face = []
        for point, normal, uv in zip(p, n, t):
            key = []
            for kind, text in (('v', 'v %.5f %.5f %.5f' % tuple(point)), ('vt', 'vt %.6f %.6f' % tuple(uv)),
                               ('vn', 'vn %.4f %.4f %.4f' % tuple(normal))):
                if text not in seen:
                    lines[kind].append(text)
                    seen[text] = counts[kind] + len(lines[kind])
                key.append(seen[text])
            face.append('%d/%d/%d' % tuple(key))
        faces.append('f ' + ' '.join(face))
    return faces


emit.seen = {}


def credit(name, count):
    path = os.path.join(MODELS, '..', 'docs', 'models-%s.txt' % name)
    if not os.path.exists(path):
        return
    with open(path) as f:
        text = f.read()
    if 'aclewis.py' not in text:
        with open(path, 'w') as f:
            f.write(text.rstrip('\n') + '\n\n' + CREDIT % ('gun is' if count == 1 else 'guns are'))


def mounted(name):
    """Writes the gun of each of an aircraft's gunners who has a Lewis, in place of what its mount's "weapon" names: in
    the gunner's axes from his grip, as scripts/aces/acweapon.py writes one, its muzzle at the mount's "tip". Returns
    how many."""
    table = acjson.load(os.path.join(MODELS, 'aircraft', name, 'aircraft.json'))[0]
    mounts = [m for m in table.get('mounts', []) if m.get('gun') == 'lewis' and m.get('weapon')]
    for m in mounts:
        tip = [float(a) for a in m['tip']]
        lines = {'v': [], 'vt': [], 'vn': []}
        emit.seen.clear()
        origin = np.array((tip[0], tip[2], tip[1]))
        faces = emit(placed(build(97, True), origin, np.eye(3), UNITS), lines, {'v': 0, 'vt': 0, 'vn': 0})
        head = ["# A Lewis gun, by scripts/aces/aclewis.py: the gunner's axes at %d to the metre, from his grip." % UNITS]
        with open(os.path.join(MODELS, 'aircraft', name, m['weapon']), 'w') as f:
            f.write('\n'.join(head + lines['v'] + lines['vt'] + lines['vn'] + ['usemtl ' + MATERIAL] + faces) + '\n')
    if mounts:
        credit(name, len(mounts))
        print('%s: %d gunners\' Lewis written' % (name, len(mounts)))
    return len(mounts)


def paint():
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    from acmaps import noise, write_material

    shape = (SIZE, SIZE)
    broad, fine = noise(shape, 22, 1914), noise(shape, 1.1, 1915)
    streak = noise(shape, (1.2, 16), 1916)
    tone = 1 + 0.05 * broad + 0.02 * fine + 0.035 * streak

    def mask(draw):
        image = Image.new('L', shape, 0)
        draw(ImageDraw.Draw(image))
        return np.array(image.filter(ImageFilter.GaussianBlur(0.8)), float) / 255.0

    def px(rect, x, y):
        return rect[0] + x * (rect[2] - rect[0]), rect[1] + y * (rect[3] - rect[1])

    def side(s, u, right=False):
        x = (s - SIDE_S[0]) / (SIDE_S[1] - SIDE_S[0])
        return px(RIGHT if right else SIDE, 1.0 - x if right else x, (SIDE_U[1] - u) / (SIDE_U[1] - SIDE_U[0]))

    sides = ((False, 1.0), (True, (RIGHT[2] - RIGHT[0]) / (SIDE[2] - SIDE[0])))        # and each picture's scale

    # worn to bare steel where hands, mounts and weather reach: the corners, and here and there elsewhere
    def outlines(d):
        plate = ((0.70, -0.020), (0.885, -0.020), (0.885, 0.014), (0.70, 0.014), (0.70, -0.020))
        for right, k in sides:
            d.line([side(*p, right) for p in RECEIVER + RECEIVER[:1]], fill=255, width=round(7 * k))
            d.line([side(*p, right) for p in plate], fill=200, width=round(4 * k))
        for y in (FLUTES[1] + 3, FLUTES[1] + 10, FLUTES[3] - 4):
            d.line([(FLUTES[0], y), (FLUTES[2], y)], fill=210, width=3)
        for k in range(FLUTE_COUNT):
            for a in (0.42, 0.88):
                x = px(FLUTES, (k + a) / FLUTE_COUNT, 0)[0]
                d.line([(x, FLUTES[1] + 10), (x, FLUTES[3] - 8)], fill=150, width=2)
        cx, cy = px(TOP, 0.5, 0.5)
        for r, w in ((124, 5), (104, 2)):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=140, width=w)

    wear = mask(outlines) * np.clip(0.75 + 0.35 * noise(shape, 3.0, 1917), 0, 1)
    scuff = np.clip(noise(shape, (0.7, 5), 1918) * noise(shape, 9, 1919) - 1.9, 0, 1) * 0.3
    wear = np.clip(wear + scuff, 0, 1)
    colour = np.array((47.0, 46.0, 49.0))[None, None] * tone[..., None]
    colour = colour + (np.array((128.0, 122.0, 114.0)) - colour) * (wear * 0.8)[..., None]
    shine = np.array((70.0, 70.0, 73.0))[None, None] * (1 + 0.07 * broad + 0.04 * streak)[..., None]
    shine = shine + (np.array((150.0, 146.0, 138.0)) - shine) * wear[..., None]
    gloss = 186 + 4 * broad + 30 * wear
    height = 0.03 * streak + 0.02 * fine

    # the flutes' floors, darker
    floors = mask(lambda d: [d.rectangle([px(FLUTES, k / FLUTE_COUNT, 0)[0], FLUTES[1] + 12,
                                          px(FLUTES, (k + 0.36) / FLUTE_COUNT, 0)[0], FLUTES[3] - 10], fill=255)
                             for k in range(FLUTE_COUNT)])
    colour *= (1 - 0.3 * floors)[..., None]

    # screws and pins, the plates' seams, and the lid's stamping
    def screws(d):
        for right, k in sides:
            for s, u in SCREWS:
                x, y = side(s, u, right)
                d.ellipse([x - 10 * k, y - 10 * k, x + 10 * k, y + 10 * k], fill=255)

    def slots(d):
        for right, k in sides:
            for i, (s, u) in enumerate(SCREWS):
                x, y = side(s, u, right)
                a = 0.5 + 1.3 * i
                d.line([(x - 9 * k * math.cos(a), y - 9 * k * math.sin(a)),
                        (x + 9 * k * math.cos(a), y + 9 * k * math.sin(a))], fill=255, width=round(4 * k))

    def seams(d):
        for right, k in sides:
            for s in (0.745, 0.868):
                d.line([side(s, 0.032, right), side(s, -0.060, right)], fill=255, width=2)
            d.line([side(0.66, -0.044, right), side(0.93, -0.044, right)], fill=255, width=2)
        cx, cy = px(TOP, 0.5, 0.5)
        for r in (62, 40):
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=255, width=3)
        for k in range(12):
            a = 2 * math.pi * k / 12
            d.line([(cx + 66 * math.cos(a), cy + 66 * math.sin(a)), (cx + 100 * math.cos(a), cy + 100 * math.sin(a))],
                   fill=255, width=3)

    def stamps(d):
        font = ImageFont.load_default(size=19)
        d.text(side(0.752, -0.024), 'LEWIS AUTOMATIC', font=font, fill=255)
        d.text(side(0.775, 0.010), 'No 37524', font=font, fill=255)
        small = ImageFont.load_default(size=12)
        d.text(side(0.862, -0.024, True), 'LEWIS AUTOMATIC', font=small, fill=255)
        d.text(side(0.835, 0.010, True), 'No 37524', font=small, fill=255)
        cx, cy = px(TOP, 0.5, 0.5)
        d.text((cx - 30, cy - 60), 'MARK II', font=font, fill=255)
        d.text((cx - 36, cy + 42), '.303 INCH', font=font, fill=255)

    head, slot, seam, stamp = mask(screws), mask(slots), mask(seams), mask(stamps)
    height = height + 1.6 * head - 1.4 * slot - 0.6 * seam - 0.5 * stamp
    colour = colour * (1 + 0.22 * head)[..., None] * (1 - 0.45 * np.clip(slot + seam, 0, 1))[..., None]
    colour = colour + (np.array((100.0, 97.0, 92.0)) - colour) * (0.45 * stamp)[..., None]

    # the lid faces the pilot and the sun at once: duller than the rest, or it reads as pale alloy
    x0, y0, x1, y1 = TOP
    shine[y0:y1, x0:x1] *= 0.5
    gloss[y0:y1, x0:x1] = 150
    colour[y0:y1, x0:x1] *= 0.85

    # oiled walnut, its grain along the grip
    x0, y0, x1, y1 = WOOD
    wood = (y1 - y0, x1 - x0)
    grain = noise(wood, (14, 1.1), 1920) + 0.6 * noise(wood, (40, 5), 1921)
    colour[y0:y1, x0:x1] = np.array((78.0, 45.0, 25.0)) * (1 + 0.14 * grain)[..., None]
    shine[y0:y1, x0:x1] = np.array((52.0, 46.0, 40.0))
    gloss[y0:y1, x0:x1] = 120
    height[y0:y1, x0:x1] = 0.12 * grain
    x0, y0, x1, y1 = DARK
    colour[y0:y1, x0:x1], shine[y0:y1, x0:x1], height[y0:y1, x0:x1] = 8.0, 6.0, 0.0

    folder = os.path.join(MODELS, 'aircraft', 'common')
    write_material(folder, 'aircraft/common/', 'lewis', colour, height, np.clip(shine, 0, 255), np.clip(gloss, 0, 255),
                   (0.7, 3.0, 2.1))
    print('aircraft/common/lewis painted')


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        paint() if arg == '--paint' else install(arg)
