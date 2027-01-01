#!/usr/bin/env python3
"""
Gives the parts of the Sopwith Pup that are not fabric materials of their own, in the shipped OBJs. Its conversion
gave the Le Rhône, the cowling's inside, the wires and the gun one flat colour each, drew the cowling and the nose's
panels on the fuselage's fabric skin, pale and streaked, and the struts, tyres and wheel covers on the fittings',
orange under black speckle.

- the cowling and the nose's sheet panels: cowl, spun aluminium of this aircraft's own, dark, pitted and scuffed,
  wrapped about the engine's axis;
- the Le Rhône: its cylinders and their fins, the rockers and the airscrew's plates on the shared gun steel, its
  crankcase, back plate and plugs on the shared casting, its induction pipes on the shared copper;
- the wires on the shared gun steel, the strut sockets, horns, hub caps and axle on the shared casting;
- the Vickers on the shared gun steel, its water jacket on jacket, fluted steel unrolled about it;
- the interplane and cabane struts, the wingtip skids and the tail skid on the shared spruce, the grain along
  each; the undercarriage's legs on the shared black enamel;
- the tyres on the shared rubber, and the wheels' covers on disc, doped fabric in the wings' khaki;
- the propeller: a picture from where each texel is on the blade, as acpainters.py paints one,
  in dark varnished mahogany, near black, as 9917's is;
- the plywood decking about the cockpit, which the source paints as fabric: deck, varnished ply.

    finishes.py

Every texel is computed: nothing is drawn from another image. Run with Python's -I, after acsurfaces.py and
acdetail.py and before acocclusion.py; needs numpy, scipy and Pillow. Run it again and only the textures are
written, the same.
"""
import glob, importlib.util, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
from acmaps import noise
import acrelief
from materials import emptied

_spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(painters)

ROOT = os.path.normpath(os.path.join(SCRIPTS, '..', '..'))
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-pup')
CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-pup')
M = 'aircraft/sopwith-pup/'
painters.FOLDER, painters.M = FOLDER, M                   # its propeller's picture, written here
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
CAST, BLUED, COPPER, RUBBER = 'aircraft/common/casting', 'aircraft/common/gunsteel', 'aircraft/common/copper', 'aircraft/common/rubber'
ENAMEL = 'aircraft/common/enamel'
SPRUCE, GRAIN = 'aircraft/common/spruce', 1.6             # the shared spruce, and the metres that its tile covers
AXIS = 0.14                                     # the engine's axis, above the OBJ's origin
SHEET = 0.5                                     # metres to one repeat of the cowl's aluminium
ROUND = 5 * SHEET / (2 * np.pi)                 # the radius that it is wrapped at: five repeats about the nose
BAND = 1 - 1072 / 2048.0                        # the fuselage skin's sheet metal lies under this v (atlas.json)

# Each material's roughness and specularity. surfaces/sopwith-pup.py holds the same.
FINISH = {'jacket': (1.0, 2.0), 'cowl': (0.5, 2.0), 'disc': (1.0, 1.25), 'propeller': (0.75, 3.0),
          'deck': (0.75, 2.5)}
painters.FINISH = dict(painters.FINISH, **FINISH)
# what each one's shine is multiplied by, to make its specularmap's reflectance (acpainters.write_scaled)
painters.GAIN = dict(painters.GAIN, **{'jacket': 1.5, 'cowl': 1.75, 'disc': 1.0, 'propeller': 1.25, 'deck': 1.25})
DOPE = (52.0, 50.0, 46.0)                       # the wheel covers' dark grey-brown dope (shuttleworth-9917-b.jpg, -c.jpg)
PLY = 0.02                                      # a ply of the propeller's wood, in metres
MAHOGANY = (34.0, 18.0, 10.0)                   # the propeller's wood: 9917's is nearly black
INTERIOR = 1 - 560 / 2048                       # the fittings' skin above this v is the cockpit's inside (atlas.json)
BOARD = (1.16, 1.30)                            # the instrument board's face to the bulkhead behind it, along x
DIAL = 1.7                                      # how much wider each instrument is than the source's
DECK = ((0.55, 1.50), 0.45)                     # the plywood decking about the cockpit: along x, and above this
# the conversion's flat materials that nothing wears after this
FLAT = ('iron', 'alloy', 'brass', 'gun')


# ---- the pictures

