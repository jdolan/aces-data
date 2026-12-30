"""
Rounds each aircraft's wheels, in the OBJs that acwheels.py lifts them into: a tyre, a wheel cover or a hub
that is round about its axle, but whose sides are fewer than SIDES, the Fokker D.VII's, is cut finer, so that it
reads as round. Each of its triangles is cut into k by k, k the least whole number that gives it SIDES sides or
more, and every new corner is laid on the round surface that the old corners lie on: at the angle about the axle,
the distance from it and the distance along it that the corners' own give, weighted by where it lies among them.
The old corners are not moved, so the wheel keeps its profile, the shape of its section, and only the chords
between its sides become arcs: a 12-sided tyre becomes 36-sided, and its lowest point, if it was a side's chord,
comes down onto the circle of its radius, on which the client game rolls it. A wheel that is round enough, a
spoke and whatever is not round is left as it is, face for face.

A mesh is the faces that share vertex positions (acwheels.py's meshes_of). It is round if the corners at its
greatest distance from the axle, its rim, lie at angles about it spaced evenly all round, and it is a wheel's,
not a hub's, if that distance is RIM or more. Its sides are the number of those angles.

A new corner's texture coordinates are those its triangle's corners give it, weighted as its position is, but
on a triangle that faces along the axle, a cover's or a tyre's side wall, which is painted as a flat picture, they
are that picture's: the map from the triangle's corners' places across the axle to their texture coordinates,
carried out to where the corner now lies. Every corner's normal, an old corner's too, is its triangle's corners'
normals weighted the same, in their parts across the axle, about it and along it, each part taken at its own
corner's angle and put back at the new one's; and where a wheel's normals are faceted about the axle, each tilted
toward the middle of its side, the part about the axle is dropped, as a round surface has none, so that the wheel
shades round as well as being round. A normal tilted more than a side's half angle (a bolt's, a valve's) keeps
it. A corner on the axle, a cover's middle, takes the angle of its triangle's middle.

Each aircraft's rounding is proved before it is written: every old corner is still a corner; each round mesh has
k * k faces for each it had, at least SIDES sides, the same reach along the axle and from it, and k open edges
for each it had, so that no seam has opened; and every other face is written as it was. Only the wheels' OBJs
and the aircraft's models-<name>.txt are written; aircraft.json, the textures and the .mat files are not touched.
Run again, it finds the wheels round and writes nothing. Run it after acwheels.py and before acbreak.py, which
divides a bomber's wheels between its wings; it rounds the wheels of every part of the wheels driver, so it
serves after acbreak.py as well.

Usage: python3 scripts/aces/acround.py [name ...]
  With no names, every model (acjson.py's model_names). --dry-run reports and writes nothing.
Needs numpy.
"""
import collections, importlib.util, math, os, sys, textwrap
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('acwheels', os.path.join(HERE, '..', '..', 'tools', 'aircraftfu', 'convert', 'acwheels.py'))
acwheels = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acwheels)
read_obj, write_obj, meshes_of, positions = acwheels.read_obj, acwheels.write_obj, acwheels.meshes_of, acwheels.positions
acjson, fmt, AIRCRAFT, DOCS = acwheels.acjson, acwheels.fmt, acwheels.AIRCRAFT, acwheels.DOCS

# The sides a round mesh is cut to, at least: the Fokker D.VII's tyres'. A mesh with ROUND sides or more is left
# as it is (the Fokker Dr.I's tyres have 30).
SIDES = 32
ROUND = 28
# A mesh's rim is its corners within RIM_BAND of its greatest distance from the axle; it is a wheel's if that
# distance is RIM metres or more, and round if its rim's angles, at least MIN_SIDES of them, are spaced evenly,
# each gap within EVEN of the mean, as a fraction of it. Angles within MERGE degrees are one.
RIM_BAND = 0.03
RIM = 0.15
MIN_SIDES = 6
EVEN = 0.25
MERGE = 0.5
# A triangle faces along the axle if its normal is within FACING of it (its cosine).
FACING = 0.9
# Lengths, in metres, under which a distance from the axle is none.
EPSILON = 1e-6


def fail(msg):
    sys.exit('acround: ' + msg)


