#!/usr/bin/env python3
"""
The Handley Page O/400's small fittings, in the shipped OBJs: its gun rings, its cockpit's wood, its instrument board
and its wheels' covers.

- The gun rings. The gunners' ring was the Albatros C.III's, pale, of nine sides, and held where the gunner's hands
  are: over the nose cockpit, whose rim is 13 cm lower, it hung in the air as a pale arc. A Scarff ring lies flat on the
  cockpit's rim and carries its gun over it on a bow of steel tube. So the rings are the airframe's here, round, thin and
  near black (ring), the nose's on its cockpit's rim and the dorsal one on the skin about the hatch; and each post
  (nose-post.obj, dorsal-post.obj), which the game turns with the gunner, is the bow, from its two feet on the ring to the
  gun's pivot, with the toothed quadrant at its side. The gun and the gunner's hands are where they were.
- The cockpit's wood. It was one picture of a plank stretched over every wall, in swirls: the walls take the shared pine,
  flat across each wall, its grain fore and aft.
- The instrument board. It wore a small picture of wood, stretched, with two dials and a slot. It is painted afresh,
  dark varnished mahogany with its screws, and four more dials stand on it: copies of the model's own two, as the
  bomber had its gauges in pairs, an engine each.
- The exhaust pipes, which wore the shared cast metal and read blue in the shade: exhaust, burnt and rusted steel.
- The wheels' covers, which wore a stained patch of the old sheet: covers, plain doped fabric, drawn over the spokes.

    fittings.py

Run it after finishes.py, and acocclusion.py after it. Run with Python's -I; needs numpy and Pillow. Run it again and
nothing moves.
"""
import glob, math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wartime, finishes
from wartime import Obj, FOLDER, M, ridge
from acmaps import noise, write_material

UNITS = 64.0                                    # a gun's and a post's, to the metre
PINE = 'aircraft/common/pine'
PINE_TILE = 1.6                                 # the metres that one repeat of it covers

# The gun rings, which lie on the airframe: each one's middle along the fuselage, its top, and its radii. The nose's is
# on the cockpit's rim, the dorsal one on the skin about the hatch. And the gunners' seats (along, up), as aircraft.json
# has them, the grip that the game puts a post at (PM_GUNNER_GRIP), and the gun's pivot in the post's axes.
RINGS = ((9.05, -0.238, 0.385, 0.44), (2.0, 0.427, 0.3275, 0.385))
SEATS = ((9.05, -0.5553), (2.0, -0.08))
GRIP = (0.15, 0.58)
PIVOT = (0.1786, 0.076)
THICK = 0.022
SIDES = 40
RINGED = '# fittings.py: the gun rings'

DIALS = '# fittings.py: the board\'s dials'
# what stands on the board: the model's instrument, and how far toward the left wing its copy stands from it
# each copy: the dial it is taken from, how far left it goes, its quarter of the gauges' picture (across, up), and how
# far its needle turns from upright, anticlockwise as the pilot sees it: the aircraft stands on the ground, its engines
# stopped, so the tachometer and the oil are at their lowest marks and the radiator at about 10
COPIES = (('asi', 0.265, (0, 1), 0), ('asi', 0.135, (1, 0), 108), ('asi', 0.56, (1, 1), 135), ('asi', -0.16, (0, 0), 135))
GAUGES = 1024                                   # the gauges' picture: compass and tachometer above, oil and radiator below
LETTERS = os.path.join(FOLDER, '..', '..', '..', 'ui', 'fonts', 'LibreFranklin-SemiBold.ttf')    # aces-data's own
BOARD = (1024, 512)                             # the board's picture
BOARD_AT = ((-0.53, 1.06), (-0.49, 0.345))      # its left edge and width, its foot and height, in metres
COVER = 0.30                                    # a wheel cover's radius, to the picture's edge


# --- the gun rings ------------------------------------------------------------------------------------------------------

