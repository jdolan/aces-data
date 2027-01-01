#!/usr/bin/env python3
"""
Takes the S.E.5a's struts, propeller, exhausts, wires, undercarriage and wheels off the corners of the airframe's
skin, where each was a few texels stretched along it: the struts read as orange planks with grain a hand wide, the
exhausts as pink wood, the tyres as mottled stone with a pale riveted disc.

- the interplane and cabane struts: the shared spruce, wrapped, its grain along each;
- the propeller: propeller, a picture from where each texel is on the blade (its plies and
  boss plate painted here), lightened to the varnished mahogany of the photographs;
- the exhaust pipes and their stubs: exhaust, one even burnt steel, with no patches (a tile that repeats round a
  pipe must be plain);
- the bracing and control wires, the axle and the windscreen's frame: the shared gun steel;
- the undercarriage's legs: LEGS;
- the tyres: the shared rubber; the wheels' covers, the fin under the fuselage and the walls of the gaps that the
  control surfaces sit in: dope, the skin's own khaki, plain.

    parts.py

Run with Python's -I, after finishes.py and engine_bay.py; needs numpy, scipy and Pillow. Run it again and only the
textures are written, the same.
"""
import collections, glob, importlib.util, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
from acmaps import noise, write_material
from acmaterials import DIELECTRIC, srgb
from materials import emptied

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'raf-se5a'))
M = 'aircraft/raf-se5a/'
painters.FOLDER, painters.M = FOLDER, M                   # its propeller's picture, written here
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
SKIN = M + 'texture'
BLUED, CAST, RUBBER, SPRUCE = 'aircraft/common/gunsteel', 'aircraft/common/casting', 'aircraft/common/rubber', 'aircraft/common/spruce'
LEGS = SPRUCE                                   # the undercarriage's legs
COVER = 0.26                                    # a wheel's cover reaches this far from its axle; the tyre lies beyond
WIRE = 0.012                                    # a piece thinner than this is a wire
def _pc10():
    """The dope's colour is set once, as PC10 in surfaces/raf-se5a.py: lighter or darker there, and both follow."""
    import re
    text = open(os.path.join(SCRIPTS, 'surfaces', 'raf-se5a.py')).read()
    return tuple(float(v) for v in re.search(r'^PC10 = \((\d+), (\d+), (\d+)\)', text, re.M).groups())


KHAKI = _pc10()                                 # the skin's own dope, for the pieces that lie off the skin
# Each one's roughness and specularity. A specular map's rgb is a reflectance, and its alpha the gloss that the
# specularity makes an exponent of: (1 + specularity * alpha)^4.
DOPE = (1.0, 2.75)                              # the fabric's finish, as relief.py makes the skin's: an exponent of 17
EXHAUST = (1.0, 1.5)
PROPELLER = (0.75, 3.0)


def thin(points):
    """Whether a piece is a wire: its two lesser extents, along its own axes, both under WIRE."""
    c = points - points.mean(0)
    extent = np.ptp(c @ np.linalg.svd(c, full_matrices=False)[2].T, axis=0)
    return extent[1] < WIRE and extent[2] < WIRE


def kind(file, material, points, n):
    """What a piece is, from its file, its material, its corners and how many faces it has: None to leave it."""
    lo, hi = points.min(0), points.max(0)
    if material == 'texture_wood':
        return 'propeller' if file == 'propeller.obj' else 'strut'
    if material == 'texture_exhaust':
        return 'exhaust'
    if material == 'texture_fittings':
        if thin(points):
            return 'steel'
        if hi[UP] < -0.3 and hi[X] - lo[X] > 0.15 and n in (24, 58):
            return 'leg'
        if hi[UP] < -1.0 and n in (32, 64):
            return 'leg'                                    # the axle, in its wooden fairing
        return 'steel'
    if material == 'texture_cowl':
        return None if lo[X] > 1.7 else 'dope'              # the nose's panels stay; the gaps' walls are doped
    if material == 'texture':
        if file == 'wheels.obj':
            return 'wheel'
        if thin(points):
            return 'steel'
        if n == 3 and lo[X] > 2.2 and hi[UP] < 0.4 and np.abs(points[:, ACROSS]).min() > 0.28:
            return 'exhaust'                                # the stubs' ends
        if hi[UP] < 0.01 and hi[X] < -1.6 and np.abs(points[:, ACROSS]).max() < 0.03:
            return 'dope'                                   # the fin under the fuselage, which the skin paints as wood
    return None


