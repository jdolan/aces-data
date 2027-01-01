#!/usr/bin/env python3
"""Converts a vehicle that Jay made with Meshy, a glTF binary, into a vehicle type of the game's.

    vehicle_glb.py VEHICLE GLB [OUT]       OUT defaults to target/aces/models/vehicles/VEHICLE

VEHICLE is a key of `VEHICLES` below, which says what the vehicle is, and what its model does not: its real wheelbase, the
years it served and for whom, and how its tarpaulin and its skins are painted. A vehicle that comes after is one more entry.
It writes `VEHICLE.obj`, its materials, `vehicle.json` and the skins of the teams that used it: `team1.skin` for the
Entente's, `team2.skin` for the Central Powers', and `wreck.skin`; and `variant1.skin` and on, if the vehicle has variants, which
are its body in other hues, one of which the client draws each in place of its team's, by its entity's number, as a train's cars
are not all of a colour.
The model is one mesh and one material. Its wheels are cut out of it, as the wheels of each axle, each a model of its own that the
client turns as the vehicle rolls, and what is left is `hull.obj`; `VEHICLE.obj` is the whole of it, which is drawn from afar, where
a wheel is a few pixels. The body and the tarpaulin are two materials of the game's: the tarpaulin's top, if the vehicle has one, is
cut out as `roof`, which a skin marks, with the roundel or the cross, as the stand-ins' roofs are, for a pilot who sees it from
300 m. The rest, the `body`, keeps the model's own texture.

The glTF is y up, and the file's nodes may turn and scale the mesh, as Sketchfab's do: they are applied. Its front is toward -x
and its left toward +z unless the vehicle's `front` says another way: this is a rotation of the axes, not a mirror, and the
vehicle is scaled so that its wheelbase, or its length, is the real one. Its origin is on the ground, midway between its axles, on its
centreline. Where the tyres touch the ground gives the wheelbase and the track, which `vehicle.json` records for the game to
stand it by.

A material's PBR maps become Quetoo's, as fbx2obj.py does: the base colour, darkened where the surface is metal, is the
diffusemap; the glTF's OpenGL normal map has its green inverted, to the DirectX-style that the engine reads; and the
specularmap is the roughness, inverted, as the intensity of the sheen. The model's colours are dark, and are brightened by its
`gain`. The skin of the team that used the vehicle is the model's own colours; the other team's is a recolour, a vehicle that
it captured, and only if its `teams` lists it, as the client reads the skins of the teams that a type lists and a wreck's, and no
more. The civilian's, which is the model as it stands in a scenario with no team, is its hue turned, a commercial vehicle's, and
only if its `teams` lists `civilian`: where it does not, `body` is the model's own colours, and the skin of its own team names it,
as a ship's does.

Needs numpy and Pillow.
"""
import argparse
import io
import json
import math
import os
import struct
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, '..', '..'))

# what the models do not say. `own` is the team whose skin is the model's own colours, and `other` is the tint of the colours
# that the other team would have painted it, as luminance times the tint; `hue` turns the civilian's; `canvas` is each
# skin's tarpaulin; `roof` is the share of the height above which, and of the length behind which, an upward face is the tarpaulin's,
# or None for a vehicle with no tarpaulin. `front` is where the model's front is in the glTF, as its x and z; `axles` is how
# many it has, which the first and the last of give the wheelbase; `length`, if there is one, is the real length that
# the model is scaled to, in place of its wheelbase; `civilian` is a `hue` turn or a `tint` for the civilian's skin; `kind` is
# `road` unless it is `rail`. `wheels` says where its wheels are, in the model's metres once it is scaled, which no one can find
# for it: the x of each axle, in the order that they are named, the radius of the tyres, the least and the most of |y| that a wheel
# is in, so that the axle between them, and the rods and the springs outside them, stay with the hull, and the height of the axle
# if it is not the tyre's radius, and the `reach` of the flange, if it is not the radius and a twentieth; `islands`, if the wheels are pieces of their own in the model, takes only the faces of those that
# are all inside; `variants` are the hues that
# its other bodies are, each `(turn, saturation, value)` of the body's own. `plain` are the boxes of the model's texture that
# are painted out, for what is lettered there that the war never saw: see plain(). `sound` is the loop that the
# vehicle is heard by as it runs, which its vehicle.json names, if it has one. `unlettered` are the boxes whose white
# lettering alone is painted out, where the paint under it is not plain: see unletter().
FIELD_GREY = (0.92, 1.0, 1.0)
KHAKI_TINT = (1.15, 1.0, 0.72)
GREY_TINT = (0.95, 1.0, 1.05)
CHAR = (34, 30, 28)