def cowl():
    """Spun aluminium, a tile half a metre square: far darker than it looks in the sun, its brushing about the nose
    (along v) and broad clouding, pitted, scratched and scuffed (Jay, 25 December: as the Camel's and the Snipe's)."""
    size = 512
    brushed, broad = noise((size, size), (30, 1.2), 1916), noise((size, size), 80, 1917)
    height, grime, mark = acrelief.worn((size, size), size / SHEET, 1918)
    worn = 1 - 0.2 * grime + 0.07 * mark
    colour = np.array((80.0, 82.0, 84.0)) * ((1 + 0.012 * brushed + 0.05 * broad) * worn)[..., None]
    shine = 118 * (1 + 0.03 * brushed + 0.06 * broad) * worn
    painters.write_scaled(FOLDER, M, 'cowl', colour, height, np.dstack((shine, shine, shine * 1.02)),
                   188 + 4 * broad - 50 * grime, FINISH['cowl'])


def disc():
    """A wheel cover's doped fabric, 60 cm across, in plain dark grey-brown: clouded, a soft weave, a little dust toward
    the rim, hardly a shine."""
    size = 512
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size - 0.5
    radius = np.hypot(x, y) / 0.5
    broad, weave = noise((size, size), 40, 1965), noise((size, size), 0.8, 1966)
    tone = 1 + 0.04 * broad + 0.012 * weave - 0.05 * np.clip((radius - 0.6) / 0.4, 0, 1) ** 2
    painters.write_scaled(FOLDER, M, 'disc', np.array(DOPE) * tone[..., None], 0.06 * weave,
                   np.full((size, size, 3), 30.0), 70, FINISH['disc'])


def jacket():
    """The Vickers' water jacket unrolled: once about it across v, and along it in u. Dark steel, fluted along its
    length, a plain band at each end and the muzzle's cup beyond; a filler plug's ring near the breech."""
    w, h = 1024, 256
    u, v = painters.grid(w, h)
    broad, streak = noise((h, w), 30, 1951), noise((h, w), (2, 40), 1952)
    flute = 0.5 + 0.5 * np.cos(2 * np.pi * 14 * v)                  # fourteen flutes about it
    fluted = (u > 0.10) & (u < 0.84)
    tone = 1 + 0.05 * broad + 0.03 * streak
    colour = np.array((40.0, 40.0, 42.0)) * tone[..., None]
    colour[fluted] *= (0.78 + 0.3 * flute[fluted])[..., None]
    height = np.where(fluted, 1.6 * flute, 1.0)
    shine = 70 * tone * np.where(fluted, 0.8 + 0.35 * flute, 1.0)
    for at in (0.10, 0.84, 0.93):                                   # the bands' edges, and the cup's
        d = np.abs(u - at) / 0.006
        edge = d < 1
        height[edge] += 1.2 * painters.bump(d[edge])
        colour[edge] *= 1.2
    painters.write_scaled(FOLDER, M, 'jacket', colour, height, np.dstack((shine,) * 3), 186 + 4 * broad, FINISH['jacket'])


def deck():
    """Varnished plywood, a tile a metre square, as 9917's decking is: orange brown, its grain along u faint and
    broad, clouded, a clear sheen, hardly a relief."""
    size = 512
    grain, figure = noise((size, size), (1.5, 60), 1931), noise((size, size), (14, 120), 1932)
    broad = noise((size, size), 60, 1933)
    colour = np.array((102.0, 60.0, 27.0)) * (1 + 0.05 * grain + 0.07 * figure + 0.04 * broad)[..., None]
    painters.write_scaled(FOLDER, M, 'deck', colour, 0.03 * grain, np.dstack((52 * (1 + 0.05 * figure),) * 3),
                   190 + 5 * broad, FINISH['deck'])


