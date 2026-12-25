#!/usr/bin/env python3
"""
Draws the Albatros D.Va's rudder back from the fin's wood, in its texture coordinates. The package laid the rudder's
linen against the fin's plywood in the fuselage's sheet with no margin, so that where the rudder's two pieces meet,
each one's edge fetched a little of the wood beside it: an orange line down through the cross. Each of the rudder's
corners that lies within MARGIN texels (of 1024) of wood is moved that far from it.

    rudder_seam.py [ACES_SOURCES]

Reads albatros-d5a/up/Albatros_DVa_fuselage_plywood.png (plywood.py's) for where the wood is. Run with Python's -I,
after plywood.py and before acsurfaces.py; needs numpy, scipy and Pillow. Run it again and nothing moves.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
S = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
PATH = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                    'albatros-d5', 'rudder.obj'))
MARGIN = 3.0
# the rudder's two sides in the sheet, at 2048 texels, and the crosses and serials on them (liveries/albatros-d5.py)
ISLAND = (700, 1080, 1920, 1420)
MARKS = [(736, 1100, 1052, 1420), (1544, 1100, 1864, 1420), (1030, 1230, 1270, 1360), (1325, 1230, 1565, 1360)]
# the step's open slot: its two corners on the rudder's middle plane, and each side's panel
STEP_MID = [(-2.634, 0.843, 0.003), (-2.62, 0.343, 0.003)]
STEP_PANEL = [(-2.633, 0.843), (-2.624, 0.364)]
STEP_SIDES = (-0.016, 0.022)
FIN_EDGE = ((-2.66, 0.31, -0.022), (-2.2, 1.15, 0.022))      # the fin's rear edge, within the rudder
FIN_HALF = 0.006                # half its thickness, once drawn in
SLIVER = 0.001     # a face narrower than this, in metres, is a sliver


def fin_edge(point):
    """What still drew the line: the fin's own rear edge, a wall of wood 15 mm deep, which stands inside the rudder
    where the rudder's panels lap it, and shows at their step. Its faces take the rudder's linen texel, and with
    it each livery's paint of the rudder."""
    path = os.path.join(os.path.dirname(PATH), 'tail.obj')
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    if point not in lines:
        last = max(i for i, l in enumerate(lines) if l.startswith('vt '))
        lines.insert(last + 1, point)
    at = 1 + sum(1 for l in lines[:lines.index(point)] if l.startswith('vt '))
    edges = 0
    for i, line in enumerate(lines):
        if line.startswith('f '):
            c = [a.split('/') for a in line.split()[1:]]
            p = v[[int(a[0]) - 1 for a in c]]
            (x0, y0, z0), (x1, y1, z1) = FIN_EDGE
            if (p >= (x0, y0, z0)).all() and (p <= (x1, y1, z1)).all() and any(int(a[1]) != at for a in c):
                lines[i] = 'f ' + ' '.join('/'.join([a[0], str(at)] + a[2:]) for a in c)
                edges += 1
    # The edge is as thick as the rudder that laps it (15 mm a side against 16), and the two fight for the same
    # plane: drawn in to FIN_HALF a side, it lies within the rudder.
    (x0, y0, z0), (x1, y1, z1) = FIN_EDGE
    thinned = 0
    for i, line in enumerate(lines):
        if line.startswith('v '):
            x, y, z = [float(a) for a in line.split()[1:4]]
            if x0 <= x <= x1 and y0 <= y <= y1 and FIN_HALF + 1e-4 < abs(z) <= z1:
                rest = line.split()[4:]                             # its baked occlusion
                lines[i] = ' '.join(['v %.5f %.5f %.5f' % (x, y, FIN_HALF if z > 0 else -FIN_HALF)] + rest)
                thinned += 1
    if thinned:
        print('%d points of the fin\'s rear edge drawn in' % thinned)
    if edges or thinned:
        open(path, 'w').write('\n'.join(lines))
        print('%d faces of the fin\'s rear edge given the rudder\'s linen' % edges)


