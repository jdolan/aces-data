#!/usr/bin/env python3
"""
Gives the parts of the Fokker E.III that are not fabric materials of their own, in the shipped OBJs. Its conversion
drew them all from corners of the airframe's skin, a few texels each, and the engine from a sheet 256 texels square:
the cowling read as lichen, the tubes as camouflage, the pushrods as white sticks.

- the cowling, the nose's panels and the deck under the gun: cowl, Fokker's dragged finish on bare aluminium, a
  tile of this aircraft's own wrapped about the engine's axis: curved strokes of a brush, a hand long, laid over one
  another, each of which shines by the way that it runs. Nothing is drawn from a photograph;
- the undercarriage's and the cabane's tubes, the lifting handles, the rudder's post and the tail skid's frame: the
  shared casting, a dark grey that takes the light as painted steel tube does;
- the wires: the shared gun steel;
- the tyres: the shared rubber; the wheels' covers: linen, a small tile of this aircraft's own, plain doped fabric;
- the tail skid: the shared spruce, its grain along it;
- the propeller: propeller, a picture from where each texel is on the blade, as the AEG G.IV's is (its plies and
  its boss's plate, by aircraft/aeg-g4/metals.py);
- the Oberursel: its cylinders and fins on the shared engine metal, its crankcase, pushrods and plugs on the casting's
  grey (the shared bright steel reads white on a rod), its tappets on brass, and its rockers, valve cages and the
  airscrew's boss on gun steel.

    finishes.py

Which part a face of the skin is of is read from the source model, by the texture coordinates of its corners. Run with
Python's -I, after the conversion, acleather.py and acborrow.py; needs numpy, scipy and Pillow, and the sources
(ACES_SOURCES). Run it again and only the textures are written, the same.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces, rewood
from acmaps import noise, write_material
from PIL import Image, ImageDraw
from scipy import ndimage

spec = importlib.util.spec_from_file_location('aeg_metals', os.path.join(SCRIPTS, 'aircraft', 'aeg-g4', 'metals.py'))
aeg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aeg)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'fokker-e3'))
M = 'aircraft/fokker-e3/'
aeg.FOLDER, aeg.M = FOLDER, M                   # its propeller's picture, written here
SKIN, ENGINE = M + 'texture', M + 'oberursel-ui'
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
ALUMINIUM, CAST, BLUED, STEEL = 'materials/aluminium', 'materials/casting', 'materials/gunsteel', 'materials/steel'
BRASS, RUBBER, IRON, SPRUCE = 'materials/brass', 'materials/rubber', 'materials/engine', 'woods/spruce'
AXIS = 0.141                                    # the engine's axis, above the OBJ's origin
TURNED = 0.5                                    # metres to one repeat of the cowl's dragged aluminium
ROUND = 6 * TURNED / (2 * np.pi)                # the radius that it is wrapped at: six repeats about the nose
# the cowl's finish: roughness, hardness, specularity. A dark base, a hard broad highlight, as the Camel's nose has.
COWL = (0.5, 2.0, 2.5)
COVER = 0.236                                   # a wheel's cover reaches this far from its axle; the tyre lies beyond
# the linen's finish, as the skin's fabric is drawn: roughness, hardness, specularity
LINEN = (1.0, 1.0, 1.5)
TUBES = {'structure', 'axeD', 'axeG', 'patte', 'trous'}     # parts that share one corner of the skin


def parts_at():
    """The source's parts that have a corner at each texture coordinate of the skin, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'fokker-e3.py'))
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


def kind(parts, p, uv):
    """What a face of the skin is, from its source's parts and where it lies: None for fabric."""
    middle = p.mean(0)
    if 'capot' in parts:
        return 'nose'
    if parts & TUBES:
        return 'nose' if middle[X] > 2.8 else 'tail' if middle[X] < -2.0 else 'tubes'
    if parts == {'poignees'}:
        return 'tubes'
    if 'cables' in parts:
        return 'wires'
    if parts & {'roueD', 'roueG'}:
        return 'wheel'
    if 'helice' in parts:
        return 'propeller'
    return None


# ---- laying each kind

def lay_nose(places):
    """The cowling, the panels and the deck: wrapped about the engine's axis, at one radius, so that the aluminium's
    brushing runs aft unbroken from panel to panel; what faces ahead or aft, flat."""
    out = []
    for p in places:
        if abs(aeg.facing(p)[X]) > 0.7:
            out.append(('cowl', [(q[UP] / TURNED, q[ACROSS] / TURNED) for q in p]))
            continue
        phi = np.arctan2(p[:, ACROSS], p[:, UP] - AXIS)
        if np.ptp(phi) > np.pi:
            phi[phi < 0] += 2 * np.pi
        out.append(('cowl', list(zip(p[:, X] / TURNED, phi * ROUND / TURNED))))
    return out


