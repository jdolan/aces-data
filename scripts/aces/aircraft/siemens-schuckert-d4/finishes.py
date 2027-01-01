#!/usr/bin/env python3
"""
Gives the Siemens-Schuckert D.IV materials and skins of its own, in the shipped OBJs.

X-Plane's model names no parts and wears palettes: a face samples a swatch of colour (blue, white, a strip of huge
hexagons, grey, black), so nothing could be drawn where it lies, and cowl, spinner, struts and wheel covers wore the
fuselage's and the wings' pictures. Here a piece is a run of faces that share corners (the O/400's `components`), and
what it is made of is read from the swatch that it sampled, its size and where it lies (the Pfalz D.III's method):

- cowl, spinner and louvres: `cowl`, the aircraft's own dull sheet metal, seamed and riveted;
- struts, undercarriage and seat: `paint`, a grey-green paint; fittings and wires: `iron`; tyres: `tyre`, plain black rubber;
  the tail skid: the shared spruce;
- the wings keep the layout that acunwrap.py gave them, and the tailplane, elevators, fin and rudder are laid beside
  them: `wings`, at 4096 by 2048, 400 texels to the metre, painted from where each texel lies on the model: printed
  lozenge in irregular polygons, rib tapes, straight-armed crosses; the undersides in the same lozenge, printed paler (Jay's choice);
- the plywood fuselage is unrolled about its length, and the ventral fin, the fairings and the wheel covers laid beside
  it: `hull`, at 2048 by 1024.

    finishes.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and nothing moves.
"""
import glob, importlib.util, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
from acmaps import noise, write_material
import acrelief
import acsaved
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools', 'aircraftfu', 'convert'))
import acjson


def borrowed(name, *path):
    """A script of another aircraft's, loaded by path, so that nothing of it is copied here."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, 'aircraft', *path))
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.join(SCRIPTS, 'aircraft', path[0]))
    spec.loader.exec_module(module)
    return module


o400 = borrowed('o400_finishes', 'handley-page-o400', 'finishes.py')
Obj, ridge = o400.Obj, o400.wartime.ridge
NAME = 'siemens-schuckert-d4'
FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', NAME))
M = 'aircraft/%s/' % NAME
FUSELAGE, WINGS, HULL, PROPELLER = M + 'fuselage', M + 'wings', M + 'hull', M + 'propeller'
COWL, PAINT, IRON = M + 'cowl', M + 'paint', M + 'iron'
SPRUCE, RUBBER = 'aircraft/common/spruce', M + 'tyre'      # the shared rubber's mottle reads as stone on a tyre this near
o400.TILE.update({COWL: (1.0, 1.0), PAINT: (0.5, 0.5), IRON: (0.15, 0.15), RUBBER: (0.2, 0.2)})

# The swatches of the fuselage's old sheet, in its texture coordinates: left, right, bottom, top.
SWATCHES = {
    'blue': (0.03, 0.62, 0.66, 0.95), 'cowl': (0.63, 0.99, 0.735, 0.99), 'lozenge': (0.02, 0.73, 0.455, 0.665),
    'cross': (0.0, 0.355, 0.20, 0.445), 'white': (0.355, 0.755, 0.20, 0.445), 'yellow': (0.76, 0.835, 0.445, 0.71),
    'grey': (0.836, 0.915, 0.43, 0.71), 'blue2': (0.76, 0.975, 0.275, 0.43), 'black': (0.76, 0.975, 0.07, 0.275),
    'wood': (0.43, 0.755, 0.0, 0.20),
}

# --- the sheets ---------------------------------------------------------------------------------------------------
WW, WH, SCALE = 4096, 2048, 400.0               # the wings' sheet; acunwrap.py's planforms are at 400 texels to the metre on it
COLUMN = 3424                                   # the wings' charts end left of this; the tail's stand right of it
TS = 380.0                                      # the tail's texels to the metre
TAIL_X, TAIL_Z = -2.86, 1.07                    # the tail charts' corner: the station at their left, the half span
TAIL_TOP = {'top': 8, 'under': 832}             # each chart's top row
RUDDER_TOP, RUDDER_Y = 1650, 1.29               # the fin and rudder, from abeam: its top row, and the height there
TAIL_Y = 0.107                                  # the middle of the tailplane's thickness
FIN = (-2.19, 0.855)                            # the plywood fin: aft of it and above it is the rudder
ELEVATOR = (-2.28, 0.66)                        # the fabric elevators: aft of the hinge, and the horns outboard

HW, HH, HSCALE = 2048, 1024, 340.0              # the hull's sheet
G = 8
HULL_X0, HULL_TOP, HULL_START = G, G, -2.42
PLAIN = (400, 700, 1.0, 0.9)                    # a patch of plain plywood for flat parts: left, top, metres across and down
COVERS = (G, 700, 0.9)                          # the wheel covers' chart: its left, its top, its metres across
WHEEL = np.array((1.94, -1.225, 0.0))           # the wheels' axle

# --- the paint, by the photographs in aces-sources/photos/siemens-schuckert-d4 (sources.md) -------------------------
# omaka-01.jpg and d4-8922254438.jpg (the D.IV replica at Omaka): the plywood stained a dark red-brown under gloss
# varnish; cowl and spinner in black enamel; lozenge with pale blue tapes at every rib, the ribs hardly standing; the
# wheel covers in lozenge; the rudder white, the fin plywood; struts in dark blue-grey paint; a honey-brown propeller.
# swanson-n1094g.jpg and gatow-d3-302.jpg (two D.III replicas): the same red-brown fuselage, in paint.
LOZ_TOP = [(30, 39, 52), (33, 49, 46), (45, 38, 49), (62, 53, 37), (33, 42, 33)]     # deep blue, blue-green, violet, ochre, green: greyed, as the photographs'
CELL, BOLT, LONG = 0.105, 1.35, 1.6                        # the printed polygons' size and the bolt's width, in metres
TAPE = np.array((66, 90, 100), np.float32)    # the rib tapes: pale blue
# The undersides wear lozenge too, as the replica at Omaka does: Jay's choice (2026-12-24), in place of the off-white
# that he chose before. The underside's cloth was printed paler: the same five colours, lighter.
LOZ_UNDER = [(46, 58, 76), (50, 72, 68), (66, 56, 72), (90, 78, 56), (50, 62, 48)]
BLACK, WHITE = np.array((26, 24, 24), np.float32), np.array((180, 178, 169), np.float32)    # the sun lifts a mid grey to white
PLY = np.array((54, 32, 23), np.float32)        # plywood stained dark red-brown, varnished
# The instrument board: the front wall of the cockpit, which stood bare on the cockpit's sheet. Its picture spans, in
# metres, from the pilot's left edge (z) and its foot (y), this wide and this tall; the wall stands at this depth (x).
BOARD = (0.225, 0.486, 0.45, 0.225)
BOARD_X = (1.095, 1.112)
LETTERS = os.path.join(FOLDER, '..', '..', '..', 'ui', 'fonts', 'LibreFranklin-SemiBold.ttf')    # aces-data's own
# name, unit, the pilot's left (z) and up (y) in metres, radius, the scale's low and high ends, a major mark each so
# much, a minor mark each so much, numbers or not, the hand's reading, the sweep in degrees. The guns hide the board
# but for its middle, a hand either side of the centre: the tachometer is there, and the two small gauges below it;
# the altimeter and the fuel pressure are outboard, behind the guns' breeches, seen when the pilot leans.
DIALS = (('UMDR.', 'x 100', 0.0, 0.587, 0.040, 0, 20, 4, 1, True, 16, 270),
         ('HÖHE', 'km', 0.132, 0.598, 0.036, 0, 8, 1, 0.2, True, 2.4, 360),
         ('BENZIN', '', -0.132, 0.604, 0.028, 0, 5, 1, 0.5, False, 2.5, 270),
         ('ÖL', '', 0.056, 0.524, 0.018, 0, 4, 1, 1, False, 2.2, 270),
         ('UHR', '', -0.056, 0.524, 0.018, 0, 12, 1, 1, False, 10.2, 360))
COWL_GREY = np.array((17, 17, 18), np.float32)  # black enamel, which the sun still lifts
STRUT_PAINT = np.array((54, 60, 66), np.float32)
PLY_THICK = 0.022                               # a ply of the propeller, in metres
RIBS = 0.16                                     # the ribs' spacing: the model's bays, and the photographs' tapes
WING_CROSSES = [(True, True, 3.05, 1.42, 0.86), (False, False, 3.05, 1.14, 0.80)]    # upper?, top?, out, along, size
RUDDER_CROSS = (-2.50, 0.92, 0.50)               # its bar clear of the panels' joins at 0.85 and 0.99              # along, up, size
HULL_CROSS = (-0.55, 0.16, 0.50)                # along, up, size


def swatch(uv):
    for name, (l, r, b, t) in SWATCHES.items():
        if l <= uv[0] <= r and b <= uv[1] <= t:
            return name
    return None


def kind(name, material, obj, group, lo, hi, uv):
    """What a piece is: a material's name, a chart ('hull', 'plain', 'cover', 'tail', 'rudder'), or None to stay."""
    size, (x, y, z), n = hi - lo, (lo + hi) / 2, len(group)
    if material == WINGS:
        if name.startswith(('tail', 'rudder', 'elevator')):
            return None
        if size[1] < 0.12 and n > 24:
            return None                                         # a bay of a wing, or of an aileron
        if size[1] < 0.12:
            return IRON                                         # an aileron's horn or hinge
        return IRON if n <= 144 and size[2] > 1.5 else PAINT    # a flying wire, or a strut
    if name == 'propeller-hub.obj':
        return COWL if n > 1000 else IRON
    if name == 'wheels.obj':
        return RUBBER if n > 2000 else 'cover' if n > 200 else IRON
    if name == 'rudder.obj':
        return 'rudder'
    if name == 'elevator.obj':
        return 'tail'
    s = swatch(uv)
    if name == 'tail.obj':
        if n == 360:
            return 'hull'
        if abs(z) < 0.03 and size[2] < 0.05 and y > 0.2:
            return 'rudder'                                     # the fin
        if s == 'yellow':
            return SPRUCE                                       # the skid
        if size[1] < 0.15 and y > 0:
            return 'tail'                                       # the tailplane
        return 'plain' if n > 100 else IRON                     # the ventral fin; a fitting
    if name.startswith('wing'):
        return IRON if n > 1000 else PAINT                      # a brake drum; the undercarriage
    # the fuselage's file
    if size[0] > 3.0:
        return 'shell'
    if n == 504:
        return 'hull'                                           # the headrest's fairing
    if s == 'wood':
        return None                                             # the cockpit's own
    if x > 1.7 and (s == 'cowl' or (hi[1] < -0.15 and abs(z) < 0.5)):
        return COWL if n > 16 else IRON                         # the cowl's ring and plate, the louvres under the nose
    if y < -0.2 or s == 'grey':
        return PAINT if n > 20 or size.max() > 0.3 else IRON    # the undercarriage; the seat
    if s == 'yellow':
        return SPRUCE
    if s in ('blue', 'white', 'lozenge') and n >= 100:
        return 'plain'                                          # a blister, a fairing
    return IRON


