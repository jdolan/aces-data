#!/usr/bin/env python3
"""
Gives the parts of the SPAD VII that are not fabric materials of their own, in the shipped OBJs. Its conversion drew
them all from the airframe's one skin: the Vickers from a strip 400 texels long, the exhausts from a red smear, the
wheels from one disc with its tyre, and the engine's metal panels from the fuselage's side view with the linen.

- the engine's panels, the fuselage forward of BAY, with their louvres and the radiator's shell (trous): cowl. They
  move to texture_cowl, from which cowl.py lays them out on a picture of their own;
- the Vickers and its long blast tube: the shared gun steel, its edges left light and its hollows dark in the vertex
  colours, as acgunmetal.py wears a gun;
- the exhaust pipes: exhaust, a plain tile of this aircraft's own, burnt steel;
- the wires (cables) and the windscreen's frame: the shared gun steel; the axle: the shared casting;
- the undercarriage's legs: legs, a plain tile of the nose's paint;
- the tyres: the shared rubber; the wheels' covers: linen, a tile of this aircraft's own, plain doped fabric;
- the propeller: propeller, a picture from where each texel is on the blade, laminated, painted here,
  and the boss in the radiator's middle: the shared gun steel (the casting's mottle read as stone on it).

    finishes.py

Which part a face of the skin is of is read from the source model, by the texture coordinates of its corners. The
struts' bindings, which rewood.py left on the skin, stay there. Run with Python's -I, after rewood.py, acleather.py
and acborrow.py; needs numpy, scipy and Pillow, and the sources (ACES_SOURCES). Run it again and only the textures are
written, the same.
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

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'spad-s7'))
M = 'aircraft/spad-s7/'
painters.FOLDER, painters.M = FOLDER, M                   # its propeller's picture, written here
SKIN = M + 'texture'
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
CAST, BLUED, RUBBER = 'aircraft/common/casting', 'aircraft/common/gunsteel', 'aircraft/common/rubber'
BAY = 1.62                                      # the fuselage forward of this is the engine's metal panels
COVER = 0.262                                   # a wheel's cover reaches this far from its axle; the tyre lies beyond
LINEN = (1.0, 1.5)                         # the covers' finish: roughness and specularity
EXHAUST = (1.0, 1.5)
PIPE = 0.25                                     # metres to one repeat of the exhaust's tile


def parts_at():
    """The source's parts that have a corner at each texture coordinate of the skin, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'spad-s7.py'))
    recipe.DROPS = [r'^spadvii/(propblur|propdisc)$', r'/HDR[^/]*$']       # every part, those that have left too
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


def kind(parts, p, file):
    """What a face of the skin is, from its source's parts and where it lies: None for what stays on the skin."""
    middle = p.mean(0)
    if file == 'wheels.obj':
        return 'axle' if parts == {'axes'} else 'wheel'
    if parts == {'guns'}:
        return 'gun'
    if parts == {'echappes'}:
        return 'exhaust'
    if parts == {'cables'} or parts == {'tourvitres'}:
        return 'wires'
    if parts == {'helice'}:
        return 'propeller'
    if parts == {'bol'}:
        return 'boss'
    if parts == {'jambes'}:
        return 'legs'
    if parts and parts <= {'fuselage', 'trous'} and middle[X] > BAY:       # a face on texels that both use, too
        return 'cowl'
    return None


# ---- laying each kind

def lay_wheel(places):
    """The wheels: each one's cover, within COVER of the axle, on linen, flat across the wheel; its tyre on rubber."""
    out = [None] * len(places)
    tyre = []
    points = np.concatenate(places)
    axle = (points.min(0) + points.max(0)) / 2
    for i, p in enumerate(places):
        if np.hypot(p[:, X] - axle[X], p[:, UP] - axle[UP]).max() < COVER:
            out[i] = ('linen', [((q[X] - axle[X]) / 0.6 + 0.5, (q[UP] - axle[UP]) / 0.6 + 0.5) for q in p])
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


def linen():
    """The wheel covers' doped linen, 60 cm across: plain, with a faint weave and a little dust toward the rim."""
    size = 512
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size - 0.5
    radius = np.hypot(x, y) / 0.5
    broad, weave = noise((size, size), 40, 1916), noise((size, size), 0.8, 1917)
    tone = 1 + 0.03 * broad + 0.012 * weave - 0.05 * np.clip((radius - 0.55) / 0.4, 0, 1) ** 2
    colour = np.array(COVER_COLOUR) * tone[..., None]
    # the shine is a reflectance
    write_material(FOLDER, M, 'linen', colour, 0.06 * weave, np.full((size, size, 3), 33.6), 60, LINEN)


def exhaust():
    """The exhaust pipes' steel, burnt dark: one even colour with a faint fine noise, as a short tile on a thin pipe
    must be, or its patches show as rings."""
    size = 256
    fine, broad = noise((size, size), 1.5, 1918), noise((size, size), 40, 1919)
    colour = np.array(PIPE_COLOUR) * (1 + 0.025 * fine + 0.03 * broad)[..., None]
    shine = 30 * (1 + 0.04 * broad)
    # the shine is a reflectance
    write_material(FOLDER, M, 'exhaust', colour, 0.05 * fine, np.dstack((shine * 0.885,) * 3), 120, EXHAUST)