class Axle:
    """A wheels part's axle: a point on it, its direction, and two directions across it, in the game's frame."""
    def __init__(self, part):
        self.pivot = np.array([float(x) for x in part['pivot']])
        a = np.array([float(x) for x in part['axis']])
        self.axis = a / np.linalg.norm(a)
        ref = np.array([1.0, 0.0, 0.0]) if abs(self.axis[0]) < 0.9 else np.array([0.0, 0.0, 1.0])
        self.e1 = ref - (ref @ self.axis) * self.axis
        self.e1 /= np.linalg.norm(self.e1)
        self.e2 = np.cross(self.axis, self.e1)

    def cylindrical(self, p):
        """A point's distance from the axle, its angle about it, in radians, and its distance along it."""
        d = p - self.pivot
        x, y = d @ self.e1, d @ self.e2
        return math.hypot(x, y), math.atan2(y, x), float(d @ self.axis)

    def point(self, r, theta, a):
        return self.pivot + self.axis * a + r * (math.cos(theta) * self.e1 + math.sin(theta) * self.e2)

    def frame(self, theta):
        """The directions away from the axle and about it, at the angle."""
        out = math.cos(theta) * self.e1 + math.sin(theta) * self.e2
        return out, np.cross(self.axis, out)


def wrap(a):
    """An angle, in radians, within half a turn of naught."""
    return (a + math.pi) % (2 * math.pi) - math.pi


def sides_of(axle, points):
    """Returns the mesh's sides, if it is a round wheel's, and its rim's distance from the axle; or (0, r)."""
    cyl = [axle.cylindrical(p) for p in points]
    r = np.array([c[0] for c in cyl])
    top = float(r.max())
    if top < RIM:
        return 0, top
    angles = sorted(math.degrees(c[1]) % 360.0 for c, ri in zip(cyl, r) if ri >= top * (1 - RIM_BAND))
    merged = []
    for a in angles:
        if merged and a - merged[-1] < MERGE:
            continue
        merged.append(a)
    if len(merged) > 1 and merged[0] + 360.0 - merged[-1] < MERGE:
        merged.pop()
    n = len(merged)
    if n < MIN_SIDES:
        return 0, top
    gaps = np.diff(merged + [merged[0] + 360.0])
    if np.abs(gaps - 360.0 / n).max() > EVEN * 360.0 / n:
        return 0, top
    return n, top