def propeller(paths):
    """Paints the propeller's texture: each file's faces lie about its hub, the airscrew's axis along x. It is this
    aircraft's own painter, so that no other's change of wood reaches it: dark varnished mahogany, nearly black,
    its plies a shade apart, as 9917's is (shuttleworth-9917-c.jpg and -e.jpg). No relief, and little shine on the
    wood: the blades' many small charts turn a slope from one to the next, which broke the highlight into flecks."""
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
    # the plies, through the blade: a shade apart, a faint glue line between
    t = pos[..., X] / PLY + 0.06 * figure
    k, f = np.floor(t), t - np.floor(t)
    edge = np.minimum(f, 1 - f)
    walnut, ash = np.array(MAHOGANY) * 0.94, np.array(MAHOGANY) * 1.06
    colour = np.where((k % 2 == 0)[..., None], walnut, ash) * (1 + 0.05 * rings + 0.02 * fibres + 0.05 * figure)[..., None]
    glue = np.clip(1 - edge / 0.06, 0, 1)
    colour *= (1 - 0.08 * glue)[..., None]
    shine = 34 * (1 + 0.03 * figure)
    gloss = 205 + 6 * figure
    height = np.zeros(fibres.shape)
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
    bore = plate & (radius < 0.028)
    colour[bore] = (24.0, 24.0, 25.0)
    shine[bore] = 40
    ring = plate & (np.abs(radius - 0.094) < 0.003)
    colour[ring] *= 0.6
    painters.write_scaled(FOLDER, M, 'propeller', colour, height, np.dstack((shine,) * 3), gloss, FINISH['propeller'])


def lay_sheet(places):
    """The cowling and the panels, wrapped about the engine's axis at one radius, so that the aluminium runs on
    from panel to panel; what faces ahead or aft, flat."""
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


def lay_wood(some, k):
    """A strut's faces on the spruce: u along it, v about it at the wood's own scale, the seam where the angle
    turns over; each strut starts elsewhere on the tile."""
    points = np.concatenate(some)
    middle = points.mean(0)
    axes = np.linalg.svd(points - middle, full_matrices=False)[2]
    c = points - middle
    around = np.hypot(c @ axes[1], c @ axes[2]).mean()
    out = []
    for p in some:
        q = p - middle
        phi = painters.about(q, axes[1], axes[2]) * 2 * np.pi
        out.append((SPRUCE, list(zip(q @ axes[0] / GRAIN + 0.37 * k, phi * around / GRAIN + 0.23 * k))))
    return out


def tiled(places, part, material, out):
    for i, laid in zip(part, painters.lay_tile([places[i] for i in part], material)):
        out[i] = laid


def sized(places, part):
    points = np.concatenate([places[i] for i in part])
    return (points.min(0) + points.max(0)) / 2, np.ptp(points, axis=0)


def lay_fuselage(places, uvs, clean):
    """The fuselage skin's sheet metal: the faces in its metal band whose texel of the clean skin is the source's
    pale grey. The linen and the wood beside them stay. The fuselage's top about the cockpit goes by place, each
    face by its middle: plywood decking back of DECK's far end, the grain along the fuselage, and sheet metal ahead
    of it. A face goes whole, so where a row of faces straddles an edge it is left in teeth: mend.py straightens
    those."""
    size = clean.shape[0]
    (x0, x1), floor = DECK
    out = [None] * len(places)
    mine = []
    for i, uv in enumerate(uvs):
        u, v = np.mean(uv, axis=0)
        rgb = clean[min(size - 1, int((1 - v) * size)), min(size - 1, int(u * size))]
        p = places[i]
        middle = p.mean(0)
        top = middle[UP] > 0.47 or (middle[UP] > floor and rgb.max() < 135)
        if top and x1 <= middle[X] < 1.8:
            mine.append(i)
        elif top and x0 < middle[X] < x1:
            out[i] = ('deck', [(q[X], q[ACROSS] + q[UP]) for q in p])
        elif v < BAND and np.ptp(rgb) < 32 and rgb.min() > 110:
            mine.append(i)
    for i, laid in zip(mine, lay_sheet([places[i] for i in mine])):
        out[i] = laid
    return out


def lay_alloy(places, uvs):
    """The alloy's faces: the cowling's large pieces on its aluminium; the wires, thin and long, on gun steel; the
    sockets, horns, bolts and caps on the casting."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        middle, size = sized(places, part)
        if len(part) > 1000:
            for i, laid in zip(part, lay_sheet([places[i] for i in part])):
                out[i] = laid
        else:
            thin = max(np.ptp(places[i], axis=0).min() for i in part) < 0.012 and size.max() > 0.5
            tiled(places, part, BLUED if thin and len(part) < 100 else CAST, out)
    return out


def lay_iron(places, uvs):
    """The Le Rhône, in dark steel: its cylinders with their fins, its crankcase, back plate and rockers and the
    airscrew's plates on gun steel, which is smooth (the casting's mottle read as fur on the round crankcase); the
    pushrods and the plugs, thin, on the casting's grey."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        tiled(places, part, CAST if len(part) < 160 else BLUED, out)
    return out