# --- laying out ----------------------------------------------------------------------------------------------------
class Section:
    """The fuselage's sections by station, from its shell's corners (the Pfalz D.III's)."""

    def __init__(self, points):
        pts = np.array(points)
        edges = np.arange(-3.0, 3.6, 0.1)
        xs, rows = [], []
        for a, b in zip(edges, edges[1:]):
            q = pts[(pts[:, 0] >= a) & (pts[:, 0] < b)]
            if len(q) < 8:
                continue
            xs.append((a + b) / 2)
            rows.append((q[:, 1].max(), q[:, 1].min(), np.abs(q[:, 2]).max()))
        self.x, self.rows = np.array(xs), ndimage.gaussian_filter1d(np.array(rows), 1.5, axis=0, mode='nearest')

    def at(self, x):
        top, bottom, half = (np.interp(x, self.x, self.rows[:, i]) for i in range(3))
        return (top + bottom) / 2, max((top - bottom) / 2, 0.05), max(half, 0.05)

    def arc(self, x, y, z):
        yc, b, a = self.at(x)
        return self.length(a, b, np.arctan2(abs(z) / a, (y - yc) / b))

    @staticmethod
    def length(a, b, theta):
        t = theta * np.linspace(0, 1, 65)
        f = np.sqrt((a * np.cos(t)) ** 2 + (b * np.sin(t)) ** 2)
        return float(np.sum((f[1:] + f[:-1]) * 0.5 * np.diff(t)))

    def quarter(self, x):
        yc, b, a = self.at(x)
        return self.length(a, b, np.pi / 2)


def put(obj, group, face, xy, size):
    obj.groups.setdefault(group, []).append(
        [(v, obj.texture((round(x / size[0], 6), round(1 - y / size[1], 6))), n) for (v, t, n), (x, y) in zip(face, xy)])


def lay_boxed(obj, faces, material):
    """Maps faces across the two axes that they face the most, at the scale of the material's picture."""
    tile = o400.TILE[material]
    out = obj.groups.setdefault(material, [])
    for face in faces:
        i, j = [k for k in range(3) if k != int(np.argmax(np.abs(obj.facing(face))))]
        out.append([(v, obj.texture((round(obj.p[v - 1][i] / tile[0], 5), round(obj.p[v - 1][j] / tile[1], 5))), n)
                    for v, _, n in face])


def lay_chart(obj, chart, faces, section, lo, hi):
    for face in faces:
        q = np.array([obj.p[c[0] - 1] for c in face])
        if chart == 'hull':
            put(obj, HULL, face, [(HULL_X0 + (v[0] - HULL_START) * HSCALE, HULL_TOP + section.arc(*v) * HSCALE) for v in q],
                (HW, HH))
        elif chart == 'plain':
            i, j = sorted(np.argsort(hi - lo)[-2:])
            put(obj, HULL, face, [(PLAIN[0] + (v[i] - lo[i]) * HSCALE, PLAIN[1] + (v[j] - lo[j]) * HSCALE) for v in q], (HW, HH))
        elif chart == 'cover':
            side = 1 if q[:, 2].mean() > 0 else -1
            x0, top, across = COVERS
            put(obj, HULL, face, [(x0 + 0.5 * across * HSCALE + (v[0] - WHEEL[0]) * HSCALE * side,
                                   top + 0.5 * across * HSCALE - (v[1] - WHEEL[1]) * HSCALE) for v in q], (HW, HH))
        elif chart == 'rudder':
            put(obj, WINGS, face, [(COLUMN + G + (v[0] - TAIL_X) * TS, RUDDER_TOP + (RUDDER_Y - v[1]) * TS) for v in q], (WW, WH))
        else:
            top = TAIL_TOP['top' if obj.facing(face)[1] >= 0 else 'under']
            put(obj, WINGS, face, [(COLUMN + G + (v[0] - TAIL_X) * TS, top + (v[2] + TAIL_Z) * TS) for v in q], (WW, WH))