class Rounder:
    """Cuts a mesh's faces finer, laying the new corners on its round surface, and adds the text of their
    positions, texture coordinates and normals to the OBJ's."""
    def __init__(self, obj, axle, k, sides, decimals):
        self.obj, self.axle, self.k, self.sides = obj, axle, k, sides
        self.tables = [{t: i for i, t in enumerate(lines)} for lines in (obj.v, obj.vt, obj.vn)]
        self.vt_format = '%%.%df' % decimals
        self.p = positions(obj)
        self.cyl = [axle.cylindrical(q) for q in self.p]
        self.tilt = math.sin(math.pi / sides) + 0.02                    # a faceted normal's tilt about the axle, at most
        self.cache = {}

    def index(self, k, text):
        lines = (self.obj.v, self.obj.vt, self.obj.vn)[k]
        if text not in self.tables[k]:
            self.tables[k][text] = len(lines)
            lines.append(text)
        return self.tables[k][text]

    def position(self, weights):
        """The position at the weights, ((v, w), ...), on the round surface. Weighted by v's own index, not by the
        triangle's order, so that a corner on an edge two triangles share is made the same by both."""
        key = tuple(sorted(weights))
        if key in self.cache:
            return self.cache[key]
        total = float(sum(w for v, w in key))
        live = [(v, w / total) for v, w in key if w > 0]
        if len(live) == 1:
            idx = live[0][0]
        else:
            r = sum(w * self.cyl[v][0] for v, w in live)
            a = sum(w * self.cyl[v][2] for v, w in live)
            spoked = [(v, w) for v, w in live if self.cyl[v][0] > EPSILON]
            if r < EPSILON or not spoked:
                q = sum(w * self.p[v] for v, w in live)
            else:
                ref = self.cyl[spoked[0][0]][1]
                total = sum(w * self.cyl[v][0] for v, w in spoked)
                theta = ref + sum(w * self.cyl[v][0] * wrap(self.cyl[v][1] - ref) for v, w in spoked) / total
                q = self.axle.point(r, theta, a)
            idx = self.index(0, ' '.join('%.5f' % x for x in (q[0], q[2], q[1])))   # the OBJ's v X Z Y
            if idx == len(self.p):
                self.p = np.vstack([self.p, q])
                self.cyl.append(self.axle.cylindrical(q))
        self.cache[key] = idx
        return idx

    def normal(self, corners, u, pv):
        """The normal at the triangle's weights u, at position pv: its corners' normals' parts across, about and
        along the axle, each at its corner's own angle, weighted, and put back at the new corner's angle."""
        theta = self.cyl[pv][1]
        if self.cyl[pv][0] <= EPSILON:                                  # on the axle: the triangle's middle's angle
            off = [self.cyl[c[0]] for c in corners if self.cyl[c[0]][0] > EPSILON]
            if off:
                ref = off[0][1]
                theta = ref + sum(r * wrap(th - ref) for r, th, _ in off) / sum(r for r, th, _ in off)
        n_out = n_about = n_along = 0.0
        for c, w in zip(corners, u):
            n = np.array([float(x) for x in self.obj.vn[c[2]].split()])
            n = np.array([n[0], n[2], n[1]])                                # the game's frame
            r, th, _ = self.cyl[c[0]]
            out, about = self.axle.frame(th if r > EPSILON else theta)
            o, b = float(n @ out), float(n @ about)
            if abs(b) <= self.tilt:
                b = 0.0                                                 # faceted about the axle: round has none
            n_out, n_about, n_along = n_out + w * o, n_about + w * b, n_along + w * float(n @ self.axle.axis)
        out, about = self.axle.frame(theta)
        m = n_out * out + n_about * about + n_along * self.axle.axis
        m /= np.linalg.norm(m) or 1.0
        return self.index(2, ' '.join('%.5f' % x for x in (m[0], m[2], m[1])))

    def uv(self, corners, u, facing, pv):
        """The texture coordinates at the triangle's weights u, at position pv: weighted, or on a triangle that
        faces along the axle, its flat picture's, at the new corner's place across the axle."""
        t = np.array([[float(x) for x in self.obj.vt[c[1]].split()] for c in corners])
        if facing:
            q = self.p[pv]
            xy = np.array([[(self.p[c[0]] - self.axle.pivot) @ e for e in (self.axle.e1, self.axle.e2)] for c in corners])
            m = np.hstack([xy, np.ones((3, 1))])
            if abs(np.linalg.det(m)) > 1e-12:
                coef = np.linalg.solve(m, t)
                here = np.array([(q - self.axle.pivot) @ self.axle.e1, (q - self.axle.pivot) @ self.axle.e2, 1.0])
                return self.index(1, ' '.join(self.vt_format % x for x in here @ coef))
        w = np.array(u) @ t
        return self.index(1, ' '.join(self.vt_format % x for x in w))

    def cut(self, face):
        """The face cut into k * k, each in the order of the face's own corners."""
        mat, corners = face
        k = self.k
        a, b, c = (self.p[x[0]] for x in corners)
        n = np.cross(b - a, c - a)
        facing = np.linalg.norm(n) > 0 and abs(n @ self.axle.axis) / np.linalg.norm(n) > FACING
        corner = {}

        def at(i, j):
            if (i, j) not in corner:
                u = ((k - i - j) / k, i / k, j / k)
                whole = (k - i - j, i, j)
                if whole.count(0) == 2:                                     # an old corner, where it was
                    old = corners[whole.index(k)]
                    corner[(i, j)] = (old[0], old[1], self.normal(corners, u, old[0]))
                else:
                    pv = self.position(tuple((x[0], wh) for x, wh in zip(corners, whole)))
                    corner[(i, j)] = (pv, self.uv(corners, u, facing, pv), self.normal(corners, u, pv))
            return corner[(i, j)]

        out = []
        for i in range(k):
            for j in range(k - i):
                out.append((mat, (at(i, j), at(i + 1, j), at(i, j + 1))))
                if i + j < k - 1:
                    out.append((mat, (at(i + 1, j), at(i + 1, j + 1), at(i, j + 1))))
        return out


def open_edges(obj, faces):
    """The edges, by their corners' positions' text, that one face alone has."""
    count = collections.Counter()
    for mat, corners in faces:
        for x in range(3):
            e = tuple(sorted((obj.v[corners[x][0]], obj.v[corners[(x + 1) % 3][0]])))
            count[e] += 1
    return sum(1 for n in count.values() if n == 1)


