#!/usr/bin/env python3
"""
Gives the Zeppelin-Staaken R.VI's engines, exhausts, propellers, tyres, wheel covers, tail skid and guns materials of
their own, in the shipped OBJs. Its conversion gave iron, alloy, brass and exhaust one flat colour each, which the
sun turns white or salmon, and the propellers and the Parabellums a blotched cut-out.

The laying and the painting are acpainters.py's, imported and pointed at this aircraft, not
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

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(HERE, '..', '..', 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

AIRCRAFT = 'staaken-r6'
painters.FOLDER = FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT))
painters.M = M = 'aircraft/%s/' % AIRCRAFT
X, UP, ACROSS = painters.X, painters.UP, painters.ACROSS
STACK = (1.0, 1.5)         # the exhaust stacks' roughness and specularity; surfaces/staaken-r6.py holds the same
PROPELLER = (0.35, 2.5)    # the propellers': little relief, or a blade in the sun sparkles
PLY = 0.02                      # a propeller's plies, in metres
WALNUT, ASH = np.array((27.0, 17.0, 11.0)), np.array((36.0, 24.0, 14.0))     # its woods, dark under varnish
STOCK = ((29.0, 17.0, 10.0), (18.0, 10.0, 6.0))     # the guns' walnut
COVER = (19.0, 20.0, 21.0)                           # the wheel covers' dope, black
FLAT = ('iron', 'alloy', 'brass', 'exhaust', 'parabellum', 'gun')       # the conversion's, which nothing wears after this


def stack():
    """An exhaust stack's steel, a tile: burnt dark brown, even, with a faint fine scale and no patches."""
    w = h = 256
    soft, broad = noise((h, w), 3.0, 1971), noise((h, w), 40, 1972)
    colour = np.array((38.0, 31.0, 27.0)) * (1 + 0.04 * soft + 0.04 * broad)[..., None]
    # the shine is a reflectance
    write_material(FOLDER, M, 'stack', colour, 0.15 * soft, np.dstack((30 * (1 + 0.05 * broad) * 1.005,) * 3),
                   95 + 5 * broad, STACK)