def lay_out(objs):
    """Moves each piece to its material or its chart. Returns what moved."""
    pieces, shell = [], []
    for name, obj in objs.items():
        for material in (FUSELAGE, WINGS, PROPELLER):
            if name == 'propeller.obj' or not obj.groups.get(material):
                continue
            kept = []
            for group in o400.components(obj, obj.groups[material]):
                p = np.array([obj.p[c[0] - 1] for face in group for c in face])
                uv = np.mean([obj.t[c[1] - 1] for face in group for c in face], axis=0)
                what = kind(name, material, obj, group, p.min(0), p.max(0), uv)
                if what == 'shell':                             # the fuselage: its nose's panels are the cowl's metal
                    metal = [f for f in group if swatch(np.mean([obj.t[c[1] - 1] for c in f], axis=0)) == 'cowl']
                    taken = set(map(id, metal))
                    pieces.append((obj, COWL, metal, p.min(0), p.max(0)))
                    group, what = [f for f in group if id(f) not in taken], 'hull'
                if what in ('hull',):
                    shell.extend(obj.p[c[0] - 1] for face in group for c in face)
                if what:
                    pieces.append((obj, what, group, p.min(0), p.max(0)))
                else:
                    kept.extend(group)
            obj.groups[material] = kept
    if not pieces:
        return {}
    section = Section(shell) if shell else None
    totals = {}
    for obj, what, faces, lo, hi in pieces:
        if what in ('hull', 'plain', 'cover', 'tail', 'rudder'):
            lay_chart(obj, what, faces, section, lo, hi)
        elif what == COWL:
            lay_boxed(obj, faces, what)
        else:
            o400.lay_rods(obj, faces, what)
        totals[what] = totals.get(what, 0) + len(faces)
    for obj in objs.values():
        obj.groups = {k: v for k, v in obj.groups.items() if v}
        obj.write()
    return totals


def one_sheet(obj, axis, middle, pick=lambda m: True):
    """A rudder or a tailplane here is panels, with strips and rib plates over their joins that stand a millimetre
    proud, and each caught the light by itself: pale bands, dark lines and a bright rim on what is one sheet of
    fabric. Every face takes the normal of the side that it lies on: along `axis`, to the side of `middle` that its
    own normals point to, or, for a face that looks along the sheet, the side that it lies on. Returns how many
    changed."""
    faces = obj.groups.get(WINGS, [])
    middles = [np.mean([obj.p[c[0] - 1] for c in face], axis=0) for face in faces]
    own = [sum(obj.n[c[2] - 1][axis] for c in face) / len(face) for face in faces]
    # which way the file's normals point on the side past the middle
    out = np.sign(sum(o * np.sign(m[axis] - middle) for o, m in zip(own, middles) if abs(o) > 0.5)) or 1.0
    changed, made = 0, {}
    for i, (face, m, o) in enumerate(zip(faces, middles, own)):
        if not pick(m):
            continue
        side = float(np.sign(o)) if abs(o) > 0.5 else float(out * (1.0 if m[axis] >= middle else -1.0))
        if side not in made:
            want = np.zeros(3)
            want[axis] = side
            # the file's own, if it has one: a second run changes nothing
            made[side] = next((k + 1 for k, n in enumerate(obj.n) if np.allclose(n, want, atol=1e-4)), None) \
                or obj.normal(tuple(want))
        if any(c[2] != made[side] for c in face):
            faces[i] = [(v, t, made[side]) for v, t, _ in face]
            changed += 1
    return changed


def centre(obj, pivot, axis):
    """Moves each round mesh of a file onto the axis that it turns about (acaxes.py's measure): the spinner was 4.8 mm
    off it, the wheels up to 2.9 mm. `pivot` and `axis` are in the aircraft's axes: x to the nose, y to the left, z up."""
    import acaxes
    u, v = acaxes.across(axis)
    key, parent = {}, []

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    ids = []
    for q in obj.p:
        k = tuple(np.round(q, 5))
        if k not in key:
            key[k] = len(parent)
            parent.append(len(parent))
        ids.append(key[k])
    for faces in obj.groups.values():
        for face in faces:
            for a, b in zip(face, face[1:]):
                ra, rb = find(ids[a[0] - 1]), find(ids[b[0] - 1])
                if ra != rb:
                    parent[ra] = rb
    members = {}
    for i in range(len(obj.p)):
        members.setdefault(find(ids[i]), []).append(i)
    moved = 0
    for group in members.values():
        mine = np.array([(obj.p[i][0], obj.p[i][2], obj.p[i][1]) for i in group])     # the file's are x, up, left
        rel = np.unique(np.round(mine, 5), axis=0) - np.asarray(pivot, float)
        found = acaxes.round_mesh(np.stack([rel @ u, rel @ v], axis=1))
        if not found or np.linalg.norm(found[0]) < 0.0002:
            continue
        shift = -(found[0][0] * u + found[0][1] * v)
        for i in group:
            obj.p[i] = obj.p[i] + np.array((shift[0], shift[2], shift[1]))
            rest = obj.v[i].split()[4:]
            obj.v[i] = ' '.join(['v'] + ['%.6f' % a for a in obj.p[i]] + rest)
        moved += 1
    return moved


def close(obj):
    """The upper wing's halves stopped 1 to 1.5 mm short of the centre line on either side, and the slit showed as a
    black line down the wing: their inner edges' points go onto the line. Their occlusion stays with them; run again,
    none moves. Returns how many did."""
    moved = 0
    for i in {c[0] - 1 for face in obj.groups.get(WINGS, []) for c in face}:
        x, up, left = obj.p[i]
        if up > 0.8 and 0 < abs(left) < 0.002:
            obj.p[i] = np.array((x, up, 0.0))
            obj.v[i] = ' '.join(['v'] + ['%.5f' % a for a in obj.p[i]] + obj.v[i].split()[4:])
            moved += 1
    return moved


# --- painting ------------------------------------------------------------------------------------------------------
def hash_(*a):
    h = np.zeros(np.broadcast(*a).shape, np.int64)
    for v in a:
        h = (h * 1000003 + np.asarray(v, np.int64) * 2654435761 + 12345) & 0x7FFFFFFF
        h ^= h >> 13
        h = (h * 1274126177) & 0x7FFFFFFF
    return h


