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

SCRIPTS = finishes.SCRIPTS


def borrowed(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, 'aircraft', *path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gotha = borrowed('gotha_repaint', 'gotha-g5', 'repaint.py')      # its cross patee
ridge = o400.wartime.ridge

WINGS, HULL = M + 'wings', M + 'hull'
WW, WH, SCALE = 4096, 2560, 400.0               # the wings' sheet, and its texels to the metre
HW, HH, HSCALE = 2048, 1024, 340.0              # the hull's
G = 8                                           # the gap between charts

# Each chart of a surface seen from above or below: its top, its height, its left, and the station at its lower edge.
UPPER, LOWER, TAIL = int(1.70 * SCALE), int(1.20 * SCALE), int(1.06 * SCALE)
ROWS = np.concatenate(([G], G + np.cumsum([UPPER + G, UPPER + G, LOWER + G, LOWER + G])))
LEFT = G
FLAT = {
    'upper-top': (ROWS[0], UPPER, LEFT, 0.80), 'upper-under': (ROWS[1], UPPER, LEFT, 0.80),
    'lower-top': (ROWS[2], LOWER, LEFT, 0.88), 'lower-under': (ROWS[3], LOWER, LEFT, 0.88),
    'tail-top': (G, TAIL, 2000, -3.22), 'tail-under': (G, TAIL, 2000 + int(1.34 * SCALE) + G, -3.22),
}
SIDE = {'rudder': (2000, G + TAIL + G, -3.56, 0.28)}     # its left, its top, and the station and height of its corner
RUDDER = (int(1.10 * SCALE), int(1.02 * SCALE))

RIBS = {'upper': (0.278, 0.0), 'lower': (0.278, 0.139), 'tail': (0.22, 0.0)}
LOZ_TOP = [(112, 98, 66), (50, 64, 78), (62, 50, 66), (74, 38, 32), (38, 44, 38)]
LOZ_UNDER = [(132, 122, 94), (82, 98, 112), (88, 76, 90), (100, 66, 58), (64, 72, 64)]
HEX = 0.27                                       # a hexagon across its flats, in metres
BLACK, WHITE = np.array((26, 24, 24), np.float32), np.array((214, 212, 204), np.float32)
CROSSES = {'upper-top': (3.30, 1.65, 0.95), 'lower-under': (2.35, 1.48, 0.80)}      # out, along, size
RUDDER_CROSS = (-3.00, 0.80, 0.62)               # along, up, size

# the hull: the fuselage's chart, its left, top and the station of its nose-less end; the silver-grey
HULL_X0, HULL_TOP, HULL_START = G, G, -2.82
SILVER = np.array((76, 79, 78), np.float32)
HULL_CROSS = -0.13                               # along, on each side; the size
HULL_CROSS_SIZE = 0.58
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
        self.x, self.rows = np.array(xs), np.array(rows)

    def at(self, x):
        top, bottom, half = (np.interp(x, self.x, self.rows[:, i]) for i in range(3))
        return (top + bottom) / 2, max((top - bottom) / 2, 0.05), max(half, 0.05)

    def arc(self, x, y, z):
        """The distance from the top, round the section, of a point."""
        yc, b, a = self.at(x)
        theta = np.arctan2(abs(z) / a, (y - yc) / b)
        half = np.pi * (3 * (a + b) - np.sqrt((3 * a + b) * (a + 3 * b))) / 2
        return theta / np.pi * half

    def quarter(self, x):
        yc, b, a = self.at(x)
        return np.pi * (3 * (a + b) - np.sqrt((3 * a + b) * (a + 3 * b))) / 4


def wing_chart(parts, p, n):
    top = '-top' if n[1] >= 0 else '-under'
    return parts + top


def place(chart, p):
    if chart == 'rudder':
        x0, top, station, base = SIDE['rudder']
        return x0 + (p[0] - station) * SCALE, top + RUDDER[1] - (p[1] - base) * SCALE
    top, height, x0, station = FLAT[chart]
    return x0 + abs(p[2]) * SCALE, top + height - (p[0] - station) * SCALE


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
                put(obj, HULL, face, [(HULL_X0 + (-1.0 - HULL_START) * HSCALE, HULL_TOP + 0.5 * HSCALE)] * len(q), (HW, HH))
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


def hexagons(out, along, colours, seed):
    """Lozenge where each texel is at (out, along) metres: pointed hexagons, no two that touch of one colour, each a
    little off its colour as a brush leaves it, and a faint seam between."""
    side = HEX / np.sqrt(3)
    px, py = out / side, along / side
    q = np.sqrt(3) / 3 * px - py / 3
    r = 2 / 3 * py
    s = -q - r
    rq, rr, rs = np.round(q), np.round(r), np.round(s)
    dq, dr, ds = np.abs(rq - q), np.abs(rr - r), np.abs(rs - s)
    fix_q = (dq > dr) & (dq > ds)
    fix_r = ~fix_q & (dr > ds)
    rq = np.where(fix_q, -rr - rs, rq).astype(np.int64)
    rr = np.where(fix_r, -rq - rs, rr).astype(np.int64)
    which = (rq + 2 * rr) % 5
    shade = ((rq * 73856093 + seed) ^ (rr * 19349663)) % 1024 / 1023.0
    rgb = np.array(colours, np.float32)[which] * (0.94 + 0.12 * shade)[..., None].astype(np.float32)
    return ndimage.gaussian_filter(rgb, (0.9, 0.9, 0))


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


def paint_wings():
    cloud = noise((WH, WW), 70, 1917).astype(np.float32)
    mottle = noise((WH, WW), 14, 1918).astype(np.float32)
    weave = noise((WH, WW), 1.1, 1919).astype(np.float32)
    colour = np.empty((WH, WW, 3), np.float32)
    colour[:] = np.array((120, 116, 104), np.float32)
    height = np.zeros((WH, WW), np.float32)
    shine = np.full((WH, WW), 30, np.float32)
    gloss = np.full((WH, WW), 74, np.float32)
    m = 1.0 / SCALE
    for name, (top, tall, x0, station) in FLAT.items():
        wide = int((1.34 if name.startswith('tail') else 4.72) * SCALE)
        area = (slice(top - G // 2, top + tall + G // 2), slice(max(0, x0 - G // 2), min(WW, x0 + wide + G // 2)))
        ys, xs = np.mgrid[area[0], area[1]]
        out = ((xs - x0 + 0.5) * m).astype(np.float32)
        along = (station + (top + tall - ys - 0.5) * m).astype(np.float32)
        palette = LOZ_UNDER if name.endswith('under') else LOZ_TOP
        c = hexagons(out, along, palette, len(name))
        c *= (1 + 0.035 * cloud[area] + 0.02 * mottle[area] + 0.012 * weave[area])[..., None]
        spacing, offset = RIBS[name.split('-')[0]]
        d = np.abs((out - offset + spacing / 2) % spacing - spacing / 2)
        z = 1.5 * ridge(d, 0.020)
        c *= (1 - 0.04 * ridge(d, 0.016))[..., None]                       # a tape over each rib, a little paler in grain
        z += 0.12 * weave[area]
        colour[area], height[area] = c, z
        if name in CROSSES:
            o, a, size = CROSSES[name]
            cx, cy = x0 + o * SCALE, top + tall - (a - station) * SCALE
            stamp(colour, gloss, (cx, cy), size, SCALE)
    # the rudder: white, with its cross; its ribs across
    x0, top, station, base = SIDE['rudder']
    area = (slice(top - G // 2, top + RUDDER[1] + G // 2), slice(x0 - G // 2, x0 + RUDDER[0] + G // 2))
    ys, xs = np.mgrid[area[0], area[1]]
    along = (station + (xs - x0 + 0.5) * m).astype(np.float32)
    up = (base + (top + RUDDER[1] - ys - 0.5) * m).astype(np.float32)
    c = np.array((206, 204, 194), np.float32)[None, None] * (1 + 0.04 * cloud[area] + 0.02 * mottle[area])[..., None]
    d = np.abs((up + 0.11) % 0.22 - 0.11)
    z = 1.3 * ridge(d, 0.020) + 0.12 * weave[area]
    c = c * (1 - 0.04 * ridge(d, 0.016))[..., None]
    colour[area], height[area] = c, z
    cx, cy = x0 + (RUDDER_CROSS[0] - station) * SCALE, top + RUDDER[1] - (RUDDER_CROSS[1] - base) * SCALE
    stamp(colour, gloss, (cx, cy), RUDDER_CROSS[2], SCALE, edge=WHITE)
    shine = np.round((shine + 2.5 * cloud) / 2) * 2
    write_material(FOLDER, M, 'wings', colour, height, np.dstack((shine,) * 3), gloss, (1.5, 1.0, 3.25))


def paint_hull():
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
    base = SILVER[None, None] * (1 + 0.03 * cloud[rows, G // 2:HW] + 0.018 * mottle[rows, G // 2:HW]
                                 + 0.02 * streak[rows, G // 2:HW])[..., None]
    # the veneer's strips, laid on at a slant, show faintly through the paint; the halves' joints, along the top and
    # the bottom, are taped
    strip = np.abs((x * 0.8 + s * 1.2) % 0.09 - 0.045) / 0.045
    base *= (1 - 0.012 * ridge(1 - strip, 0.12))[..., None]
    z = 0.2 * ridge(1 - strip, 0.12)
    top = ridge(s, 0.012)
    base *= (1 + 0.05 * top)[..., None]
    z += 0.6 * top
    colour[rows, G // 2:HW], height[rows, G // 2:HW] = base, z
    # the wheel covers: doped fabric in the same grey
    top0, side = COVERS[1], int(COVERS[2] * HSCALE)
    covers = (slice(top0, top0 + side), slice(COVERS[0], COVERS[0] + side))
    colour[covers] = SILVER[None, None] * (1 + 0.04 * cloud[covers] + 0.02 * mottle[covers])[..., None]
    return colour, height, shine, gloss, cloud


def hull_crosses(colour, gloss, section):
    for sign in (1,):
        s = section.quarter(HULL_CROSS)
        cx, cy = HULL_X0 + (HULL_CROSS - HULL_START) * HSCALE, HULL_TOP + s * HSCALE
        stamp(colour, gloss, (cx, cy), HULL_CROSS_SIZE, HSCALE)


def paint_cowl():
    n = 512
    cloud = noise((n, n), 40, 1930).astype(np.float32)
    streak = noise((n, n), 3, 1931).astype(np.float32)
    colour = np.empty((n, n, 3), np.float32)
    colour[:] = np.array((86, 88, 88), np.float32)
    colour *= (1 + 0.05 * cloud + 0.03 * streak)[..., None]
    height = 0.25 * streak
    write_material(FOLDER, M, 'cowl', colour, height, np.dstack((np.full((n, n), 42.0),) * 3), np.full((n, n), 120.0),
                   (1.0, 1.3, 2.0))


def main():
    objs = {os.path.basename(p): Obj(p) for p in sorted(glob.glob(os.path.join(FOLDER, '*.obj')))}
    section = Section(fuselage_model([objs['pfalz-d3.obj'], objs['tail.obj']]))
    said = []
    for name, obj in objs.items():
        moved = lay_out(obj, name, section)
        obj.groups = {k: v for k, v in obj.groups.items() if v}
        obj.write()
        if moved:
            said.append('%d of %s' % (moved, name))
    paint_wings()
    paint_cowl()
    colour, height, shine, gloss, cloud = paint_hull()
    hull_crosses(colour, gloss, section)
    write_material(FOLDER, M, 'hull', colour, height, np.dstack((np.round((shine + 3 * cloud) / 2) * 2,) * 3), gloss,
                   (1.0, 1.3, 2.25))
    print(('faces laid out: ' + ', '.join(said)) if said else 'the skins wear their own')


if __name__ == '__main__':
    main()
