"""Rounds the leading edge of the SPAD S.XIII's elevator about its hinge.

The package's elevator ends square at the hinge line, in a flat wall that lies on the tailplane's own. Deflected, its
corner swings away from the tailplane's trailing edge, and the tailplane's wall stands in the gap: a strip the length
of the hinge, two triangles a side, that stays where it is while the elevator moves. Without that wall the gap shows
the inside of the tailplane instead.

A control surface's leading edge is a tube about its hinge, so that no gap opens however far it turns. This takes the
flat wall out of elevator.obj and lays a half-round in its place: from the upper skin's edge forward and down to the
lower skin's, about the line midway between the two, with a cap at each end. Each quarter takes its paint from the
skin it leaves, carried on forward as the skin is mapped, so the upper one wears the upper surface's colours. The
elevator's pivot in aircraft.json moves onto that line (it was 5 mm under it), so that the round turns in place and
its skins stay tangent to the tailplane's at any deflection. The tailplane keeps its wall, behind the round, where
nothing sees it.

The elevator's first lines say that it is done, and a second run changes nothing. acocclusion.py comes after it.

Run from scripts/aces: python3 -I -B aircraft/spad-s13/hinge.py
"""
import math
import os
import re

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                      'spad-s13'))
OBJ = os.path.join(MODEL, 'elevator.obj')
JSON = os.path.join(MODEL, 'aircraft.json')
MARK = '# its leading edge rounded about its hinge by scripts/aces/aircraft/spad-s13/hinge.py'
PIVOT = re.compile(r'("name": "elevator".*?"pivot": \[)([^\]]+)(\])', re.S)
PLANE = 0.003       # the wall's corners are this near the hinge's plane, in metres
ACROSS = 0.9        # and it faces this much along the aircraft
STEPS = 4           # the segments of each quarter of the round
SAME = 1e-4         # two vertexes this near are one point


def unit(v):
    return v / np.linalg.norm(v)