def lay_wheel(places):
    """A wheel: its cover, within COVER of the axle, on dope, flat across the wheel; its tyre on rubber."""
    points = np.concatenate(places)
    axle = (points.min(0) + points.max(0)) / 2
    out, tyre = [None] * len(places), []
    for i, p in enumerate(places):
        if np.hypot(p[:, X] - axle[X], p[:, UP] - axle[UP]).max() < COVER:
            out[i] = ('dope', [(q[X] - axle[X] + 0.5, q[UP] - axle[UP] + 0.5) for q in p])
        else:
            tyre.append(i)
    for i, laid in zip(tyre, painters.lay_tile([places[i] for i in tyre], RUBBER)):
        out[i] = laid
    return out


def lay_propeller(uvs):
    """The propeller keeps its texture coordinates, spread over a picture of its own."""
    uv = np.concatenate(uvs)
    low, span = uv.min(0), np.ptp(uv, axis=0)
    return [('propeller', list(map(tuple, 0.02 + 0.96 * (one - low) / span))) for one in uvs]


LAY = {
    'strut': lambda places, uvs: painters.lay_tile(places, SPRUCE),
    'leg': lambda places, uvs: painters.lay_tile(places, LEGS),
    'steel': lambda places, uvs: painters.lay_tile(places, BLUED),
    'exhaust': lambda places, uvs: painters.lay_tile(places, 'exhaust'),
    'dope': lambda places, uvs: [('dope', painters.box(p, (1.0, 1.0))) for p in places],
    'wheel': lambda places, uvs: lay_wheel(places),
    'propeller': lambda places, uvs: lay_propeller(uvs),
}


def move(path):
    """Moves one file's faces to the materials that their kinds take; counts them by kind. The new texture
    coordinates and groups go at the file's end, as finishes.py's and engine_bay.py's do: the loader reads the whole
    file before it resolves a face."""
    file = os.path.basename(path)
    lines = open(path).read().rstrip('\n').split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    mine, material = collections.defaultdict(list), None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material.startswith(SKIN):
            corners = [c.split('/') for c in line.split()[1:]]
            mine[material[len(M):]].append((k, corners, v[[int(c[0]) - 1 for c in corners]],
                                            vt[[int(c[1]) - 1 for c in corners]]))
    kinds = collections.defaultdict(list)
    for material, faces in mine.items():
        places = [f[2] for f in faces]
        for part in painters.pieces(places):
            what = kind(file, material, np.concatenate([places[i] for i in part]), len(part))
            if what:
                kinds[what] += [faces[i] for i in part]
    if not kinds:
        return {}
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        laid = LAY[what]([f[2] for f in faces], [f[3] for f in faces])
        for (k, corners, _, _), (target, uv) in zip(faces, laid):
            for c, one in zip(corners, uv):
                fresh.append('vt %.5f %.5f' % tuple(one))
                c[1] = str(len(vt) + len(fresh))
            groups[target if '/' in target else M + target].append('f ' + ' '.join('/'.join(c) for c in corners))
            gone.add(k)
    kept = [l for k, l in enumerate(lines) if k not in gone]
    kept = [l for i, l in enumerate(kept) if not (l.startswith('usemtl ') and emptied(kept, i))]
    while kept and not kept[-1]:
        kept.pop()
    kept += fresh
    for to in sorted(groups):
        kept += ['usemtl ' + to] + groups[to]
    open(path, 'w').write('\n'.join(kept) + '\n')
    return {what: len(faces) for what, faces in kinds.items()}


def bare(name):
    """Marks a material that write_material wrote as bare metal, which mirrors the sky: paint and enamel do not."""
    path = os.path.join(FOLDER, name + '.mat')
    text = open(path).read()
    if 'surface' not in text:
        open(path, 'w').write(text.replace('\n}', '\n\tsurface "metal"\n}'))


def dope():
    """The skin's khaki dope, plain, a metre a repeat: broad clouding and the linen's weave, faintly."""
    size = 512
    broad, weave = noise((size, size), 40, 1917), noise((size, size), 0.8, 1918)
    colour = np.array(KHAKI) * (1 + 0.03 * broad + 0.012 * weave)[..., None]
    write_material(FOLDER, M, 'dope', colour, 0.05 * weave, np.full((size, size, 3), 255 * DIELECTRIC),
                   96 * (1 + 0.08 * broad), DOPE)


