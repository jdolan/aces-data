#!/usr/bin/env python3
"""
Builds the Zeppelin-Staaken R.VI's cabin as a closed room within the hull.

The source's cabin is its hull seen from inside, with a floor, two slab seats, three painted dials and a kit of loose
window frames: the hull's skin has seams that show the sky, the conversion's lining (the skin's own faces turned in)
stops a metre behind the seats, the side panes stand upright where the hull leans in, and the windscreen's outer
panes reach past the hull's corners. Here all of that goes (the lining, the dials and their board, the floor, the
seats, the control columns, the frames and the glass) and a room is built in its place, after the one photograph of
an R.VI's cabin (San Diego Air and Space Museum, 16_004631):

  - a lining that follows the hull 3 cm inside it: plywood walls, a floor of boards 14 cm lower than the source's,
    a roof of cloth on its bows, a rear bulkhead with a door, and a dark front bulkhead with an arched doorway to
    the nose, under a sill that runs to the windscreen;
  - the nine panes again, each in the plane of its opening in the skin, with a frame round it that reaches from
    outside the skin to inside the lining, so that no edge of either shows; a diagonal steel tube across the larger
    side panes, as the photograph has them;
  - two padded seats, 17 cm lower than the source's (aircraft.json and model.cfg follow: the pilots' eyes were level
    with the windows' heads), a control wheel on a column before each, and the engines' levers between them;
  - instruments from our Gotha G.V (FlightGear's, by Emmanuel Baranger): a compass on the sill, and before each pilot
    a tachometer, an airspeed indicator and an altimeter, under the sill, where they are seen over the wheel. They
    and the wheels are model.cfg's `internal` faces: drawn for the aircraft's own pilot alone.

    cabin.py [airframe.obj]

Run it after metals.py and before acocclusion.py. A fresh conversion's skin runs on behind every pane, and
windows.py opens it first. A file that holds the room already is left as it is; the textures are written the same
each time, and model.cfg is given its `internal` block if it has none. Run with Python's -I; needs numpy, scipy and Pillow.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(os.path.dirname(HERE)), HERE]
from acmaps import noise, write_material
import acleather
from windows import MARK as OPENED, opened
import spec

AIRCRAFT = 'staaken-r6'
FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT))
GOTHA = os.path.join(os.path.dirname(FOLDER), 'gotha-g5', 'gotha-g5.obj')
M = 'aircraft/%s/' % AIRCRAFT
G = 'aircraft/gotha-g5/'
MARK = '# staaken-r6/cabin.py: the cabin, built as a room within the hull'
X, UP, ACROSS = 0, 1, 2         # the OBJ's axes: toward the nose, up, toward the left wing
AHEAD, ABOVE, LEFT = np.eye(3)

# what goes: the conversion's lining, 8 mm inside the skin and forward of FROM_X, and each piece of these materials
# that lies wholly within its box (the fittings' reach the window frames, outside the skin)
INSET, FROM_X = 0.008, 6.5
GONE = (M + 'cabin', M + 'dials', M + 'glass')
WITHIN = {M + 'fittings': ((7.40, -1.26, -0.90), (9.70, 0.02, 0.90)),
          'aircraft/common/casting': ((7.40, -1.70, -0.70), (9.70, -0.10, 0.70)),
          M + 'fuselage': ((7.40, -1.30, -0.70), (9.70, -0.10, 0.70))}
STALE = ('dials.jpg', 'dials_norm.jpg', 'dials_spec.png', 'dials.mat')      # the dials' pictures, which nothing wears
INTERNAL = ('airtemp', 'asi', 'compass', 'rpm', 'yoke')     # the Gotha's faces: for the aircraft's own pilot alone

# the room, in metres
REAR, FRONT = 7.45, 9.40        # its bulkheads
FLOOR = -1.35                   # 14 cm under the source's, so that the seats can sit as low as the photograph's
SEAT = -0.97                    # the cushions' tops: 17 cm under the source's
LINING = 0.03                   # how far inside the skin the lining lies
LAP = 0.02                      # how far each sheet of it runs on past the next, so that none parts from another
MIDDLE = -0.8                   # a height within the hull, about which its outline is one turn
CENTRE = np.array((8.4, -0.5, 0.0))
STATIONS, BOWS = 9, 8           # the lining's stations along the room, and its steps over each half of the roof
PILOTS = (-0.36, 0.36)          # the pilots' seats, across the cabin: aircraft.json's
# a pane's frame: how far it stands outside its opening's plane and reaches inside it, and its width over the glass
PROUD, DEEP, OVER = 0.024, 0.05, 0.012
RAIL, POST, MULLION = 0.032, 0.045, 0.022    # a frame's width beyond its opening: above and below it, at the cabin's
CORNER, CORNER_DEEP = 0.085, 0.08          # rear, between the windscreen's panes, and at the windscreen's corners,
#                                             where the skin turns away from the panes and the frame reaches deeper
GLAZING = 0.012                 # the glass's depth inside its opening's plane
PAINT = (0.80, 0.19)            # the frames' paint: where the source's frames lay on the fittings' sheet
TUBE = 0.011                    # the steel tubes' radius
DOOR = (0.27, -0.85, 0.28)      # the doorway to the nose: its half width, where its arch springs, and its depth
WHEEL = (8.87, -0.62, 0.21)     # each control wheel: its station, its height and its radius: its rim's top lies 8 cm
#                                 under the pilot's line of sight to the foot of his instruments
COMPASS = 0.17                  # the compass's width on the sill
DIALS = -0.48                   # the height of the instruments' row: from the pilot's eye the tachometers' tops lie
#                                 2 cm under the sill's edge, which stands before the panel, and their feet 3 cm
#                                 over the wheel's rim

# the textures
TILE = 1.0                      # metres of wall that the cabin's tile covers, each way
SIZE = 1024
# the textures' colours. All of the room is in the shade, which the game draws deep: the first ones, a third
# darker, were all but black there (the Orchestrator's frames of 28 December)
PLY = (132.0, 100.0, 66.0)      # varnished birch ply
FRAME = (92.0, 66.0, 44.0)      # its frames, ash, darker under their varnish
BOARD = (156.0, 136.0, 106.0)   # the floor's boards, scrubbed pine
CLOTH = (150.0, 141.0, 120.0)   # the roof's doped linen, seen from inside
BOW = (86.0, 62.0, 40.0)        # and its bows
DARK = (72.0, 54.0, 40.0)       # the front bulkhead's dark stain
HIDE = (62, 45, 34)             # the seats' leather


# ----------------------------------------------------------------------------------------------- the hull


class Hull:
    """The fuselage's skin, as its triangles: its outline at a station, and what follows from that."""

    def __init__(self, triangles):
        self.triangles = triangles
        self.lo, self.hi = triangles[:, :, X].min(1), triangles[:, :, X].max(1)
        self.outlines = {}

    def outline(self, x):
        """The left half of the skin's outline at a station, from keel to crown, as (across, up). Through a window
        it runs straight from the sill to the head, as the pane does."""
        if x not in self.outlines:
            points = []
            for t in self.triangles[(self.lo <= x) & (self.hi >= x)]:
                d = t[:, X] - x
                for a, b in ((0, 1), (1, 2), (2, 0)):
                    if (d[a] > 0) != (d[b] > 0):
                        points.append(t[a] + d[a] / (d[a] - d[b]) * (t[b] - t[a]))
            q = np.array(points)[:, [ACROSS, UP]]
            q = np.unique(q[q[:, 0] > -1e-6].round(4), axis=0)
            self.outlines[x] = q[np.argsort(np.arctan2(q[:, 0], MIDDLE - q[:, 1]))]
        return self.outlines[x]

    def side(self, x, y):
        """How far out the skin is at a height up its side."""
        q = self.outline(x)
        return max(a[0] + (y - a[1]) / (b[1] - a[1]) * (b[0] - a[0])
                   for a, b in zip(q[:-1], q[1:]) if (a[1] - y) * (b[1] - y) <= 0 and a[1] != b[1])

    def roof(self, x, head, inside):
        """The outline from the windows' head to the crown, in BOWS even steps, `inside` the skin: (across, up)."""
        q = self.outline(x)
        after = max(i for i in range(len(q) - 1) if q[i, 1] < head <= q[i + 1, 1]) + 1
        path = np.vstack(([self.side(x, head), head], q[after:], [0.0, q[-1, 1]]))
        path = path[np.r_[True, np.linalg.norm(np.diff(path, axis=0), axis=1) > 1e-6]]
        along = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
        steps = np.linspace(0, along[-1], BOWS + 1)
        even = np.stack([np.interp(steps, along, path[:, k]) for k in (0, 1)], axis=1)
        tangent = np.gradient(even, axis=0)
        normal = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1)
        normal /= np.linalg.norm(normal, axis=1)[:, None]
        normal[normal[:, 1] > 0] *= -1                          # into the room: downward
        even = even + inside * normal
        even[-1, 0] = 0.0
        return even


