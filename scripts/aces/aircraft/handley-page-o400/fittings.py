#!/usr/bin/env python3
"""
The Handley Page O/400's small fittings, in the shipped OBJs: its gun rings, its cockpit's wood, its instrument board
and its wheels' covers.

- The gun rings. The gunners' ring was the Albatros C.III's, pale, of nine sides, and thin: over the nose cockpit, whose
  rim is 13 cm below where the gunner's hands put it, it hung in the air as a pale arc. Here the ring is drawn anew, round,
  of the shared blued steel, as the gun is: nose-post.obj stands on a steel collar that reaches down to the cockpit's
  rim, and dorsal-post.obj, which lies on the fuselage's skin, has none. The pillar that the gun turns on is as it was.
- The cockpit's wood. It was one picture of a plank stretched over every wall, in swirls: the walls take the shared pine,
  flat across each wall, its grain fore and aft.
- The instrument board. It wore a small picture of wood, stretched, with two dials and a slot. It is painted afresh,
  dark varnished mahogany with its screws, and four more dials stand on it: copies of the model's own two, as the
  bomber had its gauges in pairs, an engine each.
- The wheels' covers, which wore a stained patch of the old sheet: covers, plain doped fabric, drawn over the spokes.

    fittings.py

Run it after finishes.py, and acocclusion.py after it. Run with Python's -I; needs numpy and Pillow. Run it again and
nothing moves.
"""
import glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wartime, finishes
from wartime import Obj, FOLDER, M, ridge
from acmaps import noise, write_material

UNITS = 64.0                                    # a gun's and a post's, to the metre
STEEL, PINE = 'materials/gunsteel', 'woods/pine'
STEEL_TILE, PINE_TILE = 0.25, 1.6               # the metres that one repeat of each covers

# The ring, in the gunner's axes and in metres: its centre forward and to the left of his grip, its radii, its top and
# its underside; the collar's radii and depth; and the pillar's box, which is the Albatros's.
CENTRE = (-0.1803, 0.0006)
INNER, OUTER = 0.3275, 0.3853
TOP, UNDER = -0.0727, -0.0954
COLLAR = (0.340, 0.362, 0.175)
PILLAR = ((0.16151, -0.08593, -0.01223), (0.19570, 0.07646, 0.00985))
SIDES = 40

DIALS = '# fittings.py: the board\'s dials'
# what stands on the board: the model's instrument, and how far toward the left wing its copy stands from it
COPIES = (('asi', 0.265), ('alt', -0.275), ('asi', 0.56), ('asi', -0.16))
BOARD = (1024, 512)                             # the board's picture
BOARD_AT = ((-0.53, 1.06), (-0.49, 0.345))      # its left edge and width, its foot and height, in metres
COVER = 0.30                                    # a wheel cover's radius, to the picture's edge


# --- the gun rings ------------------------------------------------------------------------------------------------------

def post(collar):
    """A post's lines: the pillar, the ring, and the collar beneath it if it has one."""
    v, vt, vn, f = [], [], [], []

    def quad(points, normal, grey, uv):
        base = len(v)
        for p in points:
            v.append('v %.5f %.5f %.5f %.2f %.2f %.2f' % (p[0] * UNITS, p[1] * UNITS, p[2] * UNITS, grey, grey, grey))
            vt.append('vt %.5f %.5f' % uv(p))
        vn.append('vn %.4f %.4f %.4f' % tuple(normal))
        n = len(vn)
        a, b, c = (np.array(points[i]) for i in range(3))
        order = (1, 2, 3, 4) if np.cross(b - a, c - a) @ np.array(normal) > 0 else (4, 3, 2, 1)
        f.append('f ' + ' '.join('%d/%d/%d' % (base + i, base + i, n) for i in order))

    flat = lambda p: (p[0] / STEEL_TILE, p[2] / STEEL_TILE)
    (x0, y0, z0), (x1, y1, z1) = PILLAR
    for normal, pts in (((-1, 0, 0), [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)]),
                        ((1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]),
                        ((0, 0, -1), [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]),
                        ((0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
                        ((0, 1, 0), [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)])):
        quad(pts, normal, 0.9, lambda p: (p[1] / STEEL_TILE, (p[0] + p[2]) / STEEL_TILE))

    def at(radius, angle, up):
        return (CENTRE[0] + radius * np.cos(angle), up, CENTRE[1] + radius * np.sin(angle))

    def wall(radius, top, foot, outward, grey):
        girth = lambda p, a: (a * radius / STEEL_TILE, p[1] / STEEL_TILE)
        for i in range(SIDES):
            a, b = 2 * np.pi * i / SIDES, 2 * np.pi * (i + 1) / SIDES
            mid = (a + b) / 2
            pts = [at(radius, a, foot), at(radius, b, foot), at(radius, b, top), at(radius, a, top)]
            angles = iter((a, b, b, a))
            quad(pts, (outward * np.cos(mid), 0, outward * np.sin(mid)), grey, lambda p: girth(p, next(angles)))

    def face(inner, outer, up, normal, grey):
        for i in range(SIDES):
            a, b = 2 * np.pi * i / SIDES, 2 * np.pi * (i + 1) / SIDES
            quad([at(inner, a, up), at(outer, a, up), at(outer, b, up), at(inner, b, up)], normal, grey, flat)

    face(INNER, OUTER, TOP, (0, 1, 0), 1.0)
    face(INNER, OUTER, UNDER, (0, -1, 0), 0.5)
    wall(OUTER, TOP, UNDER, 1, 0.85)
    wall(INNER, TOP, UNDER, -1, 0.7)
    if collar:
        inner, outer, deep = COLLAR
        wall(outer, UNDER, UNDER - deep, 1, 0.8)
        wall(inner, UNDER, UNDER - deep, -1, 0.55)
        face(inner, outer, UNDER - deep, (0, -1, 0), 0.5)
    head = '# The gunner\'s ring and pillar, of blued steel, by fittings.py: the gunner\'s axes, %d units to the metre' % UNITS
    return '\n'.join([head] + v + vt + vn + ['usemtl ' + STEEL] + f) + '\n'


