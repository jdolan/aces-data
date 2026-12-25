#!/usr/bin/env python3
"""
Gives the Gotha G.V's wings leading edges of their own in its skin, and its nacelles their fronts, backs, tops and
bellies; and lays its wheels' covers as seen along the axle (covers()). The source model paints each wing as seen from above and each nacelle as seen from the side, so the faces
that curl round a leading edge, and those of a nacelle that face fore, aft, up or down, are slivers a few texels
across: the lozenge ran into bands along the edges, and the panel under each radiator into streaks with a seam.

    edges.py

Run with Python's -I; needs numpy. Each such face is laid in the skin where nothing was: the edges beside the
fuselage's top deck (deck.py), in the band along the skin's top; the nacelles' where two of the source's swatches
were, its grid and its scratched metal, which nothing wears now. Not where its wood was: struts.py knows a
strut by that swatch.

- a leading edge's faces as seen from ahead, in a strip for each half of each wing, the span along it and the
  height above the edge's foremost line across it, at the wings' own 124 texels a metre. repaint.py draws the
  lozenge there by the same lengths as on the wing, so that it runs on round the edge;
- a nacelle's faces as seen from ahead, behind, above and below, at 160 texels a metre, the two nacelles on the
  same texels.

The surfaces recipe's SPLITS name the rectangles. Run it again and nothing moves: a face it moved is no longer in
the wings' or the nacelles' views.
"""
import glob, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'gotha-g5'))
SKIN = 'aircraft/gotha-g5/texture'
SIZE = 4096
WINGS = (100, 1240, 3320, 2540)         # the wings' four views, in the skin's texels: x0, y0, x1, y1
NACELLES = (1980, 2800, 3160, 3580)     # and the nacelles'
UPPER, LOWER = (1.5, 2.4), (-0.95, -0.3)        # each wing's heights, in metres; outside the fuselage's half width:
FUSELAGE = 0.68
STEEP = 0.7                             # a face is of the edge where its normal's y is under this, and it faces ahead
SMEARED = {'wing': 110.0, 'nacelle': 150.0}     # and is a sliver with fewer texels a metre than this
SCALE = 124.0                           # the strips' texels a metre, and each strip's top left corner and height
STRIPS = {('upper', 1): (2130, 4), ('upper', -1): (2130, 60), ('lower', 1): (2130, 116), ('lower', -1): (2130, 172)}
STRIP = 56
# A nacelle's views: each one's corner, its two axes (0 x, 1 y, 2 z, the z taken from the centre line outward) and
# where each axis begins, in metres; at this many texels a metre.
NACELLE_SCALE = 160.0
VIEWS = {'top': ((1040, 3604), (0, 2), (1.80, 1.86)), 'bottom': ((1040, 3700), (0, 2), (1.80, 1.86)),
         'front': ((1420, 3604), (2, 1), (1.86, -0.38)), 'back': ((1520, 3604), (2, 1), (1.86, -0.38))}
# The rectangles these fill, for the surfaces recipe and repaint.py.
EDGE_RECT = (2116, 0, 3640, 232)
NACELLE_RECT = (1032, 3600, 1620, 3832)