# ----------------------------------------------------------------------------------------------- the faces


class Build:
    """The room's faces: corners (a place, a texture coordinate and a normal each) and, by material, triangles of
    them. A triangle is seen from the side that its corners turn anticlockwise on, as the OBJ's other faces are."""

    def __init__(self):
        self.v, self.vt, self.vn, self.faces = [], [], [], {}

    def add(self, material, places, coordinates, normals, triangles):
        first = len(self.v)
        self.v.extend(np.asarray(places, float).tolist())
        self.vt.extend(np.asarray(coordinates, float).tolist())
        self.vn.extend(np.asarray(normals, float).tolist())
        self.faces.setdefault(material, []).extend((np.asarray(triangles) + first).tolist())

    def count(self):
        return sum(len(f) for f in self.faces.values())

    def sheet(self, material, places, paint, toward):
        """A smooth sheet through a grid of places, seen from the side that `toward` is on. `paint` gives a place
        its texture coordinate, or is the grid's coordinates."""
        p = np.asarray(places, float)
        rows, columns = p.shape[:2]
        normal = np.cross(np.gradient(p, axis=0), np.gradient(p, axis=1))
        normal /= np.maximum(np.linalg.norm(normal, axis=2), 1e-12)[..., None]
        turn = normal.reshape(-1, 3).mean(0) @ (np.asarray(toward) - p.reshape(-1, 3).mean(0)) < 0
        if turn:
            normal = -normal
        k = lambda i, j: i * columns + j
        triangles = []
        for i in range(rows - 1):
            for j in range(columns - 1):
                a, b, c, d = k(i, j), k(i + 1, j), k(i + 1, j + 1), k(i, j + 1)
                triangles += [(a, c, b), (a, d, c)] if turn else [(a, b, c), (a, c, d)]
        flat = p.reshape(-1, 3)
        coordinates = [paint(q) for q in flat] if callable(paint) else np.asarray(paint, float).reshape(-1, 2)
        self.add(material, flat, coordinates, normal.reshape(-1, 3), triangles)

    def face(self, material, loop, paint, toward=None, away=None, fan=None):
        """A flat face through a loop of places, as a fan from its first, or from the place `fan` within it, seen
        from `toward`'s side, or from the side that `away` is not on."""
        p = np.asarray(loop, float)
        normal = np.zeros(3)
        for a, b in zip(p, np.roll(p, -1, axis=0)):
            normal += np.cross(a, b)
        normal /= np.linalg.norm(normal)
        aim = (np.asarray(toward) - p.mean(0)) if toward is not None else (p.mean(0) - np.asarray(away))
        if normal @ aim < 0:
            normal, p = -normal, p[::-1]
        n = len(p)
        if fan is None:
            triangles = [(0, i, i + 1) for i in range(1, n - 1)]
        else:
            p, triangles = np.vstack((p, fan)), [(n, i, (i + 1) % n) for i in range(n)]
        self.add(material, p, [paint(q) for q in p], [normal] * len(p), triangles)

    def box(self, material, near, far, paint):
        """A closed box between two loops of four corners, each of its faces seen from outside it. `paint` gives a
        face's loop its paint."""
        near, far = np.asarray(near, float), np.asarray(far, float)
        middle = np.vstack((near, far)).mean(0)
        for loop in (near, far, *([near[i], near[(i + 1) % 4], far[(i + 1) % 4], far[i]] for i in range(4))):
            self.face(material, loop, paint(np.asarray(loop)), away=middle)

    def beam(self, material, a, b, section, paint):
        """A box from a to b whose ends are `section`, four offsets from its line."""
        self.box(material, [a + s for s in section], [b + s for s in section], paint)

    def slab(self, material, origin, u, v, w, paint):
        """A box from a corner along three edges."""
        near = [origin, origin + u, origin + u + v, origin + v]
        self.box(material, near, [q + w for q in near], paint)

    def tube(self, material, a, b, radius, tile, sides=8):
        """A round tube from a to b, closed at its ends, its paint laid along it and round it: `tile` is the metres
        that a tiling material's tile covers, or one place on a sheet, (u, v), for plain paint."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        axis = (b - a) / np.linalg.norm(b - a)
        u = np.cross(axis, ABOVE if abs(axis @ ABOVE) < 0.9 else AHEAD)
        u /= np.linalg.norm(u)
        w = np.cross(axis, u)
        turn = np.linspace(0, 2 * np.pi, sides + 1)
        ring = np.cos(turn)[:, None] * u + np.sin(turn)[:, None] * w
        places = np.vstack((a + radius * ring, b + radius * ring))
        k = sides + 1
        triangles = [t for i in range(sides) for t in ((i, i + 1, k + i + 1), (i, k + i + 1, k + i))]
        if np.cross(places[1] - places[0], places[k + 1] - places[0]) @ ring[0] < 0:
            triangles = [t[::-1] for t in triangles]
        if np.ndim(tile):
            coordinates, cap = [tile] * len(places), lambda end: (lambda q: tile)
        else:
            round_it, long = turn * radius / tile, np.linalg.norm(b - a) / tile
            coordinates = [(0.0, r) for r in round_it] + [(long, r) for r in round_it]
            cap = lambda end: (lambda q: tuple((q - end) @ np.array((u, w)).T / tile))
        self.add(material, places, coordinates, np.vstack((ring, ring)), triangles)
        for end, other in ((a, b), (b, a)):
            self.face(material, end + radius * ring[:-1], cap(end), away=other)


def tiled(u, v, tile=TILE):
    """A tiling material's paint: two of the OBJ's axes, in metres over the tile."""
    return lambda q: (q[u] / tile, q[v] / tile)


def wrapped(tile):
    """A tiling material's paint on a box: each face by its own longest edge, and the edge across it."""
    def of(loop):
        u, v = loop[1] - loop[0], loop[-1] - loop[0]
        if np.linalg.norm(v) > np.linalg.norm(u):
            u, v = v, u
        u = u / np.linalg.norm(u)
        v = v - (v @ u) * u
        v = v / np.linalg.norm(v)
        return lambda q: ((q - loop[0]) @ u / tile, (q - loop[0]) @ v / tile)
    return of