def tube(quad, path, radius, sides=6, grey=0.85):
    """A tube along a path of points."""
    path = [np.array(q, float) for q in path]
    frames = []
    for i, q in enumerate(path):
        along = path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]
        along /= np.linalg.norm(along)
        a = np.cross(along, (1.0, 0.0, 0.0) if abs(along[0]) < 0.9 else (0.0, 1.0, 0.0))
        a /= np.linalg.norm(a)
        frames.append((q, a, np.cross(along, a)))
    for (q0, a0, b0), (q1, a1, b1) in zip(frames, frames[1:]):
        for k in range(sides):
            t0, t1 = 2 * np.pi * k / sides, 2 * np.pi * (k + 1) / sides
            mid = (t0 + t1) / 2
            rim = lambda q, a, b, t: q + radius * (np.cos(t) * a + np.sin(t) * b)
            quad([rim(q0, a0, b0, t0), rim(q1, a1, b1, t0), rim(q1, a1, b1, t1), rim(q0, a0, b0, t1)],
                 np.cos(mid) * a0 + np.sin(mid) * b0, grey)


def post(foot, half):
    """A post's lines: the bow of steel tube that carries the gun over its ring, from its two feet on the ring, `half`
    to either side at `foot` (ahead of the grip, above it), to the gun's pivot; the pivot's block; and the toothed
    quadrant that holds the bow up, at its left foot."""
    v, vt, vn, f = [], [], [], []

    def quad(points, normal, grey):
        base = len(v)
        normal = np.array(normal, float)
        axes = (2, 1) if abs(normal[0]) >= max(abs(normal[1]), abs(normal[2])) else (0, 2) if abs(normal[1]) >= abs(normal[2]) \
            else (0, 1)
        for q in points:
            v.append('v %.5f %.5f %.5f %.2f %.2f %.2f' % (q[0] * UNITS, q[1] * UNITS, q[2] * UNITS, grey, grey, grey))
            vt.append('vt %.5f %.5f' % (0.5 + q[axes[0]], 0.5 + q[axes[1]]))
        vn.append('vn %.4f %.4f %.4f' % tuple(normal / (np.linalg.norm(normal) + 1e-12)))
        a, b, c = (np.array(points[i], float) for i in range(3))
        order = (1, 2, 3, 4) if np.cross(b - a, c - a) @ normal > 0 else (4, 3, 2, 1)
        f.append('f ' + ' '.join('%d/%d/%d' % (base + i, base + i, len(vn)) for i in order))

    x, y = foot
    middle, top = np.array((x, y, 0.0)), np.array((PIVOT[0], PIVOT[1] - 0.03, 0.0))
    bow = [middle + (top - middle) * np.cos(t) + np.array((0.0, 0.0, half)) * np.sin(t)
           for t in np.linspace(-np.pi / 2, np.pi / 2, 21)]
    tube(quad, bow, 0.013)
    (x0, y0, z0), (x1, y1, z1) = (PIVOT[0] - 0.02, PIVOT[1] - 0.05, -0.016), (PIVOT[0] + 0.02, PIVOT[1], 0.016)
    for normal, pts in (((-1, 0, 0), [(x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)]),
                        ((1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]),
                        ((0, 0, -1), [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)]),
                        ((0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
                        ((0, 1, 0), [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)]),
                        ((0, -1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)])):
        quad(pts, normal, 0.9)
    # the quadrant: a quarter of a toothed arc about the left foot, in the plane fore and aft, both its sides
    reach = 0.6 * float(np.hypot(top[0] - x, top[1] - y))
    lean = np.arctan2(top[1] - y, top[0] - x)
    arc = np.linspace(lean - 0.2, np.pi / 2 + 0.5, 9)
    z = half - 0.02
    for a0, a1 in zip(arc, arc[1:]):
        rim = lambda r, a: (x + r * np.cos(a), y + r * np.sin(a), z)
        pts = [rim(reach - 0.022, a0), rim(reach, a0), rim(reach, a1), rim(reach - 0.022, a1)]
        quad(pts, (0, 0, 1), 0.8)
        quad(pts, (0, 0, -1), 0.6)
    head = '# The bow that carries the gunner\'s gun over its ring, by fittings.py: the gunner\'s axes, %d units to the metre' \
        % UNITS
    return '\n'.join([head] + v + vt + vn + ['usemtl ' + M + 'ring'] + f) + '\n'


