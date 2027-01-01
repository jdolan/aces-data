#!/usr/bin/env python3
"""
Gives the Pfalz D.III's fabric and plywood skins of their own: wings, at 4096 by 2560, for the wings, the tailplane,
the elevators, the ailerons and the rudder, and hull, at 2048 by 1024, for the fuselage and the wheel covers.

The X-Plane model wore one sheet of 2048 for everything, at some 200 texels to the metre, with the fuselage's lozenge and
one man's serial number printed on it. Here each face is laid out by where it is, at one scale: WING_SCALE texels to the
metre across the wings and tail, each surface seen from above or from below, the left and right halves on one chart,
mirrored; the rudder from abeam; and the fuselage unrolled about its length, from its top to its underside, each side
the same. The paint is drawn in metres:

- the wings and tail: the German lozenge fabric, five colours in hexagons, over the ribs, whose tapes show as soft
  ridges; the crosses; the rudder white, with its cross;
- the fuselage: the plywood monocoque, painted silver-grey (Silbergrau), its two halves joined along the top and the
  bottom, with the crosses; no ribs, no fabric.

    skin.py

Run it after finishes.py. Run with Python's -I; needs numpy, scipy and Pillow. Run it again and nothing moves.
"""
import glob, importlib.util, os, sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finishes
from finishes import o400, Obj, FOLDER, M, SKIN
from acmaps import noise, write_material
import acrelief

SCRIPTS = finishes.SCRIPTS


