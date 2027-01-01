#!/usr/bin/env python3
"""
Builds the Albatros D.I's engine and exhaust afresh, in albatros-d1.obj. FlightGear's were a few blocks whose
texture coordinates ran across the sheet fourteen times, so nothing could be drawn on them: eight-sided cylinders,
a slab for each rocker box, a square-edged horn for the manifold. Every shape here is computed from the Mercedes's
own measures, set where the old one stood, and every texel is computed: nothing is drawn from another image.

    engine.py

    six cylinders           round, of sixteen sides: flange, barrel, welded water jacket and head, unrolled each on
                            cylinder (acpainters.py's, as the AEG G.IV's Mercedes, written into this folder)
    the crankcase           on crankcase (the same), unrolled about its length
    camshaft housing, its   the shared black enamel (the shared casting read as wood on them in the sun)
    tower, rocker boxes,
    rockers, valve springs,
    the water pipe; its filler the shared brass
    the inlet manifolds     the shared casting
    the exhaust             six round stubs into a round manifold that swells toward its open end, on the exhaust
                            material that finishes.py paints

Run with Python's -I, after finishes.py and before acsurfaces.py; needs numpy, scipy and Pillow. It takes out every
face of the engine's and the exhaust's materials and the vertices that only they used, and lays its own in: run it
again and the file is the same.
"""
import importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
_s = importlib.util.spec_from_file_location('acpainters', os.path.join(HERE, '..', '..', 'acpainters.py'))
painters = importlib.util.module_from_spec(_s)
_s.loader.exec_module(painters)

AIRCRAFT = 'albatros-d1'
M = 'aircraft/%s/' % AIRCRAFT
FOLDER = os.path.abspath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT))
painters.FOLDER, painters.M = FOLDER, M
CYLINDER, CRANKCASE, EXHAUST = M + 'cylinder', M + 'crankcase', M + 'exhaust'
CASTING, ENAMEL, BRASS = 'aircraft/common/casting', 'aircraft/common/enamel', 'aircraft/common/brass'
# what the engine wears, and nothing else in the file does; the shared steel was tried for the springs, and read white
MINE = (CYLINDER, CRANKCASE, EXHAUST, CASTING, ENAMEL, BRASS, 'aircraft/common/steel')      # what the engine wears, and nothing else here does
TILE = 0.25                 # the shared metals' repeat, in metres

# The engine, in the OBJ's metres: x toward the nose, y up, z to port.
MIDDLE = -0.006                                     # the engine's centre line, in z
BORES = np.linspace(2.586, 3.381, 6)                # the six cylinders, along x
BASE, HEIGHT = 0.558, 0.276                         # a cylinder's foot on the crankcase, and its height
# a cylinder's profile: (height as a share of the whole, radius), which is also its v on the cylinder's picture
PROFILE = [(0.0, 0.066), (0.065, 0.066), (0.07, 0.053), (0.455, 0.053), (0.465, 0.067), (0.84, 0.067), (0.885, 0.061),
           (0.95, 0.05), (1.0, 0.032)]
CAM = 0.846                                         # the camshaft housing's height
SIDES = 16