def rings():
    said = []
    for name, collar in (('nose-post.obj', True), ('dorsal-post.obj', False)):
        path, text = os.path.join(FOLDER, name), post(collar)
        # (acocclusion.py bakes its shade into the corners' greys afterwards: those apart, is it the same?)
        plain = lambda t: [' '.join(l.split()[:4]) if l.startswith('v ') else l for l in t.split('\n')]
        if not os.path.exists(path) or plain(open(path).read()) != plain(text):
            open(path, 'w').write(text)
            said.append(name)
    return said


# --- the cockpit's wood -------------------------------------------------------------------------------------------------

def walls(obj):
    """The interior's wooden faces, which draw the upper half of its picture, to the shared pine."""
    kept, out = [], obj.groups.setdefault(PINE, [])
    moved = 0
    for face in obj.groups.get(M + 'interior', []):
        if np.mean([obj.t[c[1] - 1][1] for c in face]) <= 0.5:
            kept.append(face)
            continue
        n = np.abs(obj.facing(face))
        axes = (2, 1) if n[0] >= max(n[1], n[2]) else (0, 2) if n[1] >= n[2] else (0, 1)
        out.append([(v, obj.texture((round(obj.p[v - 1][axes[0]] / PINE_TILE + 0.23, 5),
                                     round(obj.p[v - 1][axes[1]] / PINE_TILE + 0.41, 5))), k) for v, _, k in face])
        moved += 1
    if moved:
        obj.groups[M + 'interior'] = kept
    return moved


# --- the instrument board -----------------------------------------------------------------------------------------------

def board(obj):
    """The board's faces flat on its picture, and the dials' copies."""
    (left, wide), (foot, tall) = BOARD_AT
    obj.groups[M + 'panel'] = [
        [(v, obj.texture((round(float(np.clip((obj.p[v - 1][2] - left) / wide, 0.002, 0.998)), 5),
                          round(float(np.clip((obj.p[v - 1][1] - foot) / tall, 0.002, 0.998)), 5))), n)
         for v, _, n in face] for face in obj.groups[M + 'panel']]
    if DIALS in obj.head:
        return 0
    added = 0
    first = {m: list(obj.groups[m]) for m in (M + 'alt', M + 'asi', M + 'glass_ffffff')}     # the model's own
    for name, shift in COPIES:
        faces = first[M + name]
        p = np.array([obj.p[c[0] - 1] for face in faces for c in face])
        low, high = p.min(0) - 0.01, p.max(0) + 0.01
        for material in (M + name, M + 'glass_ffffff'):
            new, copy = {}, []
            for face in first[material]:
                q = np.array([obj.p[c[0] - 1] for c in face])
                if (q < low).any() or (q > high).any():
                    continue
                corners = []
                for v, t, n in face:
                    if v not in new:
                        words = obj.v[v - 1].split()
                        words[3] = '%.6f' % (float(words[3]) + shift)
                        obj.v.append(' '.join(words))
                        obj.p.append(obj.p[v - 1] + (0, 0, shift))
                        new[v] = len(obj.v)
                    corners.append((new[v], t, n))
                copy.append(corners)
            obj.groups[material] += copy
            added += len(copy)
    obj.head.append(DIALS)
    return added


