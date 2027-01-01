#!/usr/bin/env python3
"""
Gives the parts of the Albatros C.III that are neither plywood nor fabric materials of their own, in the shipped
OBJs. Its conversion drew the wires, the undercarriage, the tail skid and the tyres from corners of the fuselage's
skin, the interplane struts from the cockpit's sheet, and the exhaust, the airscrew and its boss from the engine's:
the exhaust read salmon in the sun, the airscrew as a zebra, its boss's plate white.

- the wires: the shared gun steel;
- the interplane struts, the undercarriage's legs, the axle and the tail skid's frame: greygreen, the grey-green
  paint of Albatros's steel tube, a small tile of this aircraft's own, as the D.Va's is;
- the wheels' covers: the same paint, flat across each; the tyres: the shared rubber;
- the tail skid: the shared spruce, its grain along it;
- the exhaust: manifold, burnt steel, one even colour (a short tile with patches rings a thin pipe);
- the radiator's pipe: the shared casting; the airscrew's boss and its plate: the shared gun steel;
- the airscrew: propeller, a picture from where each texel is on the blade, its plies straight and close in colour
  (propeller(), this aircraft's own painter), in a lighter varnish.

    finishes.py

Which part a face is of is read from the source model, by the texture coordinates of its corners, and for the wheels,
which acround.py made round, by its file. Run with Python's -I, after the conversion and before acsurfaces.py; needs
numpy, scipy and Pillow, and the sources (ACES_SOURCES). Run it again and only the textures are written, the same.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces, materials, rewood
from acmaps import noise
from PIL import Image

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-c3'))
M = 'aircraft/albatros-c3/'
painters.FOLDER, painters.M = FOLDER, M                   # its helpers read this aircraft's files
PLY = 0.02                                      # the propeller's plies, in metres
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
SKIN, WOOD, ENGINE, BOSS = M + 'albatros_ciii_f', M + 'wood2', M + 'mercedes160', M + 'avici_1'
SOURCES = {SKIN: 'albatros_ciii_F.png', WOOD: 'wood2.png', ENGINE: 'Mercedes160.png'}
CAST, BLUED, RUBBER, SPRUCE = 'aircraft/common/casting', 'aircraft/common/gunsteel', 'aircraft/common/rubber', 'aircraft/common/spruce'
PAINT, MANIFOLD = M + 'greygreen', M + 'manifold'
RODS = {'LG-rigging', 'wingwires', 'tailskidstruts', 'WheelStruts', 'axle'}
AXLE = (2.38, -1.23)                            # the wheels' axle: toward the nose, and up
COVER = 0.32                                    # a wheel's cover reaches this far from the axle; the tyre lies beyond
WIRE = 0.008                                    # a wire is thinner than this, in metres
# The grey-green of Albatros's painted steel and its wheel covers, as the D.Va's (aircraft/albatros-d5/finishes.py)
# has it, but paler: the Albatros C.I at Kraków (photos/albatros-c3/c1-krakow-mlp-bok.jpg, c1-krakow-museum-2025.jpg)
# has its undercarriage, cabane and tail fittings in a light sage, and a darker coat reads black on a strut in shade.
GREYGREEN = (106.0, 116.0, 98.0)
# each material of this aircraft's own: roughness and specularity. surfaces/albatros-c3.py holds the same.
FINISH = {'greygreen': (1.0, 3.0), 'manifold': (1.0, 1.5), 'propeller': (0.75, 3.0)}
painters.FINISH = dict(painters.FINISH, **FINISH)
# what each one's shine is multiplied by, to make its specularmap's reflectance (acpainters.write_scaled)
painters.GAIN = dict(painters.GAIN, **{'greygreen': 1.5, 'manifold': 1.0, 'propeller': 1.25})


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


def parts_at():
    """For each skin, the source's parts that have a corner at each of its texture coordinates, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'albatros-c3.py'))
    recipe.DROPS = [r'/propfast$']              # every part, those that this script has already taken too
    out = {}
    for material, source in SOURCES.items():
        at = out[material] = collections.defaultdict(set)
        for path, tris in acsurfaces.source_objects(recipe, source).items():
            for tri in tris:
                for u, v in tri:
                    at[texel(u, v)].add(path.split('/')[-1])
    return out


