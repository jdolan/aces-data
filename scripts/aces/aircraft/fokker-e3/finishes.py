#!/usr/bin/env python3
"""
Gives the parts of the Fokker E.III that are not fabric materials of their own, in the shipped OBJs. Its conversion
drew them all from corners of the airframe's skin, a few texels each, and the engine from a sheet 256 texels square:
the cowling read as lichen, the tubes as camouflage, the pushrods as white sticks.

- the cowling, the nose's panels and the deck under the gun: cowl, Fokker's dragged finish on bare aluminium, a
  tile of this aircraft's own wrapped about the engine's axis: bright curved lines a hand long, on brushed metal. Nothing is drawn from a photograph;
- the undercarriage's and the cabane's tubes, the lifting handles, the rudder's post and the tail skid's frame: the
  shared casting, a dark grey that takes the light as painted steel tube does;
- the wires: the shared gun steel;
- the tyres: the shared rubber; the wheels' covers: linen, a small tile of this aircraft's own, plain doped fabric;
- the tail skid: the shared spruce, its grain along it;
- the propeller: propeller, a picture from where each texel is on the blade, as the AEG G.IV's is (its plies and
  its boss's plate, by aircraft/aeg-g4/metals.py);
- a steel band round the cowling's aft edge, with rivets: band, new faces;
- the gun's body: gunsteel, this aircraft's own, as acgunmetal.py lays it; the windscreen's glass, clear;
- the cockpit's lining, which was oak planks: lining, the fuselage's linen from inside behind its tube frame; its floor
  boards, which were orange pine: floor, dark worn wood;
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
import acgunmetal, acsurfaces, rewood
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
SPANDAU = 'aircraft/albatros-d3/spandau'
INTERIOR = M + 'interior'
BAND = (2.945, 2.975)                           # the cowling's band, from here to here along the fuselage
RIVETS = 0.06                                   # metres from one of its rivets to the next
BAY = 0.5                                       # metres between the fuselage frame's uprights, as the lining draws them
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
ALUMINIUM, CAST, BLUED, STEEL = 'materials/aluminium', 'materials/casting', 'materials/gunsteel', 'materials/steel'
BRASS, RUBBER, IRON, SPRUCE = 'materials/brass', 'materials/rubber', 'materials/engine', 'woods/spruce'
AXIS = 0.141                                    # the engine's axis, above the OBJ's origin
TURNED = 0.5                                    # metres to one repeat of the cowl's dragged aluminium
ROUND = 6 * TURNED / (2 * np.pi)                # the radius that it is wrapped at: six repeats about the nose
# the cowl's finish: roughness, hardness, specularity. A dark base, a hard broad highlight, as the Camel's nose has.
PLY = 0.02                                      # the propeller's plies, in metres
RAMP = 9                                        # the lines that shade a stroke of the cowl's turning across its width
BOARD_TILE = 0.25                               # metres to one repeat of the instrument board's sheet
CORNER = np.array((2.135, 0.5, -0.17))          # where the board turns aft, at the pilot's right
COWL = (0.5, 2.0, 2.5)
TUBE = (124.0, 134.0, 120.0)                    # the tubes' grey-green, as the original 210/16's frame is painted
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
    """Fokker's dragged aluminium, a tile half a metre square that repeats, as the San Diego museum's reproduction
    246/16 shows it (surfaces/fokker-e3.py names the photographs): mid grey sheet, on which each drag of the tool left
    a looping stroke a hand and a half long, 16 to 26 cm, some six to the cowl's width. Each shows as a band
    two to four centimetres wide that runs from bright at one edge to dark at the other, where the brushing turns the
    light toward the eye and away. They are in the colour (a sixth) and more in the shine; the sheet has no relief."""
    size, ss = 1024, 2
    rng = np.random.default_rng(1915)
    big = size * ss
    scale = big / TURNED                                            # texels to a metre, as drawn
    ramps, bodies = Image.new('L', (big, big), 128), Image.new('L', (big, big), 128)
    ramp, body = ImageDraw.Draw(ramps), ImageDraw.Draw(bodies)
    for _ in range(44):
        length, width = rng.uniform(0.16, 0.26) * scale, rng.uniform(0.010, 0.018) * scale
        steps = 40
        along = np.linspace(0, 1, steps + 1)
        bend = rng.uniform(2.0, 3.6) * rng.choice((-1, 1))          # how far each half of the S turns, in radians
        heading = rng.uniform(0, 2 * np.pi) + bend * np.sin(2 * np.pi * along) / 2
        points = np.cumsum(np.stack([np.cos(heading), np.sin(heading)], 1) * length / steps, 0)
        points += rng.uniform(0, big, 2) - points.mean(0)
        normal = np.stack([-np.sin(heading), np.cos(heading)], 1)
        level = int(rng.uniform(170, 255))
        lanes = rng.uniform(-14, 14, 5)                             # the stroke's own brushing, in lanes along it
        for dx in (-big, 0, big):                                   # so that the tile repeats
            for dy in (-big, 0, big):
                for lane, tone in enumerate(lanes):
                    off = ((lane + 0.5) / len(lanes) - 0.5) * 0.045 * scale
                    line = [(q[0] + n[0] * off + dx, q[1] + n[1] * off + dy) for q, n in zip(points, normal)]
                    body.line(line, fill=int(128 + tone), width=int(0.045 * scale / len(lanes)) + 2, joint='curve')
                for j in range(RAMP):                               # across the stroke, from bright to dark
                    off = (j / (RAMP - 1) - 0.5) * 2 * width
                    line = [(q[0] + n[0] * off + dx, q[1] + n[1] * off + dy) for q, n in zip(points, normal)]
                    ramp.line(line, fill=int(128 + (0.5 - j / (RAMP - 1)) * level), joint='curve',
                              width=max(int(round(2 * width / (RAMP - 1))) + 1, 2))
    soft = lambda image, unit: ndimage.gaussian_filter(np.asarray(image.resize((size, size), Image.BOX), float) / unit,
                                                       1.2, mode='wrap')
    t, lane = soft(ramps, 128) - 1, soft(bodies, 128) - 1          # the stroke: -1 to 1; its lanes: -0.11 to 0.11
    broad = noise((size, size), 80, 1917)
    colour = np.array((138.0, 140.0, 142.0)) * (1 + 0.11 * t + 0.06 * lane + 0.02 * broad)[..., None]
    shine = ndimage.gaussian_filter(np.clip(150 * (1 + 0.55 * t + 0.4 * lane + 0.04 * broad), 40, 250), 1.5,
                                    mode='wrap')
    write_material(FOLDER, M, 'cowl', colour, np.zeros((size, size)),       # no relief: a JPEG's blocks show in the gloss
                   np.dstack((shine, shine, shine * 1.02)), 200, COWL)


def propeller(paths):
    """Paints the propeller's texture: each file's faces lie about its hub, the airscrew's axis along x. It is this
    aircraft's own painter, so that no change to another's reaches it: two woods by turns in a varnished orange-brown,
    as the Eindeckers' airscrews are in the photographs."""
    size = 2048
    faces = [f for path in paths for f in aeg.faces_of(path, 'propeller')]
    if not faces:
        return
    pos, nrm = aeg.raster(size, [uv for _, uv in faces], [p for p, _ in faces])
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
    walnut, ash = np.array((94.5, 49.3, 23.1)), np.array((126.0, 69.6, 29.4))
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
        height[nut] = 3 * (0.4 + aeg.bump(d[nut]))
    bore = plate & (radius < 0.028)
    colour[bore] = (24.0, 24.0, 25.0)
    shine[bore] = 40
    ring = plate & (np.abs(radius - 0.094) < 0.003)
    colour[ring] *= 0.6
    write_material(FOLDER, M, 'propeller', colour, height, np.dstack((shine,) * 3), gloss, (0.75, 1.25, 3.0))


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


