#!/usr/bin/env python3
"""Stand-in models for aces's ground vehicles, trains and vessels: plainly boxes.

    vehicle_standins.py [OUT]       OUT defaults to target/aces/models/vehicles

Each type is a directory, `<type>/<type>.obj`, with its `vehicle.json`, and the three skins that tell a
pilot what he is looking at, `team1.skin` (the Entente's), `team2.skin` (the Central Powers') and
`wreck.skin`; the civilian's is the model as it stands. A skin replaces a material by another, as the
kite balloon's do. The roof is its own material: it is the flat panel that a marking is painted on, a
roundel for the Entente, a cross for the Central Powers, and for a civilian's a plain roof, so that a
pilot knows from 300 m which it is.

These are not the real models. The real ones replace them by taking their names, and bring their own
materials (see plans/vehicle-models.md): nothing here is a promise about their look. Nothing reads the
three shared materials in `standin/` but these types.

The game's axes are x forward, y left and z up, in metres; the OBJ loader reads `v a b c` as the game's
(a, c, b), so a point of the game is written `v X Z Y`, and a face is written with its corners in the
order that is counter-clockwise about its normal in the file's own axes, which is the game's reversed.
"""
import json
import math
import os
import re
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, '..', '..'))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, 'target', 'aces', 'models', 'vehicles')

SKINS = ('team1', 'team2', 'wreck')
SHARED = 'vehicles/standin'

KHAKI = (150, 136, 96)
GREY = (96, 102, 98)
CHAR = (34, 30, 28)

# name: kind, title, served, teams, health, points, speed, bodies, wheelbase, track, wheels (radius, width), boxes
# a box is (material, mins, maxs) in the game's axes about the type's origin
TYPES = {
    'lorry': dict(
        kind='road', title='3-ton lorry', served=(1914, 1918), teams='civilian entente central',
        health=120, points=1, speed=6.0, wheelbase=3.6, track=1.85, length=6.4, civilian=(34, 74, 48),
        wheel=(0.45, 0.28),
        boxes=[('body', (-3.2, -1.1, 0.8), (0.9, 1.1, 2.2)), ('roof', (-3.1, -1.0, 2.2), (0.8, 1.0, 2.6)),
               ('details', (1.0, -1.0, 0.8), (3.0, 1.0, 2.6))]),
    'staff-car': dict(
        kind='road', title='staff car', served=(1914, 1918), teams='civilian entente central',
        health=80, points=2, speed=9.0, wheelbase=2.7, track=1.45, length=4.6, civilian=(30, 30, 33),
        wheel=(0.35, 0.18),
        boxes=[('body', (-2.0, -0.85, 0.45), (2.3, 0.85, 1.2)), ('roof', (-1.3, -0.75, 1.2), (0.9, 0.75, 1.7))]),
    'wagon': dict(
        kind='road', title='horse wagon', served=(1914, 1918), teams='civilian entente central',
        health=60, points=1, speed=2.0, wheelbase=2.2, track=1.5, length=4.6, civilian=(112, 78, 46),
        wheel=(0.6, 0.08),
        boxes=[('body', (-2.2, -0.9, 0.7), (1.2, 0.9, 1.5)), ('roof', (-2.0, -0.85, 1.5), (1.0, 0.85, 2.5)),
               ('details', (1.2, -0.08, 0.5), (3.4, 0.08, 0.8))]),
    'railcar': dict(
        kind='rail', title='box wagon', served=(1914, 1918), teams='civilian entente central',
        health=150, points=1, speed=8.0, wheelbase=4.5, track=1.435, length=8.4, civilian=(112, 46, 36),
        wheel=(0.45, 0.14),
        boxes=[('body', (-4.0, -1.35, 0.9), (4.0, 1.35, 3.2)), ('roof', (-3.9, -1.3, 3.2), (3.9, 1.3, 3.45)),
               ('details', (-4.2, -1.2, 0.8), (4.2, 1.2, 1.0))]),
    'locomotive': dict(
        kind='rail', title='steam locomotive', served=(1914, 1918), teams='civilian entente central',
        health=400, points=5, speed=12.0, wheelbase=5.6, track=1.435, length=9.7, civilian=(28, 26, 26),
        wheel=(0.7, 0.14),
        boxes=[('body', (-2.0, -1.1, 1.4), (4.8, 1.1, 3.0)), ('body', (-4.8, -1.35, 0.9), (-2.0, 1.35, 3.9)),
               ('roof', (-4.9, -1.4, 3.9), (-1.9, 1.4, 4.2)), ('details', (3.6, -0.4, 3.0), (4.4, 0.4, 4.3)),
               ('details', (-4.8, -1.2, 0.8), (4.8, 1.2, 1.0))]),
    'barge': dict(
        kind='water', title='péniche barge', served=(1914, 1918), teams='civilian entente central',
        health=220, points=2, speed=1.2, wheelbase=0.0, track=0.0, length=38.5, civilian=(30, 30, 32),
        wheel=None,
        boxes=[('body', (-19.2, -2.5, -1.6), (19.2, 2.5, 0.9)), ('roof', (-11.0, -2.1, 0.9), (16.0, 2.1, 1.5)),
               ('details', (-17.5, -1.8, 0.9), (-12.5, 1.8, 3.0))]),
    'tug': dict(
        kind='water', title='river tug', served=(1914, 1918), teams='civilian entente central',
        health=140, points=2, speed=3.0, wheelbase=0.0, track=0.0, length=16.4, civilian=(34, 40, 44),
        wheel=None,
        boxes=[('body', (-8.2, -2.3, -1.4), (8.2, 2.3, 0.8)), ('body', (-3.0, -1.7, 0.8), (2.6, 1.7, 2.3)),
               ('roof', (-3.1, -1.8, 2.3), (2.7, 1.8, 2.6)), ('details', (-1.2, -0.5, 2.6), (-0.2, 0.5, 4.2))]),
}