def lozenge(out, along, colours, seed):
    """Printed lozenge (the Pfalz D.III's): irregular polygons about CELL across, a jittered Voronoi, in muted colours,
    on bolts BOLT wide, each printed from its own start, so that the pattern breaks at a join. Returns the colour and
    the joins."""
    bolt = np.floor(out / BOLT).astype(np.int64)
    angle = (hash_(bolt, seed, 1) % 1000 / 1000.0 - 0.5) * 0.3
    u = (out - bolt * BOLT) / LONG + (hash_(bolt, seed, 2) % 1000) / 1000.0 * CELL * 3
    v = along + (hash_(bolt, seed, 3) % 1000) / 1000.0 * CELL * 3
    p = np.stack((u * np.cos(angle) - v * np.sin(angle), u * np.sin(angle) + v * np.cos(angle)), -1) / CELL
    base = np.floor(p).astype(np.int64)
    d1 = np.full(out.shape, 9.0, np.float32)
    best = np.zeros(out.shape + (2,), np.int64)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            cell = base + np.array((dx, dy))
            jx = hash_(cell[..., 0], cell[..., 1], seed, bolt) % 1000 / 1000.0
            jy = hash_(cell[..., 1], cell[..., 0], seed + 7, bolt) % 1000 / 1000.0
            sx, sy = cell[..., 0] + 0.5 + (jx - 0.5) * 0.85, cell[..., 1] + 0.5 + (jy - 0.5) * 0.85
            d = ((p[..., 0] - sx) ** 2 + (p[..., 1] - sy) ** 2).astype(np.float32)
            near = d < d1
            d1 = np.where(near, d, d1)
            best = np.where(near[..., None], cell, best)
    which = hash_(best[..., 0], best[..., 1], bolt, seed) % len(colours)
    shade = hash_(best[..., 1], best[..., 0], bolt) % 1000 / 1000.0
    rgb = np.array(colours, np.float32)[which] * (0.95 + 0.10 * shade)[..., None].astype(np.float32)
    join = np.abs((out % BOLT + BOLT / 2) % BOLT - BOLT / 2)
    return rgb, ridge(join, 0.012).astype(np.float32)


def raster(w, h, faces):
    """Each texel's place on the model and its smoothed normal (the AEG's raster, for a sheet that is not square and
    with the corners' normals): faces are (texture coordinates, corners, normals). Texels that no face covers take
    their nearest's; `got` says which were covered."""
    pos, nrm = np.zeros((h, w, 3), np.float32), np.zeros((h, w, 3), np.float32)
    got = np.zeros((h, w), bool)
    for uv, p, vn in faces:
        x, y = uv[:, 0] * w - 0.5, (1 - uv[:, 1]) * h - 0.5
        x0, x1 = max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), w - 1)
        y0, y1 = max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), h - 1)
        det = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(det) < 1e-9 or x1 < x0 or y1 < y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / det
        b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / det
        c = 1 - a - b
        m = (a >= -0.02) & (b >= -0.02) & (c >= -0.02)
        w3 = np.stack((a[m], b[m], c[m]), -1)
        pos[gy[m], gx[m]] = w3 @ p
        nrm[gy[m], gx[m]] = vn if vn.ndim == 1 else w3 @ vn
        got[gy[m], gx[m]] = True
    near = ndimage.distance_transform_edt(~got, return_distances=False, return_indices=True)
    return pos[near[0], near[1]], nrm[near[0], near[1]], got


def balken(u, v, size, soft=0.0025):
    """A straight-armed cross of 1918 about (0, 0): its black and its white border, as soft masks."""
    arm, half, edge = 0.115 * size, 0.5 * size, 0.035 * size

    def bar(a, b, grow):
        d = np.maximum(np.abs(a) - half - grow, np.abs(b) - arm - grow)
        return np.clip(0.5 - d / soft, 0, 1)

    black = np.maximum(bar(u, v, 0), bar(v, u, 0))
    white = np.maximum(bar(u, v, edge), bar(v, u, edge))
    return black.astype(np.float32), white.astype(np.float32)


def stamp(colour, gloss, area, u, v, size, where=None, border=True, shine=None, soft=0.0025):
    black, white = balken(u, v, size, soft)
    if where is not None:
        black, white = black * where, white * where
    c = colour[area]
    if border:
        c[:] = c * (1 - white[..., None]) + WHITE * white[..., None]
    c[:] = c * (1 - black[..., None]) + BLACK * black[..., None]
    gloss[area] = np.where(white > 0.5, 84, gloss[area])
    if shine is not None:
        shine[area] = np.where(white > 0.5, 18, shine[area])


def plywood(shape, along, across, cloud, seed):
    """Varnished plywood: one warm brown, a faint long grain, broad slow clouding, and no relief."""
    grain = noise(shape, (1.0, 28), seed).astype(np.float32)
    figure = noise(shape, (10, 60), seed + 1).astype(np.float32)
    return PLY[None, None] * (1 + 0.014 * grain + 0.02 * figure + 0.025 * cloud)[..., None]


def wing_faces(objs):
    """Each face of the wings' fabric: its file, its place in the file's list, its middle and whether it is of the
    underside. A face is of the underside if it is flat and lies below the middle of its wing's thickness there:
    between the lowest and the highest corner of that wing within 15 cm. Its winding does not say, for every face
    here has a twin that winds the other way on the same texels. An edge's faces, which look ahead or aft, wear the
    top's cloth."""
    wings = [(name, obj) for name, obj in objs.items() if not name.startswith(('tail', 'rudder', 'elevator'))]
    corners = np.array([obj.p[c[0] - 1] for name, obj in wings for face in obj.groups.get(WINGS, []) for c in face])
    levels = {upper: corners[(corners[:, 1] > 0.5) == upper] for upper in (True, False)}
    trees = {upper: cKDTree(q[:, (0, 2)]) for upper, q in levels.items()}
    for name, obj in wings:
        for i, face in enumerate(obj.groups.get(WINGS, [])):
            m = np.mean([obj.p[c[0] - 1] for c in face], axis=0)
            upper = m[1] > 0.5
            near = levels[upper][trees[upper].query_ball_point(m[[0, 2]], 0.15), 1]
            flat = abs(obj.facing(face)[1]) > 0.5
            yield obj, i, m, flat, flat and m[1] < (near.min() + near.max()) / 2


def triangles(obj, face, facing):
    for k in range(1, len(face) - 1):
        tri = (face[0], face[k], face[k + 1])
        yield np.array([obj.t[c[1] - 1] for c in tri]), np.array([obj.p[c[0] - 1] for c in tri]), facing


def own_texels(objs):
    """A dozen faces of each lower wing's top, under the strut's foot, lie on the underside's texels, and showed a
    bit of the underside's cross on top of the wing. Each takes the texel at the middle of the nearest face of the
    top that has texels of its own: one colour of the top's cloth. Returns how many moved."""
    found = list(wing_faces(objs))
    down = np.array((0.0, 1.0, 0.0))
    _, _, under = raster(WW, WH, [t for obj, i, m, flat, below in found if below
                                  for t in triangles(obj, obj.groups[WINGS][i], down)])
    under = ndimage.binary_erosion(under, iterations=2)
    middle = lambda obj, i: np.mean([obj.t[c[1] - 1] for c in obj.groups[WINGS][i]], axis=0)
    inside = lambda uv: under[min(int((1 - uv[1]) * WH), WH - 1), min(int(uv[0] * WW), WW - 1)]
    tops = [(obj, i, m, inside(middle(obj, i))) for obj, i, m, flat, below in found if flat and not below]
    good = [(m, middle(obj, i)) for obj, i, m, stray in tops if not stray]
    tree = cKDTree(np.array([m for m, uv in good]))
    moved = 0
    for obj, i, m, stray in tops:
        if stray:
            t = obj.texture(tuple(good[tree.query(m)[1]][1]))
            obj.groups[WINGS][i] = [(v, t, n) for v, _, n in obj.groups[WINGS][i]]
            moved += 1
    return moved