VEHICLES = {
    'liberty-truck': {
        'title': 'Liberty Class B truck',                  # the US Army's, 1917 and 1918
        # the Liberty served in 1917 and 1918; it is served from 1914 as the closest finished lorry of the Entente's, which
        # stands in for the earlier ones until then, as an aircraft stands in before its debut (see its SOURCES.md)
        'served': [1914, 1918], 'teams': 'entente', 'own': 'team1',
        'wheelbase': 3.66,                                  # 144 inches
        'health': 120, 'points': 1, 'speed': 6.0, 'sound': 'vehicles/lorry',
        'gain': 1.65, 'civilian': ('hue', 0.38),                          # olive to a commercial blue
        'roof': None,
        # each axle's centre and radius are a circle fitted to its tyres' outer corners: the front's are not the rear's
        'wheels': {'names': ('front', 'rear'), 'at': (1.814, -1.806), 'heights': (0.495, 0.464), 'radii': (0.484, 0.461),
                   'inner': 0.60, 'outer': 1.3},
    },
    'german-lorry': {
        'title': 'German lorry',                            # the army's, with its eagle, from 1914
        'served': [1914, 1918], 'teams': 'central', 'own': 'team2',
        'wheelbase': 3.9,
        'health': 120, 'points': 1, 'speed': 6.0, 'sound': 'vehicles/lorry',
        'gain': None, 'civilian': ('hue', -0.28),                         # field green to a commercial brown
        'roof': None,
        'wheels': {'names': ('front', 'rear'), 'at': (1.955, -1.917), 'heights': (0.4475, 0.4525), 'radii': (0.4415, 0.4485),
                   'inner': 0.50, 'outer': 1.3},
    },
    'jinty': {
        'title': 'Jinty 0-6-0T',                           # the Midland's and the LMS's tank engine, by pasquill on Sketchfab
        'kind': 'rail', 'served': [1914, 1918], 'teams': 'entente central', 'own': 'team1', 'other': GREY_TINT,
        'front': (0, 1), 'axles': 3, 'length': 9.57,
        'health': 400, 'points': 5, 'speed': 12.0, 'sound': 'vehicles/locomotive',
        'gain': 2.4, 'civilian': ('tint', (0.45, 1.0, 0.55)),
        'roof': None,
        'wheels': {'names': ('front', 'middle', 'rear'), 'at': (2.573, 0.159, -2.466), 'radius': 0.722, 'height': 0.735,
                   'reach': 0.78, 'inner': 0.60, 'outer': 0.93},
        # the model wears British Railways' emblem of 1949 on each tank and the number 47606 on each side of the cab, which
        # the war never saw: they are painted out, and the lining about them stays. The grain is the left tank's own
        'plain': [(144, 902, 194, 997, 140, 780), (413, 871, 463, 966, 140, 780),
                  (73, 1645, 165, 1677, 125, 780), (1486, 1644, 1578, 1677, 125, 780)],
    },
    'motor-pinnace': {
        'title': 'Motor pinnace',                           # a ship's boat, 17 m, by sayoend on CGTrader
        'kind': 'water', 'served': [1914, 1918], 'teams': 'entente', 'own': 'team1',
        'front': (0, 1), 'length': 17.78, 'waterline': 0.0,
        'health': 160, 'points': 3, 'speed': 6.0, 'radius': 40.0, 'gap': 8.0, 'accel': 1.0, 'brake': 1.5,
        'gain': None, 'civilian': ('hue', 0.0),
        'roof': None,
    },
    'closed-rail-car': {
        'title': 'Closed van',                              # a 10-ton covered goods van, as every railway had them
        'kind': 'rail', 'served': [1914, 1918], 'teams': 'civilian entente central', 'own': 'team1', 'other': GREY_TINT,
        'length': 6.2,
        'health': 150, 'points': 1, 'speed': 8.0,
        'gain': None, 'civilian': ('hue', 0.04),                          # oxide red to a brown
        'roof': None,
        'wheels': {'names': ('front', 'rear'), 'at': (1.475, -1.475), 'radius': 0.47, 'inner': 0.44, 'outer': 0.715},
        # the body's own is the oxide red of the Midland's and the LMS's; the others are what a railway's and a trader's vans were
        # painted, and a hue that no railway used would be a toy's
        'variants': [(0.035, 0.80, 0.85, 'Bauxite brown'), (0.105, 0.70, 0.95, 'Ochre'), (0.30, 0.55, 0.75, 'Dark green'),
                     (0.60, 0.50, 0.80, 'Slate blue'), (0.0, 0.07, 1.05, 'Grey')],
        # the model is lettered in white as a van of British Railways' own building, B98832, and XP over its 10 TON, a mark
        # of 1938, twice each: they are painted out
        'unlettered': [(393, 274, 483, 375), (1095, 350, 1184, 451), (1624, 1644, 1716, 1737), (1688, 1910, 1789, 1983)],
    },
}
GAIN_LUMA = 0.356       # a model's texture is dark: the mean luminance that its gain brings it to, if it has none given
ROOF = (512, 256)       # the tarpaulin's texture: twice as wide as it is long