class Mesh:
    """Faces gathered by material: each corner a place, a normal and a texture coordinate."""

    def __init__(self):
        self.faces = {}

    def quad(self, material, corners):
        self.faces.setdefault(material, []).append(corners)

    def ring_frames(self, points):
        """A frame across a path at each of its points, carried along it without twist."""
        points = np.asarray(points, float)
        along = np.gradient(points, axis=0)
        along /= np.linalg.norm(along, axis=1)[:, None]
        one = np.cross(along[0], (0, 1, 0) if abs(along[0][1]) < 0.9 else (1, 0, 0))
        frames = []
        for t in along:
            one = one - t * (one @ t)
            one /= np.linalg.norm(one)
            frames.append((one, np.cross(t, one)))
        return points, along, frames

    def tube(self, material, points, radii, sides, tile=TILE, shut=(True, True), flat=None):
        """A round pipe along a path, of a radius at each point: u along it in tiles, v about it a whole number of
        repeats. `flat` squashes it across its second axis. An end that is shut takes a cap."""
        points, along, frames = self.ring_frames(points)
        radii = np.broadcast_to(np.asarray(radii, float), (len(points),))
        length = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))))
        turns = max(1, int(round(2 * np.pi * radii.mean() / tile)))
        rings = []
        for p, r, (one, two), s in zip(points, radii, frames, length):
            ring = []
            for k in range(sides + 1):
                a = 2 * np.pi * k / sides
                n = np.cos(a) * one + np.sin(a) * two * (flat or 1.0)
                ring.append((p + r * n, n / np.linalg.norm(n), (s / tile, turns * k / sides)))
            rings.append(ring)
        for a, b in zip(rings, rings[1:]):
            for k in range(sides):
                self.quad(material, [a[k], a[k + 1], b[k + 1], b[k]])
        for end, ring, sign in ((0, rings[0], -1), (1, rings[-1], 1)):
            if shut[end]:
                n = along[-end] * sign
                centre = (points[-end], n, (0.5, 0.5))
                rim = [(q, n, (0.5 + (q - points[-end]) @ frames[-end][0] / tile,
                            0.5 + (q - points[-end]) @ frames[-end][1] / tile)) for q, _, _ in ring]
                for k in range(sides):
                    tri = [centre, rim[k + 1], rim[k]] if sign < 0 else [centre, rim[k], rim[k + 1]]
                    self.quad(material, tri)
        return rings

    def box(self, material, low, high, tile=TILE):
        """A box, each side flat on the tile."""
        low, high = np.asarray(low, float), np.asarray(high, float)
        for axis in range(3):
            a, b = [i for i in range(3) if i != axis]
            for side, at in ((-1, low[axis]), (1, high[axis])):
                n = np.zeros(3)
                n[axis] = side
                corners = []
                for ca, cb in ((low[a], low[b]), (high[a], low[b]), (high[a], high[b]), (low[a], high[b])):
                    p = np.zeros(3)
                    p[axis], p[a], p[b] = at, ca, cb
                    corners.append((p, n, (ca / tile, cb / tile)))
                if np.cross(corners[1][0] - corners[0][0], corners[2][0] - corners[0][0]) @ n < 0:
                    corners.reverse()
                self.quad(material, corners)


def cylinder(mesh, x):
    """One cylinder, turned about its bore: each band of its profile a cone of its own, so that the flange's and the
    jacket's edges stay sharp; its crown takes the picture's head."""
    centre = np.array((x, BASE, MIDDLE))
    for (h0, r0), (h1, r1) in zip(PROFILE, PROFILE[1:]):
        slope = np.array((h1 - h0) * HEIGHT, float), r0 - r1            # the band's normal: out, and up
        out, up = slope / np.hypot(*slope)
        band = []
        for h, r in ((h0, r0), (h1, r1)):
            ring = []
            for k in range(SIDES + 1):
                a = 2 * np.pi * k / SIDES
                radial = np.array((np.cos(a), 0.0, np.sin(a)))
                ring.append((centre + r * radial + (0, h * HEIGHT, 0), radial * out + (0, up, 0), (k / SIDES, h)))
            band.append(ring)
        for k in range(SIDES):
            mesh.quad(CYLINDER, [band[0][k], band[1][k], band[1][k + 1], band[0][k + 1]])
    r = PROFILE[-1][1]
    top = centre + (0, HEIGHT, 0)
    crown = lambda p: (p, np.array((0.0, 1.0, 0.0)), (0.5 + 1.2 * (p[0] - x), 0.94 + 0.3 * (p[2] - MIDDLE)))
    rim = [crown(top + r * np.array((np.cos(2 * np.pi * k / SIDES), 0, np.sin(2 * np.pi * k / SIDES))))
           for k in range(SIDES + 1)]
    for k in range(SIDES):
        mesh.quad(CYLINDER, [crown(top), rim[k + 1], rim[k]])


