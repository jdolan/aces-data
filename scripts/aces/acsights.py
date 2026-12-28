#!/usr/bin/env python3
"""
A pilot's ring sight and windscreen, built into an OBJ. Each aircraft's sights.py says where they stand and which faces
they replace (sopwith-snipe, sopwith-pup):

- the ring sight: a smooth ring of thin wire, and its post as a fighter's foresight was made: a collar at the foot, a
  round stem to the ring, and above it a spike that tapers to a bead at the ring's middle
- the windscreen: its frame a round tube with rounded top corners, and its glass cut to them

The OBJ's axes are x to the nose, up, left. Needs numpy.
"""
import collections
import numpy as np

RADIUS, WIRE = 0.050, 0.0028                  # the ring's radius, and its wire's
COLLAR, STEM = (0.0062, 0.006), 0.0036        # the collar's radius and height, and the stem's radius
SPIKE, BEAD = (0.0024, 0.0012), 0.0038        # the spike's radius at the ring's wire and under the bead; the bead's
GLASS_HALF = 0.0019                           # half the pane's thickness


def unit(a):
    return a / np.linalg.norm(a)


def arch(foot, top, radius, steps=10):
    """A line up from the left foot, round to the right foot, its two top corners arcs of that radius."""
    a, b = np.array(foot), np.array(top)
    c, d = b * (1, 1, -1), a * (1, 1, -1)

    def bend(before, corner, after):
        into, out = unit(corner - before), unit(after - corner)
        turn = np.arccos(np.clip(into @ out, -1, 1))
        start = corner - into * radius * np.tan(turn / 2)
        inward = unit(out - into * (into @ out))
        middle = start + inward * radius
        return [middle - inward * radius * np.cos(t) + into * radius * np.sin(t)
                for t in np.linspace(0, turn, steps + 1)]

    return np.array([a] + bend(a, b, c) + bend(b, c, d) + [d])


