#!/usr/bin/env python3
"""The Gotha's cockpit: varnished plywood walls in place of pale marble and speckle, dark leather where the padding
between the cockpits was smeared across three swatches, a dark varnished board, German dials drawn white on black with
their needles at rest, and the airspeed dial turned off the side wall onto the board's upper right. The model gave five
dials one face and two another: each has a face and a name of its own now, and the five's broad bars are needles.

    python3 scripts/aces/aircraft/gotha-g5/cockpit.py

Every picture is drawn whole from noise of fixed seeds, and the model is changed only where it still shows the fault,
so a second run changes nothing.
"""
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
from acmaps import noise

FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'gotha-g5')
M = 'aircraft/gotha-g5/'
LETTERS = os.path.join(ROOT, 'target', 'aces', 'ui', 'fonts', 'LibreFranklin-SemiBold.ttf')
CELL = 512                                      # a swatch of the interior's picture, and a quarter of a dial's
PADDING = (1, 0)                                # the swatch that the padding goes to: column, row from the top
ASI_AT = (4.34, 0.465, 0.15)                     # the airspeed dial's new middle, on the board: x, up, left
ASI_SIZE = 0.6
SHELF = ((4.15, 0.5, 0.0), (4.92, 0.62, 0.6))   # the shelf ahead of the board: x, up, and its half width
PAD = ((2.85, 0.44, -0.2), (3.40, 0.60, 0.42))  # the padding between the cockpits: x, up, left

PLY = (136.0, 110.0, 80.0)                      # birch ply, varnished: paler and less orange than it was
DECK = (104.0, 82.0, 58.0)
SPRUCE = (118.0, 84.0, 48.0)
BOARD = (60.0, 37.0, 23.0)
SEAT = (82.0, 56.0, 34.0)
LEATHER = (36.0, 29.0, 25.0)
IRON = (50.0, 52.0, 54.0)
LINEN = (146.0, 134.0, 104.0)
FACE = (10.0, 10.0, 10.0)
WHITE = (224.0, 220.0, 204.0)
PAPER = (198.0, 192.0, 174.0)                   # a dial's face, aged
INK = (16.0, 16.0, 16.0)


# --- pictures -----------------------------------------------------------------------------------------------------------

