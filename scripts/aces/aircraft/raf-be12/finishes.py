#!/usr/bin/env python3
"""
Gives the parts of the B.E.12 that are not fabric materials of their own, in the shipped OBJs. Its conversion drew
them all from the two skins: the struts from four swatches of blotched wood, the wires from a column of texels, the
engine, the exhausts and the nose's panels from clouded greys that the relief turned to stone, the tyres and the
wheels' covers from one mottled picture.

- the nose's panels and the decking before the cockpit, where the skin draws them in metal: panels, the skin's own
  drawing of them (their rivets, joints, hinges and blister, where each face already samples it) in an even grey
  paint, without the clouds that the relief turned to stone;
- the rest of the nose, the engine's fairings and scoop, and the tank under the upper wing, which the skin draws
  stretched or not at all: cowl, the same grey paint, plain, with no relief;
- the interplane, cabane and undercarriage struts, the wing skids and the tail skid: the shared spruce, its grain
  along each;
- every wire: the shared gun steel; the control horns, the axle, the tail skid's pylon, the windscreen's frame and
  the airscrew's boss: the shared casting, a dark grey that takes the light as painted steel does;
- the engine's cylinders: the shared black enamel; its exhaust pipes: exhaust, burnt steel, plain and dull;
- the fuel line: the shared copper; the Lewis guns' stand: gun steel;
- the radiator's two cores: the shared radiator; the plate about them: cowl;
- the tyres: the shared rubber; the wheels' covers: cover, doped linen in the fuselage's khaki;
- the propeller: propeller, a picture from where each texel is on the blade, painted here.

    finishes.py [--survey]

Which part a face of a skin is of is read from the source model, by the texture coordinates of its corners; a wheel's
faces, which acwheels.py made again, by where they lie. Run with Python's -I, after the conversion's steps on the
OBJs and acleather.py, and before acsurfaces.py; needs numpy, scipy and Pillow, and the sources (ACES_SOURCES). Run
it again and only the textures are written, the same.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acaxes, acsurfaces, rewood
from acmaps import noise, write_material
from PIL import Image
from scipy import ndimage

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'raf-be12'))
SHEETS = os.path.join(os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources')), 'raf-be12', 'up')
DARK_PLY, LIGHT_PLY = (38.0, 21.0, 12.0), (51.0, 29.0, 15.0)    # the airscrew's mahogany, ply by ply
PLY = 0.02                                      # the propeller's plies, in metres
# A plain stretch of the lower wing's upper surface on the wings' sheet (u0, v0, u1, v1), and its texture
# coordinates a metre: the sheet draws 5.31 m of span on 996 of its 2048 texels.
PLAIN = (100 / 2048, 1 - 1350 / 2048, 900 / 2048, 1 - 1150 / 2048)
PLAIN_SCALE = 996 / 2048 / 5.31
GREY = (60.0, 64.0, 66.0)                       # the cowl's paint
# The part of the fuselage's sheet that holds every metal panel: its left half, its upper five eighths. The panels'
# picture is that part alone.
CROP = (0.5, 0.625)
M = 'aircraft/raf-be12/'
painters.FOLDER, painters.M = FOLDER, M                   # its propeller's picture, written here
FUSE, WINGS = M + 'be12_fuse', M + 'be12_wings'
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
CAST, BLUED, COPPER = 'aircraft/common/casting', 'aircraft/common/gunsteel', 'aircraft/common/copper'
RUBBER, SPRUCE, ENAMEL = 'aircraft/common/rubber', 'aircraft/common/spruce', 'aircraft/common/enamel'
SHEET = 0.5                                     # metres to one repeat of the cowl's paint, and of the exhaust's steel
NOSE = 2.8                                      # the fuselage ahead of this is the engine's panels, all metal
# Where the sheet's paint turns from metal to fabric on the decking before the cockpit: its u, and the rows that hold
# the decking. The model's triangles cross it, so they are cut there: whole ones zipped the two together.
JOINT, DECKING = 548 / 2048, (560, 840)
RADIATOR = 4.15                                 # ahead of this is the radiator
COVER = 0.275                                   # a wheel's cover reaches this far from its axle; the tyre lies beyond
# Each material of this aircraft's own: roughness and specularity. surfaces/raf-be12.py holds the same.
FINISH = {'cowl': (0.5, 2.0), 'panels': (0.75, 2.0), 'exhaust': (0.75, 1.5), 'cover': (1.0, 1.5),
          'propeller': (0.75, 3.0)}

# what each source part is laid as
KINDS = {
    'propeller': 'propeller', 'prophub': 'cast', 'propbol': 'blued',
    'upelev-cables': 'wires', 'lowelev-cables': 'wires', 'Rrudd-cable': 'wires', 'Lrudd-cable': 'wires',
    'LG-rigg': 'wires', 'L-landingrigg': 'wires', 'R-landingrigg': 'wires', 'flightcables': 'wires',
    'ruddhorn': 'cast', 'elevhorns': 'cast', 'axle': 'cast', 'tailstrut': 'cast', 'windshieldframe': 'cast',
    'tailskid': 'wood', 'LG-struts': 'wood', 'LGspreader': 'wood', 'rightwingskid': 'wood',
    'WingStrut1': 'wood', 'WingStrut2': 'wood', 'WingStrut3': 'wood', 'WingStrut4': 'wood', 'cabanes': 'wood',
    'hisso': 'engine', 'auxtank-fuelline': 'copper', 'aux-tank': 'cowl', 'carbfairing': 'cowl',
    'coverfairings': 'cowl', 'LewisStand': 'blued',
}


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


def parts_at(recipe, sheet):
    """The source's parts by the texels of a triangle's three corners, and by one corner's."""
    tri, at = collections.defaultdict(set), collections.defaultdict(set)
    for path, tris in acsurfaces.source_objects(recipe, sheet).items():
        name = path.split('/')[-1]
        for t in tris:
            tri[frozenset(texel(*c) for c in t)].add(name)
            for c in t:
                at[texel(*c)].add(name)
    return tri, at