def lay_all(material):
    def lay(places, uvs):
        out = [None] * len(places)
        tiled(places, list(range(len(places))), material, out)
        return out
    return lay


def lay_gun(places, uvs):
    """The Vickers: its water jacket, the longest piece, unrolled on jacket, its ends flat on gun steel; the breech
    and the rest on gun steel."""
    out = [None] * len(places)
    parts = painters.pieces(places)
    longest = max(parts, key=lambda part: sized(places, part)[1][X])
    for part in parts:
        tiled(places, part, BLUED, out)
        if part is not longest:
            continue
        points = np.concatenate([places[i] for i in part])
        middle = (points.min(0) + points.max(0)) / 2
        x0, x1 = points[:, X].min(), points[:, X].max()
        for i in part:
            p = places[i]
            if abs(painters.facing(p)[X]) < 0.8:
                out[i] = ('jacket', list(zip((p[:, X] - x0) / (x1 - x0),
                                             painters.about(p - middle, np.eye(3)[UP], np.eye(3)[ACROSS]) + 0.5)))
    return out


def lay_wheels(places, uvs):
    """A wheel file's fittings: the tyres, rings 70 cm across, on rubber; the covers, cones 57 cm across, on doped
    fabric, flat along the axle."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        middle, size = sized(places, part)
        if min(size[X], size[UP]) > 0.65:
            tiled(places, part, RUBBER, out)
        elif min(size[X], size[UP]) > 0.4:
            for i in part:
                out[i] = ('disc', [((q[X] - middle[X]) / 0.6 + 0.5, (q[UP] - middle[UP]) / 0.6 + 0.5)
                                   for q in places[i]])
    return out


def lay_struts(places, uvs):
    """A wing file's fittings: the interplane and cabane struts and the wingtip skids, long and of few faces, on
    spruce; the undercarriage's legs on black enamel; the axle and what else is there on the casting."""
    out = [None] * len(places)
    for k, part in enumerate(painters.pieces(places)):
        middle, size = sized(places, part)
        some = [places[i] for i in part]
        if len(part) <= 56 and size.max() > 0.4 and middle[UP] < -0.3 and abs(middle[ACROSS]) < 1.0:
            tiled(places, part, ENAMEL, out)            # the undercarriage's legs: black, as 9917's and N5182's are
        elif len(part) <= 56 and size.max() > 0.4:
            for i, laid in zip(part, lay_wood(some, k)):
                out[i] = laid
        else:
            tiled(places, part, CAST, out)
    return out


def lay_tail(places, uvs):
    """The tail's fittings: the skid, the piece that lies along the fuselage, on spruce; its post and plate on the
    casting."""
    out = [None] * len(places)
    for k, part in enumerate(painters.pieces(places)):
        middle, size = sized(places, part)
        if size[X] > 0.3:
            for i, laid in zip(part, lay_wood([places[i] for i in part], k)):
                out[i] = laid
        else:
            tiled(places, part, CAST, out)
    return out


def lay_airframe(places, uvs):
    """The airframe's fittings outside the cockpit: the axle's spreader, under the fuselage, on the casting, and
    the airscrew's boss and the windscreen's frame on gun steel; the centre section's bare ribs and spars on
    spruce; the instrument board and its bulkhead on plywood. The rest of the cockpit stays on its skin."""
    out = [None] * len(places)
    for k, part in enumerate(painters.pieces(places)):
        middle, size = sized(places, part)
        if middle[UP] > 1.0 and len(part) <= 120 and size.max() > 0.4:
            # the centre section's bare ribs and spars, over the pilot's head: spruce, the grain along each
            for i, laid in zip(part, lay_wood([places[i] for i in part], k)):
                out[i] = laid
        elif middle[UP] < -0.9:
            tiled(places, part, CAST, out)
        elif middle[X] > 2.8:
            tiled(places, part, BLUED, out)
        elif middle[UP] > 0.68 and 1.2 < middle[X] < 1.45 and len(part) <= 72:
            tiled(places, part, BLUED, out)             # the windscreen's frame, which drew as black and white noise
    # the instrument board and the bulkhead behind it, as the pilot sees them: plywood, not the source's brown
    # smear. The coaming passes through the same place and stays leather: it is drawn in the skin's leather band.
    for i, (p, uv) in enumerate(zip(places, uvs)):
        middle = p.mean(0)
        if out[i] is None and np.mean(uv, axis=0)[1] > INTERIOR and BOARD[0] < middle[X] < BOARD[1] \
                and abs(middle[ACROSS]) < 0.34 and 0.2 < middle[UP] < 0.7 \
                and (painters.facing(p)[X] < -0.7 or middle[X] < BOARD[0] + 0.05):
            out[i] = ('deck', [(q[UP] + 0.31, q[ACROSS] + q[X] + 0.17) for q in p])
    return out


