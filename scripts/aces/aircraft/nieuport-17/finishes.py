#!/usr/bin/env python3
"""
Gives the parts of the Nieuport 17 that are not fabric materials of their own, in the shipped OBJs. X-Plane's model
names no parts, and drew them all from corners of the wings' and the fuselage's skins: the cowling read as soiled
cloth, the struts as orange planks, the tyres as mustard, the fittings as white sticks.

- the cowling, the fuselage ahead of the engine's bulkhead: cowl, bare aluminium sheet with no relief, wrapped
  about the engine's axis;
- the interplane struts and the small sticks of the centre section: the shared spruce, its grain along each;
- the cabane's struts, the undercarriage's legs and the wheels' covers: dope, the aluminium paint of the fabric,
  plain;
- the tyres: the shared rubber;
- the wires: the shared gun steel;
- the fittings, horns, pulleys, axle and the tailplane's braces: the shared casting, a dark grey that takes the
  light as steel does;
- the tail skid and its fin: strut's plain wood, between two of its tapes;
- the Le Rhone: its sheet was swatches of flat colour, a few texels to a part, which the weathering blotched: its
  crankcase, pushrods and plates, the pale swatch, on the casting's grey; its cylinders, the dark ones, on the shared
  engine metal; its induction pipes, the orange ones, on the shared copper;
- the rudder's port side: texels of its own, so that a serial reads rightly from each side;
- the propeller: propeller, a picture from where each texel is on the blade, painted here: two red-brown woods
  by turns, and a steel plate with its bolts on the boss.

    finishes.py

What a face is, is read from its piece, the faces that share corners with it: its size, its place and its file. Run
with Python's -I, after mend.py; needs numpy, scipy and Pillow. Run it again and only the textures are written, the
same.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import rewood
from acmaps import noise, write_material
from PIL import Image

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'nieuport-17'))
M = 'aircraft/nieuport-17/'
painters.FOLDER, painters.M = FOLDER, M                   # its propeller's picture, written here
WINGS, HULL, ENGINE = M + 'ali', M + 'fuso', M + 'rhone'
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
CAST, BLUED, RUBBER, SPRUCE = 'aircraft/common/casting', 'aircraft/common/gunsteel', 'aircraft/common/rubber', 'aircraft/common/spruce'
IRON, COPPER = 'aircraft/common/engine', 'aircraft/common/copper'
AXIS = 0.119                                    # the engine's axis, above the OBJ's origin
BULKHEAD = 2.40                                 # the cowling is the fuselage ahead of this
SHEET = 0.5                                     # metres to one repeat of the cowl's sheet
RIVETS, RIVET_ROW = (2.445, 2.775), 16          # the cowl's rows of rivets, in metres along it, and rivets to a repeat
AROUND = 6                                      # the sheet's repeats about the cowl: whole, so that the rivets meet
PLAIN_SHEET = (0.25, 0.45)                      # the sheet between the rows, for the faces that look ahead
COVER = 0.21                                    # a cover's faces have a corner within this of the axle; the tyre's none
# The aluminium paint, as the skins' fabric is painted (clean.py's DOPE), and the bare sheet of the cowling.
DOPE = (150.0, 152.0, 150.0)
# The Brussels machine's cowl (photos/nieuport-17/brussels-n5024-a.jpg) is as pale as its doped fabric, with a soft
# sheen and no mirror: a satin aluminium, a little darker than the dope, and a broad, weak highlight.
BARE = (116.0, 118.0, 120.0)
# roughness and specularity
FINISH = {'propeller': (0.75, 3.0), 'cowl': (0.5, 1.5), 'dope': (1.0, 1.5), 'strut': (0.75, 2.0)}
# The interplane struts: spruce under a honey varnish, bound with four bands of pale tape a leg.
HONEY, TAPED = (188.0, 132.0, 58.0), (150.0, 154.0, 158.0)
TAPES, TAPE = (0.20, 0.40, 0.62, 0.82), 0.035   # where the bands lie up a leg, foot to head, and how wide they are
SHOE, HEAD = 0.05, 0.965                        # the aluminium shoe ends here, and the head's fitting begins here
PLAIN = (0.66, 0.80)                            # the picture's plain wood between two tapes, for the skid and sticks
GIRTH = 0.25                                    # metres across the grain to one repeat of the picture


def kind(name, source, n, lo, hi):
    """What a piece is, from its file, the skin that it wore, its count of faces and its box: None to leave it."""
    size = hi - lo
    if source == WINGS:
        if size[UP] < 0.25 and size[ACROSS] > 0.9 and size[X] > 0.3:
            return None                                             # a wing, an aileron, the tailplane, an elevator
        if size[UP] > 1.0 and n >= 200 and name.startswith('wing-'):
            return 'wood'                                           # an interplane strut
        if n == 12 and size[ACROSS] > 0.12 and size[X] < 0.03 and lo[UP] > 0.9:
            return 'wood'                                           # the centre section's sticks
        if (name == 'nieuport-17.obj' and n >= 40 and size[UP] > 0.35 and lo[X] > 1.5 and size[X] > 0.03
                and max(size[X], size[ACROSS]) < 0.6):
            return 'paint'                                          # a cabane strut
        return 'wire' if thin(n, size) else 'metal'
    if name == 'wheels.obj' and n > 1000:
        return 'wheel'
    if name == 'nieuport-17.obj' and n > 1500:
        return 'hull'
    if lo[UP] < -0.85 and size[UP] > 0.15 and n >= 80 and size[ACROSS] < 0.4:
        return 'paint'                                              # an undercarriage leg, and its foot
    if hi[X] < -1.5 and hi[UP] < 0.2 and abs(lo[ACROSS]) < 0.04 and size[ACROSS] < 0.07:
        return 'wood'                                               # the tail skid and its fin
    if n >= 136 and size[UP] > 0.1 and (lo[UP] > 0.05 or name == 'rudder.obj'):
        return None                                                 # the head fairing, its pad, the stern, the rudder
    if size[X] < 0.02 and size[UP] > 1.0:
        return None                                                 # a bulkhead in the cockpit
    if lo[UP] > 0.5 and size[ACROSS] > 0.5:
        return None                                                 # the deck's rim ahead of the cockpit
    return 'wire' if thin(n, size) else 'metal'


def thin(n, size):
    """Whether a piece of few faces is a wire: long, or several that share an end."""
    return n <= 64 and size.max() > 0.5 and np.linalg.norm(size) > 0.6      # the tailplane's braces are shorter


# ---- laying each kind

def lay_cowl(places):
    """Wrapped about the engine's axis; what faces ahead, flat."""
    out = []
    for p in places:
        if abs(painters.facing(p)[X]) > 0.7:
            # on the sheet between its rows of rivets, which would cross these faces as lines
            out.append(('cowl', [(PLAIN_SHEET[0] + (PLAIN_SHEET[1] - PLAIN_SHEET[0]) * (q[UP] / SHEET % 1),
                                  q[ACROSS] / SHEET) for q in p]))
            continue
        phi = np.arctan2(p[:, ACROSS], p[:, UP] - AXIS)
        if np.ptp(phi) > np.pi:
            phi[phi < 0] += 2 * np.pi
        out.append(('cowl', list(zip(p[:, X] / SHEET, phi * AROUND / (2 * np.pi)))))
    return out