def exhaust():
    """The exhaust pipes' steel, a tile: burnt dark brown, even, with only a faint clouding, as a tile that repeats
    round and along a thin pipe must be."""
    size = 256
    broad, fine = noise((size, size), 30, 1919), noise((size, size), 1.5, 1920)
    colour = np.array((44.0, 35.0, 30.0)) * (1 + 0.04 * broad + 0.015 * fine)[..., None]
    # burnt steel under scale and soot: a tenth of the light, dully, and less where the soot is thick
    shine = 255 * srgb(0.10) * (1 + 0.10 * broad)
    write_material(FOLDER, M, 'exhaust', colour, 0.03 * fine, np.dstack((shine, shine * 0.95, shine * 0.9)),
                   110 * (1 + 0.15 * broad), EXHAUST)
    bare('exhaust')


MAHOGANY = (75.0, 47.0, 26.0)


def propeller(paths):
    """Paints the propeller's texture: each file's faces lie about its hub, the airscrew's axis along x. It is this
    aircraft's own painter, as the Albatros C.III's is, so that another aircraft's woods can't reach it: two dark
    woods by turns, which varnish() brings to the photographs' mahogany."""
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

    # the wood's grain along the blade, from tiles that repeat: 2 mm a texel
    tile = 1024
    fibres, rings = noise((tile, tile), (3.0, 40), 1941), noise((tile, tile), (5.0, 120), 1942)
    figure = noise((tile, tile), (25, 90), 1943)
    at = (np.round(chord / 0.0006).astype(int) % tile, np.round(along / 0.002).astype(int) % tile)
    fibres, rings, figure = fibres[at], rings[at], figure[at]
    # the plies, through the blade: walnut and ash by turns, a glue line between
    t = pos[..., X] / 0.02 + 0.06 * figure
    k, f = np.floor(t), t - np.floor(t)
    edge = np.minimum(f, 1 - f)
    walnut, ash = np.array((27.0, 17.0, 11.0)), np.array((36.0, 24.0, 14.0))
    colour = np.where((k % 2 == 0)[..., None], walnut, ash) * (1 + 0.07 * rings + 0.03 * fibres + 0.06 * figure)[..., None]
    glue = np.clip(1 - edge / 0.06, 0, 1)
    colour *= (1 - 0.2 * glue)[..., None]
    shine = np.full(figure.shape, 255 * DIELECTRIC)          # varnish
    gloss = 205 + 14 * figure
    height = 0.05 * fibres + 0.08 * rings
    # the boss's plates, fore and aft: steel, eight bolts on a circle
    plate = (radius < 0.098) & (np.abs(nrm[..., X]) > 0.7)
    cloud = noise((size, size), 30, 1944)
    colour[plate] = (np.array((34.0, 36.0, 40.0)) * (1 + 0.07 * cloud)[..., None])[plate]
    shine[plate] = 255 * srgb(0.45)                          # the plates' steel, greyed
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
    shine[bore] = 255 * srgb(0.03)
    ring = plate & (np.abs(radius - 0.094) < 0.003)
    colour[ring] *= 0.6
    write_material(FOLDER, M, 'propeller', colour, height, np.dstack((shine,) * 3), gloss, PROPELLER)


def varnish():
    """The propeller's wood, to the varnished mahogany of the photographs, a red brown: propeller() paints two
    dark woods. The wood is scaled to MAHOGANY's mean, and the boss's steel is left."""
    path = os.path.join(FOLDER, 'propeller.jpg')
    a = np.asarray(Image.open(path).convert('RGB'), float)
    wood = a[..., 0] > 1.25 * a[..., 2]
    a[wood] *= np.array(MAHOGANY) / a[wood].mean(0)
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(path, quality=92)


BRASS = (113.0, 83.0, 44.0)


def feed():
    """The Vickers' feed block (brushed_brass2, a box beside the breech at x 2.05 to 2.17) drew as a cream brick: its
    brass was near white. The picture is scaled to BRASS's mean, so that run again it stays."""
    path = os.path.join(FOLDER, 'brushed_brass2.jpg')
    a = np.asarray(Image.open(path).convert('RGB'), np.float32)
    a *= np.array(BRASS, np.float32) / a.reshape(-1, 3).mean(0)
    Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(path, quality=92)
    path = os.path.join(FOLDER, 'palette.png')
    a = np.array(Image.open(path).convert('RGB'))
    a[a.min(2) > 200] = (58, 60, 62)                # a white swatch, on thin pieces along the barrel
    Image.fromarray(a).save(path, optimize=True)


def main():
    total = collections.Counter()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        total.update(move(path))
    dope()
    exhaust()
    propeller([os.path.join(FOLDER, 'propeller.obj')])
    varnish()
    feed()
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
