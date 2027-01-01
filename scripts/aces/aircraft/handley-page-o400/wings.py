#!/usr/bin/env python3
"""
Gives the Handley Page O/400's wings and tail a skin of their own, wings, at 4096.

They wore the Vimy's sheet at some 48 texels to the metre, which blurred, and its roundels' edges were ragged. Their
faces are laid out by where they are, SCALE texels to the metre, each surface seen from above or from below, the left
and right halves on one chart, mirrored; the fins and the rudders from abeam. The paint is drawn in metres: doped
linen over the ribs, their tapes, the spars, the roundels above the upper wing and under the lower, and the rudders'
stripes.

    wings.py

Run it after wartime.py and finishes.py, and acocclusion.py after it. Run with Python's -I; needs numpy, scipy and
Pillow, and the sources (ACES_SOURCES). Run it again and nothing moves.
"""
import glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wartime, finishes
from wartime import Obj, FOLDER, M, ridge, BLUE, WHITE, RED
from finishes import SKIN, named, take
from acmaps import noise, write_material

WINGS = M + 'wings'
SIZE = 4096
SCALE = 260.0
G = 8
FLYING = ('aile', 'profondeur', 'derive', 'direction')

# Each chart of a surface seen from above or below: its row's top, its height, where it begins across the picture, and
# the station that its lower edge is at.
UPPER, LOWER, TAIL = int(3.67 * SCALE), int(3.14 * SCALE), int(1.82 * SCALE)
ROWS = np.concatenate(([G], G + np.cumsum([UPPER + G, UPPER + G, LOWER + G, LOWER + G])))
FLAT = {
    'upper-top': (ROWS[0], UPPER, G, 2.25), 'upper-under': (ROWS[1], UPPER, G, 2.25),
    'lower-top': (ROWS[2], LOWER, G, 2.78), 'lower-under': (ROWS[3], LOWER, G, 2.78),
    'high-top': (ROWS[4], TAIL, G, -8.70), 'high-under': (ROWS[4], TAIL, G + 800, -8.70),
    'low-top': (ROWS[4], TAIL, G + 1600, -8.70), 'low-under': (ROWS[4], TAIL, G + 2400, -8.70),
}
# The fins' and the rudders', seen from abeam, beside the lower wing's: their left edge, their row, and their station.
SIDE = {'rudder': (2900, 2, -9.25), 'fin': (3400, 2, -8.72)}
RIBS = {'upper': (0.33, 0.0), 'lower': (0.33, 0.71), 'high': (0.25, 0.0), 'low': (0.25, 0.0)}
ROUNDELS = {'upper-top': (7.0, 4.37, 1.0), 'lower-under': (6.0, 4.35, 0.85)}       # out, along, radius


def chart_of(parts, p, n):
    x, up, left = p.mean(0)
    face = '-top' if n[1] >= 0 else '-under'
    if x > 0:
        return ('upper' if up > 0.5 else 'lower') + face
    if named(parts, 'direction'):
        return 'rudder'
    if abs(n[2]) > 0.7:
        return 'fin'
    return ('high' if up > 0.7 else 'low') + face


def place(chart, p):
    if chart in SIDE:
        x0, row, station = SIDE[chart]
        bottom = FLAT['lower-top'][0] + FLAT['lower-top'][1] if row == 2 else 0
        return x0 + (p[0] - station) * SCALE, bottom - (p[1] + 0.6) * SCALE
    top, height, x0, station = FLAT[chart]
    return x0 + abs(p[2]) * SCALE, top + height - (p[0] - station) * SCALE


def lay_out(obj, at):
    """Takes the flying surfaces' faces from the skin, and lays every face of wings out."""
    out = obj.groups.setdefault(WINGS, [])
    # the ailerons' horns stand on them, and wore texels that both ailerons share: spruce, as the struts
    horns = take(obj, at, lambda parts, p, n: {'aileronD', 'aileronG'} <= parts and abs(n[1]) < 0.5
                 and np.ptp(p[:, 1]) > 0.02)
    finishes.lay_rods(obj, horns, finishes.SPRUCE)
    taken = take(obj, at, lambda parts, p, n: any(named(parts, f) for f in FLYING) and not named(parts, 'cables'))
    for face in taken:
        p = np.array([obj.p[c[0] - 1] for c in face])
        chart = chart_of(finishes.part_of(at, [obj.t[c[1] - 1] for c in face]), p, obj.facing(face))
        x, y = place(chart, p[0])
        out.append([(v, obj.texture((round(x / SIZE, 6), round(1 - y / SIZE, 6))), n) for v, t, n in face])
    # every face, again, by the chart that its first corner is in
    for face in out:
        p = np.round(np.array([obj.p[c[0] - 1] for c in face]), 6)
        at_ = obj.t[face[0][1] - 1]
        chart = chart_at(at_[0] * SIZE, (1 - at_[1]) * SIZE)
        for i, (v, t, n) in enumerate(face):
            x, y = place(chart, p[i])
            assert -1 <= x <= SIZE + 1 and -1 <= y <= SIZE + 1, (chart, p[i], x, y)
            face[i] = (v, obj.texture((round(x / SIZE, 6), round(1 - y / SIZE, 6))), n)
    return len(taken) + len(horns)


def chart_at(x, y):
    """The chart that a texel is in, or is nearest."""
    boxes = {}
    top = FLAT['lower-top'][0]
    for name, (x0, row, station) in SIDE.items():
        boxes[name] = (x0 - 40, x0 + 480, top, top + LOWER)
    for name, (top, height, x0, station) in FLAT.items():
        tail = name.startswith(('high', 'low-'))
        boxes[name] = (x0, x0 + (800 - G if tail else SIDE['rudder'][0] - 60 if name.startswith('lower') else SIZE),
                       top, top + height)
    away = lambda b: max(b[0] - x, x - b[1], b[2] - y, y - b[3], 0)
    best = min(boxes, key=lambda name: away(boxes[name]))
    assert away(boxes[best]) < G / 2, (x, y)
    return best


