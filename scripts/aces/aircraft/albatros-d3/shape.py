#!/usr/bin/env python3
"""
Rounds what the Albatros D.III's author left with corners, in the shipped OBJs:

- the outlines of the rudder, the fin, the tailplane, the elevator, the wings and the ailerons, which are polygons of
  ten to twenty sides: each curved run of an outline is drawn as the smooth curve through its corners (a Catmull-Rom
  spline), with two more points to an edge, and the sliver between the old edge and the curve is added to the
  surface, above and below, with the surface's own texture carried out to it. Straight edges and true corners (a
  hinge's end, a cut-out's) are left;
- the cockpit's rim, an octagon, and the exhaust manifold, of eight flat sides: each is subdivided once (Loop's
  scheme), which doubles their sides, and shaded smooth;
- the spinner, round about a point 4 mm off the line that it turns about, is moved onto it.

    shape.py

Run after finishes.py, which leaves the exhaust a material of its own for this, and before acsurfaces.py. A file
that it has rounded says so in a comment, and is left alone by another run. Run with Python's -I; needs numpy.
"""
import collections, glob, math, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
FOLDER = os.path.abspath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-d3'))
sys.path[:0] = [SCRIPTS]
A = 'aircraft/albatros-d3/'
MARK = '# shape.py: rounded'
# file: (material, the axis that its outline is seen along: 1 up, 2 across)
OUTLINES = {
    'rudder.obj': [('fuse', 2)],
    'elevator.obj': [('fuse', 1)],
    'tail.obj': [('fuse', 1), ('fuse', 2)],
    'wing-left.obj': [('wings1', 1)], 'wing-right.obj': [('wings1', 1)],
    'aileron-left.obj': [('wings1', 1)], 'aileron-right.obj': [('wings1', 1)],
}
# file: the files whose surfaces it meets at a hinge. An edge that another surface lies beyond is no outline: a
# curve drawn there would lie over the rudder's balance, or the elevator, and flicker through it.
BESIDE = {
    'rudder.obj': ['tail.obj'], 'elevator.obj': ['tail.obj'], 'tail.obj': ['rudder.obj', 'elevator.obj'],
    'wing-left.obj': ['aileron-left.obj'], 'wing-right.obj': ['aileron-right.obj'],
    'aileron-left.obj': ['wing-left.obj'], 'aileron-right.obj': ['wing-right.obj'],
}
SMOOTH = {'albatros-d3.obj': ['coaming', 'exhaust', 'greygreen'], 'propeller-hub.obj': ['fuse']}     # the last: the spinner
FLAT, SHARP = 4.0, 62.0         # degrees an outline turns at a corner: less is a straight run, more a true corner
LEAST = 0.0015                  # metres: a curve that leaves its edge by less is not worth its triangles


class Obj:
    def __init__(self, path):
        self.path, self.head, self.v, self.vt, self.vn, self.faces = path, [], [], [], [], []
        material = None
        for line in open(path).read().split('\n'):
            if line.startswith('v '):
                self.v.append(line.split()[1:])
            elif line.startswith('vt '):
                self.vt.append([float(a) for a in line.split()[1:3]])
            elif line.startswith('vn '):
                self.vn.append([float(a) for a in line.split()[1:4]])
            elif line.startswith('usemtl '):
                material = line.split()[1]
            elif line.startswith('f '):
                self.faces.append((material, [tuple(int(a) - 1 for a in c.split('/')) for c in line.split()[1:]]))
            elif line.startswith('#') and not line.startswith('#was '):
                self.head.append(line)
        self.p = np.array([[float(a) for a in row[:3]] for row in self.v])
        keys = {}
        self.weld = np.array([keys.setdefault(tuple(np.round(q, 4)), len(keys)) for q in self.p])

    def add_v(self, q, like):
        self.v.append(['%.5f' % a for a in q] + list(self.v[like][3:]))
        return len(self.v) - 1

    def add_vt(self, uv):
        self.vt.append([float(uv[0]), float(uv[1])])
        return len(self.vt) - 1

    def add_vn(self, n):
        n = np.asarray(n, float)
        self.vn.append(list(n / max(np.linalg.norm(n), 1e-12)))
        return len(self.vn) - 1

    def write(self):
        out = self.head + ([] if MARK in self.head else [MARK])
        out += ['v ' + ' '.join(row) for row in self.v]
        out += ['vt %.5f %.5f' % tuple(t) for t in self.vt]
        out += ['vn %.5f %.5f %.5f' % tuple(n) for n in self.vn]
        order = []
        for material, _ in self.faces:
            if material not in order:
                order.append(material)
        for material in order:
            out.append('usemtl ' + material)
            out += ['f ' + ' '.join('%d/%d/%d' % (a + 1, b + 1, c + 1) for a, b, c in corners)
                    for m, corners in self.faces if m == material]
        open(self.path, 'w').write('\n'.join(out) + '\n')


