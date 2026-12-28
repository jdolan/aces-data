#!/usr/bin/env python3
"""Converts a vehicle that Jay made with Meshy, a glTF binary, into a vehicle type of the game's.

    vehicle_glb.py VEHICLE GLB [OUT]       OUT defaults to target/aces/models/vehicles/VEHICLE

VEHICLE is a key of `VEHICLES` below, which says what the vehicle is, and what its model does not: its real wheelbase, the
years it served and for whom, and how its tarpaulin and its skins are painted. A vehicle that comes after is one more entry.
It writes `VEHICLE.obj`, its materials, `vehicle.json` and the three skins, `team1.skin`, `team2.skin` and `wreck.skin`.
The model is one mesh and one material, so its wheels do not turn, and the body and the tarpaulin are two materials of the
game's: the tarpaulin's top, if the vehicle has one, is cut out as `roof`, which a skin marks, with the roundel or the cross, as
the stand-ins' roofs are, for a pilot who sees it from 300 m. The rest, the `body`, keeps the model's own texture.

The glTF is y up, and the file's nodes may turn and scale the mesh, as Sketchfab's do: they are applied. Its front is toward -x
and its left toward +z unless the vehicle's `front` says another way: this is a rotation of the axes, not a mirror, and the
vehicle is scaled so that its wheelbase, or its length, is the real one. Its origin is on the ground, midway between its axles, on its
centreline. Where the tyres touch the ground gives the wheelbase and the track, which `vehicle.json` records for the game to
stand it by.

A material's PBR maps become Quetoo's, as fbx2obj.py does: the base colour, darkened where the surface is metal, is the
diffusemap; the glTF's OpenGL normal map has its green inverted, to the DirectX-style that the engine reads; and the
specularmap is the roughness, inverted, as the intensity of the sheen. The model's colours are dark, and are brightened by its
`gain`. The skin of the team that used the vehicle is the model's own colours; the other team's is a recolour, a vehicle that
it captured; the civilian's, which is the model as it stands in a scenario with no team, is its hue turned, a commercial
vehicle's.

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
# `road` unless it is `rail`.
FIELD_GREY = (0.92, 1.0, 1.0)
KHAKI_TINT = (1.15, 1.0, 0.72)
CHAR = (34, 30, 28)

VEHICLES = {
    'liberty-truck': {
        'title': 'Liberty Class B truck',                  # the US Army's, 1917 and 1918
        'served': [1917, 1918], 'teams': 'entente', 'own': 'team1', 'other': FIELD_GREY,
        'wheelbase': 3.66,                                  # 144 inches
        'health': 120, 'points': 1, 'speed': 6.0,
        'gain': 1.65, 'civilian': ('hue', 0.38),                          # olive to a commercial blue
        'roof': (0.80, 0.60),
        'canvas': {'': (150, 140, 112), 'team1': (118, 108, 76), 'team2': (96, 102, 98)},
    },
    'german-lorry': {
        'title': 'German lorry',                            # the army's, with its eagle, from 1914
        'served': [1914, 1918], 'teams': 'central', 'own': 'team2', 'other': KHAKI_TINT,
        'wheelbase': 3.9,
        'health': 120, 'points': 1, 'speed': 6.0,
        'gain': None, 'civilian': ('hue', -0.28),                         # field green to a commercial brown
        'roof': (0.80, 0.60),
        'canvas': {'': (150, 140, 112), 'team1': (118, 108, 76), 'team2': (96, 84, 58)},
    },
    'jinty': {
        'title': 'Jinty 0-6-0T',                           # the Midland's and the LMS's tank engine, by pasquill on Sketchfab
        'kind': 'rail', 'served': [1914, 1918], 'teams': 'entente', 'own': 'team1', 'other': FIELD_GREY,
        'front': (0, 1), 'axles': 3, 'length': 9.57,
        'health': 400, 'points': 5, 'speed': 12.0,
        'gain': 2.4, 'civilian': ('tint', (0.45, 1.0, 0.55)),
        'roof': None,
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


def colour_maps(js, binary, size, gain):
    """The model's base colour, its normal map (DirectX) and its specularmap."""
    base = np.asarray(image(js, binary, 0).convert('RGB').resize((size, size), Image.LANCZOS)).astype(float) / 255
    rough_metal = np.asarray(image(js, binary, 1).convert('RGB').resize((size, size), Image.LANCZOS)).astype(float) / 255
    normal = np.asarray(image(js, binary, 2).convert('RGB').resize((size, size), Image.LANCZOS)).astype(float) / 255
    rough, metal = rough_metal[..., 1:2], rough_metal[..., 2:3]

    if gain is None:
        gain = GAIN_LUMA / max(float((base @ np.array([0.3, 0.59, 0.11])).mean()), 1e-3)
    diffuse = np.clip(base * gain * (1 - 0.5 * metal), 0, 1)
    specular = np.clip((1 - rough) * ((1 - metal) * 0.5 + metal * base), 0, 1)
    normal[..., 1] = 1 - normal[..., 1]             # OpenGL's green up, DirectX's down
    return diffuse, normal, specular