def lay_lining(places):
    """The cockpit's lining: the fuselage's fabric from inside, by where it is along the fuselage (or across it, on
    what faces fore and aft) and how high."""
    out = []
    for p in places:
        n = np.abs(aeg.facing(p))
        run = p[:, ACROSS] if n[X] > max(n[UP], n[ACROSS]) else p[:, X]
        rise = p[:, ACROSS] if n[UP] > max(n[X], n[ACROSS]) else p[:, UP] - AXIS
        out.append(('lining', list(zip(run / BAY, rise + 0.5))))
    return out


def floor():
    """The cockpit's floor boards, which were orange pine: dark, worn wood, five boards to the half metre, their
    grain along the fuselage, scuffed pale where boots rub."""
    size = 512
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size
    grain, broad = noise((size, size), (1.5, 60), 1931), noise((size, size), 50, 1932)
    board = y * 5
    gap = np.clip(1 - np.minimum(board % 1, 1 - board % 1) / 0.04, 0, 1)
    each = np.random.default_rng(1933).uniform(-0.08, 0.08, 5)[np.floor(board).astype(int) % 5]
    tone = 1 + each + 0.10 * grain + 0.12 * np.clip(broad, 0, None) - 0.55 * gap
    colour = np.array((58.0, 44.0, 32.0)) * tone[..., None]
    write_material(FOLDER, M, 'floor', colour, 0.10 * grain - 0.8 * gap, np.full((size, size, 3), 26.0), 70,
                   (1.0, 1.0, 1.25))