class Mesh:
    """The OBJ: its lines, and what is added to it."""

    def __init__(self, path):
        self.path = path
        self.lines = open(path).read().split('\n')
        self.v, self.grey, self.vn, self.faces = [], [], [], []
        self.nvt, material = 0, None
        for k, line in enumerate(self.lines):
            word = line.split()
            if not word:
                continue
            if word[0] == 'v':
                self.v.append([float(s) for s in word[1:4]])
                self.grey.append(float(word[4]) if len(word) > 4 else 1.0)
            elif word[0] == 'vt':
                self.nvt += 1
            elif word[0] == 'vn':
                self.vn.append([float(s) for s in word[1:4]])
            elif word[0] == 'usemtl':
                material = word[1]
            elif word[0] == 'f':
                self.faces.append((material.split('/')[-1], k,
                                   [[int(a) - 1 for a in w.split('/')] for w in word[1:]]))
        self.v = np.array(self.v)
        self.more_v, self.more_t, self.more_n = [], [], []
        self.gone, self.added = set(), collections.defaultdict(list)

    def points(self, face):
        return self.v[[c[0] for c in face[2]]]

    def pieces(self):
        """The faces in the pieces that touch: corners at one place are one."""
        key = {}
        ids = [key.setdefault(tuple(np.round(p, 4)), len(key)) for p in self.v]
        parent = list(range(len(key)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        for _, _, corners in self.faces:
            for c in corners[1:]:
                a, b = find(ids[corners[0][0]]), find(ids[c[0]])
                if a != b:
                    parent[a] = b
        out = collections.defaultdict(list)
        for face in self.faces:
            out[find(ids[face[2][0][0]])].append(face)
        return list(out.values())

    def drop(self, faces):
        self.gone |= {k for _, k, _ in faces}

    def triangle(self, at, points, normals, coords, grey, outward):
        """Adds a triangle where the face on line `at` stands, wound to face outward."""
        if np.cross(points[1] - points[0], points[2] - points[0]) @ outward < 0:
            points, normals, coords, grey = ([a[0], a[2], a[1]] for a in (points, normals, coords, grey))
        words = []
        for p, n, t, g in zip(points, normals, coords, grey):
            self.more_v.append('v %.5f %.5f %.5f %.2f %.2f %.2f' % (*p, g, g, g))
            self.more_t.append('vt %.6f %.6f' % tuple(t))
            self.more_n.append('vn %.5f %.5f %.5f' % tuple(n))
            words.append('%d/%d/%d' % (len(self.v) + len(self.more_v), self.nvt + len(self.more_t),
                                       len(self.vn) + len(self.more_n)))
        self.added[at].append('f ' + ' '.join(words))

    def sweep(self, at, path, radius, sides, plane, coord, grey, closed=False):
        """A round tube along a flat path, `plane` the normal of the plane that it lies in."""
        n = len(path)
        length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([path, path[:1]]), axis=0), axis=1))])
        rings = []
        for i in range(n):
            before = path[i - 1] if closed or i else path[i]
            after = path[(i + 1) % n] if closed or i < n - 1 else path[i]
            side = unit(np.cross(unit(after - before), plane))
            rings.append([np.cos(t) * plane + np.sin(t) * side for t in np.arange(sides) * 2 * np.pi / sides])
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            for k in range(sides):
                for cs in (((i, i, k), (j, i + 1, k), (j, i + 1, k + 1)), ((i, i, k), (j, i + 1, k + 1), (i, i, k + 1))):
                    normals = [rings[a][s % sides] for a, _, s in cs]
                    self.triangle(at, [path[a] + rings[a][s % sides] * radius for a, _, s in cs], normals,
                                  [coord(length[l], s / sides) for _, l, s in cs], [grey(path[a]) for a, _, _ in cs],
                                  sum(normals))
        if not closed:
            for end, out in ((0, unit(path[0] - path[1])), (n - 1, unit(path[-1] - path[-2]))):
                for k in range(sides):
                    points = [path[end], path[end] + rings[end][k] * radius, path[end] + rings[end][(k + 1) % sides] * radius]
                    self.triangle(at, points, [out] * 3, [coord(length[end], k / sides)] * 3, [grey(path[end])] * 3, out)

    def write(self):
        out = []
        for k, line in enumerate(self.lines):
            out += self.added.get(k, [])
            if k not in self.gone:
                out.append(line)
        while out and not out[-1]:
            out.pop()
        open(self.path, 'w').write('\n'.join(out + self.more_v + self.more_t + self.more_n) + '\n')


def post(height):
    """The post's profile from its foot to the ring's middle, `height` above: each a band from one height and radius to
    the next, with its normals, outward and up, at either end."""
    def band(low, high, smooth=None):
        (h0, r0), (h1, r1) = low, high
        flat = unit(np.array((h1 - h0, r0 - r1)))
        return (low, high) + (smooth or (flat, flat))

    middle = height
    ring = middle - RADIUS + WIRE                               # the ring's inner edge, where the spike starts
    collar, high = COLLAR
    under = -np.arccos(SPIKE[1] / BEAD)                         # where the bead meets the spike
    rows = [band((0, collar), (high, collar)), band((high, collar), (high, STEM)),
            band((high, STEM), (ring, STEM)), band((ring, STEM), (ring, SPIKE[0])),
            band((ring, SPIKE[0]), (middle + BEAD * np.sin(under), SPIKE[1]))]
    turns = np.linspace(under, np.pi / 2, 9)
    for a, b in zip(turns, turns[1:]):
        rows.append(band((middle + BEAD * np.sin(a), BEAD * np.cos(a)),
                         (middle + BEAD * np.sin(b), BEAD * np.cos(b)),
                         tuple(np.array((np.cos(t), np.sin(t))) for t in (a, b))))
    return rows