def crankcase(mesh):
    """The crankcase: a six-sided trough under the cylinders, unrolled about its length on its own picture."""
    low, high = 2.36, 3.49
    middle = 0.53
    section = [(0.094, 0.576), (0.094, 0.52), (0.06, 0.477), (-0.06, 0.477), (-0.094, 0.52), (-0.094, 0.576)]
    turn = lambda z, y: np.arctan2(z, y - middle) / (2 * np.pi)
    for (z0, y0), (z1, y1) in zip(section, section[1:] + section[:1]):
        n = np.array((0.0, z0 - z1, y1 - y0))
        n /= np.linalg.norm(n)
        if n @ np.array((0, (y0 + y1) / 2 - middle, (z0 + z1) / 2)) < 0:
            n = -n
        t0, t1 = turn(z0, y0), turn(z1, y1)
        if abs(t1 - t0) > 0.5:                      # the seam, underneath
            t0, t1 = (t0 + 1 if t0 < 0 else t0), (t1 + 1 if t1 < 0 else t1)
        corners = [(np.array((low, y0, z0 + MIDDLE)), n, (0.0, t0 + 0.5)), (np.array((high, y0, z0 + MIDDLE)), n, (1.0, t0 + 0.5)),
                   (np.array((high, y1, z1 + MIDDLE)), n, (1.0, t1 + 0.5)), (np.array((low, y1, z1 + MIDDLE)), n, (0.0, t1 + 0.5))]
        if np.cross(corners[1][0] - corners[0][0], corners[2][0] - corners[0][0]) @ n < 0:
            corners.reverse()
        mesh.quad(CRANKCASE, corners)
    for at, side in ((low, -1), (high, 1)):
        n = np.array((side, 0.0, 0.0))
        fan = [(np.array((at, y, z + MIDDLE)), n, (z / TILE, y / TILE)) for z, y in section]
        if side < 0:
            fan.reverse()
        for k in range(1, len(fan) - 1):
            mesh.quad(CASTING, [fan[0], fan[k], fan[k + 1]] if side > 0 else [fan[0], fan[k], fan[k + 1]])
            a, b, c = (f[0] for f in mesh.faces[CASTING][-1])
            if np.cross(b - a, c - a) @ n < 0:
                mesh.faces[CASTING][-1].reverse()


def valve_gear(mesh):
    """The camshaft's housing along the heads, its tower at the nose, and over each cylinder a rocker box, two rockers
    and the springs of the two valves under them."""
    z = MIDDLE
    mesh.tube(ENAMEL, [(BORES[0] - 0.085, CAM, z), (BORES[-1] + 0.085, CAM, z)], 0.017, 10)
    tower = BORES[-1] + 0.085
    mesh.tube(ENAMEL, [(tower, 0.57, z), (tower, CAM - 0.03, z), (tower, CAM + 0.022, z)], [0.021, 0.021, 0.028], 10)
    for x in BORES:
        mesh.box(ENAMEL, (x - 0.036, CAM - 0.016, z - 0.026), (x + 0.036, CAM + 0.021, z + 0.026))
        for side in (-1, 1):
            at = z + side * 0.047
            mesh.box(ENAMEL, (x - 0.007, CAM + 0.001, min(z + side * 0.026, at + side * 0.012)),
                     (x + 0.007, CAM + 0.013, max(z + side * 0.026, at + side * 0.012)))
            mesh.tube(ENAMEL, [(x, BASE + HEIGHT * 0.93, at), (x, CAM + 0.004, at)], 0.0125, 8, tile=0.05)


