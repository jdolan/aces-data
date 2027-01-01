#!/usr/bin/env python3
"""
Gives the parts of the Nieuport 11 that are not fabric materials of their own, in the shipped OBJs. Its conversion
drew them all from corners of the airframe's skin: the cowling read as lichen, the cabane's and the undercarriage's
tubes as camouflage, the tyres as the covers' paint, the Lewis as a flat cut-out.

- the cowling: cowl, a dull spun aluminium of this aircraft's own, wrapped about the engine's axis, with no relief
  (a turned slope from face to face flecks a metal's highlight); its inside and its fittings, the shared casting;
- the cabane's and the undercarriage's tubes, the axle, the fittings and the windscreen's frame: tube, a plain grey of
  this aircraft's own, as the bare steel and aluminium tube of the Musee de l'Air's original is
  (photos/nieuport-11: bourget-aerofossile-4.jpg); the shared casting read black on them in the game's light;
- the wires: the shared gun steel;
- the tyres: the shared rubber, all the way round; the covers stay on the skin, where each livery paints them;
- the tail skid: the shared spruce, its grain along it;
- the propeller: propeller, a picture from where each texel is on the blade (its plies and its boss's plate, by
  acpainters.py), then lightened to a varnished walnut;
- the Lewis gun: the shared gun steel, its edges left light and its hollows dark in the vertex colours;
- the Le Rhone: its cylinders and fins on the shared engine metal, its crankcase, rods and plugs on the casting's
  grey (they wore a white patch of the engine's sheet, and read as white sticks), its tappets on brass, and its
  rockers, valve cages and the airscrew's boss on gun steel.

    finishes.py

Which part a face of the skin is of is read from the source model, by the texture coordinates of its corners, as
aircraft/fokker-e3/finishes.py does. Run with Python's -I, after the conversion and rewood.py; needs numpy, scipy and
Pillow, and the sources (ACES_SOURCES). Run it again and only the textures are written, the same.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acgunmetal, acsurfaces, rewood
from acmaps import noise, write_material
from PIL import Image

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'nieuport-11'))
M = 'aircraft/nieuport-11/'
painters.FOLDER, painters.M = FOLDER, M                   # its propeller's picture, written here
painters.FINISH = dict(painters.FINISH, propeller=(0.75, 3.0))
SKIN, ENGINE = M + 'texture', M + 'rhone9c'
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
CAST, BLUED, RUBBER, SPRUCE = 'aircraft/common/casting', 'aircraft/common/gunsteel', 'aircraft/common/rubber', 'aircraft/common/spruce'
BRASS, IRON = 'aircraft/common/brass', 'aircraft/common/engine'
SPUN = 0.5                                      # metres to one repeat of the cowl's aluminium
ROUND = 6 * SPUN / (2 * np.pi)                  # the radius that it is wrapped at: six repeats about the nose
# the cowl's and the tubes' finish: roughness and specularity. Both are bare metal, which mirrors the sky
COWL = (0.5, 2.0)
TUBE = (0.5, 1.5)
WOODS = ((27.0, 17.0, 11.0), (36.0, 24.0, 14.0))     # the airscrew's plies, before varnish() lightens them
AXLE = (2.145, -0.985)                          # the wheels' axle: toward the nose, up
TYRE = 0.215                                    # the cover's rim is within this of the axle; the tyre lies beyond
HUB = 0.09                                      # the hub's cap, within this of the axle
TUBES = {'montants', 'pieds', 'axe', 'tourvitres', 'trous'}


def parts_at():
    """The source's parts that have a corner at each texture coordinate of the skin, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'nieuport-11.py'))
    recipe.DROPS = [d for d in recipe.DROPS if 'capot' not in d]        # the parts that this script takes, too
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


