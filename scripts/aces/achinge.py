#!/usr/bin/env python3
"""
Rounds the leading edge of a control surface about its hinge.

    achinge.py AIRCRAFT PART [PART ...] [--dry-run]

A surface that a modeller cut out of a wing or a tailplane often ends square at its hinge, in a flat wall that lies on
the wall of the part it hangs on. Deflected, its corners swing away from that part's skins, and the wall behind stands
in the gaps: a strip the length of the hinge that stays where it is while the surface moves. Without that wall the
gaps show the inside of the wing instead.

A control surface's leading edge is a tube about its hinge, so that no gap opens however far it turns. This takes the
flat wall out of the part's OBJ and lays a half-round in its place: from the edge of one skin forward and round to the
edge of the other, about the line midway between the two, with a cap wherever the wall ends. Each quarter takes its
paint from the skin it leaves. Where the part it hangs on is painted as one with it across the hinge, a cross or a
roundel that runs over both, the round wears what lies ahead of the edge, which is that part's own paint and carries
the marking straight on. Where it is not, the round wears the skin's own, just behind the edge, laid on it as in a
mirror, so that it is the surface's own fabric in every livery. The part's pivot and axis in aircraft.json move onto
that line, so that the round turns in place and its skins stay at the wing's at any deflection. The part that it hangs
on keeps its wall, behind the round, where nothing sees it.

The wall is the largest flat of the part that faces along its chord: the faces across the hinge that lie in one plane,
to a few millimetres. The skins' edges are the edges in that plane that a face leaves going back from, so a skin whose
wall is missing for a stretch is rounded there too; the hinge is the straight line that best lies midway between the
upper edge and the lower. The round and its caps have points of their own, at the skins' edges too: a skin that has
two faces everywhere is left unshaded by the bake, and a point shared with the round would take the round's shade onto
it.

The part's first lines say that it is done, and a second run changes nothing. acocclusion.py comes after it. The hit
boxes in aircraft.json are left as they are: the round lies inside the part that the surface hangs on.

Needs numpy.
"""
import collections
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import acjson  # noqa: E402

MARK = '# its leading edge rounded about its hinge by scripts/aces/achinge.py'
ACROSS = 0.9        # a wall's face looks this much along the chord
FLAT = 0.95         # and this much across the wall's plane, once that is fitted
PLANE = 0.006       # and its corners lie this near that plane, in metres: a wall may bend a little along its span
NEAR = 0.02         # the faces that the plane is first fitted to lie this near the largest flat
STEPS = 4           # the segments of each quarter of the round
SAME = 1e-4         # two vertexes this near are one point
THIN = 0.001        # a round thinner than this gets no cap
OUTER = 0.3         # a skin's face looks this much out of its side of the hinge
SEAM = 0.002        # two texture coordinates this near are one place in the paint

Face = collections.namedtuple('Face', 'line corners material')


def unit(v):
    return v / np.linalg.norm(v)


def obj(v):
    """An aircraft.json's vector (ahead, left, up) in an OBJ's axes (ahead, up, left)."""
    return np.array([v[0], v[2], v[1]], float)


def read(path):
    with open(path) as f:
        lines = f.read().rstrip('\n').split('\n')
    points, colours, coords, normals, faces, material = [], [], [], [], [], None
    for n, line in enumerate(lines):
        w = line.split()
        if not w:
            continue
        if w[0] == 'v':
            points.append([float(a) for a in w[1:4]])
            colours.append(' '.join(w[4:]))
        elif w[0] == 'vt':
            coords.append([float(a) for a in w[1:3]])
        elif w[0] == 'vn':
            normals.append([float(a) for a in w[1:4]])
        elif w[0] == 'usemtl':
            material = line.split(None, 1)[1].strip()
        elif w[0] == 'f':
            corners = [tuple(int(a) - 1 for a in c.split('/')) for c in w[1:]]
            if len(corners) != 3 or any(len(c) != 3 or min(c) < 0 for c in corners):
                raise ValueError('%s: line %d is not a triangle of v/vt/vn' % (path, n + 1))
            faces.append(Face(n, corners, material))
    return lines, np.array(points), colours, np.array(coords), np.array(normals), faces


