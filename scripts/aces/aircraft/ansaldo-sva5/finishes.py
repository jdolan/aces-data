#!/usr/bin/env python3
"""
Gives the parts of the Ansaldo SVA.5 that are neither plywood nor fabric materials of their own, in the shipped OBJs.
Its conversion drew them all from corners of the airframe's one sheet: the struts read as black slabs that fade to
brown, the exhausts as logs, the nose as a smear of soot and the wheel covers as stained plaster.

What each is follows the SVA.9 at Volandia and the SVA.5s at Vigna di Valle and Trento (surfaces/ansaldo-sva5.py
names the photographs):

- the Warren truss of struts, the cabane, the undercarriage and its axle: the shared black enamel, on steel tube;
- the wires: the shared gun steel;
- the cups where the struts enter the fuselage, the windscreen's frame and the tank and pipes under the upper wing:
  the shared casting's grey;
- the exhaust stubs: exhaust, a burnt steel of this aircraft's own, plain;
- the engine's panels at the nose: cowl, bare aluminium sheet, dull, with no relief, wrapped about the nose;
- the radiator's face: the shared radiator core; its filler: the shared brass;
- the louvres, which the model makes as slats that stand on the panels: louvre, the panels' aluminium pressed up
  toward its aft edge, where the slot is dark;
- the cockpit's rim, which wore a checkered corner of the sheet: leather, a plain dark brown;
- the tyres: the shared rubber; the wheels' covers: disc, plain cream doped linen;
- the tail skid: the shared spruce, its grain along it;
- the propeller: propeller, a picture from where each texel is on the blade, painted here, in the
  red-brown of varnished mahogany; its boss: the casting's grey.

    finishes.py

Which part a face of the skin is of is read from the source model, by the texture coordinates of its corners
(as aircraft/fokker-e3/finishes.py does). Run with Python's -I, after the conversion; needs numpy, scipy and Pillow,
and the sources (ACES_SOURCES). Run it again and only the textures are written, the same.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces, rewood
from acmaps import noise, write_material
from PIL import Image

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'ansaldo-sva5'))
M = 'aircraft/ansaldo-sva5/'
painters.FOLDER, painters.M = FOLDER, M                   # its propeller's picture, written here
SKIN = M + 'texture'
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
CAST, BLUED, ENAMEL = 'aircraft/common/casting', 'aircraft/common/gunsteel', 'aircraft/common/enamel'
BRASS, RUBBER, CORE, SPRUCE = 'aircraft/common/brass', 'aircraft/common/rubber', 'aircraft/common/radiator', 'aircraft/common/spruce'
SHEET = 0.5                                     # metres to one repeat of the cowl's aluminium
ROUND = 5 * SHEET / (2 * np.pi)                 # the radius that it is wrapped at: five repeats about the nose
AXIS = 0.1                                      # the nose's middle, above the OBJ's origin
COVER = 0.262                                   # a wheel's cover reaches this far from its axle; the tyre lies beyond
# roughness and specularity
COWL = (1.0, 2.5)                          # a dark base and a hard broad highlight, as the Camel's nose has
LINEN = (1.0, 1.5)
BURNT = (0.5, 2.0)
# the engine's panels and the radiator's face, as the source's sheet paints them, in its texels (of 2048, from the top)
PANELS = ((255, 128, 776, 241), (1230, 437, 1751, 551))
FACE = (1536, 1533, 1794, 1797)
CABLES = 'cable'


def parts_at():
    """The source's parts that have a corner at each texture coordinate of the skin, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'ansaldo-sva5.py'))
    recipe.DROPS = recipe.DROPS[:2]                 # the recipe drops what this script moves: here they are wanted
    at = collections.defaultdict(set)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        for tri in tris:
            for u, v in tri:
                at[texel(u, v)].add(path.split('/')[-1])
    return at


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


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