def lay_hull(places):
    """The fuselage's one piece: its cowling leaves the skin, the rest stays."""
    cowl = [i for i, p in enumerate(places) if p[:, X].mean() > BULKHEAD]
    out = [None] * len(places)
    for i, laid in zip(cowl, lay_cowl([places[i] for i in cowl])):
        out[i] = laid
    return out


def lay_wheel(places):
    """A wheel: its cover, within COVER of the axle, on the paint, flat across the wheel; its tyre on rubber."""
    points = np.concatenate(places)
    axle = (points.min(0) + points.max(0)) / 2
    out = [None] * len(places)
    tyre = []
    for i, p in enumerate(places):
        if np.hypot(p[:, X] - axle[X], p[:, UP] - axle[UP]).min() < COVER:
            out[i] = ('dope', [((q[X] - axle[X]) / 0.5 + 0.5, (q[UP] - axle[UP]) / 0.5 + 0.5) for q in p])
        else:
            tyre.append(i)
    for i, laid in zip(tyre, painters.lay_tile([places[i] for i in tyre], RUBBER)):
        out[i] = laid
    return out


CRANK = 0.2                                     # the crankcase's radius
SHEET_OF = []                                   # the engine's sheet, as its author painted it, read once


def lay_engine(places, uvs):
    """The Le Rhone, by the swatch of its sheet that each face wore: pale, dark or orange."""
    if not SHEET_OF:
        source = os.path.expanduser(os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'),
                                                 'nieuport-n17', 'x', 'Nieuport XVII_12_0_4', 'objects', 'motore.png'))
        SHEET_OF.append(np.asarray(Image.open(source).convert('RGB'), float))
    sheet = SHEET_OF[0]
    h, w = sheet.shape[:2]
    out = []
    for p, uv in zip(places, uvs):
        u, v = np.mean(uv, axis=0) % 1
        r, g, b = sheet[min(int((1 - v) * h), h - 1), min(int(u * w), w - 1)]
        # the cylinders wore the dark swatch at the sheet's lower right; the shared engine metal's rust reads as
        # camouflage on a crankcase (the E.III's lesson), so all else that is not copper is the casting's grey
        # and its nose, within CRANK of the axis, wore the cylinders' swatch too
        out_there = np.hypot(p[:, UP].mean() - AXIS, p[:, ACROSS].mean()) > CRANK
        to = COPPER if r > 1.5 * b and r > 90 else IRON if u > 0.86 and v < 0.47 and out_there else CAST
        out.append((to, painters.box(p, painters.tile_of(to))))
    return out