def read(path):
    lines = open(path).read().split('\n')
    v = np.array([[float(x) for x in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = np.array([[float(x) for x in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    vn = np.array([[float(x) for x in l.split()[1:4]] for l in lines if l.startswith('vn ')])
    return lines, v, vt, vn


def skin_faces(lines):
    """(line number, [[v, vt, vn], ...]) of each of the skin's faces."""
    material = None
    for i, l in enumerate(lines):
        if l.startswith('usemtl'):
            material = l.split()[1]
        elif l.startswith('f ') and material == SKIN:
            yield i, [[int(a) for a in c.split('/')] for c in l.split()[1:]]


def which_wing(p):
    """'upper' or 'lower' for a face of a wing outside the fuselage, by its corners' middle; else None."""
    x, y, z = p.mean(0)
    if abs(z) <= FUSELAGE:
        return None
    return 'upper' if UPPER[0] < y < UPPER[1] else 'lower' if LOWER[0] < y < LOWER[1] else None


def leading_edges():
    """Each wing's foremost line: {wing: (z, x, y)}, arrays along the span every 5 cm, from the model's wing faces
    (those of the skin in the wings' views, and those this has moved already, which are found by their place)."""
    points = {'upper': [], 'lower': []}
    for path in sorted(glob.glob(os.path.join(MODEL, '*.obj'))):
        lines, v, vt, vn = read(path)
        for i, corners in skin_faces(lines):
            p = v[[c[0] - 1 for c in corners]]
            at = vt[[c[1] - 1 for c in corners]].mean(0) * (SIZE, -SIZE) + (0, SIZE)
            in_views = WINGS[0] < at[0] < WINGS[2] and WINGS[1] < at[1] < WINGS[3]
            in_strips = EDGE_RECT[0] <= at[0] < EDGE_RECT[2] and EDGE_RECT[1] <= at[1] < EDGE_RECT[3]
            wing = which_wing(p) if in_views or in_strips else None
            if wing:
                points[wing].append(p)
    out = {}
    for wing, ps in points.items():
        p = np.concatenate(ps)
        z = np.arange(np.floor(p[:, 2].min() / 0.05), np.ceil(p[:, 2].max() / 0.05) + 1) * 0.05
        x, y = np.full(len(z), np.nan), np.full(len(z), np.nan)
        for k, zk in enumerate(z):
            near = p[np.abs(p[:, 2] - zk) < 0.15]
            if len(near):
                fore = near[near[:, 0] > near[:, 0].max() - 0.01]
                x[k], y[k] = fore[:, 0].max(), fore[:, 1].mean()
        ok = ~np.isnan(x)
        out[wing] = (z, np.interp(z, z[ok], x[ok]), np.interp(z, z[ok], y[ok]))
    return out


def main():
    edges = leading_edges()
    for path in sorted(glob.glob(os.path.join(MODEL, '*.obj'))):
        lines, v, vt, vn = read(path)
        if not len(vt):
            continue
        last = max(i for i, l in enumerate(lines) if l.startswith('vt '))
        added, moved = [], {'edge': 0, 'nacelle': 0}
        for i, corners in skin_faces(lines):
            p = v[[c[0] - 1 for c in corners]]
            t = vt[[c[1] - 1 for c in corners]]
            at = t.mean(0) * (SIZE, -SIZE) + (0, SIZE)
            normal = np.cross(p[1] - p[0], p[2] - p[0])
            area = np.linalg.norm(normal) / 2
            if area < 1e-12:
                continue
            normal = np.abs(normal) / (2 * area)
            e1, e2 = t[1] - t[0], t[2] - t[0]
            texels = np.sqrt(abs(e1[0] * e2[1] - e1[1] * e2[0]) / 2 * SIZE * SIZE / area)
            facing = vn[[c[2] - 1 for c in corners]].mean(0)
            where = []
            if WINGS[0] < at[0] < WINGS[2] and WINGS[1] < at[1] < WINGS[3]:
                wing = which_wing(p)
                if wing and normal[1] < STEEP and facing[0] > 0.3 and texels < SMEARED['wing']:
                    side = 1 if p[:, 2].mean() > 0 else -1
                    x0, y0 = STRIPS[(wing, side)]
                    z, ex, ey = edges[wing]
                    for q in p:
                        where.append((x0 + abs(q[2]) * SCALE, y0 + STRIP / 2 - (q[1] - np.interp(q[2], z, ey)) * SCALE))
                    moved['edge'] += 1
            elif NACELLES[0] < at[0] < NACELLES[2] and NACELLES[1] < at[1] < NACELLES[3] and texels < SMEARED['nacelle']:
                axis = int(np.argmax(normal))
                if axis < 2:
                    view = (('back', 'front'), ('bottom', 'top'))[axis][int(facing[axis] > 0)]
                    (x0, y0), (a, b), (a0, b0) = VIEWS[view]
                    for q in p:
                        q = (q[0], q[1], abs(q[2]))
                        along = q[a] - a0
                        across = (q[b] - b0) if b == 2 else (1.40 - (q[b] - b0))       # y up the picture
                        where.append((x0 + along * NACELLE_SCALE, y0 + across * NACELLE_SCALE))
                    moved['nacelle'] += 1
            if where:
                new = []
                for c, (x, y) in zip(corners, where):
                    added.append('vt %.5f %.5f' % (x / SIZE, 1 - y / SIZE))
                    new.append('%d/%d/%d' % (c[0], len(vt) + len(added), c[2]))
                lines[i] = 'f ' + ' '.join(new)
        if added:
            lines[last + 1:last + 1] = added
            open(path, 'w').write('\n'.join(lines))
            print('%s: %d faces of the leading edges and %d of the nacelles laid out' % (os.path.basename(path), moved['edge'], moved['nacelle']))
    return edges


# The wheels: their swatch's centre and the tyre's outer radius in the skin's texels, the axle's place in metres
# (x, y) and the tyre's outer radius there; a cover's faces lie within this many metres of the axle.
WHEEL = dict(at=(260.0, 3845.0), texels=207.0, axle=(3.12, -1.765), radius=0.46, cover=0.30)


def covers():
    """The wheels' covers as seen along the axle, in the disc inside the tyre's picture: the source lays each
    outer cover's fan of faces so that the paint is drawn out from the hub to the rim, a radial smear."""
    scale = WHEEL['texels'] / WHEEL['radius']
    for path in sorted(glob.glob(os.path.join(MODEL, 'wheels-*.obj'))):
        lines, v, vt, vn = read(path)
        last = max(i for i, l in enumerate(lines) if l.startswith('vt '))
        added, moved = [], 0
        for i, corners in skin_faces(lines):
            p = v[[c[0] - 1 for c in corners]]
            t = vt[[c[1] - 1 for c in corners]] * (SIZE, -SIZE) + (0, SIZE)
            if (np.hypot(p[:, 0] - WHEEL['axle'][0], p[:, 1] - WHEEL['axle'][1]) > WHEEL['cover']).any():
                continue
            want = np.stack([WHEEL['at'][0] + (p[:, 0] - WHEEL['axle'][0]) * scale,
                             WHEEL['at'][1] - (p[:, 1] - WHEEL['axle'][1]) * scale], 1)
            if np.abs(want - t).max() < 0.5:
                continue
            new = []
            for c, (x, y) in zip(corners, want):
                added.append('vt %.5f %.5f' % (x / SIZE, 1 - y / SIZE))
                new.append('%d/%d/%d' % (c[0], len(vt) + len(added), c[2]))
            lines[i] = 'f ' + ' '.join(new)
            moved += 1
        if added:
            lines[last + 1:last + 1] = added
            open(path, 'w').write('\n'.join(lines))
        print('%s: %d faces of the wheels\' covers laid as seen along the axle' % (os.path.basename(path), moved))


if __name__ == '__main__':
    main()
    covers()