def ring_sight(mesh, old, centre, foot, like=None):
    """Replaces the faces `old` with a ring at `centre`, facing along x, and its post up from the height `foot`; the
    new faces take the old ones' material. Where the gun has no sight to replace, `old` is empty and the new faces
    go with the faces `like`, in their material, which stay. Says how many they are, or 0 if `old` is them already."""
    sides, rows = 12, post(centre[1] - foot)
    count = 48 * 8 * 2 + sum(sides * (2 if high[1] > 1e-6 else 1) for _, high, _, _ in rows)
    if len(old) == count:
        return 0
    grey = float(np.mean([mesh.grey[c[0]] for f in old or like for c in f[2]]))
    at = (old or like)[0][1]
    mesh.drop(old)
    nose = np.array((1.0, 0.0, 0.0))
    turn = np.arange(48) * 2 * np.pi / 48
    ring = np.array(centre) + RADIUS * np.stack([0 * turn, np.cos(turn), np.sin(turn)], axis=1)
    mesh.sweep(at, ring, WIRE, 8, nose, lambda s, a: (s / 0.1, a * 0.2), lambda p: grey, closed=True)

    up = np.array((0.0, 1.0, 0.0))
    base = np.array((centre[0], foot, 0.0))
    around = [np.array((np.cos(t), 0.0, np.sin(t))) for t in np.arange(sides) * 2 * np.pi / sides]

    def corner(end, normal, k):
        height, radius = end
        out = around[k % sides]
        return (base + up * height + out * radius, unit(out * normal[0] + up * normal[1]),
                (height / 0.1, k / sides * 0.2))

    for low, high, n0, n1 in rows:
        for k in range(sides):
            a, b = corner(low, n0, k), corner(low, n0, k + 1)
            c, d = corner(high, n1, k + 1), corner(high, n1, k)
            for tri in ((a, b, c), (a, c, d))[:2 if high[1] > 1e-6 else 1]:
                points, normals, coords = (list(x) for x in zip(*tri))
                # outward: by the profile, not the triangle, so that a flat step faces up
                outward = (around[k] + around[(k + 1) % sides]) / 2 * n0[0] + up * n0[1]
                mesh.triangle(at, points, normals, coords, [grey] * 3, outward)
    return count


def windscreen(mesh, frame, glass, line, pane, tube, corner, coord=None):
    """Replaces the faces of a windscreen's frame and glass. `line` and `pane` are the foot and top corner, on one side,
    of the middle line of the frame and of the glass; `tube` is the frame's radius, `corner` the radius of its top
    corners; `coord` gives a texture coordinate from the metres along the frame and the turn about it. Says how many
    faces the new frame has, or 0 if `frame` is it already."""
    if len(frame) == 480:
        return 0

    def greys(faces):
        """The grey of the nearest corner of what stood there."""
        ids = np.array(sorted({c[0] for f in faces for c in f[2]}))
        return lambda p: mesh.grey[ids[np.argmin(np.linalg.norm(mesh.v[ids] - p, axis=1))]]

    at, grey = frame[0][1], greys(frame)
    mesh.drop(frame)
    path = arch(*line, corner)
    total = np.linalg.norm(np.diff(path, axis=0), axis=1).sum()
    plane = unit(np.cross(path[-1] - path[0], np.array(line[1]) - np.array(line[0])))
    mesh.sweep(at, path, tube, 10, plane, lambda s, a: coord(min(s / total, 1.0), a) if coord else (s / 0.1, a * 0.2),
               grey)

    at, grey = glass[0][1], greys(glass)
    mesh.drop(glass)
    outline = arch(*pane, corner - 0.006)                   # the glass turns a little tighter, inside the frame
    ahead = unit(np.cross(outline[-1] - outline[0], np.array(pane[1]) - np.array(pane[0])))
    ahead = ahead if ahead[0] > 0 else -ahead
    sides = [outline + ahead * GLASS_HALF, outline - ahead * GLASS_HALF]
    middle = outline.mean(0)

    def flat(points, normal):
        mesh.triangle(at, points, [normal] * 3, [(0.5, 0.5)] * 3, [grey(p) for p in points], normal)

    for side, normal in zip(sides, (ahead, -ahead)):
        for i in range(1, len(outline) - 1):
            flat([side[0], side[i], side[i + 1]], normal)
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        out = np.cross(outline[j] - outline[i], ahead)
        out = unit(out if out @ ((outline[i] + outline[j]) / 2 - middle) > 0 else -out)
        flat([sides[0][i], sides[0][j], sides[1][j]], out)
        flat([sides[0][i], sides[1][j], sides[1][i]], out)
    return 480


