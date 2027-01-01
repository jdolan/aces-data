#!/usr/bin/env python3
"""Converts a ship that was modelled in many parts, a glTF binary with a mesh and a material for each, into a vehicle type of the game's.

    vessel_glb.py VESSEL GLB [OUT]       OUT defaults to target/aces/models/vehicles/VESSEL

VESSEL is a key of `VESSELS` below, which says what the ship is, and what its model does not: its real length, the years that it
served and for whom, and how it handles. `vehicle_glb.py` does the same for a vehicle that is one mesh with one material, a truck
or a van; a ship that is made of fifty is not one, and each of its parts keeps the texture that it came with.

It writes `VESSEL.obj`, a material for each of the model's, `vehicle.json`, and the skins of the teams that used it: `team1.skin`
for the Entente's, `team2.skin` for the Central Powers', and `wreck.skin`, which is a burnt-out ship's, and which the game puts
on a ship while it goes down by the head.

The glTF is y up, and the file's nodes may turn and scale the mesh, as Sketchfab's do: they are applied. Its bow is toward the
`front` of the table, as its x and z. The ship is scaled so that it is the real length, and its origin is at the waterline,
amidships, on its centreline, where a vessel's is: it floats with that on the water. The waterline is the model's own: its hull's
texture has the red of the anti-fouling below it, and the grey above, and the join is a level line, which is the height
`waterline` of the table gives, in the model's own units.

A material's base colour is the `diffusemap`. The model has no normal map and no roughness map: a part that is big enough to
show a relief has one made from its own luminance, where the paint is thick and the rust is not, and the others share a flat one;
and the specularmap is a sheen of paint, which rust and dirt, being dark, take away from the hull.

Needs numpy and Pillow.
"""
import argparse
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, '..', '..'))

sys.path.insert(0, HERE)      # python3 -I leaves the script's own directory out
import vehicle_glb as vg

# what the model does not say. `front` is where the bow is in the glTF, as its x and z; `length` is the real length overall,
# that the hull is scaled to; `hull` is the part of a material's name that its hull's has; `waterline` is the model's own, in its
# units, above its origin as the file has it; `drop` are the materials that are left out, as their name has them; `big` is the
# size, in pixels, beyond which a texture is given a normal map of its own; the rest is the type's, which `vehicle.json` records.
VESSELS = {
    'v-class-destroyer': {
        'title': 'V-class destroyer',                      # the Admiralty's, built from 1916, by fabirbige on Sketchfab
        'served': [1917, 1918], 'teams': 'entente',
        'front': (0, 1), 'length': 95.1, 'hull': 'Vampire', 'waterline': 0.0,
        'drop': ['transparent_glass_alpha'],               # eight faces, the bridge's windows, which the hull's texture has painted
        'big': 400, 'bump': 1.4,
        'health': 900, 'points': 12, 'speed': 14.0,
        'radius': 150.0, 'gap': 30.0, 'accel': 0.5, 'brake': 1.0,
    },
}

FLAT_NORMAL = (128, 128, 255)
FLAT_SPECULAR = 56


def node_matrices(js):
    """The matrix that the scene's nodes give each mesh, as a column vector's 4 by 4, by the mesh's index."""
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

    def walk(i, parent, found):
        m = parent @ local(nodes[i])
        if 'mesh' in nodes[i]:
            found[nodes[i]['mesh']] = m
        for c in nodes[i].get('children', []):
            walk(c, m, found)

    found = {}
    for root in js['scenes'][js.get('scene', 0)]['nodes']:
        walk(root, np.eye(4), found)
    return found


def slug(name, used):
    """A material's file name: the model's, without its catalogue number and its serial number, short."""
    words = [w for w in re.split(r'[^A-Za-z0-9]+', name.lower()) if w]
    words = [w for w in words if not re.fullmatch(r'[a-z]{1,4}\d{2,4}|\d+', w)]
    base = '_'.join(words)[:20].strip('_') or 'part'
    result, n = base, 2
    while result in used:
        result = '%s%d' % (base, n)
        n += 1
    return result


def bump_normal(diffuse, strength):
    """A DirectX normal map from the picture's own luminance, as paint's relief and rivets' are."""
    height = diffuse @ np.array([0.3, 0.59, 0.11])
    height = np.asarray(Image.fromarray((height * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))).astype(float) / 255
    dx = np.gradient(height, axis=1) * strength * 6
    dy = np.gradient(height, axis=0) * strength * 6          # the image's rows run down: DirectX green is -dh/drow
    normal = np.dstack([-dx, dy, np.ones_like(dx)])
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    return np.clip((normal * .5 + .5) * 255 + .5, 0, 255).astype(np.uint8)