def nose(path):
    """Two corrections to the nose's metal, where move() laid it. The panels and the deck behind the cowl's band are
    flat, and wrapped about the axis at the cowl's radius their turning was stretched into blotches: each takes its
    coordinates from the two axes that it lies along. And the cowl ahead of the band was shaded face by face, so that
    its spun curve showed creases: its normals are averaged at each vertex over the faces that meet there within 60
    degrees. Counts the faces changed."""
    body, rest = rewood.read_obj(path)
    read = lambda key, n: np.array([[float(a) for a in l.split()[1:n + 1]] for l in body if l.startswith(key + ' ')])
    v, vt, vn = read('v', 3), read('vt', 2), read('vn', 3)
    faces, material = [], None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + 'cowl':
            faces.append((k, [[int(a) for a in c.split('/')] for c in line.split()[1:]]))
    if not faces:
        return 0
    flat = [np.cross(v[c[1][0] - 1] - v[c[0][0] - 1], v[c[2][0] - 1] - v[c[0][0] - 1]) for _, c in faces]
    flat = [n / max(np.linalg.norm(n), 1e-12) for n in flat]
    meet = collections.defaultdict(list)                        # the faces at each place
    for i, (_, corners) in enumerate(faces):
        for c in corners:
            meet[tuple(np.round(v[c[0] - 1], 4))].append(i)
    fresh_vt, fresh_vn, changed, lines = [], [], 0, {}
    for i, (k, corners) in enumerate(faces):
        p = v[[c[0] - 1 for c in corners]]
        was = False
        if p[:, X].max() < BAND[0] + 0.002 and abs(flat[i][X]) <= 0.7:          # a panel, or the deck
            a = UP if abs(flat[i][ACROSS]) > abs(flat[i][UP]) else ACROSS
            uv = np.stack([p[:, X], p[:, a]], 1) / TURNED
            if np.abs(uv - vt[[c[1] - 1 for c in corners]]).max() > 1e-3:
                for c, one in zip(corners, uv):
                    fresh_vt.append('vt %.5f %.5f' % tuple(one))
                    c[1] = len(vt) + len(fresh_vt)
                was = True
        elif p[:, X].min() > BAND[0] - 0.002:                                    # the cowl
            for c in corners:
                near = [flat[j] for j in meet[tuple(np.round(v[c[0] - 1], 4))] if flat[j] @ flat[i] > 0.5]
                n = np.sum(near, 0)
                n /= max(np.linalg.norm(n), 1e-12)
                if np.abs(n - vn[c[2] - 1]).max() > 2e-3:
                    fresh_vn.append('vn %.4f %.4f %.4f' % tuple(n))
                    c[2] = len(vn) + len(fresh_vn)
                    was = True
        if was:
            changed += 1
            lines[k] = 'f ' + ' '.join('%d/%d/%d' % tuple(c) for c in corners)
    if not changed:
        return 0
    body = [lines.get(k, l) for k, l in enumerate(body)]
    last = max(i for i, l in enumerate(body) if l.startswith('vn ')) + 1
    body[last:last] = fresh_vn
    rewood.write_obj(path, body, rest, len(vt), fresh_vt, {})
    return changed


