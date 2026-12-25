#!/usr/bin/env python3
"""
Gives the parts of the Bristol Scout that are not fabric materials of their own, in the shipped OBJs. Its conversion
drew the cowling, the struts, the wheels and the propeller from the fuselage's skin, the wires from the cockpit's, and
the two guns' mounts from a pale corner of the cockpit's fittings: the cowling read as stained plaster, the struts as
orange planks with grain a hand wide, the mount over the wing as white tube.

- the cowling, inside and out, and the firewall: cowl, bare spun aluminium gone dull, a plain tile of this aircraft's
  own wrapped about the engine's axis, with no relief;
- the struts between the wings, the cabane's, the undercarriage's legs and spreader, the tail skid and the wing
  skids: the shared spruce, its grain along each;
- the tyres: the shared rubber; the wheels' covers: linen, a small tile of this aircraft's own, plain doped fabric;
- the propeller's blades and boss: propeller, a picture from where each texel is on the blade (its grain, its
  laminations and its boss's plate), as the AEG G.IV's is drawn;
- the intakes, the axles, the airscrew's bolts, the aileron horns and both guns' mounts: the shared casting, a dark
  grey that takes the light as painted steel tube does;
- the rigging and the control cables: the shared gun steel;
- the two Lewis guns, which wore a sheet of flat black: the shared gun steel, so that the light shows their shape,
  and their pistol grips and butts walnut, a tile of this aircraft's own, as 1264's gun has them.

    finishes.py

Which part a face is of is read from the source model, by the texture coordinates of its corners. Run with Python's
-I, after the conversion and acleather.py, and before acsurfaces.py; needs numpy, scipy and Pillow, and the sources
(ACES_SOURCES). Run it again and only the textures are written, the same. Borrowed whole from the Fokker E.III's.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces, rewood
from acmaps import noise, write_material
from PIL import Image

spec = importlib.util.spec_from_file_location('aeg_metals', os.path.join(SCRIPTS, 'aircraft', 'aeg-g4', 'metals.py'))
aeg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aeg)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'bristol-scout'))
M = 'aircraft/bristol-scout/'
aeg.FOLDER, aeg.M = FOLDER, M                   # its propeller's picture, written here
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
CAST, BLUED, RUBBER, SPRUCE = 'materials/casting', 'materials/gunsteel', 'materials/rubber', 'woods/spruce'
# the sheets whose faces are looked at: the material that wears each, and the source's texture
SHEETS = {M + 'bristol1': 'Bristol1.png', M + 'bristol2': 'Bristol2.png', M + 'bscoutcp': 'BScoutCp.png',
          M + 'cockpitmisc': 'cockpitMisc.png', M + 'lewis3': 'Lewis3.png'}
SHEET = 0.5                                     # metres to one repeat of the cowl's aluminium
ROUND = 6 * SHEET / (2 * np.pi)                 # the radius that it is wrapped at: six repeats about the nose
# the cowl's finish: roughness, hardness, specularity. A dark base and a broad highlight, as the Camel's nose has.
COWL = (0.5, 1.75, 2.0)
# the linen's finish, as the skin's fabric is drawn
LINEN = (1.0, 1.0, 1.5)
WALNUT = (1.0, 1.25, 2.0)                       # the grips' finish
# the grips and the butts on the guns' sheet, in texels of 2048 from its top left: x0, y0, x1, y1
GRIPS = ((1385, 335, 1630, 690), (450, 1205, 725, 1545), (1885, 50, 2048, 395), (0, 920, 172, 1270))
TYRE = 0.315                                    # a wheel's cover reaches this far from its axle; the tyre lies beyond

# what each of the source's parts becomes; a part not named here stays on its skin
KINDS = {
    'engcowl-ext': 'cowl', 'engcowl-int': 'cowl', 'firewall': 'cowl',
    'intakes': 'steel', 'eng-axle': 'steel', 'axle': 'steel', 'propbol': 'steel', 'lewismount': 'steel',
    'L-upailerhorn': 'steel', 'L-lowailerhorn': 'steel', 'R-upailerhorn': 'steel', 'R-lowailerhorn': 'steel',
    'LG-struts': 'wood', 'cabanes': 'wood', 'R-cabanes': 'wood', 'L-wingstruts': 'wood', 'R-wingstruts': 'wood',
    'LG-spreader': 'wood', 'tailskid': 'wood', 'L-wingskid': 'wood', 'R-wingskid': 'wood',
    'leftwheel': 'wheel', 'rightwheel': 'wheel',
    'propeller': 'propeller', 'prophub': 'propeller',
    'lewisMG1': 'gun', 'lewisMG2': 'gun', 'lewisdrum1': 'gun', 'lewisdrum2': 'gun',
    'rigging': 'wires', 'cabane-rigg': 'wires', 'dragwires': 'wires', 'LGwires': 'wires', 'upelev-cables': 'wires',
    'lowelev-cables': 'wires', 'Rrudd-cable': 'wires', 'Lrudd-cable': 'wires', 'L-upailercable': 'wires',
    'L-lowailercable': 'wires', 'R-upailercable': 'wires', 'R-lowailercable': 'wires', 'L-trailercable': 'wires',
    'R-trailercable': 'wires',
}
# the skin's own parts, which share texels with some of the above at a corner: a face that may be one of these stays
STAY = {'fuselage', 'rudder', 'int-framing', 'panel', 'pilotseat', 'windshield-frame', 'fuelcap', 'oiltank',
        'L-upwing', 'L-upwing#2', 'C-upwing', 'R-lowwing', 'L-lowwing', 'elevators', 'stabilizer'}


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


def parts_at():
    """For each sheet, the source's parts that have a corner at each texture coordinate, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'bristol-scout.py'))
    recipe.DROPS = [r'^bristol-scout/propdisk$']        # every part, those too that the recipe has let go
    out = {}
    for material, texture in SHEETS.items():
        at = collections.defaultdict(set)
        for path, tris in acsurfaces.source_objects(recipe, texture).items():
            for tri in tris:
                for u, v in tri:
                    at[texel(u, v)].add(path.split('/')[-1])
        out[material] = at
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


