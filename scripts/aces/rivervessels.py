#!/usr/bin/env python3
"""Makes the river vessels `tug` and `barge` of models/vehicles from the two glTFs that they come from.

    rivervessels.py tug|barge [--glb FILE] [--keep-build]

`tug` is the steam tug Aglae, by Gabrielcambreling; `barge` is the Freycinet peniche of JohanC: both CC BY 4.0, on Sketchfab
(vessels/SOURCES.md of each folder). Blender (vessels/tug_bl.py and barge_bl.py) cuts each, decimates what is too fine, gives
each part one of the game's materials and a box-projected set of texture coordinates at real scale, and writes an OBJ. This
script makes the pictures of each material (vessels/rivertex.py: noise and the lines of plating and planking, weathered as
a work boat of the war was), the materials, the three skins, and vehicle.json. The distant versions are made by
lodmodels.py afterwards, which also writes model.cfg.

Each material has a diffuse, a normal map and a specularmap (rgb reflectance, alpha gloss) as large as the diffuse; `_wreck`
is the same burnt black. The skins differ by a painted mark on the awning or the tarpaulin, a roundel or a cross, and a burnt-out
vessel is black. Needs numpy, scipy and Pillow, and Blender 5.
"""
import argparse, hashlib, json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'vessels'))
import numpy as np
import rivertex as R

DATA = os.path.normpath(os.path.join(HERE, '..', '..'))
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
SOURCES = os.path.expanduser('~/Coding/aces-sources/vessels')

VESSELS = {
    'tug': {
        'glb': os.path.join(SOURCES, 'aglae', 'aglae.glb'), 'script': 'tug_bl.py',
        'title': 'river tug', 'served': [1914, 1918], 'teams': 'civilian entente central',
        'health': 140, 'points': 2, 'speed': 3.0, 'sound': 'vehicles/ship',
        'box': {'y': 1.5, 'zmax': 3.0},
    },
    'barge': {
        'glb': os.path.join(SOURCES, 'peniche', 'peniche.glb'), 'script': 'barge_bl.py',
        'title': 'péniche barge', 'served': [1914, 1918], 'teams': 'civilian entente central',
        'health': 220, 'points': 2, 'speed': 1.2, 'sound': 'vehicles/ship',
        'box': {'y': 2.55, 'zmax': 2.0},
    },
}

# each material: (function, its seed and keywords, tile in metres, bare metal, specularity)
def materials(vessel):
    if vessel == 'tug':
        return {
            'hull_tar': (R.tar, dict(seed=11, t=2.0), 2.0, False, 2.5),
            'hull_bottom': (R.antifouling, dict(seed=12, t=2.0), 2.0, False, 2.5),
            'hull_trim': (R.planks, dict(seed=13, across=6, colour=(0.30, 0.26, 0.21), paint=(0.11, 0.11, 0.105), wear=0.3), 1.0, False, 2.5),
            'deck': (R.planks, dict(seed=14, across=8), 1.0, False, 2.5),
            'canvas': (R.weave, dict(seed=15, colour=(0.36, 0.34, 0.27)), 1.0, False, 2.0),
            'iron': (R.rusty_iron, dict(seed=16), 1.0, False, 2.5),
            'engine': (R.engine, dict(seed=17), 1.0, False, 2.75),
            'funnel': (R.funnel, dict(seed=18, t=8.0), 8.0, False, 2.5),
            'wood': (R.wood, dict(seed=19), 1.0, False, 2.5),
            'brass': (R.brass, dict(seed=20), 1.0, True, 2.5),
        }
    return {
        'hull_tar': (R.tar, dict(seed=21, t=2.0, courses=5), 2.0, False, 2.5),
        'hull_inner': (R.inner, dict(seed=22, t=2.0), 2.0, False, 2.5),
        'deck': (R.planks, dict(seed=23, across=8, colour=(0.31, 0.26, 0.20)), 1.0, False, 2.5),
        'hatch': (R.planks, dict(seed=24, across=8, colour=(0.30, 0.25, 0.19), paint=(0.24, 0.25, 0.23), wear=0.15), 1.0, False, 2.5),
        'cabin': (R.boards_vertical, dict(seed=25), 1.0, False, 2.5),
        'window': (R.window, dict(seed=26), 0.5, False, 3.0),
        'iron': (R.rusty_iron, dict(seed=27), 1.0, False, 2.5),
        'wood': (R.wood, dict(seed=28), 1.0, False, 2.5),
    }