def board(path):
    """Lays the instrument board's sheet evenly. The source stretched it four to one, and on the wing that the board
    turns aft at the pilot's right its brushing fanned out: each face takes its place along the board, measured
    round that corner, and its height. Counts the faces changed."""
    body, rest = rewood.read_obj(path)
    read = lambda key, n: np.array([[float(a) for a in l.split()[1:n + 1]] for l in body if l.startswith(key + ' ')])
    v, vt = read('v', 3), read('vt', 2)
    fresh, lines, material = [], {}, None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + 'panel':
            corners = [[int(a) for a in c.split('/')] for c in line.split()[1:]]
            p = v[[c[0] - 1 for c in corners]]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            n /= max(np.linalg.norm(n), 1e-12)
            if abs(n[UP]) > 0.7:                                    # the board's lower edge
                uv = np.stack([p[:, ACROSS], p[:, X]], 1) / BOARD_TILE
            else:
                run = np.array((abs(n[ACROSS]), 0.0, abs(n[X])))    # along the board, level
                run /= np.linalg.norm(run)
                uv = np.stack([(p - CORNER) @ run + CORNER[ACROSS], p[:, UP]], 1) / BOARD_TILE
            if np.abs(uv - vt[[c[1] - 1 for c in corners]]).max() > 1e-3:
                for c, one in zip(corners, uv):
                    fresh.append('vt %.5f %.5f' % tuple(one))
                    c[1] = len(vt) + len(fresh)
                lines[k] = 'f ' + ' '.join('%d/%d/%d' % tuple(c) for c in corners)
    if lines:
        rewood.write_obj(path, [lines.get(k, l) for k, l in enumerate(body)], rest, len(vt), fresh, {})
    return len(lines)


def tubes(path):
    """Moves the airframe's steel tubes, which lay on the shared casting and read near-black, to this aircraft's own
    grey-green paint: every face of the casting behind the cowl's band. The engine's keep the casting."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    moved, material = [], None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == CAST:
            if v[[int(c.split('/')[0]) - 1 for c in line.split()[1:]], X].max() < BAND[0]:
                moved.append(k)
    if not moved:
        return 0
    gone = set(moved)
    kept = [l for k, l in enumerate(body) if k not in gone]
    kept = [l for i, l in enumerate(kept)
            if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
    while kept and not kept[-1]:
        kept.pop()
    open(path, 'w').write('\n'.join(kept + ['usemtl ' + M + 'tube'] + [body[k] for k in moved] + rest) + '\n')
    return len(moved)


def tube_paint():
    """Fokker's grey-green on steel tube, satin, a little uneven and chipped dark at random."""
    size = 256
    broad, fine = noise((size, size), 30, 1921), noise((size, size), 1.0, 1922)
    chips = np.clip(noise((size, size), 2.5, 1923) - 2.2, 0, 1)[..., None]
    colour = np.array(TUBE) * (1 + 0.05 * broad + 0.02 * fine)[..., None] * (1 - chips) + 45.0 * chips
    write_material(FOLDER, M, 'tube', colour, 0.05 * fine, np.full((size, size, 3), 70.0), 110, (0.6, 1.5, 1.5))


def lining():
    """The cockpit's sides as the cockpit of the reproduction 246/16 shows them (surfaces/fokker-e3.py): no timber,
    but the fuselage's doped linen seen from inside, darker and warmer than outside, behind its frame of steel tube:
    an upright each bay, in the grey-green that the original's frame is painted, and the bay's two crossed wires.
    One bay wide, a metre high."""
    w, h = 512, 1024
    y, x = np.mgrid[0:h, 0:w] + 0.5
    broad, weave = noise((h, w), 50, 1921), noise((h, w), 0.8, 1922)
    colour = np.array((112.0, 93.0, 62.0)) * (1 + 0.05 * broad + 0.02 * weave)[..., None]
    height = 0.05 * weave
    shine = np.full((h, w), 24.0)
    wires = Image.new('L', (w, h), 0)
    draw = ImageDraw.Draw(wires)
    for dx in (-w, 0, w):
        draw.line([(w / 4 + dx, 0.18 * h), (w / 4 + w + dx, 0.82 * h)], fill=255, width=3)
        draw.line([(w / 4 + dx, 0.82 * h), (w / 4 + w + dx, 0.18 * h)], fill=255, width=3)
    wire = ndimage.gaussian_filter(np.asarray(wires, float) / 255, 0.8)[..., None]
    colour = colour * (1 - wire) + np.array((38.0, 39.0, 40.0)) * wire
    across = (x - w / 4) / (0.012 / BAY * w)                        # the upright, 24 mm of tube
    tube = np.abs(across) < 1
    round_ = np.sqrt(np.clip(1 - across ** 2, 0, 1))
    colour[tube] = (np.array((88.0, 96.0, 84.0)) * (0.55 + 0.45 * round_)[..., None])[tube]
    shadow = np.clip(1 - np.abs(across - 1.6) / 1.2, 0, 1) * ~tube  # the tube's shadow on the fabric behind it
    colour *= (1 - 0.3 * shadow)[..., None]
    height = np.where(tube, 2.0 * round_, height)
    shine[tube] = 60
    write_material(FOLDER, M, 'lining', colour, height, np.dstack((shine, shine, shine)), np.where(tube, 150, 60),
                   LINEN)