def box_faces(mins, maxs):
    """Six quads, each four corners counter-clockwise about its outward normal, in the game's axes."""
    x0, y0, z0 = mins
    x1, y1, z1 = maxs
    return [
        ((1, 0, 0), [(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)]),
        ((-1, 0, 0), [(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)]),
        ((0, 1, 0), [(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)]),
        ((0, -1, 0), [(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)]),
        ((0, 0, 1), [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]),
        ((0, 0, -1), [(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)]),
    ]


def wheel_boxes(t):
    """Four boxes for four wheels at the ends of two axles, as flat on the ground as boxes can be."""
    if not t['wheel']:
        return []
    r, w = t['wheel']
    out = []
    for x in (t['wheelbase'] / 2, -t['wheelbase'] / 2):
        for side in (1, -1):
            y = side * t['track'] / 2
            out.append(('details', (x - r, y - w, 0.0), (x + r, y + w, 2 * r)))
    return out


def write_obj(path, name, boxes):
    v, vt, vn, body = {}, {}, {}, []
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for material in ('body', 'roof', 'details'):
        mats = [b for b in boxes if b[0] == material]
        if not mats:
            continue
        shared = material != 'body'
        body.append('usemtl %s/%s' % (SHARED if shared else 'vehicles/' + name, material))
        for _, mins, maxs in mats:
            for n, quad in box_faces(mins, maxs):
                nf = '%.1f %.1f %.1f' % (n[0], n[2], n[1])
                d = vn.setdefault(nf, len(vn) + 1)
                corners = []
                for p, uv in zip(quad, uvs):
                    a = v.setdefault('%.4f %.4f %.4f' % (p[0], p[2], p[1]), len(v) + 1)
                    b = vt.setdefault('%.1f %.1f' % uv, len(vt) + 1)
                    corners.append('%d/%d/%d' % (a, b, d))
                # the corners as the file's own axes want them: the game's, reversed
                for tri in ((0, 3, 2), (0, 2, 1)):
                    body.append('f ' + ' '.join(corners[i] for i in tri))
    lines = ["# %s: a stand-in, boxes, by scripts/aces/vehicle_standins.py." % os.path.basename(path)]
    lines += ['v ' + k for k in v] + ['vt ' + k for k in vt] + ['vn ' + k for k in vn] + body
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')