def lay_tail(places):
    """The tail skid, the long piece on the centre line, on spruce; its frame on the tubes' grey."""
    out = [None] * len(places)
    for part in aeg.pieces(places):
        some = [places[i] for i in part]
        size = np.ptp(np.concatenate(some), axis=0)
        wood = size[ACROSS] < 0.06 and size[X] > 0.5
        for i, laid in zip(part, aeg.lay_tile(some, SPRUCE if wood else CAST)):
            out[i] = laid
    return out


def lay_wheel(places):
    """A wheel: its cover, within COVER of the axle, on linen, flat across the wheel; its tyre on rubber."""
    points = np.concatenate(places)
    axle = (points.min(0) + points.max(0)) / 2
    out = [None] * len(places)
    tyre = []
    for i, p in enumerate(places):
        if np.hypot(p[:, X] - axle[X], p[:, UP] - axle[UP]).max() < COVER:
            out[i] = ('linen', [((q[X] - axle[X]) / 0.5 + 0.5, (q[UP] - axle[UP]) / 0.5 + 0.5) for q in p])
        else:
            tyre.append(i)
    for i, laid in zip(tyre, aeg.lay_tile([places[i] for i in tyre], RUBBER)):
        out[i] = laid
    return out


def lay_propeller(places, uvs):
    """The propeller keeps its texture coordinates, spread over a picture of its own."""
    uv = np.concatenate(uvs)
    low, span = uv.min(0), np.ptp(uv, axis=0)
    return [('propeller', list(map(tuple, 0.02 + 0.96 * (one - low) / span))) for one in uvs]


def lay_engine(places, uvs):
    """The Oberursel, by its pieces: the crankcase with the airscrew's boss, the nine cylinders and their fins, and
    on each a pushrod with its tappet and rocker, a valve cage and a plug."""
    out = [None] * len(places)
    for part in aeg.pieces(places):
        for i in part:
            p, uv = places[i], np.mean(uvs[i], axis=0)
            reach = np.hypot(p[:, UP], p[:, ACROSS])
            if len(part) == 1408:                               # the crankcase; the boss is the sheet's black
                to = BLUED if uv[0] < 0.3 and reach.max() < 0.075 else CAST
            elif len(part) == 432:                              # a pushrod: tappet, rod and rocker
                to = BRASS if uv[0] < 0.3 else CAST if uv[1] < 0.15 else BLUED
            elif len(part) == 352:                              # a plug
                to = CAST
            elif len(part) == 272:                              # a valve cage
                to = BLUED
            else:                                               # a cylinder or one of its fins
                to = IRON
            out[i] = (to, aeg.box(p, aeg.tile_of(to)))
    return out


