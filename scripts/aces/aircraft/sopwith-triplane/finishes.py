#!/usr/bin/env python3
"""
Gives the parts of the Sopwith Triplane that are not fabric materials of their own, in the shipped OBJs. Its source
paints everything from swatches of a palette (surfaces/sopwith-triplane.py): the struts from one photograph of wood
whose grain ran across half of them, the wires from a near-white point, the cowl, fin, undercarriage and fittings
from one flat black, the tyres from a sheet of tread that read as brickwork.

- the wires and their turnbuckles, and the round rods that sampled the fabric's sheets (rods()): the shared gun
  steel;
- the struts, the cabane and the tail skid (the fuselage's wood swatch): the shared spruce, its grain along each;
- the cowl, the nose's panels and the deck ahead of the cockpit, which sampled the black swatch: cowl, bare aluminium
  gone dull, of this aircraft's own, with no relief; the fin and the wheels' covers: fin and covers, the fuselage's
  khaki as a plain paint (both wear the picture olive). Each is a material of its own so that a livery's .skin can
  put it in black, as the Black Flight's are: SWAPS, which main() writes into each of those liveries' .skin after
  acdetail.py has written them;
- the rest of what was black, the undercarriage's legs and the fittings: black, a paint with no relief, dark grey so
  that it takes the light;
- the tyres (the undercarriage's tread): the shared rubber;
- the padding about the windscreen, which sampled an orange swatch of the gun's sheet and read as sponge: coaming,
  the cockpit rim's leather (acleather.py's);
- the airscrew: airscrew, a picture of its own, laminated (propeller());
- the Clerget (propeller-hub.obj): its grey on the shared casting, its olive on the shared engine metal, its black on
  the shared enamel.

    finishes.py

A face's part is read from the swatch that its texture coordinates sample. Run with Python's -I, before acleather.py's
block is touched (it stays last); needs numpy, scipy and Pillow. Run it again and only the textures are written.
The laying functions are acpainters.py's, imported as the Fokker E.III's script does.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import rewood
sys.path.insert(0, HERE)
import fittings
from acmaps import noise, write_material
import acrelief
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft',
                                       'sopwith-triplane'))
M = 'aircraft/sopwith-triplane/'
painters.FOLDER, painters.M = FOLDER, M
CAST, BLUED, ENAMEL = 'materials/casting', 'materials/gunsteel', 'materials/enamel'
RUBBER, IRON, SPRUCE = 'materials/rubber', 'materials/engine', 'woods/spruce'

# the swatches, in texels of 2048 from the sheet's top left: x0, y0, x1, y1
STRUTS = (1214, 470, 1756, 1676)            # the fuselage's
BLACK = (580, 966, 936, 1336)
TREAD = (32, 48, 2000, 1448)                # the undercarriage's
GREY = (1240, 0, 1430, 230)                 # the propeller's sheet: the engine's three
OLIVE = (1430, 20, 1900, 415)
PAD = (32, 1020, 1040, 1600)                # the gun's sheet: the orange that the windscreen's padding samples
# the paints' finish: roughness, hardness, specularity
PAINT = (0.0, 1.5, 2.0)
COWL = (60, 62, 63)                         # bare aluminium gone dull: a dark base, which the viewer's sun lifts
KHAKI = (65, 58, 33)                       # the fuselage's khaki, as its shipped sheet has it
VARNISH = (1.9, 1.45, 1.1)                  # the plies' dark woods, to a varnished mahogany
DARK, LIGHT = np.array((27.0, 17.0, 11.0)), np.array((36.0, 24.0, 14.0))    # the airscrew's plies, before the varnish
PLY = 0.02                                  # a ply's thickness, in metres
NOSE = 0.5                                  # a black piece of the airframe this large, in m2, is the nose's metal
BELLY = -0.52                               # below this the nose's piece is the undercarriage's legs
FIN = 0.05                                  # a black piece of the tail this large, in m2, is the fin
# what a Black Flight livery wears in black, written into its .skin
LAID = '# finishes.py: the strips wear the skin under them'
SWAPS = ('cowl', 'fin', 'covers')
BLACK_FLIGHT = ('black-maria', 'black-prince', 'black-roger', 'black-death', 'black-sheep')


def within(uv, rect):
    x, y = (uv[:, 0].mean() % 1) * 2048, (1 - uv[:, 1].mean() % 1) * 2048
    return rect[0] <= x < rect[2] and rect[1] <= y < rect[3]


def kind(material, uv, hub):
    """What a face is, from its material and the swatch it samples: None for what stays."""
    if material == M + 'wires':
        return 'wires'
    if material == M + 'fuselage':
        return 'struts' if within(uv, STRUTS) else 'black' if within(uv, BLACK) else None
    if material == M + 'gear':
        return 'tyres' if within(uv, TREAD) else 'covers'
    if material == M + 'gun':
        return 'pad' if within(uv, PAD) else None
    if material == M + 'propeller' and hub:
        return 'grey' if within(uv, GREY) else 'olive' if within(uv, OLIVE) else 'enamel'
    return None


def area(p):
    return 0.5 * np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0]))


def lay_black(places, file):
    """What sampled the black swatch, by its pieces: the nose's metal, the fin, or black paint."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        size = sum(area(places[i]) for i in part)
        for i in part:
            p = places[i]
            if file == 'sopwith-triplane.obj' and size > NOSE and p[:, 1].mean() > BELLY:
                to = 'cowl'
            elif file in ('tail.obj', 'rudder.obj') and (size > FIN or file == 'rudder.obj'):
                to = 'fin'
            else:
                to = 'black'
            out[i] = (to, painters.box(p, (0.5, 0.5)))
    return out