# ---- outlines

def loops(edges):
    """The closed runs of directed edges (a, b): each a list of vertices in order."""
    after = collections.defaultdict(list)
    for a, b in edges:
        after[a].append(b)
    out = []
    while after:
        start = next(iter(after))
        run, at = [start], start
        while True:
            nxt = after[at].pop()
            if not after[at]:
                del after[at]
            if nxt == start:
                break
            run.append(nxt)
            at = nxt
            if at not in after:
                run = None
                break
        if run and len(run) >= 3:
            out.append(run)
    return out


def flat_faces(path, axis):
    """Another file's faces that face along the axis, flat."""
    other = Obj(path)
    out = []
    for m, c in other.faces:
        q = other.p[[x[0] for x in c]]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        area = np.linalg.norm(n)
        if area > 1e-10 and abs(n[axis]) / area > 0.35:
            out.append(np.delete(q, axis, axis=1))
    return out


def inside(q, tri):
    """Whether the point lies well within the triangle, both flat."""
    a, b, c = tri
    m = np.array([b - a, c - a]).T
    if abs(np.linalg.det(m)) < 1e-12:
        return False
    s, t = np.linalg.solve(m, q - a)
    return s > 0.02 and t > 0.02 and s + t < 0.98


def outline(obj, material, axis, beside=()):
    """Adds the slivers that round the outline of the material's faces as seen along `axis`: the number added."""
    d = np.zeros(3)
    d[axis] = 1.0
    P = obj.p
    place = {}                                              # a welded vertex: one of its vertices
    for i, w in enumerate(obj.weld):
        place.setdefault(int(w), i)
    added = 0
    fresh = {}                                              # (welded a, welded b): the two new vertices' places
    old = len(obj.faces)                                    # the slivers themselves have no outline to round
    for sign in (1.0, -1.0):
        side = []                                           # the faces that look along the axis, on this side
        level = {}                                          # each one's facing along the axis
        for k, (m, c) in enumerate(obj.faces[:old]):
            if m != A + material:
                continue
            q = P[[x[0] for x in c]]
            n = np.cross(q[1] - q[0], q[2] - q[0])
            area = np.linalg.norm(n)
            if area > 1e-10 and (n / area) @ d * sign > 0.35:
                side.append(k)
                level[k] = (n / area) @ d * sign
        count = collections.Counter()
        owner = {}
        seen = set()                                        # the author drew some faces twice
        for k in side:
            c = obj.faces[k][1]
            once = frozenset(int(obj.weld[x[0]]) for x in c)
            if once in seen:
                continue
            seen.add(once)
            for i in range(3):
                a, b = int(obj.weld[c[i][0]]), int(obj.weld[c[(i + 1) % 3][0]])
                count[frozenset((a, b))] += 1
                owner[(a, b)] = (k, i)
        rim = [e for e in owner if count[frozenset(e)] == 1]
        flats = [np.delete(P[[x[0] for x in obj.faces[k][1]]], axis, axis=1) for k in side] + list(beside)
        for run in loops(rim):
            n = len(run)
            Q = np.array([P[place[w]] for w in run])
            flat = np.delete(Q, axis, axis=1)
            turn = []
            for i in range(n):
                a, b = flat[i] - flat[i - 1], flat[(i + 1) % n] - flat[i]
                cosine = a @ b / max(np.linalg.norm(a) * np.linalg.norm(b), 1e-12)
                turn.append(math.degrees(math.acos(max(-1.0, min(1.0, cosine)))))
            for i in range(n):
                j = (i + 1) % n
                curved = [FLAT < turn[x] < SHARP for x in (i, j)]
                if not any(curved):
                    continue
                # a true corner, or a straight run's end, gives the curve the edge's own direction there
                before = Q[i - 1] if curved[0] else 2 * Q[i] - Q[j]
                beyond = Q[(j + 1) % n] if curved[1] else 2 * Q[j] - Q[i]
                pts = []
                for t in (1 / 3, 2 / 3):
                    pts.append(0.5 * ((2 * Q[i]) + (-before + Q[j]) * t + (2 * before - 5 * Q[i] + 4 * Q[j] - beyond) * t * t
                                      + (-before + 3 * Q[i] - 3 * Q[j] + beyond) * t ** 3))
                k, at = owner[(run[i], run[j])]
                if level[k] < 0.85:
                    # a thick wing's leading edge curls away from the axis: its rim is no outline, and a flat
                    # sliver there stood out from the wing as a fin
                    continue
                c = obj.faces[k][1]
                ca, cb, cc = c[at], c[(at + 1) % 3], c[(at + 2) % 3]
                pa, pb, pc = P[ca[0]], P[cb[0]], P[cc[0]]
                # outside the face: across its edge from its third corner
                e = pb - pa
                inward = (pc - pa) - e * ((pc - pa) @ e / (e @ e))
                reach = [-(q - pa) @ inward / np.linalg.norm(inward) for q in pts]
                if min(reach) < LEAST:
                    continue
                # a seam within the surface is no outline: the curve would lie over the faces beyond it
                if any(inside(np.delete(q, axis), tri) for q in pts for tri in flats):
                    continue
                key = (run[i], run[j]) if sign > 0 else (run[j], run[i])
                if key not in fresh:
                    fresh[key] = [obj.add_v(q, ca[0]) for q in (pts if sign > 0 else pts[::-1])]
                new = fresh[key] if sign > 0 else fresh[key][::-1]
                # the face's own texture, carried out to the new points
                basis = np.stack([pb - pa, pc - pa], 1)
                ta, tb, tc = (np.array(obj.vt[x[1]]) for x in (ca, cb, cc))
                vts = []
                for q in pts:
                    s, t = np.linalg.lstsq(basis, q - pa, rcond=None)[0]
                    vts.append(obj.add_vt(ta + s * (tb - ta) + t * (tc - ta)))
                na, nb = np.array(obj.vn[ca[2]]), np.array(obj.vn[cb[2]])
                n1, n2 = obj.add_vn(2 * na + nb), obj.add_vn(na + 2 * nb)
                material_of = obj.faces[k][0]
                p1, p2 = (new[0], vts[0], n1), (new[1], vts[1], n2)
                obj.faces.append((material_of, [cb, ca, p1]))
                obj.faces.append((material_of, [cb, p1, p2]))
                added += 2
    return added


