#!/usr/bin/env python3
"""
The Fokker Dr.I's parts that wore FlightGear's pale untinted tile, onto the materials the aircraft share: its wires,
the stub tubes on the fuselage's sides, the firewall, the plate under the guns, the wing skids' brackets, the axle's
caps and the tail skid to cast metal, which reads as grey steel on thin parts, and its tyres to rubber. And the crosses
under the lower wing, which shared the upper wing's white field, take the right half of dr1trans.png, where crosses.py
draws a cross with a white border and nothing about it; and the tail's undersides take texels of the undersides'
paint. Run after a conversion, before acsurfaces.py; run again it
moves nothing.

    finishes.py

Run with Python's -I; needs numpy, scipy and Pillow.
"""
import os, sys, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import materials

AIRCRAFT = 'fokker-dr1'
MOVES = [('dirtmap', 'casting'), ('dirtmap_1a1511', 'rubber')]

FOLDER = os.path.join(materials.MODELS, 'aircraft', AIRCRAFT)


def skids():
    """The wing skids wore the cockpit's wood tinted magenta, and read red: they take the wood untinted."""
    old, new = ('usemtl aircraft/%s/%s' % (AIRCRAFT, m) for m in ('wood1_ee80ee', 'wood1'))
    for name in ('wing-left.obj', 'wing-right.obj'):
        path = os.path.join(FOLDER, name)
        text = open(path).read()
        if old + '\n' in text:
            open(path, 'w').write(text.replace(old + '\n', new + '\n'))
        print('%s: %d wing skids to plain wood' % (name, text.count(old + '\n')))


def centre():
    """The propeller and its hub are round about a point 2 mm off the axis that they turn about, and wobble: each
    moves onto it, by the middle of the biggest circle that it is round in (pfalz-d3/finishes.py's centre_hub)."""
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    import acaxes
    for name in ('propeller.obj', 'propeller-hub.obj'):
        path = os.path.join(FOLDER, name)
        verts, faces = acaxes.read_obj(path)
        rounds = [r for r in (acaxes.round_mesh(m[:, 1:3]) for m in acaxes.meshes(verts, faces)) if r]
        c = max(rounds, key=lambda r: r[1])[0] if rounds else np.zeros(2)
        if np.linalg.norm(c) < 0.0002:
            print('%s: on its axis' % name)
            continue
        out = []
        for line in open(path).read().split('\n'):
            t = line.split()
            if t and t[0] == 'v':
                t[2], t[3] = '%.5f' % (float(t[2]) - c[1]), '%.5f' % (float(t[3]) - c[0])
                line = ' '.join(t)
            out.append(line)
        open(path, 'w').write('\n'.join(out))
        print('%s: moved %.1f mm onto its axis' % (name, 1000 * np.linalg.norm(c)))


def wheels():
    """Each wheel is round about a point 1.5 to 2.5 mm off the axle it turns about, and wobbles: each connected piece
    of wheels.obj moves onto the middle of the circle it is round in (acaxes.round_mesh, across the axle, which is
    the aircraft's left; the file's axes are x, up, left, and aircraft.json's x, left, up)."""
    import numpy as np
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    import acaxes
    path = os.path.join(FOLDER, 'wheels.obj')
    lines = open(path).read().split('\n')
    at = [n for n, l in enumerate(lines) if l.startswith('v ')]
    p = np.array([[float(a) for a in lines[n].split()[1:4]] for n in at])
    key, parent = {}, []
    ids = []
    for q in p:
        k = tuple(np.round(q, 5))
        if k not in key:
            key[k] = len(parent)
            parent.append(len(parent))
        ids.append(key[k])

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for line in lines:
        if line.startswith('f '):
            c = [ids[int(t.split('/')[0]) - 1] for t in line.split()[1:]]
            for a, b in zip(c, c[1:]):
                ra, rb = find(a), find(b)
                if ra != rb:
                    parent[ra] = rb
    members = {}
    for i in range(len(p)):
        members.setdefault(find(ids[i]), []).append(i)
    u, v = acaxes.across((0, 1, 0))
    pivot = np.array((2.1707, 0.0, -1.16396))
    moved = 0
    for group in members.values():
        mine = np.array([(p[i][0], p[i][2], p[i][1]) for i in group])
        rel = np.unique(np.round(mine, 5), axis=0) - pivot
        found = acaxes.round_mesh(np.stack([rel @ u, rel @ v], axis=1))
        if not found or np.linalg.norm(found[0]) < 0.0002:
            continue
        shift = -(found[0][0] * u + found[0][1] * v)
        for i in group:
            p[i] = p[i] + np.array((shift[0], shift[2], shift[1]))
            rest = lines[at[i]].split()[4:]
            lines[at[i]] = ' '.join(['v'] + ['%.6f' % a for a in p[i]] + rest)
        moved += 1
    if moved:
        open(path, 'w').write('\n'.join(lines))
    print('wheels.obj: %d round pieces moved onto their axle' % moved)