LAY = {
    'wires': lambda q: painters.lay_tile(q, BLUED),
    'struts': lambda q: painters.lay_tile(q, SPRUCE),
    'tyres': lambda q: painters.lay_tile(q, RUBBER),
    'covers': lambda q: [('covers', painters.box(p, (0.5, 0.5))) for p in q],
    'pad': lambda q: [('coaming', painters.box(p, (0.25, 0.25))) for p in q],
    'grey': lambda q: painters.lay_tile(q, CAST),
    'olive': lambda q: painters.lay_tile(q, IRON),
    'enamel': lambda q: painters.lay_tile(q, ENAMEL),
}


def rods(places):
    """The faces, by index, of the fabric's sheets' round rods: the control cables, the tail's and the cabane's
    tubes and the rudder's post, which sampled whatever texel of the palette, most of them near white. A rod is a
    piece over 25 cm long, no more than 3 cm across and at least half as deep as it is wide: the ailerons' link rods are
    streamlined, 17 mm by 9, and a rib's strip is flat, 37 mm by 6."""
    found = []
    for part in painters.pieces(places):
        c = np.concatenate([places[i] for i in part])
        q = c - c.mean(0)
        size = np.ptp(q @ np.linalg.svd(q, full_matrices=False)[2].T, axis=0)
        if size[0] > 0.25 and size[1] <= 0.03 and size[2] >= 0.45 * size[1]:
            found += part
    return found


def paint(name, rgb, shine, gloss, cloud=0.05):
    """A plain paint or metal, half a metre a repeat: broad clouding and no relief at all, so that faces laid flat
    one by one show no seams."""
    size = 256
    broad = noise((size, size), 60, 1917)
    write_material(FOLDER, M, name, np.array(rgb, float) * (1 + cloud * broad)[..., None], np.zeros((size, size)),
                   np.dstack((np.clip(shine * (1 + cloud * broad), 0, 255),) * 3), np.full((size, size), float(gloss)),
                   PAINT)


def cowl():
    """The cowl and the nose's panels: bare aluminium gone dull, half a metre a repeat, pitted, scratched and scuffed
    (Jay, 25 December: it was perfectly flat)."""
    size = 512
    broad = noise((size, size), 120, 1917)
    height, grime, mark = acrelief.worn((size, size), size / 0.5, 1917)
    worn = 1 - 0.2 * grime + 0.07 * mark
    shine = 60 * (1 + 0.012 * broad) * worn
    write_material(FOLDER, M, 'cowl', np.array(COWL, float) * ((1 + 0.012 * broad) * worn)[..., None], height,
                   np.dstack((np.clip(shine, 0, 255),) * 3), 165 - 45 * grime, PAINT)


