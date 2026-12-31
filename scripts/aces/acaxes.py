"""
Checks that each aircraft's round parts are round about the axis that they are turned about: a propeller's hub, spinner
and rotary engine, which turn about the x axis through the propeller model's origin, and every wheel and tyre of
a part of the "wheels" driver, which turns about the line of its pivot along its axis. A part that is off its
axis wobbles as it turns, though it is a millimetre or a few.

A mesh is the faces of an OBJ that share vertex positions. It is round if the corners at its greatest reach from
the centre of the smallest circle that holds it, seen along the axis, its rim, lie at angles spaced evenly about
it (no gap of more than 60 degrees) and number MIN_RIM or more, and its circle is RADIUS or more across. The
centre of that circle is the mesh's own, whatever the mesh holds within it; its distance from the axis, in the
plane across it, is the mesh's wobble. A propeller's blades are not round, and are not checked, nor are the
bolts and valves that sit on a wheel, whose circles are smaller than RADIUS.

Usage: python3 scripts/aces/acaxes.py [--tolerance 0.001] [--fix] [aircraft ...]
  Prints each mesh that is off its axis by more than the tolerance, in metres, and exits 1 if there is one;
  with no aircraft, every one. With --fix it moves each such mesh, across the axis only, by the distance that
  puts the centre of its circle on the axis, in the OBJ file, and says so. Needs numpy and scipy.
"""
import argparse, math, os, sys

import numpy as np
from scipy.spatial import ConvexHull

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
import acjson

# The widest wobble allowed, in metres.
TOLERANCE = 0.001

# The least reach of a round mesh, in metres, and the fewest corners on its rim.
RADIUS = 0.04
MIN_RIM = 8


def read_obj(path):
    """The vertices of the OBJ in the aircraft's axes (x toward the nose, y to the left, z up: the file's z and y
    swapped), and its faces as lists of vertex indices."""
    verts, faces = [], []
    for line in open(path):
        if line.startswith('v '):
            x, y, z = map(float, line.split()[1:4])
            verts.append((x, z, y))
        elif line.startswith('f '):
            idx = [int(w.split('/')[0]) for w in line.split()[1:]]
            faces.append([i - 1 if i > 0 else len(verts) + i for i in idx])
    return np.array(verts, dtype=np.float64), faces


def meshes(verts, faces):
    """The corner positions of each mesh: the faces that share positions, as the converters count them."""
    key = {}
    parent = []

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    ids = []
    for v in verts:
        k = tuple(np.round(v, 5))
        if k not in key:
            key[k] = len(parent)
            parent.append(len(parent))
        ids.append(key[k])
    for f in faces:
        for a, b in zip(f, f[1:]):
            ra, rb = find(ids[a]), find(ids[b])
            if ra != rb:
                parent[ra] = rb
    groups = {}
    for f in faces:
        groups.setdefault(find(ids[f[0]]), set()).update(f)
    return [verts[sorted(g)] for g in groups.values()]


def circle2(a, b):
    c = (a + b) / 2
    return c, np.linalg.norm(a - b) / 2


def circle3(a, b, c):
    ax, ay = a
    bx, by = b
    cx, cy = c
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return None
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    centre = np.array([ux, uy])
    return centre, np.linalg.norm(centre - a)


def enclosing(points):
    """The smallest circle that holds the 2D points: its centre and radius, by the hull's own corners."""
    if len(points) > 3:
        try:
            points = points[ConvexHull(points).vertices]
        except Exception:
            pass
    pts = [np.array(p) for p in points]
    rng = np.random.RandomState(1)
    rng.shuffle(pts)
    c, r = pts[0].copy(), 0.0
    for i, p in enumerate(pts):
        if np.linalg.norm(p - c) > r + 1e-12:
            c, r = p.copy(), 0.0
            for j in range(i):
                q = pts[j]
                if np.linalg.norm(q - c) > r + 1e-12:
                    c, r = circle2(p, q)
                    for k in range(j):
                        s = pts[k]
                        if np.linalg.norm(s - c) > r + 1e-12:
                            t = circle3(p, q, s)
                            if t:
                                c, r = t
    return c, r