def within(uv, rect):
    """Whether a face's texture coordinates lie in a rectangle of the sheet's texels."""
    x, y = (uv[:, 0] % 1) * 2048, (1 - uv[:, 1] % 1) * 2048
    return (x.min() >= rect[0] - 2 and x.max() <= rect[2] + 2 and y.min() >= rect[1] - 2 and y.max() <= rect[3] + 2)


def kind(parts, p, uv):
    """What a face of the skin is, from its source's parts and where it lies: None for plywood and fabric."""
    middle = p.mean(0)
    if any(name.startswith(CABLES) for name in parts):
        return 'wires'
    if parts & {'structure', 'axe'}:
        return 'tubes'
    if parts & {'attaches', 'tourvitres', 'oil', 'bol'}:
        return 'fittings'
    if 'echappes' in parts:
        return 'exhaust'
    if 'oil.001' in parts:
        return 'filler'
    if parts & {'roueD', 'roueG'}:
        return 'wheel'
    if 'helice' in parts:
        return 'propeller'
    if 'pate' in parts:
        return 'skid'
    if parts == {'trous'} and middle[X] > 2.8:
        return 'slots'
    if 'bord' in parts:
        return 'rim'
    if 'fuselage' in parts:
        if within(uv, FACE):
            return 'core'
        if any(within(uv, r) for r in PANELS):
            return 'nose'
    return None


# ---- laying each kind

def lay_nose(places):
    """The engine's panels: wrapped about the nose's length, at one radius, so that the sheet runs aft unbroken from
    panel to panel; what faces ahead or aft, flat."""
    out = []
    for p in places:
        if abs(painters.facing(p)[X]) > 0.7:
            out.append(('cowl', [(q[UP] / SHEET, q[ACROSS] / SHEET) for q in p]))
            continue
        phi = np.arctan2(p[:, ACROSS], p[:, UP] - AXIS)
        if np.ptp(phi) > np.pi:
            phi[phi < 0] += 2 * np.pi
        out.append(('cowl', list(zip(p[:, X] / SHEET, phi * ROUND / SHEET))))
    return out


def lay_core(places):
    """The radiator's face, flat across the nose."""
    tile = painters.tile_of(CORE)
    return [(CORE, [(q[ACROSS] / tile[0], q[UP] / tile[1]) for q in p]) for p in places]


def lay_louvres(places):
    """The louvres. The model makes each as a thin slat that is hinged on the panel at its forward edge and stands
    off aft, so the gap under it opens aft. The slat's forward side is the panel's aluminium, from the hinge (the
    top of the picture) to its lip; its aft side and its ends are the dark of the opening."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        points = np.concatenate([places[i] for i in part])
        middle, fore, aft = points.mean(axis=0), points[:, X].max(), points[:, X].min()
        long_ = int(np.argmax(np.ptp(points[:, (UP, ACROSS)], axis=0))) + 1
        for i in part:
            p = places[i]
            off = p.mean(axis=0) - middle
            if np.ptp(p[:, long_]) > 1e-4 and off[X] < 0:          # the forward side: the slab leans aft of its hinge
                v = 0.03 + 0.37 * (fore - p[:, X]) / max(fore - aft, 1e-6)
            else:
                v = np.full(len(p), 0.7)
            out[i] = ('louvre', list(zip(p[:, long_] / 0.25, v)))
    return out


def lay_wheel(places):
    """The wheels: each one's cover, within COVER of its axle, on linen, flat across the wheel; its tyre on rubber."""
    points = np.concatenate(places)
    axle = (points.min(0) + points.max(0)) / 2
    out = [None] * len(places)
    tyre = []
    for i, p in enumerate(places):
        if np.hypot(p[:, X] - axle[X], p[:, UP] - axle[UP]).max() < COVER:
            out[i] = ('disc', [((q[X] - axle[X]) / 0.6 + 0.5, (q[UP] - axle[UP]) / 0.6 + 0.5) for q in p])
        else:
            tyre.append(i)
    for i, laid in zip(tyre, painters.lay_tile([places[i] for i in tyre], RUBBER)):
        out[i] = laid
    return out