def nearest(p, tri):
    """How far a point is from each triangle (n, 3, 3)."""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    ab, ac, ap = b - a, c - a, p - a
    d00, d01, d11 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1)
    d20, d21 = (ap * ab).sum(1), (ap * ac).sum(1)
    det = np.where(np.abs(d00 * d11 - d01 * d01) < 1e-20, 1, d00 * d11 - d01 * d01)
    v, w = (d11 * d20 - d01 * d21) / det, (d00 * d21 - d01 * d20) / det
    inside = (v >= 0) & (w >= 0) & (v + w <= 1)
    out = np.where(inside, np.linalg.norm(ap - v[:, None] * ab - w[:, None] * ac, axis=1), np.inf)
    for s, e in ((a, b), (b, c), (c, a)):
        d = e - s
        t = np.clip(((p - s) * d).sum(1) / np.maximum((d * d).sum(1), 1e-20), 0, 1)
        out = np.minimum(out, np.linalg.norm(p - s - t[:, None] * d, axis=1))
    return out


class Hinge:
    """One part's hinge: its wall, the skins' edges along it, and the line that the round is laid about."""

    def __init__(self, directory, part, host=None):
        self.name = part['name']
        self.path = os.path.join(directory, part['model'])
        self.host = host
        self.lines, self.points, self.colours, self.coords, self.normals, self.faces = read(self.path)
        self.done = MARK in self.lines[:3]
        if self.done:
            return
        self.pivot, self.axis = obj(part['pivot']), unit(obj(part['axis']))
        tri = self.points[[[c[0] for c in f.corners] for f in self.faces]]
        cross = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        self.area = np.linalg.norm(cross, axis=1) / 2
        self.facing = cross / np.maximum(self.area[:, None] * 2, 1e-20)
        self.tri = tri
        # A face shows from the side that its corners turn anticlockwise from, which is where its normals point.
        told = self.normals[[[c[2] for c in f.corners] for f in self.faces]].mean(1)
        real = self.area > 1e-10
        if np.mean((self.facing[real] * told[real]).sum(1) > 0) < 0.95:
            raise ValueError('%s: its faces are not wound as their normals point' % self.path)

        used = sorted({c[0] for f in self.faces for c in f.corners})
        toward = self.pivot - self.points[used].mean(0)
        ahead = unit(toward - (toward @ self.axis) * self.axis)     # from the surface to its hinge, across it

        # The wall: the largest flat that looks along the chord, either way. A plane is fitted to it by its faces'
        # areas, from the faces near it to those in it.
        across = real & (np.abs(self.facing @ ahead) > ACROSS)
        if not across.any():
            raise ValueError('%s: no face looks along its chord' % self.path)
        at = (tri.mean(1) - self.pivot) @ ahead
        order = np.argsort(at[across])
        cumulative = np.cumsum(self.area[across][order])
        middle = at[across][order][np.searchsorted(cumulative, cumulative[-1] / 2)]
        wall, normal = across & (np.abs(at - middle) < NEAR), ahead
        for reach in (NEAR / 2, PLANE, PLANE, PLANE):
            if not wall.any():
                raise ValueError('%s: no flat wall at its hinge' % self.path)
            weight = np.repeat(self.area[wall], 3)
            corners = tri[wall].reshape(-1, 3)
            origin = (corners * weight[:, None]).sum(0) / weight.sum()
            spread = ((corners - origin) * weight[:, None]).T @ (corners - origin)
            normal = np.linalg.eigh(spread)[1][:, 0]
            normal = normal if normal @ ahead > 0 else -normal
            wall = real & (np.abs(self.facing @ normal) > FLAT) & (np.abs((tri - origin) @ normal).max(1) < reach)
        self.wall = np.flatnonzero(wall)
        self.ahead = normal                                          # the wall looks this way, at what it hangs on

        # One point for the vertexes that lie together, and each point's place in the wall: along the hinge and up
        # its height.
        keys = {}
        self.weld = [keys.setdefault(tuple(np.round(p / SAME).astype(int)), len(keys)) for p in self.points]
        self.place = {self.weld[i]: p for i, p in enumerate(self.points)}
        along = unit(self.axis - (self.axis @ normal) * normal)
        rise = np.cross(normal, along)
        base = self.pivot - ((self.pivot - origin) @ normal) * normal
        flat = {i: np.array([(p - base) @ along, (p - base) @ rise]) for i, p in self.place.items()}
        before = {i: (p - origin) @ normal for i, p in self.place.items()}

        # A skin's edge at the hinge: an edge in the wall's plane, along the hinge, that a face leaves going back
        # from and none going on ahead (where a horn balance's skin runs on before the hinge, it has no edge).
        leaves = collections.defaultdict(set)
        walled = set(self.wall.tolist())
        for k, face in enumerate(self.faces):
            if k in walled or not real[k]:
                continue
            ids = [self.weld[c[0]] for c in face.corners]
            for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
                if ids[a] != ids[b] and max(abs(before[ids[a]]), abs(before[ids[b]])) < PLANE:
                    far = before[ids[c]] - (before[ids[a]] + before[ids[b]]) / 2
                    leaves[frozenset((ids[a], ids[b]))].add(-1 if far < -THIN else 1 if far > THIN else 0)
        edges = []
        for edge, ways in leaves.items():
            a, b = sorted(edge, key=lambda i: flat[i][0])
            d = flat[b] - flat[a]
            if -1 in ways and 1 not in ways and abs(d[0]) > 0.7 * np.linalg.norm(d):
                edges.append((a, b))
        # Points of the edges that all but lie together in the wall are one point of them, the foremost: a wall of
        # two layers, a millimetre apart, has a skin's edge in each.
        ends = sorted({i for edge in edges for i in edge}, key=lambda i: -before[i])
        one = {}
        for n, i in enumerate(ends):
            one[i] = next((one[j] for j in ends[:n] if np.linalg.norm(flat[i] - flat[j]) < THIN), i)
        edges = sorted({tuple(sorted((one[a], one[b]), key=lambda i: flat[i][0]))
                        for a, b in edges if one[a] != one[b]})

        # An edge that another's point lies on is cut there, so that a stretch of skin cut both coarse and fine, by a
        # face and a sliver beside it, is one line of the finer cut.
        ends = {i for edge in edges for i in edge}

        def cut(a, b):
            d = flat[b] - flat[a]
            on = [((flat[c] - flat[a]) @ d / (d @ d), c) for c in ends - {a, b}]
            on = sorted((t, c) for t, c in on if 0 < t < 1 and np.linalg.norm(flat[c] - flat[a] - t * d) < THIN)
            points = [a] + [c for _, c in on] + [b]
            return list(zip(points, points[1:]))

        edges = sorted({piece for edge in edges for piece in cut(*edge)})
        if not edges:
            raise ValueError('%s: no skin ends at its wall' % self.path)
        self.edges, self.flat = edges, flat

        def heights(s):
            """The heights of the edges that pass a place along the hinge."""
            out = []
            for a, b in edges:
                (sa, ha), (sb, hb) = flat[a], flat[b]
                if sa - SAME <= s <= sb + SAME:
                    out.append(ha + (hb - ha) * min(max((s - sa) / (sb - sa), 0), 1))
            return out

        # The hinge: the straight line that best lies midway between the upper edge and the lower, wherever both
        # are, each stretch of it counted for its length.
        where = sorted({round(float(flat[i][0]), 5) for edge in edges for i in edge})
        both = [(s, max(heights(s)), min(heights(s))) for s in where]
        both = np.array([row for row in both if row[1] - row[2] > THIN])
        if len(both) < 2:
            raise ValueError('%s: its wall has a skin at one of its edges alone' % self.path)
        mid = (both[:, 1] + both[:, 2]) / 2
        share = np.gradient(both[:, 0]) if len(both) > 2 else np.ones(len(both))
        slope, height = np.polyfit(both[:, 0], mid, 1, w=np.sqrt(np.maximum(share, 1e-6)))
        self.off = float(np.abs(mid - (height + slope * both[:, 0])).max())     # how far from straight the middle is
        self.thick = float((both[:, 1] - both[:, 2]).max())
        self.bent = float(max(abs(before[i]) for edge in edges for i in edge))  # and how far from flat the wall

        # Each edge is the upper skin's or the lower's, by the middle where it is; and the edges join into runs.
        runs = {1: collections.defaultdict(set), -1: collections.defaultdict(set)}
        for a, b in edges:
            s = (flat[a][0] + flat[b][0]) / 2
            here = heights(s)
            centre = (max(here) + min(here)) / 2 if max(here) - min(here) > THIN else height + slope * s
            side = 1 if (flat[a][1] + flat[b][1]) / 2 > centre else -1
            runs[side][a].add(b)
            runs[side][b].add(a)
        self.chains = []                                             # (side, the points in order along the hinge)
        for side in (1, -1):
            left = dict(runs[side])
            while left:
                seen, stack = set(), [next(iter(left))]
                while stack:
                    i = stack.pop()
                    if i not in seen:
                        seen.add(i)
                        stack += left[i]
                ends = [i for i in seen if len(left[i]) == 1]
                if len(ends) != 2 or any(len(left[i]) > 2 for i in seen):
                    raise ValueError('%s: a skin\'s edge at its wall is not one line' % self.path)
                chain = [min(ends, key=lambda i: flat[i][0])]
                while len(chain) < len(seen):
                    chain.append(next(i for i in left[chain[-1]] if i not in chain[-2:]))
                self.chains.append((side, chain))
                for i in seen:
                    del left[i]
        if {side for side, _ in self.chains} != {1, -1}:
            raise ValueError('%s: its wall has a skin at one of its edges alone' % self.path)

        self.line = unit(along + slope * rise)
        self.line = self.line if self.line @ self.axis > 0 else -self.line
        self.up = unit(np.cross(normal, self.line))
        self.up = self.up if self.up @ rise > 0 else -self.up
        self.origin = base + height * rise                           # the hinge, as far along it as the pivot was
        self.moved = float(np.linalg.norm(self.pivot - self.origin))
        self.turned = math.degrees(math.acos(min(1, abs(self.line @ self.axis))))

    def skin(self, side):
        """The faces of the skin on one side of the hinge, those that look out of it."""
        looks = (self.facing @ self.up) * side > OUTER
        looks[self.wall] = False
        return np.flatnonzero(looks & (self.area > 1e-10))

    def build(self):
        """The round: its vertexes' lines, and its faces' by their material."""
        out_v, out_vt, out_vn, out_f = [], [], [], collections.defaultdict(list)
        self.onward = 0
        nv, nt, nn = len(self.points), len(self.coords), len(self.normals)
        place = {}
        first = {i: k for k, i in reversed(list(enumerate(self.weld)))}     # a vertex at each point, for its colour

        def vertex(p, colour):
            out_v.append(('v %.5f %.5f %.5f %s' % (p[0], p[1], p[2], colour)).rstrip())
            place[nv + len(out_v) - 1] = np.array(p)
            return nv + len(out_v) - 1

        def coord(t):
            out_vt.append('vt %.5f %.5f' % (t[0], t[1]))
            return nt + len(out_vt) - 1

        def normal(n):
            out_vn.append('vn %.5f %.5f %.5f' % (n[0], n[1], n[2]))
            return nn + len(out_vn) - 1

        def triangle(material, corners, outward):
            """One triangle of corners (vertex, coordinate, normal), wound to show from where `outward` points."""
            p = np.array([place[k[0]] for k in corners])
            n = np.cross(p[1] - p[0], p[2] - p[0])
            if np.linalg.norm(n) < 1e-14:
                return
            if n @ outward < 0:
                corners = [corners[0], corners[2], corners[1]]
            out_f[material].append('f ' + ' '.join('%d/%d/%d' % (v + 1, t + 1, n + 1) for v, t, n in corners))

        for side, chain in self.chains:
            skin = self.skin(side)
            if not len(skin):
                raise ValueError('%s: no skin beside its wall' % self.path)
            # Each point's arc: its vertexes and normals, the directions they look, and how far round each is.
            arcs = []
            for i in chain:
                p = self.place[i]
                rel = p - self.origin
                centre = self.origin + (rel @ self.line) * self.line + (rel @ self.ahead) * self.ahead
                radius = abs(rel @ self.up)
                # the skin's own normal where the round leaves it, so that the two shade as one
                mine = [self.normals[c[2]] for k in skin for c in self.faces[k].corners if self.weld[c[0]] == i]
                arc = []
                for step in range(STEPS + 1):
                    angle = math.radians(step * 90 / STEPS)
                    out = math.sin(angle) * self.ahead + math.cos(angle) * side * self.up
                    at = centre + radius * out if step else p
                    look = unit(np.sum(mine, 0)) if not step and mine else out
                    arc.append((vertex(at, self.colours[first[i]]), normal(look), out, radius * angle))
                arcs.append((p, centre, radius, arc))

            paints = []
            if self.host and os.path.exists(self.host):
                _, there, _, theirs, _, hosts = read(self.host)
                held = there[[[c[0] for c in f.corners] for f in hosts]]
                looks = np.cross(held[:, 1] - held[:, 0], held[:, 2] - held[:, 0])
                hosts = [(f, tri) for f, tri, n in zip(hosts, held, looks)
                         if np.linalg.norm(n) > 2e-10 and (n @ self.up) * side > OUTER * np.linalg.norm(n)]
                held = np.array([tri for _, tri in hosts]).reshape(-1, 3, 3)
            else:
                hosts, held = [], np.zeros((0, 3, 3))

            def carries(p, t, material):
                """Whether the skin of the part that this one hangs on has, at a point of the edge, the same paint
                as it: the two are painted as one across the hinge."""
                if not len(held):
                    return False
                far = nearest(p, held)
                k = int(np.argmin(far))
                face, tri = hosts[k]
                if far[k] > THIN or face.material != material:
                    return False
                e = np.array([tri[1] - tri[0], tri[2] - tri[0]]).T
                c = theirs[[corner[1] for corner in face.corners]]
                there = c[0] + np.array([c[1] - c[0], c[2] - c[0]]).T @ np.linalg.pinv(e) @ (p - tri[0])
                return np.abs(there - t).max() < SEAM

            for (pa, _, _, a), (pb, _, _, b) in zip(arcs, arcs[1:]):
                # The paint: the skin's face at this stretch of its edge, read as far behind the edge as the
                # round has gone before it.
                k = skin[np.argmin(nearest((pa + pb) / 2, self.tri[skin]))]
                face = self.faces[k]
                p0, e = self.tri[k][0], np.array([self.tri[k][1] - self.tri[k][0], self.tri[k][2] - self.tri[k][0]]).T
                t = self.coords[[c[1] for c in face.corners]]
                paint = np.array([t[1] - t[0], t[2] - t[0]]).T @ np.linalg.pinv(e)
                back = -self.ahead - (-self.ahead @ self.facing[k]) * self.facing[k]
                along = unit(pb - pa)
                back = unit(back - (back @ along) * along)
                if all(carries(q, t[0] + paint @ (q - p0), face.material) for q in (pa, pb)):
                    back = -back        # painted as one with what it hangs on: the paint ahead of the edge
                    self.onward += 1
                at = lambda p, far: coord(t[0] + paint @ (p + far * back - p0))
                ta = [at(pa, far) for _, _, _, far in a]
                tb = [at(pb, far) for _, _, _, far in b]
                paints.append((face.material, ta, tb))
                for step in range(STEPS):
                    outward = unit(a[step][2] + a[step + 1][2])
                    quad = [(a[step][0], ta[step], a[step][1]), (b[step][0], tb[step], b[step][1]),
                            (b[step + 1][0], tb[step + 1], b[step + 1][1]),
                            (a[step + 1][0], ta[step + 1], a[step + 1][1])]
                    triangle(face.material, [quad[0], quad[1], quad[2]], outward)
                    triangle(face.material, [quad[0], quad[2], quad[3]], outward)

            # A cap at each end: a fan about the hinge, of points of its own.
            for (p, centre, radius, arc), (material, ta, tb), other in ((arcs[0], paints[0], arcs[1]),
                                                                        (arcs[-1], paints[-1], arcs[-2])):
                if radius < THIN:
                    continue
                paint = ta if arc is arcs[0][3] else tb
                outward = self.line if (p - other[0]) @ self.line > 0 else -self.line
                colour = self.colours[first[chain[0]]]
                hub, flat = vertex(centre, colour), normal(outward)
                rim = [vertex(place[corner[0]], colour) for corner in arc]
                for step in range(STEPS):
                    triangle(material, [(hub, paint[STEPS // 2], flat), (rim[step], paint[step], flat),
                                        (rim[step + 1], paint[step + 1], flat)], outward)

        return out_v + out_vt + out_vn, out_f

    def text(self):
        """The part's OBJ with its wall out and its round in: the round's faces after the last of their material's,
        so that they are drawn with them, and its vertexes at the end."""
        walled = {self.faces[k].line for k in self.wall}
        added, faces = self.build()
        last = {face.material: face.line for face in self.faces if face.line not in walled}
        kept = []
        for n, line in enumerate(self.lines):
            if n not in walled:
                kept.append(line)
            for material in [m for m in faces if last.get(m) == n]:
                kept += faces.pop(material)
        for material, lines in faces.items():          # a material that the wall alone wore
            kept += ['usemtl ' + material] + lines
        count = len([line for line in kept if line.startswith('f ')]) - len(self.faces) + len(walled)
        kept.insert(1 if kept[0].startswith('#') else 0, MARK)
        return '\n'.join(kept + added) + '\n', count

    def vectors(self):
        """The hinge's pivot and axis as aircraft.json has them: ahead, left, up, to a tenth of a millimetre."""
        tidy = lambda v: [round(float(x), 4) + 0.0 for x in (v[0], v[2], v[1])]
        return tidy(self.origin), tidy(self.line)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry-run' in sys.argv[1:]
    if len(args) < 2:
        sys.exit(__doc__)
    aircraft, names = args[0], args[1:]
    directory = os.path.join(acjson.AIRCRAFT, aircraft)
    path = os.path.join(directory, 'aircraft.json')
    flat = acjson.read_flat(path)
    parts = {p['name']: p for p in flat}
    for name in names:
        part = parts.get(name)
        if not part or not part.get('model') or 'axis' not in part:
            sys.exit('%s has no part %s that turns' % (aircraft, name))
        parent = parts.get(part.get('parent') or '', {}).get('model') or aircraft + '.obj'
        hinge = Hinge(directory, part, os.path.join(directory, parent))
        if hinge.done:
            print('%s %s: its leading edge is round already' % (aircraft, name))
            continue
        text, count = hinge.text()
        pivot, axis = hinge.vectors()
        stretches = sum(len(chain) - 1 for _, chain in hinge.chains)
        print('%s %s: %d of its %d stretches are painted as one with %s' % (aircraft, name, hinge.onward, stretches,
                                                                            parent))
        print('%s %s: a flat wall of %d faces out, a round of %d in, of %d runs, up to %.0f mm thick; the hinge is at '
              '%s along %s, %.1f mm and %.2f degrees from where it was; the middle of the wall is within %.1f mm of '
              'that line, and its edges within %.1f mm of one plane' % (
                  aircraft, name, len(hinge.wall), count, len(hinge.chains), hinge.thick * 1000,
                  ', '.join('%g' % x for x in pivot), ', '.join('%g' % x for x in axis),
                  hinge.moved * 1000, hinge.turned, hinge.off * 1000, hinge.bent * 1000))
        if dry:
            continue
        part['pivot'], part['axis'] = pivot, axis
        with open(hinge.path, 'w') as f:
            f.write(text)
    if not dry:
        acjson.write_flat(path, flat)       # the parts alone, as acjson.py writes them: every other byte is kept


if __name__ == '__main__':
    main()
