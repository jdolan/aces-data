#!/usr/bin/env python3
"""
The aerodrome hangar, in three sizes: a shed of timber walls, a doped canvas roof and braced plank doors,
closed, on the mesh of ElectricL's "t2 hangar" (Sketchfab, a Second World War T2; see
target/aces/docs/models-buildings-hangar.txt). The mesh is kept whole and painted afresh, from noise, with
no outside image, and fitted to each size's footprint:

    hangar.obj          29.94 x 22.72 m, 8.1 m to the ridge: our old hangar's footprint
    hangar-medium.obj   the same footprint, 10.8 m
    hangar-large.obj    45 x 52 m, 12.8 m: two Gothas abreast, or a Handley Page O/400

Its doors face +x and -x, as func_hangar's footprint lies: its length along x, its width across. The door
rails stand 2.8 m past the walls whatever the size, above the box that the game makes solid. The canvas
and the roof's vents have their winter textures too, under snow, as seasons.py makes every roof's. Each
model's ambient occlusion is baked last (acocclusion.py).

Usage: python3 -I scripts/aces/hangar.py [OUT]
OUT defaults to this checkout's target/aces/models/mapobjects/buildings/hangar. The mesh is
$ACES_SOURCES/t2-hangar/source/t2 hangar 1.obj. Needs numpy and Pillow.
"""
import collections, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
import acocclusion
import seasons

SOURCES = os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
NAME = 'mapobjects/buildings/hangar/'

# Each size's footprint along the door axis (x) and across (metres), and its height as a share of the
# mesh's, whose walls are 9.5 m and ridge 13.5.
SIZES = {
    'hangar': (29.94, 22.72, 0.6),
    'hangar-medium': (29.94, 22.72, 0.8),
    'hangar-large': (45.0, 52.0, 0.95),
}
OVERHANG = 2.8          # the door rails past the walls
SKIRT = 6.0             # the walls run below the floor: the game sets a hangar on the highest ground under it

rng = np.random.default_rng(1915)


# ---------------------------------------------------------------------------------------------------
# Paint: each texture, and the height of its relief, for its normal map