def tail_skid():
    """The tail skid wore cast grey; the replicas' is bare ash like the wing skids (carlson's 403/17 photographs)."""
    path = os.path.join(FOLDER, 'tail.obj')
    text = open(path).read()
    old, new = 'usemtl aircraft/common/casting\n', 'usemtl aircraft/%s/wood1\n' % AIRCRAFT
    if old in text:
        open(path, 'w').write(text.replace(old, new))
    print('tail.obj: %d tail skid group to ash' % text.count(old))


def under_crosses():
    """Moves the faces of dr1trans that lie under the lower wing half the sheet to the right."""
    for name in ('wing-left.obj', 'wing-right.obj'):
        path = os.path.join(FOLDER, name)
        lines = open(path).read().split('\n')
        v = [l.split() for l in lines if l.startswith('v ')]
        vt = [l.split() for l in lines if l.startswith('vt ')]
        added, moved, material = [], 0, None
        for n, line in enumerate(lines):
            if line.startswith('usemtl '):
                material = line.split()[1]
            if not line.startswith('f ') or material != 'aircraft/%s/dr1trans' % AIRCRAFT:
                continue
            corners = [c.split('/') for c in line.split()[1:]]
            if max(float(v[int(c[0]) - 1][2]) for c in corners) > 0.0 or \
                    max(float(vt[int(c[1]) - 1][1]) for c in corners) > 0.5:
                continue                # the upper wing's, or moved already
            for c in corners:
                u, w = vt[int(c[1]) - 1][1:3]
                added.append('vt %.5f %s' % (float(u) + 0.5, w))
                c[1] = str(len(vt) + len(added))
            lines[n] = 'f ' + ' '.join('/'.join(c) for c in corners)
            moved += 1
        if moved:
            while lines and not lines[-1]:
                lines.pop()
            open(path, 'w').write('\n'.join(lines + added) + '\n')
        print('%s: %d faces of the crosses under the lower wing moved' % (name, moved))


# Where the tailplane's and elevators' undersides go in the skin, in texels of a sheet 2048 square (x0, y0, x1, y1):
# inside the axle wing's underside, which the factory finish and every livery paint as the wings' undersides.
UNDER = (1075, 120, 1225, 480)


def tail_under():
    """The tailplane's and the elevators' undersides shared their tops' texels, and so their paint: olive below,
    where every other underside is pale blue. Their faces are laid flat, small, in a patch of underside."""
    import numpy as np
    x0, y0, x1, y1 = UNDER
    for name in ('tail.obj', 'elevator.obj'):
        path = os.path.join(FOLDER, name)
        lines = open(path).read().split('\n')
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
        added, moved, material = [], 0, None
        for n, line in enumerate(lines):
            if line.startswith('usemtl '):
                material = line.split()[1]
            if not line.startswith('f ') or material != 'aircraft/%s/dr1' % AIRCRAFT:
                continue
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            normal = np.cross(p[1] - p[0], p[2] - p[0])
            normal /= max(np.linalg.norm(normal), 1e-9)
            if normal[1] > -0.9 or p[:, 1].mean() < 0.2 or p[:, 0].mean() > -0.6:
                continue                # not an underside of the tail
            u, w = vt[[int(c[1]) - 1 for c in corners]].mean(0) * 2048
            if x0 <= u <= x1 and y0 <= 2048 - w <= y1:
                continue                # moved already
            for c, q in zip(corners, p):
                col = x0 + (q[0] + 2.45) / 1.85 * (x1 - x0)
                row = y0 + (q[2] + 1.5) / 3.0 * (y1 - y0)
                added.append('vt %.5f %.5f' % (col / 2048, 1 - row / 2048))
                c[1] = str(len(vt) + len(added))
            lines[n] = 'f ' + ' '.join('/'.join(c) for c in corners)
            moved += 1
        if moved:
            while lines and not lines[-1]:
                lines.pop()
            open(path, 'w').write('\n'.join(lines + added) + '\n')
        print('%s: %d faces under the tail moved to the undersides\' paint' % (name, moved))


if __name__ == '__main__':
    for source, name in MOVES:
        materials.assign(AIRCRAFT, 'aircraft/%s/%s' % (AIRCRAFT, source), name)
    skids()
    centre()
    wheels()
    tail_skid()
    under_crosses()
    tail_under()