# ---- subdivision

def subdivide(obj, material):
    """Loop's subdivision of the material's faces, once, shaded smooth: the faces it has after."""
    mine = [k for k, (m, _) in enumerate(obj.faces) if m == A + material]
    if not mine:
        return 0
    P, W = obj.p, obj.weld
    tris = [[int(W[x[0]]) for x in obj.faces[k][1]] for k in mine]
    place = {}
    for k in mine:
        for x in obj.faces[k][1]:
            place.setdefault(int(W[x[0]]), x[0])
    opposite, ring = collections.defaultdict(list), collections.defaultdict(set)
    for t in tris:
        for i in range(3):
            a, b, c = t[i], t[(i + 1) % 3], t[(i + 2) % 3]
            opposite[frozenset((a, b))].append(c)
            ring[a].add(b)
            ring[b].add(a)
    border = collections.defaultdict(set)
    for e, opp in opposite.items():
        if len(opp) != 2:
            a, b = tuple(e)
            border[a].add(b)
            border[b].add(a)
    pos = {w: P[i] for w, i in place.items()}
    moved = {}
    for w, around in ring.items():
        if w in border:
            ends = list(border[w])
            moved[w] = 0.75 * pos[w] + 0.125 * (pos[ends[0]] + pos[ends[1]]) if len(ends) == 2 else pos[w]
        else:
            n = len(around)
            beta = (0.625 - (0.375 + 0.25 * math.cos(2 * math.pi / n)) ** 2) / n
            moved[w] = (1 - n * beta) * pos[w] + beta * sum(pos[x] for x in around)
    middle = {}
    for e, opp in opposite.items():
        a, b = tuple(e)
        if len(opp) == 2:
            middle[e] = 0.375 * (pos[a] + pos[b]) + 0.125 * (pos[opp[0]] + pos[opp[1]])
        else:
            middle[e] = 0.5 * (pos[a] + pos[b])
    # the new faces, by welded places first, for their normals
    made = []
    for k, t in zip(mine, tris):
        c = obj.faces[k][1]
        mid = [frozenset((t[i], t[(i + 1) % 3])) for i in range(3)]
        uv = [np.array(obj.vt[x[1]]) for x in c]
        muv = [(uv[i] + uv[(i + 1) % 3]) / 2 for i in range(3)]
        corner = [(('v', t[i]), uv[i], c[i][0]) for i in range(3)]
        edge = [(('e', mid[i]), muv[i], c[i][0]) for i in range(3)]
        made += [[corner[0], edge[0], edge[2]], [corner[1], edge[1], edge[0]], [corner[2], edge[2], edge[1]],
                 [edge[0], edge[1], edge[2]]]
    where = lambda key: moved[key[1]] if key[0] == 'v' else middle[key[1]]
    normal = collections.defaultdict(lambda: np.zeros(3))
    for f in made:
        q = [where(x[0]) for x in f]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        for x in f:
            normal[x[0]] += n
    # the conversion's faces wind against their normals
    c = obj.faces[mine[0]][1]
    q = P[[x[0] for x in c]]
    flip = -1.0 if np.cross(q[1] - q[0], q[2] - q[0]) @ np.array(obj.vn[c[0][2]]) < 0 else 1.0
    vid, nid = {}, {}
    faces = []
    for f in made:
        corners = []
        for key, uv, like in f:
            if key not in vid:
                vid[key] = obj.add_v(where(key), like)
                nid[key] = obj.add_vn(flip * normal[key])
            corners.append((vid[key], obj.add_vt(uv), nid[key]))
        faces.append((A + material, corners))
    obj.faces = [f for k, f in enumerate(obj.faces) if k not in set(mine)] + faces
    return len(faces)