def spot(at):
    """One place on a sheet, for the whole of a box: plain paint."""
    return lambda loop: (lambda q: at)


# ----------------------------------------------------------------------------------------------- the windows


def panes(v, faces):
    """The source's panes, each as its corners' places: the pieces of its glass."""
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    key = lambda i: tuple(np.round(v[i], 4))
    glass = [corners for _, material, corners in faces if material == M + 'glass']
    for corners in glass:
        for i in corners[1:]:
            parent[find(key(i))] = find(key(corners[0]))
    found = {}
    for corners in glass:
        found.setdefault(find(key(corners[0])), set()).update(corners)
    return [v[sorted(p)] for p in found.values()]


class Screen:
    """The plane of the skin's face that the windscreen is in: fitted to the ends of the skin's open edges there,
    which are its openings' edges."""

    def __init__(self, v, skin):
        key = {}
        ids = np.array([key.setdefault(tuple(np.round(p, 4)), len(key)) for p in v])
        count = {}
        for corners in skin:
            a = ids[corners]
            for i in range(len(a)):
                e = (min(a[i], a[i - 1]), max(a[i], a[i - 1]))
                count[e] = count.get(e, 0) + 1
        where = np.zeros((len(key), 3))
        where[ids] = v
        ends = where[np.unique([e for e, n in count.items() if n == 1])]
        ends = ends[(ends[:, X] > 9.56) & (ends[:, X] < 9.70) & (ends[:, UP] > -0.36) & (ends[:, UP] < -0.02) &
                    (np.abs(ends[:, ACROSS]) < 0.70)]
        for _ in range(3):
            self.origin = ends.mean(0)
            normal = np.linalg.svd(ends - self.origin)[2][2]
            ends = ends[np.abs((ends - self.origin) @ normal) < 0.01]
        if len(ends) < 12:
            sys.exit('cabin.py: found no windscreen in the skin')
        self.forward = normal * np.sign(normal[X])

    def station(self, y, z):
        """How far forward the plane is at a height and a place across."""
        d = np.array((0.0, y, z)) - self.origin
        return self.origin[X] - (d[UP] * self.forward[UP] + d[ACROSS] * self.forward[ACROSS]) / self.forward[X]

    def meet(self, place, along):
        """Where a line through a place meets the plane."""
        return place + (self.origin - place) @ self.forward / (along @ self.forward) * along