def inlets(mesh):
    """The inlet manifolds, to port: a branch into each cylinder's jacket from one of two risers, each of which
    feeds three cylinders from its carburettor below."""
    for three in (BORES[:3], BORES[3:]):
        y, z = 0.782, MIDDLE + 0.118
        mesh.tube(CASTING, [(three[0] - 0.012, y, z), (three[2] + 0.012, y, z)], 0.021, 10)
        mesh.tube(CASTING, [(three[1], 0.585, z + 0.01), (three[1], y - 0.06, z + 0.01), (three[1], y, z)],
                  0.024, 10, shut=(True, False))
        for x in three:
            mesh.tube(CASTING, [(x, y, z), (x, y, MIDDLE + 0.05)], 0.018, 10, shut=(False, False))
            mesh.tube(CASTING, [(x, y, MIDDLE + 0.070), (x, y, MIDDLE + 0.078)], 0.027, 10)       # its flange


def water(mesh):
    """The water pipe over the heads, a leg down to each jacket, and its filler."""
    y, z = 0.905, MIDDLE + 0.089        # at 0.93 it stood over the engine like a rail on posts
    mesh.tube(ENAMEL, [(BORES[0] - 0.03, y, z), (BORES[-1] + 0.03, y, z)], 0.0115, 8)
    for x in BORES:
        mesh.tube(ENAMEL, [(x, y, z), (x, y - 0.045, z - 0.004), (x, BASE + HEIGHT * 0.9, MIDDLE + 0.05)], 0.009, 8,
                  shut=(False, False))
    x = (BORES[2] + BORES[3]) / 2 + 0.06
    mesh.tube(BRASS, [(x, y, z), (x, y + 0.03, z), (x, y + 0.042, z)], [0.011, 0.011, 0.015], 8, tile=0.1)


