#!/usr/bin/env python3
"""
Gives the Sopwith Snipe's parts that are not fabric materials of their own, in its shipped OBJs. The conversion
left its struts, wires, tyres, wheel covers and skid on one skin with the cockpit, its rotary and guns on textures
of one flat colour each, and its airscrew grey.

    finishes.py

- interplane and cabane struts and the centre section's bars: the shared varnished spruce
- undercarriage legs and axle: `strut`, black paint on their steel tube
- wires, horns, the control column and other small ironwork: the shared blued steel
- tyres: the shared rubber, black all the way round; wheel covers: `disc`, doped fabric in PC10's olive
- the tail skid: `skid`
- the Bentley's cylinders, pushrods and plates: the shared blued steel; its crankcase and the airframe's small
  castings: the shared cast aluminium; its induction pipes: the shared copper
- the Vickers guns and the ring sight: `vickers`, a dark grey steel of their own
- the airscrew: laid out afresh; laminated mahogany, painted from each texel's place by propeller(), this
  aircraft's own painter; the hub's plates fore and aft, and their bolts: `hub`, bright steel
- the instrument board: a picture of its own with dials (board.py)

The laying is acpainters.py's, imported; the airscrew is painted here, in woods of its own. Run it after
acsurfaces.py and acdetail.py, before acocclusion.py: run again it moves nothing. Run with Python's -I; needs
numpy, scipy and Pillow.
"""
import glob, importlib.util, os, re, sys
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

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(HERE, '..', '..', 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)
painters.FOLDER, painters.M = FOLDER, M
sys.path.insert(0, HERE)
import board
X, UP, ACROSS = painters.X, painters.UP, painters.ACROSS
BLUED, CAST, RUBBER, COPPER, STEEL = painters.BLUED, painters.CAST, painters.RUBBER, 'aircraft/common/copper', 'aircraft/common/steel'

# Each material's roughness and specularity. surfaces/sopwith-snipe.py holds the same.
FINISH = {'strut': (1.0, 1.5), 'disc': (1.0, 1.25), 'skid': (1.0, 2.5),
          'propeller': (0.75, 3.0), 'vickers': (0.7, 2.0), 'hub': (0.5, 2.5)}
SPRUCE, WOOD_TILE = 'aircraft/common/spruce', 1.6     # woods.py's tile, in metres
painters.FINISH = dict(painters.FINISH, **FINISH)
# what each one's shine is multiplied by, to make its specularmap's reflectance (acpainters.write_scaled)
painters.GAIN = dict(painters.GAIN, **{'strut': 1.25, 'disc': 1.0, 'skid': 1.0, 'propeller': 1.25, 'vickers': 1.5, 'hub': 2.0})
# the conversion's flat materials that nothing wears after this
FLAT = ('iron', 'brass', 'gun')

# The undercarriage's steel tube, painted black (E6938 at Ottawa, photos/sopwith-snipe/ottawa-2025.jpg).
BLACK = (24.0, 24.0, 25.0)
PC10 = (79.5, 80.0, 64.5)           # the wheel covers' dope, the linen's olive, as livery.py paints it
# The airscrew's laminations, two tones of varnished mahogany, as the Camel's.
WALNUT, ASH = (57.8, 30.5, 16.4), (67.8, 35.7, 19.2)
SKID = ((17.0, 16.0, 15.0), (13.0, 13.0, 13.0))        # the tail skid: ash painted black
# The hub's plates and their bolts, bright turned steel on E6655 (hendon-2025.jpg): the shared steel's grain stood
# as a coarse speckle on a plate seen this close, so they have a smooth steel of their own, `hub`.
PLATE = (62.0, 64.0, 68.0)
HUB = [float(a) for a in re.search(r'"hub":\s*\[([^\]]*)\]',                          # x, across, up
                                   open(os.path.join(FOLDER, 'aircraft.json')).read()).group(1).split(',')]


def strut():
    """Black paint on steel tube, a tile: an even coat, broad clouding, a satin sheen, no relief."""
    broad, soft = noise((256, 256), 30, 1918), noise((256, 256), 3, 1919)
    colour = np.array(BLACK) * (1 + 0.05 * broad + 0.015 * soft)[..., None]
    painters.write_scaled(FOLDER, M, 'strut', colour, np.zeros((256, 256)), np.dstack((44 * (1 + 0.06 * broad),) * 3),
                   150 + 5 * broad, FINISH['strut'])