def centre(path):
    """The spinner, round about a point 4 mm off the line that it turns about, moved onto it: each mesh of the file
    that is round (acaxes.py's test) is moved whole. Whether it moved one."""
    import acaxes
    lines = open(path).read().split('\n')
    rows = [k for k, l in enumerate(lines) if l.startswith('v ')]
    verts, faces = acaxes.read_obj(path)                    # x, the file's z, the file's y
    u, w = acaxes.across([1, 0, 0])
    key, groups = {}, collections.defaultdict(set)
    parent = []

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    ids = []
    for q in verts:
        k = tuple(np.round(q, 5))
        if k not in key:
            key[k] = len(parent)
            parent.append(len(parent))
        ids.append(key[k])
    for f in faces:
        for a, b in zip(f, f[1:]):
            parent[find(ids[a])] = find(ids[b])
    for f in faces:
        groups[find(ids[f[0]])].update(f)
    moved = False
    for group in groups.values():
        index = sorted(group)
        found = acaxes.round_mesh(np.stack([verts[index] @ u, verts[index] @ w], axis=1))
        if found and np.linalg.norm(found[0]) > 0.0002:
            verts[index] -= found[0][0] * u + found[0][1] * w
            moved = True
    if moved:
        for k, q in zip(rows, verts):
            rest = lines[k].split()[4:]
            lines[k] = 'v %.5f %.5f %.5f %s' % (q[0], q[2], q[1], ' '.join(rest))
        open(path, 'w').write('\n'.join(lines))
    return moved


def main():
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        name = os.path.basename(path)
        if name not in OUTLINES and name not in SMOOTH:
            continue
        obj = Obj(path)
        if MARK in obj.head:
            continue
        said = []
        for material, axis in OUTLINES.get(name, []):
            beside = [tri for other in BESIDE.get(name, []) for tri in flat_faces(os.path.join(FOLDER, other), axis)]
            said.append('%d faces about %s seen along %s' % (outline(obj, material, axis, beside), material,
                                                             'xyz'[axis]))
            obj.p = np.array([[float(a) for a in row[:3]] for row in obj.v])
            keys = {}
            obj.weld = np.array([keys.setdefault(tuple(np.round(q, 4)), len(keys)) for q in obj.p])
        for material in SMOOTH.get(name, []):
            said.append('%s to %d faces' % (material, subdivide(obj, material)))
        obj.write()
        print('%s: %s' % (name, ', '.join(said)))
    # after the spinner is smoothed: Loop's subdivision draws an uneven mesh a little to one side
    if centre(os.path.join(FOLDER, 'propeller-hub.obj')):
        print('propeller-hub.obj: moved onto its axis')
    # the exhaust, rounded, takes the shared casting: dark, burnt steel
    subprocess.check_call([sys.executable, '-I', '-B', os.path.join(SCRIPTS, 'materials.py'), '--assign',
                           'albatros-d3', A + 'exhaust', 'casting'])


if __name__ == '__main__':
    main()