def read_glb(path):
    data = open(path, 'rb').read()
    off, js, binary = 12, None, None
    while off < len(data):
        n, kind = struct.unpack('<I4s', data[off:off + 8])
        chunk = data[off + 8:off + 8 + n]
        if kind == b'JSON':
            js = json.loads(chunk)
        elif kind == b'BIN\x00':
            binary = chunk
        off += 8 + n
    return js, binary


COMPONENT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def accessor(js, binary, i):
    a = js['accessors'][i]
    view = js['bufferViews'][a['bufferView']]
    dtype = np.dtype(COMPONENT[a['componentType']])
    width = WIDTH[a['type']]
    start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = view.get('byteStride', 0) or dtype.itemsize * width
    if stride == dtype.itemsize * width:
        array = np.frombuffer(binary, dtype, a['count'] * width, start)
    else:
        raw = np.frombuffer(binary, np.uint8, a['count'] * stride, start).reshape(a['count'], stride)
        array = raw[:, :dtype.itemsize * width].copy().view(dtype)
    return array.reshape(a['count'], width) if width > 1 else array


def image(js, binary, texture):
    source = js['textures'][texture]['source']
    view = js['bufferViews'][js['images'][source]['bufferView']]
    start = view.get('byteOffset', 0)
    return Image.open(io.BytesIO(binary[start:start + view['byteLength']]))


def world_matrix(js):
    """The matrix that the scene's nodes give the first mesh that they hold, as a column vector's 4 by 4."""
    nodes = js['nodes']

    def local(node):
        if 'matrix' in node:
            return np.array(node['matrix'], float).reshape(4, 4).T
        m = np.eye(4)
        x, y, z, w = node.get('rotation', [0, 0, 0, 1])
        r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        m[:3, :3] = r * np.array(node.get('scale', [1, 1, 1]))
        m[:3, 3] = node.get('translation', [0, 0, 0])
        return m

    def walk(i, parent):
        m = parent @ local(nodes[i])
        if 'mesh' in nodes[i]:
            return m
        for c in nodes[i].get('children', []):
            found = walk(c, m)
            if found is not None:
                return found
        return None

    for root in js['scenes'][js.get('scene', 0)]['nodes']:
        found = walk(root, np.eye(4))
        if found is not None:
            return found
    return np.eye(4)


def geometry(js, binary, front):
    """The mesh in the game's axes (x forward, y left, z up), unscaled, as triangles of corners. `front` is the glTF's
    direction of the front, in its x and z."""
    prim = js['meshes'][0]['primitives'][0]
    pos = accessor(js, binary, prim['attributes']['POSITION']).astype(float)
    nor = accessor(js, binary, prim['attributes']['NORMAL']).astype(float)
    uv = accessor(js, binary, prim['attributes']['TEXCOORD_0']).astype(float)
    idx = accessor(js, binary, prim['indices']).astype(int).reshape(-1, 3)

    m = world_matrix(js)
    pos = pos @ m[:3, :3].T + m[:3, 3]
    nor = nor @ np.linalg.inv(m[:3, :3])
    nor /= np.linalg.norm(nor, axis=1)[:, None] + 1e-12
    if np.linalg.det(m[:3, :3]) < 0:
        idx = idx[:, ::-1]

    # y up: x ahead is along the front, y left is up cross front, a rotation
    fx, fz = front
    turn = lambda a: np.column_stack([a[:, 0] * fx + a[:, 2] * fz, a[:, 0] * fz - a[:, 2] * fx, a[:, 1]])
    return turn(pos), turn(nor), uv, idx


def axles(p, count=2):
    """The wheelbase, the track and the origin of the vehicle, from where its tyres touch the ground: the x of
    the middle of the axles, the y of the middle of the tyres, and the ground. The wheelbase is from the first axle's
    to the last's."""
    ground = p[:, 2].min()
    low = p[p[:, 2] < ground + 0.02 * (p[:, 2].max() - ground)]
    left, right = low[low[:, 1] > 0], low[low[:, 1] < 0]
    if count == 2:
        front, rear = low[low[:, 0] > 0], low[low[:, 0] < 0]
        first, last = front[:, 0].mean(), rear[:, 0].mean()
    else:
        # one dimension's k-means, started evenly along the length
        x = low[:, 0]
        centres = np.linspace(x.min(), x.max(), count)
        for _ in range(50):
            near = np.argmin(np.abs(x[:, None] - centres[None, :]), axis=1)
            centres = np.array([x[near == k].mean() if (near == k).any() else centres[k] for k in range(count)])
        first, last = centres.max(), centres.min()
    return (first - last, left[:, 1].mean() - right[:, 1].mean(), (first + last) / 2, (left[:, 1].mean() + right[:, 1].mean()) / 2, ground)