def main():
    rgb = np.asarray(Image.open(os.path.join(S, 'albatros-d5a/up/Albatros_DVa_fuselage_plywood.png')).convert('RGB'),
                     np.float32) / 255
    mx, mn = rgb.max(-1), rgb.min(-1)
    wood = ((mx - mn) / np.maximum(mx, 1e-6) > 0.3) & (rgb[..., 0] > rgb[..., 2])
    dist, (iy, ix) = ndimage.distance_transform_edt(~wood, return_indices=True)
    n = rgb.shape[0]
    lines = open(PATH).read().split('\n')
    moved = 0
    for i, line in enumerate(lines):
        if not line.startswith('vt '):
            continue
        u, v = [float(a) for a in line.split()[1:3]]
        x, y = u * n - 0.5, (1 - v) * n - 0.5
        xi, yi = int(np.clip(round(x), 0, n - 1)), int(np.clip(round(y), 0, n - 1))
        d = float(dist[yi, xi])
        if d >= MARGIN or d == 0:                   # clear of the wood, or a corner that is the wood's own
            continue
        away = np.array([xi - ix[yi, xi], yi - iy[yi, xi]], np.float64)
        away /= max(np.linalg.norm(away), 1e-9)
        x, y = np.array([x, y]) + away * (MARGIN + 0.5 - d)
        lines[i] = 'vt %.5f %.5f' % ((x + 0.5) / n, 1 - (y + 0.5) / n)
        moved += 1
    # The line itself: slivers a fifth of a millimetre wide, along the rudder's edges and across its faces, whose
    # corners all sample the sheet's corner texel. They cover nothing, and go.
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    kept, slivers = [], 0
    for line in lines:
        if line.startswith('f '):
            p = v[[int(c.split('/')[0]) - 1 for c in line.split()[1:]]]
            longest = max(np.linalg.norm(p[a] - p[b]) for a, b in ((0, 1), (1, 2), (2, 0)))
            if np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) / max(longest, 1e-9) < SLIVER:
                slivers += 1
                continue
        kept.append(line)
    # The walls of the step where the rudder's thicker panel stands 19 mm proud of the rest: the package gave them
    # texture coordinates beside the fin's wood, so that the step's edge was an orange line through the cross.
    # They take one texel of the rudder's own linen, the one furthest from wood, cross and serial.
    linen = (rgb.max(-1) - rgb.min(-1) < 0.12) & (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32) > 0.7)
    k = n / 2048
    inside = np.zeros_like(linen)
    x0, y0, x1, y1 = [int(a * k) for a in ISLAND]
    inside[y0:y1, x0:x1] = True
    for x0, y0, x1, y1 in MARKS:
        inside[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)] = False
    far = ndimage.distance_transform_edt(linen & inside)
    y, x = np.unravel_index(np.argmax(far), far.shape)
    point = 'vt %.5f %.5f' % ((x + 0.5) / n, 1 - (y + 0.5) / n)
    if point not in kept:
        last = max(i for i, l in enumerate(kept) if l.startswith('vt '))
        kept.insert(last + 1, point)
    at = 1 + sum(1 for l in kept[:kept.index(point)] if l.startswith('vt '))
    walls = 0
    for i, line in enumerate(kept):
        if line.startswith('f '):
            c = [a.split('/') for a in line.split()[1:]]
            p = v[[int(a[0]) - 1 for a in c]]
            normal = np.cross(p[1] - p[0], p[2] - p[0])
            if abs(normal[2]) < 0.3 * np.linalg.norm(normal) and \
                    any(int(a[1]) != at for a in c):
                kept[i] = 'f ' + ' '.join('/'.join([a[0], str(at)] + a[2:]) for a in c)
                walls += 1
    # And where the step has no wall at all, down the hinge line from the panel's corner: a slot 19 mm wide through
    # which the fin's wood showed. Each side's slot is closed with two faces, drawn from both sides, in the linen.
    def corner(q):
        d = np.linalg.norm(v - np.array(q), axis=1)
        return int(np.argmin(d)) + 1 if d.min() < 0.003 else None
    closed = 0
    mid = [corner(q) for q in STEP_MID]
    normals = 1 + sum(1 for l in kept if l.startswith('vn '))
    for z in STEP_SIDES:
        a, b = [corner((x, y, z)) for x, y in STEP_PANEL]
        quad = [a, b] + mid
        if None in quad:
            raise SystemExit('rudder_seam.py: the step\'s corners are not where they were; the model has changed')
        a, b, c, d = quad
        faces = [(a, b, c), (b, d, c), (c, b, a), (c, d, b)]
        have = {tuple(int(k.split('/')[0]) for k in l.split()[1:]) for l in kept if l.startswith('f ')}
        new = [f for f in faces if f not in have]
        if new and normals == 1 + sum(1 for l in kept if l.startswith('vn ')):
            last = max(i for i, l in enumerate(kept) if l.startswith('vn '))
            kept.insert(last + 1, 'vn 1.00000 0.00000 0.00000')
        end = max(i for i, l in enumerate(kept) if l.startswith('f '))
        kept[end + 1:end + 1] = ['f ' + ' '.join('%d/%d/%d' % (k, at, normals) for k in f) for f in new]
        closed += len(new)
    if closed:
        print('%d faces close the rudder\'s step' % closed)
    fin_edge(point)
    if moved or slivers or walls or closed:
        open(PATH, 'w').write('\n'.join(kept))
    if walls:
        print('%d faces of the rudder\'s step given its linen' % walls)
    if slivers:
        print('%d slivers removed from the rudder' % slivers)
    print('%d of the rudder\'s corners drawn back from the wood' % moved if moved else 'the rudder is clear of the wood')


if __name__ == '__main__':
    main()