def round_part(name, part, path):
    """Rounds the part's OBJ; returns its report lines and the OBJ's new faces and source, or None if every mesh is
    round enough."""
    obj = read_obj(path)
    axle = Axle(part)
    first_vt = obj.vt[0].split()[0] if obj.vt else '0.00000'
    decimals = len(first_vt.split('.')[1]) if '.' in first_vt else 5
    replace, report = {}, []
    for mesh in meshes_of(obj):
        sides, rim = sides_of(axle, mesh.points)
        if not sides or sides >= ROUND:
            continue
        k = -(-SIDES // sides)
        rounder = Rounder(obj, axle, k, sides, decimals)
        before = [obj.faces[i] for i in mesh.faces]
        old_points = {obj.v[c[0]] for f in before for c in f[1]}
        new = []
        for i in mesh.faces:
            cut = rounder.cut(obj.faces[i])
            replace[i] = cut
            new.extend(cut)

        # proof, mesh by mesh
        pts = np.array([(float(x), float(z), float(y)) for x, y, z in (obj.v[c[0]].split() for f in new for c in f[1])])
        cyl = np.array([axle.cylindrical(q) for q in pts])
        old = np.array([axle.cylindrical(q) for q in mesh.points])
        now = sides_of(axle, pts)[0]
        if len(new) != len(before) * k * k:
            fail('%s %s: %d faces cut into %d, not %d' % (name, part['name'], len(before), len(new), len(before) * k * k))
        if not old_points <= {obj.v[c[0]] for f in new for c in f[1]}:
            fail('%s %s: an old corner is gone' % (name, part['name']))
        if now < SIDES:
            fail('%s %s: a mesh of %d sides has %d, not %d or more' % (name, part['name'], sides, now, SIDES))
        if cyl[:, 0].max() > old[:, 0].max() + 1e-4 or abs(cyl[:, 2].min() - old[:, 2].min()) > 1e-4 or \
                abs(cyl[:, 2].max() - old[:, 2].max()) > 1e-4:
            fail('%s %s: a rounded mesh reaches further than it did' % (name, part['name']))
        if open_edges(obj, new) != k * open_edges(obj, before):
            fail('%s %s: %d open edges, not %d: a seam has opened' % (name, part['name'], open_edges(obj, new),
                                                                       k * open_edges(obj, before)))
        report.append((rim, sides, sides * k, len(before), len(new)))
    if not replace:
        return None
    faces = []
    for i, f in enumerate(obj.faces):
        faces.extend(replace.get(i, [f]))
    return report, faces, obj


def header(path):
    return [l.rstrip('\n') for l in open(path) if l.startswith('#')]


NOTE = '; rounded by scripts/aces/acround.py'


def document(name, rounded):
    """Records the rounding in the aircraft's models-<name>.txt, after acwheels.py's record and before acbreak.py's,
    replacing any earlier record of it."""
    path = '%s/models-%s.txt' % (DOCS, name)
    text = open(path).read()
    marker = 'The wheels of %s are rounded' % name
    command = '    python3 $Q/scripts/aces/acround.py ' + name + '\n'
    if marker in text:                                                  # the earlier record, and its blank line
        start = text.index(marker)
        end = text.index(command, start) + len(command)
        text = text[:start].rstrip('\n') + '\n' + ('\n' if text[end:].strip() else '') + text[end:].lstrip('\n')
    parts = []
    for part, rows in rounded:
        parts.append('%s, %s' % (part, ', '.join('%d meshes of %d sides to %d (%d triangles to %d)' % (
            n, s, t, b, a) if n > 1 else 'a mesh of %d sides to %d (%d triangles to %d)' % (s, t, b, a)
            for (s, t), (n, b, a) in rows.items())))
    prose = (marker + ' by scripts/aces/acround.py: ' + '; '.join(parts) + '. Each round mesh, a tyre, a cover or a hub, '
             'that had fewer than %d sides, the Fokker D.VII\'s, has each triangle cut into smaller ones, with the new corners '
             'on the round surface the old ones lie on; the old corners are where they were, so each keeps its profile, and '
             'only the chords between its sides are arcs. The script proves it before it writes. Run in the data\'s '
             'checkout, with Q its path, after acwheels.py:' % SIDES)
    block = textwrap.fill(prose, 100) + '\n' + command
    anchor = 'python3 $Q/tools/aircraftfu/convert/acwheels.py WORK ' + name + '\n'
    if anchor in text:
        at = text.index(anchor) + len(anchor)
        text = text[:at] + '\n' + block + ('\n' if text[at:].strip() else '') + text[at:].lstrip('\n')
    else:
        text = text.rstrip('\n') + '\n\n' + block
    open(path, 'w').write(text)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry-run' in sys.argv
    names = acjson.model_names(args, AIRCRAFT)
    print('%-20s %-12s %8s %6s %6s %9s %9s' % ('aircraft', 'part', 'rim', 'sides', 'now', 'triangles', 'now'))
    for name in names:
        dest = '%s/%s' % (AIRCRAFT, name)
        j = acjson.aircraft_json(dest)
        if not os.path.isfile(j):
            continue
        rounded = []
        for part in acjson.read_flat(j):
            if part.get('driver') != 'wheels' or not part.get('model'):
                continue
            path = '%s/%s' % (dest, part['model'])
            result = round_part(name, part, path)
            if result is None:
                continue
            report, faces, obj = result
            rows = collections.OrderedDict()
            for rim, s, t, b, a in report:
                print('%-20s %-12s %8s %6d %6d %9d %9d' % (name, part['name'], fmt(rim), s, t, b, a))
                n, bb, aa = rows.get((s, t), (0, 0, 0))
                rows[(s, t)] = (n + 1, bb + b, aa + a)
            rounded.append((part['name'], rows))
            if not dry:
                lines = header(path)
                comment = (lines[0][2:] if lines else '%s of %s' % (part['name'], name)).replace(NOTE, '') + NOTE
                write_obj(path, obj, faces, comment)
        if rounded and not dry:
            document(name, rounded)


if __name__ == '__main__':
    main()
