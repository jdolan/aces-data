#!/usr/bin/env python3
"""
Rounds the Sopwith Camel's windscreen frame and finishes it in brushed aluminium, in the shipped OBJ.
FlightGear draws it as a square tube about the glass, coarse at its corners, in a flat near-white of its
palette. Here it is a flat tube of eight sides swept smoothly round the glass's own outline, at the same place, so
that its screws stay seated; its two feet are kept, and all of it wears a clean brushed aluminium of its own,
the cowling's, which this writes beside the OBJ.

    windscreen.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and nothing moves.
"""
import collections, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..')]
from acatlas import components
from aluminium_nose import ALUMINIUM

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces',
                    'models', 'aircraft', 'sopwith-camel', 'sopwith-camel.obj')
PALETTE, ALLOY = 'aircraft/sopwith-camel/palette', 'aircraft/sopwith-camel/aluminium'
GLASS = 'aircraft/sopwith-camel/glass_cccccc'

# the tube's half thickness and half width, the source's flat section so that its screws stay proud; where its
# middle lies from the glass's edge (nose, up, left); and its pieces to each of the glass's edges
THICK, WIDE = 0.0033, 0.0063
OFFSET = np.array((-0.001, 0.001, 0.0))
STEPS = 4
FOOT_UP, FOOT_LEFT = 0.683, 0.232   # the frame's feet are below this and outboard of this


def alloy():
    """The aluminium's textures and material: fine brushed streaks along the tube, tiling both ways, their relief
    and their shine."""
    rng = np.random.default_rng(1917)
    noise = lambda sigma: (lambda a: (a - a.mean()) / a.std())(
        ndimage.gaussian_filter(rng.random((128, 512)), sigma, mode='wrap'))
    fine, broad = noise((0.6, 9)), noise((8, 40))
    a = ALUMINIUM[None, None] * (1 + 0.035 * fine + 0.03 * broad)[..., None]
    folder = os.path.dirname(PATH)
    save = lambda im, name: Image.fromarray(np.clip(im, 0, 255).round().astype(np.uint8)).save(
        os.path.join(folder, name), quality=93)
    save(a, 'aluminium.jpg')
    height = 0.35 * fine + 0.25 * noise((1.5, 3))
    slope = lambda axis: (np.roll(height, -1, axis) - np.roll(height, 1, axis)) * 0.5
    n = np.dstack((-slope(1), slope(0), np.ones(height.shape)))
    save((n / np.linalg.norm(n, axis=2)[..., None] * 0.5 + 0.5) * 255, 'aluminium_norm.jpg')
    shine = np.repeat((140 * (1 + 0.06 * fine + 0.05 * broad))[..., None], 3, axis=2)
    save(np.dstack((shine, 208 + 10 * fine)), 'aluminium_spec.png')
    open(os.path.join(folder, 'aluminium.mat'), 'w').write(
        '{\n\tdiffusemap %s\n\troughness 0.54\n\thardness 2.05\n\tspecularity 2.75\n}\n' % ALLOY)