def window(build, loop, normal, beyond, deep):
    """A pane in its opening: the glass, a little inside the opening's plane, and a frame along each of its edges,
    which stands `beyond[i]` outside the opening along the edge from corner i, reaches `deep[i]` inside the plane,
    and runs on past its ends as far as its neighbours are wide. The loop turns anticlockwise seen from outside."""
    loop = np.asarray(loop, float)
    n = len(loop)
    # one face a pane: the game draws glass from both sides, and a second face behind it doubled its veil
    pane = loop - GLAZING * normal
    build.face(M + 'glass', pane, lambda q: (0.5, 0.5), toward=pane.mean(0) + normal)
    for i in range(n):
        a, b = loop[i], loop[(i + 1) % n]
        along = (b - a) / np.linalg.norm(b - a)
        out = np.cross(along, normal)
        section = [PROUD * normal - OVER * out, PROUD * normal + beyond[i] * out,
                   -deep[i] * normal + beyond[i] * out, -deep[i] * normal - OVER * out]
        build.beam(M + 'fittings', a - beyond[i - 1] * along, b + beyond[(i + 1) % n] * along, section, spot(PAINT))


def windows(build, hull, screen, sources):
    """The nine panes, each in its opening, and a diagonal tube across each of the larger side ones. Returns the
    side windows' sill and head."""
    flat = lambda p: abs(np.linalg.svd(p - p.mean(0))[2][2][ACROSS]) > 0.9
    sides, fronts = [p for p in sources if flat(p)], [p for p in sources if not flat(p)]
    if len(sides) != 6 or len(fronts) != 3:
        sys.exit('cabin.py: expected six side panes and three in the windscreen, found %d and %d' % (len(sides), len(fronts)))
    sill, head = np.mean([p[:, UP].min() for p in sides]), np.mean([p[:, UP].max() for p in sides])
    on = lambda x, y, s: np.array((x, y, s * hull.side(x, y)))
    for s in (-1, 1):
        spans = sorted((p[:, X].min(), p[:, X].max()) for p in sides if np.sign(p[:, ACROSS].mean()) == s)
        for k, (x0, x1) in enumerate(spans):
            # the opening is the pane's reach along and up the skin, which runs straight between its sill and head
            a, b = x0 + 0.004, x1 - 0.004
            loop = np.array([on(a, sill, s), on(b, sill, s), on(b, head, s), on(a, head, s)])
            loop[[0, 3], X], loop[[1, 2], X] = x0, x1
            normal = np.cross(loop[2] - loop[0], loop[3] - loop[1])
            normal *= s * np.sign(normal[ACROSS]) / np.linalg.norm(normal)
            if np.cross(loop[1] - loop[0], loop[2] - loop[0]) @ normal < 0:
                loop = loop[::-1]
            # a post fills half the gap to the next pane; the last ones reach the rear bulkhead and the corner
            rear = (x0 - spans[k - 1][1]) / 2 + 0.003 if k else POST
            fore = (spans[k + 1][0] - x1) / 2 + 0.003 if k + 1 < len(spans) else CORNER
            beyond = []
            for i in range(4):
                edge = loop[(i + 1) % 4] - loop[i]
                beyond.append(RAIL if abs(edge[X]) > abs(edge[UP]) else rear if abs(loop[i][X] - x0) < 1e-6 else fore)
            window(build, loop, normal, beyond, [DEEP] * 4)
            if x1 - x0 > 0.5:
                # a tube across it, inside the frame, from the foot of one post to the head of the next: a zigzag
                rise = 1 if k % 2 else -1
                low = loop[np.argmin(rise * loop[:, X] + loop[:, UP])]
                high = loop[np.argmax(rise * loop[:, X] + loop[:, UP])]
                inside = -(DEEP + TUBE) * normal
                build.tube(M + 'fittings', low + inside, high + inside, TUBE, PAINT)
    # the windscreen: each pane's corners carried along its own normal to the skin's face, as its opening was cut
    for p in sorted(fronts, key=lambda p: p[:, ACROSS].mean()):
        middle = p.mean(0)
        normal = np.linalg.svd(p - middle)[2][2]
        loop = []
        for low, left in ((True, False), (True, True), (False, True), (False, False)):
            pick = ((p[:, UP] < middle[UP]) == low) & ((p[:, ACROSS] > middle[ACROSS]) == left)
            loop.append(screen.meet(p[pick].mean(0), normal))
        loop = np.array(loop)
        s = np.sign(middle[ACROSS]) if abs(middle[ACROSS]) > 0.1 else 0
        outer = lambda q: s and np.sign(q[ACROSS] - middle[ACROSS]) == s
        for i in range(4):
            if outer(loop[i]):
                # an outer pane ends a post short of the hull's side, and leans in with it: the source's stood
                # upright, past the hull's corner
                q = loop[i].copy()
                q[ACROSS] = s * (hull.side(9.5, q[UP]) - CORNER + PROUD)
                loop[i] = screen.meet(q, AHEAD)
        if np.cross(loop[1] - loop[0], loop[2] - loop[0]) @ screen.forward < 0:
            loop = loop[::-1]
        beyond, deep = [], []
        for i in range(4):
            a, b = loop[i], loop[(i + 1) % 4]
            upright = abs((b - a)[UP]) > abs((b - a)[ACROSS])
            corner = upright and outer((a + b) / 2)
            beyond.append(CORNER if corner else MULLION if upright else RAIL)
            deep.append(CORNER_DEEP if corner else DEEP)
        window(build, loop, screen.forward, beyond, deep)
    return sill, head


# ----------------------------------------------------------------------------------------------- the room