def band(path):
    """The steel band round the cowling's aft edge, with its rivets, which the photographs show and the model lacks:
    a strip of faces of its own, 3 cm wide and 4 mm proud of the cowling, round the horseshoe from one lower edge to
    the other. The cowling's radius is found at each 3 degrees by a ray from the engine's axis."""
    body, rest = rewood.read_obj(path)
    if any(l == 'usemtl ' + M + 'band' for l in body + rest):
        return 0
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    counts = {k: sum(l.startswith(k + ' ') for l in body) for k in ('v', 'vt', 'vn')}
    tris, material, turn = [], None, 0.0
    for line in body:
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + 'cowl':
            f = [int(c.split('/')[0]) - 1 for c in line.split()[1:]]
            tris += [v[[f[0], f[k], f[k + 1]]] for k in range(1, len(f) - 1)]
    tris = np.array(tris)
    middle = tris.mean(1)
    out = middle - (middle[:, :1] * (1, 0, 0) + (0, AXIS, 0))
    turn = np.sign((np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]) * out).sum())   # the file's winding
    e1, e2 = tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]

    def radius(x, phi):
        """How far from the axis the cowling's outside is, or None where it is open."""
        way, origin = np.array((0, np.cos(phi), np.sin(phi))), np.array((x, AXIS, 0))
        h = np.cross(way, e2)
        a = (e1 * h).sum(1)
        ok = np.abs(a) > 1e-12
        f = 1 / np.where(ok, a, 1)
        s0 = origin - tris[:, 0]
        u = f * (s0 * h).sum(1)
        q = np.cross(s0, e1)
        w = f * (q @ way)
        t = (f * (e2 * q).sum(1))[ok & (u >= 0) & (w >= 0) & (u + w <= 1)]
        t = t[t > 0.3]
        return float(t.max()) if len(t) else None

    rows = []
    for phi in np.radians(np.arange(-117, 117.1, 3)):
        r = [radius(x, phi) for x in BAND]
        if None not in r:
            rows.append((phi, r))
    vs, vts, vns, faces, arc = [], [], [], [], 0.0
    for k, (phi, r) in enumerate(rows):
        if k:
            arc += (phi - rows[k - 1][0]) * (r[0] + r[1]) / 2
        for j, x in enumerate(BAND):
            vs.append('v %.5f %.5f %.5f 1 1 1' % (x, AXIS + (r[j] + 0.004) * np.cos(phi), (r[j] + 0.004) * np.sin(phi)))
            vts.append('vt %.5f %.5f' % (arc / RIVETS, j))
        vns.append('vn 0 %.4f %.4f' % (np.cos(phi), np.sin(phi)))
    for k in range(len(rows) - 1):
        a, b, c, d = 2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2             # aft, fore, next fore, next aft
        for tri in ((a, b, c), (a, c, d)):
            tri = tri if turn < 0 else tri[::-1]
            faces.append('f ' + ' '.join('%d/%d/%d' % (counts['v'] + i + 1, counts['vt'] + i + 1,
                                                       counts['vn'] + i // 2 + 1) for i in tri))
    for key, fresh in (('vn', vns), ('v', vs)):
        last = max(i for i, l in enumerate(body) if l.startswith(key + ' ')) + 1
        body[last:last] = fresh
    rewood.write_obj(path, body, rest, counts['vt'], vts, {M + 'band': faces})
    return len(faces)


def band_picture():
    """The band's steel, one rivet's length of it: a dull strip, a little darker than the cowling, a domed rivet."""
    w, h = 128, 64
    y, x = (np.mgrid[0:h, 0:w] + 0.5)
    d = np.hypot((x - w / 2) * RIVETS / w, (y - h / 2) * (BAND[1] - BAND[0]) / h) / 0.0045
    dome = np.sqrt(np.clip(1 - d ** 2, 0, 1))
    streak = noise((h, w), (1.0, 20), 1923)
    tone = 1 + 0.03 * streak - 0.25 * np.clip(1 - np.abs(d - 1.15) / 0.3, 0, 1) + 0.2 * dome
    edge = np.clip(np.minimum(y, h - y) / 4, 0, 1)                     # the strip's edges, turned down
    colour = np.array((78.0, 80.0, 82.0)) * (tone * (0.8 + 0.2 * edge))[..., None]
    shine = 80 * tone
    write_material(FOLDER, M, 'band', colour, 2.5 * dome + 0.5 * edge + 0.03 * streak,
                   np.dstack((shine, shine, shine)), np.full((h, w), 185.0), COWL)


def glass():
    """The windscreen, clear: the source tints its glass with the sheet's blue swatch, which the engine drew as a lilac
    film over the pilot. Its pictures keep their size and how far they are seen through, in a white that is barely
    cool: the sky's reflection is all that shows."""
    for name in ('texture_glass', 'interior_glass'):
        path = os.path.join(FOLDER, name + '.png')
        a = np.array(Image.open(path).convert('RGBA'))
        a[..., :3] = (238, 242, 244)
        Image.fromarray(a).save(path, optimize=True)


def gun(path):
    """The Spandau's body, which acborrow.py set here wearing the Albatros D.III's flat picture of it: to gun steel of
    this aircraft's own, as acgunmetal.py lays and wears it, so that the breech shows its shape. Its edges are left
    light and its hollows dark in the vertex colours. The jacket, with its holes, keeps the D.III's material."""
    acgunmetal.textures(FOLDER, M + 'gunsteel')
    body, rest = rewood.read_obj(path)
    rows = [k for k, l in enumerate(body) if l.startswith('v ')]
    v = np.array([[float(a) for a in body[k].split()[1:4]] for k in rows])
    count = sum(l.startswith('vt ') for l in body)
    mine, material = [], None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == SPANDAU:
            mine.append((k, [c.split('/') for c in line.split()[1:]]))
    if not mine:
        return 0
    faces = [[int(c[0]) - 1 for c in corners] for _, corners in mine]
    shade = acgunmetal.wear(v, faces)
    for i in sorted({i for f in faces for i in f}):
        parts = body[rows[i]].split()
        if len(parts) > 4:
            body[rows[i]] = ' '.join(parts[:4] + ['%.4g' % min(float(a) * shade[i], 1.0) for a in parts[4:7]])
    fresh, laid = [], []
    for (_, corners), f in zip(mine, faces):
        q = v[f]
        across = np.abs(np.cross(q[1] - q[0], q[2] - q[0]))
        a, b = [i for i in range(3) if i != int(np.argmax(across))]
        for c, one in zip(corners, q):
            fresh.append('vt %.5f %.5f' % (one[a] / acgunmetal.TILE, one[b] / acgunmetal.TILE))
            c[1] = str(count + len(fresh))
        laid.append('f ' + ' '.join('/'.join(c) for c in corners))
    gone = {k for k, _ in mine}
    kept = [l for k, l in enumerate(body) if k not in gone]
    kept = [l for i, l in enumerate(kept)
            if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
    rewood.write_obj(path, kept, rest, count, fresh, {M + 'gunsteel': laid})
    return len(laid)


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
        elif line.startswith('f ') and material in (SKIN, ENGINE, INTERIOR):
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            if material == INTERIOR:                    # interior/interieur, the sheet's oak: the lining
                top = (uv[:, 1] % 1 > 0.5).all()        # interior/planchet, its pine: the floor
                what = None if not top else 'lining' if (uv[:, 0] % 1 < 0.5).all() else \
                    'floor' if (uv[:, 0] % 1 > 0.5).all() else None
            else:
                what = 'engine' if material == ENGINE else kind(parts_of(at, uv), p, uv)
            if what:
                kinds[what].append((k, corners, p, uv))
    if not kinds:
        return {}
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        places, uvs = [f[2] for f in faces], [f[3] for f in faces]
        laid = {'nose': lay_nose, 'lining': lay_lining,
                'floor': lambda q: [('floor', [(c[X] / BAY, c[ACROSS] / BAY) for c in one]) for one in q], 'tail': lay_tail, 'wheel': lay_wheel,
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
    total['gun'] = gun(os.path.join(FOLDER, 'fokker-e3.obj'))
    total['band'] = band(os.path.join(FOLDER, 'fokker-e3.obj'))
    total['nose, laid flat or smoothed'] = nose(os.path.join(FOLDER, 'fokker-e3.obj'))
    total['board'] = board(os.path.join(FOLDER, 'fokker-e3.obj'))
    total['tube'] = sum(tubes(path) for path in paths if 'propeller' not in os.path.basename(path))
    total = +total
    band_picture()
    tube_paint()
    cowl()
    linen()
    lining()
    floor()
    glass()
    propeller([os.path.join(FOLDER, 'propeller.obj')])
    for file in glob.glob(os.path.join(FOLDER, 'oberursel-ui*')):          # the engine's sheet, which nothing wears
        if not any(ENGINE in open(p).read() for p in paths):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