def rings(c, out, along, centre, m, cloud, mottle):
    x, y, r = centre
    d = np.hypot(out - x, along - y)
    for radius, paint in ((r, BLUE), (r * 0.62, WHITE), (r * 0.30, RED)):
        cover = np.clip((radius - d) / (1.5 * m), 0, 1)[..., None]
        worn = (0.74 if paint is WHITE else 1.0) * (0.92 + 0.05 * cloud + 0.03 * mottle)
        c = c * (1 - cover) + np.array(paint, np.float32) * worn[..., None] * cover
    return c


def paint():
    seed = 1916
    cloud = noise((SIZE, SIZE), 70, seed).astype(np.float32)
    mottle = noise((SIZE, SIZE), 16, seed + 1).astype(np.float32)
    linen = np.array((67.0, 64.0, 50.0), np.float32)                              # PC10, as the hull wears it
    tone = 1 + 0.045 * cloud + 0.03 * mottle
    colour = linen[None, None] * tone[..., None]
    height = np.zeros((SIZE, SIZE), np.float32)
    shine = 25 + 2.5 * cloud
    gloss = np.full((SIZE, SIZE), 72, np.float32)
    m = 1.0 / SCALE

    for name, (top, tall, x0, station) in FLAT.items():
        wide = 800 if name.startswith(('high', 'low-')) else SIZE - x0
        area = (slice(top - G // 2, top + tall + G // 2), slice(max(0, x0 - G // 2), min(SIZE, x0 + wide - G // 2)))
        ys, xs = np.mgrid[area[0], area[1]]
        out = ((xs - x0 + 0.5) * m).astype(np.float32)
        along = (station + (top + tall - ys - 0.5) * m).astype(np.float32)
        spacing, offset = RIBS[name.split('-')[0]]
        d = np.abs((out - offset + spacing / 2) % spacing - spacing / 2)
        wing = name.startswith(('upper', 'lower'))
        nose = np.clip((5.86 - along) / 0.35, 0.3, 1) if wing else np.clip((-6.98 - along) / 0.2, 0.3, 1)
        z = 1.9 * ridge(d, 0.021) * nose
        c = colour[area] * (1 + 0.03 * ridge(d, 0.019) * nose)[..., None]          # the tapes over the ribs
        for spar in ((5.25, 3.75) if wing else (-7.45,)):
            z += 0.5 * ridge(along - spar, 0.03)
        if name.endswith('under'):         # in the shade its clouding reads as blotches: less of it
            c = 0.93 * (0.6 * linen[None, None] * (1 + 0.03 * ridge(d, 0.019) * nose)[..., None] + 0.4 * c)
        if name in ROUNDELS:
            c = rings(c, out, along, ROUNDELS[name], m, cloud[area], mottle[area])
            x, y, r = ROUNDELS[name]
            gloss[area] = np.where(np.hypot(out - x, along - y) < r, 80, gloss[area])
        colour[area], height[area] = c, z

    for name, (x0, row, station) in SIDE.items():
        bottom = FLAT['lower-top'][0] + LOWER
        area = (slice(bottom - LOWER, bottom + G // 2), slice(x0 - 40, x0 + 480))
        ys, xs = np.mgrid[area[0], area[1]]
        along = (station + (xs - x0 + 0.5) * m).astype(np.float32)
        up = ((bottom - ys - 0.5) * m - 0.6).astype(np.float32)
        d = np.abs((up + 0.125) % 0.25 - 0.125)
        z = 0.25 * ridge(d, 0.021)         # upright in the sun, a rib shows far more than a wing's does
        c = colour[area] * (1 + 0.015 * ridge(d, 0.019))[..., None]
        if name == 'rudder':
            for a, b, rgb in ((-8.20, -7.0, BLUE), (-8.70, -8.20, WHITE), (-9.6, -8.70, RED)):
                cover = np.clip(np.minimum(along - a, b - along) / (1.5 * m), 0, 1)[..., None]
                worn = (0.74 if rgb is WHITE else 1.0) * (0.92 + 0.05 * cloud[area] + 0.03 * mottle[area])
                c = c * (1 - cover) + np.array(rgb, np.float32) * worn[..., None] * cover
            gloss[area] = 80
        colour[area], height[area] = c, z

    shine = np.round(shine / 2) * 2
    shine = shine * (8 / ((1 + 3.25 * gloss / 255) ** 4 + 2)) ** (1 / 2.2)        # a reflectance
    write_material(FOLDER, M, 'wings', colour, height, np.dstack((shine,) * 3), gloss, (1.5, 3.25))
    with open(os.path.join(FOLDER, 'wings.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %swings\n\troughness 1.5\n\tspecularity 3.25\n\tnormalmap %swings_norm\n'
                '\tspecularmap %swings_spec\n}\n' % (M, M, M))


def main():
    at = wartime.parts_at()
    said = []
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        if path.endswith(('-gun.obj', '-post.obj')):
            continue
        obj = Obj(path)
        if not obj.groups.get(SKIN) and not obj.groups.get(WINGS):
            continue
        moved = lay_out(obj, at)
        obj.groups = {k: v for k, v in obj.groups.items() if v}
        obj.write()
        if moved:
            said.append('%d of %s' % (moved, os.path.basename(path)))
    paint()
    print(('faces to wings: ' + ', '.join(said)) if said else 'the wings wear their own')


if __name__ == '__main__':
    main()