def fmt(x):
    s = '%.4f' % x
    s = s.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def write_obj(path, vehicle, p, n, uv, idx, roof):
    """As the stand-ins are written: `v X Z Y`, faces reversed, and the roof's faces under a material of their own. A glTF's
    v runs down its picture and an OBJ's runs up, which the engine turns back: so v is written as 1 - v."""
    v, vt, vn, body = {}, {}, {}, []
    for material, faces in (('body', idx[~roof]), ('roof', idx[roof])):
        if not len(faces):
            continue
        body.append('usemtl vehicles/%s/%s' % (vehicle, material))
        for tri in faces:
            corner = []
            for k in (0, 2, 1):
                i = tri[k]
                a = v.setdefault('%s %s %s' % (fmt(p[i, 0]), fmt(p[i, 2]), fmt(p[i, 1])), len(v) + 1)
                b = vt.setdefault('%.5f %.5f' % (uv[i, 0], 1 - uv[i, 1]), len(vt) + 1)
                c = vn.setdefault('%.4f %.4f %.4f' % (n[i, 0], n[i, 2], n[i, 1]), len(vn) + 1)
                corner.append('%d/%d/%d' % (a, b, c))
            body.append('f ' + ' '.join(corner))
    lines = ['# %s.obj, by scripts/aces/vehicle_glb.py.' % vehicle]
    lines += ['v ' + k for k in v] + ['vt ' + k for k in vt] + ['vn ' + k for k in vn] + body
    open(path, 'w').write('\n'.join(lines) + '\n')


def roof_faces(p, n_face, centroid, above, behind):
    """The faces of the tarpaulin's top: those that face up, above the bed's rails, behind the cab's canvas."""
    lo, hi = p.min(0), p.max(0)
    height = hi[2] - lo[2]
    return (n_face[:, 2] > 0.35) & (centroid[:, 2] > lo[2] + above * height) & (centroid[:, 0] < lo[0] + behind * (hi[0] - lo[0]))


def islands(p, tris):
    """Which piece of the mesh each face is in, where a piece is the faces that share a corner's place."""
    _, weld = np.unique(np.round(p / 1e-4).astype(np.int64), axis=0, return_inverse=True)
    weld = weld.reshape(-1)
    parent = np.arange(weld.max() + 1)

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for tri in tris:
        a, b, c = (find(weld[i]) for i in tri)
        parent[b] = a
        parent[find(c)] = find(a)
    return np.array([find(weld[tri[0]]) for tri in tris])


def axle_geometry(wheels):
    """The x, the height of the centre and the radius of each axle's wheels, as the model has them: the front tyres of a truck are
    not the rear's, and no tyre's centre is exactly its radius from the ground. 'radii' and 'heights' list them by axle; 'radius'
    and 'height' give one for all, and a height that is not given is the radius."""
    count = len(wheels['at'])
    radii = list(wheels.get('radii', [wheels.get('radius')] * count))
    heights = list(wheels.get('heights', [wheels.get('height')] * count))
    heights = [h if h is not None else r for h, r in zip(heights, radii)]
    return list(wheels['at']), heights, radii


def wheel_faces(p, tris, wheels):
    """The axle that each face is a wheel of, or -1: a face whose corners are all within the tyre's radius of the axle's, seen
    from the side, and whose middle is in the wheel's band of |y|, which keeps the axle and the springs inboard, and the rods outboard,
    in the hull. The radius and the centre must be the tyre's own: a circle drawn to a tyre that is taller than it is thought to be,
    or whose centre is higher, leaves its upper part in the hull, which does not turn with the wheel."""
    corners = p[tris]
    outside = np.abs(corners[:, :, 1].mean(1))
    owner = np.full(len(tris), -1)
    xs, heights, radii = axle_geometry(wheels)
    for k, x in enumerate(xs):
        d = np.hypot(corners[:, :, 0] - x, corners[:, :, 2] - heights[k]).max(1)
        inside = (d <= wheels.get('reach', radii[k] * 1.05)) & (outside >= wheels['inner']) & (outside <= wheels['outer'])
        owner[inside & (owner < 0)] = k
    if wheels.get('islands'):
        piece = islands(p, tris)
        for r in np.unique(piece[owner >= 0]):
            mine = piece == r
            if (owner[mine] >= 0).mean() < 0.9:
                owner[mine] = -1
    return owner


# ---------------------------------------------------------------------------------------------------
# Textures

def grain(shape, seed, amount):
    return (np.random.default_rng(seed).random(shape) - 0.5) * amount


def paint_roof(base, mark, seed, soot=False):
    """A canvas of one colour, with a little weave, and its marking over the middle, a circle in metres."""
    w, h = ROOF
    img = np.empty((h, w, 3), float)
    img[:] = base
    img += grain((h, w, 1), seed, 16)
    if soot:
        img *= 0.8 + 0.2 * np.random.default_rng(seed).random((h, w, 1))
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    cx, cy = w // 2, h // 2
    if mark == 'roundel':        # the British: blue, white, red
        for radius, colour in ((112, (24, 40, 110)), (78, (235, 235, 235)), (42, (170, 30, 30))):
            d.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=colour)
    elif mark == 'cross':        # the German: a black cross with a white edge
        for half, thick, colour in ((120, 40, (235, 235, 235)), (110, 31, (16, 16, 16))):
            d.rectangle((cx - half, cy - thick, cx + half, cy + thick), fill=colour)
            d.rectangle((cx - thick, cy - half, cx + thick, cy + half), fill=colour)
    elif mark == 'stripe':       # a civilian's: a plain stripe, not a team's
        d.rectangle((0, cy - 12, w, cy + 12), fill=(190, 170, 110))
    return im