def paint(base, mark=None, seed=0, soot=False, size=128):
    """A plain colour with a little grain, and a marking over all of it for a roof."""
    rng = np.random.default_rng(seed)
    img = np.empty((size, size, 3), float)
    img[:] = base
    img += (rng.random((size, size, 1)) - 0.5) * 18
    if soot:
        img *= 0.8 + 0.2 * rng.random((size, size, 1))
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    c = size // 2
    if mark == 'roundel':        # the British: blue, white, red
        for radius, colour in ((58, (24, 40, 110)), (40, (235, 235, 235)), (22, (170, 30, 30))):
            d.ellipse((c - radius, c - radius, c + radius, c + radius), fill=colour)
    elif mark == 'cross':        # the German: a black cross with a white edge
        for half, thick, colour in ((60, 22, (235, 235, 235)), (56, 17, (16, 16, 16))):
            d.rectangle((c - half, c - thick, c + half, c + thick), fill=colour)
            d.rectangle((c - thick, c - half, c + thick, c + half), fill=colour)
    elif mark == 'stripe':       # a civilian's: a plain stripe, not a team's
        d.rectangle((0, c - 6, size, c + 6), fill=(190, 170, 110))
    return im


def write_material(directory, name, path):
    with open(os.path.join(directory, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s/%s\n\troughness 1\n\tspecularity 0.1\n}\n' % (path, name))
    with Image.open(os.path.join(directory, name + '.png')) as diffuse:
        size = diffuse.size
    Image.new('L', size, 0).save(os.path.join(directory, name + '_spec.jpg'), quality=95)  # no highlight: a black specularmap


def write_shared(root):
    directory = os.path.join(root, 'standin')
    os.makedirs(directory, exist_ok=True)
    pairs = {
        'roof': ((150, 140, 115), None, 'stripe'),
        'roof_team1': (KHAKI, 'roundel', None),
        'roof_team2': (GREY, 'cross', None),
        'roof_wreck': (CHAR, None, None),
        'details': ((52, 52, 54), None, None),
        'details_wreck': ((22, 20, 19), None, None),
    }
    for i, (name, (colour, mark, civilian)) in enumerate(pairs.items()):
        paint(colour, mark or civilian, seed=i, soot=name.endswith('wreck')).save(os.path.join(directory, name + '.png'))
        write_material(directory, name, SHARED)


def write_type(root, name, t):
    directory = os.path.join(root, name)
    os.makedirs(directory, exist_ok=True)

    boxes = t['boxes'] + wheel_boxes(t)
    write_obj(os.path.join(directory, name + '.obj'), name, boxes)

    colours = {'body': t['civilian'], 'body_team1': KHAKI, 'body_team2': GREY, 'body_wreck': CHAR}
    for i, (material, colour) in enumerate(colours.items()):
        paint(colour, seed=zlib.crc32(name.encode()) % 1000 + i, soot=material.endswith('wreck')).save(os.path.join(directory, material + '.png'))
        write_material(directory, material, 'vehicles/' + name)

    notes = {
        'team1': "The Entente's: khaki, and the roundel on its roof.",
        'team2': "The Central Powers': field grey, and the cross on its roof.",
        'wreck': 'Burnt out.',
    }
    for skin in SKINS:
        lines = ['# ' + notes[skin],
                 'vehicles/%s/body,vehicles/%s/body_%s' % (name, name, skin),
                 '%s/roof,%s/roof_%s' % (SHARED, SHARED, skin)]
        if skin == 'wreck':
            lines.append('%s/details,%s/details_wreck' % (SHARED, SHARED))
        with open(os.path.join(directory, skin + '.skin'), 'w') as f:
            f.write('\n'.join(lines) + '\n')

    lo = np.min([b[1] for b in boxes], 0)
    hi = np.max([b[2] for b in boxes], 0)
    data = {
        'title': t['title'],
        'kind': t['kind'],
        'served': list(t['served']),
        'teams': t['teams'],
        'health': t['health'],
        'points': t['points'],
        'mins': [round(float(x), 2) for x in lo],
        'maxs': [round(float(x), 2) for x in hi],
        'wheelbase': t['wheelbase'],
        'track': t['track'],
        'length': t['length'],
        'speed': t['speed'],
    }
    # one key a line, and a short list on its line
    text = json.dumps(data, indent=2, ensure_ascii=False)
    text = re.sub(r'\[\s+([^\[\]]*?)\s+\]', lambda m: '[' + ' '.join(m.group(1).split()) + ']', text)
    with open(os.path.join(directory, 'vehicle.json'), 'w') as f:
        f.write(text + '\n')
    print('%s: %s, %.1f m by %.1f m by %.1f m' % (name, t['kind'], hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]))


def main():
    os.makedirs(OUT, exist_ok=True)
    write_shared(OUT)
    for name, t in TYPES.items():
        write_type(OUT, name, t)


if __name__ == '__main__':
    main()