def propeller(paths):
    """The propellers' picture, this aircraft's own painter: each file's faces lie about its hub, the airscrew's axis
    along x. It is the AEG's as it was on 24 December, kept here when the AEG's turned to its survivor's orange brown:
    the Staaken's were dark varnished wood (photos/staaken-r6/r27-16-nacelle-wheels-wing-underside.jpg), as the
    broken blade under the Krakow nacelle is. Plies of walnut and ash by turns, a glue line between, grain along the
    blade, and the boss's steel plates with eight bolts."""
    size = 2048
    faces = [f for path in paths for f in painters.faces_of(path, 'propeller')]
    if not faces:
        return
    pos, nrm = painters.raster(size, [uv for _, uv in faces], [p for p, _ in faces])
    flat = np.concatenate([p for p, _ in faces])[:, (UP, ACROSS)]
    blade = np.linalg.svd(flat - flat.mean(0), full_matrices=False)[2][0]      # the blades' line, in the disc
    along = pos[..., UP] * blade[0] + pos[..., ACROSS] * blade[1]
    chord = pos[..., ACROSS] * blade[0] - pos[..., UP] * blade[1]
    radius = np.hypot(pos[..., UP], pos[..., ACROSS])
    tile = 1024                                         # the grain, from tiles that repeat: 2 mm a texel
    fibres, rings = noise((tile, tile), (3.0, 40), 1941), noise((tile, tile), (5.0, 120), 1942)
    figure = noise((tile, tile), (25, 90), 1943)
    at = (np.round(chord / 0.0006).astype(int) % tile, np.round(along / 0.002).astype(int) % tile)
    fibres, rings, figure = fibres[at], rings[at], figure[at]
    t = pos[..., X] / PLY + 0.06 * figure
    k, f = np.floor(t), t - np.floor(t)
    edge = np.minimum(f, 1 - f)
    colour = np.where((k % 2 == 0)[..., None], WALNUT, ASH) * (1 + 0.07 * rings + 0.03 * fibres + 0.06 * figure)[..., None]
    colour *= (1 - 0.2 * np.clip(1 - edge / 0.06, 0, 1))[..., None]
    shine = 64 * (1 + 0.05 * figure)
    gloss = 205 + 6 * figure
    height = 0.05 * fibres + 0.08 * rings
    plate = (radius < 0.098) & (np.abs(nrm[..., X]) > 0.7)
    cloud = noise((size, size), 30, 1944)
    colour[plate] = (np.array((34.0, 36.0, 40.0)) * (1 + 0.07 * cloud)[..., None])[plate]
    shine[plate] = 80
    gloss[plate] = 190
    height[plate] = 0
    for i in range(8):
        a = (i + 0.5) * np.pi / 4
        d = np.hypot(pos[..., UP] - 0.068 * np.cos(a), pos[..., ACROSS] - 0.068 * np.sin(a)) / 0.011
        nut = plate & (d < 1)
        colour[plate & (d >= 1) & (d < 1.4)] *= 0.55
        colour[nut] = (64.0, 63.0, 60.0)
        height[nut] = 3 * (0.4 + painters.bump(d[nut]))
    bore = plate & (radius < 0.028)
    colour[bore] = (24.0, 24.0, 25.0)
    shine[bore] = 40
    colour[plate & (np.abs(radius - 0.094) < 0.003)] *= 0.6
    # the shine is a reflectance
    write_material(FOLDER, M, 'propeller', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims((8 / ((1 + 2.5 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, PROPELLER)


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
    return lambda places: painters.lay_tile(list(places), material)


def lay_alloy(places):
    """The alloy's faces: the airscrews' flanges and whatever is under 3 cm on gun steel; the rest on the casting."""
    places = list(places)
    out = [None] * len(places)
    for part in painters.pieces(places):
        some = [places[i] for i in part]
        size = np.ptp(np.concatenate(some), axis=0)
        flange = size[X] < 0.06 and min(size[UP], size[ACROSS]) > 0.2
        for i, laid in zip(part, painters.lay_tile(some, painters.BLUED if flange or size.max() < 0.03 else painters.CAST)):
            out[i] = laid
    return out


def lay_exhaust(places):
    places = list(places)
    return painters.lay_tile(places, 'stack', 0.125)


def lay_tyres(places):
    """The tyres, among a wheel file's fittings: each a ring over half a metre across and 8 cm wide, on rubber."""
    places = list(places)
    out = [None] * len(places)
    for part in painters.pieces(places):
        size = np.ptp(np.concatenate([places[i] for i in part]), axis=0)
        if min(size[X], size[UP]) > 0.5 and size[ACROSS] > 0.08 and abs(size[X] - size[UP]) < 0.05:
            for i, laid in zip(part, painters.lay_tile([places[i] for i in part], painters.RUBBER)):
                out[i] = laid
    return out


def lay_discs(places):
    """The wheels' covers: round, 30 cm and more across and thinner than 8 cm, flat across each on doped fabric."""
    places = list(places)
    out = [None] * len(places)
    for part in painters.pieces(places):
        size = np.ptp(np.concatenate([places[i] for i in part]), axis=0)
        if min(size[X], size[UP]) > 0.3 and size[ACROSS] < 0.08 and abs(size[X] - size[UP]) < 0.05:
            for i in part:
                out[i] = ('disc', [(q[X] / 0.5, q[UP] / 0.5) for q in places[i]])
    return out


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    for paint in (stack, painters.gunjacket):
        paint()
    painters.gunstock(STOCK)
    painters.disc(COVER)
    propeller([p for p in paths if os.path.basename(p).startswith('propeller')])
    calm()
    total = {}

    def count(name, n):
        total[name] = total.get(name, 0) + n

    for path in paths:
        base = os.path.basename(path)
        scale = painters.GUN if base.endswith('-gun.obj') else 1.0
        count('iron', painters.move(path, 'iron', lay_all(painters.CAST)))
        count('alloy', painters.move(path, 'alloy', lay_alloy))
        count('brass', painters.move(path, 'brass', lay_all(painters.BRASS)))
        count('exhaust', painters.move(path, 'exhaust', lay_exhaust))
        count('gun', painters.move(path, 'gun', lay_all(painters.BLUED)))
        count('parabellum', painters.move(path, 'parabellum', painters.lay_gun, scale))
        # the bogies' wheels are in the wheels' files, the nose's pair in the airframe's
        count('tyres', painters.move(path, 'fittings', lay_tyres))
        count('covers', painters.move(path, 'fittings', lay_discs))
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the metals have their textures')


if __name__ == '__main__':
    main()