def lay_propeller(places, uvs):
    """The propeller keeps its texture coordinates, spread over a picture of its own."""
    low, span = SPREAD
    return [('propeller', list(map(tuple, 0.02 + 0.96 * (one - low) / span))) for one in uvs]


def lay_wood(places):
    """The struts, the centre section's sticks and the skid, on the varnished wood's picture, whose grain runs up it.
    An interplane strut's legs are laid by height, foot to head, so that its tapes and its shoe fall where the
    picture has them; a smaller piece along its length, on the picture's plain wood between two tapes."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        points = np.concatenate([places[i] for i in part])
        lo, size = points.min(0), np.ptp(points, axis=0)
        strut = size[UP] > 1.0
        along = UP if strut else int(np.argmax(size))
        for i in part:
            p = places[i]
            t = (p[:, along] - lo[along]) / size[along]
            v = t if strut else PLAIN[0] + (PLAIN[1] - PLAIN[0]) * t
            n = np.abs(painters.facing(p))
            n[along] = 0
            across = [k for k in (X, UP, ACROSS) if k != along and k != int(np.argmax(n))][0]
            out[i] = ('strut', list(zip(p[:, across] / GIRTH, v)))
    return out


LAY = {'hull': lay_hull, 'wheel': lay_wheel,
       'wood': lay_wood, 'paint': lambda q: painters.lay_tile(q, 'dope', 0.25),
       'wire': lambda q: painters.lay_tile(q, BLUED), 'metal': lambda q: painters.lay_tile(q, CAST)}


# ---- the pictures

def cowl():
    """Bare aluminium sheet, half a metre square, which the cowling's length crosses once: a faint clouding and a
    fainter streak about the nose, and a row of rivets about its rear edge and another behind its lip, as the
    Brussels machine's has (photos/nieuport-17/brussels-rmm.jpg). No other relief, so that a face's own mapping
    turns no slope (the Caudron's lesson)."""
    size = 512
    broad, streak = noise((size, size), 90, 1916), noise((size, size), (2.5, 160), 1917)
    tone = 1 + 0.035 * broad + 0.012 * streak
    yy, xx = np.mgrid[0:size, 0:size]
    head = np.zeros((size, size))
    for at in RIVETS:
        column = (at / SHEET % 1) * size
        for k in range(RIVET_ROW):
            d = np.hypot(xx - column, (yy - (k + 0.5) * size / RIVET_ROW + size / 2) % size - size / 2)
            head = np.maximum(head, np.clip(1.5 - d / 2.2, 0, 1))
    tone = tone * (1 - 0.16 * head)
    shine = np.clip(78 * (1 + 0.05 * broad + 0.03 * streak), 20, 235)
    write_material(FOLDER, M, 'cowl', np.array(BARE) * tone[..., None], 1.2 * head,
                   np.dstack((shine, shine, shine * 1.02)), 150 + 8 * streak, FINISH['cowl'])


def dope():
    """The aluminium paint on struts, legs and wheel covers, a quarter of a metre: plain, a faint clouding."""
    size = 256
    broad, fine = noise((size, size), 50, 1918), noise((size, size), 1.5, 1919)
    tone = 1 + 0.03 * broad + 0.008 * fine
    write_material(FOLDER, M, 'dope', np.array(DOPE) * tone[..., None], 0.03 * fine,
                   np.full((size, size, 3), 46.0), 110 + 6 * broad, FINISH['dope'])


def strut():
    """The interplane struts' wood, foot to head up the picture: a honey varnish, four bands of pale grey tape about
    each leg, an aluminium shoe at the foot and a steel fitting at the head, as the Brussels and the Zhukovsky
    machines have them (photos/nieuport-17/brussels-rmm.jpg). The grain runs up it; across, it repeats."""
    h, w = 1024, 128
    grain, fine, broad = noise((h, w), (60, 1.2), 1920), noise((h, w), (25, 0.6), 1921), noise((h, w), 40, 1922)
    wood = np.array(HONEY) * (1 + 0.07 * grain + 0.04 * fine + 0.03 * broad)[..., None]
    t = 1 - (np.arange(h) + 0.5) / h                                    # the foot is the picture's last row
    tape = np.zeros(h)
    for at in TAPES:
        tape = np.maximum(tape, np.clip((TAPE / 2 - np.abs(t - at)) / 0.003 + 0.5, 0, 1))
    metal = np.clip((SHOE - t) / 0.003 + 0.5, 0, 1) + np.clip((t - HEAD) / 0.003 + 0.5, 0, 1)
    colour = wood * (1 - tape[:, None, None]) + np.array(TAPED) * (1 + 0.03 * fine)[..., None] * tape[:, None, None]
    colour = colour * (1 - metal[:, None, None]) + np.array(BARE) * metal[:, None, None]
    cloth = (tape * (1 - metal))[:, None]
    height = 0.25 * grain * (1 - cloth) * (1 - metal[:, None]) + 0.6 * cloth
    shine = (70 * (1 - cloth) + 30 * cloth) * np.ones((h, w))
    write_material(FOLDER, M, 'strut', colour, height, np.dstack((shine, shine, shine)),
                   260 * (1 - cloth) + 40 * cloth + 0 * grain, FINISH['strut'])


def propeller(paths):
    """Paints the propeller's texture: each file's faces lie about its hub, the airscrew's axis along x. It is this
    aircraft's own painter (the Albatros C.III's, with other woods): the AEG G.IV's, which it once borrowed, changed
    its woods, and this airscrew changed with them. Two plies by turns under a clear varnish, a red brown and a
    lighter one, between the Brussels machine's honey orange and the Zhukovsky replica's red brown
    (photos/nieuport-17/sources.md), and as main had them."""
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
    walnut, ash = np.array(WALNUT), np.array(ASH)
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
    write_material(FOLDER, M, 'propeller', colour, height, np.dstack((shine,) * 3), gloss, FINISH['propeller'])



# the propeller's two woods, as they are drawn
WALNUT, ASH = (97.0, 46.0, 20.0), (130.0, 65.0, 25.0)


# ---- moving the faces

def move(path):
    """Moves one file's faces to the materials that their kinds take; counts them by kind."""
    name = os.path.basename(path)
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    # mend.py's texture coordinates follow acleather.py's mark, so every one in the file counts, and new ones go last
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body + rest if l.startswith('vt ')])
    faces, material = collections.defaultdict(list), None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material in (WINGS, HULL, ENGINE, M + 'propeller'):
            corners = [c.split('/') for c in line.split()[1:]]
            faces[material].append((k, corners, v[[int(c[0]) - 1 for c in corners]],
                                    vt[[int(c[1]) - 1 for c in corners]]))
    kinds = collections.defaultdict(list)
    for source in (WINGS, HULL):
        its = faces.get(source, [])
        for part in painters.pieces([f[2] for f in its]):
            points = np.concatenate([its[i][2] for i in part])
            what = kind(name, source, len(part), points.min(0), points.max(0))
            if what:
                kinds[what] += [its[i] for i in part]
    if faces.get(ENGINE):
        kinds['engine'] = faces[ENGINE]
    if SPREAD is not None and faces.get(M + 'propeller'):
        kinds['propeller'] = faces[M + 'propeller']
    if not kinds:
        return {}
    fresh, groups, gone, count = [], collections.defaultdict(list), set(), {}
    for what, its in kinds.items():
        places, uvs = [f[2] for f in its], [f[3] for f in its]
        laid = (lay_propeller(places, uvs) if what == 'propeller' else lay_engine(places, uvs) if what == 'engine'
                else LAY[what](places))
        count[what] = 0
        for (k, corners, _, _), one in zip(its, laid):
            if one is None:
                continue
            target, uv = one
            for c, at in zip(corners, uv):
                fresh.append('vt %.5f %.5f' % tuple(at))
                c[1] = str(len(vt) + len(fresh))
            groups[target if '/' in target else M + target].append('f ' + ' '.join('/'.join(c) for c in corners))
            gone.add(k)
            count[what] += 1
    if not gone:
        return {}
    kept = [l for k, l in enumerate(body) if k not in gone]
    kept = [l for i, l in enumerate(kept)                        # no group is left empty
            if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
    while kept and not kept[-1]:
        kept.pop()
    for to in sorted(groups):
        kept += ['usemtl ' + to] + groups[to]
    with open(path, 'w') as f:
        f.write('\n'.join(kept + rest + fresh) + '\n')
    return {what: n for what, n in count.items() if n}


SIDE = 281 / 2048                               # the rudder's second outline on the skin lies this far to the left


def rudder_sides(path):
    """The rudder is two shells, one within the other, and each wore the same texels on both of its sides, so that
    a serial read backwards from one of them. Every face of a side is laid by where it is, as the outer shell's
    starboard side is laid: the starboard side's there, and the port side's on the skin's second outline of the
    rudder, SIDE to the left, which nothing else wears."""
    lines = open(path).read().rstrip('\n').split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    vn = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('vn ')])
    sides, material = [], None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == HULL:
            corners = [c.split('/') for c in line.split()[1:]]
            across = vn[[int(c[2]) - 1 for c in corners], ACROSS].mean()
            if abs(across) > 0.5:
                sides.append((k, corners, across > 0))
    # where a place on the rudder lies on the skin: fitted to the starboard faces that lie in the right-hand outline
    fit = [(v[int(c[0]) - 1, :2], vt[int(c[1]) - 1]) for _, corners, port in sides if not port
           for c in corners if vt[int(c[1]) - 1, 0] > 1752 / 2048]
    places = np.array([np.append(p, 1) for p, _ in fit])
    to = np.linalg.lstsq(places, np.array([uv for _, uv in fit]), rcond=None)[0]
    fresh, moved = [], 0
    for k, corners, port in sides:
        uv = np.array([np.append(v[int(c[0]) - 1, :2], 1) @ to - ((SIDE, 0) if port else (0, 0)) for c in corners])
        if np.abs(uv - vt[[int(c[1]) - 1 for c in corners]]).max() < 2e-4:
            continue
        for c, at in zip(corners, uv):
            fresh.append('vt %.5f %.5f' % tuple(at))
            c[1] = str(len(vt) + len(fresh))
        lines[k] = 'f ' + ' '.join('/'.join(c) for c in corners)
        moved += 1
    if moved:
        open(path, 'w').write('\n'.join(lines + fresh) + '\n')
    return moved