def posts():
    said = []
    for name, (centre, top, inner, outer), seat in zip(('nose-post.obj', 'dorsal-post.obj'), RINGS, SEATS):
        # the bow's feet on the ring, to either side of its middle, in the gunner's axes
        foot = (centre - seat[0] - GRIP[0], top - seat[1] - GRIP[1])
        path, text = os.path.join(FOLDER, name), post(foot, (inner + outer) / 2)
        # (acocclusion.py bakes its shade into the corners' greys afterwards: those apart, is it the same?)
        plain = lambda t: [' '.join(l.split()[:4]) if l.startswith('v ') else l for l in t.split('\n')]
        if not os.path.exists(path) or plain(open(path).read()) != plain(text):
            open(path, 'w').write(text)
            said.append(name)
    return said


def rings(obj):
    """The rings themselves, which are the airframe's: flat on the nose cockpit's rim and on the skin about the dorsal
    hatch, closed all the way round."""
    if RINGED in obj.head:
        return 0
    out = obj.groups.setdefault(M + 'ring', [])
    for centre, top, inner, outer in RINGS:
        foot = top - THICK
        at = lambda r, a, up: (centre + r * np.cos(a), up, r * np.sin(a))
        for i in range(SIDES):
            a, b = 2 * np.pi * i / SIDES, 2 * np.pi * (i + 1) / SIDES
            mid = (a + b) / 2
            for pts, normal in (([at(inner, a, top), at(outer, a, top), at(outer, b, top), at(inner, b, top)], (0, 1, 0)),
                                ([at(outer, a, foot), at(outer, b, foot), at(outer, b, top), at(outer, a, top)],
                                 (np.cos(mid), 0, np.sin(mid))),
                                ([at(inner, a, foot), at(inner, b, foot), at(inner, b, top), at(inner, a, top)],
                                 (-np.cos(mid), 0, -np.sin(mid))),
                                ([at(inner, a, foot), at(outer, a, foot), at(outer, b, foot), at(inner, b, foot)], (0, -1, 0))):
                pts = pts if np.cross(np.subtract(pts[1], pts[0]), np.subtract(pts[2], pts[0])) @ np.array(normal) > 0 \
                    else pts[::-1]
                uv = (lambda q: (0.5 + q[0] - centre, 0.5 + q[2])) if normal[1] else (lambda q: (0.5 + q[1], 0.5 + q[2] + q[0]))
                c = [obj.corner(q, uv(q), normal) for q in pts]
                out += [[c[0], c[1], c[2]], [c[0], c[2], c[3]]]
    obj.head.append(RINGED)
    return 2 * 4 * SIDES * len(RINGS)


def pipes(obj):
    """The exhaust pipes, which wore the shared cast metal and read blue in the shade, to their own material: all of
    that metal but the propellers' bosses."""
    if obj.path.endswith('-hub.obj') or not obj.groups.get(finishes.CASTING):
        return 0
    faces = obj.groups.pop(finishes.CASTING)
    obj.groups.setdefault(finishes.EXHAUST, []).extend(faces)
    return len(faces)


