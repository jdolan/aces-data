"""Gives each of the SVA's ailerons the skin that the model left in its wing.

FlightGear's model has a few triangles of each aileron's skin in the wing's object: a strip of the underside 46 cm
long just behind the hinge, and on the right aileron three of the top's by the tip. acparts.py lifts an aileron out
by its object, so they stayed in wing-left.obj and wing-right.obj, where they stand still while the aileron turns,
and the aileron has a hole where each belongs.

This moves them: the faces of each wing that lie wholly behind its aileron's hinge, between the aileron's ends, and
look up or down, as a skin does and a rib does not. They go into the aileron's OBJ, with the faces of their material,
their vertexes at its end, and out of the wing's. Run again, it finds none and changes nothing. achinge.py comes after
it, which rounds the aileron's leading edge, and reads these as the skin that they are.

It also mends the paint at two corners of each aileron: where its leading edge steps, 2.39 m and 4.18 m out. The
model gives each of those corners two texture coordinates, top and underside: the one that the rest of the skin
agrees with, and a stray one, 4 cm and 17 cm along the span from it. Fourteen triangles wear the stray one, of up to
215 square centimetres, and the paint over them is sheared or drawn out: on the left aileron's top by the tip a sliver
of the sheet 2 texels wide lay over a wedge 19 cm long. A face whose paint lies far from its surface's usual, and
near it with another of the coordinates that its corner's place has, takes that one. This is done before achinge.py
and never after, as the round's paint is drawn out on purpose.

The normal map was made through the stray coordinates, so where those triangles now lie on the sheet it has the
ribs drawn askew and rows of dashes down what was the edge of the painted part. It is made smooth in those eight
patches (PATCHES): the wing's ribs run straight up the sheet there, and each column of a patch runs from the row
above it to the row below. A patch that is smooth already is left, and the map is not written again.

Run from scripts/aces: python3 -I -B aircraft/ansaldo-sva5/ailerons.py
"""
import collections
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))

import achinge  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools', 'aircraftfu', 'convert'))
import acjson  # noqa: E402

MODEL = os.path.join(acjson.AIRCRAFT, 'ansaldo-sva5')
BEHIND = 0.001      # a face behind the hinge has no corner farther before it than this, in metres
WITHIN = 0.01       # and none nearer an end of the aileron than this
SKIN = 0.7          # and looks this much up or down
REACH = 0.15        # and lies no farther above or below the hinge than this
LARGE = 2e-5        # the paint is mended in skin of at least this area, in square metres
NEAR = 0.15         # where another coordinate brings a face's paint within this much of its surface's usual
TWICE = 2           # and the one that it has is this many times as far from it
# where the faces that wore the stray coordinates lie on the sheet, as the (u, v) of two corners: by the tip and by
# the step inboard, of the left aileron's top, the right's top, the right's underside and the left's
PATCHES = (((0.0386, 0.5281), (0.0422, 0.5404)), ((0.5568, 0.5281), (0.5604, 0.5404)),
           ((0.0386, 0.3963), (0.0422, 0.4087)), ((0.5568, 0.3963), (0.5604, 0.4087)),
           ((0.1376, 0.5319), (0.1521, 0.5404)), ((0.4469, 0.5319), (0.4614, 0.5404)),
           ((0.1376, 0.3967), (0.1522, 0.4087)), ((0.4469, 0.3967), (0.4614, 0.4087)))
MARGIN = 4          # a patch reaches this many texels beyond its corners
BAND = 4            # and is drawn from this many rows above it and below it
ROUGH = 12          # a patch within this much of smooth, of 255, is smooth already


def move(side):
    parts = {p['name']: p for p in acjson.read_flat(os.path.join(MODEL, 'aircraft.json'))}
    part = parts['aileron-' + side]
    wing_path, aileron_path = os.path.join(MODEL, 'wing-%s.obj' % side), os.path.join(MODEL, part['model'])
    lines, points, colours, coords, normals, faces = achinge.read(wing_path)
    mine = achinge.read(aileron_path)

    # The hinge's frame, as aircraft.json has it: along it, from the aileron forward to it, and up.
    pivot, axis = achinge.obj(part['pivot']), achinge.unit(achinge.obj(part['axis']))
    used = sorted({c[0] for f in mine[5] for c in f.corners})
    toward = pivot - mine[1][used].mean(0)
    ahead = achinge.unit(toward - (toward @ axis) * axis)
    up = np.cross(ahead, axis)
    span = (mine[1][used] - pivot) @ axis

    found = []
    for face in faces:
        p = points[[c[0] for c in face.corners]] - pivot
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(n) < 1e-10:
            continue
        if ((p @ ahead).max() < BEHIND and (p @ axis).min() > span.min() + WITHIN
                and (p @ axis).max() < span.max() - WITHIN and np.abs(p @ up).max() < REACH
                and abs(achinge.unit(n) @ up) > SKIN):
            found.append(face)
    if not found:
        print('wing-%s.obj: no skin of the aileron\'s in it' % side)
        return

    # To the aileron: each corner's vertex, coordinate and normal anew, and the faces under their material.
    counts = [len(mine[1]), len(mine[3]), len(mine[4])]
    out = {'v': [], 'vt': [], 'vn': []}
    took = [{}, {}, {}]

    def index(kind, which, i, text):
        if i not in took[which]:
            out[kind].append(text)
            took[which][i] = counts[which] + len(took[which])
        return took[which][i] + 1

    moved = []
    for face in found:
        corners = []
        for v, t, n in face.corners:
            corners.append('%d/%d/%d' % (
                index('v', 0, v, ('v %.5f %.5f %.5f %s' % (*points[v], colours[v])).rstrip()),
                index('vt', 1, t, 'vt %.5f %.5f' % tuple(coords[t])),
                index('vn', 2, n, 'vn %.5f %.5f %.5f' % tuple(normals[n]))))
        moved.append((face.material, 'f ' + ' '.join(corners)))
    # the faces after the last of their material's, so that they are drawn with them; the vertexes at the end
    last = {face.material: face.line for face in mine[5]}
    kept = []
    for n, line in enumerate(mine[0]):
        kept.append(line)
        kept += [f for m, f in moved if last.get(m) == n]
    for material in sorted({m for m, _ in moved if m not in last}):
        kept += ['usemtl ' + material] + [f for m, f in moved if m == material]
    with open(aileron_path, 'w') as f:
        f.write('\n'.join(kept + out['v'] + out['vt'] + out['vn']) + '\n')
    gone = {face.line for face in found}
    with open(wing_path, 'w') as f:
        f.write('\n'.join(line for n, line in enumerate(lines) if n not in gone) + '\n')
    print('wing-%s.obj: %d faces of the aileron\'s skin moved to %s' % (side, len(found), part['model']))