def paint_wings(objs):
    faces = [t for obj, i, m, flat, below in wing_faces(objs)
             for t in triangles(obj, obj.groups[WINGS][i], np.array((0.0, 1.0 if below else -1.0, 0.0)))]
    pos, nrm, got = raster(WW, WH, faces)
    assert not got[:, COLUMN:].any(), 'a wing chart reaches into the tail column'
    cloud = noise((WH, WW), 70, 1917).astype(np.float32)
    mottle = noise((WH, WW), 14, 1918).astype(np.float32)
    weave = noise((WH, WW), 1.1, 1919).astype(np.float32)
    out, along, up = pos[..., 2], pos[..., 0], pos[..., 1]
    # these files' faces wind inward, so an underside's own normal points up; an edge's faces, which face ahead or aft,
    # wear the top's
    upper, under = up > 0.5, nrm[..., 1] > 0.5
    # the lozenge laps 4 cm round each edge: the edges' slivers lie along the undersides' charts, and took their white
    under = ndimage.binary_erosion(under, iterations=16)
    top, _ = lozenge(out + BOLT / 2, along, LOZ_TOP, 5)
    low, seam = lozenge(out + BOLT / 2, along + 0.37, LOZ_TOP, 9)
    colour = np.where(upper[..., None], top, low)
    colour = ndimage.gaussian_filter(colour, (0.8, 0.8, 0))
    colour *= (1 + 0.05 * seam)[..., None]
    d = np.abs((np.abs(out) + RIBS / 2) % RIBS - RIBS / 2)
    tape = np.clip((0.011 - d) / 0.0025, 0, 1).astype(np.float32)   # a tape 22 mm wide, its edges crisp
    colour = colour * (1 - 0.5 * tape)[..., None] + TAPE * (0.5 * tape)[..., None]     # half the cloth shows through
    pale, _ = lozenge(out + BOLT / 2, along + 0.61, LOZ_UNDER, 17)
    pale = ndimage.gaussian_filter(pale, (0.8, 0.8, 0))
    pale = pale * (1 - 0.5 * tape)[..., None] + TAPE * 1.25 * (0.5 * tape)[..., None]
    soft = ndimage.gaussian_filter(under.astype(np.float32), 1.2)[..., None]
    colour = colour * (1 - soft) + pale * soft
    colour *= (1 + 0.03 * cloud + 0.03 * mottle + 0.03 * weave)[..., None]
    height = (0.22 * ridge(d, 0.020) + 0.2 * seam * (1 - soft[..., 0])).astype(np.float32)
    gloss = np.full((WH, WW), 74, np.float32)
    shine = np.full((WH, WW), 18, np.float32)
    everywhere = (slice(0, WH), slice(0, WW))
    for is_upper, is_top, o, a, size in WING_CROSSES:
        where = ((upper == is_upper) & (under != is_top)).astype(np.float32)
        for sign in (1, -1):
            stamp(colour, gloss, everywhere, out - sign * o, along - a, size, where)

    # the tailplane and elevators, seen from above and from below
    m = 1.0 / TS
    wide, tall = int(1.76 * TS), int(2 * TAIL_Z * TS)
    for side, top0 in TAIL_TOP.items():
        area = (slice(top0 - 4, top0 + tall + 4), slice(COLUMN, min(WW, COLUMN + G + wide)))
        ys, xs = np.mgrid[area[0], area[1]]
        x = (TAIL_X + (xs - COLUMN - G + 0.5) * m).astype(np.float32)
        z = ((ys - top0 + 0.5) * m - TAIL_Z).astype(np.float32)
        fabric = np.ones(x.shape, bool)             # the tailplane is fabric too (omaka-01.jpg)
        c, seam = lozenge(z + BOLT / 2, x, LOZ_TOP, 13)
        c = ndimage.gaussian_filter(c, (0.8, 0.8, 0))
        d = np.abs((np.abs(z) + 0.11) % 0.22 - 0.11)
        if side == 'under':
            c, _ = lozenge(z + BOLT / 2, x + 0.2, LOZ_UNDER, 19)
            c = ndimage.gaussian_filter(c, (0.8, 0.8, 0))
        t = np.clip((0.011 - d) / 0.0025, 0, 1)[..., None]
        c = c * (1 - 0.5 * t) + TAPE * (1.25 if side == 'under' else 1.0) * (0.5 * t)
        c = c * (1 + 0.03 * cloud[area] + 0.03 * mottle[area] + 0.03 * weave[area])[..., None]
        ply = plywood(c.shape[:2], x, z, cloud[area], 1931)
        colour[area] = np.where(fabric[..., None], c, ply)
        height[area] = np.where(fabric, 0.2 * ridge(d, 0.020), 0)
        gloss[area] = np.where(fabric, 74, 190)
        shine[area] = np.where(fabric, 18, 46)
    # the fin, in plywood, and the rudder, white, with its cross
    area = (slice(RUDDER_TOP - 4, min(WH, RUDDER_TOP + int(1.05 * TS))), slice(COLUMN, min(WW, COLUMN + G + int(1.46 * TS))))
    ys, xs = np.mgrid[area[0], area[1]]
    x = (TAIL_X + (xs - COLUMN - G + 0.5) * m).astype(np.float32)
    y = (RUDDER_Y - (ys - RUDDER_TOP + 0.5) * m).astype(np.float32)
    fin = (x > FIN[0]) & (y < FIN[1])
    d = np.abs((y + 0.11) % 0.22 - 0.11)
    c = WHITE[None, None] * (1 + 0.015 * cloud[area] + 0.006 * mottle[area])[..., None] 
    colour[area] = np.where(fin[..., None], plywood(c.shape[:2], x, y, cloud[area], 1933), c)
    height[area] = 0                                # one smooth sheet of fabric (omaka-01.jpg)
    gloss[area] = np.where(fin, 190, 74)
    shine[area] = np.where(fin, 46, 18)
    stamp(colour, gloss, area, x - RUDDER_CROSS[0], y - RUDDER_CROSS[1], RUDDER_CROSS[2], (~fin).astype(np.float32), border=False)
    shine = np.round((shine + 0.8 * cloud) / 2) * 2
    # the shine is a reflectance
    write_material(FOLDER, M, 'wings', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims((8 / ((1 + 1.25 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, (6.0, 1.25))


def paint_hull(objs):
    cloud = noise((HH, HW), 60, 1920).astype(np.float32)
    ys, xs = np.mgrid[0:HH, 0:HW]
    m = 1.0 / HSCALE
    x = (HULL_START + (xs - HULL_X0 + 0.5) * m).astype(np.float32)
    s = ((ys - HULL_TOP + 0.5) * m).astype(np.float32)
    colour = plywood((HH, HW), x, s, cloud, 1921)
    # the skin's joints: a ring at each former, two seams along each side, pins beside them all
    rings = HULL_X0 + (np.arange(HULL_START + 0.35, 3.5, 0.55) - HULL_START) * HSCALE
    height = acrelief.plywood((HH, HW), HSCALE, along=rings).astype(np.float32)
    groove = np.zeros((HH, HW), bool)
    groove[:, np.round(rings[rings < HW - 2]).astype(int)] = True
    for at in (0.42, 1.02):
        row = int(HULL_TOP + at * HSCALE)
        height[row - 2:row + 3] += acrelief.joint(np.arange(-2, 3), 2.2, 1.0)[:, None]
        groove[row] = True
        acrelief.domes(height, [(row + q, c) for q in (-6, 6) for c in range(0, HW, 14)], 2.0, 1.2)
    height[COVERS[1] - 4:] = acrelief.ripple((HH - COVERS[1] + 4, HW), 17, 0.03, 1933)    # the plain patch
    colour[ndimage.binary_dilation(groove) & (ys < COVERS[1] - 4)] *= 0.86
    gloss = np.full((HH, HW), 225, np.float32)
    shine = np.full((HH, HW), 46, np.float32)
    # the wheel covers: lozenge fabric (d4-8922254438.jpg)
    side = int(COVERS[2] * HSCALE)
    covers = (slice(COVERS[1], COVERS[1] + side), slice(COVERS[0], COVERS[0] + side))
    cy, cx = np.mgrid[covers[0], covers[1]]
    c, _ = lozenge(cx * m, cy * m, LOZ_TOP, 21)               # lozenge fabric, as the wings'
    colour[covers] = ndimage.gaussian_filter(c, (0.8, 0.8, 0)) * (1 + 0.03 * cloud[covers])[..., None]
    gloss[covers], shine[covers] = 80, 16
    height[covers] = 0
    faces = []
    for obj in objs.values():
        for face in obj.groups.get(HULL, []):
            if np.mean([obj.p[c[0] - 1][2] for c in face]) < 0:
                continue                            # one side's faces: the other's share their texels, not quite their corners
            for k in range(1, len(face) - 1):
                tri = (face[0], face[k], face[k + 1])
                faces.append((np.array([obj.t[c[1] - 1] for c in tri]), np.array([obj.p[c[0] - 1] for c in tri]),
                              np.array([obj.n[c[2] - 1] for c in tri])))
    pos, _, got = raster(HW, HH, faces)
    at, up, size = HULL_CROSS
    # The cross as it is seen from abeam. Each texel's own place would draw it true, but the two sides share texels and
    # not triangles, and a face's place is a few millimetres off its mirror's: the edges came out in zigzags. So the
    # sheet's texels are fitted to the side view by one straight map about the cross, whose edges then stay straight.
    rows = slice(0, COVERS[1] - 4)
    near = got[rows] & (np.abs(pos[rows, :, 0] - at) < 0.7 * size) & (np.abs(pos[rows, :, 1] - up) < 0.7 * size)
    py, px = np.nonzero(near)
    design = np.stack((px, py, np.ones(len(px))), 1)
    fit = np.linalg.lstsq(design, pos[rows][near][:, :2], rcond=None)[0]
    gy, gx = np.mgrid[rows, 0:HW]
    along, high = (gx * fit[0, 0] + gy * fit[1, 0] + fit[2, 0]), (gx * fit[0, 1] + gy * fit[1, 1] + fit[2, 1])
    # its edges lie aslant the texels' rows here: softened over two texels, or they come out in steps
    stamp(colour, gloss, (rows, slice(0, HW)), along - at, high - up, size, shine=shine, soft=2.2 / HSCALE)
    shine = np.round((shine + 3 * cloud) / 2) * 2
    # the shine is a reflectance (carries the finish's old gain of 1.3)
    write_material(FOLDER, M, 'hull', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims(1.3 * (8 / ((1 + 2.25 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, (1.0, 2.25))


PW, PH = 1024, 512                              # the propeller's sheet: a blade's two faces, each a strip from hub to tip
PROP_LONG, PROP_WIDE = 1.46, 0.40               # a strip, in metres: hub to tip, and across the chord


def blades(obj):
    """The angle of the first of the four blades about the shaft, from the corners at the tips."""
    q = np.array([obj.p[c[0] - 1] for face in obj.groups.get(PROPELLER, []) for c in face])
    tips = q[np.hypot(q[:, 1], q[:, 2]) > 1.0]
    turn = np.arctan2(tips[:, 2], tips[:, 1]) * 4       # the four blades' angles, folded onto one
    return float(np.arctan2(np.sin(turn).mean(), np.cos(turn).mean()) / 4)


def lay_propeller(obj):
    """Lays each blade out along itself, the four on the same texels: the source's coordinates broke the grain a third
    of the way out. The face that looks forward takes the upper strip."""
    first = blades(obj)
    faces = obj.groups.get(PROPELLER, [])
    obj.groups[PROPELLER] = []
    for face in faces:
        q = np.array([obj.p[c[0] - 1] for c in face])
        m = q.mean(0)
        k = np.round((np.arctan2(m[2], m[1]) - first) / (np.pi / 2))
        angle = first + k * np.pi / 2
        along = q[:, 1] * np.cos(angle) + q[:, 2] * np.sin(angle)
        chord = -q[:, 1] * np.sin(angle) + q[:, 2] * np.cos(angle)
        assert np.abs(chord).max() < PROP_WIDE / 2 and along.max() < PROP_LONG, (np.abs(chord).max(), along.max())
        strip = 0 if obj.facing(face)[0] >= 0 else 1
        put(obj, PROPELLER, face, [(max(l, 0) / PROP_LONG * PW, (strip + (c + PROP_WIDE / 2) / PROP_WIDE) * PH / 2)
                                   for l, c in zip(along, chord)], (PW, PH))


def paint_propeller(objs):
    """The four-bladed propeller in laminated wood: the plies and the grain along each blade, from each texel's place
    on its strip."""
    ys, xs = np.mgrid[0:PH, 0:PW]
    radius = (xs + 0.5) / PW * PROP_LONG
    fibres = noise((PH, PW), (2.0, 60), 1941).astype(np.float32)
    rings = noise((PH, PW), (5.0, 160), 1942).astype(np.float32)
    figure = noise((PH, PW), (22, 120), 1943).astype(np.float32)
    chord = ((ys % (PH // 2)) + 0.5) / (PH / 2) * PROP_WIDE - PROP_WIDE / 2
    # the blades are flat slabs here, with no twist to cut the plies in contours: the plies run out along the blade,
    # wavering, as they do on a carved one seen from ahead
    t = (chord + 0.012 * figure + 0.02 * radius) / PLY_THICK
    k, f = np.floor(t), t - np.floor(t)
    edge = np.minimum(f, 1 - f)
    dark, light = np.array((80.0, 49.0, 22.0)), np.array((106.0, 68.0, 31.0))         # honey brown (omaka-01.jpg)
    mix = np.clip((edge - 0.02) / 0.06, 0, 1)
    ply = np.where((k % 2 == 0)[..., None], dark, light)
    colour = ply * (1 + 0.06 * rings + 0.03 * fibres + 0.05 * figure)[..., None]
    colour *= (1 - 0.16 * (1 - mix))[..., None]                                       # the glue line between two plies
    root = np.clip((0.15 - radius) / 0.05, 0, 1)[..., None]                           # the boss, under the spinner: plain
    colour = colour * (1 - root) + (dark + light) / 2 * root
    height = (0.04 * fibres + 0.05 * rings).astype(np.float32)
    shine, gloss = 20 * (1 + 0.05 * figure), 165 + 6 * figure
    # the shine is a reflectance
    write_material(FOLDER, M, 'propeller', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims((8 / ((1 + 1.75 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, (2.0, 1.75))


def smooth(obj, material, crease=0.6):
    """The spinner and the cowl were shaded facet by facet, and their gloss showed every one. Each corner takes the
    sum of the facets about it that look within 53 degrees of its own face's, so that a fold stays sharp; a face
    keeps the side that its file's normals give it, which also keeps a twin of the other winding apart. Returns how
    many corners changed."""
    faces = obj.groups.get(material, [])
    if not faces:
        return 0
    for k, n in enumerate(obj.n):                       # the file's own, so that a second run changes nothing
        obj.found.setdefault(('n',) + tuple(np.round(n, 4)), k + 1)
    g = []
    for face in faces:
        p = [obj.p[c[0] - 1] for c in face]
        n = np.cross(p[1] - p[0], p[2] - p[0])          # its area, as the length
        g.append(n if n @ np.sum([obj.n[c[2] - 1] for c in face], axis=0) >= 0 else -n)
    g = np.array(g)
    unit = g / (np.linalg.norm(g, axis=1, keepdims=True) + 1e-12)
    at = {}
    for i, face in enumerate(faces):
        for v, _, _ in face:
            at.setdefault(tuple(np.round(obj.p[v - 1], 5)), []).append(i)
    changed = 0
    for i, face in enumerate(faces):
        corners = []
        for v, t, n in face:
            near = [j for j in at[tuple(np.round(obj.p[v - 1], 5))] if unit[j] @ unit[i] > crease]
            total = g[near].sum(axis=0)
            want = np.array([float('%.4f' % a) for a in total / (np.linalg.norm(total) + 1e-12)])
            k = obj.normal(want)
            changed += k != n
            corners.append((v, t, k))
        faces[i] = corners
    return changed


def cap(obj):
    """The headrest's rounded front was left on the source's palette sheet, and showed red beside the pilot's head.
    Each corner takes the texture coordinate of the nearest corner of the hull, so that the cap is the hull's own
    plywood, seamless where it meets the headrest. Returns how many faces moved."""
    faces = obj.groups.get(FUSELAGE, [])
    hull = [c for face in obj.groups.get(HULL, []) for c in face]
    if not faces or not hull:
        return 0
    tree = cKDTree(np.array([obj.p[c[0] - 1] for c in hull]))
    moved = [[(v, obj.texture(obj.t[hull[tree.query(obj.p[v - 1])[1]][1] - 1]), n) for v, t, n in face]
             for face in faces]
    obj.groups[FUSELAGE] = []
    obj.groups[HULL].extend(moved)
    return len(moved)


def board(obj):
    """The front wall's faces off the cockpit's sheet, flat on the board's picture; how many moved."""
    left, foot, wide, tall = BOARD
    clamp = lambda a: min(max(a, 0.002), 0.998)
    kept, moved = [], []
    for face in obj.groups.get(M + 'interior', []):
        m = np.mean([obj.p[c[0] - 1] for c in face], axis=0)
        if BOARD_X[0] < m[0] < BOARD_X[1] and foot < m[1] < foot + tall and abs(m[2]) < left \
                and abs(obj.facing(face)[0]) > 0.9:
            moved.append([(v, obj.texture((clamp((left - obj.p[v - 1][2]) / wide),
                                           clamp((obj.p[v - 1][1] - foot) / tall))), n) for v, t, n in face])
        else:
            kept.append(face)
    if moved:
        obj.groups[M + 'interior'] = kept
        obj.groups.setdefault(M + 'board', []).extend(moved)
    return len(moved)


def paint_board(w=1024, h=512):
    """Varnished plywood, and on it the dials, white on black behind glass in black steel rims."""
    left, foot, wide, tall = BOARD
    s = 2                                               # drawn at twice the size, then halved
    scale = w / wide * s
    at = lambda z, y: ((left - z) * scale, (foot + tall - y) * scale)
    layers = {k: Image.new('L', (w * s, h * s), 0) for k in ('rim', 'face', 'mark', 'hand')}
    draw = {k: ImageDraw.Draw(im) for k, im in layers.items()}
    font = lambda metres: ImageFont.truetype(LETTERS, max(8, int(metres * scale)))
    for name, unit, z, y, r, low, high, major, minor, numbers, value, sweep in DIALS:
        (cx, cy), r = at(z, y), r * scale
        draw['rim'].ellipse((cx - 1.16 * r, cy - 1.16 * r, cx + 1.16 * r, cy + 1.16 * r), fill=255)
        draw['face'].ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
        start = 90 + sweep / 2 if sweep < 360 else 90  # the scale's low end, degrees counter-clockwise from the right
        turn = lambda val: np.radians(start - sweep * (val - low) / (high - low))
        edge = 0.9 * r
        count = int(round((high - low) / minor))
        for i in range(count + (1 if sweep < 360 else 0)):
            val = low + i * minor
            a = turn(val)
            big = abs(val / major - round(val / major)) < 1e-6
            inner = edge - (0.18 if big else 0.09) * r
            draw['mark'].line((cx + inner * np.cos(a), cy - inner * np.sin(a), cx + edge * np.cos(a),
                               cy - edge * np.sin(a)), fill=255, width=max(2, int((0.05 if big else 0.025) * r)))
            if big and numbers:
                out = edge - 0.36 * r
                draw['mark'].text((cx + out * np.cos(a), cy - out * np.sin(a)), '%g' % val,
                                  font=font(0.24 * r / scale), fill=255, anchor='mm')
        draw['mark'].text((cx, cy - 0.3 * r), name, font=font(0.17 * r / scale), fill=255, anchor='mm')
        if unit:
            draw['mark'].text((cx, cy + 0.32 * r), unit, font=font(0.13 * r / scale), fill=255, anchor='mm')
        a, tip, tail, half = turn(value), 0.76 * r, 0.2 * r, 0.055 * r
        draw['hand'].polygon([(cx + tip * np.cos(a), cy - tip * np.sin(a)),
                              (cx + half * np.sin(a), cy + half * np.cos(a)),
                              (cx - tail * np.cos(a), cy + tail * np.sin(a)),
                              (cx - half * np.sin(a), cy - half * np.cos(a))], fill=255)
        draw['hand'].ellipse((cx - 0.09 * r, cy - 0.09 * r, cx + 0.09 * r, cy + 0.09 * r), fill=255)
    get = lambda im: np.asarray(im.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255
    rim, face, mark, hand = (get(layers[k]) for k in ('rim', 'face', 'mark', 'hand'))
    rows = np.mgrid[0:h, 0:w][1] / w                    # the grain runs across the board
    grain = noise((h, w), 3, 1940).astype(np.float32)
    figure = np.sin((rows * 9 + 0.15 * grain + 0.05 * noise((h, w), 40, 1941)) * 2 * np.pi)
    colour = np.array((96.0, 62.0, 36.0), np.float32) * (1 + 0.05 * figure + 0.05 * grain)[..., None]
    height = 0.12 * figure + 0.1 * grain
    shine = np.full((h, w), 30.0, np.float32)
    gloss = np.full((h, w), 150.0, np.float32)
    for mask, rgb, bright, high, sheen in ((rim, (22, 22, 23), 60, 2.4, 200), (face, (12, 12, 13), 70, 0.6, 230),
                                           (mark * face, (224, 220, 204), 70, 0.6, 230),
                                           (hand, (230, 228, 216), 80, 0.6, 230)):
        colour = colour * (1 - mask[..., None]) + np.array(rgb, np.float32) * mask[..., None]
        height = height * (1 - mask) + high * mask
        shine = shine * (1 - mask) + bright * mask
        gloss = gloss * (1 - mask) + sheen * mask
    # the shine is a reflectance (carries the finish's old gain of 1.5)
    write_material(FOLDER, M, 'board', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims(1.5 * (8 / ((1 + 2 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, (1.0, 2.0))


def plain(name, rgb, shine, gloss, finish, n=256, cloud=0.03, seed=1930, height=None):
    c = np.empty((n, n, 3), np.float32)
    c[:] = np.array(rgb, np.float32)
    c *= (1 + cloud * noise((n, n), n / 6, seed).astype(np.float32))[..., None]
    height = np.zeros((n, n), np.float32) if height is None else height
    write_material(FOLDER, M, name, c, height, np.dstack((np.full((n, n), float(shine)),) * 3),
                   np.full((n, n), float(gloss)), finish)


def paint_interior(n=1024):
    """The cockpit's faces lie on the swatches of the source's palette sheet, and wore its white cloth and its orange
    varnish beside the new hull. Each swatch takes a colour of this machine by what it was: the pale ones the bare
    birch of a plywood shell's inside, the wood the hull's own brown a step lighter, the blues and the printed cloth
    a grey-green paint. The sheet's own cloud stays as the wear, and the relief is its grain's and a brush's: the old
    map's ran to 113 degrees."""
    old = np.asarray(Image.open(os.path.join(FOLDER, 'fuselage.png')).convert('RGB').resize((n, n), Image.LANCZOS),
                     np.float32)
    r, g, b = old[..., 0], old[..., 1], old[..., 2]
    grey = old.mean(axis=2)
    spread = old.max(axis=2) - old.min(axis=2)
    wear = np.clip(grey / np.maximum(ndimage.uniform_filter(grey, 96), 1.0), 0.8, 1.15)[..., None]
    grain = 1 + 0.07 * noise((n, n), 1.2, 1931).astype(np.float32)
    grain = ndimage.uniform_filter1d(grain, 48, axis=0)[..., None]          # fibres run down the sheet
    out = np.empty_like(old)
    out[:] = (58, 64, 60)                                                   # paint: the blues and the printed cloth
    pale = (grey > 140) & (spread < 40)
    wood = (r > g + 25) & (g > b + 10)
    dark = (grey < 70) & (spread < 30)
    out[pale] = (128, 100, 66)
    out[wood] = PLY * 1.5
    out[(spread < 30) & ~pale & ~dark] = (72, 74, 76)                       # the grey swatch: metal fittings
    out[dark] = (24, 24, 25)
    out = out * wear * np.where((pale | wood)[..., None], grain / grain.mean(), 1.0)
    shine = np.where(wood, 30.0, 14.0)
    height = acrelief.figure(out) + acrelief.paint((n, n), 600, 1936)
    # the shine is a reflectance
    write_material(FOLDER, M, 'interior', out, height, np.dstack((shine * 0.939,) * 3),
                   np.where(wood, 170.0, 90.0), (1.5, 1.25))


def main():
    objs = {os.path.basename(p): Obj(p) for p in sorted(glob.glob(os.path.join(FOLDER, '*.obj')))}
    data, _ = acjson.load(os.path.join(FOLDER, 'aircraft.json'))
    centred = centre(objs['propeller-hub.obj'], (0, 0, 0), (1, 0, 0))
    for part in acjson.flatten(data.get('parts') or []):
        if part.get('driver') == 'wheels' and part.get('model'):
            centred += centre(objs[part['model']], [float(a) for a in part['pivot']], [float(a) for a in part['axis']])
    totals = lay_out(objs)
    smoothed = one_sheet(objs['rudder.obj'], 2, 0.0)
    for name in ('tail.obj', 'elevator.obj'):               # the tailplane and elevators, not the fin
        smoothed += one_sheet(objs[name], 1, TAIL_Y, lambda m: m[1] < 0.25)
    lay_propeller(objs['propeller.obj'])
    strays = own_texels(objs)
    closed = close(objs['siemens-schuckert-d4.obj'])
    boarded = board(objs['siemens-schuckert-d4.obj'])
    capped = cap(objs['siemens-schuckert-d4.obj'])
    smoothed_cowl = sum(smooth(obj, COWL) for obj in objs.values())
    for obj in objs.values():
        obj.write()
    if smoothed:
        print('%d faces of the tail shaded as sheets' % smoothed)
    if capped:
        print("%d faces of the headrest's cap to the hull's plywood" % capped)
    if boarded:
        print('%d faces to the instrument board' % boarded)
    if smoothed_cowl:
        print('%d corners of the spinner and cowl smoothed' % smoothed_cowl)
    if strays:
        print("%d faces of the wings' tops given texels of their own" % strays)
    if centred:
        print('%d round meshes moved onto their axes' % centred)
    if closed:
        print("%d points of the wings' inner edges onto the centre line" % closed)
    paint_wings(objs)
    paint_hull(objs)
    paint_propeller(objs)
    paint_interior()
    paint_board()
    cfg = os.path.join(FOLDER, 'model.cfg')             # the board is of the cockpit, as the sheet that it left is
    text = open(cfg).read()
    if '"face" "board"' not in text:
        open(cfg, 'w').write(text.replace('"face" "interior"\n', '"face" "board"\n"face" "interior"\n'))
    # each tile's texels a metre: the cowl's is a metre, the paint's half, the iron's 0.15
    # the shines are reflectances
    plain('cowl', COWL_GREY, 21.8, 240, (1.0, 3.5), 512, 0.025, height=acrelief.sheet_metal((512, 512), 512))
    plain('paint', STRUT_PAINT, 26.4, 96, (1.0, 1.5), 512, seed=1931, height=acrelief.paint((512, 512), 1024))
    plain('tyre', (30, 30, 31), 10.6, 60, (1.0, 1.0), cloud=0.04, seed=1934)
    plain('iron', (58, 59, 60), 38.2, 100, (1.0, 1.5), cloud=0.05, seed=1932,
          height=acrelief.paint((256, 256), 1700, 1935))
    print(', '.join('%d faces to %s' % (n, k.split('/')[-1]) for k, n in sorted(totals.items())) or 'the parts have their materials')
    acsaved.keep('siemens-schuckert-d4')                 # the finishes Jay saved


if __name__ == '__main__':
    main()