def kind(parts, p):
    """What a face is, from its source's parts: None for what stays on its skin."""
    kinds = {KINDS[part] for part in parts if part in KINDS}
    if len(kinds) != 1:
        return None
    what = kinds.pop()
    if parts & STAY:
        # a wire is a hair's breadth; a strut or a horn is small. A face of the skin's that shares their texels is not.
        size = np.sort(np.ptp(p, axis=0))[1]
        if size > (0.02 if what == 'wires' else 0.0):
            return None
    return what


# ---- laying each kind

def lay_cowl(places):
    """The cowling: wrapped about the engine's axis, at one radius; what faces ahead or aft, flat."""
    out = []
    for p in places:
        if abs(aeg.facing(p)[X]) > 0.7:
            out.append(('cowl', [(q[UP] / SHEET, q[ACROSS] / SHEET) for q in p]))
            continue
        phi = np.arctan2(p[:, ACROSS], p[:, UP])
        if np.ptp(phi) > np.pi:
            phi[phi < 0] += 2 * np.pi
        out.append(('cowl', list(zip(p[:, X] / SHEET, phi * ROUND / SHEET))))
    return out


def lay_wheel(places):
    """The wheels, each a piece: its cover, within TYRE of the axle, on linen, flat across the wheel; its tyre on
    rubber."""
    out = [None] * len(places)
    for part in aeg.pieces(places):
        points = np.concatenate([places[i] for i in part])
        axle = (points.min(0) + points.max(0)) / 2
        tyre = []
        for i in part:
            p = places[i]
            if np.hypot(p[:, X] - axle[X], p[:, UP] - axle[UP]).max() < TYRE:
                out[i] = ('linen', [((q[X] - axle[X]) / 0.6 + 0.5, (q[UP] - axle[UP]) / 0.6 + 0.5) for q in p])
            else:
                tyre.append(i)
        for i, laid in zip(tyre, aeg.lay_tile([places[i] for i in tyre], RUBBER)):
            out[i] = laid
    return out


def lay_propeller(places, uvs):
    """The propeller: each face flat as seen along the airscrew's axis, the front's on the picture's upper half and
    the back's on its lower, so that no two share a texel: 2.6 m across the picture, and 0.6 m up each half."""
    out = []
    for p in places:
        back = aeg.facing(p)[X] < 0
        u = p[:, ACROSS] / 2.6 + 0.5
        v = (np.clip(p[:, UP] / 0.6, -0.49, 0.49) + 0.5) * 0.5 + (0.0 if back else 0.5)
        out.append(('propeller', list(zip(u, v))))
    return out


def lay_gun(places, uvs):
    """A gun: its grip and butt, by where the sheet drew them, on walnut; the rest on gun steel."""
    wood = []
    for uv in uvs:
        x, y = np.mean(uv, axis=0)[0] % 1 * 2048, (1 - np.mean(uv, axis=0)[1] % 1) * 2048
        wood.append(any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in GRIPS))
    out = [None] * len(places)
    for flag, target in ((True, 'walnut'), (False, BLUED)):
        some = [i for i, w in enumerate(wood) if w == flag]
        for i, laid in zip(some, aeg.lay_tile([places[i] for i in some], target, 0.2)):
            out[i] = laid
    return out


def walnut():
    """Oiled walnut, a tile 20 cm square: a warm brown, as the grip of 1264's gun (1264-newgun-3.jpg), its grain
    along u."""
    size = 256
    rings, figure = noise((size, size), (1.5, 40), 1921), noise((size, size), (10, 60), 1922)
    colour = np.array((98.0, 58.0, 30.0)) * (1 + 0.10 * rings + 0.08 * figure)[..., None]
    write_material(FOLDER, M, 'walnut', colour, 0.06 * rings, np.dstack((40 * (1 + 0.06 * figure),) * 3),
                   150 + 6 * figure, WALNUT)