def kind(parts, p):
    """What a face of the skin is, from its source's parts and where it lies: None for what stays on the skin."""
    if parts & {'roueD', 'roueG'} and np.abs(p[:, ACROSS]).min() > 0.69:
        reach = np.hypot(p[:, X] - AXLE[0], p[:, UP] - AXLE[1])
        return 'tyre' if reach.min() > TYRE else 'tubes' if reach.max() < HUB and 'axe' in parts else None
    if 'capot' in parts:
        return 'cowl'
    if parts & TUBES:
        return 'tubes'
    if 'cables' in parts:
        return 'wires'
    if 'structure' in parts:
        return 'skid'
    if 'helice' in parts:
        return 'propeller'
    if 'gun' in parts:
        return 'gun'
    return None


# ---- laying each kind

def lay_cowl(places):
    """The cowling: wrapped about the engine's axis, at one radius, so that the aluminium's spinning runs round it
    unbroken; what faces ahead or aft, flat."""
    points = np.concatenate(places)
    axis = (points[:, UP].min() + points[:, UP].max()) / 2
    out = []
    for p in places:
        if abs(painters.facing(p)[X]) > 0.7:
            out.append(('cowl', [(q[ACROSS] / SPUN, (q[UP] - axis) / SPUN) for q in p]))
            continue
        phi = np.arctan2(p[:, ACROSS], p[:, UP] - axis)
        if np.ptp(phi) > np.pi:
            phi[phi < 0] += 2 * np.pi
        out.append(('cowl', list(zip(phi * ROUND / SPUN, p[:, X] / SPUN))))
    return out


def lay_propeller(places, uvs):
    """The propeller keeps its texture coordinates, spread over a picture of its own."""
    uv = np.concatenate(uvs)
    low, span = uv.min(0), np.ptp(uv, axis=0)
    return [('propeller', list(map(tuple, 0.02 + 0.96 * (one - low) / span))) for one in uvs]


def lay_engine(places, uvs):
    """The Le Rhone, by its pieces, as aircraft/fokker-e3/finishes.py lays the Oberursel that the same hand drew: the
    crankcase with the airscrew's boss, the nine cylinders and their fins, and on each a rod with its tappet and
    rocker, a valve cage and a plug."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        for i in part:
            p, uv = places[i], np.mean(uvs[i], axis=0)
            reach = np.hypot(p[:, UP], p[:, ACROSS])
            if len(part) > 1000:                                # the crankcase; the boss is the sheet's black
                to = BLUED if uv[0] < 0.3 and reach.max() < 0.075 else CAST
            elif len(part) == 432:                              # a rod: tappet, rod and rocker
                to = BRASS if uv[0] < 0.3 else CAST if uv[1] < 0.15 else BLUED
            elif len(part) == 352:                              # a plug
                to = CAST
            elif len(part) == 272:                              # a valve cage
                to = BLUED
            else:                                               # a cylinder or one of its fins
                to = IRON
            out[i] = (to, painters.box(p, painters.tile_of(to)))
    return out


def retube(paths):
    """The airframe's parts that an earlier run laid on the shared casting: to tube, laid as they are. The engine's
    file keeps the casting."""
    moved = 0
    for path in paths:
        if os.path.basename(path) == 'propeller-hub.obj':
            continue
        text = open(path).read()
        if 'usemtl ' + CAST + '\n' in text:
            open(path, 'w').write(text.replace('usemtl ' + CAST + '\n', 'usemtl ' + M + 'tube\n'))
            moved += 1
    return moved


def bare(name):
    """A material of bare metal mirrors the sky: surface "metal", which acmaps.write_material does not write."""
    path = os.path.join(FOLDER, name + '.mat')
    text = open(path).read()
    open(path, 'w').write(text.replace('\n}', '\n\tsurface "metal"\n}'))


def tube():
    """The tubes' grey, a small plain tile: no grain, which would run across some of them, and no relief."""
    size = 128
    broad = noise((size, size), 30, 1918)
    colour = np.array((96.0, 99.0, 100.0)) * (1 + 0.03 * broad)[..., None]
    shine = 60.33 * (1 + 0.04 * broad)                               # its reflectance, sRGB-encoded
    write_material(FOLDER, M, 'tube', colour, np.zeros((size, size)), np.dstack((shine, shine, shine)), 130, TUBE)
    bare('tube')