SPREAD = None                                   # the propeller's texture coordinates' corner and span, if not yet spread


def spread(paths):
    uv = np.array([[float(a) for a in l.split()[1:3]] for path in paths for l in open(path) if l.startswith('vt ')])
    used = []
    for path in paths:
        lines = open(path).read().split('\n')
        vt = [l for l in lines if l.startswith('vt ')]
        material = None
        for l in lines:
            if l.startswith('usemtl '):
                material = l.split()[1]
            elif l.startswith('f ') and material == M + 'propeller':
                used += [[float(a) for a in vt[int(c.split('/')[1]) - 1].split()[1:3]] for c in l.split()[1:]]
    used = np.array(used)
    if len(used) and (used.min() > 0.03 or used.max() < 0.97):
        return used.min(0), np.ptp(used, axis=0)
    return None


def main():
    global SPREAD
    PROPELLERS = [os.path.join(FOLDER, n) for n in ('propeller.obj', 'propeller-hub.obj')]
    SPREAD = spread(PROPELLERS)
    total = collections.Counter()
    total['rudder side'] = rudder_sides(os.path.join(FOLDER, 'rudder.obj'))
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        total.update(move(path))
    cowl()
    dope()
    strut()
    propeller(PROPELLERS)
    if not any(ENGINE in open(path).read() for path in glob.glob(os.path.join(FOLDER, '*.obj'))):
        for file in glob.glob(os.path.join(FOLDER, 'rhone*')):              # the engine's sheet, which nothing wears
            os.remove(file)
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items()) if n) or 'the parts have their materials')


if __name__ == '__main__':
    main()