def weave_normal():
    """A canvas weave as a DirectX-style normal map: the height is two crossed sines, its slope the normal."""
    w, h = ROOF
    x, y = np.meshgrid(np.arange(w), np.arange(h))
    height = np.sin(x * 2 * math.pi / 6) * np.sin(y * 2 * math.pi / 6)
    dx = np.gradient(height, axis=1) * 1.2
    dy = np.gradient(height, axis=0) * 1.2          # the image's rows run down: DirectX green is -dh/drow
    nrm = np.dstack([-dx, dy, np.ones_like(dx)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    return Image.fromarray(np.clip((nrm * .5 + .5) * 255 + .5, 0, 255).astype(np.uint8))


def write_jpeg(im, path):
    im.convert('RGB').save(path, quality=90, optimize=True)


PLAIN_OF = 2048         # the width of the texture that a `plain` box's pixels are counted in
PLAIN_EDGE = 7          # how far along itself each side of a box is smoothed, in pixels, before the box is filled from it
PLAIN_GRAIN = 3         # the blur that the grain is the paint less, in pixels


def plain(base, boxes):
    """The base colour with each box painted out: `(left, top, right, bottom, grain left, grain top)`, in pixels of a
    texture PLAIN_OF wide, the right and the bottom not in it. A box is filled from the paint on its four sides, each
    smoothed along itself, as a Coons patch is: so it must lie in plain paint, clear of what it paints out and of any
    lining. It then takes the grain of the plain paint whose corner the box names, which is that paint less its own blur,
    or the box would be a smooth patch in paint that is not."""
    from PIL import ImageFilter
    k = base.shape[1] / PLAIN_OF
    out = base.copy()

    def along(line):
        pad = PLAIN_EDGE // 2
        line = np.concatenate([line[:1].repeat(pad, 0), line, line[-1:].repeat(pad, 0)])
        return np.stack([np.convolve(line[:, c], np.full(PLAIN_EDGE, 1 / PLAIN_EDGE), 'valid') for c in range(3)], axis=1)

    for box in boxes:
        x0, y0, x1, y1, gx, gy = (int(round(v * k)) for v in box)
        nx, ny = x1 - x0, y1 - y0
        top, bottom = along(base[y0 - 1, x0:x1]), along(base[y1, x0:x1])
        left, right = along(base[y0:y1, x0 - 1]), along(base[y0:y1, x1])
        u, v = ((np.arange(nx) + .5) / nx)[None, :, None], ((np.arange(ny) + .5) / ny)[:, None, None]
        corners = ((1 - u) * (1 - v) * (top[0] + left[0]) + u * (1 - v) * (top[-1] + right[0]) +
                   (1 - u) * v * (bottom[0] + left[-1]) + u * v * (bottom[-1] + right[-1])) / 2
        fill = (1 - v) * top[None] + v * bottom[None] + (1 - u) * left[:, None] + u * right[:, None] - corners
        paint = base[gy:gy + ny, gx:gx + nx]
        soft = Image.fromarray((paint * 255 + .5).astype(np.uint8)).filter(ImageFilter.GaussianBlur(PLAIN_GRAIN))
        out[y0:y1, x0:x1] = np.clip(fill + paint - np.asarray(soft).astype(float) / 255, 0, 1)
    return out


LETTER = 0.6            # a pixel whose least channel is over this is white lettering, on a paint that is darker
LETTER_EDGE = 3         # how far about such a pixel its soft edge reaches, in pixels of a texture PLAIN_OF wide
LETTER_ROUNDS = 400     # how many times the paint about a letter is drawn in over it


def unletter(base, boxes):
    """The base colour with the white lettering in each box painted out: `(left, top, right, bottom)`, in pixels of a
    texture PLAIN_OF wide. Only a letter's own pixels are painted, and their soft edge: the paint about each stroke is
    drawn in over it, each pixel the mean of the four beside it, until it is still, so that the planks between the
    letters stay as they are. Each painted pixel then takes the grain of one of the box's others, by chance, of those
    whose grain is the paint's and not a plank's groove or a speck, or the strokes would be read as smooth paint. A box's
    edge must be clear of its lettering."""
    from PIL import ImageFilter
    k = base.shape[1] / PLAIN_OF
    out = base.copy()
    rng = np.random.default_rng(1918)
    for box in boxes:
        x0, y0, x1, y1 = (int(round(v * k)) for v in box)
        paint = out[y0:y1, x0:x1].copy()
        letter = paint.min(axis=2) > LETTER
        for _ in range(int(np.ceil(LETTER_EDGE * k))):
            wide = letter.copy()
            wide[1:] |= letter[:-1]; wide[:-1] |= letter[1:]; wide[:, 1:] |= letter[:, :-1]; wide[:, :-1] |= letter[:, 1:]
            letter = wide
        if letter[0].any() or letter[-1].any() or letter[:, 0].any() or letter[:, -1].any():
            sys.exit('a box of lettering, %s, is not clear of it at its edge' % (box,))
        paint[letter] = np.median(paint[~letter], axis=0)
        for _ in range(LETTER_ROUNDS):
            mean = paint.copy()
            mean[1:-1, 1:-1] = (paint[:-2, 1:-1] + paint[2:, 1:-1] + paint[1:-1, :-2] + paint[1:-1, 2:]) / 4
            paint[letter] = mean[letter]
        soft = Image.fromarray((paint * 255 + .5).astype(np.uint8)).filter(ImageFilter.GaussianBlur(PLAIN_GRAIN))
        grain = (paint - np.asarray(soft).astype(float) / 255)[~letter]
        grain = grain[np.abs(grain).max(axis=1) <= 3 * np.median(np.abs(grain))]    # less the grooves and the specks
        paint[letter] += grain[rng.integers(0, len(grain), int(letter.sum()))]
        out[y0:y1, x0:x1] = np.clip(paint, 0, 1)
    return out


def colour_maps(js, binary, size, gain, boxes=(), lettered=()):
    """The model's base colour, its normal map (DirectX) and its specularmap. `boxes` are painted out of the base
    colour, by plain(), and the white lettering in `lettered`, by unletter()."""
    material = js['materials'][0]
    pbr = material.get('pbrMetallicRoughness', {})
    # the order of the file's textures is the exporter's, and not always base colour, roughness and metal, then normal
    texture = lambda slot, found, otherwise: (found or {}).get('index', otherwise)
    base = np.asarray(image(js, binary, texture('base', pbr.get('baseColorTexture'), 0)).convert('RGB').resize((size, size), Image.LANCZOS)).astype(float) / 255
    rough_metal = np.asarray(image(js, binary, texture('mr', pbr.get('metallicRoughnessTexture'), 1)).convert('RGB').resize((size, size), Image.LANCZOS)).astype(float) / 255
    normal = np.asarray(image(js, binary, texture('normal', material.get('normalTexture'), 2)).convert('RGB').resize((size, size), Image.LANCZOS)).astype(float) / 255
    rough, metal = rough_metal[..., 1:2], rough_metal[..., 2:3]

    if gain is None:
        gain = GAIN_LUMA / max(float((base @ np.array([0.3, 0.59, 0.11])).mean()), 1e-3)
    base = unletter(plain(base, boxes), lettered)       # after the gain is found, which is the model's as it came
    diffuse = np.clip(base * gain * (1 - 0.5 * metal), 0, 1)
    specular = np.clip((1 - rough) * ((1 - metal) * 0.5 + metal * base), 0, 1)
    normal[..., 1] = 1 - normal[..., 1]             # OpenGL's green up, DirectX's down
    return diffuse, normal, specular


def turn_hue(diffuse, turn):
    hsv = np.asarray(Image.fromarray((diffuse * 255 + .5).astype(np.uint8)).convert('HSV')).astype(float)
    hsv[..., 0] = (hsv[..., 0] + turn * 255) % 256
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.5, 0, 255)
    return np.asarray(Image.fromarray(hsv.astype(np.uint8), 'HSV').convert('RGB')).astype(float) / 255


def grade(diffuse, turn, saturation, value):
    """The body in another paint: its hue turned, as a share of the circle, and its saturation and its value scaled."""
    hsv = np.asarray(Image.fromarray((diffuse * 255 + .5).astype(np.uint8)).convert('HSV')).astype(float)
    hsv[..., 0] = (hsv[..., 0] + turn * 255) % 256
    hsv[..., 1] = np.clip(hsv[..., 1] * saturation, 0, 255)
    hsv[..., 2] = np.clip(hsv[..., 2] * value, 0, 255)
    return np.asarray(Image.fromarray(hsv.astype(np.uint8), 'HSV').convert('RGB')).astype(float) / 255


def recolour(diffuse, tint):
    """The model in another team's paint: its luminance, in the tint."""
    luma = diffuse @ np.array([0.3, 0.59, 0.11])
    return np.clip(luma[..., None] * np.array(tint) * 1.05 + np.array([0.02, 0.03, 0.03]), 0, 1)


def wreck(diffuse, seed):
    soot = 0.55 + 0.45 * np.random.default_rng(seed).random(diffuse.shape[:2] + (1,))
    return np.clip(diffuse * 0.22 * soot, 0, 1)


def write_material(directory, vehicle, name, diffuse, normal, specular, roughness=1.0, specularity=1.0):
    text = '{\n\tdiffusemap vehicles/%s/%s\n\tnormalmap vehicles/%s/%s\n\tspecularmap vehicles/%s/%s\n' % (
        vehicle, name, vehicle, normal, vehicle, specular)
    text += '\troughness %g\n\tspecularity %g\n}\n' % (roughness, specularity)
    open(os.path.join(directory, name + '.mat'), 'w').write(text)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('vehicle', choices=sorted(VEHICLES))
    parser.add_argument('glb')
    parser.add_argument('out', nargs='?')
    parser.add_argument('--size', type=int, default=2048, help='the largest texture, in pixels')
    args = parser.parse_args()

    NAME, spec = args.vehicle, VEHICLES[args.vehicle]
    out = args.out or os.path.join(DATA, 'target', 'aces', 'models', 'vehicles', NAME)

    js, binary = read_glb(args.glb)
    p, n, uv, idx = geometry(js, binary, spec.get('front', (-1, 0)))

    # to metres, about the middle of the axles on the ground; a boat's, amidships on its centreline, at its waterline, which is the
    # model's own height in its own units
    if 'waterline' in spec:
        wheelbase = track = 0.0
        mid_x, mid_y, ground = (p[:, 0].max() + p[:, 0].min()) / 2, (p[:, 1].max() + p[:, 1].min()) / 2, spec['waterline']
    else:
        wheelbase, track, mid_x, mid_y, ground = axles(p, spec.get('axles', 2))
    scale = spec['length'] / (p[:, 0].max() - p[:, 0].min()) if 'length' in spec else spec['wheelbase'] / wheelbase
    wheelbase *= scale
    origin = np.array([mid_x, mid_y, ground])
    p = (p - origin) * scale
    track *= scale

    tri = p[idx]
    face_n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    face_n /= np.linalg.norm(face_n, axis=1)[:, None] + 1e-12
    roof = roof_faces(p, face_n, tri.mean(1), *spec['roof']) if spec['roof'] else np.zeros(len(idx), bool)

    # the tarpaulin's faces get a plan view of their own, so each corner of one is its own: the faces are rebuilt, the roof's last
    corners_p, corners_n, corners_uv = [], [], []
    tris = []
    rpts = tri[roof].reshape(-1, 3)
    if len(rpts):
        x0, y0, y1 = rpts[:, 0].min(), rpts[:, 1].min(), rpts[:, 1].max()
        span = max(rpts[:, 0].max() - x0, 2 * (y1 - y0))
    for k, face in enumerate(idx):
        first = len(corners_p)
        for i in face:
            corners_p.append(p[i])
            corners_n.append(n[i])
            if roof[k]:
                corners_uv.append(((p[i][0] - x0) / span, ((p[i][1] - (y0 + y1) / 2) / (span / 2)) * .5 + .5))
            else:
                corners_uv.append(uv[i])
        tris.append((first, first + 1, first + 2))
    corners_p, corners_n, corners_uv = np.array(corners_p), np.array(corners_n), np.array(corners_uv)
    tris = np.array(tris)

    os.makedirs(out, exist_ok=True)
    write_obj(os.path.join(out, NAME + '.obj'), NAME, corners_p, corners_n, corners_uv, tris, roof)

    # its wheels are models of their own, a pair of tyres to an axle, and what is left is the hull
    parts, wheels = [], spec.get('wheels')
    numWheelFaces = 0
    if wheels:
        owner = wheel_faces(corners_p, tris, wheels)
        numWheelFaces = int((owner >= 0).sum())
        write_obj(os.path.join(out, 'hull.obj'), NAME, corners_p, corners_n, corners_uv, tris[owner < 0], roof[owner < 0])
        xs, heights, radii = axle_geometry(wheels)
        for k, name in enumerate(wheels['names']):
            mine = owner == k
            if not mine.any():
                sys.exit('%s: no face of the %s wheels was found, from x %g at radius %g' % (NAME, name, xs[k], radii[k]))
            write_obj(os.path.join(out, 'wheels_%s.obj' % name), NAME, corners_p, corners_n, corners_uv, tris[mine], roof[mine])
            parts.append({'name': '%s wheels' % name, 'model': 'wheels_%s.obj' % name, 'driver': 'wheels',
                          'pivot': [xs[k], 0.0, heights[k]], 'axis': [0, 1, 0], 'radius': radii[k]})

    # materials
    diffuse, normal, specular = colour_maps(js, binary, args.size, spec['gain'], spec.get('plain', ()), spec.get('unlettered', ()))
    write_jpeg(Image.fromarray((normal * 255 + .5).astype(np.uint8)), os.path.join(out, 'body_norm.jpg'))
    # the map is a reflectance: the source's shine times (8 / (p + 2)) ** (1 / 2.2), p = (1 + 1) ** 4
    write_jpeg(Image.fromarray((specular[..., 0] * 0.6917 * 255 + .5).astype(np.uint8)), os.path.join(out, 'body_spec.jpg'))
    own = spec['own']
    other = 'team1' if own == 'team2' else 'team2'
    used = {'team1': 'entente' in spec['teams'].split(), 'team2': 'central' in spec['teams'].split()}
    how, value = spec['civilian']
    civilian = 'civilian' in spec['teams'].split()
    skins = {
        'body': (turn_hue(diffuse, value) if how == 'hue' else recolour(diffuse, value)) if civilian else diffuse,
        'body_wreck': wreck(diffuse, 1),
    }
    # the material that each team's skin gives `body`: where no civilian has it, the model's own colours are `body` itself
    paint = {'wreck': 'body_wreck'}
    if used[own]:
        paint[own] = 'body_' + own if civilian else 'body'
        if civilian:
            skins['body_' + own] = diffuse
    if used[other]:
        paint[other] = 'body_' + other
        skins['body_' + other] = recolour(diffuse, spec['other'])
    variants = spec.get('variants', [])
    for k, (turn, saturation, brightness, label) in enumerate(variants, 1):
        skins['body_v%d' % k] = grade(diffuse, turn, saturation, brightness)
    for name, array in skins.items():
        write_jpeg(Image.fromarray((np.clip(array, 0, 1) * 255 + .5).astype(np.uint8)), os.path.join(out, name + '.jpg'))
        write_material(out, NAME, name, name, 'body_norm', 'body_spec')

    if spec['roof']:
        weave_normal().save(os.path.join(out, 'roof_norm.png'))
        Image.fromarray(np.full((ROOF[1], ROOF[0]), 28, np.uint8)).save(os.path.join(out, 'roof_spec.png'))
        canvas = spec['canvas']
        roofs = {
            'roof': paint_roof(canvas[''], 'stripe', 11),
            'roof_wreck': paint_roof(CHAR, None, 14, soot=True),
        }
        if used['team1']:
            roofs['roof_team1'] = paint_roof(canvas['team1'], 'roundel', 12)
        if used['team2']:
            roofs['roof_team2'] = paint_roof(canvas['team2'], 'cross', 13)
        for name, im in roofs.items():
            im.save(os.path.join(out, name + '.png'))
            write_material(out, NAME, name, name, 'roof_norm', 'roof_spec', roughness=1.0, specularity=0.3)

    teams = {'team1': ("The Entente's", 'the roundel'), 'team2': ("The Central Powers'", 'the cross')}
    notes = {team: '%s: %s%s.' % (
        teams[team][0], 'its own colours' if team == own else 'a recolour',
        ', and %s on its tarpaulin' % teams[team][1] if spec['roof'] else '') for team in teams if used[team]}
    notes['wreck'] = "Burnt out."
    for skin, note in notes.items():
        with open(os.path.join(out, skin + '.skin'), 'w') as f:
            f.write('# %s\nvehicles/%s/body,vehicles/%s/%s\n' % (note, NAME, NAME, paint[skin]))
            if spec['roof']:
                f.write('vehicles/%s/roof,vehicles/%s/roof_%s\n' % (NAME, NAME, skin))
    for k, (turn, saturation, brightness, label) in enumerate(variants, 1):
        with open(os.path.join(out, 'variant%d.skin' % k), 'w') as f:
            f.write('# %s: the body turned in hue by %g, saturation by %g and value by %g.\nvehicles/%s/body,vehicles/%s/body_v%d\n' % (
                label, turn, saturation, brightness, NAME, NAME, k))

    lo, hi = corners_p.min(0), corners_p.max(0)
    data = {
        'title': spec['title'],
        'kind': spec.get('kind', 'road'),
        'served': spec['served'],
        'teams': spec['teams'],
        'health': spec['health'],
        'points': spec['points'],
        'mins': [round(float(x), 2) for x in lo],
        'maxs': [round(float(x), 2) for x in hi],
        'wheelbase': round(wheelbase, 2),
        'track': round(float(track), 2),
        'length': round(float(hi[0] - lo[0]), 1),
        'speed': spec['speed'],
    }
    # the loop that it is heard by, of sounds/, where it has one; and a boat's handling, where the type's own is not the default
    for key in ('sound', 'radius', 'gap', 'accel', 'brake'):
        if key in spec:
            data[key] = spec[key]
    if variants:
        data['variants'] = len(variants)
    if parts:
        data['hull'] = 'hull.obj'
        data['parts'] = parts
    text = json.dumps(data, indent=2, ensure_ascii=False)
    import re
    text = re.sub(r'\[\s+([^\[\]]*?)\s+\]', lambda m: '[' + ' '.join(m.group(1).split()) + ']', text)
    open(os.path.join(out, 'vehicle.json'), 'w').write(text + '\n')
    print('%s: %d triangles (%d of them the tarpaulin\'s, %d the wheels\'), %.2f m by %.2f m by %.2f m; wheelbase %.2f, track %.2f' % (
        NAME, len(idx), int(roof.sum()), numWheelFaces, hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], wheelbase, track))


if __name__ == '__main__':
    main()