def noise(h, w, cell_x, cell_y):
    """Smooth noise from 0 to 1 that tiles, in patches of about cell_x by cell_y texels."""
    a = rng.random((max(2, h // cell_y), max(2, w // cell_x)))
    a = np.concatenate([a, a[:1]], 0)
    a = np.concatenate([a, a[:, :1]], 1)
    y = np.linspace(0, a.shape[0] - 1, h, endpoint=False)
    x = np.linspace(0, a.shape[1] - 1, w, endpoint=False)
    yi, xi = y.astype(int), x.astype(int)
    fy, fx = (y - yi)[:, None], (x - xi)[None]
    p, q, r, s = a[yi][:, xi], a[yi][:, xi + 1], a[yi + 1][:, xi], a[yi + 1][:, xi + 1]
    return (p * (1 - fx) + q * fx) * (1 - fy) + (r * (1 - fx) + s * fx) * fy


def boards(h, w, n, base, tone=11):
    """n vertical boards across w: their colour, grain, knots and the gaps between them."""
    width = w / n
    x = np.arange(w)
    i = (x // width).astype(int)
    hue = rng.normal(0, tone, (n, 1)) + rng.normal(0, 3, (n, 3))
    img = np.repeat((np.array(base, float)[None] + hue[i])[None], h, 0)
    grain = (noise(h, w, 3, 90) - 0.5) * 34 + (noise(h, w, 2, 14) - 0.5) * 14
    img = img + grain[..., None]
    for _ in range(n):
        cx, cy = rng.integers(w), rng.integers(h)
        yy, xx = np.mgrid[0:h, 0:w]
        img[((xx - cx) / 5.0) ** 2 + ((yy - cy) / 9.0) ** 2 < 1] *= 0.55
    edge = np.minimum(x % width, width - x % width)
    img = img * (1 - 0.62 * np.clip(1 - edge / 2.5, 0, 1)[None, :, None])
    return img, np.clip(edge / 4.0, 0, 1)[None].repeat(h, 0)


def weather(img, amount=16):
    """Patches of damp and fading, and streaks run down."""
    h, w = img.shape[:2]
    img = img + ((noise(h, w, 170, 170) - 0.5) * 2 * amount + (noise(h, w, 40, 40) - 0.5) * amount)[..., None]
    return img * (1 - 0.35 * np.clip(noise(h, w, 12, 420) - 0.55, 0, 1)[..., None])


def planks():
    """The walls: weathered boards, 0.2 m wide, on a 4 m tile, with a nailed rail across."""
    img, height = boards(1024, 1024, 20, (104, 86, 66))
    img[500:530] *= 0.78
    img[530:540] *= 0.55
    height[500:530] = 1.8
    for x in range(25, 1024, 51):
        img[512:518, x - 3:x + 3] = (46, 40, 36)
    return weather(img), height


def canvas():
    """The roof: khaki doped canvas on a 6 m tile, sagging between frames every 3 m, laced to them, in
    strips sewn every 1.2 m."""
    h = w = 1024
    x = (np.arange(w) / w)[None].repeat(h, 0)
    img = np.zeros((h, w, 3)) + np.array((132, 122, 90), float)
    img += ((noise(h, w, 2, 2) - 0.5) * 16 + (noise(h, w, 256, 256) - 0.5) * 30)[..., None]
    sag = np.cos(2 * np.pi * x * 2)
    img *= (1 + 0.07 * sag)[..., None]
    height = 1.5 * sag + 0.6 * (noise(h, w, 90, 200) - 0.5)
    for s in range(5):
        c = int((s + 0.5) * w / 5)
        img[:, c - 3:c + 3] *= 0.80
        img[:, c + 3:c + 6] *= 1.10
        height[:, c - 3:c + 3] += 0.8
    for f in (0, w // 2):
        for row in range(20, h, 48):
            img[row:row + 6, max(f - 9, 0):f + 9] *= 0.55
    return weather(img, 12), height


def doors():
    """One leaf of a sliding door, the texture across and up it: boards in an old green wash, framed and
    cross-braced, strapped with iron."""
    img, height = boards(1024, 768, 14, (86, 90, 72), 8)
    yy, xx = np.mgrid[0:1024, 0:768]
    u, v = xx / 768.0, yy / 1024.0
    timber = (np.abs(v - u) < 0.030) | (np.abs(v - (1 - u)) < 0.030) | (u < 0.06) | (u > 0.94) | (v < 0.045) | \
        (v > 0.955) | (np.abs(v - 0.5) < 0.025)
    wood = np.array((98, 100, 80), float) + ((noise(1024, 768, 3, 30) - 0.5) * 30)[..., None]
    img[timber] = wood[timber]
    img[np.roll(timber, 9, 0) & ~timber] *= 0.6
    height[timber] = 2.2
    for cx in (0.1, 0.9):
        for cy in (0.045, 0.5, 0.955):
            img[(np.abs(u - cx) < 0.07) & (np.abs(v - cy) < 0.012)] = (42, 40, 40)
    img[:, :4] *= 0.3
    img[:, -4:] *= 0.3
    return weather(img, 14), height


def trim():
    """The door rails, their brackets and the eaves: tarred timber."""
    img, height = boards(512, 512, 4, (62, 52, 42), 6)
    return weather(img, 10), height


def vents():
    """The roof's louvred vents."""
    img = np.zeros((256, 256, 3)) + (44, 42, 36)
    for y in range(0, 256, 32):
        img[y:y + 10] = (96, 90, 66)
        img[y + 10:y + 16] = (20, 18, 16)
    return img, (img.sum(-1) > 150) * 2.0


# name: its painter and its normal map's steepness
TEXTURES = {'planks': (planks, 3.0), 'canvas': (canvas, 3.0), 'doors': (doors, 3.0), 'trim': (trim, 2.0),
            'vents': (vents, 2.0)}
ROOFS = ('canvas', 'vents')          # drawn on roofs alone, so snow all over in winter


def write_textures(out):
    for name, (painter, bump) in TEXTURES.items():
        img, height = painter()
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(os.path.join(out, name + '.png'), optimize=True)
        dy, dx = np.gradient(height.astype(float))
        n = np.stack([-dx * bump, -dy * bump, np.ones_like(dx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(out, name + '_norm.jpg'),
                                                                       quality=95)
        # no specularmap of its own: the texture's grey times 0.3461, a reflectance (0.3 * (8 / (p + 2)) ** (1 / 2.2), p = (1 + 0.4) ** 4)
        grey = np.clip(img, 0, 255).astype(np.uint8).mean(axis=2) * 0.3461
        Image.fromarray(np.clip(grey + 0.5, 0, 255).astype(np.uint8), 'L').save(os.path.join(out, name + '_spec.jpg'), quality=95, subsampling=0)
        with open(os.path.join(out, name + '.mat'), 'w') as f:
            f.write('{\n\tdiffusemap %s%s\n\tnormalmap %s%s_norm\n\troughness 1\n'
                    '\tspecularity 0.4\n}\n' % (NAME, name, NAME, name))
    for name in ROOFS:
        rgba = seasons.load(os.path.join(out, name + '.png'))
        snow = seasons.winter_roof(NAME + name, rgba, np.ones(rgba.shape[:2], np.float32))
        seasons.save(snow, os.path.join(out, name + '-winter.png'))


# ---------------------------------------------------------------------------------------------------
# The mesh

def read_mesh(path):
    v, vt, faces = [], [], []
    for line in open(path):
        a = line.split()
        if not a:
            continue
        if a[0] == 'v':
            v.append([float(x) for x in a[1:4]])
        elif a[0] == 'vt':
            vt.append([float(x) for x in a[1:3]])
        elif a[0] == 'f':
            faces.append([tuple(int(i) - 1 for i in c.split('/')[:2]) for c in a[1:]])
    return np.array(v), np.array(vt), faces


def region(uv):
    """What a face is, by where the author's UVs lay it in his one texture, 1024 by 512."""
    u, w = uv.mean(0)
    px, py = (u % 1) * 1024, (1 - w) * 512
    if py < 244:
        return 'walls'                  # his corrugated steel: walls, gables and roof
    if px >= 637:
        return 'doors'                  # his braced doors
    if px < 175:
        return 'skirt'                  # the concrete below ground
    if py < 390 and not 498 <= px < 637 and u % 1 < 0.45:
        return 'vents'
    return 'trim'                       # the rails and brackets


def fit(v, wall, length, width, height):
    """The mesh's places as a hangar of this size, x along the doors' axis (the mesh's z), y up and z
    across (the mesh's x): the walls to the footprint, the rails no more than OVERHANG past them and
    the skirt SKIRT below the floor."""
    mid = (wall.max(0) + wall.min(0)) / 2
    span = wall.max(0) - wall.min(0)
    y = np.where(v[:, 1] < 0, v[:, 1] * SKIRT / -v[:, 1].min(), v[:, 1] * height)
    across = v[:, 0] - mid[0]
    past = np.maximum(np.abs(across) - span[0] / 2, 0)
    widest = max(np.ptp(v[:, 0]) / 2 - span[0] / 2, 1e-6)
    scale = width / span[0]
    z = np.sign(across) * (np.minimum(np.abs(across), span[0] / 2) * scale + past * min(scale, OVERHANG / widest))
    return np.stack([(v[:, 2] - mid[2]) * length / span[2], y, -z], -1)


def build(v, vt, faces, length, width, height):
    """The size's triangles by material, each its corners' places, texture coordinates and normal."""
    kinds = [region(vt[[t for _, t in f]]) for f in faces]
    wall = v[sorted({i for f, k in zip(faces, kinds) if k in ('walls', 'doors') for i, _ in f})]
    places = fit(v, wall, length, width, height)
    groups = collections.defaultdict(list)
    for f, kind in zip(faces, kinds):
        p = places[[i for i, _ in f]]
        n = sum(np.cross(p[i], p[(i + 1) % len(p)]) for i in range(len(p)))
        n = n / (np.linalg.norm(n) or 1)
        if kind == 'walls':
            kind = 'canvas' if n[1] > 0.5 and p[:, 1].mean() > 3 else 'trim' if n[1] < -0.5 else 'planks'
        elif kind == 'skirt':
            kind = 'trim'
        if kind == 'doors':
            across = p[:, 2] if abs(n[0]) > 0.5 else p[:, 0]
            uv = np.stack([(across - across.min()) / max(np.ptp(across), 1e-6),
                           (p[:, 1] - p[:, 1].min()) / max(np.ptp(p[:, 1]), 1e-6)], -1)
        elif kind == 'canvas':
            slope = np.abs(p[:, 2]) * np.hypot(1.0, abs(n[2]) / max(n[1], 1e-6))
            uv = np.stack([p[:, 0] / 6.0, slope / 6.0], -1)
        else:
            i, j = ((2, 1), (0, 2), (0, 1))[int(np.argmax(np.abs(n)))]
            size = 4.0 if kind == 'planks' else 2.0
            uv = np.stack([p[:, i] / size, p[:, j] / size], -1)
        for t in range(1, len(f) - 1):
            groups[kind].append(([p[0], p[t], p[t + 1]], [uv[0], uv[t], uv[t + 1]], n))
    return groups


def write_obj(path, groups):
    v, vt, vn, body = {}, {}, {}, []
    for kind in sorted(groups):
        body.append('usemtl ' + NAME + kind)
        for places, uvs, n in groups[kind]:
            d = vn.setdefault('%.4f %.4f %.4f' % tuple(n + 0.0), len(vn) + 1)
            corners = []
            for p, uv in zip(places, uvs):
                a = v.setdefault('%.5f %.5f %.5f' % tuple(p + 0.0), len(v) + 1)
                b = vt.setdefault('%.5f %.5f' % tuple(uv + 0.0), len(vt) + 1)
                corners.append('%d/%d/%d' % (a, b, d))
            body.append('f ' + ' '.join(corners))
    lines = ['# %s: ElectricL\'s "t2 hangar", by scripts/aces/hangar.py.' % os.path.basename(path)]
    lines += ['v ' + k for k in v] + ['vt ' + k for k in vt] + ['vn ' + k for k in vn] + body
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, 'target', 'aces', 'models', NAME)
    os.makedirs(out, exist_ok=True)
    mesh = read_mesh(os.path.join(SOURCES, 't2-hangar', 'source', 't2 hangar 1.obj'))
    write_textures(out)
    for name, (length, width, height) in SIZES.items():
        groups = build(*mesh, length, width, height)
        path = os.path.join(out, name + '.obj')
        write_obj(path, groups)
        walls = np.array([p for k in ('planks', 'doors') for places, _, _ in groups[k] for p in places])
        top = max(p[1] for tris in groups.values() for places, _, _ in tris for p in places)
        print('%s: %d triangles, walls x %.2f..%.2f z %.2f..%.2f, ridge %.2f' % (
            name, sum(len(t) for t in groups.values()), walls[:, 0].min(), walls[:, 0].max(), walls[:, 2].min(),
            walls[:, 2].max(), top))
        acocclusion.one(os.path.abspath(path))


if __name__ == '__main__':
    main()