def main():
    alloy()
    lines = open(PATH).read().split('\n')
    v = [l.split()[1:] for l in lines if l.startswith('v ')]
    at = np.array([[float(s[0]), float(s[1]), float(s[2])] for s in v])          # x up left, as the file
    grey = np.array([float(s[3]) if len(s) > 3 else 1.0 for s in v])
    vn = [l for l in lines if l.startswith('vn ')]
    nvt = sum(l.startswith('vt ') for l in lines)
    faces, material = [], None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f '):
            faces.append((material, k, [[int(a) - 1 for a in c.split('/')] for c in line.split()[1:]]))

    def normal(f):
        p = at[[c[0] for c in f]]
        return np.cross(p[1] - p[0], p[2] - p[0])

    # the glass's outline, from the edges of one of its two sides
    pane = [f for m, _, f in faces if m == GLASS and normal(f)[0] > 0]
    key = {}
    for f in pane:
        for c in f:
            key.setdefault(tuple(np.round(at[c[0]], 5)), len(key))
    points = np.array(list(key))
    edges = collections.Counter()
    for f in pane:
        t = [key[tuple(np.round(at[c[0]], 5))] for c in f]
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            edges[min(a, b), max(a, b)] += 1
    beside = collections.defaultdict(list)
    for (a, b), count in edges.items():
        if count == 1:
            beside[a].append(b)
            beside[b].append(a)
    loop, last = [min(beside)], None
    while True:
        on = [p for p in beside[loop[-1]] if p != last]
        if not on or on[0] == loop[0]:
            break
        last = loop[-1]
        loop.append(on[0])
    # the frame is the palette's one piece that runs round the glass, with its centre post
    palette = [(k, f) for m, k, f in faces if m == PALETTE
               and min(np.linalg.norm(points[loop] - at[c[0]], axis=1).min() for c in f) < 0.05]
    if not palette:
        print('the windscreen frame is rounded')
        return
    piece = components(np.array([at[[c[0] for c in f]] for _, f in palette]), np.zeros(len(palette), int))
    frame = []
    for label in np.unique(piece):
        mine = [palette[i] for i in np.nonzero(piece == label)[0]]
        q = np.concatenate([at[[c[0] for c in f]] for _, f in mine])
        reached = [np.linalg.norm(q - p, axis=1).min() < 0.025 for p in points[loop]]
        if np.mean(reached) > 0.8:
            frame = mine
    if not frame:
        print('the windscreen frame is rounded')
        return
    footing = lambda p: p[1] < FOOT_UP and abs(p[2]) > FOOT_LEFT
    ring = points[loop]

    def off_outline(p):
        """How far p lies from the glass's outline."""
        a, b = ring, np.roll(ring, -1, axis=0)
        t = np.clip(((p - a) * (b - a)).sum(1) / ((b - a) ** 2).sum(1), 0, 1)
        return np.linalg.norm(a + (b - a) * t[:, None] - p, axis=1).min()

    # kept as they are, in the alloy: the feet, and the post across the middle
    feet = [(k, f) for k, f in frame if all(footing(at[c[0]]) for c in f)
            or off_outline(at[[c[0] for c in f]].mean(0)) > 0.013]

    outline = points[loop] + OFFSET

    # a closed curve through the outline: the glass's long edges are straight, and its corners, where its points
    # crowd, take a centripetal Catmull-Rom, which does not overshoot between them
    n = len(outline)
    path = []
    for i in range(n):
        p0, p1, p2, p3 = (outline[(i + d) % n] for d in (-1, 0, 1, 2))
        t0, t1, t2, t3 = np.concatenate([[0], np.cumsum([np.linalg.norm(b - a) ** 0.5
                                                         for a, b in ((p0, p1), (p1, p2), (p2, p3))])])
        between = lambda a, b, ta, tb, t: ((tb - t) * a + (t - ta) * b) / (tb - ta)
        for s in range(STEPS):
            t = t1 + (t2 - t1) * s / STEPS
            if np.linalg.norm(p2 - p1) > 0.04:
                path.append(p1 + (p2 - p1) * s / STEPS)
                continue
            a1, a2, a3 = between(p0, p1, t0, t1, t), between(p1, p2, t1, t2, t), between(p2, p3, t2, t3, t)
            b1, b2 = between(a1, a2, t0, t2, t), between(a2, a3, t1, t3, t)
            path.append(between(b1, b2, t1, t2, t))
    path = np.array(path)
    m = len(path)
    facing = np.sum([normal(f) for f in pane], axis=0)
    facing /= np.linalg.norm(facing)
    rings = []
    for i in range(m):
        along = path[(i + 1) % m] - path[i - 1]
        along /= np.linalg.norm(along)
        a = facing - along * (facing @ along)
        a /= np.linalg.norm(a)
        b = np.cross(along, a)
        rings.append([(np.cos(t) * THICK * a + np.sin(t) * WIDE * b, np.cos(t) / THICK * a + np.sin(t) / WIDE * b)
                      for t in np.arange(8) * np.pi / 4])
    rings = np.array(rings)
    rings, normals = rings[:, :, 0], rings[:, :, 1]
    normals /= np.linalg.norm(normals, axis=2)[..., None]

    shade = float(np.mean([grey[c[0]] for _, f in frame for c in f]))
    base_v, base_t, base_n = len(v), nvt, len(vn)
    new_v = ['v %.5f %.5f %.5f %.4g %.4g %.4g' % (*(path[i] + rings[i, k]), shade, shade, shade)
             for i in range(m) for k in range(8)]
    new_n = ['vn %.5f %.5f %.5f' % tuple(normals[i, k]) for i in range(m) for k in range(8)]
    length = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.vstack([path, path[:1]]), axis=0), axis=1))])
    new_t = ['vt %.6f %.6f' % (length[i] / 0.12, k / 8 * 0.3) for i in range(m + 1) for k in range(9)]

    def corner(i, k):
        return '%d/%d/%d' % (base_v + (i % m) * 8 + k % 8 + 1, base_t + i * 9 + k + 1, base_n + (i % m) * 8 + k % 8 + 1)

    # wound as the file's faces are, against their normals
    _, f0 = frame[len(frame) // 2]
    stored = np.sum([[float(a) for a in vn[c[2]].split()[1:4]] for c in f0], axis=0)
    turn = 1.0 if normal(f0) @ stored > 0 else -1.0

    new_f = []
    for i in range(m):
        for k in range(8):
            for cs in (((i, k), (i + 1, k), (i + 1, k + 1)), ((i, k), (i + 1, k + 1), (i, k + 1))):
                p = [path[a % m] + rings[a % m, b % 8] for a, b in cs]
                away = np.mean([normals[a % m, b % 8] for a, b in cs], axis=0)
                if np.cross(p[1] - p[0], p[2] - p[0]) @ away * turn < 0:
                    cs = (cs[0], cs[2], cs[1])
                new_f.append('f ' + ' '.join(corner(a, b) for a, b in cs))

    # the feet, in the alloy: their own faces, their coordinates laid along them
    foot_t = []
    for _, f in feet:
        corners = []
        for c in f:
            p = at[c[0]]
            foot_t.append('vt %.6f %.6f' % (p[1] / 0.12, (p[0] + p[2]) / 0.12))
            corners.append('%d/%d/%d' % (c[0] + 1, base_t + len(new_t) + len(foot_t), c[2] + 1))
        new_f.append('f ' + ' '.join(corners))

    gone = {k for k, _ in frame}
    kept = [l for k, l in enumerate(lines) if k not in gone]
    while kept and not kept[-1]:
        kept.pop()
    kept += new_v + new_t + foot_t + new_n + ['usemtl ' + ALLOY] + new_f
    open(PATH, 'w').write('\n'.join(kept) + '\n')
    print('windscreen frame: %d faces for %d, a tube of %d rings round the glass, %d faces of the feet and post' % (
        len(new_f), len(frame), m, len(feet)))


if __name__ == '__main__':
    main()