MARK = {'tug': ('canvas', dict(seed=15, colour=(0.36, 0.34, 0.27))),
        'barge': ('tarpaulin', dict(seed=29, colour=(0.17, 0.19, 0.16)))}


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('vessel', choices=sorted(VESSELS))
    parser.add_argument('--glb')
    parser.add_argument('--keep-build', action='store_true', help="don't run Blender again: use build/rivervessels/<vessel>")
    args = parser.parse_args()
    name, spec = args.vessel, VESSELS[args.vessel]
    glb = args.glb or spec['glb']
    build = os.path.join(DATA, 'build', 'rivervessels', name)
    out = os.path.join(DATA, 'target', 'aces', 'models', 'vehicles', name)
    if not args.keep_build:
        os.makedirs(build, exist_ok=True)
        subprocess.run([BLENDER, '-b', '-P', os.path.join(HERE, 'vessels', spec['script']), '--', glb, build], check=True,
                       stdout=subprocess.DEVNULL)
    info = json.load(open(os.path.join(build, name + '.json')))

    # what the folder held goes; everything in it is made here (and model.cfg and the -lod versions by lodmodels.py)
    keep = {}
    for f in ('SOURCES.md',):
        p = os.path.join(out, f)
        if os.path.exists(p):
            keep[f] = open(p).read()
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    shutil.copy(os.path.join(build, name + '.obj'), os.path.join(out, name + '.obj'))
    for f, text in keep.items():
        open(os.path.join(out, f), 'w').write(text)

    used = set(info['by_material'])
    made = {}
    for mat, (func, kw, tile, metal, specularity) in materials(name).items():
        m = func(**kw)
        R.write(out, name, mat, m, tile, metal, specularity)
        made[mat] = m
        if mat in used:
            burnt = R.chars(m, kw['seed'] + 100)
            R.write_jpeg(R.Image.fromarray((burnt * 255 + .5).astype(np.uint8)), os.path.join(out, mat + '_wreck.jpg'))
            R.write_mat(out, name, mat + '_wreck', mat + '_wreck', mat + '_norm', mat + '_spec', False, specularity)

    # the mark: the cloth of the awning or the hold's tarpaulin, and a team's marking on it
    cloth, kw = MARK[name]
    base = R.weave(**kw)
    for kind in ('civilian', 'team1', 'team2'):
        mk = R.mark(base, kind, kw['seed'] + 40)
        mname = 'mark' if kind == 'civilian' else 'mark_' + kind
        R.write(out, name, mname, mk, 2.0, False, 2.0)
    burnt = R.chars(R.mark(base, 'civilian', kw['seed'] + 40), kw['seed'] + 41)
    R.write_jpeg(R.Image.fromarray((burnt * 255 + .5).astype(np.uint8)), os.path.join(out, 'mark_wreck.jpg'))
    R.write_mat(out, name, 'mark_wreck', 'mark_wreck', 'mark_norm', 'mark_spec', False, 2.0)

    # the skins
    def skin(path, header, mapping):
        lines = ['# ' + header] + ['vehicles/%s/%s,vehicles/%s/%s' % (name, a, name, b) for a, b in mapping]
        open(os.path.join(out, path), 'w').write('\n'.join(lines) + '\n')

    mark_on = 'the canvas of its awning' if name == 'tug' else "the tarpaulin over its hold"
    skin('team1.skin', "The Entente's: the roundel painted on %s." % mark_on, [('mark', 'mark_team1')])
    skin('team2.skin', "The Central Powers': the cross painted on %s." % mark_on, [('mark', 'mark_team2')])
    skin('wreck.skin', 'Burnt out: black, with its own relief.', [(m, m + '_wreck') for m in sorted(used | {'mark'})])

    # the type: the box is the hull's length and beam, from the keel to the awning's or the cabin's top
    b = spec['box']
    hl = max(abs(info['hull_mins'][0]), abs(info['hull_maxs'][0]))
    length = round(2 * hl, 1)
    j = {
        'title': spec['title'], 'kind': 'water', 'served': spec['served'], 'teams': spec['teams'],
        'health': spec['health'], 'points': spec['points'],
        'mins': [-round(hl, 1), -b['y'], round(info['mins'][2] - 0.05, 1)],
        'maxs': [round(hl, 1), b['y'], b['zmax']],
        'wheelbase': 0.0, 'track': 0.0, 'length': length, 'speed': spec['speed'], 'sound': spec['sound'],
    }
    with open(os.path.join(out, 'vehicle.json'), 'w') as f:
        json.dump(j, f, indent=2, ensure_ascii=False)
        f.write('\n')
    print('%s: %d triangles, %.1f m long, box %s to %s' % (name, info['triangles'], length, j['mins'], j['maxs']))
    print('glb sha256', sha(glb))


if __name__ == '__main__':
    main()
