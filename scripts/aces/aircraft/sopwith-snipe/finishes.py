#!/usr/bin/env python3
"""
Gives the Sopwith Snipe's parts that are not fabric materials of their own, in its shipped OBJs. The conversion
left its struts, wires, tyres, wheel covers and skid on one skin with the cockpit, its rotary and guns on textures
of one flat colour each, and its airscrew grey.

    finishes.py

- struts, undercarriage legs and the centre section's bars: `strut`, grey paint, as the source has them
- wires, horns, the control column and other small ironwork: the shared blued steel
- tyres: the shared rubber, black all the way round; wheel covers: `disc`, doped fabric in the flight's yellow
- the tail skid: `skid`
- the Bentley's cylinders, pushrods and plates: the shared blued steel; its crankcase and the airframe's small
  castings: the shared cast aluminium; its induction pipes: the shared copper
- the Vickers guns and the Aldis sight: the shared blued steel
- the airscrew: laminated wood, painted from each texel's place on the blade

The laying and the propeller's painting are the AEG G.IV's (aircraft/aeg-g4/metals.py), imported. Run it after
acsurfaces.py and acdetail.py, before acocclusion.py: run again it moves nothing. Run with Python's -I; needs
numpy, scipy and Pillow.
"""
import glob, importlib.util, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
from acmaps import noise, write_material

NAME = 'sopwith-snipe'
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', NAME)
CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', NAME)
M = 'aircraft/%s/' % NAME

spec = importlib.util.spec_from_file_location('aeg_metals', os.path.join(HERE, '..', 'aeg-g4', 'metals.py'))
A = importlib.util.module_from_spec(spec)
spec.loader.exec_module(A)
A.FOLDER, A.M = FOLDER, M
X, UP, ACROSS = A.X, A.UP, A.ACROSS
BLUED, CAST, RUBBER, COPPER = A.BLUED, A.CAST, A.RUBBER, 'materials/copper'

# Each material's roughness, hardness and specularity. surfaces/sopwith-snipe.py holds the same.
FINISH = {'strut': (1.0, 1.25, 1.5), 'disc': (1.0, 1.0, 1.25), 'skid': (1.0, 1.0, 2.5),
          'propeller': (0.75, 1.25, 3.0)}
A.FINISH = dict(A.FINISH, **FINISH)
# the conversion's flat materials that nothing wears after this
FLAT = ('iron', 'brass', 'gun')

GREY = (92.0, 94.0, 97.0)           # the struts' grey paint: far darker than it looks, the sun is strong
YELLOW = (196.0, 134.0, 34.0)       # the wheel covers' dope, the maker's flight colour


def strut():
    """Grey paint on spruce, a tile: an even coat, broad clouding, a satin sheen, no relief."""
    broad, soft = noise((256, 256), 30, 1918), noise((256, 256), 3, 1919)
    colour = np.array(GREY) * (1 + 0.05 * broad + 0.015 * soft)[..., None]
    write_material(FOLDER, M, 'strut', colour, np.zeros((256, 256)), np.dstack((44 * (1 + 0.06 * broad),) * 3),
                   150 + 5 * broad, FINISH['strut'])


def disc():
    """A wheel cover's doped fabric, a tile: plain yellow, clouded, a soft weave, hardly a shine."""
    broad, soft = noise((256, 256), 30, 1965), noise((256, 256), 2.5, 1966)
    colour = np.array(YELLOW) * (1 + 0.05 * broad + 0.02 * soft)[..., None]
    write_material(FOLDER, M, 'disc', colour, 0.12 * soft, np.dstack((34 * (1 + 0.06 * broad),) * 3),
                   120 + 5 * broad, FINISH['disc'])


def colours(path, material):
    """The clean skin's colour under each of a file's faces of a material, in the file's order."""
    faces = A.faces_of(path, material)
    if not faces:
        return np.zeros((0, 3))
    skin = np.array(Image.open(os.path.join(CLEAN, material + '.jpg')).convert('RGB')).astype(float)
    h, w = skin.shape[:2]
    uv = np.array([t.mean(0) for _, t in faces])
    return skin[np.clip(((1 - uv[:, 1]) * h).astype(int), 0, h - 1), np.clip((uv[:, 0] * w).astype(int), 0, w - 1)]


def lay_fittings(tints, file):
    """The fittings' faces, each part by the colour that the maker gave it: the cockpit's wood and leather stay."""
    def lay(places):
        places = list(places)
        out = [None] * len(places)
        for part in A.pieces(places):
            some = [places[i] for i in part]
            tint = np.median(tints[part], axis=0)
            size = np.ptp(np.concatenate(some), axis=0)
            if np.ptp(tint) > 20:
                continue                                    # wood, leather, cord: the cockpit's and the axle's
            if file == 'wheels.obj' and len(part) > 1000:   # a tyre: rubber, black all the way round
                for i, laid in zip(part, A.lay_tile(some, RUBBER)):
                    out[i] = laid
            elif tint.mean() > 110:                         # the maker's grey: struts, legs, bars
                for i, laid in zip(part, A.lay_tile(some, 'strut')):
                    out[i] = laid
            elif file == 'tail.obj' and tint.mean() < 34 and size[X] > 0.4:
                for i in part:                              # the tail skid, a plank on edge
                    out[i] = ('skid', A.box(places[i], (0.4, 0.4)))
            else:                                           # wires and small ironwork
                for i, laid in zip(part, A.lay_tile(some, BLUED)):
                    out[i] = laid
        return out
    return lay


def lay_covers(places):
    """The wheels' covers, which the conversion put on the fuselage's skin with the markings: flat across each."""
    return [('disc', [(q[X] / 0.5, q[UP] / 0.5) for q in p]) for p in places]


def lay_alloy(places):
    """The alloy's faces on cast aluminium, but the cockpit's board, a wide thin panel, which stays."""
    places = list(places)
    out = [None] * len(places)
    for part in A.pieces(places):
        some = [places[i] for i in part]
        size = np.ptp(np.concatenate(some), axis=0)
        if size[X] < 0.05 and min(size[UP], size[ACROSS]) > 0.5:
            continue
        for i, laid in zip(part, A.lay_tile(some, CAST)):
            out[i] = laid
    return out


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    for paint in (strut, disc, A.skid):
        paint()
    A.propeller([p for p in paths if os.path.basename(p).startswith('propeller')])
    total = dict.fromkeys(('fittings', 'iron', 'alloy', 'brass', 'gun'), 0)
    for path in paths:
        file = os.path.basename(path)
        total['fittings'] += A.move(path, 'fittings', lay_fittings(colours(path, 'fittings'), file))
        if file == 'wheels.obj':
            total['fittings'] += A.move(path, 'fuselage', lay_covers)
        total['iron'] += A.move(path, 'iron', lambda places: A.lay_tile(list(places), BLUED))
        total['alloy'] += A.move(path, 'alloy', lay_alloy)
        total['brass'] += A.move(path, 'brass', lambda places: A.lay_tile(list(places), COPPER))
        total['gun'] += A.move(path, 'gun', lambda places: A.lay_tile(list(places), BLUED))
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the finishes are laid')


if __name__ == '__main__':
    main()
