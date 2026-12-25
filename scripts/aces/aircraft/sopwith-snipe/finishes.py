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
- the Vickers guns and the Aldis sight: `vickers`, a dark grey steel of their own
- the airscrew: laid out afresh; a laminated boss, painted from each texel's place, and grey-painted blades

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
          'propeller': (0.75, 1.25, 3.0), 'vickers': (0.7, 1.5, 2.0)}
A.FINISH = dict(A.FINISH, **FINISH)
# the conversion's flat materials that nothing wears after this
FLAT = ('iron', 'brass', 'gun')

# The struts' and legs' light grey paint, as the Smithsonian's E8082 and the airworthy F2367 have them
# (photos/sopwith-snipe/nasm-10192.jpg, f2367-wb-1.jpg): darker here than it looks, the sun is strong.
GREY = (116.0, 120.0, 124.0)
# The airscrew's blades, painted grey out from a varnished boss, on the same two machines.
BLADE = (90.0, 95.0, 100.0)
BOSS = 0.19                         # metres from the shaft to where the paint begins
YELLOW = (200.0, 158.0, 30.0)       # the wheel covers' dope, the maker's flight colour


def strut():
    """Grey paint on spruce, a tile: an even coat, broad clouding, a satin sheen, no relief."""
    broad, soft = noise((256, 256), 30, 1918), noise((256, 256), 3, 1919)
    colour = np.array(GREY) * (1 + 0.05 * broad + 0.015 * soft)[..., None]
    write_material(FOLDER, M, 'strut', colour, np.zeros((256, 256)), np.dstack((44 * (1 + 0.06 * broad),) * 3),
                   150 + 5 * broad, FINISH['strut'])


def vickers():
    """The guns' steel, a tile: dark grey phosphate, lighter than the shared blued steel, in which two Vickers side
    by side read as one black block; broad clouding, a faint brushing along u, a soft sheen that shows their shape."""
    broad, streak = noise((256, 256), 18, 1981), noise((256, 256), (2.0, 16), 1982)
    colour = np.array((47.0, 48.0, 50.0)) * (1 + 0.05 * broad + 0.02 * streak)[..., None]
    write_material(FOLDER, M, 'vickers', colour, 0.03 * streak, np.dstack((70 * (1 + 0.05 * broad),) * 3),
                   165 + 4 * broad, FINISH['vickers'])


def disc():
    """A wheel cover's doped fabric, a tile: plain yellow, clouded, a soft weave, hardly a shine."""
    broad, soft = noise((256, 256), 30, 1965), noise((256, 256), 2.5, 1966)
    colour = np.array(YELLOW) * (1 + 0.05 * broad + 0.02 * soft)[..., None]
    write_material(FOLDER, M, 'disc', colour, 0.12 * soft, np.dstack((34 * (1 + 0.06 * broad),) * 3),
                   120 + 5 * broad, FINISH['disc'])


def calm(name, sigma=2.0, keep=0.35):
    """Smooths a material's relief and gloss: the airscrew's grain, sampled finer than its texels, glittered on a
    blade seen along the light."""
    from scipy import ndimage
    path = os.path.join(FOLDER, name + '_norm.jpg')
    n = np.array(Image.open(path).convert('RGB')).astype(float)
    n = ndimage.gaussian_filter(n, (sigma, sigma, 0))
    n[..., :2] = 127.5 + keep * (n[..., :2] - 127.5)
    Image.fromarray(np.clip(n, 0, 255).round().astype(np.uint8)).save(path, quality=92)
    path = os.path.join(FOLDER, name + '_spec.png')
    g = np.array(Image.open(path)).astype(float)
    g = ndimage.gaussian_filter(g, (sigma, sigma, 0))
    Image.fromarray(np.clip(g, 0, 255).round().astype(np.uint8)).save(path)