def parts_of(found, uv):
    """The parts that a face may belong to: those with a triangle at its corners, else those at every corner."""
    tri, at = found
    key = frozenset(texel(*c) for c in uv)
    if tri.get(key):
        return tri[key]
    near = [set().union(*[at.get((x + dx, y + dy), set()) for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))])
            for x, y in key]
    return set.intersection(*near) if near else set()


def metal(skin, uv):
    """Whether the fuselage's skin paints a face as bare metal: grey, at most of the points sampled across it."""
    h, w = skin.shape[:2]
    weights = np.array([(4, 1, 1), (1, 4, 1), (1, 1, 4), (2, 2, 2), (3, 3, 0), (0, 3, 3), (3, 0, 3)]) / 6.0
    at = weights @ (np.asarray(uv) % 1)
    rgb = skin[((1 - at[:, 1]) * h).astype(int) % h, (at[:, 0] * w).astype(int) % w].astype(float)
    grey = (np.ptp(rgb, axis=1) < 0.16 * rgb.max(1) + 6) & (rgb.max(1) > 70)
    return grey.mean() > 0.5


# ---- laying each kind

def edge(p, uv):
    """Whether a face of the wings' fabric is one of the walls about a panel's edge (a leading or trailing edge's
    thickness, a tip's rim) that the source lays on a sliver of its sheet, stretched past 3 to 1 or on no texels at
    all: in the game they are barcodes of whatever the sliver crosses."""
    if abs(painters.facing(p)[UP]) > 0.5:
        return False
    t = np.array([uv[1] - uv[0], uv[2] - uv[0]]).T
    if abs(np.linalg.det(t)) < 1e-10:
        return True
    s = np.linalg.svd(np.array([p[1] - p[0], p[2] - p[0]]).T @ np.linalg.inv(t), compute_uv=False)
    return s[0] > 3 * max(s[1], 1e-9)