def cowl():
    """Fokker's dragged aluminium, a tile half a metre square that repeats: some 420 strokes of a brush, each 8 to
    12 cm long and 2 to 3 cm wide and curved as an S, laid over one another at every angle, as the reproduction 246/16
    and the display replica show them (surfaces/fokker-e3.py names the photographs). The metal's colour changes little:
    a stroke lives mostly in the shine. Its scratches run along it, so it flashes where it runs across the light, by
    its direction, in lanes as the brush's wires left them, with a narrow bright line along its edge."""
    size, ss = 1024, 2
    rng = np.random.default_rng(1915)
    big = size * ss
    scale = big / TURNED                                            # texels to a metre, as drawn
    tone = Image.new('L', (big, big), 128)
    draw = ImageDraw.Draw(tone)
    for _ in range(420):
        length, width = rng.uniform(0.08, 0.12) * scale, rng.uniform(0.02, 0.03) * scale
        steps = 24
        along = np.linspace(0, 1, steps + 1)
        bend = rng.uniform(1.6, 3.0) * rng.choice((-1, 1))          # how far each half of the S turns, in radians
        heading = rng.uniform(0, 2 * np.pi) + bend * (1 - np.cos(2 * np.pi * along)) / (2 * np.pi) * np.pi \
            * np.where(along < 0.5, 1, -1) * 0.5
        step = length / steps
        points = np.cumsum(np.stack([np.cos(heading), np.sin(heading)], 1) * step, 0)
        points += rng.uniform(0, big, 2) - points.mean(0)
        normal = np.stack([-np.sin(heading), np.cos(heading)], 1)
        lanes = 7
        jitter = rng.uniform(-22, 22, lanes)
        shifts = [(dx, dy) for dx in (-big, 0, big) for dy in (-big, 0, big)
                  if points[:, 0].min() + dx < big + width and points[:, 0].max() + dx > -width
                  and points[:, 1].min() + dy < big + width and points[:, 1].max() + dy > -width]
        for dx, dy in shifts:                                       # so that the tile repeats
            line = [(q[0] + dx, q[1] + dy) for q in points]
            draw.line(line, fill=250, width=int(round(width)), joint='curve')        # the bright edge
            inner = width - 0.003 * scale
            for lane in range(lanes):
                off = (lane + 0.5) / lanes - 0.5
                for i in range(steps):
                    level = 128 + 78 * np.cos(2 * (heading[i] - 0.6)) + jitter[lane]
                    a, c = points[i] + normal[i] * off * inner, points[i + 1] + normal[i + 1] * off * inner
                    draw.line([(a[0] + dx, a[1] + dy), (c[0] + dx, c[1] + dy)], fill=int(np.clip(level, 20, 228)),
                              width=int(np.ceil(inner / lanes)) + 1)
    t = np.asarray(tone.resize((size, size), Image.BOX), float) / 128 - 1       # -0.85 to 0.95
    t = ndimage.gaussian_filter(t, 0.6, mode='wrap')
    broad = noise((size, size), 80, 1917)
    colour = np.array((92.0, 95.0, 98.0)) * (1 + 0.11 * t + 0.03 * broad)[..., None]
    shine = np.clip(104 * (1 + 0.6 * t + 0.04 * broad), 20, 235)
    write_material(FOLDER, M, 'cowl', colour, 0.22 * ndimage.gaussian_filter(t, 1.5, mode='wrap'),
                   np.dstack((shine, shine, shine * 1.03)), 196 + 14 * t, COWL)


def varnish():
    """The propeller's wood, lighter: aeg.propeller() paints the AEG's dark walnut and ash, and the Eindeckers'
    airscrews in the photographs are a varnished orange-brown, two woods by turns. The boss's steel is left."""
    path = os.path.join(FOLDER, 'propeller.jpg')
    a = np.asarray(Image.open(path).convert('RGB'), float)
    wood = (a[..., 0] > 1.25 * a[..., 2])[..., None]
    Image.fromarray(np.clip(np.where(wood, a * (3.5, 2.9, 2.1), a), 0, 255).astype(np.uint8)).save(
        path, quality=92)


def linen():
    """The wheel covers' doped linen, 50 cm across: the skin's fabric, plain, with a faint weave and a little dust
    toward the rim."""
    size = 512
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size - 0.5
    radius = np.hypot(x, y) / 0.5
    broad, weave = noise((size, size), 40, 1915), noise((size, size), 0.8, 1916)
    tone = 1 + 0.03 * broad + 0.012 * weave - 0.04 * np.clip((radius - 0.6) / 0.4, 0, 1) ** 2
    colour = np.array((204.0, 190.0, 160.0)) * tone[..., None]
    write_material(FOLDER, M, 'linen', colour, 0.06 * weave, np.full((size, size, 3), 28.0), 60, LINEN)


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
        elif line.startswith('f ') and material in (SKIN, ENGINE):
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            what = 'engine' if material == ENGINE else kind(parts_of(at, uv), p, uv)
            if what:
                kinds[what].append((k, corners, p, uv))
    if not kinds:
        return {}
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        places, uvs = [f[2] for f in faces], [f[3] for f in faces]
        laid = {'nose': lay_nose, 'tail': lay_tail, 'wheel': lay_wheel,
                'tubes': lambda q: aeg.lay_tile(q, CAST), 'wires': lambda q: aeg.lay_tile(q, BLUED),
                'propeller': lambda q: lay_propeller(q, uvs), 'engine': lambda q: lay_engine(q, uvs)}[what](places)
        for (k, corners, _, _), (target, uv) in zip(faces, laid):
            for c, one in zip(corners, uv):
                fresh.append('vt %.5f %.5f' % tuple(one))
                c[1] = str(len(vt) + len(fresh))
            groups[target if '/' in target else M + target].append('f ' + ' '.join('/'.join(c) for c in corners))
            gone.add(k)
    kept = [l for k, l in enumerate(body) if k not in gone]
    kept = [l for i, l in enumerate(kept)                        # no group is left empty
            if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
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
    linen()
    aeg.propeller([os.path.join(FOLDER, 'propeller.obj')])
    varnish()
    for file in glob.glob(os.path.join(FOLDER, 'oberursel-ui*')):          # the engine's sheet, which nothing wears
        if not any(ENGINE in open(p).read() for p in paths):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