def vickers():
    """The guns' steel, a tile: dark grey phosphate, lighter than the shared blued steel, in which two Vickers side
    by side read as one black block; broad clouding, a faint brushing along u, a soft sheen that shows their shape."""
    broad, streak = noise((256, 256), 18, 1981), noise((256, 256), (2.0, 16), 1982)
    colour = np.array((47.0, 48.0, 50.0)) * (1 + 0.05 * broad + 0.02 * streak)[..., None]
    painters.write_scaled(FOLDER, M, 'vickers', colour, 0.03 * streak, np.dstack((70 * (1 + 0.05 * broad),) * 3),
                   165 + 4 * broad, FINISH['vickers'])


def disc():
    """A wheel cover's doped fabric, a tile: plain olive, clouded, a soft weave, hardly a shine."""
    broad, soft = noise((256, 256), 30, 1965), noise((256, 256), 2.5, 1966)
    colour = np.array(PC10) * (1 + 0.05 * broad + 0.02 * soft)[..., None]
    painters.write_scaled(FOLDER, M, 'disc', colour, 0.12 * soft, np.dstack((34 * (1 + 0.06 * broad),) * 3),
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


def propeller(paths):
    """Paints the airscrew's picture from where each texel is on it, the airscrew's axis along x: as
    acpainters.py does, with this aircraft's own woods and a bright steel plate. The plate's bolts are the model's own."""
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
    tile = 1024                                         # the grain along the blade, from tiles that repeat
    fibres, rings = noise((tile, tile), (3.0, 40), 1941), noise((tile, tile), (5.0, 120), 1942)
    figure = noise((tile, tile), (25, 90), 1943)
    at = (np.round(chord / 0.0006).astype(int) % tile, np.round(along / 0.002).astype(int) % tile)
    fibres, rings, figure = fibres[at], rings[at], figure[at]
    t = pos[..., X] / painters.PLY + 0.06 * figure             # the plies, through the blade, a glue line between
    k, f = np.floor(t), t - np.floor(t)
    edge = np.minimum(f, 1 - f)
    colour = np.where((k % 2 == 0)[..., None], np.array(WALNUT), np.array(ASH))
    colour = colour * (1 + 0.07 * rings + 0.03 * fibres + 0.06 * figure)[..., None]
    colour *= (1 - 0.2 * np.clip(1 - edge / 0.06, 0, 1))[..., None]
    shine = 64 * (1 + 0.05 * figure)
    gloss = 205 + 6 * figure
    height = 0.05 * fibres + 0.08 * rings
    plate = (radius < 0.098) & (np.abs(nrm[..., X]) > 0.7)         # the boss's faces, fore and aft
    cloud = noise((size, size), 30, 1944)
    colour[plate] = (np.array(PLATE) * (1 + 0.05 * cloud)[..., None])[plate]
    shine[plate] = 150
    gloss[plate] = 200
    height[plate] = 0
    painters.write_scaled(FOLDER, M, 'propeller', colour, height, np.dstack((shine,) * 3), gloss, FINISH['propeller'])


def hub():
    """The hub's steel, a tile: bright, turned smooth, a faint clouding, a hard sheen. Kept a mid
    steel: lighter reads as white paint in the sun."""
    broad = noise((256, 256), 40, 1990)
    colour = np.array(PLATE) * (1 + 0.03 * broad)[..., None]
    painters.write_scaled(FOLDER, M, 'hub', colour, np.zeros((256, 256)), np.dstack((90 * (1 + 0.03 * broad),) * 3),
                   np.full((256, 256), 200.0), FINISH['hub'])


def lay_hub(places):
    """The hub's plates fore and aft of the boss, and their bolts, on `hub`; any other face stays. A face goes by
    its middle, which leaves the plates' rims in teeth: mend.py straightens those."""
    places = list(places)
    near = [i for i, p in enumerate(places)
            if (0.06 < p[:, X].mean() - HUB[0] < 0.12 or 0.065 < HUB[0] - p[:, X].mean() < 0.079)
            and np.hypot(p[:, UP].mean() - HUB[2], p[:, ACROSS].mean()) < 0.115]
    out = [None] * len(places)
    if near:
        for i, laid in zip(near, painters.lay_tile([places[i] for i in near], M + 'hub')):     # whole: to_hub() blanks A.M
            out[i] = laid
    return out


def to_hub(path):
    """The hub's faces off the shared blued steel, whichever way they came to it (and off the shared bright steel,
    which they wore for a day)."""
    painters.M = ''
    try:
        return painters.move(path, BLUED, lay_hub) + painters.move(path, STEEL, lay_hub)
    finally:
        painters.M = M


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
        n = painters.facing(p)
        along = p[:, UP] * blade[0] + p[:, ACROSS] * blade[1]
        chord = p[:, ACROSS] * blade[0] - p[:, UP] * blade[1]
        if abs(n[X]) < 0.3 and np.hypot(p[:, UP], p[:, ACROSS]).max() < 0.16:
            turn = painters.about(p, np.eye(3)[UP], np.eye(3)[ACROSS]) % 1.0
            if np.ptp(turn) > 0.5:
                turn[turn < 0.5] += 1
            out.append(('propeller', list(zip(0.02 + 0.9 * turn / 2, 0.01 + 0.07 * (p[:, X] - x0) / (x1 - x0)))))
        else:
            u = 0.01 + 0.48 * (along / reach * 0.5 + 0.5) + (0.5 if n[X] < 0 else 0.0)
            out.append(('propeller', list(zip(u, 0.11 + 0.88 * (chord / width * 0.5 + 0.5)))))
    return out


def relay(path):
    """Lays the airscrew out, unless it is laid out already."""
    faces = painters.faces_of(path, 'propeller')
    laid = lay_airscrew([p for p, _ in faces])
    if all(np.abs(np.array(uv) - t).max() < 2e-4 for (_, uv), (_, t) in zip(laid, faces)):
        return 0
    return painters.move(path, 'propeller', lay_airscrew)


def colours(path, material):
    """The clean skin's colour under each of a file's faces of a material, in the file's order."""
    faces = painters.faces_of(path, material)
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
        for part in painters.pieces(places):
            some = [places[i] for i in part]
            tint = np.median(tints[part], axis=0)
            size = np.ptp(np.concatenate(some), axis=0)
            middle = np.concatenate(some).mean(0)

            def timber():
                for i, uv in zip(part, painters.grain(some, WOOD_TILE)):
                    out[i] = (SPRUCE, uv)

            if np.ptp(tint) > 20 and middle[UP] > 0.95 and size[ACROSS] > 0.5:
                timber()                                    # the centre section's other bar, bright orange
                continue
            if np.ptp(tint) > 20:
                continue                                    # wood, leather, cord: the cockpit's and the axle's
            if file == 'wheels.obj' and len(part) > 1000:   # a tyre: rubber, black all the way round
                for i, laid in zip(part, painters.lay_tile(some, RUBBER)):
                    out[i] = laid
            elif tint.mean() > 110:                         # the maker's grey: struts and bars, and below, legs
                if middle[UP] > -0.2:
                    timber()
                else:
                    for i, laid in zip(part, painters.lay_tile(some, 'strut')):
                        out[i] = laid
            elif file == 'tail.obj' and tint.mean() < 34 and size[X] > 0.4:
                for i in part:                              # the tail skid, a plank on edge
                    out[i] = ('skid', painters.box(places[i], (0.4, 0.4)))
            else:                                           # wires and small ironwork
                for i, laid in zip(part, painters.lay_tile(some, BLUED)):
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
    for part in painters.pieces(places):
        some = [places[i] for i in part]
        size = np.ptp(np.concatenate(some), axis=0)
        if size[X] < 0.05 and min(size[UP], size[ACROSS]) > 0.5:
            continue
        for i, laid in zip(part, painters.lay_tile(some, CAST)):
            out[i] = laid
    return out


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    for paint in (strut, disc, vickers, hub):
        paint()
    painters.skid(SKID)
    blades = [p for p in paths if os.path.basename(p).startswith('propeller')]
    relaid = sum(relay(p) for p in blades)
    propeller(blades)
    calm('propeller')
    board.paint(noise, write_material, M)
    total = dict.fromkeys(('fittings', 'iron', 'alloy', 'brass', 'gun', 'board', 'hub'), 0)
    for path in paths:
        file = os.path.basename(path)
        total['fittings'] += painters.move(path, 'fittings', lay_fittings(colours(path, 'fittings'), file))
        if file == 'wheels.obj':
            total['fittings'] += painters.move(path, 'fuselage', lay_covers)
        total['iron'] += painters.move(path, 'iron', lambda places: painters.lay_tile(list(places), BLUED))
        total['alloy'] += painters.move(path, 'alloy', lay_alloy)
        total['brass'] += painters.move(path, 'brass', lambda places: painters.lay_tile(list(places), COPPER))
        total['gun'] += painters.move(path, 'gun', lambda places: painters.lay_tile(list(places), 'vickers'))
        total['board'] += painters.move(path, 'fittings', board.lay)
        total['hub'] += to_hub(path)
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    total['airscrew'] = relaid
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the finishes are laid')


if __name__ == '__main__':
    main()