def cowl():
    """Bare aluminium, spun and beaten, gone dull out of doors: an even grey with broad soft clouding and a faint
    drag along the nose, and no relief, since a slope from face to face flecks a round cowl's highlight."""
    size = 512
    broad, drag = noise((size, size), 60, 1915), noise((size, size), (2.0, 40), 1916)
    tone = 1 + 0.035 * broad + 0.012 * drag
    colour = np.array((84.0, 86.0, 87.0)) * tone[..., None]
    shine = 70 * (1 + 0.06 * broad + 0.03 * drag)
    write_material(FOLDER, M, 'cowl', colour, np.zeros((size, size)), np.dstack((shine, shine, shine * 1.02)),
                   150 + 8 * broad, COWL)


def linen():
    """The wheel covers' doped linen, 60 cm across: the skin's fabric, plain, with a faint weave and a little dust
    toward the rim."""
    size = 512
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size - 0.5
    radius = np.hypot(x, y) / 0.5
    broad, weave = noise((size, size), 40, 1915), noise((size, size), 0.8, 1916)
    tone = 1 + 0.03 * broad + 0.012 * weave - 0.05 * np.clip((radius - 0.6) / 0.4, 0, 1) ** 2
    colour = np.array((196.0, 184.0, 150.0)) * tone[..., None]
    write_material(FOLDER, M, 'linen', colour, 0.06 * weave, np.full((size, size, 3), 28.0), 60, LINEN)


def propeller(paths):
    """The propeller's picture, from where each texel is on the blade: varnished wood, one honey brown, as the RAF
    Museum's A1742 has it (photos/bristol-scout, a1742-h.jpg), its grain along the blade, its laminations faint
    lines where the blade's face cuts them; the boss's plates black steel, with eight bright bolts."""
    size = 2048
    faces = [f for path in paths for f in aeg.faces_of(path, 'propeller')]
    if not faces:
        return
    pos, nrm = aeg.raster(size, [uv for _, uv in faces], [p for p, _ in faces])
    radius = np.hypot(pos[..., UP], pos[..., ACROSS])
    # u runs along the blade, so a grain drawn long in u lies along it
    fibres, figure = noise((size, size), (1.2, 60), 1931), noise((size, size), (6, 160), 1932)
    broad = noise((size, size), 90, 1933)
    t = pos[..., X] / 0.012 + 0.25 * figure                         # the laminations, 12 mm each
    f = t - np.floor(t)
    glue = np.clip(1 - np.minimum(f, 1 - f) / 0.08, 0, 1)
    ply = np.where(np.floor(t) % 2 == 0, 1.0, 0.94)
    tone = ply * (1 + 0.05 * fibres + 0.06 * figure + 0.03 * broad) * (1 - 0.10 * glue)
    colour = np.array((92.0, 54.0, 27.0)) * tone[..., None]
    shine = 62 * (1 + 0.05 * figure)
    gloss = 205 + 6 * figure
    height = 0.04 * fibres
    plate = (radius < 0.088) & (np.abs(nrm[..., X]) > 0.7)
    colour[plate] = (np.array((27.0, 27.0, 28.0)) * (1 + 0.05 * broad)[..., None])[plate]
    shine[plate], gloss[plate], height[plate] = 60, 180, 0
    for i in range(8):
        a = (i + 0.5) * np.pi / 4
        d = np.hypot(pos[..., UP] - 0.06 * np.cos(a), pos[..., ACROSS] - 0.06 * np.sin(a)) / 0.009
        colour[plate & (d < 1)] = (96.0, 96.0, 94.0)
    write_material(FOLDER, M, 'propeller', colour, height, np.dstack((shine,) * 3), gloss, (0.75, 1.25, 3.0))


# ---- moving the faces

def move(path, sheets):
    """Moves one file's faces to the materials that their kinds take; counts them by kind."""
    body, rest = rewood.read_obj(path)
    wheels = os.path.basename(path) == 'wheels.obj'
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    kinds, material = collections.defaultdict(list), None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material in sheets:
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            # acround.py has rounded the wheels, so their corners are no longer the source's: all of their file's
            what = 'wheel' if wheels and material == M + 'bristol1' else kind(parts_of(sheets[material], uv), p)
            if what:
                kinds[what].append((k, corners, p, uv))
    if not kinds:
        return {}
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        places, uvs = [f[2] for f in faces], [f[3] for f in faces]
        laid = {'cowl': lay_cowl, 'wheel': lay_wheel,
                'wood': lambda q: aeg.lay_tile(q, SPRUCE), 'steel': lambda q: aeg.lay_tile(q, CAST),
                'wires': lambda q: aeg.lay_tile(q, BLUED), 'gun': lambda q: lay_gun(q, uvs),
                'propeller': lambda q: lay_propeller(q, uvs)}[what](places)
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
    sheets = parts_at()
    total = collections.Counter()
    for path in paths:
        total.update(move(path, sheets))
    cowl()
    linen()
    walnut()
    for file in glob.glob(os.path.join(FOLDER, 'lewis3*')):                 # the guns' sheet, which nothing wears
        if not any(M + 'lewis3' in open(p).read() for p in paths):
            os.remove(file)
    propeller([os.path.join(FOLDER, 'propeller.obj'), os.path.join(FOLDER, 'propeller-hub.obj')])
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