def borrowed(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, 'aircraft', *path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gotha = borrowed('gotha_repaint', 'gotha-g5', 'repaint.py')      # its cross patee
painters = borrowed('acpainters', '..', 'acpainters.py')              # its raster, for the propeller's laminated wood
ridge = o400.wartime.ridge

WINGS, HULL = M + 'wings', M + 'hull'
WW, WH, SCALE = 4096, 2800, 400.0               # the wings' sheet, and its texels to the metre
HW, HH, HSCALE = 2048, 1024, 340.0              # the hull's
G = 8                                           # the gap between charts

# Each chart of a surface seen from above or below: its top, its height, its left, and the station at its lower edge.
UPPER, LOWER, TAIL = int(1.70 * SCALE), int(1.20 * SCALE), int(1.06 * SCALE)
ROWS = np.concatenate(([G], G + np.cumsum([UPPER + G, UPPER + G, LOWER + G, LOWER + G])))
LEFT = G
HALF = {'upper': 4.72, 'lower': 4.72, 'tail': 1.34}    # each chart runs the whole span, from the right wingtip to the left,
FLAT = {                                                  # so that the two halves have texels of their own
    'upper-top': (ROWS[0], UPPER, LEFT, 0.80), 'upper-under': (ROWS[1], UPPER, LEFT, 0.80),
    'lower-top': (ROWS[2], LOWER, LEFT, 0.88), 'lower-under': (ROWS[3], LOWER, LEFT, 0.88),
    'tail-top': (ROWS[4], TAIL, LEFT, -3.22), 'tail-under': (ROWS[4], TAIL, LEFT + int(2.68 * SCALE) + G, -3.22),
}
SIDE = {'rudder': (LEFT + 2 * (int(2.68 * SCALE) + G), ROWS[4], -3.56, 0.28)}     # its left, its top, and the station and height of its corner
RUDDER = (int(1.10 * SCALE), int(1.02 * SCALE))

RIBS = {'upper': (0.278, 0.0), 'lower': (0.278, 0.139), 'tail': (0.22, 0.0)}
def muted(colours, by=(0.8, 0.8, 0.8, 0.55, 0.8)):
    """The colours with a part of their saturation taken away, the ochre most: printed dyes under a strong sun."""
    return [tuple(round(sum(c) / 3 + k * (v - sum(c) / 3)) for v in c) for c, k in zip(colours, by)]


# deep blue, blue-green, dull violet, ochre, dark green
LOZ_TOP = muted([(36, 54, 80), (40, 74, 70), (62, 52, 76), (88, 74, 50), (42, 60, 42)])
LOZ_UNDER = muted([(60, 80, 108), (68, 100, 94), (88, 76, 100), (114, 98, 70), (68, 90, 66)])
CELL = 0.19                                      # the printed polygons' size, in metres: irregular, 15 to 25 cm
BOLT = 1.35                                      # the width of a bolt of the fabric, which is laid with its joins
TAPE = np.array((50, 66, 92), np.float32)                  # the tapes, in a plain mid blue
BLACK, WHITE = np.array((26, 24, 24), np.float32), np.array((214, 212, 204), np.float32)
CROSSES = {'upper-top': (3.30, 1.65, 0.95), 'lower-under': (2.35, 1.48, 0.80)}      # out, along, size
RUDDER_CROSS = (-3.11, 0.80, 0.54)               # along, up, size

# the hull: the fuselage's chart, its left, top and the station of its nose-less end; the silver-grey
HULL_X0, HULL_TOP, HULL_START = G, G, -2.82
SILVER = np.array((76, 79, 78), np.float32)
HULL_CROSS = -0.13                               # along, on each side; the size
HULL_CROSS_SIZE = 0.52
DOORS = ((-2.05, 0.30, 0.16, 0.10), (0.62, 0.62, 0.20, 0.13), (1.18, 0.50, 0.18, 0.14))    # along, round from the top, long, tall
PLAIN = (400, 700, 1.0, 0.9)                      # a patch of the hull's plain grey for flat sheet: left, top, metres across and down
COVERS = (G, 700, 0.9)                           # the wheel covers' chart: its left, its top and its metres across


def fuselage_model(objs):
    """The vertices of the pieces that are the fuselage's shell, whether laid out yet or not."""
    pts = []
    for obj in objs:
        faces = obj.groups.get(SKIN, []) + obj.groups.get(HULL, [])
        for group in o400.components(obj, faces):
            p = np.array([obj.p[c[0] - 1] for face in group for c in face])
            size = p.max(0) - p.min(0)
            if size[0] > 1.0 and size[1] > 0.5 and len(group) > 200:
                pts.extend(p)
    return pts


class Section:
    """Fuselage sections by station, from the vertices of the pieces that are fuselage."""

    def __init__(self, points):
        pts = np.array(points)
        edges = np.arange(-3.0, 3.6, 0.1)
        xs, rows = [], []
        for a, b in zip(edges, edges[1:]):
            m = (pts[:, 0] >= a) & (pts[:, 0] < b)
            if m.sum() < 8:
                continue
            q = pts[m]
            xs.append((a + b) / 2)
            rows.append((q[:, 1].max(), q[:, 1].min(), np.abs(q[:, 2]).max()))
        xs, rows = np.array(xs), np.array(rows)
        # a station that holds only a few of the belly's vertices gives a section a few centimetres tall, and the faces
        # there then land anywhere on the sheet (on the cross, as it happened): keep the stations as tall as their neighbours
        tall = rows[:, 0] - rows[:, 1]
        beside = np.maximum(np.roll(tall, 1), np.roll(tall, -1))
        good = tall > 0.75 * beside
        print('sections dropped at', np.round(xs[~good], 2))
        self.x, self.rows = xs[good], rows[good]

    def at(self, x):
        top, bottom, half = (np.interp(x, self.x, self.rows[:, i]) for i in range(3))
        return (top + bottom) / 2, max((top - bottom) / 2, 0.05), max(half, 0.05)

    def arc(self, x, y, z):
        """The distance from the top, round the section, of a point."""
        yc, b, a = self.at(x)
        return self.length(a, b, np.arctan2(abs(z) / a, (y - yc) / b))

    @staticmethod
    def length(a, b, theta):
        """The true length along the ellipse from its top to the angle theta: the surface's own measure."""
        t = theta * np.linspace(0, 1, 65)
        f = np.sqrt((a * np.cos(t)) ** 2 + (b * np.sin(t)) ** 2)
        return float(np.trapz(f, t) if hasattr(np, 'trapz') else np.trapezoid(f, t))

    def quarter(self, x):
        """Halfway down the side, where the surface faces abeam."""
        yc, b, a = self.at(x)
        return self.length(a, b, np.pi / 2)


def wing_chart(parts, p, n):
    top = '-top' if n[1] >= 0 else '-under'
    return parts + top


def place(chart, p):
    if chart == 'rudder':
        x0, top, station, base = SIDE['rudder']
        return x0 + (p[0] - station) * SCALE, top + RUDDER[1] - (p[1] - base) * SCALE
    top, height, x0, station = FLAT[chart]
    return x0 + (p[2] + HALF[chart.split('-')[0]]) * SCALE, top + height - (p[0] - station) * SCALE


def hull_place(section, p):
    return HULL_X0 + (p[0] - HULL_START) * HSCALE, HULL_TOP + section.arc(*p) * HSCALE


def cover_place(centre, p, side):
    """A wheel cover seen flat from outside: its disc about the middle of its chart."""
    x0, top, across = COVERS
    return x0 + 0.5 * across * HSCALE + (p[0] - centre[0]) * HSCALE * (1 if side > 0 else -1), \
        top + 0.5 * across * HSCALE - (p[1] - centre[1]) * HSCALE


def put(obj, group, face, xy, size):
    out = obj.groups.setdefault(group, [])
    out.append([(v, obj.texture((round(x / size[0], 6), round(1 - y / size[1], 6))), n)
                for (v, t, n), (x, y) in zip(face, xy)])


def lay_out(obj, name, section):
    """Takes the skin's faces that are flying surfaces, fuselage and covers, and lays them out."""
    faces = obj.groups.get(SKIN, [])
    if not faces:
        return 0
    kept, moved = [], 0
    for group in o400.components(obj, faces):
        p = np.array([obj.p[c[0] - 1] for face in group for c in face])
        lo, hi = p.min(0), p.max(0)
        size, n = hi - lo, len(group)
        kind = None
        if name == 'wheels.obj' and n == 144:
            kind = 'cover'
        elif name.startswith('aileron'):
            kind = 'upper'
        elif name == 'rudder.obj':
            kind = 'rudder'
        elif name == 'tail.obj' and size[0] > 0.5 and size[1] > 0.3 and size[2] < 0.1:
            kind = 'plain'                                        # the fin's plate, in the hull's own grey
        elif name == 'tail.obj' and n >= 200 and size.max() < 0.2:
            kind = 'plain'                                        # the cables' fairings
        elif name.startswith('wing') and size.max() < 1.2 and n == 68:
            kind = 'plain'                                        # the gravity tank's plate, in painted sheet
        elif name == 'elevator.obj' or (name == 'tail.obj' and size[2] > 2.0 and size[0] < 1.0):
            kind = 'tail'
        elif name.startswith('wing') and size[2] > 3.0:
            kind = 'upper' if (lo[1] + hi[1]) / 2 > 0.5 else 'lower'
        elif name == 'pfalz-d3.obj' and size[0] > 1.0 and size[1] < 0.5 and size[2] > 0.8 and n > 1000:
            kind = 'upper'                                        # the centre section
        elif name in ('pfalz-d3.obj', 'tail.obj') and size[0] > 1.0 and size[1] > 0.5 and n > 200:
            kind = 'hull'
        if not kind:
            kept.extend(group)
            continue
        for face in group:
            q = np.array([obj.p[c[0] - 1] for c in face])
            normal = obj.facing(face)
            if kind == 'hull':
                xy = [hull_place(section, v) for v in q]
                put(obj, HULL, face, xy, (HW, HH))
            elif kind == 'plain':
                i, j = sorted(np.argsort(size)[-2:])
                put(obj, HULL, face, [(PLAIN[0] + (v[i] - lo[i]) * HSCALE, PLAIN[1] + (v[j] - lo[j]) * HSCALE) for v in q],
                    (HW, HH))
            elif kind == 'cover':
                side = 1 if q[:, 2].mean() > 0 else -1
                centre = np.array((2.215, -1.13, 0.0))
                xy = [cover_place(centre, v, side) for v in q]
                put(obj, HULL, face, xy, (HW, HH))
            elif kind == 'rudder':
                put(obj, WINGS, face, [place('rudder', v) for v in q], (WW, WH))
            else:
                chart = kind + ('-top' if normal[1] >= 0 else '-under')
                put(obj, WINGS, face, [place(chart, v) for v in q], (WW, WH))
            moved += 1
    obj.groups[SKIN] = kept
    return moved


def hash_(*a):
    h = np.zeros(np.broadcast(*a).shape, np.int64)
    for v in a:
        h = (h * 1000003 + np.asarray(v, np.int64) * 2654435761 + 12345) & 0x7FFFFFFF
        h ^= h >> 13
        h = (h * 1274126177) & 0x7FFFFFFF
    return h


def lozenge(out, along, colours, seed):
    """Printed lozenge: irregular polygons about CELL across (a jittered Voronoi), five muted colours, on bolts BOLT wide
    each printed from its own start, so that the pattern breaks at a join, where the cloth overlaps a little.
    Returns the colour and the join's relief."""
    bolt = np.floor(out / BOLT).astype(np.int64)
    angle = (hash_(bolt, seed, 1) % 1000 / 1000.0 - 0.5) * 0.3
    u = out - bolt * BOLT + (hash_(bolt, seed, 2) % 1000) / 1000.0 * CELL * 3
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
    which = hash_(best[..., 0], best[..., 1], bolt, seed) % 5
    shade = hash_(best[..., 1], best[..., 0], bolt) % 1000 / 1000.0
    rgb = np.array(colours, np.float32)[which] * (0.95 + 0.10 * shade)[..., None].astype(np.float32)
    rgb = ndimage.gaussian_filter(rgb, (0.8, 0.8, 0))
    join = np.abs((out % BOLT + BOLT / 2) % BOLT - BOLT / 2)
    seam = ridge(join, 0.012).astype(np.float32)
    rgb = rgb * (1 + 0.06 * seam)[..., None]
    return rgb, seam


def cross_mask(size_texels):
    black, white, pad = gotha.cross(size_texels)
    m = black.shape[0] // gotha.SS
    shrink = lambda a: a.reshape(m, gotha.SS, m, gotha.SS).mean((1, 3)).astype(np.float32)
    return shrink(black), shrink(white), m


def stamp(colour, gloss, centre_xy, size_m, scale, dark=BLACK, edge=WHITE):
    black, white, m = cross_mask(size_m * scale)
    x, y = int(round(centre_xy[0] - m / 2)), int(round(centre_xy[1] - m / 2))
    area = (slice(y, y + m), slice(x, x + m))
    c = colour[area]
    c[:] = c * (1 - white[..., None]) + edge * 0.88 * white[..., None]
    c[:] = c * (1 - black[..., None]) + dark * black[..., None]
    gloss[area] = np.where(white > 0.5, 80, gloss[area])


BLUE, PALE_BLUE, RED = (np.array(c, np.float32) for c in ((34, 44, 78), (120, 140, 156), (108, 24, 22)))
# what the wings wear in each livery: the upper surfaces' dope and the under ones'
DOPE = {'silver': (SILVER, SILVER * 0.94), 'berthold': (BLUE, PALE_BLUE)}
ABOUT = {
    'silver': 'A Pfalz D.III as many left the works in 1917: silver-grey all over, wings and tail too.',
    'berthold': "Rudolf Berthold's Pfalz D.III of Jasta 18, winter 1917: the unit's red nose, to behind the seat, and "
                'dark blue fuselage and upper surfaces. His winged sword is not painted.',
}


def paint_wings(silver=None):
    """The flying surfaces in printed lozenge; or, as 'silver', in the silver-grey dope that many were delivered in."""
    cloud = noise((WH, WW), 70, 1917).astype(np.float32)
    mottle = noise((WH, WW), 14, 1918).astype(np.float32)
    weave = noise((WH, WW), 1.1, 1919).astype(np.float32)
    colour = np.empty((WH, WW, 3), np.float32)
    colour[:] = np.array((120, 116, 104), np.float32)
    height = np.zeros((WH, WW), np.float32)
    shine = np.full((WH, WW), 18, np.float32)
    gloss = np.full((WH, WW), 74, np.float32)
    m = 1.0 / SCALE
    for name, (top, tall, x0, station) in FLAT.items():
        half = HALF[name.split('-')[0]]
        wide = int(2 * half * SCALE)
        area = (slice(top - G // 2, top + tall + G // 2), slice(max(0, x0 - G // 2), min(WW, x0 + wide + G // 2)))
        ys, xs = np.mgrid[area[0], area[1]]
        out = ((xs - x0 + 0.5) * m - half).astype(np.float32)             # across, from the middle, + to the left
        along = (station + (top + tall - ys - 0.5) * m).astype(np.float32)
        palette = LOZ_UNDER if name.endswith('under') else LOZ_TOP
        c, seam = lozenge(out + BOLT / 2, along, palette, len(name))      # a bolt lies straight across the middle
        if silver:
            c = np.empty(c.shape, np.float32)
            c[:] = DOPE[silver][1 if name.endswith('under') else 0]
        c *= (1 + 0.015 * cloud[area] + 0.008 * mottle[area] + 0.006 * weave[area])[..., None]
        spacing, offset = RIBS[name.split('-')[0]]
        d = np.abs((np.abs(out) - offset + spacing / 2) % spacing - spacing / 2)
        z = 0.3 * ridge(d, 0.020)
        tape = ridge(d, 0.022).astype(np.float32)
        c = c * (1 - (0.03 if silver else 0.10) * tape)[..., None]                               # a tape of the same cloth over each rib: a shade, no pale band
        z += 0.0 if silver else 0.25 * seam
        colour[area], height[area] = c, z
        if name in CROSSES:
            o, a, size = CROSSES[name]
            for sign in (1, -1):
                cx, cy = x0 + (half + sign * o) * SCALE, top + tall - (a - station) * SCALE
                stamp(colour, gloss, (cx, cy), size, SCALE)
    # the rudder: white, with its cross; its ribs across
    x0, top, station, base = SIDE['rudder']
    area = (slice(top - G // 2, top + RUDDER[1] + G // 2), slice(x0 - G // 2, x0 + RUDDER[0] + G // 2))
    ys, xs = np.mgrid[area[0], area[1]]
    along = (station + (xs - x0 + 0.5) * m).astype(np.float32)
    up = (base + (top + RUDDER[1] - ys - 0.5) * m).astype(np.float32)
    c = np.array((206, 204, 194), np.float32)[None, None] * (1 + 0.015 * cloud[area] + 0.006 * mottle[area])[..., None]
    d = np.abs((up + 0.11) % 0.22 - 0.11)
    z = 0.04 * ridge(d, 0.020)                           # a rudder shows its ribs four times as strongly as a wing
    colour[area], height[area] = c, z
    shine[area], gloss[area] = 5, 50                     # flat and matt: white cloth flashes
    cx, cy = x0 + (RUDDER_CROSS[0] - station) * SCALE, top + RUDDER[1] - (RUDDER_CROSS[1] - base) * SCALE
    stamp(colour, gloss, (cx, cy), RUDDER_CROSS[2], SCALE, edge=np.array((206, 204, 194), np.float32) / 0.88)   # no border on white
    gloss[area] = 50
    shine = np.round((shine + 0.4 * cloud) / 2) * 2
    # the shine is a reflectance
    write_material(FOLDER, M, 'wings-' + silver if silver else 'wings', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims((8 / ((1 + 1.25 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss,
                   (8.0, 1.25))


def paint_hull(livery=None):
    section = None
    cloud = noise((HH, HW), 60, 1920).astype(np.float32)
    mottle = noise((HH, HW), 9, 1921).astype(np.float32)
    streak = noise((HH, HW), (1.2, 40), 1922).astype(np.float32)
    colour = np.empty((HH, HW, 3), np.float32)
    colour[:] = np.array((120, 116, 104), np.float32)
    height = np.zeros((HH, HW), np.float32)
    shine = np.full((HH, HW), 44, np.float32)
    gloss = np.full((HH, HW), 150, np.float32)
    m = 1.0 / HSCALE
    rows = slice(HULL_TOP - G // 2, int(HULL_TOP + 2.0 * HSCALE))
    ys, xs = np.mgrid[rows, G // 2:HW]
    x = (HULL_START + (xs - HULL_X0 + 0.5) * m).astype(np.float32)
    s = ((ys - HULL_TOP + 0.5) * m).astype(np.float32)
    base = SILVER[None, None] * (1 + 0.025 * cloud[rows, G // 2:HW] + 0.008 * mottle[rows, G // 2:HW]
                                 + 0.004 * streak[rows, G // 2:HW])[..., None]
    # smooth plywood under the paint: the halves' joints, along the top and the bottom, are taped, and that is all
    z = np.zeros(base.shape[:2], np.float32)
    top = ridge(s, 0.012)
    base *= (1 + 0.03 * top)[..., None]
    z += 0.3 * top
    # the shell is two layers of ply strips, wound aslant over a mould and covered with cloth: the strips' edges just show
    strip = ridge(np.abs((x + s) % 0.09 - 0.045), 0.008)
    base *= (1 - 0.012 * strip)[..., None]
    z -= 0.14 * strip
    # the cloth over them, its weave and the dope's brush, and the unevenness beneath; faded out at the chart's edges,
    # where a step would show. Made for the roughness of 2.5 that the hull is given
    fade = np.clip(np.minimum(np.minimum(ys - rows.start, rows.stop - 1 - ys), np.minimum(xs - G // 2, HW - 1 - xs))
                   / 16.0, 0, 1)
    z += fade * (acrelief.paint(z.shape, HSCALE, 1924) * 0.3 + acrelief.ripple(z.shape, 0.08 * HSCALE, 0.015, 1925))
    # a few small inspection doors, each side: by the tailplane, under the seat and behind the engine
    for at, down, long, tall in DOORS:
        u, v = np.abs(x - at) - long / 2, np.abs(s - down) - tall / 2
        edge = ridge(np.abs(np.maximum(u, v)), 0.004)
        base *= (1 - 0.06 * edge)[..., None]
        z -= 0.7 * edge
        for du in (-1, 1):                                      # two turn-buttons on each
            dot = ridge(np.hypot(x - at - du * (long / 2 - 0.02), s - down), 0.006)
            base *= (1 - 0.10 * dot)[..., None]
            z += 0.8 * dot
    if livery == 'berthold':                                # red from the nose to behind the seat, blue aft
        red = np.clip((x - 0.28) / 0.01, 0, 1)[..., None]
        base = base / SILVER * (RED * red + BLUE * (1 - red))
    colour[rows, G // 2:HW], height[rows, G // 2:HW] = base, z
    # the wheel covers: doped fabric in the same grey
    top0, side = COVERS[1], int(COVERS[2] * HSCALE)
    plain = (slice(PLAIN[1], PLAIN[1] + int(PLAIN[3] * HSCALE)), slice(PLAIN[0], PLAIN[0] + int(PLAIN[2] * HSCALE)))
    colour[plain] = (BLUE if livery else SILVER)[None, None] * (1 + 0.02 * cloud[plain])[..., None]
    shine[plain], gloss[plain] = 6, 60                  # matt: a corrugated plate must not flash
    covers = (slice(top0, top0 + side), slice(COVERS[0], COVERS[0] + side))
    colour[covers] = SILVER[None, None] * (1 + 0.04 * cloud[covers] + 0.02 * mottle[covers])[..., None]
    return colour, height, shine, gloss, cloud


def hull_crosses(colour, gloss, section):
    for sign in (1,):
        s = section.quarter(HULL_CROSS) - 0.09
        cx, cy = HULL_X0 + (HULL_CROSS - HULL_START) * HSCALE, HULL_TOP + s * HSCALE
        stamp(colour, gloss, (cx, cy), HULL_CROSS_SIZE, HSCALE)


PLY = 0.02                              # a ply, in metres
PROP = M + 'propeller'
PW, PH = 2048, 512                      # the propeller's sheet: its two faces, each a strip along the blades
PROP_LONG, PROP_WIDE = 2.72, 0.28       # a strip, in metres: tip to tip, and across the chord


def prop_place(p, front):
    """A point of the propeller on its sheet, in texels: along the blades, and across the chord, the face that looks
    forward in the upper strip and the other in the lower."""
    return (p[1] + PROP_LONG / 2) / PROP_LONG * PW, ((0 if front else 1) + (p[2] + PROP_WIDE / 2) / PROP_WIDE) * PH / 2


def lay_propeller(obj):
    """Lays the blades out again, along the blade: the source's coordinates smear the wood across them."""
    faces = obj.groups.get(PROP, [])
    obj.groups[PROP] = []
    for face in faces:
        q = np.array([obj.p[c[0] - 1] for c in face])
        front = obj.facing(face)[0] >= 0
        put(obj, PROP, face, [prop_place(v, front) for v in q], (PW, PH))


def paint_propeller():
    """The propeller in laminated wood, walnut and ash plies in a warm brown, with a steel boss: the AEG's method, from
    where each texel lies on the model. The plies lie across the shaft, so they show as contours on the twisted faces."""
    painters.M = M
    faces = painters.faces_of(os.path.join(FOLDER, 'propeller.obj'), 'propeller')
    if not faces:
        return
    # the AEG's raster is square: lay the sheet in the bottom quarter of one, and cut it out
    pos, nrm = painters.raster(PW, [uv * (1, PH / PW) for _, uv in faces], [p for p, _ in faces])
    pos, nrm = pos[PW - PH:], nrm[PW - PH:]
    X, UP, ACROSS = painters.X, painters.UP, painters.ACROSS
    along, chord = pos[..., UP], pos[..., ACROSS]
    radius = np.hypot(along, chord)
    tile = 1024
    fibres, rings = noise((tile, tile), (3.0, 40), 1941), noise((tile, tile), (5.0, 120), 1942)
    figure = noise((tile, tile), (25, 90), 1943)
    at = (np.round(chord / 0.0006).astype(int) % tile, np.round(along / 0.002).astype(int) % tile)
    fibres, rings, figure = fibres[at], rings[at], figure[at]
    tt = pos[..., X] / PLY + 0.06 * figure
    kk, f = np.floor(tt), tt - np.floor(tt)
    edge = np.minimum(f, 1 - f)
    walnut, ash = np.array((70.0, 42.0, 24.0)), np.array((104.0, 68.0, 36.0))
    colour = np.where((kk % 2 == 0)[..., None], walnut, ash) * (1 + 0.07 * rings + 0.03 * fibres + 0.06 * figure)[..., None]
    colour *= (1 - 0.2 * np.clip(1 - edge / 0.06, 0, 1))[..., None]
    shine = 16 * (1 + 0.05 * figure)
    gloss = 150 + 6 * figure
    height = 0.04 * fibres + 0.06 * rings
    plate = (radius < 0.098) & (np.abs(nrm[..., X]) > 0.7)
    cloud = noise((PH, PW), 30, 1944)
    colour[plate] = (np.array((46.0, 48.0, 52.0)) * (1 + 0.07 * cloud)[..., None])[plate]
    shine[plate], gloss[plate], height[plate] = 24, 120, 0
    for i in range(8):
        a = (i + 0.5) * np.pi / 4
        d = np.hypot(along - 0.068 * np.cos(a), chord - 0.068 * np.sin(a)) / 0.011
        nut = plate & (d < 1)
        colour[plate & (d >= 1) & (d < 1.4)] *= 0.55
        colour[nut] = (78.0, 77.0, 74.0)
        height[nut] = 3 * (0.4 + painters.bump(d[nut]))
    colour[plate & (radius < 0.028)] = (28.0, 28.0, 29.0)
    # the shine is a reflectance
    write_material(FOLDER, M, 'propeller', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims((8 / ((1 + 1.5 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, (3.0, 1.5))
    if os.path.exists(os.path.join(FOLDER, 'propeller.png')):
        os.remove(os.path.join(FOLDER, 'propeller.png'))       # the old cut-out picture, which the new one replaces


def paint_panel():
    """The cockpit's atlas keeps its instruments. Its flat patches are the source's: a light blue that the walls and
    frames wear, a slate around the dials, and an orange plank. Inside, a Pfalz is varnished plywood and grey metal:
    the blues go to a dull ply and a dark grey, the plank loses its orange, and the dials' white comes down a little.
    Done once: an atlas with no blue left is left alone."""
    from PIL import Image
    path = os.path.join(FOLDER, 'panel.jpg')
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    blue = (b > r + 14) & (b >= g)
    if blue.mean() < 0.02:
        return
    lum = a.mean(-1)
    light = blue & (lum > 118)
    out = a.copy()
    out[blue & ~light] = (np.array((58.0, 60.0, 60.0)) / 96.0)[None] * lum[blue & ~light][:, None]      # slate: dark grey metal
    out[light] = (np.array((122.0, 104.0, 78.0)) / 134.0)[None] * lum[light][:, None]                    # light blue: dull ply
    wood = (r > g + 30) & (g > b + 25) & ~blue
    out[wood] = a[wood] * np.array((0.66, 0.70, 0.80))                                                   # the plank, less orange
    white = (lum > 215) & (np.ptp(a, -1) < 22)
    out[white] = a[white] * 0.86                                                                         # dial faces: ivory, not stark
    picture = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    needles(picture)
    picture.save(path, quality=92)


# The atlas's dials are the source's, and good: German faces with their makers' names (pressure, temperature, height,
# the Morell revolution counter, airspeed). They had no needles. Each: its square on the atlas (u from, u to, v from,
# v to), the pivot and the needle's tip as parts of the square, from its top left: at rest, on the scale's first mark.
NEEDLES = (
    ((0.545, 0.735, 0.78, 0.97), (0.50, 0.50), (0.31, 0.74)),       # pressure: at 0
    ((0.301, 0.467, 0.013, 0.179), (0.50, 0.71), (0.24, 0.50)),     # temperature: cold, from its own pivot
    ((0.297, 0.539, 0.723, 0.96), (0.50, 0.50), (0.44, 0.76)),      # height: at 0
    ((0.025, 0.277, 0.444, 0.699), (0.50, 0.50), (0.63, 0.25)),     # revolutions: at the scale's start
    ((0.741, 0.993, 0.752, 1.0), (0.50, 0.50), (0.59, 0.24)),       # airspeed: at the scale's start
)


def needles(picture):
    from PIL import ImageDraw
    wide, tall = picture.size
    draw = ImageDraw.Draw(picture)
    ink = (22, 22, 22)
    for (u0, u1, v0, v1), pivot, tip in NEEDLES:
        x0, y0, w, h = u0 * wide, (1 - v1) * tall, (u1 - u0) * wide, (v1 - v0) * tall
        a = (x0 + pivot[0] * w, y0 + pivot[1] * h)
        b = (x0 + tip[0] * w, y0 + tip[1] * h)
        tail = (a[0] - 0.22 * (b[0] - a[0]), a[1] - 0.22 * (b[1] - a[1]))     # a short counterweight
        draw.line((tail, b), fill=ink, width=max(3, int(w / 90)))
        r = w / 36
        draw.ellipse((a[0] - r, a[1] - r, a[0] + r, a[1] + r), fill=ink)


COWL = M + 'cowl'
CW, CH, CROWS = 1024, 512, 384          # the cowl's sheet: its shell rolled out in the top rows, plain sheet below
COWL_FROM, COWL_LONG, COWL_AXIS = 1.05, 2.55, 0.2
COWL_JOINTS = (1.95, 2.62)              # the panels' joints, round the nose
COWL_LINES = (0.0, 0.52, 1.0)           # and along it, as parts of the half turn from the top: the hinge, the side, the keel


def lay_cowl(obj, fuselage):
    """The nose's shell on a sheet of its own, rolled out about its axis (both sides share it), so that its panels'
    joints and their fasteners can be drawn where they are: on a repeating tile each would come again as a grid. The
    small sheet parts take the plain strip below, and so does every part of another file: the propeller's hub is bare
    metal, and must not take a livery's nose colour."""
    faces = obj.groups.get(COWL, [])
    out = []
    for group in o400.components(obj, faces):
        p = np.array([obj.p[c[0] - 1] for face in group for c in face])
        shell = fuselage and len(group) > 140 and np.ptp(p, axis=0).min() > 0.15     # sheet with a body: a diagonal wire fills a box too, but has few faces
        for face in group:
            uv = []
            for v, _, n in face:
                p = obj.p[v - 1]
                if shell:
                    turn = np.arctan2(abs(p[2]), p[1] - COWL_AXIS) / np.pi
                    xy = ((p[0] - COWL_FROM) / COWL_LONG * CW, turn * CROWS)
                else:
                    xy = (CW * (0.1 + 0.8 * (p[0] % 0.2) / 0.2), CROWS + 24 + (CH - CROWS - 48) * (p[1] % 0.2) / 0.2)
                uv.append((v, obj.texture((round(xy[0] / CW, 6), round(1 - xy[1] / CH, 6))), n))
            out.append(uv)
    obj.groups[COWL] = out


def paint_cowl(name='cowl', paint=(86, 88, 88)):
    cloud = noise((CH, CW), 90, 1930).astype(np.float32)
    colour = np.empty((CH, CW, 3), np.float32)
    colour[:] = np.array((86, 88, 88), np.float32)       # the plain strip stays bare sheet: wires and fittings wear it
    colour[:CROWS] = np.array(paint, np.float32)
    colour *= (1 + 0.025 * cloud)[..., None]
    height = np.zeros((CH, CW), np.float32)
    ys, xs = np.mgrid[0:CROWS, 0:CW]
    x = COWL_FROM + (xs + 0.5) / CW * COWL_LONG
    turn = (ys + 0.5) / CROWS
    round_m = turn * np.pi * 0.4                                  # metres round the shell, near enough
    groove = np.zeros((CROWS, CW), np.float32)
    stud = np.zeros((CROWS, CW), np.float32)
    for at in COWL_JOINTS:
        groove = np.maximum(groove, ridge(np.abs(x - at), 0.003))
        for side in (-0.02, 0.02):
            stud = np.maximum(stud, ridge(np.hypot(x - at - side, (round_m + 0.06) % 0.12 - 0.06), 0.006))
    for line in COWL_LINES:
        d = np.abs(turn - line) * np.pi * 0.4
        groove = np.maximum(groove, ridge(d, 0.003))
        stud = np.maximum(stud, ridge(np.hypot((x + 0.06) % 0.12 - 0.06, d - 0.02), 0.006))
    area = (slice(0, CROWS), slice(0, CW))
    colour[area] *= (1 - 0.18 * groove + 0.10 * stud)[..., None]
    height[area] = -0.5 * groove + 0.5 * stud
    # the shine is a reflectance (carries the finish's old gain of 1.3)
    write_material(FOLDER, M, name, colour, height, np.dstack((np.full((CH, CW), 36.0) * 1.210,) * 3),
                   np.full((CH, CW), 110.0), (1.0, 1.5))


def paint_exhaust():
    n = 256
    cloud = noise((n, n), 40, 1934).astype(np.float32)
    colour = np.empty((n, n, 3), np.float32)
    colour[:] = np.array((50, 49, 50), np.float32)
    colour *= (1 + 0.08 * cloud)[..., None]
    # the shine is a reflectance
    write_material(FOLDER, M, 'exhaust', colour, np.zeros((n, n), np.float32), np.dstack((np.full((n, n), 10.0) * 1.161,) * 3),
                   np.full((n, n), 100.0), (2.0, 1.0))


def paint_jacket():
    """The Mercedes' cylinders and valve gear: blue-black steel jackets, smooth and dull (the Krakow engine)."""
    n = 256
    cloud = noise((n, n), 40, 1936).astype(np.float32)
    colour = np.empty((n, n, 3), np.float32)
    colour[:] = np.array((40, 44, 52), np.float32)
    colour *= (1 + 0.06 * cloud)[..., None]
    # the shine is a reflectance
    write_material(FOLDER, M, 'jacket', colour, np.zeros((n, n), np.float32), np.dstack((np.full((n, n), 22.0) * 1.023,) * 3),
                   np.full((n, n), 110.0), (1.5, 1.25))


def paint_iron():
    """Small fittings, wire ends and hinges: dull dark iron, which the shared steel's glitter is not."""
    n = 256
    cloud = noise((n, n), 30, 1932).astype(np.float32)
    grain = noise((n, n), 2, 1933).astype(np.float32)
    colour = np.empty((n, n, 3), np.float32)
    colour[:] = np.array((62, 63, 64), np.float32)
    colour *= (1 + 0.06 * cloud + 0.03 * grain)[..., None]
    # the shine is a reflectance (carries the finish's old gain of 1.3)
    write_material(FOLDER, M, 'iron', colour, 0.1 * grain, np.dstack((np.full((n, n), 34.0) * 1.274,) * 3),
                   np.full((n, n), 100.0), (1.0, 1.5))


def main():
    objs = {os.path.basename(p): Obj(p) for p in sorted(glob.glob(os.path.join(FOLDER, '*.obj')))}
    section = Section(fuselage_model([objs['pfalz-d3.obj'], objs['tail.obj']]))
    said = []
    for name, obj in objs.items():
        moved = lay_out(obj, name, section)
        if name == 'propeller.obj':
            lay_propeller(obj)
        lay_cowl(obj, name == 'pfalz-d3.obj')                                   # every file: the wings' wires wear the cowl's sheet too
        obj.groups = {k: v for k, v in obj.groups.items() if v}
        obj.write()
        if moved:
            said.append('%d of %s' % (moved, name))
    paint_wings()
    for livery in DOPE:
        paint_wings(livery)
    paint_cowl('cowl-berthold', RED)
    c, h, s, g, cl = paint_hull('berthold')
    # the shine is a reflectance (carries the finish's old gain of 1.3)
    write_material(FOLDER, M, 'hull-berthold', c, h, (np.dstack((np.round((s + 3 * cl) / 2) * 2,) * 3)) *
                       np.expand_dims(1.3 * (8 / ((1 + 2.25 * g / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   g, (1.0, 2.25))
    swaps = {'silver': ('wings',), 'berthold': ('wings', 'hull', 'cowl')}
    for livery, sheets in swaps.items():
        open(os.path.join(FOLDER, livery + '.skin'), 'w').write('# %s\n' % ABOUT[livery] + ''.join(
            'aircraft/pfalz-d3/%s,aircraft/pfalz-d3/%s-%s\n' % (sheet, sheet, livery) for sheet in sheets))
    paint_cowl()
    paint_panel()
    paint_propeller()
    paint_iron()
    paint_jacket()
    paint_exhaust()
    colour, height, shine, gloss, cloud = paint_hull()
    hull_crosses(colour, gloss, section)
    shine[colour.sum(-1) < 120] = 12                    # the cross's black is matt paint: glossed, it fades to brown in the sun
    # the shine is a reflectance (carries the finish's old gain of 1.3)
    write_material(FOLDER, M, 'hull', colour, height, (np.dstack((np.round((shine + 3 * cloud) / 2) * 2,) * 3)) *
                       np.expand_dims(1.3 * (8 / ((1 + 2.25 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss,
                   (1.0, 2.25))
    print(('faces laid out: ' + ', '.join(said)) if said else 'the skins wear their own')


if __name__ == '__main__':
    main()