def lining(build, hull, screen, sill, head):
    """The walls, the floor, the roof and its fall to the windscreen, the rear bulkhead with its door, and the sill
    before the windscreen. Each sheet runs on a little past the next, inside the hull's skin. Returns the sill's
    height."""
    stations = np.linspace(REAR - LAP, FRONT + LAP, STATIONS)
    top = sill - 0.012
    heights = np.array([FLOOR - LAP, -1.10, -0.85, -0.60, -0.45, top])
    for s in (-1, 1):
        build.sheet(M + 'cabin', [[(x, y, s * (hull.side(x, y) - LINING)) for y in heights] for x in stations],
                    tiled(X, UP), CENTRE)
    wide = max(hull.side(x, FLOOR) for x in stations) - LINING + LAP
    build.sheet(M + 'boards', [[(x, FLOOR, z) for z in np.linspace(-wide, wide, 7)]
                               for x in np.r_[stations, FRONT + DOOR[2] + LAP]], tiled(X, ACROSS), CENTRE)

    # the roof: each station's bow, from the right-hand windows' head over the crown to the left-hand ones'
    def bow(x):
        half = hull.roof(x, head, LINING)
        return [(x, y, -z) for z, y in half] + [(x, y, z) for z, y in half[-2::-1]]
    roof = np.array([bow(x) for x in stations])
    girth = np.r_[0, np.cumsum(np.linalg.norm(np.diff(roof[0], axis=0), axis=1))]
    build.sheet(M + 'cloth', roof, [[(q[X] / TILE, g / TILE) for q, g in zip(row, girth)] for row in roof], CENTRE)
    # its fall to the windscreen: from the last bow to a line within the frames over the panes
    last = roof[-1]
    reach = np.abs(last[:, ACROSS]).max()
    fall = np.array([(screen.station(head + 0.01, 0.96 * z) - 0.035, head + 0.01, 0.96 * z) for z in last[:, ACROSS]])
    rows = np.array([last + t * (fall - last) for t in np.linspace(0, 1, 4)])
    drop = np.r_[0, np.cumsum(np.linalg.norm(np.diff(rows[:, BOWS], axis=0), axis=1))]
    build.sheet(M + 'cloth', rows, [[((q[X] + d) / TILE, g / TILE) for q, g in zip(row, girth)]
                                    for row, d in zip(rows, drop - (rows[:, BOWS, X] - rows[0, BOWS, X]))], CENTRE)
    # the rear bulkhead, 1 cm inside the skin all round, and its door
    rim = [(0.0, FLOOR - LAP), (0.45, FLOOR - LAP)] + [(hull.side(REAR, y) - 0.01, y) for y in heights] + \
          [tuple(q) for q in hull.roof(REAR, head, 0.01)]
    loop = [(REAR, y, -z) for z, y in rim] + [(REAR, y, z) for z, y in rim[-2:0:-1]]
    build.face(M + 'cabin', loop, tiled(ACROSS, UP), toward=CENTRE, fan=(REAR, MIDDLE, 0.0))
    door(build)
    # the sill: a board from over the front bulkhead to the windscreen, round the hull's corners
    back = FRONT - 0.02
    half = [(back, hull.side(FRONT, top) - 0.01), (9.52, hull.side(9.52, top) - 0.01), (9.60, hull.side(9.60, top) - LINING),
            (screen.station(top, 0.70) - 0.02, 0.70), (screen.station(top, 0.0) - 0.03, 0.0)]
    board = [(x, top, z) for x, z in half] + [(x, top, -z) for x, z in half[-2::-1]]
    build.face(M + 'panel', board, tiled(ACROSS, X, 0.5), toward=(9.5, 0.0, 0.0))
    build.face(M + 'panel', [(back, top, half[0][1]), (back, top, -half[0][1]), (back, top - 0.015, -half[0][1]),
                             (back, top - 0.015, half[0][1])], tiled(ACROSS, UP, 0.5), toward=CENTRE)
    return top


def door(build):
    """The rear bulkhead's door: a leaf of boards in a dark frame, and its handle."""
    x, half, foot, lintel = REAR + 0.012, 0.29, FLOOR + 0.02, 0.02
    build.slab(M + 'boards', np.array((REAR, foot, -half)), 2 * half * LEFT, (lintel - foot) * ABOVE, (x - REAR) * AHEAD,
               lambda loop: tiled(UP, ACROSS))
    for a, b in (((foot, -half), (lintel, -half)), ((foot, half), (lintel, half)), ((lintel, -half - 0.03), (lintel, half + 0.03))):
        p, q = np.array((REAR, a[0], a[1])), np.array((REAR, b[0], b[1]))
        wide = 0.03 * (ABOVE if a[0] == b[0] else LEFT)
        build.box(M + 'panel', [p - wide, p + wide, p + wide + 0.02 * AHEAD, p - wide + 0.02 * AHEAD],
                  [q - wide, q + wide, q + wide + 0.02 * AHEAD, q - wide + 0.02 * AHEAD], wrapped(0.5))
    knob = np.array((x, -0.72, half - 0.07))
    build.tube('aircraft/common/brass', knob, knob + 0.045 * AHEAD, 0.009, 0.1, 6)
    build.tube('aircraft/common/brass', knob + 0.045 * AHEAD, knob + 0.045 * AHEAD - 0.10 * LEFT, 0.009, 0.1, 6)