def round_mesh(points):
    """The centre and radius of the circle a mesh is round in, seen across the axis (2D points), or None if it is not round."""
    if len(points) < MIN_RIM:
        return None
    c, r = enclosing(points)
    if r < RADIUS:
        return None
    d = np.linalg.norm(points - c, axis=1)
    rim = points[d >= .97 * r]
    if len(rim) < MIN_RIM:
        return None
    angles = np.sort(np.arctan2(rim[:, 1] - c[1], rim[:, 0] - c[0]))
    gaps = np.diff(np.concatenate([angles, [angles[0] + 2 * math.pi]]))
    if gaps.max() > math.pi / 3:
        return None
    return c, r


def across(axis):
    """Two unit vectors across the axis."""
    axis = np.array(axis, dtype=np.float64)
    axis /= np.linalg.norm(axis)
    u = np.cross(axis, [0, 0, 1] if abs(axis[2]) < .9 else [1, 0, 0])
    u /= np.linalg.norm(u)
    return u, np.cross(axis, u)


def check(name, tolerance):
    directory = os.path.join(acjson.AIRCRAFT, name)
    data, _ = acjson.load(os.path.join(directory, 'aircraft.json'))
    bad = []
    moves = {}

    def look(model, pivot, axis, what):
        path = os.path.join(directory, model)
        if not os.path.exists(path):
            return
        verts, faces = read_obj(path)
        u, v = across(axis)
        for mesh in meshes(verts, faces):
            rel = mesh - np.asarray(pivot)
            pts = np.stack([rel @ u, rel @ v], axis=1)
            found = round_mesh(pts)
            if found and np.linalg.norm(found[0]) > tolerance:
                bad.append((name, model, what, np.linalg.norm(found[0]), found[1], found[0], mesh.mean(axis=0)))
                moves.setdefault(model, []).append((mesh, found[0][0] * u + found[0][1] * v))

    # a propeller and what turns with it, about the x axis through its model's origin
    for p in data.get('propellers') or []:
        for model in (p['model'] + '.obj', p['model'] + '-hub.obj'):
            look(model, [0, 0, 0], [1, 0, 0], 'propeller')

    # a wheel, about the line of its pivot along its axis
    for part in acjson.flatten(data.get('parts') or []):
        if part.get('driver') == 'wheels' and part.get('model'):
            look(part['model'], [float(x) for x in part['pivot']], [float(x) for x in part['axis']], 'wheels')

    return bad, moves, directory


def fix(directory, model, moves):
    """Moves the vertices of each mesh by minus its offset (in the aircraft's axes), in the OBJ file."""
    shift = {}
    for mesh, offset in moves:
        for p in mesh:
            shift[tuple(np.round(p, 5))] = offset
    path = os.path.join(directory, model)
    out = []
    for line in open(path):
        if line.startswith('v '):
            w = line.split()
            x, y, z = map(float, w[1:4])
            off = shift.get((round(x, 5), round(z, 5), round(y, 5)))
            if off is not None:
                x, z, y = x - off[0], z - off[1], y - off[2]
                line = ' '.join(['v', '%.6f' % x, '%.6f' % y, '%.6f' % z] + w[4:]) + '\n'
        out.append(line)
    open(path, 'w').write(''.join(out))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('aircraft', nargs='*')
    ap.add_argument('--tolerance', type=float, default=TOLERANCE)
    ap.add_argument('--fix', action='store_true')
    args = ap.parse_args()

    names = args.aircraft or sorted(n for n in os.listdir(acjson.AIRCRAFT)
                                    if os.path.exists(os.path.join(acjson.AIRCRAFT, n, 'aircraft.json')))
    bad = 0
    for name in names:
        found, moves, directory = check(name, args.tolerance)
        if args.fix:
            for model, m in moves.items():
                for f in (model, model.replace('.obj', '-lod.obj')):
                    if os.path.exists(os.path.join(directory, f)):
                        fix(directory, f, m)
                        print('%s: %s moved %d mesh(es) onto its axis' % (name, f, len(m)))
        for n, model, what, off, radius, centre, middle in found:
            bad += 1
            print('%s: %s (%s) is round about %.1f mm off its axis, in a circle of %.0f mm, at (%.4f, %.4f) across it' % (
                n, model, what, 1000 * off, 1000 * radius, centre[0], centre[1]))
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