def cowl():
    """The cowling's aluminium, a tile half a metre square that repeats: spun sheet gone dull, as the photographs of
    the Musee de l'Air's N 556 and of the replicas show it (photos/nieuport-11/sources.md): a soft grey with the
    lathe's faint lines round it (along u) and broad clouding, and no relief at all. Far darker than it looks: the
    viewer's sun is strong."""
    size = 512
    spun = noise((size, size), (1.0, 60), 1916)                     # along u: round the cowl
    broad = noise((size, size), 60, 1917)
    colour = np.array((64.0, 66.0, 67.0)) * (1 + 0.02 * spun + 0.035 * broad)[..., None]
    shine = 93.2 * (1 + 0.05 * spun + 0.05 * broad)                 # its reflectance, sRGB-encoded; relief.py varies it
    write_material(FOLDER, M, 'cowl', colour, np.zeros((size, size)), np.dstack((shine, shine, shine)),
                   150 + 8 * broad, COWL)
    bare('cowl')


def varnish():
    """The propeller's wood, lighter: painters.propeller() paints the dark walnut and ash of WOODS, and the airscrew of the
    Musee de l'Air's original is a golden varnished wood, five or six plies at the hub (photos/nieuport-11:
    bourget-2007-moteur.jpg). The boss's steel is left."""
    path = os.path.join(FOLDER, 'propeller.jpg')
    a = np.asarray(Image.open(path).convert('RGB'), float)
    wood = (a[..., 0] > 1.25 * a[..., 2])[..., None]
    Image.fromarray(np.clip(np.where(wood, a * (4.2, 3.6, 2.0), a), 0, 255).astype(np.uint8)).save(path, quality=92)


def shade_gun(body, faces):
    """The Lewis's vertex colours: its edges left light and its hollows dark, as acgunmetal.py wears a gun."""
    rows = [k for k, l in enumerate(body) if l.startswith('v ')]
    v = np.array([[float(a) for a in body[k].split()[1:4]] for k in rows])
    shade = acgunmetal.wear(v, faces)
    for i in sorted({i for f in faces for i in f}):
        parts = body[rows[i]].split()
        if len(parts) > 4:
            body[rows[i]] = ' '.join(parts[:4] + ['%.4g' % min(float(a) * shade[i], 1.0) for a in parts[4:7]])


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
            what = 'engine' if material == ENGINE else kind(parts_of(at, uv), p)
            if what:
                kinds[what].append((k, corners, p, uv))
    if not kinds:
        return {}
    if 'gun' in kinds:
        shade_gun(body, [[int(c[0]) - 1 for c in f[1]] for f in kinds['gun']])
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        places, uvs = [f[2] for f in faces], [f[3] for f in faces]
        laid = {'cowl': lay_cowl,
                'tubes': lambda q: [(M + 'tube', uv) for _, uv in painters.lay_tile(q, CAST)], 'wires': lambda q: painters.lay_tile(q, BLUED),
                'tyre': lambda q: painters.lay_tile(q, RUBBER), 'skid': lambda q: painters.lay_tile(q, SPRUCE),
                'gun': lambda q: [(BLUED, painters.box(p, painters.tile_of(BLUED))) for p in q],
                'propeller': lambda q: lay_propeller(q, uvs), 'engine': lambda q: lay_engine(q, uvs)}[what](places)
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
    retube(paths)
    tube()
    cowl()
    painters.propeller([os.path.join(FOLDER, 'propeller.obj')], WOODS, glue=0.2)
    varnish()
    if not any(ENGINE in open(p).read() for p in paths):                    # the engine's sheet, which nothing wears
        for file in glob.glob(os.path.join(FOLDER, 'rhone9c*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