def wearing(name, picture):
    """A material that wears another's picture, so that a livery can change it alone."""
    with open(os.path.join(FOLDER, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s%s\n\troughness %g\n\thardness %g\n\tspecularity %g\n'
                '\tnormalmap %s%s_norm\n\tspecularmap %s%s_spec\n}\n' % ((M, picture) + PAINT + (M, picture) * 2))


def skins():
    """Each Black Flight livery's .skin puts the cowl, the fin and the wheels' covers in black; Dixie II's the cowl
    and the covers, and its fin in white."""
    for livery in BLACK_FLIGHT + ('dixie',):
        path = os.path.join(FOLDER, livery + '.skin')
        if not os.path.exists(path):
            continue
        lines = open(path).read().rstrip('\n').split('\n')
        for name in SWAPS:
            # Dixie II's fin is white (its triangle is not drawn: the fin is a plain paint)
            line = '%s%s,%s%s' % (M, name, M, 'white' if (livery, name) == ('dixie', 'fin') else 'black')
            if line not in lines:
                lines.append(line)
        open(path, 'w').write('\n'.join(lines) + '\n')


def propeller(path):
    """The airscrew, which wore a photograph of one, blotched orange, with red tips, and whose faces' texture
    coordinates were scattered over that sheet: it takes a picture of its own, laid by depth and by the blades'
    length, painted from where each texel is in the blade (its plies and its boss's plates), and the varnish
    warms that to mahogany. Faces already laid so are left."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    mine, material = [], None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material in (M + 'propeller', M + 'airscrew'):
            mine.append((k, [c.split('/') for c in line.split()[1:]]))
    points = v[sorted({int(c[0]) - 1 for _, corners in mine for c in corners})]
    reach = np.abs(points).max(0) * 1.04
    low, high = points[:, 0].min() - 0.002, points[:, 0].max() + 0.002
    # Where a face goes on the picture: across it by its depth along the airscrew's axis, up it by its place along
    # the blades. The plies are slices of that depth, so whatever lies at one depth wears one ply, on either face
    # of the blade and however the source's faces overlap: laid flat on the disc instead, a face took the ply of
    # its neighbour on the blade's other side, and the blade broke into shards. The boss's plates face along the
    # axis and would be laid on a line: they lie flat, fore and aft, beside the blades.
    PLATE, SPAN = 0.1, 0.12                                  # the plates' reach, in metres and of the picture
    fresh, laid, same = [], [], True
    for _, corners in mine:
        q = v[[int(c[0]) - 1 for c in corners]]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        n /= max(np.linalg.norm(n), 1e-12)
        plate = abs(n[0]) > 0.7 and np.hypot(q[:, 1], q[:, 2]).max() < PLATE
        for c, one in zip(corners, q):
            if plate:
                uv = (0.8 + one[2] / PLATE * SPAN, (0.25 if n[0] > 0 else 0.75) + one[1] / PLATE * SPAN)
            else:
                uv = (0.03 + 0.5 * (one[0] - low) / (high - low), 0.02 + 0.96 * (one[1] / reach[1] + 1) / 2)
            same = same and material == M + 'airscrew' and np.abs(vt[int(c[1]) - 1] - uv).max() < 2e-5
            fresh.append('vt %.5f %.5f' % uv)
            c[1] = str(len(vt) + len(fresh))
        laid.append('f ' + ' '.join('/'.join(c) for c in corners))
    if not same:
        gone = {k for k, _ in mine}
        kept = [l for k, l in enumerate(body) if k not in gone]
        kept = [l for i, l in enumerate(kept)
                if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
        rewood.write_obj(path, kept, rest, len(vt), fresh, {M + 'airscrew': laid})
    for file in glob.glob(os.path.join(FOLDER, 'propeller.*')) + glob.glob(os.path.join(FOLDER, 'propeller_*')):
        if not file.endswith('.obj'):
            os.remove(file)                                             # the old sheet
    # The picture is painted here, with woods of this aircraft's own: the shared painter, which this once borrowed,
    # changes with its other callers. Only its raster and its faces' reader are used, and airscrew is the material's name, as
    # an installed copy's propeller.png would be found before a propeller.jpg.
    size = 2048
    faces = painters.faces_of(path, 'airscrew')
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size
    nrm = painters.raster(size, [uv for _, uv in faces], [q for q, _ in faces])[1]
    # each texel's place, from the layout alone: its depth and its place along the blade, and for the grain its
    # depth again as its place across, so that the fibres run along the blade
    depth = low + (x - 0.03) / 0.5 * (high - low)
    up = ((1 - y - 0.02) / 0.96 * 2 - 1) * reach[1]
    across = depth * 3
    for middle, at in ((0.25, high), (0.75, low)):
        here = (np.abs(x - 0.8) <= SPAN * 1.1) & (np.abs(1 - y - middle) <= SPAN * 1.1)
        depth = np.where(here, at, depth)
        up = np.where(here, (1 - y - middle) / SPAN * PLATE, up)
        across = np.where(here, (x - 0.8) / SPAN * PLATE, across)
    flat = np.concatenate([q for q, _ in faces])[:, (1, 2)]
    blade = np.linalg.svd(flat - flat.mean(0), full_matrices=False)[2][0]      # the blades' line, in the disc
    along = up * blade[0] + across * blade[1]
    chord = across * blade[0] - up * blade[1]
    radius = np.hypot(up, across)
    tile = 1024                                         # the wood's grain along the blade, from tiles that repeat
    fibres, rings = noise((tile, tile), (3.0, 40), 1941), noise((tile, tile), (5.0, 120), 1942)
    figure = noise((tile, tile), (25, 90), 1943)
    at = (np.round(chord / 0.0006).astype(int) % tile, np.round(along / 0.002).astype(int) % tile)
    fibres, rings, figure = fibres[at], rings[at], figure[at]
    t = depth / PLY + 0.06 * figure                     # the plies, through the blade: dark and light by turns
    k, f = np.floor(t), t - np.floor(t)
    colour = np.where((k % 2 == 0)[..., None], DARK, LIGHT) * (1 + 0.07 * rings + 0.03 * fibres + 0.06 * figure)[..., None]
    colour *= (1 - 0.2 * np.clip(1 - np.minimum(f, 1 - f) / 0.06, 0, 1))[..., None]     # a glue line between
    shine = 64 * (1 + 0.05 * figure)
    gloss = 205 + 6 * figure
    height = 0.05 * fibres + 0.08 * rings
    plate = (radius < 0.098) & (np.abs(nrm[..., 0]) > 0.7)      # the boss's plates: steel, eight bolts on a circle
    cloud = noise((size, size), 30, 1944)
    colour[plate] = (np.array((34.0, 36.0, 40.0)) * (1 + 0.07 * cloud)[..., None])[plate]
    shine[plate], gloss[plate], height[plate] = 80, 190, 0
    for i in range(8):
        a = (i + 0.5) * np.pi / 4
        d = np.hypot(up - 0.068 * np.cos(a), across - 0.068 * np.sin(a)) / 0.011
        nut = plate & (d < 1)
        colour[plate & (d >= 1) & (d < 1.4)] *= 0.55
        colour[nut] = (64.0, 63.0, 60.0)
        height[nut] = 3 * (0.4 + painters.bump(d[nut]))
    bore = plate & (radius < 0.028)
    colour[bore] = (24.0, 24.0, 25.0)
    shine[bore] = 40
    colour[plate & (np.abs(radius - 0.094) < 0.003)] *= 0.6
    write_material(FOLDER, M, 'airscrew', colour, height, np.dstack((shine,) * 3), gloss, (0.75, 1.25, 3.0))
    file = os.path.join(FOLDER, 'airscrew.jpg')
    a = np.asarray(Image.open(file).convert('RGB'), float)
    wood = (a[..., 0] > 1.25 * a[..., 2])[..., None]
    Image.fromarray(np.clip(np.where(wood, a * VARNISH, a), 0, 255).astype(np.uint8)).save(file, quality=92)

def move(path):
    """Moves one file's faces to the materials that their kinds take; counts them by kind."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    hub = os.path.basename(path) == 'propeller-hub.obj'
    kinds, material, skin = collections.defaultdict(list), None, []
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f '):
            corners = [c.split('/') for c in line.split()[1:]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            what = kind(material, uv, hub)
            if what == 'covers' and os.path.basename(path) != 'wheels.obj':
                what = 'black'                                  # the undercarriage's own black, off the wheels
            if what:
                kinds[what].append((k, corners, v[[int(c[0]) - 1 for c in corners]]))
            elif material in (M + 'fuselage', M + 'wings'):
                skin.append((k, corners, v[[int(c[0]) - 1 for c in corners]]))
    for i in rods([f[2] for f in skin]):
        kinds['wires'].append(skin[i])
    if not kinds:
        return {}
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        places = [f[2] for f in faces]
        laid = lay_black(places, os.path.basename(path)) if what == 'black' else LAY[what](places)
        for (k, corners, _), (target, uv) in zip(faces, laid):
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


def strays(path, name):
    """The rudder's rib strips and edges, which each sampled one texel of the palette, most of them white, across
    the red and the blue of its stripes: each corner of such a face of `name`'s takes the picture of the skin
    under it, at the nearest point of the nearest skin face (one facing its way, if there is one). The skin is
    the faces that have a picture and are no strip: 8 mm wide or more. A corner is never laid off the face it
    falls on, where the palette has another colour, and a strip that crosses the stripes takes all three. A face
    laid so is skin to the next run, which would lay its neighbours a hair differently: the file is marked, and a
    marked file is left."""
    if LAID in open(path).read():
        return 0
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    mine, material = [], None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + name:
            mine.append((k, [c.split('/') for c in line.split()[1:]]))
    if not mine:
        return 0
    places = np.array([v[[int(c[0]) - 1 for c in corners[:3]]] for _, corners in mine])
    uvs = np.array([vt[[int(c[1]) - 1 for c in corners[:3]]] for _, corners in mine])
    e, f = uvs[:, 1] - uvs[:, 0], uvs[:, 2] - uvs[:, 0]
    pictured = np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]) * 2048 * 2048 / 2 >= 0.5
    cross = np.cross(places[:, 1] - places[:, 0], places[:, 2] - places[:, 0])
    twice = np.linalg.norm(cross, axis=1)
    normal = cross / np.maximum(twice, 1e-12)[:, None]
    longest = np.max([np.linalg.norm(places[:, i] - places[:, j], axis=1) for i, j in ((0, 1), (1, 2), (2, 0))], 0)
    skin = pictured & (twice / np.maximum(longest, 1e-12) >= 0.008)
    good = np.flatnonzero(skin)
    if not len(good):
        return 0
    tree = cKDTree(places[good].mean(1))
    large = good[longest[good] > 0.08]                  # a large face's middle is far from most of what lies on it

    middles = uvs.mean(1)

    def under(point, facing, about=None):
        """The picture's place under a point: the nearest point of the nearest skin face, of those whose picture
        lies about a place on the sheet if one is given, so that one face's corners stay on one piece of it."""
        near = np.unique(np.concatenate((good[tree.query(point, k=min(24, len(good)))[1]], large)))
        sided = near[normal[near] @ facing > 0.5]
        near = sided if len(sided) else near
        if about is not None:
            close = near[np.abs(middles[near] - about).max(1) < 0.2]
            if not len(close):
                return about
            near = close
        a, b, c = places[near, 0], places[near, 1], places[near, 2]
        # the point's place in each face's plane, held within the face
        ab, ac, ap = b - a, c - a, point - a
        d00, d01, d11 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1)
        d20, d21 = (ap * ab).sum(1), (ap * ac).sum(1)
        det = np.maximum(d00 * d11 - d01 * d01, 1e-18)
        q = np.clip((d11 * d20 - d01 * d21) / det, 0, 1)
        r = np.clip((d00 * d21 - d01 * d20) / det, 0, 1)
        over = np.maximum(q + r, 1)
        q, r = q / over, r / over
        at = a + q[:, None] * ab + r[:, None] * ac
        best = int(np.argmin(np.linalg.norm(at - point, axis=1)))
        u = uvs[near[best]]
        return u[0] + q[best] * (u[1] - u[0]) + r[best] * (u[2] - u[0])

    fresh, laid, gone = [], [], set()
    for i in np.flatnonzero(~skin):
        k, corners = mine[i]
        about = under(places[i].mean(0), normal[i])
        new = [under(v[int(c[0]) - 1], normal[i], about) for c in corners]
        if all(np.abs(vt[int(c[1]) - 1] - uv).max() < 2e-5 for c, uv in zip(corners, new)):
            continue                                                    # laid already
        for c, uv in zip(corners, new):
            fresh.append('vt %.5f %.5f' % tuple(uv))
            c[1] = str(len(vt) + len(fresh))
        laid.append('f ' + ' '.join('/'.join(c) for c in corners))
        gone.add(k)
    if laid:
        rewood.write_obj(path, [l for k, l in enumerate(body) if k not in gone], rest, len(vt), fresh,
                         {M + name: laid})
    open(path, 'a').write(LAID + '\n')
    return len(laid)

def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    total = collections.Counter()
    for path in paths:
        total.update(move(path))
    total['board'] += fittings.main()
    total['stray'] += strays(os.path.join(FOLDER, 'rudder.obj'), 'fuselage')
    total += collections.Counter()                              # none is no count
    paint('black', (46, 47, 50), 62, 150)           # a dark grey with a sheen: at near black its shape was lost in shade
    cowl()
    paint('white', (150, 149, 142), 28, 75)         # doped white: a mid grey reads white in the sun
    paint('olive', KHAKI, 26, 70)
    wearing('fin', 'olive')
    wearing('covers', 'olive')
    skins()
    propeller(os.path.join(FOLDER, 'propeller.obj'))
    for name in ('wires', 'gear'):                              # the sheets that nothing wears now
        if not any(M + name + '\n' in open(p).read() for p in paths):
            for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
                os.remove(file)
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