def paint(p, t):
    """How a triangle's paint lies on it: its texture coordinates' change a metre, along each axis."""
    return np.array([t[1] - t[0], t[2] - t[0]]).T @ np.linalg.pinv(np.array([p[1] - p[0], p[2] - p[0]]).T)


def mend(side):
    path = os.path.join(MODEL, 'aileron-%s.obj' % side)
    lines, points, _, coords, _, faces = achinge.read(path)
    if achinge.MARK in lines[:3]:
        print('aileron-%s.obj: its leading edge is round already, its paint is left as it is' % side)
        return
    place = lambda v: tuple(np.round(points[v], 4))
    held = collections.defaultdict(set)         # the coordinates that each place has, on the top and on the underside
    skin = [[], []]                             # the skin's faces, of the underside and of the top
    for face in faces:
        p = points[[c[0] for c in face.corners]]
        normal = np.cross(p[1] - p[0], p[2] - p[0])
        area = np.linalg.norm(normal) / 2
        if area < LARGE or abs(normal[1]) < SKIN * 2 * area:
            continue
        up = int(normal[1] > 0)
        skin[up].append((area, face, p, paint(p, coords[[c[1] for c in face.corners]])))
        for v, t, _ in face.corners:
            held[up, place(v)].add(t)
    mended = 0
    for up in (0, 1):
        # the surface's usual: the middle one of its larger faces
        larger = sorted(skin[up], key=lambda f: -f[0])[:max(len(skin[up]) // 2, 1)]
        usual = np.median([f[3] for f in larger], axis=0)
        off = lambda lay: np.linalg.norm(lay - usual) / np.linalg.norm(usual)
        for _, face, p, lay in skin[up]:
            corners = [list(c) for c in face.corners]
            best = None
            for k in range(3):
                for other in held[up, place(corners[k][0])] - {corners[k][1]}:
                    t = [c[1] for c in corners]
                    t[k] = other
                    far = off(paint(p, coords[t]))
                    if best is None or far < best[0]:
                        best = (far, k, other)
            if best and best[0] < NEAR and off(lay) > TWICE * best[0]:
                corners[best[1]][1] = best[2]
                lines[face.line] = 'f ' + ' '.join('%d/%d/%d' % (i + 1, t + 1, j + 1) for i, t, j in corners)
                mended += 1
    if mended:
        with open(path, 'w') as f:
            f.write('\n'.join(lines) + '\n')
    print('aileron-%s.obj: %s' % (side, '%d faces\' paint mended' % mended if mended else 'its paint lies as it should'))


def smooth():
    path = os.path.join(MODEL, 'texture_norm.jpg')
    sheet = np.asarray(Image.open(path).convert('RGB'), np.float64).copy()
    height, width = sheet.shape[:2]
    changed = 0
    for (u0, v0), (u1, v1) in PATCHES:
        x0, x1 = int(u0 * width) - MARGIN, int(np.ceil(u1 * width)) + MARGIN
        y0, y1 = int((1 - v1) * height) - MARGIN, int(np.ceil((1 - v0) * height)) + MARGIN
        above, below = sheet[y0 - BAND:y0, x0:x1].mean(0), sheet[y1:y1 + BAND, x0:x1].mean(0)
        t = ((np.arange(y0, y1) - y0 + 0.5) / (y1 - y0))[:, None, None]
        even = above[None] * (1 - t) + below[None] * t
        if np.abs(sheet[y0:y1, x0:x1] - even).max() > ROUGH:
            sheet[y0:y1, x0:x1] = even
            changed += 1
    if changed:
        Image.fromarray(np.clip(sheet, 0, 255).round().astype(np.uint8)).save(path, quality=92)
    print('texture_norm.jpg: %s' % ('%d patches made smooth' % changed if changed else 'its patches are smooth'))


if __name__ == '__main__':
    for side in ('left', 'right'):
        move(side)
        mend(side)
    smooth()
