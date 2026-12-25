#!/usr/bin/env python3
"""
Gives the Zeppelin-Staaken R.VI's engines, exhausts, propellers, tyres, wheel covers, tail skid and guns materials of
their own, in the shipped OBJs. Its conversion gave iron, alloy, brass and exhaust one flat colour each, which the
sun turns white or salmon, and the propellers and the Parabellums a blotched cut-out.

The laying and the painting are the AEG G.IV's (../aeg-g4/metals.py), imported and pointed at this aircraft, not
copied: the ironwork and the alloy fittings take the shared casting, the airscrews' flanges and the small nuts the
shared gun steel, the filler caps the shared brass, the tyres the shared rubber; the propellers a picture of plies;
the wheels' covers disc, black doped fabric; the tail skid skid, ash painted black; the Parabellums gunjacket,
gunstock and gun steel. The exhaust stacks take stack, this aircraft's own: one even burnt steel, as a tile that
repeats round a short pipe must be plain.

    metals.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it after acweapon.py. Run it again and only the textures are
written, the same.
"""
import glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from acmaps import noise, write_material

spec = importlib.util.spec_from_file_location('aeg_metals', os.path.join(HERE, '..', 'aeg-g4', 'metals.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

AIRCRAFT = 'staaken-r6'
m.FOLDER = FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT))
m.M = M = 'aircraft/%s/' % AIRCRAFT
X, UP, ACROSS = m.X, m.UP, m.ACROSS
STACK = (1.0, 1.0, 1.5)         # the exhaust stacks' roughness, hardness and specularity; surfaces/staaken-r6.py holds the same
PROPELLER = (0.35, 1.0, 2.5)    # the propellers': little relief, or a blade in the sun sparkles
FLAT = ('iron', 'alloy', 'brass', 'exhaust', 'parabellum', 'gun')       # the conversion's, which nothing wears after this


def stack():
    """An exhaust stack's steel, a tile: burnt dark brown, even, with a faint fine scale and no patches."""
    w = h = 256
    soft, broad = noise((h, w), 3.0, 1971), noise((h, w), 40, 1972)
    colour = np.array((38.0, 31.0, 27.0)) * (1 + 0.04 * soft + 0.04 * broad)[..., None]
    write_material(FOLDER, M, 'stack', colour, 0.15 * soft, np.dstack((30 * (1 + 0.05 * broad),) * 3),
                   95 + 5 * broad, STACK)


def calm():
    """The propellers' picture with its plies and grain at 0.4 of their contrast: the AEG's plies, laid by the blade's
    depth, cross a blade this broad as a tartan. Halberstadt's and the AEG's own blades (photos/gotha-g5,
    photos/aeg-g4) are one warm brown whose plies hardly show."""
    from PIL import Image
    from scipy import ndimage
    path = os.path.join(FOLDER, 'propeller.jpg')
    image = np.array(Image.open(path).convert('RGB')).astype(float)
    broad = np.dstack([ndimage.gaussian_filter(image[..., c], 24) for c in range(3)])
    out = broad + 0.4 * (image - broad)
    Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(path, quality=92)


def lay_all(material):
    """Every face on one shared material's tile."""
    return lambda places: m.lay_tile(list(places), material)


def lay_alloy(places):
    """The alloy's faces: the airscrews' flanges and whatever is under 3 cm on gun steel; the rest on the casting."""
    places = list(places)
    out = [None] * len(places)
    for part in m.pieces(places):
        some = [places[i] for i in part]
        size = np.ptp(np.concatenate(some), axis=0)
        flange = size[X] < 0.06 and min(size[UP], size[ACROSS]) > 0.2
        for i, laid in zip(part, m.lay_tile(some, m.BLUED if flange or size.max() < 0.03 else m.CAST)):
            out[i] = laid
    return out


def lay_exhaust(places):
    places = list(places)
    return m.lay_tile(places, 'stack', 0.125)


def lay_tyres(places):
    """The tyres, among a wheel file's fittings: each a ring over half a metre across and 8 cm wide, on rubber."""
    places = list(places)
    out = [None] * len(places)
    for part in m.pieces(places):
        size = np.ptp(np.concatenate([places[i] for i in part]), axis=0)
        if min(size[X], size[UP]) > 0.5 and size[ACROSS] > 0.08 and abs(size[X] - size[UP]) < 0.05:
            for i, laid in zip(part, m.lay_tile([places[i] for i in part], m.RUBBER)):
                out[i] = laid
    return out


def lay_discs(places):
    """The wheels' covers: round, 30 cm and more across and thinner than 8 cm, flat across each on doped fabric."""
    places = list(places)
    out = [None] * len(places)
    for part in m.pieces(places):
        size = np.ptp(np.concatenate([places[i] for i in part]), axis=0)
        if min(size[X], size[UP]) > 0.3 and size[ACROSS] < 0.08 and abs(size[X] - size[UP]) < 0.05:
            for i in part:
                out[i] = ('disc', [(q[X] / 0.5, q[UP] / 0.5) for q in places[i]])
    return out


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    for paint in (stack, m.gunjacket, m.gunstock, m.disc):
        paint()
    m.FINISH['propeller'] = PROPELLER
    m.propeller([p for p in paths if os.path.basename(p).startswith('propeller')])
    calm()
    total = {}

    def count(name, n):
        total[name] = total.get(name, 0) + n

    for path in paths:
        base = os.path.basename(path)
        scale = m.GUN if base.endswith('-gun.obj') else 1.0
        count('iron', m.move(path, 'iron', lay_all(m.CAST)))
        count('alloy', m.move(path, 'alloy', lay_alloy))
        count('brass', m.move(path, 'brass', lay_all(m.BRASS)))
        count('exhaust', m.move(path, 'exhaust', lay_exhaust))
        count('gun', m.move(path, 'gun', lay_all(m.BLUED)))
        count('parabellum', m.move(path, 'parabellum', m.lay_gun, scale))
        # the bogies' wheels are in the wheels' files, the nose's pair in the airframe's
        count('tyres', m.move(path, 'fittings', lay_tyres))
        count('covers', m.move(path, 'fittings', lay_discs))
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the metals have their textures')


if __name__ == '__main__':
    main()