def wire():
    """The bracing wires, a mid grey: the shared gun steel read jet black and heavy on them (the survivors' are grey or rust)."""
    size = 256
    fine = noise((size, size), 1.5, 1922)
    colour = np.array(WIRE_COLOUR) * (1 + 0.03 * fine)[..., None]
    # the shine is a reflectance (carries the finish's old gain of 1.5)
    write_material(FOLDER, M, 'wire', colour, 0.02 * fine, np.dstack((60 * (1 + 0 * fine) * 0.903,) * 3), 150, (1.0, 2.0))


def legs():
    """The undercarriage's legs, painted as the nose is: one plain colour, as a tile on a long thin part must be."""
    size = 256
    fine, broad = noise((size, size), 1.5, 1920), noise((size, size), 50, 1921)
    colour = np.array(LEG_COLOUR) * (1 + 0.015 * fine + 0.03 * broad)[..., None]
    shine = 46 * (1 + 0.04 * broad)
    # the shine is a reflectance (carries the finish's old gain of 1.5)
    write_material(FOLDER, M, 'legs', colour, 0.03 * fine, np.dstack((shine * 0.960,) * 3), 140, (1.0, 2.0))


PLY = 0.02                                      # the propeller's plies, in metres


def propeller(paths):
    # a copy of the AEG G.IV's painter as it was on 24 Dec before its woods changed: the SPAD keeps these (varnish() lightens them)
    """Paints the propellers' texture: each file's faces lie about its hub, the airscrew's axis along x."""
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
    # the shine is a reflectance (carries the finish's old gain of 1.25)
    write_material(FOLDER, M, 'propeller', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims(1.25 * (8 / ((1 + 3 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, (0.75, 3.0))


# ---- laying faces on the new materials



def varnish():
    """The propeller's wood, lighter: propeller() paints near-black walnut and ash, and the SPADs'
    airscrews in the photographs run from a red-brown (Le Bourget) through mid-brown with clear plies (San Diego) to
    blond: a mid-brown. The boss's steel is left."""
    path = os.path.join(FOLDER, 'propeller.jpg')
    a = np.asarray(Image.open(path).convert('RGB'), float)
    wood = (a[..., 0] > 1.25 * a[..., 2])[..., None]
    Image.fromarray(np.clip(np.where(wood, a * (2.5, 2.1, 1.7), a), 0, 255).astype(np.uint8)).save(path, quality=92)


# colours that the photographs settle (surfaces/spad-s7.py names them)
COVER_COLOUR = (196.0, 182.0, 148.0)
LEG_COLOUR = (112.0, 103.0, 84.0)      # the pale beige of the Le Bourget and Kbely machines' legs
WIRE_COLOUR = (96.0, 97.0, 99.0)
PIPE_COLOUR = (33.0, 29.0, 27.0)       # a brown as dark as (58, 47, 40) read salmon in the sun


# ---- moving the faces

def move(path, at):
    """Moves one file's faces to the materials that their kinds take; counts them by kind."""
    body, rest = rewood.read_obj(path)
    rows = [k for k, l in enumerate(body) if l.startswith('v ')]
    v = np.array([[float(a) for a in body[k].split()[1:4]] for k in rows])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    kinds, material = collections.defaultdict(list), None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == SKIN:
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            what = kind(parts_of(at, uv), p, os.path.basename(path))
            if what:
                kinds[what].append((k, corners, p, uv))
    if not kinds:
        return {}
    if 'gun' in kinds:                                  # its edges light, its hollows dark
        faces = [[int(c[0]) - 1 for c in f[1]] for f in kinds['gun']]
        shade = acgunmetal.wear(v, faces)
        for i in sorted({i for f in faces for i in f}):
            parts = body[rows[i]].split()
            if len(parts) > 4:
                body[rows[i]] = ' '.join(parts[:4] + ['%.4g' % min(float(a) * shade[i], 1.0) for a in parts[4:7]])
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        places, uvs = [f[2] for f in faces], [f[3] for f in faces]
        if what == 'cowl':                              # the skin's own picture, under another material's finish
            for k, corners, _, _ in faces:
                groups[SKIN + '_cowl'].append(body[k])
                gone.add(k)
            continue
        laid = {'wheel': lay_wheel,
                'axle': lambda q: [(M + 'legs', uv) for _, uv in painters.lay_tile(q, CAST, (PIPE, PIPE))],       # the fairing, painted as the legs
                'boss': lambda q: painters.lay_tile(q, BLUED),
                'legs': lambda q: [(M + 'legs', uv) for _, uv in painters.lay_tile(q, CAST, (PIPE, PIPE))],
                'wires': lambda q: [(M + 'wire', uv) for _, uv in painters.lay_tile(q, CAST, (PIPE, PIPE))], 'gun': lambda q: painters.lay_tile(q, BLUED),
                'exhaust': lambda q: [(M + 'exhaust', uv) for _, uv in painters.lay_tile(q, CAST, (PIPE, PIPE))],
                'propeller': lambda q: lay_propeller(uvs)}[what](places)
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
    linen()
    exhaust()
    legs()
    wire()
    propeller([os.path.join(FOLDER, 'propeller.obj')])
    varnish()
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