def lay_edge(places):
    """The walls about the wings' edges, each laid flat at the sheet's own texels a metre on a plain stretch of the
    lower wing's upper surface, its longer way along the span as the fabric's ribs run across it."""
    laid = []
    for p in places:
        i = int(np.argmax([np.linalg.norm(p[i] - p[(i + 1) % 3]) for i in range(3)]))
        a = p[(i + 1) % 3] - p[i]
        a = a / max(np.linalg.norm(a), 1e-12)
        n = painters.facing(p)
        b = np.cross(n, a)
        q = np.array([[np.dot(c - p.mean(0), a), np.dot(c - p.mean(0), b)] for c in p]) * PLAIN_SCALE
        # where along the plain stretch: by the face's own place along the span, so that neighbours differ
        u = PLAIN[0] + (0.15 + 0.7 * ((abs(p.mean(0)[ACROSS]) * 0.37) % 1)) * (PLAIN[2] - PLAIN[0])
        v = (PLAIN[1] + PLAIN[3]) / 2
        laid.append((WINGS, [(u + c[0], v + c[1]) for c in q]))
    return laid


def lay_panels(uvs):
    """The panels keep their places on the fuselage's sheet, in the part of it that is their picture."""
    return [('panels', [((u % 1) / CROP[0], ((v % 1) - (1 - CROP[1])) / CROP[1]) for u, v in uv]) for uv in uvs]


def decking(p, uv):
    """Whether a face of the fuselage's sheet is of the decking before the cockpit."""
    row = (1 - uv[:, 1] % 1) * 2048
    return (abs(painters.facing(p)[UP]) > 0.6 and 1.2 < p[:, X].mean() < 2.6
            and DECKING[0] < row.min() and row.max() < DECKING[1])


def core(p):
    """Whether a face of the radiator is one of its two cores, which stand proud of the plate about them."""
    across, up = np.abs(p[:, ACROSS]), p[:, UP]
    return (abs(painters.facing(p)[X]) > 0.9 and p[:, X].mean() > 4.219 and across.min() > 0.085
            and across.max() < 0.31 and up.max() < 0.14)


def seam(path):
    """Cuts the decking's triangles that cross the painted joint into ones that lie to one side of it or the other.
    How many were cut: none, once they have been."""
    body, rest = rewood.read_obj(path)
    of = lambda word: [l for l in body if l.startswith(word + ' ')]
    v, vt, vn = ([[float(a) for a in l.split()[1:]] for l in of(w)] for w in ('v', 'vt', 'vn'))
    new = dict(v=[], vt=[], vn=[])
    out, material, cut = [], None, 0
    for line in body:
        if line.startswith('usemtl '):
            material = line.split()[1]
        if not (line.startswith('f ') and material == FUSE):
            out.append(line)
            continue
        corners = [[int(a) - 1 for a in c.split('/')] for c in line.split()[1:]]
        p = np.array([v[c[0]][:3] for c in corners])
        uv = np.array([vt[c[1]] for c in corners])
        if not (decking(p, uv) and uv[:, 0].min() < JOINT - 1e-4 and uv[:, 0].max() > JOINT + 1e-4):
            out.append(line)
            continue
        cut += 1
        sides = ([], [])                              # forward of the joint, and aft of it
        for i, a in enumerate(corners):
            b = corners[(i + 1) % len(corners)]
            ua, ub = vt[a[1]][0] - JOINT, vt[b[1]][0] - JOINT
            word = '%d/%d/%d' % (a[0] + 1, a[1] + 1, a[2] + 1)
            if ua <= 0:
                sides[0].append(word)
            if ua >= 0:
                sides[1].append(word)
            if ua * ub < 0:
                t = ua / (ua - ub)
                mix = lambda rows, k: (1 - t) * np.array(rows[a[k]]) + t * np.array(rows[b[k]])
                normal = mix(vn, 2)
                new['v'].append('v ' + ' '.join('%.5f' % x for x in mix(v, 0)))
                new['vt'].append('vt %.6f %.6f' % tuple(mix(vt, 1)[:2]))
                new['vn'].append('vn %.5f %.5f %.5f' % tuple(normal / np.linalg.norm(normal)))
                word = '%d/%d/%d' % (len(v) + len(new['v']), len(vt) + len(new['vt']), len(vn) + len(new['vn']))
                sides[0].append(word)
                sides[1].append(word)
        for side in sides:
            out += ['f %s %s %s' % (side[0], side[k], side[k + 1]) for k in range(1, len(side) - 1)]
    if not cut:
        return 0
    for word in ('v', 'vn'):
        last = max(i for i, l in enumerate(out) if l.startswith(word + ' ')) + 1
        out[last:last] = new[word]
    rewood.write_obj(path, out, rest, len(vt), new['vt'], {})
    return cut


