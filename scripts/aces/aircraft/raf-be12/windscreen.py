#!/usr/bin/env python3
"""
The B.E.12's pilot's view, in the shipped OBJ (Jay, 26 December).

    windscreen.py

- the ring sight's card that stood alone under the top wing, fixed to nothing: taken off
- the windscreen, a pointed hood of flat panes in a five-cornered frame: its frame a round tube bent to an arch,
  and its glass drawn from the arch down to the decking in one curve

Run it after the other steps and before acocclusion.py: run again it changes nothing. Run with Python's -I; needs
numpy, and what acleather.py and aclewis.py need.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from aclewis import emit, write
from rewood import read_obj

PATH = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'raf-be12', 'raf-be12.obj')
GLASS, FRAME, CARD = 'aircraft/raf-be12/glass_cce6f2', 'aircraft/common/casting', 'aircraft/raf-be12/ringsight'

X = 1.415                                   # the arch's place along the nose
HALF, FOOT, CROWN = 0.248, 0.318, 0.594     # its half width at the feet, and the heights of its feet and crown
BEND = ((0.80, 0.55), (0.45, 1.0))          # half the arch's two control points, in HALF and its height
# the glass's foot on the decking, one half from the arch's foot to the middle, seen from above: (x, left)
SHEER = ((X, HALF), (1.49, 0.17), (1.69, 0.10), (1.69, 0.0))
TUBE, SIDES, STEPS, ROWS = 0.0062, 8, 16, 5


def unit(a):
    return a / max(np.linalg.norm(a), 1e-12)


def bezier(p, t):
    t = np.asarray(t)[:, None]
    p = np.array(p, float)
    return (1 - t) ** 3 * p[0] + 3 * t * (1 - t) ** 2 * p[1] + 3 * t * t * (1 - t) * p[2] + t ** 3 * p[3]


def even(points, n):
    """n + 1 points at equal steps along a line."""
    d = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    at = np.linspace(0, d[-1], n + 1)
    return np.stack([np.interp(at, d, points[:, k]) for k in range(points.shape[1])], axis=1)


def mirrored(half):
    """A half from the left foot to the middle, and on to the right foot: the third coordinate is to the left."""
    return np.concatenate([half, half[-2::-1] * (1, 1, -1)])


def main():
    body, rest = read_obj(PATH)
    lines = body + rest
    v = np.array([[float(a) for a in s.split()[1:4]] for s in lines if s.startswith('v ')])
    faces, material = [], None
    for i, s in enumerate(lines):
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f '):
            faces.append((material, i, [int(c.split('/')[0]) - 1 for c in s.split()[1:]]))

    def within(ids, x, y, z):
        p = v[ids]
        return (p[:, 0].min() > x[0] and p[:, 0].max() < x[1] and p[:, 1].min() > y[0] and p[:, 1].max() < y[1]
                and np.abs(p[:, 2]).max() < z)

    card = [i for m, i, ids in faces if m == CARD]
    frame = [i for m, i, ids in faces if m == FRAME and within(ids, (1.39, 1.45), (0.29, 0.62), 0.29)]
    glass = [i for m, i, ids in faces if m == GLASS]
    height = CROWN - FOOT
    half = bezier(((0, FOOT, HALF), (0, FOOT + BEND[0][1] * height, BEND[0][0] * HALF),
                   (0, FOOT + BEND[1][1] * height, BEND[1][0] * HALF), (0, CROWN, 0)), np.linspace(0, 1, 200))
    half[:, 0] = X
    arch = mirrored(even(half, STEPS))
    frame_faces = (len(arch) - 1) * SIDES * 2 + SIDES * 2
    if not card and len(frame) == frame_faces:
        print('the windscreen is rounded')
        return
    if len(frame) != 28 or len(glass) != 20:
        raise SystemExit('raf-be12: %d faces of frame and %d of glass, not the source\'s 28 and 20' %
                         (len(frame), len(glass)))

    # the decking's height under a point, which the glass stands on
    skin = []
    for m, i, ids in faces:
        if m not in (GLASS, FRAME, CARD) and m != 'aircraft/common/lewis':
            skin += [v[[ids[0], ids[k], ids[k + 1]]] for k in range(1, len(ids) - 1)]
    a, b, c = (np.array(skin)[:, k] for k in range(3))
    d = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2])
    good = np.abs(d) > 1e-12
    d = np.where(good, d, 1.0)

    def deck(x, z):
        l1 = ((b[:, 2] - c[:, 2]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (z - c[:, 2])) / d
        l2 = ((c[:, 2] - a[:, 2]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (z - c[:, 2])) / d
        y = l1 * a[:, 1] + l2 * b[:, 1] + (1 - l1 - l2) * c[:, 1]
        under = good & (l1 >= -1e-6) & (l2 >= -1e-6) & (l1 + l2 <= 1 + 1e-6) & (y < 0.6)
        return y[under].max()

    plan = bezier(SHEER, np.linspace(0, 1, 200))
    sheer = even(np.stack([plan[:, 0], np.zeros(len(plan)), plan[:, 1]], axis=1), STEPS)
    for p in sheer:
        p[1] = deck(p[0], p[2]) - 0.002
    front = mirrored(sheer)
    for k in range(STEPS + 1, len(front)):          # the decking is not quite alike on its two sides
        front[k, 1] = deck(front[k, 0], front[k, 2]) - 0.002

    fresh = {'v': [], 'vt': [], 'vn': []}
    counts = {'v': 0, 'vt': 0, 'vn': 0}
    emit.seen.clear()

    def triangle(tris, p, n, t, out):
        if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) < 1e-9:
            return
        if np.cross(p[1] - p[0], p[2] - p[0]) @ out < 0:
            p, n, t = ([x[0], x[2], x[1]] for x in (p, n, t))
        tris.append((p, n, t))

    # the frame: a tube along the arch, capped at its feet
    tube, nose = [], np.array((1.0, 0.0, 0.0))
    length = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(arch, axis=0), axis=1))])
    rings = []
    for i, p in enumerate(arch):
        side = unit(np.cross(unit(arch[min(i + 1, len(arch) - 1)] - arch[max(i - 1, 0)]), nose))
        rings.append([np.cos(t) * nose + np.sin(t) * side for t in np.arange(SIDES) * 2 * np.pi / SIDES])
    for i in range(len(arch) - 1):
        for k in range(SIDES):
            corners = ((i, k), (i + 1, k), (i + 1, k + 1), (i, k + 1))
            q = [arch[a_] + rings[a_][s % SIDES] * TUBE for a_, s in corners]
            n = [rings[a_][s % SIDES] for a_, s in corners]
            t = [(length[a_] * 4, s / SIDES * 0.15) for a_, s in corners]
            for tri in ((0, 1, 2), (0, 2, 3)):
                triangle(tube, [q[x] for x in tri], [n[x] for x in tri], [t[x] for x in tri], sum(n))
    for end, out in ((0, unit(arch[0] - arch[1])), (len(arch) - 1, unit(arch[-1] - arch[-2]))):
        for k in range(SIDES):
            q = [arch[end], arch[end] + rings[end][k] * TUBE, arch[end] + rings[end][(k + 1) % SIDES] * TUBE]
            triangle(tube, q, [out] * 3, [(length[end] * 4, 0.0)] * 3, out)

    # the glass: from the arch to the decking, seen from either side
    grid = np.stack([arch + (front - arch) * (j / ROWS) for j in range(ROWS + 1)], axis=1)
    inside = np.array((1.40, 0.30, 0.0))
    normal = np.zeros_like(grid)
    for i in range(len(arch)):
        for j in range(ROWS + 1):
            along = grid[min(i + 1, len(arch) - 1), j] - grid[max(i - 1, 0), j]
            if np.linalg.norm(along) < 1e-6:
                along = grid[min(i + 1, len(arch) - 1), 1] - grid[max(i - 1, 0), 1]
            n = unit(np.cross(along, grid[i, min(j + 1, ROWS)] - grid[i, max(j - 1, 0)]))
            normal[i, j] = n if n @ (grid[i, j] - inside) > 0 else -n
    pane = []
    for i in range(len(arch) - 1):
        for j in range(ROWS):
            for tri in (((i, j), (i + 1, j), (i + 1, j + 1)), ((i, j), (i + 1, j + 1), (i, j + 1))):
                for sign in (1.0, -1.0):
                    n = [normal[x] * sign for x in tri]
                    triangle(pane, [grid[x] for x in tri], n, [(0.5, 0.5)] * 3, sum(n))

    groups = {FRAME: emit(tube, fresh, counts), GLASS: emit(pane, fresh, counts)}
    gone = set(card) | set(frame) | set(glass)

    def without(part, offset):
        out = [s for i, s in enumerate(part) if i + offset not in gone]
        switches = [i for i, s in enumerate(out) if s.startswith('usemtl ')] + [len(out)]
        empty = {i for i, after in zip(switches, switches[1:]) if not any(s.startswith('f ') for s in out[i:after])}
        return [s for i, s in enumerate(out) if i not in empty]

    write(PATH, without(body, 0), without(rest, len(body)), fresh, groups)
    print('raf-be12: the card off, the windscreen %d faces of frame and %d of glass' %
          (len(groups[FRAME]), len(groups[GLASS])))


if __name__ == '__main__':
    main()