def paint_board():
    """Mahogany, varnished dark, its grain across the cockpit, with a moulding about its edge and its screws."""
    w, h = BOARD
    grain = noise((h, w), (1.4, 55), 3101)
    fine = noise((h, w), (0.8, 14), 3102)
    broad = noise((h, w), (26, 110), 3103)
    ys, xs = np.mgrid[0:h, 0:w]
    v = ys / h
    figure = np.sin((v * 30 + 1.3 * grain + 0.8 * broad) * 2 * np.pi)
    tone = 1 + 0.07 * figure + 0.08 * grain + 0.04 * fine + 0.07 * broad
    colour = np.array((70.0, 40.0, 24.0)) * tone[..., None]
    height = 0.2 * figure + 0.2 * grain
    shine = 40 * (1 + 0.06 * grain)
    edge = np.minimum(np.minimum(xs, w - 1 - xs), np.minimum(ys, h - 1 - ys)).astype(np.float32)
    moulding = ridge(edge - 14, 5.0)
    colour *= (1 - 0.3 * moulding)[..., None]
    height -= 1.2 * moulding
    brass = np.array((120.0, 92.0, 44.0))
    for sx in (40, w // 3, 2 * w // 3, w - 40):
        for sy in (36, h - 36):
            d = np.hypot(xs - sx, ys - sy)
            head = np.clip((7.0 - d) / 1.5, 0, 1)
            slot = head * (np.abs((xs - sx) + (ys - sy)) < 1.6)
            colour = colour * (1 - head[..., None]) + brass * head[..., None] * (1 - 0.6 * slot[..., None])
            height += 1.5 * np.clip((7.0 - d) / 7.0, 0, 1) - 1.0 * slot
            shine = shine * (1 - head) + 110 * head
    write_material(FOLDER, M, 'panel', colour, height, np.dstack((shine,) * 3), 150, (1.0, 1.5, 2.0))
    with open(os.path.join(FOLDER, 'panel.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %spanel\n\troughness 1\n\thardness 1.5\n\tspecularity 2\n\tnormalmap %spanel_norm\n'
                '\tspecularmap %spanel_spec\n}\n' % (M, M, M))
    stale = os.path.join(FOLDER, 'panel_spec.jpg')
    if os.path.exists(stale):
        os.remove(stale)


# --- the wheels' covers -------------------------------------------------------------------------------------------------

def covers(obj, at):
    """Each wheel's cover flat on the covers' picture, about its own middle."""
    faces = finishes.take(obj, at, lambda parts, p, n: finishes.named(parts, 'roue'))
    out = obj.groups.setdefault(M + 'covers', [])
    for group in finishes.components(obj, faces):
        p = np.array([obj.p[c[0] - 1] for face in group for c in face])
        middle = (p.min(0) + p.max(0)) / 2
        for face in group:
            out.append([(v, obj.texture((round(0.5 + (obj.p[v - 1][0] - middle[0]) / (2 * COVER), 5),
                                         round(0.5 + (obj.p[v - 1][1] - middle[1]) / (2 * COVER), 5))), n)
                        for v, _, n in face])
    return len(faces)


def paint_covers():
    """Doped linen in the bomber's colour, drawn tight over the spokes, with the hub's cap at its middle."""
    n = 512
    ys, xs = np.mgrid[0:n, 0:n]
    r = np.hypot(xs - n / 2 + 0.5, ys - n / 2 + 0.5) / (n / 2) * COVER
    angle = np.arctan2(ys - n / 2 + 0.5, xs - n / 2 + 0.5)
    cloud = noise((n, n), 60, 3201)
    mottle = noise((n, n), 14, 3202)
    colour = np.array((67.0, 64.0, 50.0)) * (1 + 0.04 * cloud + 0.025 * mottle)[..., None]
    spokes = ridge(np.abs((angle / (2 * np.pi) * 16 + 0.5) % 1 - 0.5) * r * 2 * np.pi / 16, 0.006) * (r > 0.05)
    height = 0.5 * spokes + 6.0 * np.clip(1 - r / COVER, 0, 1)                    # a shallow cone, the spokes showing
    colour *= (1 + 0.02 * spokes)[..., None]
    cap = np.clip((0.035 - r) / 0.003, 0, 1)
    colour = colour * (1 - cap[..., None]) + np.array((38.0, 38.0, 36.0)) * cap[..., None]
    height += 1.5 * cap
    shine = 25 + 2.5 * cloud + 30 * cap
    write_material(FOLDER, M, 'covers', colour, height, np.dstack((shine,) * 3), 72, (1.5, 1.0, 3.25))
    with open(os.path.join(FOLDER, 'covers.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %scovers\n\troughness 1.5\n\thardness 1\n\tspecularity 3.25\n\tnormalmap %scovers_norm\n'
                '\tspecularmap %scovers_spec\n}\n' % (M, M, M))


def main():
    at = wartime.parts_at()
    said = rings()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        if path.endswith(('-gun.obj', '-post.obj')):
            continue
        obj = Obj(path)
        did = []
        if obj.groups.get(M + 'interior'):
            did.append(walls(obj))
        if obj.groups.get(M + 'panel'):
            did.append(board(obj))
        if obj.groups.get(finishes.SKIN):
            did.append(covers(obj, at))
        obj.groups = {k: v for k, v in obj.groups.items() if v}
        if obj.write() and any(did):
            said.append(os.path.basename(path))
    paint_board()
    paint_covers()
    print(('fitted: ' + ', '.join(said)) if said else 'every fitting is in its place')


if __name__ == '__main__':
    main()