def paint_exhaust():
    """Steel pipe that has run hot: one even, dark grey-brown, dull, with no patches (patches and scale on a tile that
    repeats round a thin pipe read as wicker). A tile of 25 cm."""
    n = 256
    fine = noise((n, n), 2.5, 3403)
    colour = np.array((47.0, 41.0, 37.0)) * (1 + 0.03 * fine)[..., None]
    shine = np.full((n, n), 56.0)        # a reflectance of 0.04: burnt steel is not bare, and the .mat has no metal flag
    write_material(FOLDER, M, 'exhaust', colour, 0.12 * fine, np.dstack((shine,) * 3), 60, (1.5, 1.0))
    with open(os.path.join(FOLDER, 'exhaust.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %sexhaust\n\troughness 1.5\n\tspecularity 1\n\tnormalmap %sexhaust_norm\n'
                '\tspecularmap %sexhaust_spec\n}\n' % (M, M, M))


def paint_ring():
    """Steel, blacked, as the gun is: dark enough not to read blue under the sky."""
    n = 128
    mottle = noise((n, n), 10, 3301)
    colour = np.array((19.0, 19.0, 20.0)) * (1 + 0.08 * mottle)[..., None]
    shine = 43.2 * (1 + 0.1 * mottle)        # a reflectance
    write_material(FOLDER, M, 'ring', colour, 0.15 * mottle, np.dstack((shine,) * 3), 90, (1.0, 1.0))
    with open(os.path.join(FOLDER, 'ring.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %sring\n\troughness 1\n\tspecularity 1\n\tnormalmap %sring_norm\n'
                '\tspecularmap %sring_spec\n}\n' % (M, M, M))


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
    gauges = obj.groups.setdefault(M + 'gauges', [])
    for name, shift, (qx, qy), turn in COPIES:
        faces = first[M + name]
        needle, hub = set(), None           # the needle is the dial's narrow part; its hub is the face's middle
        for part in finishes.components(obj, faces):
            q = np.array([obj.p[c[0] - 1] for face in part for c in face])
            uv = np.array([obj.t[c[1] - 1] for face in part for c in face], dtype=float)
            if np.ptp(q[:, 2]) < 0.01:
                needle = {c[0] for face in part for c in face}
            elif uv[:, 0].mean() > 0.5 and uv[:, 1].mean() > 0.5 and np.ptp(q[:, 0]) < 0.001:
                hub = (q.min(0) + q.max(0)) / 2
        cos, sin = math.cos(math.radians(turn)), math.sin(math.radians(turn))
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
                        at = np.array(obj.p[v - 1], dtype=float)
                        if v in needle and turn and hub is not None:
                            up, left = at[1] - hub[1], at[2] - hub[2]
                            at[1], at[2] = hub[1] + up * cos - left * sin, hub[2] + up * sin + left * cos
                            words[2] = '%.6f' % at[1]
                        at[2] += shift
                        words[3] = '%.6f' % at[2]
                        obj.v.append(' '.join(words))
                        obj.p.append(at)
                        new[v] = len(obj.v)
                    corners.append((new[v], t, n))
                uv = np.array([obj.t[t - 1] for _, t, _ in corners], dtype=float)
                if material == M + name and uv[:, 0].mean() > 0.5 and uv[:, 1].mean() > 0.5:     # the dial's own face
                    gauges.append([(v, obj.texture((round(float(obj.t[t - 1][0]) - 0.5 + 0.5 * qx, 5),
                                                    round(float(obj.t[t - 1][1]) - 0.5 + 0.5 * qy, 5))), n)
                                   for v, t, n in corners])
                else:
                    copy.append(corners)
            obj.groups[material] += copy
            added += len(copy)
    obj.head.append(DIALS)
    return added


def paint_gauges():
    """The faces of the four dials that were copies: a compass, a tachometer, and the oil's and the radiator's gauges, white
    on black, each on its quarter of one picture, about that quarter's middle as the model's own dials are."""
    from PIL import Image, ImageDraw, ImageFont
    q = 1024                                    # drawn at twice the size, then halved
    sheet = Image.new('L', (2 * q, 2 * q), 0)

    def dial(qx, qy, low, high, step, minor, name, unit, scale=1):
        im = Image.new('L', (q, q), 0)
        d = ImageDraw.Draw(im)
        c, r = q / 2, 0.44 * q
        big, small = ImageFont.truetype(LETTERS, int(0.075 * q)), ImageFont.truetype(LETTERS, int(0.05 * q))
        d.arc((c - r, c - r, c + r, c + r), 135, 45, fill=255, width=int(0.008 * q))
        count = round((high - low) / minor)
        for i in range(count + 1):
            value = low + i * minor
            a = math.radians(225 - 270 * i / count)
            major = abs(value / step - round(value / step)) < 1e-6
            inner = r - (0.075 if major else 0.04) * q
            d.line((c + inner * math.cos(a), c - inner * math.sin(a), c + r * math.cos(a), c - r * math.sin(a)),
                   fill=255, width=int((0.012 if major else 0.006) * q))
            if major:
                at = r - 0.145 * q
                d.text((c + at * math.cos(a), c - at * math.sin(a)), '%d' % round(value / scale), font=big, fill=255, anchor='mm')
        d.text((c, c - 0.14 * q), name, font=small, fill=255, anchor='mm')
        d.text((c, c + 0.3 * q), unit, font=small, fill=255, anchor='mm')
        sheet.paste(im, (qx * q, (1 - qy) * q))

    def compass(qx, qy):
        im = Image.new('L', (q, q), 0)
        d = ImageDraw.Draw(im)
        c, r = q / 2, 0.44 * q
        big, small = ImageFont.truetype(LETTERS, int(0.1 * q)), ImageFont.truetype(LETTERS, int(0.052 * q))
        d.ellipse((c - r, c - r, c + r, c + r), outline=255, width=int(0.008 * q))
        for degrees in range(0, 360, 5):
            a = math.radians(90 - degrees)
            major = degrees % 30 == 0
            inner = r - (0.07 if major else 0.045 if degrees % 10 == 0 else 0.025) * q
            d.line((c + inner * math.cos(a), c - inner * math.sin(a), c + r * math.cos(a), c - r * math.sin(a)),
                   fill=255, width=int((0.012 if major else 0.006) * q))
            if major:
                at = r - 0.14 * q
                point = {0: 'N', 90: 'E', 180: 'S', 270: 'W'}.get(degrees)
                d.text((c + at * math.cos(a), c - at * math.sin(a)), point or '%d' % (degrees // 10),
                       font=big if point else small, fill=255, anchor='mm')
        sheet.paste(im, (qx * q, (1 - qy) * q))

    compass(0, 1)
    dial(1, 1, 400, 2000, 200, 50, 'REVS PER MIN', 'x 100', 100)
    dial(0, 0, 0, 60, 10, 2, 'OIL', 'LBS PER SQ IN')
    dial(1, 0, 0, 100, 10, 2, 'RADIATOR', 'CENT.')
    white = np.asarray(sheet.resize((GAUGES, GAUGES), Image.LANCZOS), dtype=np.float32) / 255
    colour = (np.array((12.0, 12.0, 12.0)) * (1 - white[..., None]) + np.array((226.0, 222.0, 208.0)) * white[..., None])
    shine = 60.2 + 24.1 * white        # a reflectance
    write_material(FOLDER, M, 'gauges', colour, 0.15 * white, np.dstack((shine,) * 3), 150, (0.0, 2.0))
    with open(os.path.join(FOLDER, 'gauges.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %sgauges\n\troughness 0\n\tspecularity 2\n\tnormalmap %sgauges_norm\n'
                '\tspecularmap %sgauges_spec\n}\n' % (M, M, M))
    cfg = os.path.join(FOLDER, 'model.cfg')             # the gauges are of the cockpit, as the other dials are
    text = open(cfg).read()
    if '"face" "gauges"' not in text:
        open(cfg, 'w').write(text.replace('"face" "asi"\n', '"face" "asi"\n"face" "gauges"\n'))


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
    shine = 36.1 * (1 + 0.06 * grain)        # a reflectance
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
            shine = shine * (1 - head) + 99.3 * head
    write_material(FOLDER, M, 'panel', colour, height, np.dstack((shine,) * 3), 150, (1.0, 2.0))
    with open(os.path.join(FOLDER, 'panel.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %spanel\n\troughness 1\n\tspecularity 2\n\tnormalmap %spanel_norm\n'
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
    shine = shine * (8 / ((1 + 3.25 * 72 / 255) ** 4 + 2)) ** (1 / 2.2)        # a reflectance
    write_material(FOLDER, M, 'covers', colour, height, np.dstack((shine,) * 3), 72, (1.5, 3.25))
    with open(os.path.join(FOLDER, 'covers.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %scovers\n\troughness 1.5\n\tspecularity 3.25\n\tnormalmap %scovers_norm\n'
                '\tspecularmap %scovers_spec\n}\n' % (M, M, M))


def main():
    at = wartime.parts_at()
    said = posts()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        if path.endswith(('-gun.obj', '-post.obj')):
            continue
        obj = Obj(path)
        did = []
        if obj.groups.get(M + 'interior'):
            did.append(walls(obj))
        if obj.groups.get(M + 'panel'):
            did.append(board(obj))
            did.append(rings(obj))
        if obj.groups.get(finishes.SKIN):
            did.append(covers(obj, at))
        did.append(pipes(obj))
        obj.groups = {k: v for k, v in obj.groups.items() if v}
        if obj.write() and any(did):
            said.append(os.path.basename(path))
    paint_board()
    paint_covers()
    paint_ring()
    paint_exhaust()
    paint_gauges()
    print(('fitted: ' + ', '.join(said)) if said else 'every fitting is in its place')


if __name__ == '__main__':
    main()