def lay_propeller(places, uvs):
    """The propeller keeps its texture coordinates, spread over a picture of its own."""
    uv = np.concatenate(uvs)
    low, span = uv.min(0), np.ptp(uv, axis=0)
    return [('propeller', list(map(tuple, 0.02 + 0.96 * (one - low) / span))) for one in uvs]


# ---- this aircraft's own pictures

def cowl():
    """Bare aluminium sheet, half a metre square: dull, a shade of clouding and of brushing along the nose, and no
    relief at all, so that no face turns the light from its neighbour."""
    size = 512
    brushed, broad = noise((size, size), (1.2, 30), 1917), noise((size, size), 80, 1918)
    colour = np.array((88.0, 90.0, 92.0)) * (1 + 0.02 * brushed + 0.03 * broad)[..., None]
    shine = 84 * (1 + 0.04 * brushed + 0.04 * broad)
    # the shine is a reflectance (carries the finish's old gain of 2)
    write_material(FOLDER, M, 'cowl', colour, np.zeros((size, size)), (np.dstack((shine, shine, shine * 1.02))) * 0.798,
                   180 + 6 * broad, COWL)


def exhaust():
    """The exhaust stubs' burnt steel, a small tile: one even dark brown-grey with a faint fine grain, as a tile that
    repeats about a pipe must be."""
    size = 256
    fine = noise((size, size), 1.5, 1919)
    colour = np.array((46.0, 40.0, 36.0)) * (1 + 0.03 * fine)[..., None]
    # the shine is a reflectance (carries the finish's old gain of 1.5)
    write_material(FOLDER, M, 'exhaust', colour, 0.04 * fine, np.full((size, size, 3), 43.5), 120, BURNT)


def louvre():
    """A louvre, across it: the panel's aluminium rising from its forward edge to a pressed lip, then the slot,
    dark, under the lip's aft edge. It is the same all along the slat."""
    w, h = 32, 128
    t = ((np.arange(h) + 0.5) / h)[:, None] * np.ones((1, w))        # 0 at the forward edge, 1 at the aft
    slot = (t > 0.45) & (t < 0.94)
    rise = np.where(t <= 0.45, 7.0 * (t / 0.45) ** 1.5, np.where(slot, 0.0, 1.0))
    colour = np.where(slot[..., None], np.array((15.0, 15.0, 16.0)), np.array((88.0, 90.0, 92.0)) * (0.92 + 0.12 * t)[..., None])
    shine = np.where(slot, 8.0, 84.0)
    for flip, name in ((False, 'louvre'),):
        # the shine is a reflectance (carries the finish's old gain of 2)
        write_material(FOLDER, M, name, colour, rise, np.dstack((shine * 1.299,) * 3), np.where(slot, 40, 180), (1.0, 2.5))


def leather():
    """The cockpit rim's leather, a small tile: dark brown, a soft grain, hardly a shine."""
    size = 256
    grain, broad = noise((size, size), 2.5, 1921), noise((size, size), 40, 1922)
    colour = np.array((52.0, 33.0, 22.0)) * (1 + 0.05 * grain + 0.05 * broad)[..., None]
    # the shine is a reflectance
    write_material(FOLDER, M, 'leather', colour, 0.25 * grain, np.full((size, size, 3), 27.9), 110, (1.0, 1.5))


def disc():
    """The wheel covers' doped linen, 60 cm across: cream, plain, with a faint weave, a little dust toward the rim
    and the axle's cap at its middle."""
    size = 512
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size - 0.5
    radius = np.hypot(x, y) / 0.5
    broad, weave = noise((size, size), 40, 1915), noise((size, size), 0.8, 1916)
    tone = 1 + 0.03 * broad + 0.012 * weave - 0.05 * np.clip((radius - 0.6) / 0.3, 0, 1) ** 2
    colour = np.array((196.0, 182.0, 140.0)) * tone[..., None]
    # the shine is a reflectance
    write_material(FOLDER, M, 'disc', colour, 0.06 * weave, np.full((size, size, 3), 33.6), 60, LINEN)