def sheen(diffuse):
    """The specularmap: paint has a sheen, and rust and dirt, being dark, have little."""
    luma = diffuse @ np.array([0.3, 0.59, 0.11])
    return np.clip((0.10 + 0.45 * luma) * 255, 0, 255).astype(np.uint8)


def flat(out, size):
    """The names of a flat normalmap and an even specularmap, as large as the picture that they go with."""
    name = 'flat_%dx%d' % size
    vg.write_jpeg(Image.new('RGB', size, FLAT_NORMAL), os.path.join(out, name + '_norm.jpg'))
    vg.write_jpeg(Image.new('RGB', size, (FLAT_SPECULAR,) * 3), os.path.join(out, name + '_spec.jpg'))
    return name + '_norm', name + '_spec'


def write_obj(path, vessel, p, n, uv, faces, names):
    """`v X Z Y`, faces reversed, a group of faces under each material, as vehicle_glb.py writes them. A glTF's v runs down its
    picture and an OBJ's runs up, which the engine turns back: so v is written as 1 - v."""
    v, vt, vn, body = {}, {}, {}, []
    for material in sorted(faces):
        body.append('usemtl vehicles/%s/%s' % (vessel, names[material]))
        for tri in faces[material]:
            corner = []
            # a glTF's picture may be wrapped, its v being any number: a face is moved by the whole turns that put it in the picture
            turns = np.floor(uv[tri][:, 1].mean())
            for k in (0, 2, 1):
                i = tri[k]
                a = v.setdefault('%s %s %s' % (vg.fmt(p[i, 0]), vg.fmt(p[i, 2]), vg.fmt(p[i, 1])), len(v) + 1)
                b = vt.setdefault('%.5f %.5f' % (uv[i, 0], 1 - (uv[i, 1] - turns)), len(vt) + 1)
                c = vn.setdefault('%.4f %.4f %.4f' % (n[i, 0], n[i, 2], n[i, 1]), len(vn) + 1)
                corner.append('%d/%d/%d' % (a, b, c))
            body.append('f ' + ' '.join(corner))
    lines = ['# %s.obj, by scripts/aces/vessel_glb.py.' % vessel]
    lines += ['v ' + k for k in v] + ['vt ' + k for k in vt] + ['vn ' + k for k in vn] + body
    open(path, 'w').write('\n'.join(lines) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('vessel', choices=sorted(VESSELS))
    parser.add_argument('glb')
    parser.add_argument('out', nargs='?')
    parser.add_argument('--size', type=int, default=2048, help='the largest texture, in pixels')
    args = parser.parse_args()

    NAME, spec = args.vessel, VESSELS[args.vessel]
    out = args.out or os.path.join(DATA, 'target', 'aces', 'models', 'vehicles', NAME)
    js, binary = vg.read_glb(args.glb)
    matrices = node_matrices(js)

    # every primitive, in the game's axes: x ahead, y to the left, z up
    fx, fz = spec['front']
    turn = lambda a: np.column_stack([a[:, 0] * fx + a[:, 2] * fz, a[:, 0] * fz - a[:, 2] * fx, a[:, 1]])
    positions, normals, uvs, indices, owners = [], [], [], [], []
    first = 0
    for mi, mesh in enumerate(js['meshes']):
        m = matrices[mi]
        for prim in mesh['primitives']:
            pos = vg.accessor(js, binary, prim['attributes']['POSITION']).astype(float)
            nor = vg.accessor(js, binary, prim['attributes']['NORMAL']).astype(float)
            uv = vg.accessor(js, binary, prim['attributes']['TEXCOORD_0']).astype(float)
            idx = vg.accessor(js, binary, prim['indices']).astype(int).reshape(-1, 3)
            pos = pos @ m[:3, :3].T + m[:3, 3]
            nor = nor @ np.linalg.inv(m[:3, :3])
            nor /= np.linalg.norm(nor, axis=1)[:, None] + 1e-12
            if np.linalg.det(m[:3, :3]) < 0:
                idx = idx[:, ::-1]
            positions.append(turn(pos))
            normals.append(turn(nor))
            uvs.append(uv)
            indices.append(idx + first)
            owners.append(np.full(len(idx), prim['material']))
            first += len(pos)
    p, n, uv = np.vstack(positions), np.vstack(normals), np.vstack(uvs)
    idx, owner = np.vstack(indices), np.concatenate(owners)

    # the hull's length gives the scale, and its middle the origin, at the waterline
    materials = js['materials']
    is_hull = np.array([spec['hull'] in m['name'] for m in materials])[owner]
    x0, x1 = p[idx[is_hull]][:, :, 0].min(), p[idx[is_hull]][:, :, 0].max()
    scale = spec['length'] / (x1 - x0)
    p = (p - np.array([(x0 + x1) / 2, 0.0, spec['waterline']])) * scale

    keep = np.array([not any(d in materials[o]['name'] for d in spec['drop']) for o in owner])
    idx, owner = idx[keep], owner[keep]

    # one material to each of the model's, named for what it is; two of the glTF's may be one picture, which is one material
    used, names, source = set(), {}, {}
    for o in sorted(set(owner)):
        tex = materials[o]['pbrMetallicRoughness']['baseColorTexture']['index']
        if tex in source:
            names[o] = names[source[tex]]
        else:
            names[o] = 'hull' if spec['hull'] in materials[o]['name'] and not materials[o]['name'].endswith('wire_356') else slug(materials[o]['name'], used)
            used.add(names[o])
            source[tex] = o

    faces = {}
    for k, o in enumerate(owner):
        faces.setdefault(o, []).append(idx[k])
    faces = {o: np.array(f) for o, f in faces.items()}
    # the hull's wire is a part with the hull's picture and its own name: the faces are the hull's
    os.makedirs(out, exist_ok=True)
    write_obj(os.path.join(out, NAME + '.obj'), NAME, p, n, uv, faces, names)

    # materials
    written, skins = {}, []
    big = spec['big']
    for o, name in sorted(names.items()):
        if name in written:
            continue
        tex = materials[o]['pbrMetallicRoughness']['baseColorTexture']['index']
        im = vg.image(js, binary, tex)
        alpha = im.mode in ('RGBA', 'LA', 'P')
        im = im.convert('RGBA' if alpha else 'RGB')
        if max(im.size) > args.size:
            f = args.size / max(im.size)
            im = im.resize((max(1, round(im.size[0] * f)), max(1, round(im.size[1] * f))), Image.LANCZOS)
        diffuse = np.asarray(im.convert('RGB')).astype(float) / 255
        vg.write_jpeg(Image.fromarray((diffuse * 255 + .5).astype(np.uint8)), os.path.join(out, name + '.jpg'))
        if max(im.size) >= big:
            vg.write_jpeg(Image.fromarray(bump_normal(diffuse, spec['bump'])), os.path.join(out, name + '_norm.jpg'))
            vg.write_jpeg(Image.fromarray(sheen(diffuse)), os.path.join(out, name + '_spec.jpg'))
            normal, specular = name + '_norm', name + '_spec'
        else:
            normal, specular = flat(out, im.size)
        vg.write_material(out, NAME, name, None, normal, specular)
        written[name] = (normal, specular)
        if name == 'hull':
            # a ship burnt out is black, with the ship's own relief
            soot = vg.wreck(diffuse, 7)
            vg.write_jpeg(Image.fromarray((soot * 255 + .5).astype(np.uint8)), os.path.join(out, 'hull_wreck.jpg'))
            vg.write_material(out, NAME, 'hull_wreck', None, normal, specular)

    vg.write_jpeg(Image.new('RGB', (8, 8), vg.CHAR), os.path.join(out, 'char.jpg'))
    vg.write_material(out, NAME, 'char', None, *flat(out, (8, 8)))

    # the skins
    team = 'team1' if 'entente' in spec['teams'].split() else 'team2'
    own = '# The Admiralty\'s grey, as the model has it: the same material.\nvehicles/%s/hull,vehicles/%s/hull\n' % (NAME, NAME)
    open(os.path.join(out, team + '.skin'), 'w').write(own)
    lines = ['# Burnt out: the hull black with its own relief, and what is on it charred.']
    for name in sorted(written):
        lines.append('vehicles/%s/%s,vehicles/%s/%s' % (NAME, name, NAME, 'hull_wreck' if name == 'hull' else 'char'))
    open(os.path.join(out, 'wreck.skin'), 'w').write('\n'.join(lines) + '\n')

    # the type
    allp = p[idx.reshape(-1)]
    lo, hi = allp.min(0), allp.max(0)
    info = {
        'title': spec['title'], 'kind': 'water', 'served': spec['served'], 'teams': spec['teams'],
        'health': spec['health'], 'points': spec['points'],
        'mins': [round(float(lo[0]), 2), round(float(lo[1]), 2), round(float(lo[2]), 2)],
        'maxs': [round(float(hi[0]), 2), round(float(hi[1]), 2), round(float(hi[2]), 2)],
        'wheelbase': 0.0, 'track': 0.0, 'length': spec['length'], 'speed': spec['speed'],
        'radius': spec['radius'], 'gap': spec['gap'], 'accel': spec['accel'], 'brake': spec['brake'],
    }
    json.dump(info, open(os.path.join(out, 'vehicle.json'), 'w'), indent=2)
    open(os.path.join(out, 'vehicle.json'), 'a').write('\n')
    print('%s: %d triangles, %d materials, %.1f m by %.1f m by %.1f m (to %.1f m below the waterline)' % (
        NAME, len(idx), len(written), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], -lo[2]))


if __name__ == '__main__':
    main()