def parts_of(at, uv):
    """The parts that every corner of a face may belong to."""
    found = []
    for u, v in uv:
        x, y = texel(u, v)
        here = set()
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            here |= at.get((x + dx, y + dy), set())
        found.append(here)
    return set.intersection(*found) if found else set()


def kind(material, parts, p, file):
    """What a face is, from its material, its source's parts and its file: None for what stays."""
    if material == BOSS:
        return 'boss'
    if material == SKIN:
        if file == 'wheels.obj' or parts & {'leftwheel', 'rightwheel'}:
            return 'wheel'
        if parts == {'tailskid'}:
            return 'skid'
        if parts and parts <= RODS:
            return 'rods'
    elif material == WOOD:
        if parts & {'leftinterplanes', 'rightinterplanes'} and abs(p[:, ACROSS].mean()) > 1.5:
            return 'struts'
    elif material == ENGINE:
        if file == 'propeller.obj':
            return 'propeller'
        if file == 'propeller-hub.obj':
            return 'boss'
        if 'exhaust' in parts:
            return 'exhaust'
        if 'radiatorpipe' in parts:
            return 'pipe'
    return None


# ---- laying each kind

def lay_rods(places):
    """The wires on gun steel; the legs, the axle and the skid's frame on the paint."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        some = [places[i] for i in part]
        c = np.concatenate(some)
        extent = np.ptp((c - c.mean(0)) @ np.linalg.svd(c - c.mean(0), full_matrices=False)[2].T, axis=0)
        for i, laid in zip(part, painters.lay_tile(some, BLUED if extent[1] < WIRE else PAINT)):
            out[i] = laid
    return out


def lay_wheel(places):
    """A wheel: its cover, within COVER of the axle, on the paint, flat across the wheel; its tyre on rubber."""
    out, tyre = [None] * len(places), []
    for i, p in enumerate(places):
        if np.hypot(p[:, X] - AXLE[0], p[:, UP] - AXLE[1]).max() < COVER:
            out[i] = (PAINT, [((q[X] - AXLE[0]) / 0.25, (q[UP] - AXLE[1]) / 0.25) for q in p])
        else:
            tyre.append(i)
    for i, laid in zip(tyre, painters.lay_tile([places[i] for i in tyre], RUBBER)):
        out[i] = laid
    return out


def lay_propeller(places, uvs):
    """The propeller keeps its texture coordinates, spread over a picture of its own."""
    uv = np.concatenate(uvs)
    low, span = uv.min(0), np.ptp(uv, axis=0)
    return [(M + 'propeller', list(map(tuple, 0.02 + 0.96 * (one - low) / span))) for one in uvs]


# ---- this aircraft's own materials

def greygreen():
    """The grey-green paint, a tile a quarter of a metre square: an even coat, faintly clouded, with a satin sheen and
    no relief."""
    size = 256
    broad, soft = noise((size, size), 30, 1916), noise((size, size), 3.0, 1917)
    tone = 1 + 0.02 * broad + 0.008 * soft
    painters.write_scaled(FOLDER, M, 'greygreen', np.array(GREYGREEN) * tone[..., None], np.zeros((size, size)),
                   np.dstack((96 * (1 + 0.02 * broad),) * 3), 150, FINISH['greygreen'])


def manifold():
    """The exhaust's burnt steel, a tile: one even brown-black with a faint fine noise, dull."""
    size = 256
    fine, broad = noise((size, size), 1.5, 1918), noise((size, size), 40, 1919)
    colour = np.array((46.0, 37.0, 31.0)) * (1 + 0.03 * fine + 0.04 * broad)[..., None]
    painters.write_scaled(FOLDER, M, 'manifold', colour, 0.10 * fine, np.dstack((40 * (1 + 0.05 * broad),) * 3), 70,
                   FINISH['manifold'])