def main():
    text = open(OBJ).read()
    if MARK in text:
        print('elevator.obj: its leading edge is round already')
        return
    lines = text.rstrip('\n').split('\n')
    table = open(JSON).read()
    pivot = [float(a) for a in PIVOT.search(table).group(2).split(',')]     # forward, left, up

    points, colours, coords, normals, faces = [], [], [], [], []
    for n, line in enumerate(lines):
        w = line.split()
        if line.startswith('v '):
            points.append([float(a) for a in w[1:4]])
            colours.append(' '.join(w[4:]))
        elif line.startswith('vt '):
            coords.append([float(a) for a in w[1:3]])
        elif line.startswith('vn '):
            normals.append([float(a) for a in w[1:4]])
        elif line.startswith('f '):
            faces.append((n, [tuple(int(a) - 1 for a in c.split('/')) for c in w[1:]]))
    points, coords, normals = np.array(points), np.array(coords), np.array(normals)

    def facing(corners):
        p = points[[c[0] for c in corners]]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        return n / np.linalg.norm(n) if np.linalg.norm(n) > 1e-12 else None

    # A face shows from the side that its corners turn anticlockwise from, which is where its normals point.
    agree = [facing(c) @ normals[[k[2] for k in c]].mean(0) > 0 for _, c in faces if facing(c) is not None]
    assert np.mean(agree) > 0.95, 'the faces are not wound as their normals point'

    wall = [(n, c) for n, c in faces if facing(c) is not None and abs(facing(c)[0]) > ACROSS
            and all(abs(points[k[0]][0] - pivot[0]) < PLANE for k in c)]
    assert wall, 'no wall at the hinge'
    walled = {n for n, _ in wall}
    skin = [c for n, c in faces if n not in walled]
    edge = sorted({k[0] for _, c in wall for k in c})
    forward = round(float(points[edge, 0].mean()), 4)

    # The hinge is midway between the skins: the wall's points above it are the upper skin's edge, the rest the lower's.
    root = [i for i in edge if abs(points[i][2]) < np.abs(points[edge, 2]).min() + 0.01]
    middle = (points[root, 1].max() + points[root, 1].min()) / 2
    stations = {}
    for i in edge:
        key = (points[i][1] > middle, round(float(points[i][2]), 3))
        stations.setdefault(key, i)
    spans = sorted({z for (top, z) in stations if (True, z) in stations and (False, z) in stations})
    up = round(float(np.mean([(points[stations[True, z]][1] + points[stations[False, z]][1]) / 2 for z in spans])), 4)

    def paint(top):
        """Where the skin's paint is, as a plane through its corners: its coordinates at a point, and their change
        with each metre forward."""
        rows = [(points[k[0]], coords[k[1]]) for c in skin for k in c if (coords[k[1]][1] > 0.5) == top]
        a = np.array([[p[0], p[2], 1] for p, _ in rows])
        b = np.array([t for _, t in rows])
        fit, *_ = np.linalg.lstsq(a, b, rcond=None)
        assert np.abs(a @ fit - b).max() < 2e-3, 'the skin is not mapped as a plane'
        return fit

    out_v, out_vt, out_vn, out_f = [], [], [], []
    nv, nt, nn = len(points), len(coords), len(normals)

    def vertex(p, colour):
        out_v.append('v %.5f %.5f %.5f %s' % (p[0], p[1], p[2], colour))
        return nv + len(out_v) - 1

    def coord(t):
        out_vt.append('vt %.5f %.5f' % (t[0], t[1]))
        return nt + len(out_vt) - 1

    def normal(n):
        out_vn.append('vn %.5f %.5f %.5f' % (n[0], n[1], n[2]))
        return nn + len(out_vn) - 1

    place = {}

    def triangle(corners, outward):
        """One triangle of corners (vertex, coordinate, normal), wound to show from where `outward` points."""
        p = np.array([place[k[0]] for k in corners])
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(n) < 1e-14:
            return
        if n @ outward < 0:
            corners = [corners[0], corners[2], corners[1]]
        out_f.append('f ' + ' '.join('%d/%d/%d' % (v + 1, t + 1, n + 1) for v, t, n in corners))

    for top in (True, False):
        fit = paint(top)
        for side in (1, -1):
            row = sorted((z for (t, z) in stations if t == top and z * side > 0), key=abs)
            arcs = []
            for z in row:
                i = stations[top, z]
                radius = abs(points[i][1] - up)
                assert radius > 0.001, 'the skin meets the hinge at span %.3f' % z
                arc = []
                for step in range(STEPS + 1):
                    angle = (1 if top else -1) * math.radians(90 - step * 90 / STEPS)
                    out = np.array([math.cos(angle), math.sin(angle), 0])
                    # The round starts where the skin's edge is, at a point of its own: the skin has two faces
                    # everywhere, which the bake leaves unshaded, and a point shared with the round would take the
                    # round's shade onto the skin.
                    at = np.array([forward + radius * out[0], up + radius * out[1], points[i][2]]) if step else points[i]
                    v = vertex(at, colours[i])
                    place[v] = at
                    along = radius * math.radians(step * 90 / STEPS)        # the fabric, laid on forward
                    t = np.array([points[i][0] + along, points[i][2], 1]) @ fit
                    arc.append((v, coord(t), normal(out), out, t))
                arcs.append(arc)
            for a, b in zip(arcs, arcs[1:]):
                for step in range(STEPS):
                    outward = unit(a[step][3] + a[step + 1][3])
                    quad = [a[step][:3], b[step][:3], b[step + 1][:3], a[step + 1][:3]]
                    triangle([quad[0], quad[1], quad[2]], outward)
                    triangle([quad[0], quad[2], quad[3]], outward)
            # A cap at each end: a fan about the hinge.
            for arc, outward in ((arcs[0], np.array([0, 0, -side])), (arcs[-1], np.array([0, 0, side]))):
                z = place[arc[0][0]][2]
                centre = vertex([forward, up, z], colours[edge[0]])
                place[centre] = np.array([forward, up, z])
                flat = normal(outward)
                hub = coord(arc[STEPS // 2][4])
                rim = []                # the cap's own points, for its own shade
                for corner in arc:
                    rim.append(vertex(place[corner[0]], colours[edge[0]]))
                    place[rim[-1]] = place[corner[0]]
                for step in range(STEPS):
                    triangle([(centre, hub, flat), (rim[step], arc[step][1], flat),
                              (rim[step + 1], arc[step + 1][1], flat)], outward)

    kept = [line for n, line in enumerate(lines) if n not in walled]
    kept.insert(1, MARK)
    with open(OBJ, 'w') as f:
        f.write('\n'.join(kept + out_v + out_vt + out_vn + out_f) + '\n')

    moved = '%s, %s, %s' % (('%.4f' % forward).rstrip('0'), ('%.4f' % pivot[1]).rstrip('0'), ('%.4f' % up).rstrip('0'))
    with open(JSON, 'w') as f:
        f.write(PIVOT.sub(lambda m: m.group(1) + moved + m.group(3), table, count=1))
    print('elevator.obj: a flat wall of %d faces out, a round of %d in, about a hinge at %s (it was at %s)' % (
        len(wall), len(out_f), moved, ', '.join('%g' % a for a in pivot)))


if __name__ == '__main__':
    main()