def bulkhead(build, hull, top):
    """The front bulkhead, dark, with its arched doorway to the nose: a passage that ends in the dark."""
    half, spring, depth = DOOR
    wide = hull.side(FRONT, -0.8) - LINING + LAP
    foot = FLOOR - LAP
    paint = tiled(ACROSS, UP, 0.5)
    arch = [(half * np.cos(t), spring + half * np.sin(t)) for t in np.linspace(0, np.pi, 13)]
    for s in (-1, 1):
        build.sheet(M + 'panel', [[(FRONT, y, s * z) for y in np.linspace(foot, top, 5)] for z in (half, (half + wide) / 2, wide)],
                    paint, CENTRE)
    build.sheet(M + 'panel', [[(FRONT, y, z) for z, y in arch], [(FRONT, top, z) for z, y in arch]], paint, CENTRE)
    rim = [(half, foot)] + arch + [(-half, foot)]
    within = np.array((FRONT + depth / 2, spring, 0.0))
    build.sheet(M + 'cabin', [[(x, y, z) for z, y in rim] for x in (FRONT, FRONT + depth / 2, FRONT + depth)],
                tiled(X, UP), within)
    build.face(M + 'panel', [(FRONT + depth, y, z) for z, y in rim], tiled(ACROSS, UP, 0.5), toward=within,
               fan=(FRONT + depth, spring, 0.0))


# ----------------------------------------------------------------------------------------------- the fittings


def pad(build, origin, across, up, out, outline, crown):
    """A leather pad: an outline in (across, up) from its origin, `out` deep at its edge, its face domed `crown`."""
    rim = np.array([origin + a * across + b * up for a, b in outline])
    middle = rim.mean(0)
    unit = out / np.linalg.norm(out)
    paint = lambda q: ((q - origin) @ across / acleather.TILE, ((q - origin) @ up + (q - origin) @ unit) / acleather.TILE)
    rings = [rim, rim + 0.75 * out]
    rings += [middle + t * (rim - middle) + out + crown * (1 - t * t) * unit for t in (0.85, 0.55, 0.04)]
    build.sheet(M + 'leather', [np.vstack((r, r[:1])) for r in rings], paint, middle + 5 * out)
    build.face(M + 'leather', rings[-1], paint, toward=middle + 5 * out)
    build.face(M + 'leather', rim, paint, away=middle + out)


def rounded(wide, high, radius, steps=3):
    """A rectangle's outline, its corners rounded, from its lower left corner."""
    out = []
    for cx, cy, start in ((wide - radius, radius, -90), (wide - radius, high - radius, 0), (radius, high - radius, 90),
                          (radius, radius, 180)):
        for t in np.radians(np.linspace(start, start + 90, steps + 1)):
            out.append((cx + radius * np.cos(t), cy + radius * np.sin(t)))
    return out


def seats(build):
    """The pilots' seats: a cushion and a rounded back each, in leather, on four steel legs."""
    for z in PILOTS:
        pad(build, np.array((8.20, SEAT - 0.07, z - 0.21)), LEFT, AHEAD, 0.07 * ABOVE, rounded(0.42, 0.42, 0.06), 0.025)
        pad(build, np.array((8.215, SEAT - 0.03, z - 0.21)), LEFT, np.array((-0.17, 0.985, 0.0)),
            0.06 * np.array((0.985, 0.17, 0.0)), rounded(0.42, 0.50, 0.19, 5), 0.02)
        for x in (8.24, 8.58):
            for side in (-0.17, 0.17):
                build.tube('aircraft/common/steel', (x, FLOOR, z + side), (x, SEAT - 0.07, z + side), TUBE, 0.25, 6)


class Gotha:
    """Our Gotha G.V's airframe, to borrow from: each material's corners and triangles."""

    def __init__(self):
        lines = open(GOTHA).read().split('\n')
        self.v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        self.vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
        self.vn = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('vn ')])
        self.faces, material = {}, None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            elif line.startswith('f '):
                c = [tuple(int(a) - 1 for a in corner.split('/')) for corner in line.split()[1:]]
                self.faces.setdefault(material, []).extend((c[0], c[k], c[k + 1]) for k in range(1, len(c) - 1))

    def part(self, name, within=None):
        """A material's faces, or those of them that lie wholly within a box: places, texture coordinates, normals
        and triangles."""
        index, triangles = {}, []
        for face in self.faces[G + name]:
            p = self.v[[c[0] for c in face]]
            if within is None or (np.all(p >= within[0]) and np.all(p <= within[1])):
                triangles.append([index.setdefault(c, len(index)) for c in face])
        corners = np.array(list(index))
        return self.v[corners[:, 0]], self.vt[corners[:, 1]], self.vn[corners[:, 2]], triangles

    def place(self, build, name, at, size=1.0, turn=np.eye(3), within=None, pivot=None):
        """Stands a part in the room: grown `size` about its pivot (its box's middle, unless given), turned, and its
        pivot put `at`."""
        p, t, n, triangles = self.part(name, within)
        if pivot is None:
            pivot = (p.min(0) + p.max(0)) / 2
        build.add(G + name, ((p - pivot) * size) @ turn.T + at, t, n @ turn.T, triangles)


def controls(build, gotha):
    """A control wheel on a column before each pilot (the Gotha's, grown, its spokes upright as the photograph's),
    and the engines' four levers on a pedestal between the seats."""
    x, y, radius = WHEEL
    rim = ((4.10, 0.18, 0.07), (4.18, 0.45, 0.35))             # the Gotha's wheel and its hub, of its yoke
    p = gotha.part('yoke', rim)[0]
    size = 2 * radius / (p[:, UP].max() - p[:, UP].min())
    hub = np.array((p[:, X].min(), (p[:, UP].min() + p[:, UP].max()) / 2, (p[:, ACROSS].min() + p[:, ACROSS].max()) / 2))
    quarter = np.array(((1, 0, 0), (0, np.sqrt(0.5), -np.sqrt(0.5)), (0, np.sqrt(0.5), np.sqrt(0.5))))
    deep = (p[:, X].max() - p[:, X].min()) * size
    for z in PILOTS:
        gotha.place(build, 'yoke', np.array((x, y, z)), size, quarter, rim, hub)
        build.beam('aircraft/common/steel', np.array((x + deep - 0.01, y, z)), np.array((x + deep + 0.10, FLOOR, z)),
                   [np.array(q) for q in ((-0.02, 0, -0.03), (-0.02, 0, 0.03), (0.03, 0, 0.03), (0.03, 0, -0.03))], wrapped(0.25))
    top = SEAT + 0.10
    build.slab(M + 'panel', np.array((8.46, FLOOR, -0.085)), 0.34 * AHEAD, 0.17 * LEFT, (top - FLOOR) * ABOVE, wrapped(0.5))
    for k, z in enumerate((-0.054, -0.018, 0.018, 0.054)):
        foot = np.array((8.60, top, z))
        knob = foot + np.array((0.05 + 0.02 * (k % 2), 0.17, 0.0))
        build.tube('aircraft/common/steel', foot, knob, 0.005, 0.25, 5)
        build.tube('aircraft/common/brass', knob - 0.012 * ABOVE, knob + 0.018 * ABOVE, 0.014, 0.1, 6)


