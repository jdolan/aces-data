"""Sets the SPAD S.XIII's elevator back from its hinge, behind a groove, with a round leading edge within it.

The package's elevator ends square at the hinge line, in a flat wall that lies on the tailplane's own, its skins
flush with the tailplane's. Deflected, its corner swings away from the tailplane's trailing edge, and the tailplane's
wall stands in the gap: a strip the length of the hinge, two triangles a side, in the skin's paint, that stays where
it is while the elevator moves (Jay, 27 December). A round laid in the wall's place, as large as the skins are apart,
cured that and closed the hinge altogether: the two skins ran on into each other at any angle, as one sheet that
bends (Jay, 28 December). A control surface stands a little off what it hangs from, and the gap shows.

So this takes the flat wall out of elevator.obj, cuts both skins back GROOVE from the hinge line, each along its own
slope with its paint where it was, and closes the elevator there: a shoulder down from each skin's edge, DEEP at
most, and a nose that runs forward from the shoulders to a half-round about the hinge, which turns in place however
far the elevator does (at the tip, where the tailplane's corner is cut away, the round tapers to a flat end). The nose and shoulders are dark, on DARK, and so is the tailplane's wall, in tail.obj, whose
upper and lower edges are the groove's other side: with the elevator level the groove is GROOVE wide at the skin,
above and below; held over it closes on one side and opens on the other, and nothing shows in it but its own dark
walls. The elevator's pivot in aircraft.json is on the line midway between the skins, about which the nose is round.

Both OBJs' first lines say that it is done, and a second run changes nothing. It reads the elevator as it was
converted: one that holds the round of 27 December is refused. acocclusion.py comes after it.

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
TAIL = os.path.join(MODEL, 'tail.obj')
JSON = os.path.join(MODEL, 'aircraft.json')
MARK = '# set back from its hinge behind a groove, its leading edge round, by scripts/aces/aircraft/spad-s13/hinge.py'
ROUND = '# its leading edge rounded about its hinge by scripts/aces/aircraft/spad-s13/hinge.py'    # of 27 December
WALL = '# its wall at the elevator\'s hinge is dark, by scripts/aces/aircraft/spad-s13/hinge.py'
PIVOT = re.compile(r'("name": "elevator".*?"pivot": \[)([^\]]+)(\])', re.S)
PLANE = 0.003       # the wall's corners are this near the hinge's plane, in metres
ACROSS = 0.9        # and it faces this much along the aircraft
GROOVE = 0.010      # how far the elevator's skins stop from the hinge line, in metres: the groove's width at the skin
DEEP = 0.006        # how far beneath the skin the nose lies, at most, in metres: the groove's depth
LEAST = 0.45        # the nose's radius is at least this part of half the thickness, where the tailplane is thin
DARK = 'aircraft/common/rubber'   # what the groove's walls are made of: matt and near black
FLAT = 0.99         # a face of the skin proper faces this much up or down
THIN = 0.001        # a face cut down to a sliver lower than this, in metres, is left out
STEPS = 4           # the segments of each quarter of the round
SAME = 1e-4         # two vertexes this near are one point


def unit(v):
    return v / np.linalg.norm(v)


def darken_wall(forward, skin):
    """Moves the tailplane's wall at the hinge, which is the groove's forward side, from the material `skin` onto
    DARK. Returns its faces."""
    text = open(TAIL).read()
    if WALL in text:
        return 0
    lines = text.rstrip('\n').split('\n')
    points = np.array([[float(a) for a in line.split()[1:4]] for line in lines if line.startswith('v ')])
    wall, material = [], None
    for n, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == skin:
            p = points[[int(c.split('/')[0]) - 1 for c in line.split()[1:]]]
            facing = np.cross(p[1] - p[0], p[2] - p[0])
            if (np.linalg.norm(facing) > 1e-12 and abs(unit(facing)[0]) > ACROSS
                    and np.all(np.abs(p[:, 0] - forward) < PLANE)):
                wall.append(n)
    assert wall, 'no wall at the hinge in tail.obj'
    assert not any(line == 'usemtl ' + DARK for line in lines), 'tail.obj has faces on %s already' % DARK
    kept = [line for n, line in enumerate(lines) if n not in set(wall)]
    kept.insert(1, WALL)
    with open(TAIL, 'w') as f:
        f.write('\n'.join(kept + ['usemtl ' + DARK] + [lines[n] for n in wall]) + '\n')
    return len(wall)


def main():
    text = open(OBJ).read()
    if MARK in text:
        print('elevator.obj: it is set back from its hinge already')
        return
    assert ROUND not in text, 'elevator.obj holds the round of 27 December: bring back the converted one'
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
    skin = [(n, c) for n, c in faces if n not in walled]
    edge = sorted({k[0] for _, c in wall for k in c})
    forward = round(float(points[edge, 0].mean()), 4)
    held = {k[0] for _, c in skin for k in c}
    edge = [i for i in edge if i in held]           # a few of the wall's points are its own, lying on the skin's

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
        rows = [(points[k[0]], coords[k[1]]) for _, c in skin for k in c if (coords[k[1]][1] > 0.5) == top]
        a = np.array([[p[0], p[2], 1] for p, _ in rows])
        b = np.array([t for _, t in rows])
        fit, *_ = np.linalg.lstsq(a, b, rcond=None)
        assert np.abs(a @ fit - b).max() < 2e-3, 'the skin is not mapped as a plane'
        return fit

    fits = {top: paint(top) for top in (True, False)}

    # Each skin is cut back along its own slope: what lies ahead of the cut goes onto it, in the plane of the skin
    # that holds it, and its corners take the paint that lies at the new place. The edge's points are there, and a
    # point or two that the modeller left a millimetre behind them.
    half = {i: abs(points[i][1] - up) for i in edge}            # half the thickness at the hinge, by the edge's point
    cut = forward - GROOVE
    ahead = sorted(i for i in held if points[i][0] > cut)
    slope = {}
    for _, corners in skin:
        n = facing(corners)
        if n is not None and abs(n[1]) > FLAT and any(points[k[0]][0] <= cut for k in corners):
            for k in corners:
                if points[k[0]][0] > cut:
                    slope.setdefault(k[0], []).append(-n[0] / n[1])     # the skin's rise with each metre forward
    rise = {}
    for i in ahead:
        if i in slope:
            rise[i] = float(np.mean(slope[i]))
        else:                                                   # held by slivers alone: as its neighbour on its skin
            same = [j for j in slope if (points[j][1] > up) == (points[i][1] > up)]
            rise[i] = float(np.mean(slope[min(same, key=lambda j: abs(points[j][2] - points[i][2]))]))
    for i in ahead:
        points[i] = [cut, points[i][1] - (points[i][0] - cut) * rise[i], points[i][2]]
    ahead = set(ahead)
    gone = set()
    for n, corners in skin:
        if all(k[0] in ahead for k in corners):
            q = points[[k[0] for k in corners]]
            longest = max(np.linalg.norm(q[a] - q[b]) for a, b in ((0, 1), (1, 2), (2, 0)))
            if np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) < THIN * longest:
                gone.add(n)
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

    moved = {}                                                     # (point, upper or lower) to its new coordinate
    for n, corners in skin:
        if n in gone or not any(k[0] in ahead for k in corners):
            continue
        again = []
        for k in corners:
            if k[0] in ahead:
                top = coords[k[1]][1] > 0.5
                if (k[0], top) not in moved:
                    moved[k[0], top] = coord(np.array([points[k[0]][0], points[k[0]][2], 1]) @ fits[top])
                k = (k[0], moved[k[0], top], k[2])
            again.append(k)
        lines[n] = 'f ' + ' '.join('%d/%d/%d' % (v + 1, t + 1, m + 1) for v, t, m in again)
    at = [n for n, line in enumerate(lines) if line.startswith('v ')]
    for i in ahead:
        lines[at[i]] = 'v %.5f %.5f %.5f %s' % (*points[i], colours[i])

    place = {}
    plain = coord((0.5, 0.5))                                       # DARK is one colour all over

    def triangle(corners, outward):
        """One triangle of corners (vertex, normal), wound to show from where `outward` points."""
        p = np.array([place[k[0]] for k in corners])
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(n) < 1e-14:
            return
        if n @ outward < 0:
            corners = [corners[0], corners[2], corners[1]]
        out_f.append('f ' + ' '.join('%d/%d/%d' % (v + 1, plain + 1, n + 1) for v, n in corners))

    def corner(at, outward, colour):
        v = vertex(at, colour)
        place[v] = np.asarray(at, float)
        return v, normal(outward)

    fore, flat = np.array([1.0, 0, 0]), np.array([0, 1.0, 0])
    for top in (True, False):
        way = 1 if top else -1
        for side in (1, -1):
            row = sorted((z for (t, z) in stations if t == top and z * side > 0), key=abs)
            sections = []
            for z in row:
                i = stations[top, z]
                radius = max(half[i] - DEEP, LEAST * half[i])
                assert radius > 0.0005, 'the skins meet at the hinge at span %.3f' % z
                back, span = points[i][0], points[i][2]
                assert way * (points[i][1] - up) > radius, 'no shoulder at span %.3f' % z
                # the shoulder, down from the skin's edge; the nose's flat, forward to the hinge; and the quarter
                # round, about it. Each is a strip of its own points, so that each is shaded as it faces.
                shoulder = [corner(points[i], fore, colours[i]), corner([back, up + way * radius, span], fore, colours[i])]
                neck = [corner([back, up + way * radius, span], way * flat, colours[i])]
                arc = []
                for step in range(STEPS + 1):
                    angle = way * math.radians(90 - step * 90 / STEPS)
                    out = np.array([math.cos(angle), math.sin(angle), 0])
                    # At the tip the tailplane's corner is cut away and would not hide the round: the nose ends
                    # flat there, in the hinge's plane.
                    bulge = 0 if z == row[-1] else radius * out[0]
                    arc.append(corner([forward + bulge, up + radius * out[1], span], out, colours[i]))
                sections.append((shoulder, neck + arc[:1], arc, [back, up, span]))
            for a, b in zip(sections, sections[1:]):
                for strip in range(3):
                    for step in range(len(a[strip]) - 1):
                        quad = [a[strip][step], b[strip][step], b[strip][step + 1], a[strip][step + 1]]
                        outward = unit(sum(np.array([float(x) for x in out_vn[k[1] - nn].split()[1:]]) for k in quad))
                        triangle([quad[0], quad[1], quad[2]], outward)
                        triangle([quad[0], quad[2], quad[3]], outward)
            # A cap at each end: a fan about the hinge, over the nose's section.
            for section, outward in ((sections[0], np.array([0, 0, -side])), (sections[-1], np.array([0, 0, side]))):
                shoulder, neck, arc, inner = section
                span = inner[2]
                rim = [inner, place[neck[0][0]]] + [place[k[0]] for k in arc]
                centre = corner([forward, up, span], outward, colours[edge[0]])
                rim = [corner(p, outward, colours[edge[0]]) for p in rim]
                for a, b in zip(rim, rim[1:]):
                    triangle([centre, a, b], outward)

    kept = [line for n, line in enumerate(lines) if n not in walled and n not in gone]
    kept.insert(1, MARK)
    with open(OBJ, 'w') as f:
        f.write('\n'.join(kept + out_v + out_vt + out_vn + ['usemtl ' + DARK] + out_f) + '\n')

    hinge = '%s, %s, %s' % (('%.4f' % forward).rstrip('0'), ('%.4f' % pivot[1]).rstrip('0'), ('%.4f' % up).rstrip('0'))
    with open(JSON, 'w') as f:
        f.write(PIVOT.sub(lambda m: m.group(1) + hinge + m.group(3), table, count=1))
    dark = darken_wall(forward, [line.split()[1] for line in lines if line.startswith('usemtl ')][0])
    print('elevator.obj: a flat wall of %d faces out, its skins cut back %g mm (%d points, %d slivers left out), a nose '
          'of %d faces in a groove, about a hinge at %s (it was at %s); tail.obj: %d faces of its wall on %s' % (
              len(wall), GROOVE * 1e3, len(ahead), len(gone), len(out_f), hinge, ', '.join('%g' % a for a in pivot),
              dark, DARK))


if __name__ == '__main__':
    main()