def smooth(points, steps=6):
    """A path through points, rounded: a Catmull-Rom curve through them."""
    p = np.asarray(points, float)
    p = np.vstack((2 * p[0] - p[1], p, 2 * p[-1] - p[-2]))
    out = []
    for i in range(1, len(p) - 2):
        for t in np.arange(steps) / steps:
            out.append(0.5 * ((2 * p[i]) + (-p[i - 1] + p[i + 1]) * t
                              + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2
                              + (-p[i - 1] + 3 * p[i] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    out.append(p[-2])
    return np.array(out)


def exhaust(mesh):
    """The exhaust, to starboard: the foremost cylinder's stub turns aft into the manifold, which runs back along the
    nose, takes the other five stubs and swells to its open end abaft the engine, turned a little outward."""
    port = lambda x: np.array((x, BASE + HEIGHT * 0.86, MIDDLE - 0.05))
    first = port(BORES[-1])
    path = smooth([first, first + (0, -0.012, -0.075), (3.33, 0.722, -0.172), (3.2, 0.72, -0.203), (2.9, 0.714, -0.268),
                   (2.644, 0.708, -0.323), (2.50, 0.692, -0.372), (2.37, 0.668, -0.425)])
    gone = np.concatenate(([0], np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))))
    radii = 0.026 + 0.020 * np.clip((gone - 0.2) / 0.75, 0, 1)
    mesh.tube(EXHAUST, path, radii, 12, tile=0.5, shut=(True, False))
    # the open end: a lip, and the bore inside it, shut in the dark
    end, back = path[-1], path[-2] - path[-1]
    back /= np.linalg.norm(back)
    r = radii[-1]
    mesh.tube(EXHAUST, [end + back * 0.07, end + back * 0.001, end], [r * 0.86, r * 0.86, r], 12, tile=0.5,
              shut=(False, False))
    for ring in mesh.faces[EXHAUST][-24:]:          # the bore and the lip face the other way
        ring.reverse()
        for i, (p, n, uv) in enumerate(ring):
            ring[i] = (p, -n, uv)
    plug = end + back * 0.07
    mesh.tube(EXHAUST, [plug + back * 0.001, plug], r * 0.86, 12, tile=0.5, shut=(False, True))
    for x in BORES[:-1]:
        a = port(x)
        k = int(np.argmin(np.abs(path[:, 0] - (x - 0.035)) + 1e3 * (gone < 0.25)))
        b = path[k]
        mesh.tube(EXHAUST, smooth([a, a + (-0.004, -0.008, -0.07), b + (0.01, 0.012, 0.06), b], 4), 0.024, 10,
                  tile=0.5, shut=(True, False))


def write(path, mesh):
    """The OBJ less the engine's and the exhaust's old faces and the vertices that only they used, with the new
    faces at its end."""
    lines = open(path).read().split('\n')
    kept, material = [], None
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1]
        if line.startswith('f ') and material in MINE:
            continue
        kept.append(line)
    kept = [l for i, l in enumerate(kept)
            if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
    while kept and not kept[-1]:
        kept.pop()
    used = {'v': set(), 'vt': set(), 'vn': set()}
    for line in kept:
        if line.startswith('f '):
            for corner in line.split()[1:]:
                for kind, index in zip(('v', 'vt', 'vn'), corner.split('/')):
                    used[kind].add(int(index))
    count, renumber, head, faces = {'v': 0, 'vt': 0, 'vn': 0}, {'v': {}, 'vt': {}, 'vn': {}}, [], []
    for line in kept:
        kind = line.split(' ', 1)[0]
        if kind in count:
            count[kind] += 1
            if count[kind] not in used[kind]:
                continue
            renumber[kind][count[kind]] = len(renumber[kind]) + 1
            head.append(line)
        elif kind == 'f':
            faces.append('f ' + ' '.join('/'.join(str(renumber[k][int(i)]) for k, i in zip(('v', 'vt', 'vn'), c.split('/')))
                                         for c in line.split()[1:]))
        else:                                       # a usemtl goes with the faces that follow it
            (faces if faces or kind == 'usemtl' else head).append(line)
    n = {kind: len(renumber[kind]) for kind in count}
    index = {'v': {}, 'vt': {}, 'vn': {}}
    new = {'v': [], 'vt': [], 'vn': []}

    def number(kind, text):
        if text not in index[kind]:
            index[kind][text] = n[kind] + len(new[kind]) + 1
            new[kind].append('%s %s' % (kind, text))
        return index[kind][text]
    tail = []
    for material in sorted(mesh.faces):
        tail.append('usemtl ' + material)
        for corners in mesh.faces[material]:
            cells = []
            a, b, c = (np.asarray(q[0], float) for q in corners[:3])
            if np.cross(b - a, c - a) @ np.sum([q[1] for q in corners], axis=0) < 0:
                corners = corners[::-1]             # wound as its normals face
            for p, normal, uv in corners:
                normal = np.asarray(normal, float) / np.linalg.norm(normal)
                cells.append('%d/%d/%d' % (number('v', '%.5f %.5f %.5f 1 1 1' % tuple(p)),
                                           number('vt', '%.5f %.5f' % tuple(uv)),
                                           number('vn', '%.4f %.4f %.4f' % tuple(normal + 0.0))))
            tail.append('f ' + ' '.join(cells))
    out = head + new['v'] + new['vt'] + new['vn'] + faces + tail
    open(path, 'w').write('\n'.join(out) + '\n')
    return sum(len(f) for f in mesh.faces.values())


def main():
    painters.FINISH['cylinder'] = (1.0, 1.5)        # black enamel, dull, as the museums' Mercedes are
    painters.GAIN['cylinder'] = 1.0
    painters.cylinder()
    painters.crankcase()
    mesh = Mesh()
    for x in BORES:
        cylinder(mesh, x)
    crankcase(mesh)
    valve_gear(mesh)
    inlets(mesh)
    water(mesh)
    exhaust(mesh)
    print('%d faces of engine and exhaust' % write(os.path.join(FOLDER, AIRCRAFT + '.obj'), mesh))


if __name__ == '__main__':
    main()