def propeller(paths):
    """Paints the propeller's texture: each file's faces lie about its hub, the airscrew's axis along x. It is this
    aircraft's own painter, as the AEG's was when the SVA.5 took it: plies of walnut and ash, which varnish() then
    brings to one red-brown. The AEG's own has since gone to other woods."""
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
    t = pos[..., X] / painters.PLY + 0.06 * figure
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
    # the shine is a reflectance (carries the finish's old gain of 1.25)
    write_material(FOLDER, M, 'propeller', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims(1.25 * (8 / ((1 + 3 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, (0.75, 3.0))


def varnish():
    """The propeller's wood, in the red-brown of the Volandia SVA.9's varnished airscrew: propeller() paints
    dark walnut and ash, ply by ply, and here the plies are nearly one colour. The boss's steel is left."""
    path = os.path.join(FOLDER, 'propeller.jpg')
    a = np.asarray(Image.open(path).convert('RGB'), float)
    wood = a[..., 0] > 1.25 * a[..., 2]
    grey = a.mean(2) / 21.0                                         # the wood's tone, about 1
    grey = 1 + 0.45 * (grey - grey[wood].mean())                    # the plies closer together
    red = np.array((104.0, 52.0, 26.0)) * grey[..., None]
    Image.fromarray(np.clip(np.where(wood[..., None], red, a), 0, 255).astype(np.uint8)).save(path, quality=92)


# ---- moving the faces

def move(path, at):
    """Moves one file's faces to the materials that their kinds take; counts them by kind."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    kinds, material = collections.defaultdict(list), None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == SKIN:
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            what = kind(parts_of(at, uv), p, uv)
            if what == 'wheel':
                what = 'wheel left' if p[:, ACROSS].mean() > 0 else 'wheel right'
            if what:
                kinds[what].append((k, corners, p, uv))
    if not kinds:
        return {}
    tile = lambda to: (lambda q: painters.lay_tile(q, to))
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        places, uvs = [f[2] for f in faces], [f[3] for f in faces]
        laid = {'nose': lay_nose, 'core': lay_core, 'wheel left': lay_wheel, 'wheel right': lay_wheel,
                'tubes': tile(ENAMEL), 'wires': tile(BLUED), 'fittings': tile(CAST), 'exhaust': tile(M + 'exhaust'),
                'filler': tile(BRASS), 'slots': lay_louvres, 'rim': tile(M + 'leather'), 'skid': tile(SPRUCE),
                'propeller': lambda q: lay_propeller(q, uvs)}[what](places)
        for (k, corners, _, _), (target, uv) in zip(faces, laid):
            for c, one in zip(corners, uv):
                fresh.append('vt %.5f %.5f' % tuple(one))
                c[1] = str(len(vt) + len(fresh))
            groups[target if '/' in target else M + target].append('f ' + ' '.join('/'.join(c) for c in corners))
            gone.add(k)
    kept = [l for k, l in enumerate(body) if k not in gone]
    kept = [l for i, l in enumerate(kept)                        # no group is left empty
            if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
    while kept and not kept[-1]:
        kept.pop()
    rewood.write_obj(path, kept, rest, len(vt), fresh, {to: groups[to] for to in sorted(groups)})
    return {what: len(faces) for what, faces in kinds.items()}


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    at = parts_at()
    total = collections.Counter()
    for path in paths:
        total.update(move(path, at))
    cowl()
    louvre()
    leather()
    exhaust()
    disc()
    propeller([os.path.join(FOLDER, 'propeller.obj')])
    varnish()
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