def save(name, colour, height, shine, gloss, finish, gain=1.0):
    """A whole material: colour, the normal map of its relief, its specular colour and gloss, and a .mat naming them."""
    put = lambda a, file: Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(
        os.path.join(FOLDER, file), quality=92)
    slope = lambda axis: (np.roll(height, -1, axis) - np.roll(height, 1, axis)) * 0.5
    n = np.dstack((-slope(1), slope(0), np.ones(height.shape)))
    put(colour, name + '.jpg')
    put((n / np.linalg.norm(n, axis=2)[..., None] * 0.5 + 0.5) * 255, name + '_norm.jpg')
    shine = shine * gain * (8 / ((1 + finish[1] * gloss / 255) ** 4 + 2)) ** (1 / 2.2)        # a reflectance
    put(np.dstack((shine, shine, shine, np.broadcast_to(gloss, height.shape))), name + '_spec.png')
    stale = os.path.join(FOLDER, name + '_spec.jpg')
    if os.path.exists(stale):
        os.remove(stale)
    with open(os.path.join(FOLDER, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s%s\n\troughness %g\n\tspecularity %g\n\tnormalmap %s%s_norm\n'
                '\tspecularmap %s%s_spec\n}\n' % ((M, name) + finish + (M, name, M, name)))


def wood(shape, base, seed, rings=9.0, depth=0.06):
    """Varnished wood, its grain along the picture: broad figure and long soft streaks, nothing a texel across."""
    h, w = shape
    long = noise(shape, (5, 90), seed)
    broad = noise(shape, (40, 140), seed + 1)
    v = np.mgrid[0:h, 0:w][0] / float(h)
    figure = np.sin((v * rings + 0.9 * broad + 0.25 * long) * 2 * np.pi)
    tone = 1 + depth * figure + 0.05 * long + 0.06 * broad
    return np.array(base) * tone[..., None], 0.15 * figure + 0.1 * long, 46 * (1 + 0.05 * broad)


def plain(shape, base, seed, shine):
    """A plain finish, clouded broadly and no more."""
    broad = noise(shape, (60, 60), seed)
    return np.array(base) * (1 + 0.05 * broad)[..., None], np.zeros(shape), shine * (1 + 0.05 * broad)


def sheet(cells, size):
    """A picture of swatches, each ((column, row from the top), (colour, height, shine))."""
    colour, height, shine = np.zeros(size + (3,)), np.zeros(size), np.zeros(size)
    for (cx, cy, wide), (c, h, s) in cells:
        box = (slice(cy * CELL, (cy + 1) * CELL), slice(cx * CELL, (cx + wide) * CELL))
        colour[box], height[box], shine[box] = c, h, s
    return colour, height, shine


def paint_interior():
    """The walls to plywood and the deck to a darker ply. The arch between the cockpits wore two swatches in turn, rib by
    rib (dark grey and scratched grey): both are the one dark leather now, as is the swatch its smeared faces go to."""
    q = (CELL, CELL)
    colour, height, shine = sheet((
        ((0, 0, 1), wood(q, DECK, 4101, 7.0)),
        ((1, 0, 1), plain(q, LEATHER, 4102, 34)),
        ((2, 0, 2), wood((CELL, 2 * CELL), SPRUCE, 4103, 11.0, 0.08)),
        ((0, 1, 1), plain(q, LEATHER, 4102, 34)),
        ((1, 1, 1), wood(q, PLY, 4105, 6.0)),
        ((2, 1, 1), plain(q, LEATHER, 4102, 34)),
        ((3, 1, 1), plain(q, LINEN, 4107, 26)),
    ), (2 * CELL, 4 * CELL))
    save('interior', colour, height, shine, 150, (1.0, 1.5))


def paint_panel():
    """The board: dark varnished wood, its grain across the cockpit."""
    colour, height, shine = wood((1024, 1024), BOARD, 4201, 16.0, 0.07)
    save('panel', colour, height, shine, 170, (1.0, 2.0), gain=1.5)


def paint_seat():
    """The pilot's seat: plain varnished wood, darker than the walls, where it was a bright orange."""
    colour, height, shine = wood((1024, 1024), SEAT, 4301, 12.0, 0.06)
    save('seat', colour, height, shine, 150, (1.0, 1.5), gain=1.5)


def paint_coaming():
    """The cockpits' padded rims: plain dark leather, where a black and white speckle read as gravel. Its faces tile the
    picture many times over, so it is plain."""
    colour, height, shine = plain((512, 512), LEATHER, 4401, 40)
    save('coaming', colour, height, shine, 110, (1.0, 1.25))


def draw_dial(q, radius, low, high, step, minor, name, unit, fmt='%d', rest=0.0):
    """A round face, white on black, twice the size it is used at: an arc of 270 degrees, the needle at `rest`. With
    no `rest`, the dial has a needle of its own in the model: the face has only its hub, and its name goes above it,
    out of the needle's way."""
    q *= 2
    im = Image.new('L', (q, q), 0)
    d = ImageDraw.Draw(im)
    c, r = q / 2, radius * q
    big, small = ImageFont.truetype(LETTERS, int(0.27 * r)), ImageFont.truetype(LETTERS, int(0.2 * r))
    d.arc((c - r, c - r, c + r, c + r), 135, 45, fill=255, width=max(2, int(0.02 * r)))
    count = int(round((high - low) / minor))
    for i in range(count + 1):
        value = low + i * minor
        a = math.radians(225 - 270.0 * i / count)
        major = abs((value - low) / step - round((value - low) / step)) < 1e-6
        inner = r * (0.82 if major else 0.9)
        d.line((c + inner * math.cos(a), c - inner * math.sin(a), c + r * math.cos(a), c - r * math.sin(a)),
               fill=255, width=max(2, int((0.03 if major else 0.015) * r)))
        if major:
            at = 0.6 * r
            text = fmt(value) if callable(fmt) else fmt % value
            d.text((c + at * math.cos(a), c - at * math.sin(a)), text, font=big, fill=255, anchor='mm')
    if rest is None:
        d.text((c, c - 0.3 * r), name, font=ImageFont.truetype(LETTERS, int(0.24 * r)), fill=255, anchor='mm')
        d.ellipse((c - 0.07 * r, c - 0.07 * r, c + 0.07 * r, c + 0.07 * r), fill=255)
    else:
        d.text((c, c + 0.66 * r), name, font=small, fill=255, anchor='mm')      # the name alone, at the foot
        needle(d, c, c, 0.78 * r, 225 - 270.0 * rest, r)
    return im.resize((q // 2, q // 2), Image.LANCZOS)


def needle(d, x, y, length, degrees, r):
    a = math.radians(degrees)
    d.line((x - 0.18 * length * math.cos(a), y + 0.18 * length * math.sin(a), x + length * math.cos(a),
            y - length * math.sin(a)), fill=255, width=max(3, int(0.035 * r)))
    d.ellipse((x - 0.07 * r, y - 0.07 * r, x + 0.07 * r, y + 0.07 * r), fill=255)


def draw_compass(q):
    q *= 2
    im = Image.new('L', (q, q), 0)
    d = ImageDraw.Draw(im)
    c, r = q / 2, 0.44 * q
    big, small = ImageFont.truetype(LETTERS, int(0.24 * r)), ImageFont.truetype(LETTERS, int(0.14 * r))
    d.ellipse((c - r, c - r, c + r, c + r), outline=255, width=int(0.02 * r))
    for degrees in range(0, 360, 5):
        a = math.radians(90 - degrees)
        major = degrees % 30 == 0
        inner = r * (0.84 if major else 0.9 if degrees % 10 == 0 else 0.94)
        d.line((c + inner * math.cos(a), c - inner * math.sin(a), c + r * math.cos(a), c - r * math.sin(a)),
               fill=255, width=max(2, int((0.03 if major else 0.015) * r)))
        if major:
            at = 0.68 * r
            point = {0: 'N', 90: 'O', 180: 'S', 270: 'W'}.get(degrees)
            d.text((c + at * math.cos(a), c - at * math.sin(a)), point or '%d' % (degrees // 10),
                   font=big if point else small, fill=255, anchor='mm')
    d.text((c, c + 0.3 * r), 'Kompass', font=small, fill=255, anchor='mm')
    d.polygon(((c, c - 0.42 * r), (c - 0.06 * r, c), (c + 0.06 * r, c)), fill=255)
    d.polygon(((c, c + 0.2 * r), (c - 0.04 * r, c), (c + 0.04 * r, c)), outline=255)
    return im.resize((q // 2, q // 2), Image.LANCZOS)


def draw_tachometer(q):
    """One clear face for the engines' turns: 4 to 16 hundred a minute, the needle at the foot."""
    return draw_dial(q, 0.44, 4, 16, 4, 1, 'Umdr.', 'x 100')


def paint_dial(name, quarter, face, others, bezel=None, finish=(0.0, 2.0), gain=2.0, size=None):
    """A dial's picture of four swatches: its face on `quarter` (column, row from the top), plain finishes on the
    others, which its case and fittings wear. `bezel` is the radius, in quarters, inside which the face lies in a rim."""
    size = size or Image.open(os.path.join(FOLDER, name + '.jpg')).size[0]
    q = size // 2
    colour, height, shine = np.zeros((size, size, 3)), np.zeros((size, size)), np.zeros((size, size))
    seed = 4300 + sum(ord(ch) for ch in name)
    for (cx, cy), base in others.items():
        box = (slice(cy * q, (cy + 1) * q), slice(cx * q, (cx + 1) * q))
        if base in (BOARD, SPRUCE, PLY):
            colour[box], height[box], shine[box] = wood((q, q), base, seed + cx + 2 * cy, 8.0)
        else:
            colour[box], height[box], shine[box] = plain((q, q), base, seed + cx + 2 * cy, 60)
    if face is not None:
        cx, cy = quarter
        box = (slice(cy * q, (cy + 1) * q), slice(cx * q, (cx + 1) * q))
        white = np.asarray(face(q), dtype=np.float32) / 255
        # black figures on a white face, as the wartime photograph of a Gotha G.IV's cockpit shows most of them
        c = np.array(PAPER) * (1 - white[..., None]) + np.array(INK) * white[..., None]
        s = 50 - 10 * white
        if bezel:
            ys, xs = np.mgrid[0:q, 0:q]
            rim = np.hypot(xs - q / 2, ys - q / 2) > bezel * q
            c[rim], s[rim] = np.array((46.0, 46.0, 48.0)), 90
        colour[box], height[box], shine[box] = c, 0.15 * white, s
    save(name, colour, height, shine, 150, finish, gain)


def paint_dials():
    case = {(0, 0): BOARD, (0, 1): IRON, (1, 1): (84.0, 86.0, 88.0)}
    D = draw_dial
    paint_dial('asi', (1, 0), lambda q: D(q, 0.44, 40, 200, 40, 20, 'km/h', ''), case)
    paint_dial('airtemp', (1, 0), lambda q: D(q, 0.44, 0, 8, 2, 1, 'Höhe km', ''), case)
    paint_dial('bank', (1, 0), None,
               {(1, 0): FACE, (0, 0): (112.0, 34.0, 32.0), (0, 1): IRON, (1, 1): (84.0, 86.0, 88.0)})
    paint_dial('rpm', (1, 0), draw_tachometer, case)
    for _, _, name, kind, scale in DIALS:
        if kind == 'man':           # its face top right, its case bottom left, its needle bottom right
            paint_dial(name, (1, 0), lambda q, s=scale: D(q, 0.44, *s, rest=None),
                       {(0, 0): BOARD, (0, 1): IRON, (1, 1): FACE}, size=1024)
        else:                       # its face in a rim bottom right, its needle top right
            paint_dial(name, (1, 1), lambda q, s=scale: D(q, 0.33, *s, rest=None),
                       {(0, 0): BOARD, (1, 0): FACE, (0, 1): IRON}, bezel=0.37, size=1024)
    paint_dial('compass', (1, 1), draw_compass, {(0, 0): BOARD, (1, 0): (104.0, 80.0, 42.0), (0, 1): (44.0, 30.0, 20.0)})
    paint_dial('mag-switch', None, None, {(0, 0): BOARD, (1, 0): FACE, (0, 1): IRON, (1, 1): (84.0, 86.0, 88.0)},
               finish=(1.0, 2.0), gain=1.5)
    paint_dial('yoke', None, None, {(0, 0): SPRUCE, (1, 0): FACE, (0, 1): IRON, (1, 1): (84.0, 86.0, 88.0)},
               finish=(1.0, 2.0), gain=1.5)


# The dials that the model drew twice and five times over: where each one's middle lies on the board (left, up), the
# material that it came on and the one that it goes to, which kind of dial it is (as the model drew it), and its
# scale: low, high, the step between numbers, the step between marks, its name and unit, and how a number is written.
comma = lambda v: ('%.1f' % v).replace('.', ',') if v else '0'
DIALS = (
    ((0.500, 0.447), 'man', 'man', 'man', (0, 4, 2, 0.5, 'Öl L', '')),
    ((0.413, 0.447), 'man', 'oil-right', 'man', (0, 4, 2, 0.5, 'Öl R', '')),
    ((0.485, 0.275), 'selector', 'water-left', 'selector', (20, 100, 40, 10, 'Wasser L', '')),
    ((0.375, 0.275), 'selector', 'water-right', 'selector', (20, 100, 40, 10, 'Wasser R', '')),
    ((0.125, 0.275), 'selector', 'selector', 'selector', (0, 4, 2, 0.5, 'Benzin', '')),
    ((0.015, 0.275), 'selector', 'pressure', 'selector', (0, 0.4, 0.2, 0.05, 'Druck', '', comma)),
    ((0.015, 0.385), 'selector', 'outside-air', 'selector', (-40, 20, 30, 10, 'Luft °C', '')),
)
REST = 225.0                    # a needle at rest points down and to the left, at the foot of its scale


# --- the model ----------------------------------------------------------------------------------------------------------

class Model:
    """The OBJ by its lines: faces are re-pointed in place, and new v, vt and vn lines go on the end."""

    def __init__(self, path):
        self.path = path
        self.lines = open(path).read().split('\n')
        while self.lines and not self.lines[-1]:
            self.lines.pop()
        self.v = [l for l in self.lines if l.startswith('v ')]
        self.t = [l for l in self.lines if l.startswith('vt ')]
        self.n = [l for l in self.lines if l.startswith('vn ')]
        self.p = [tuple(map(float, l.split()[1:4])) for l in self.v]
        self.uv = [tuple(map(float, l.split()[1:3])) for l in self.t]
        self.faces = []                                             # (line index, material, corners)
        material = None
        for i, l in enumerate(self.lines):
            if l.startswith('usemtl '):
                material = l.split()[1]
            elif l.startswith('f '):
                self.faces.append((i, material, [[int(x) if x else 0 for x in (c.split('/') + ['', ''])[:3]]
                                                 for c in l.split()[1:]]))
        self.changed = False

    def add(self, kind, store, words):
        line = kind + ' ' + ' '.join(words)
        self.lines.append(line)
        store.append(line)
        self.changed = True
        return len(store)

    def set(self, i, corners):
        self.lines[i] = 'f ' + ' '.join('/'.join(str(x) if x else '' for x in c).rstrip('/') for c in corners)
        self.changed = True

    def write(self):
        if self.changed:
            open(self.path, 'w').write('\n'.join(self.lines) + '\n')


def padding(model):
    """The padding between the cockpits was laid across the swatches, so it wore stripes of three of them: each of its
    faces, and any other face whose corners lie in more than one swatch, goes whole into the leather's swatch, laid flat
    by its own position, a metre to 0.2 of the picture."""
    moved = 0
    cx, cy = PADDING
    for i, material, corners in model.faces:
        if material != M + 'interior' or not all(c[1] for c in corners):
            continue
        uv = np.array([model.uv[c[1] - 1] for c in corners])
        cells = set((int(min(max(u, 0), 0.9999) * 4), 1 - int(min(max(v, 0), 0.9999) * 2)) for u, v in uv)
        p = np.array([model.p[c[0] - 1] for c in corners])
        at = p.mean(0)
        padded = (at > PAD[0]).all() and (at < PAD[1]).all() and cells != {PADDING}
        if len(cells) < 2 and not padded:
            continue
        a = (p - p.mean(0)) * 0.2
        for c, (du, dv) in zip(corners, np.clip(np.column_stack((a[:, 0], a[:, 1] + a[:, 2])), -0.1, 0.1)):
            c[1] = model.add('vt', model.t, ('%.5f' % (0.25 * cx + 0.125 + du), '%.5f' % (0.75 - 0.5 * cy + dv)))
        model.set(i, corners)
        moved += 1
    return moved


def shelf(model):
    """The shelf ahead of the board, between the pilot and the nose gunner, wore the fuselage's pale paint: it goes to
    the interior's dark plywood, laid flat, a metre to 0.2 of the picture. Its faces move to the file's end, under one
    material line, so the model gains no surface."""
    moved = []
    for i, material, corners in model.faces:
        if material != M + 'texture':
            continue
        p = np.array([model.p[c[0] - 1] for c in corners])
        at, n = p.mean(0), np.cross(p[1] - p[0], p[2] - p[0])
        if not (SHELF[0][0] < at[0] < SHELF[1][0] and SHELF[0][1] < at[1] < SHELF[1][1] and abs(at[2]) < SHELF[1][2]):
            continue
        if abs(n[1]) < 0.5 * np.linalg.norm(n):
            continue
        for c in corners:
            x, _, z = model.p[c[0] - 1]
            c[1] = model.add('vt', model.t, ('%.5f' % (0.125 + np.clip(0.2 * z, -0.115, 0.115)),
                                             '%.5f' % (0.75 + np.clip(0.2 * (x - 4.5), -0.24, 0.24))))
        model.lines[i] = '# cockpit.py: a face of the shelf, moved to the end'
        moved.append(corners)
    if moved:
        model.lines.append('usemtl ' + M + 'interior')
        for corners in moved:
            model.lines.append('')
            model.set(len(model.lines) - 1, corners)
    return len(moved)


def airspeed(model):
    """The airspeed dial stood on the side wall and cut across the board's corner from the pilot's eye: it turns a
    quarter about the vertical to face aft, shrinks, and sits on the board's upper right. Its glass goes with it."""
    faces = [f for f in model.faces if f[1] == M + 'asi']
    p = np.array([model.p[c[0] - 1] for f in faces for c in f[2]])
    low, high = p.min(0), p.max(0)
    centre = (low + high) / 2
    if np.abs(centre - ASI_AT).max() < 0.002:                       # already on the board
        return 0
    glass = [f for f in model.faces if f[1] == M + 'glass_ffffff'
             and all((np.array(model.p[c[0] - 1]) > low - 0.01).all() and (np.array(model.p[c[0] - 1]) < high + 0.01).all()
                     for c in f[2])]
    new_v, new_n = {}, {}
    for i, _, corners in faces + glass:
        for c in corners:
            if c[0] not in new_v:
                words = model.v[c[0] - 1].split()[1:]
                d = (np.array(model.p[c[0] - 1]) - centre) * ASI_SIZE
                words[0:3] = ['%.6f' % (ASI_AT[0] + d[2]), '%.6f' % (ASI_AT[1] + d[1]), '%.6f' % (ASI_AT[2] - d[0])]
                new_v[c[0]] = model.add('v', model.v, words)
            if c[2] and c[2] not in new_n:
                x, y, z = map(float, model.n[c[2] - 1].split()[1:4])
                new_n[c[2]] = model.add('vn', model.n, ('%.6f' % z, '%.6f' % y, '%.6f' % -x))
            c[0] = new_v[c[0]]
            if c[2]:
                c[2] = new_n[c[2]]
        model.set(i, corners)
    return len(faces) + len(glass)


def dials(model):
    """Each of the dials in DIALS onto its own material, and its needle made one: the model gave the five a broad bar
    straight through the middle, over the face's numbers and name, and the two a short one. Each becomes a thin needle
    from the hub to near the scale, at rest, and wears the black of its picture. Returns how many faces moved."""
    names = set(n for _, a, b, _, _ in DIALS for n in (a, b))
    faces = [f for f in model.faces if f[1] and f[1].startswith(M) and f[1][len(M):] in names]
    parent = {}

    def find(k):
        while parent.setdefault(k, k) != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k

    for _, _, corners in faces:                             # the faces' parts: joined where their corners meet
        keys = [tuple(np.round(model.p[c[0] - 1], 4)) for c in corners]
        for k in keys[1:]:
            parent[find(k)] = find(keys[0])
    parts = {}
    for f in faces:
        parts.setdefault(find(tuple(np.round(model.p[f[2][0][0] - 1], 4))), []).append(f)
    moved = {}
    for (left, up), _, target, kind, _ in DIALS:
        mine = []
        for fs in parts.values():
            p = np.array([model.p[c[0] - 1] for f in fs for c in f[2]])
            middle = (p.min(0) + p.max(0)) / 2
            if abs(middle[2] - left) < 0.03 and abs(middle[1] - up) < 0.03:
                mine.append((fs, p))
        boxes = [(p.max(0) - p.min(0))[1:] for _, p in mine]
        face = max(range(len(mine)), key=lambda n: boxes[n].min())      # the broadest part is the face, or its case
        fs, p = mine[face]
        centre = (p.min(0) + p.max(0)) / 2
        radius = (0.33 if kind == 'selector' else 0.38) * (p.max(0) - p.min(0))[1:].max()   # the drawn scale's
        for n, (needle_faces, q) in enumerate(mine):
            size = boxes[n]
            if n != face and size.max() > 2 * size.min() and size.max() > 0.4 * radius:
                lay_needle(model, needle_faces, q, centre, radius, kind, p[:, 0].min())
        for fs, _ in mine:
            for f in fs:
                if f[1] != M + target:
                    moved.setdefault(target, []).append(f)
    for target in sorted(moved):
        model.lines.append('usemtl ' + M + target)
        for i, _, corners in moved[target]:
            model.lines[i] = '# cockpit.py: a face of the dial %s, moved to the end' % target
            model.lines.append('')
            model.set(len(model.lines) - 1, corners)
    internal(sorted(set(b for _, _, b, _, _ in DIALS)))
    return sum(len(fs) for fs in moved.values())


def lay_needle(model, faces, p, centre, radius, kind, front):
    """A broad bar through a dial's middle, made a needle at rest: as long as the face draws it, narrow, and a
    millimetre thick just proud of the face (`front`, its x), turned about the hub; its normals turn with it, and its
    corners all take the black swatch of the picture. Left 9 mm deep, it showed its side to the pilot as a club."""
    tip, tail, half = 0.78 * radius, 0.14 * radius, 0.035 * radius
    deep = max(p[:, 0].max() - p[:, 0].min(), 1e-6)
    theta = math.radians(REST - 90)
    cos, sin = math.cos(theta), math.sin(theta)
    length = p[:, 1].max() - p[:, 1].min()
    width = max(p[:, 2].max() - p[:, 2].min(), 1e-6)
    low = p[:, 1].min()
    new_v, new_n = {}, {}
    black = model.add('vt', model.t, ('0.75', '0.25' if kind == 'man' else '0.75'))
    for i, _, corners in faces:
        for c in corners:
            if c[0] not in new_v:
                x, y, z = model.p[c[0] - 1]
                along = (y - low) / length * (tip + tail) - tail
                x = front - 0.002 + (x - p[:, 0].min()) / deep * 0.001
                across = -(z - centre[2]) / width * 2 * half
                sx, sy = across * cos - along * sin, across * sin + along * cos
                words = model.v[c[0] - 1].split()[1:]
                words[0:3] = ['%.6f' % x, '%.6f' % (centre[1] + sy), '%.6f' % (centre[2] - sx)]
                new_v[c[0]] = model.add('v', model.v, words)
                model.p.append((x, centre[1] + sy, centre[2] - sx))
            if c[2] and c[2] not in new_n:
                nx, ny, nz = map(float, model.n[c[2] - 1].split()[1:4])
                sx, sy = -nz * cos - ny * sin, -nz * sin + ny * cos
                new_n[c[2]] = model.add('vn', model.n, ('%.6f' % nx, '%.6f' % sy, '%.6f' % -sx))
            c[0] = new_v[c[0]]
            c[1] = black
            if c[2]:
                c[2] = new_n[c[2]]
        model.set(i, corners)


def internal(names):
    """model.cfg names the faces that are seen only from inside: the dials' new materials go beside the old."""
    path = os.path.join(FOLDER, 'model.cfg')
    lines = open(path).read().split('\n')
    for name in names:
        if '"face" "%s"' % name not in lines:
            at = max(i for i, l in enumerate(lines) if l.startswith('"face" "'))
            lines.insert(at + 1, '"face" "%s"' % name)
    open(path, 'w').write('\n'.join(lines))


def main():
    paint_interior()
    paint_panel()
    paint_seat()
    paint_coaming()
    paint_dials()
    model = Model(os.path.join(FOLDER, 'gotha-g5.obj'))
    print('padding: %d faces laid on the leather' % padding(model))
    print('airspeed dial: %d faces turned onto the board' % airspeed(model))
    print('shelf: %d faces to the dark plywood' % shelf(model))
    print('dials: %d faces onto their own faces' % dials(model))
    model.write()


if __name__ == '__main__':
    main()