def turn_hue(diffuse, turn):
    hsv = np.asarray(Image.fromarray((diffuse * 255 + .5).astype(np.uint8)).convert('HSV')).astype(float)
    hsv[..., 0] = (hsv[..., 0] + turn * 255) % 256
    hsv[..., 1] = np.clip(hsv[..., 1] * 1.5, 0, 255)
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
    text += '\troughness %g\n\thardness 1\n\tspecularity %g\n}\n' % (roughness, specularity)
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

    # to metres, about the middle of the axles on the ground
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

    # materials
    diffuse, normal, specular = colour_maps(js, binary, args.size, spec['gain'])
    write_jpeg(Image.fromarray((normal * 255 + .5).astype(np.uint8)), os.path.join(out, 'body_norm.jpg'))
    write_jpeg(Image.fromarray((specular[..., 0] * 255 + .5).astype(np.uint8)), os.path.join(out, 'body_spec.jpg'))
    own, other = spec['own'], 'team1' if spec['own'] == 'team2' else 'team2'
    how, value = spec['civilian']
    skins = {
        'body': turn_hue(diffuse, value) if how == 'hue' else recolour(diffuse, value),
        'body_' + own: diffuse,
        'body_' + other: recolour(diffuse, spec['other']),
        'body_wreck': wreck(diffuse, 1),
    }
    for name, array in skins.items():
        write_jpeg(Image.fromarray((np.clip(array, 0, 1) * 255 + .5).astype(np.uint8)), os.path.join(out, name + '.jpg'))
        write_material(out, NAME, name, name, 'body_norm', 'body_spec')

    if spec['roof']:
        weave_normal().save(os.path.join(out, 'roof_norm.png'))
        Image.fromarray(np.full((ROOF[1], ROOF[0]), 22, np.uint8)).save(os.path.join(out, 'roof_spec.png'))
        canvas = spec['canvas']
        roofs = {
            'roof': paint_roof(canvas[''], 'stripe', 11),
            'roof_team1': paint_roof(canvas['team1'], 'roundel', 12),
            'roof_team2': paint_roof(canvas['team2'], 'cross', 13),
            'roof_wreck': paint_roof(CHAR, None, 14, soot=True),
        }
        for name, im in roofs.items():
            im.save(os.path.join(out, name + '.png'))
            write_material(out, NAME, name, name, 'roof_norm', 'roof_spec', roughness=1.0, specularity=0.3)

    teams = {'team1': ("The Entente's", 'the roundel'), 'team2': ("The Central Powers'", 'the cross')}
    notes = {team: '%s: %s%s.' % (
        teams[team][0], 'its own colours' if team == own else 'a recolour, a vehicle that it captured',
        ', and %s on its tarpaulin' % teams[team][1] if spec['roof'] else '') for team in teams}
    notes['wreck'] = "Burnt out."
    for skin, note in notes.items():
        with open(os.path.join(out, skin + '.skin'), 'w') as f:
            f.write('# %s\nvehicles/%s/body,vehicles/%s/body_%s\n' % (note, NAME, NAME, skin))
            if spec['roof']:
                f.write('vehicles/%s/roof,vehicles/%s/roof_%s\n' % (NAME, NAME, skin))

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
    text = json.dumps(data, indent=2, ensure_ascii=False)
    import re
    text = re.sub(r'\[\s+([^\[\]]*?)\s+\]', lambda m: '[' + ' '.join(m.group(1).split()) + ']', text)
    open(os.path.join(out, 'vehicle.json'), 'w').write(text + '\n')
    print('%s: %d triangles (%d of them the tarpaulin\'s), %.2f m by %.2f m by %.2f m; wheelbase %.2f, track %.2f' % (
        NAME, len(idx), int(roof.sum()), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], wheelbase, track))


if __name__ == '__main__':
    main()