def propeller(paths):
    """Paints the propeller's texture: each file's faces lie about its hub, the airscrew's axis along x. It is this
    aircraft's own painter, in walnut and ash by turns: the AEG G.IV's, which it once borrowed, now paints the one
    warm brown of the survivor in Ottawa."""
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
    t = pos[..., X] / PLY + 0.06 * figure
    k, f = np.floor(t), t - np.floor(t)
    edge = np.minimum(f, 1 - f)
    walnut, ash = np.array((27.0, 17.0, 11.0)), np.array((36.0, 24.0, 14.0))
    colour = np.where((k % 2 == 0)[..., None], walnut, ash) * (1 + 0.07 * rings + 0.03 * fibres + 0.06 * figure)[..., None]
    glue = np.clip(1 - edge / 0.06, 0, 1)
    colour *= (1 - 0.2 * glue)[..., None]
    shine = 64 * (1 + 0.05 * figure)
    gloss = 205 + 6 * figure
    height = 0.05 * fibres + 0.08 * rings
    # the boss's plates, fore and aft: steel, eight bolts on a circle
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
    ring = plate & (np.abs(radius - 0.094) < 0.003)
    colour[ring] *= 0.6
    painters.write_scaled(FOLDER, M, 'propeller', colour, height, np.dstack((shine,) * 3), gloss, FINISH['propeller'])


def varnish():
    """The propeller's wood, lighter than propeller() paints it. The boss's steel is
    left."""
    path = os.path.join(FOLDER, 'propeller.jpg')
    a = np.asarray(Image.open(path).convert('RGB'), float)
    wood = (a[..., 0] > 1.25 * a[..., 2])[..., None]
    Image.fromarray(np.clip(np.where(wood, a * (2.1, 2.0, 1.8), a), 0, 255).astype(np.uint8)).save(path, quality=92)


# ---- moving the faces

def move(path, ats):
    """Moves one file's faces to the materials that their kinds take; counts them by kind."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    kinds, material, file = collections.defaultdict(list), None, os.path.basename(path)
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material in (SKIN, WOOD, ENGINE, BOSS):
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            what = kind(material, parts_of(ats[material], uv) if material in ats else set(), p, file)
            if what:
                kinds[what].append((k, corners, p, uv))
    if not kinds:
        return {}
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        places, uvs = [f[2] for f in faces], [f[3] for f in faces]
        laid = {'rods': lay_rods, 'wheel': lay_wheel,
                'struts': lambda q: painters.lay_tile(q, PAINT),
                'skid': lambda q: painters.lay_tile(q, SPRUCE, 1.6),
                'exhaust': lambda q: painters.lay_tile(q, MANIFOLD),
                'pipe': lambda q: painters.lay_tile(q, CAST),
                'boss': lambda q: painters.lay_tile(q, BLUED),
                'propeller': lambda q: lay_propeller(q, uvs)}[what](places)
        for (k, corners, _, _), (target, uv) in zip(faces, laid):
            for c, one in zip(corners, uv):
                fresh.append('vt %.5f %.5f' % tuple(one))
                c[1] = str(len(vt) + len(fresh))
            groups[target].append('f ' + ' '.join('/'.join(c) for c in corners))
            gone.add(k)
    kept = [l for k, l in enumerate(body) if k not in gone]
    kept = [l for i, l in enumerate(kept)                       # no group is left empty
            if not (l.startswith('usemtl ') and materials.emptied(kept, i))]
    while kept and not kept[-1]:
        kept.pop()
    rewood.write_obj(path, kept, rest, len(vt), fresh, {to: groups[to] for to in sorted(groups)})
    return {what: len(faces) for what, faces in kinds.items()}


def main():
    paths = sorted(p for p in glob.glob(os.path.join(FOLDER, '*.obj'))
                   if os.path.basename(p) not in ('observer-gun.obj', 'observer-post.obj'))
    ats = parts_at()
    total = collections.Counter()
    for path in paths:
        total.update(move(path, ats))
    greygreen()
    manifold()
    # varnish() lightens the picture that propeller() has just painted: were it not painted anew, a second run would
    # lighten the last run's picture again
    picture = os.path.join(FOLDER, 'propeller.jpg')
    before = os.stat(picture).st_mtime_ns if os.path.exists(picture) else None
    propeller([os.path.join(FOLDER, 'propeller.obj')])
    if not os.path.exists(picture) or os.stat(picture).st_mtime_ns == before:
        raise SystemExit("finishes.py: the propeller's picture was not painted, so it is not varnished")
    varnish()
    for file in glob.glob(os.path.join(FOLDER, 'avici_1*')):            # the boss's plate's sheet, which nothing wears
        os.remove(file)
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