def instruments(build, gotha, top):
    """The compass on the sill, and each pilot's instruments in a row under it: the tachometer before him, the
    airspeed indicator inboard of it and the altimeter outboard (the Gotha's `airtemp`, which reads Höhe km)."""
    high, wide = np.ptp(gotha.part('compass')[0], axis=0)[[UP, ACROSS]]
    gotha.place(build, 'compass', np.array((FRONT + 0.09, top + COMPASS / wide * high / 2, 0.0)), COMPASS / wide)
    for z in PILOTS:
        for name, inboard, size in (('rpm', 0.0, 1.0), ('asi', 0.15, 1.6), ('airtemp', -0.155, 1.4)):
            p = gotha.part(name)[0]
            face = np.array((p[:, X].min(), (p[:, UP].min() + p[:, UP].max()) / 2, (p[:, ACROSS].min() + p[:, ACROSS].max()) / 2))
            back = FRONT - 0.004 - (p[:, X].max() - p[:, X].min()) * size
            gotha.place(build, name, np.array((back, DIALS, z - np.sign(z) * inboard)), size, pivot=face)


# ----------------------------------------------------------------------------------------------- the textures


def near(a, every):
    """Metres from the nearest of a set of lines, one `every` so far."""
    return np.abs((a / every + 0.5) % 1 - 0.5) * every