def mirror(path):
    """The source lays the right side's panel aft of the engine on a single row of the sheet: each of its corners takes
    its mirror's place, on the left side. How many faces did."""
    body, rest = rewood.read_obj(path)
    v = [[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')]
    vt = [[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')]
    faces, material = {}, None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == FUSE:
            corners = [c.split('/') for c in line.split()[1:]]
            p = np.array([v[int(c[0]) - 1] for c in corners])
            if abs(painters.facing(p)[ACROSS]) > 0.8 and p[:, X].min() > 2.9 and p[:, X].max() < 3.3:
                faces[k] = (corners, p, np.array([vt[int(c[1]) - 1] for c in corners]))
    at = lambda q: (round(q[X], 2), round(q[UP], 2))
    left = {at(q): c[1] for corners, p, uv in faces.values() if p[:, ACROSS].min() > 0 for c, q in zip(corners, p)}
    done = 0
    for k, (corners, p, uv) in faces.items():
        if p[:, ACROSS].max() < 0 and np.ptp(uv[:, 1]) * 2048 < 2 and all(at(q) in left for q in p):
            body[k] = 'f ' + ' '.join('/'.join((c[0], left[at(q)], c[2])) for c, q in zip(corners, p))
            done += 1
    if done:
        rewood.write_obj(path, body, rest, len(vt), [], {})
    return done


def lay_cowl(places):
    return [('cowl', painters.box(p, (SHEET, SHEET))) for p in places]


def lay_engine(places):
    """The engine, by its pieces: each bank of cylinders, a piece of over a hundred faces and under a metre, in the
    shared black enamel, as the R.A.F. 4a's iron cylinders were (the shared engine metal's rust reads as camouflage on
    so plain a block, and the casting as concrete); the exhaust pipe along each side of the fuselage, and its stubs, on burnt steel."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        some = [places[i] for i in part]
        size = np.ptp(np.concatenate(some), axis=0)
        if size[X] > 1.0 or len(part) < 50:
            laid = painters.lay_tile(some, M + 'exhaust', SHEET)
        else:
            laid = painters.lay_tile(some, ENAMEL)
        for i, one in zip(part, laid):
            out[i] = (one[0].replace(M, ''), one[1])
    return out


def lay_wheels(places):
    """The wheels' file: each wheel's cover, within COVER of its axle, flat across the wheel on doped linen; its tyre
    on rubber; whatever is small, the axle's ends and the hubs, on the casting."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        some = [places[i] for i in part]
        points = np.concatenate(some)
        middle = (points.min(0) + points.max(0)) / 2
        size = np.ptp(points, axis=0)
        if min(size[X], size[UP]) < 0.5:
            for i, laid in zip(part, painters.lay_tile(some, CAST)):
                out[i] = laid
            continue
        tyre = []
        for i in part:
            p = places[i]
            if np.hypot(p[:, X] - middle[X], p[:, UP] - middle[UP]).max() < COVER:
                out[i] = ('cover', [((q[X] - middle[X]) / 0.6 + 0.5, (q[UP] - middle[UP]) / 0.6 + 0.5) for q in p])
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
    'edge': lay_edge,
    'cowl': lay_cowl, 'engine': lay_engine, 'wheels': lay_wheels,
    'wood': lambda q: painters.lay_tile(q, SPRUCE), 'wires': lambda q: painters.lay_tile(q, BLUED),
    'cast': lambda q: painters.lay_tile(q, CAST), 'blued': lambda q: painters.lay_tile(q, BLUED),
    'copper': lambda q: painters.lay_tile(q, COPPER),
    'radiator': lambda q: painters.lay_tile(q, 'aircraft/common/radiator'),
}


# ---- the textures

def panels():
    """The metal panels' picture, from the fuselage's sheet: what the source draws finer than a few centimetres (the
    rivets, the joints between panels, the hinges, the blister's edge) is kept, as light and dark on the cowl's grey
    and as relief; its clouds of white and dark, broader than that, are not."""
    sheet = np.asarray(Image.open(os.path.join(SHEETS, 'be12_fuse.png')).convert('L'), float)
    h, w = sheet.shape
    part = sheet[:int(h * CROP[1]), :int(w * CROP[0])]
    fine = part / np.maximum(ndimage.gaussian_filter(part, 10.0 * w / 2048), 8.0)
    fine = np.clip(ndimage.gaussian_filter(fine, 0.7), 0.55, 1.08)      # its white scratches read as chipped paint
    broad = noise(part.shape, 80, 1920)
    colour = np.array(GREY) * (fine * (1 + 0.02 * broad))[..., None]
    shine = 46.0 * np.clip(fine, 0.7, 1.2)
    write_material(FOLDER, M, 'panels', colour, 0.6 * (fine - 1), np.dstack((shine,) * 3),
                   np.full(part.shape, 140.0), FINISH['panels'])


def propeller(paths):
    """Paints the propeller's texture: each file's faces lie about its hub, the airscrew's axis along x. It is this
    aircraft's own painter (the Albatros C.III's, word for word, with woods of its own), so that no other aircraft's
    change of plies or grain reaches it: a dark red-brown varnished mahogany, its plies close in tone, as the B.E.2e
    replicas' (be2e-replica-a2943-a)."""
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
    walnut, ash = np.array(DARK_PLY), np.array(LIGHT_PLY)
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


def cowl():
    """The engine's panels: grey paint on sheet metal, smooth. Clouded faintly and broadly, so that a face laid flat
    beside another shows no seam; no relief at all, which a face-by-face mapping would turn to flecks."""
    size = 256
    broad = noise((size, size), 60, 1916)
    colour = np.array(GREY) * (1 + 0.02 * broad)[..., None]
    write_material(FOLDER, M, 'cowl', colour, np.zeros((size, size)), np.full((size, size, 3), 46.0),
                   np.full((size, size), 140.0), FINISH['cowl'])


def exhaust():
    """An exhaust pipe's steel: burnt dark brown, even, with a faint fine grain and no patches, which a tile that
    repeats along a thin pipe shows as rings."""
    size = 256
    fine = noise((size, size), 1.5, 1917)
    colour = np.array((36.0, 30.0, 27.0)) * (1 + 0.03 * fine)[..., None]
    write_material(FOLDER, M, 'exhaust', colour, 0.05 * fine, np.full((size, size, 3), 30.0),
                   np.full((size, size), 90.0), FINISH['exhaust'])


def cover():
    """A wheel's cover: plain linen in a pale grey dope, as the period B.E.12's (be12-period-q63795) and the replicas'
    are light, with a faint weave and a little dust to the rim."""
    size = 512
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size - 0.5
    radius = np.hypot(x, y) / 0.5
    broad, weave = noise((size, size), 40, 1918), noise((size, size), 0.8, 1919)
    tone = 1 + 0.03 * broad + 0.012 * weave - 0.05 * np.clip((radius - 0.6) / 0.4, 0, 1) ** 2
    colour = np.array((138.0, 134.0, 120.0)) * tone[..., None]
    write_material(FOLDER, M, 'cover', colour, 0.06 * weave, np.full((size, size, 3), 28.0),
                   np.full((size, size), 60.0), FINISH['cover'])


# ---- moving the faces

def move(path, found, skin, survey):
    """Moves one file's faces to the materials that their kinds take; counts them by kind."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    wheels = os.path.basename(path) == 'wheels.obj'
    kinds, material = collections.defaultdict(list), None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material in (FUSE, WINGS):
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            parts = parts_of(found[material], uv)
            what = {KINDS.get(part) for part in parts}
            what = what.pop() if len(what) == 1 else None
            if wheels and material == FUSE:
                what = 'wheels'
            elif material == FUSE and p[:, X].min() > RADIATOR and p[:, UP].max() < 0.14:     # below its header
                what = 'radiator' if core(p) else 'cowl'
            elif material == FUSE and decking(p, uv) and uv[:, 0].max() <= JOINT + 1e-4:
                what = 'panels'
            elif parts == {'fuselage'} and p[:, X].mean() > 1.3 and metal(skin, uv):
                what = 'panels' if (uv[:, 0] % 1).max() < CROP[0] and (uv[:, 1] % 1).min() > 1 - CROP[1] else 'cowl'
            elif parts == {'fuselage'} and p[:, X].min() > NOSE and abs(painters.facing(p)[X]) < 0.7:
                what = 'cowl'
            if not what and material == WINGS and len(corners) == 3 and edge(p, uv):
                what = 'edge'
            if what:
                kinds[what].append((k, corners, p, uv))
    if not kinds:
        return {}
    if survey:
        for what, faces in sorted(kinds.items()):
            places = [f[2] for f in faces]
            for part in painters.pieces(places):
                points = np.concatenate([places[i] for i in part])
                print('%-18s %-10s %5d faces  %s  %s' % (os.path.basename(path), what, len(part),
                                                         np.round(points.min(0), 2), np.round(points.max(0), 2)))
        return {}
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        places, uvs = [f[2] for f in faces], [f[3] for f in faces]
        laid = lay_propeller(uvs) if what == 'propeller' else lay_panels(uvs) if what == 'panels' else LAY[what](places)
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


def centre(path):
    """The airscrew's boss, round about its axis: the source's two round pieces stand 2 and 2.7 mm off the line that
    they turn about, and wobble. Each piece that is round (acaxes.py's test) is moved whole onto the axis."""
    lines = open(path).read().split('\n')
    rows = [k for k, l in enumerate(lines) if l.startswith('v ')]
    v = np.array([[float(a) for a in lines[k].split()[1:4]] for k in rows])
    faces = [[int(c.split('/')[0]) - 1 for c in l.split()[1:]] for l in lines if l.startswith('f ')]
    key, parent = {}, []

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    ids = []
    for q in v:
        k = tuple(np.round(q, 5))
        if k not in key:
            key[k] = len(parent)
            parent.append(len(parent))
        ids.append(key[k])
    for f in faces:
        for a, b in zip(f, f[1:]):
            parent[find(ids[a])] = find(ids[b])
    groups = collections.defaultdict(set)
    for f in faces:
        groups[find(ids[f[0]])].update(f)
    moved = 0
    for group in groups.values():
        index = sorted(group)
        found = acaxes.round_mesh(v[index][:, (UP, ACROSS)])
        if found and np.linalg.norm(found[0]) > 0.0002:
            v[index, UP] -= found[0][0]
            v[index, ACROSS] -= found[0][1]
            moved += 1
    if moved:
        for k, q in zip(rows, v):
            lines[k] = ' '.join(['v'] + ['%.6f' % a for a in q] + lines[k].split()[4:])
        open(path, 'w').write('\n'.join(lines))
    return moved


def main():
    survey = sys.argv[1:] == ['--survey']
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'raf-be12.py'))
    recipe.DROPS = [r'^rafbe12/propdisk$']          # the recipe drops the parts that this moves: here they are wanted
    found = {FUSE: parts_at(recipe, 'be12_fuse.png'), WINGS: parts_at(recipe, 'be12_wings.png')}
    skin = np.asarray(Image.open(os.path.join(SHEETS, 'be12_fuse.png')).convert('RGB'))
    total = collections.Counter()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        total['cut at the joint'] += 0 if survey else seam(path)
        total['mirrored'] += 0 if survey else mirror(path)
        total.update(move(path, found, skin, survey))
    if survey:
        return
    cowl()
    panels()
    exhaust()
    cover()
    propeller([os.path.join(FOLDER, 'propeller.obj')])
    total['pieces of the boss centred'] = centre(os.path.join(FOLDER, 'propeller-hub.obj'))
    total = +total
    print(', '.join('%d %s' % (n, what if ' ' in what else what + ' faces') for what, n in sorted(total.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