def lay_airscrew(places):
    """The airscrew's faces laid out afresh: the conversion gave one blade's back hundreds of charts a few texels
    across, which drew as blocks. Its front on the left half of the picture and its back on the right, each seen
    along the shaft; the boss's rim, which lies along the shaft, unrolled in a strip below."""
    places = list(places)
    points = np.concatenate(places)
    flat = points[:, (UP, ACROSS)]
    blade = np.linalg.svd(flat - flat.mean(0), full_matrices=False)[2][0]
    reach = np.abs(flat @ blade).max() * 1.02
    width = np.abs(flat @ np.array((-blade[1], blade[0]))).max() * 1.02
    x0, x1 = points[:, X].min(), points[:, X].max()
    out = []
    for p in places:
        n = A.facing(p)
        along = p[:, UP] * blade[0] + p[:, ACROSS] * blade[1]
        chord = p[:, ACROSS] * blade[0] - p[:, UP] * blade[1]
        if abs(n[X]) < 0.3 and np.hypot(p[:, UP], p[:, ACROSS]).max() < 0.16:
            turn = A.about(p, np.eye(3)[UP], np.eye(3)[ACROSS]) % 1.0
            if np.ptp(turn) > 0.5:
                turn[turn < 0.5] += 1
            out.append(('propeller', list(zip(0.02 + 0.9 * turn / 2, 0.01 + 0.07 * (p[:, X] - x0) / (x1 - x0)))))
        else:
            u = 0.01 + 0.48 * (along / reach * 0.5 + 0.5) + (0.5 if n[X] < 0 else 0.0)
            out.append(('propeller', list(zip(u, 0.11 + 0.88 * (chord / width * 0.5 + 0.5)))))
    return out


def paint_blades(paths):
    """Paints the blades grey beyond the boss, in the picture that the AEG's propeller() drew: lay_airscrew() put
    each texel's place along the blade in its u."""
    from scipy import ndimage
    points = np.concatenate([p for path in paths for p, _ in A.faces_of(path, 'propeller')])
    flat = points[:, (UP, ACROSS)]
    blade = np.linalg.svd(flat - flat.mean(0), full_matrices=False)[2][0]
    reach = np.abs(flat @ blade).max() * 1.02
    file = lambda end: os.path.join(FOLDER, 'propeller' + end)
    colour = np.array(Image.open(file('.jpg')).convert('RGB')).astype(float)
    h, w = colour.shape[:2]
    u, v = A.grid(w, h)
    along = np.abs(((u % 0.5) - 0.01) / 0.48 * 2 - 1) * reach
    paint = np.clip((along - BOSS) / 0.004, 0, 1) * (v > 0.095)
    broad = noise((h, w), 40, 1971)
    colour = colour * (1 - paint[..., None]) + np.array(BLADE) * (1 + 0.04 * broad)[..., None] * paint[..., None]
    Image.fromarray(np.clip(colour, 0, 255).round().astype(np.uint8)).save(file('.jpg'), quality=92)
    n = np.array(Image.open(file('_norm.jpg')).convert('RGB')).astype(float)
    n = n * (1 - paint[..., None]) + np.array((127.5, 127.5, 255.0)) * paint[..., None]
    Image.fromarray(np.clip(n, 0, 255).round().astype(np.uint8)).save(file('_norm.jpg'), quality=92)
    g = np.array(Image.open(file('_spec.png'))).astype(float)
    g = g * (1 - paint[..., None]) + np.array((46.0, 46.0, 46.0, 150.0)) * paint[..., None]
    Image.fromarray(np.clip(g, 0, 255).round().astype(np.uint8)).save(file('_spec.png'))


def relay(path):
    """Lays the airscrew out, unless it is laid out already."""
    faces = A.faces_of(path, 'propeller')
    laid = lay_airscrew([p for p, _ in faces])
    if all(np.abs(np.array(uv) - t).max() < 2e-4 for (_, uv), (_, t) in zip(laid, faces)):
        return 0
    return A.move(path, 'propeller', lay_airscrew)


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
            middle = np.concatenate(some).mean(0)
            if np.ptp(tint) > 20 and middle[UP] > 0.95 and size[ACROSS] > 0.5:
                for i, laid in zip(part, A.lay_tile(some, 'strut')):
                    out[i] = laid                           # the centre section's other bar, bright orange: painted
                continue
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
    for paint in (strut, disc, vickers, A.skid):
        paint()
    blades = [p for p in paths if os.path.basename(p).startswith('propeller')]
    relaid = sum(relay(p) for p in blades)
    A.propeller(blades)
    calm('propeller')
    paint_blades(blades)
    total = dict.fromkeys(('fittings', 'iron', 'alloy', 'brass', 'gun'), 0)
    for path in paths:
        file = os.path.basename(path)
        total['fittings'] += A.move(path, 'fittings', lay_fittings(colours(path, 'fittings'), file))
        if file == 'wheels.obj':
            total['fittings'] += A.move(path, 'fuselage', lay_covers)
        total['iron'] += A.move(path, 'iron', lambda places: A.lay_tile(list(places), BLUED))
        total['alloy'] += A.move(path, 'alloy', lay_alloy)
        total['brass'] += A.move(path, 'brass', lambda places: A.lay_tile(list(places), COPPER))
        total['gun'] += A.move(path, 'gun', lambda places: A.lay_tile(list(places), 'vickers'))
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    total['airscrew'] = relaid
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the finishes are laid')


if __name__ == '__main__':
    main()