def dials(path):
    """Brings the airframe's three instruments out of the board, which the source sets them 2 cm behind, where
    nobody sees them, and makes each 9 cm across, as a Pup's tachometer and airspeed indicator are, from 5."""
    lines = open(path).read().split('\n')
    index = [k for k, l in enumerate(lines) if l.startswith('v ')]
    used, material = set(), None
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + 'dials':
            used.update(int(c.split('/')[0]) - 1 for c in line.split()[1:])
    used = sorted(used)
    v = np.array([[float(a) for a in lines[index[i]].split()[1:4]] for i in used])
    if not len(v) or v[:, X].min() < BOARD[0] + 0.02:
        return
    which = np.rint(v[:, ACROSS] / 0.1).astype(int)             # the three stand 10 cm apart
    for k in np.unique(which):
        some = which == k
        middle = (v[some].min(0) + v[some].max(0)) / 2
        v[some] = middle + (v[some] - middle) * (1.0, DIAL, DIAL)
    v[:, X] -= v[:, X].min() - (BOARD[0] + 0.005)               # their glasses 1.5 cm proud of the board's face
    for i, at in zip(used, v):
        lines[index[i]] = ' '.join(['v'] + ['%.5f' % a for a in at] + lines[index[i]].split()[4:])
    open(path, 'w').write('\n'.join(lines))


def lay_propeller(places, uvs):
    """The propeller keeps its texture coordinates: its picture is painted over them."""
    return [None] * len(places)


def move(path, source, lay):
    """Moves a file's faces of one material to those that `lay(places, uvs)` gives each, at the texture
    coordinates it gives; a face that it gives nothing stays. No group is left empty."""
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    mine, material = {}, None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + source:
            mine[k] = [c.split('/') for c in line.split()[1:]]
    if not mine:
        return 0
    laid = dict(zip(mine, lay([v[[int(c[0]) - 1 for c in corners]] for corners in mine.values()],
                              [vt[[int(c[1]) - 1 for c in corners]] for corners in mine.values()])))
    mapped, groups = [], {}
    for k, corners in mine.items():
        if laid[k] is None:
            continue
        target, uv = laid[k]
        for c, at in zip(corners, uv):
            mapped.append('vt %.5f %.5f' % tuple(at))
            c[1] = str(len(vt) + len(mapped))
        groups.setdefault(target if '/' in target else M + target, []).append(
            'f ' + ' '.join('/'.join(c) for c in corners))
    if not groups:
        return 0
    kept = [l for k, l in enumerate(lines) if laid.get(k) is None]
    kept = [l for i, l in enumerate(kept) if not (l.startswith('usemtl ') and emptied(kept, i))]
    while kept and not kept[-1]:
        kept.pop()
    kept += mapped
    for target in sorted(groups):
        kept += ['usemtl ' + target] + groups[target]
    open(path, 'w').write('\n'.join(kept) + '\n')
    return sum(len(faces) for faces in groups.values())


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    cowl()
    disc()
    deck()
    jacket()
    propeller([p for p in paths if os.path.basename(p).startswith('propeller')])
    clean = np.asarray(Image.open(os.path.join(CLEAN, 'fuselage.jpg')).convert('RGB')).astype(int)
    total = {}
    for path in paths:
        name = os.path.basename(path)
        steps = [('fuselage', lambda p, uv: lay_fuselage(p, uv, clean)), ('alloy', lay_alloy), ('iron', lay_iron),
                 ('brass', lay_all(COPPER)), ('gun', lay_gun)]
        if name.startswith('wheels'):
            steps.append(('fittings', lay_wheels))
        elif name.startswith('wing-'):
            steps.append(('fittings', lay_struts))
        elif name == 'tail.obj':
            steps.append(('fittings', lay_tail))
        elif name == 'sopwith-pup.obj':
            steps.append(('fittings', lay_airframe))
        for source, lay in steps:
            total[source] = total.get(source, 0) + move(path, source, lay)
        if name == 'sopwith-pup.obj':
            dials(path)
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the finishes have their textures')


if __name__ == '__main__':
    main()