def skins():
    """The room's own materials: the plywood walls, the floor's boards, the roof's cloth, the dark panel and the
    seats' leather; and the glass's picture, as the conversion writes it. The dials' pictures go."""
    u, v = np.meshgrid((np.arange(SIZE) + 0.5) / SIZE * TILE, (np.arange(SIZE) + 0.5) / SIZE * TILE)
    shape = (SIZE, SIZE)
    # plywood: sheets between ash frames every half metre along and up, their grain faint
    grain, cloud = noise(shape, (2.5, 70), 3101), noise(shape, 50, 3102)
    sheet = (np.floor(u / 0.5) * 3 + np.floor(v / 0.5)) % 4
    colour = np.array(PLY) * (1 + 0.035 * (sheet - 1.5) + 0.03 * grain + 0.03 * cloud)[..., None]
    height = 0.06 * grain
    frame = (near(u, 0.5) < 0.016) | (near(v, 0.5) < 0.016)
    colour[frame] = (np.array(FRAME) * (1 + 0.04 * grain)[..., None])[frame]
    height[frame] += 1.5
    colour[~frame & ((near(u, 0.5) < 0.021) | (near(v, 0.5) < 0.021))] *= 0.8
    colour[~frame & (np.abs(near(u, 0.5) - 0.028) < 0.0025) & (near(v, 0.05) < 0.0025)] = (44.0, 40.0, 36.0)
    # the shine is a reflectance
    write_material(FOLDER, M, 'cabin', colour, height, np.dstack((34 * (1 + 0.1 * cloud) * 0.990,) * 3), 105 + 8 * cloud, (1.0, 1.4))
    # boards along the cabin, seven to the metre, each its own shade, with dark joints
    plank = np.floor(v / (TILE / 7))
    grain = noise(shape, (1.5, 90), 3111)
    colour = np.array(BOARD) * (1 + 0.07 * np.sin(plank * 7.3) + 0.06 * grain + 0.04 * noise(shape, 40, 3112))[..., None]
    joint = (near(v, TILE / 7) < 0.003) | (near(u + plank * 0.37, 1.0) < 0.002)
    colour[joint] *= 0.45
    height = 0.10 * grain
    height[joint] -= 1.5
    # the shine is a reflectance (carries the finish's old gain of 0.8)
    write_material(FOLDER, M, 'boards', colour, height, np.dstack((18 * (1 + 0.1 * grain) * 1.097,) * 3), 60, (1.6, 0.8))
    # cloth: doped linen, its weave fine, on a bow every half metre and a stringer every third of one
    weave = noise(shape, 0.7, 3121)
    colour = np.array(CLOTH) * (1 + 0.02 * weave + 0.04 * noise(shape, 60, 3122))[..., None]
    height = 0.05 * weave
    bow = near(u, 0.5) < 0.012
    stringer = (near(v, 1 / 3) < 0.007) & ~bow
    for band, lift in ((bow, 1.6), (stringer, 0.9)):
        colour[band] = (np.array(BOW) * (1 + 0.04 * grain)[..., None])[band]
        height[band] += lift
    colour[~(bow | stringer) & ((near(u, 0.5) < 0.02) | (near(v, 1 / 3) < 0.012))] *= 0.86
    # the shine is a reflectance (carries the finish's old gain of 0.6)
    write_material(FOLDER, M, 'cloth', colour, height, np.dstack((14 * (1 + 0.05 * weave) * 0.881,) * 3), 40, (2.0, 0.6))
    # the dark panel: stained wood, its grain upright, half a metre a tile
    small = (SIZE // 2, SIZE // 2)
    grain = noise(small, (60, 2.0), 3131)
    colour = np.array(DARK) * (1 + 0.16 * grain + 0.05 * noise(small, 40, 3132))[..., None]
    # the shine is a reflectance (carries the finish's old gain of 1.2)
    write_material(FOLDER, M, 'panel', colour, 0.08 * grain, np.dstack((30 * (1 + 0.1 * grain) * 1.117,) * 3), 110, (1.0, 1.5))
    # leather, as the cockpits' rims wear
    rgb, sx, sy, shine = acleather.leather(HIDE)
    normal = np.dstack((-sx, sy, np.ones_like(sx)))
    normal /= np.linalg.norm(normal, axis=2)[..., None]
    save = lambda a, name: Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(os.path.join(FOLDER, name), quality=92)
    save(rgb * 255, 'leather.jpg')
    save((normal * 0.5 + 0.5) * 255, 'leather_norm.jpg')
    save(np.dstack((shine * 110,) * 3 + (np.full(shine.shape, 120.0),)), 'leather_spec.png')
    open(os.path.join(FOLDER, 'leather.mat'), 'w').write(
        '{\n\tdiffusemap %sleather\n\troughness 1\n\tspecularity 1.5\n}\n' % M)
    Image.new('RGBA', (16, 16), spec.GLASS).save(os.path.join(FOLDER, 'glass.png'))
    for name in STALE:
        if os.path.exists(os.path.join(FOLDER, name)):
            os.remove(os.path.join(FOLDER, name))


def config():
    """model.cfg's `internal` block, which the conversion, writing the eye alone, leaves out."""
    path = os.path.join(FOLDER, 'model.cfg')
    text = open(path).read()
    if '"type" "internal"' not in text:
        open(path, 'w').write(text + '{\n"type" "internal"\n' + ''.join('"face" "%s"\n' % f for f in INTERNAL) + '}\n')


# ----------------------------------------------------------------------------------------------- the file


def pieces(v, faces):
    """The faces' connected pieces, by their corners' places: each one's faces."""
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    key = lambda i: tuple(np.round(v[i], 4))
    for _, _, corners in faces:
        for i in corners[1:]:
            parent[find(key(i))] = find(key(corners[0]))
    out = {}
    for face in faces:
        out.setdefault(find(key(face[2][0])), []).append(face)
    return list(out.values())


def stale(v, faces):
    """The lines of the faces that go: the old cabin's."""
    gone = {line for line, material, _ in faces if material in GONE}
    # a fresh conversion's lining: the fittings' faces that lie INSET inside a face of the skin
    skin = [v[c].mean(0) for _, material, c in faces if material == M + 'fuselage']
    fittings = [(line, c) for line, material, c in faces if material == M + 'fittings']
    d, _ = cKDTree(np.array(skin)).query(np.array([v[c].mean(0) for _, c in fittings]))
    gone.update(line for (line, c), dk in zip(fittings, d) if abs(dk - INSET) < 0.0012 and v[c][:, X].mean() > FROM_X)
    for material, (lo, hi) in WITHIN.items():
        for piece in pieces(v, [f for f in faces if f[1] == material and f[0] not in gone]):
            p = v[sorted({i for _, _, corners in piece for i in corners})]
            if np.all(p >= np.array(lo)) and np.all(p <= np.array(hi)):
                gone.update(line for line, _, _ in piece)
    return gone


def read(lines):
    """An OBJ's corners' places, and its faces: each one's line, its material and its corners."""
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    material, faces = None, []
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f '):
            faces.append((k, material, [int(c.split('/')[0]) - 1 for c in line.split()[1:]]))
    return v, faces


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FOLDER, AIRCRAFT + '.obj')
    skins()
    config()
    lines = open(path).read().split('\n')
    if MARK in lines:
        print('the cabin is built')
        return
    while lines and not lines[-1]:
        lines.pop()
    v, faces = read(lines)
    sources = panes(v, faces)
    if OPENED not in lines:
        lines = opened(lines, sources)
        v, faces = read(lines)
    gone = stale(v, faces)
    skin = [c for line, material, c in faces if material == M + 'fuselage' and line not in gone]
    hull = Hull(np.array([v[[c[0], c[k], c[k + 1]]] for c in skin for k in range(1, len(c) - 1)]))
    screen = Screen(v, skin)
    build = Build()
    sill, head = windows(build, hull, screen, sources)
    top = lining(build, hull, screen, sill, head)
    bulkhead(build, hull, top)
    seats(build)
    gotha = Gotha()
    controls(build, gotha)
    instruments(build, gotha, top)
    # the file again, less the old cabin's faces and any material that they leave with none
    kept, material = [], None
    for k, line in enumerate(lines):
        if k in gone:
            continue
        if line.startswith('usemtl '):
            if material is not None:
                kept.pop(material)
            material = len(kept)
        elif line.startswith('f '):
            material = None
        kept.append(line)
    if material is not None:
        kept.pop(material)
    counts = [sum(l.startswith(kind) for l in lines) for kind in ('v ', 'vt ', 'vn ')]
    out = kept + [MARK]
    out += ['v %.5f %.5f %.5f' % tuple(p) for p in build.v]
    out += ['vt %.5f %.5f' % tuple(t) for t in build.vt]
    out += ['vn %.4f %.4f %.4f' % tuple(n) for n in build.vn]
    for material, triangles in build.faces.items():
        out.append('usemtl ' + material)
        out += ['f ' + ' '.join('%d/%d/%d' % (i + counts[0] + 1, i + counts[1] + 1, i + counts[2] + 1) for i in t)
                for t in triangles]
    open(path, 'w').write('\n'.join(out) + '\n')
    print('%d faces of the old cabin gone, and a room of %d built' % (len(gone), build.count()))


if __name__ == '__main__':
    main()
