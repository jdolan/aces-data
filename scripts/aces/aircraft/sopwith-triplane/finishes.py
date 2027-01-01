#!/usr/bin/env python3
"""
Gives the parts of the Sopwith Triplane that are not fabric materials of their own, in the shipped OBJs. Its
conversion gave the Clerget, the cowling's inside, the wires and the gun one flat colour each, drew the cowling and
the nose's panels on the fuselage's fabric skin, pale and streaked, and the struts, tyres and wheel covers on the
fittings', one flat colour of the source's palette each.

- the cowling, its inside, the nose's sheet panels and their round doors: cowl, spun aluminium of this aircraft's
  own, dark, pitted and scuffed, wrapped about the engine's axis;
- the Clerget: its cylinders and their fins and its back plate on the shared gun steel, its crankcase, push rods and
  plugs on the shared casting, its induction pipes on the shared copper; the airscrew's plates, bolts and nut on gun
  steel;
- the wires and rods on the shared gun steel, the horns, bolts, hub caps and axle on the shared casting;
- the Vickers on the shared gun steel, until acborrow.py sets the Camel's in its place;
- the interplane and centre struts and the tail skid on the shared spruce, the grain along each; the undercarriage
  and the strut sockets on the shared black enamel;
- the tyres on the shared rubber, and the wheels' covers on disc, doped fabric in a dark khaki;
- the propeller: a picture from where each texel is on the blade, as acpainters.py paints one, in varnished
  mahogany;
- black: the Black Flight's paint, which a livery's .skin puts in place of cowl and disc (liveries/
  sopwith-triplane.py's SWAPS, written here into each .skin that acdetail.py has written).

And the cockpit's floor is raised over the lower wing: the source runs that wing's centre section through the
fuselage above the floor board, where the pilot would look down on its fabric and rib tapes.

    finishes.py

Every texel is computed: nothing is drawn from another image. Each face of the fittings' skin is known by the
palette colour that its texel of the clean skin has. Run with Python's -I, after acsurfaces.py and acdetail.py and
before acbreak.py, so that a strut or a wire is one piece when it is laid, and not two in two files; needs numpy,
scipy and Pillow. Run it again and only the textures and the .skin files are written, the same.
"""
import glob, importlib.util, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
from acmaps import noise
import acrelief
from materials import emptied

_spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(painters)
_spec = importlib.util.spec_from_file_location('liveries', os.path.join(SCRIPTS, 'liveries', 'sopwith-triplane.py'))
sys.path.insert(0, os.path.join(SCRIPTS, 'liveries'))
liveries = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(liveries)

ROOT = os.path.normpath(os.path.join(SCRIPTS, '..', '..'))
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-triplane')
CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-triplane')
M = 'aircraft/sopwith-triplane/'
painters.FOLDER, painters.M = FOLDER, M                   # its propeller's picture, written here
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
CAST, BLUED, COPPER, RUBBER = 'aircraft/common/casting', 'aircraft/common/gunsteel', 'aircraft/common/copper', 'aircraft/common/rubber'
ENAMEL = 'aircraft/common/enamel'
SPRUCE, GRAIN = 'aircraft/common/spruce', 1.6             # the shared spruce, and the metres that its tile covers
AXIS = -0.09                                    # the engine's axis, below the OBJ's origin
SHEET = 0.5                                     # metres to one repeat of the cowl's aluminium
ROUND = 5 * SHEET / (2 * np.pi)                 # the radius that it is wrapped at: five repeats about the nose
FLOOR = (-0.403, -0.300, 0.335)                 # the floor board's top as the source has it and as it ships, and its half width
NOSE = 1.0                                      # ahead of this the fuselage's pale grey is sheet metal, not a marking's white

# Each material's roughness and specularity. surfaces/sopwith-triplane.py holds the same.
FINISH = {'cowl': (0.5, 2.0), 'disc': (1.0, 1.25), 'propeller': (0.75, 3.0), 'black': (0.5, 1.5)}
painters.FINISH = dict(painters.FINISH, **FINISH)
# what each one's shine is multiplied by, to make its specularmap's reflectance (acpainters.write_scaled)
painters.GAIN = dict(painters.GAIN, **{'cowl': 1.75, 'disc': 1.0, 'propeller': 1.25, 'black': 1.5})
DOPE = (58.0, 56.0, 45.0)                       # the wheel covers' dark khaki dope
PLY = 0.02                                      # a ply of the propeller's wood, in metres
MAHOGANY = (58.0, 32.0, 17.0)                   # the propeller's wood, varnished
# the conversion's flat materials that nothing wears after this
FLAT = ('iron', 'alloy', 'brass', 'gun')
# The fittings' skin, by the source's palette (spec.py's COLOURS): what each colour of its strut band is.
PALETTE = {(190, 106, 39): 'strut', (154, 117, 68): 'skid', (78, 67, 53): 'undercarriage', (73, 71, 58): 'cover',
           (200, 194, 171): 'cast', (28, 28, 28): 'socket'}


# ---- the pictures

def cowl():
    """Spun aluminium, a tile half a metre square: far darker than it looks in the sun, its brushing about the nose
    (along v) and broad clouding, pitted, scratched and scuffed, as the Pup's, the Camel's and the Snipe's."""
    size = 512
    brushed, broad = noise((size, size), (30, 1.2), 1916), noise((size, size), 80, 1917)
    height, grime, mark = acrelief.worn((size, size), size / SHEET, 1918)
    worn = 1 - 0.2 * grime + 0.07 * mark
    colour = np.array((80.0, 82.0, 84.0)) * ((1 + 0.012 * brushed + 0.05 * broad) * worn)[..., None]
    shine = 118 * (1 + 0.03 * brushed + 0.06 * broad) * worn
    painters.write_scaled(FOLDER, M, 'cowl', colour, height, np.dstack((shine, shine, shine * 1.02)),
                   188 + 4 * broad - 50 * grime, FINISH['cowl'])


def disc():
    """A wheel cover's doped fabric, 60 cm across, in plain dark khaki: clouded, a soft weave, a little dust toward
    the rim, hardly a shine."""
    size = 512
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size - 0.5
    radius = np.hypot(x, y) / 0.5
    broad, weave = noise((size, size), 40, 1965), noise((size, size), 0.8, 1966)
    tone = 1 + 0.04 * broad + 0.012 * weave - 0.05 * np.clip((radius - 0.6) / 0.4, 0, 1) ** 2
    painters.write_scaled(FOLDER, M, 'disc', np.array(DOPE) * tone[..., None], 0.06 * weave,
                   np.full((size, size, 3), 30.0), 70, FINISH['disc'])


def black():
    """The Black Flight's paint, a tile: a dark grey with a sheen (at near black a cowl's shape was lost in shade),
    clouded and a little scuffed."""
    size = 512
    broad, fine = noise((size, size), 60, 1971), noise((size, size), 2.0, 1972)
    height, grime, mark = acrelief.worn((size, size), size / SHEET, 1973)
    tone = (1 + 0.05 * broad + 0.015 * fine) * (1 - 0.1 * grime + 0.05 * mark)
    shine = 62 * tone
    painters.write_scaled(FOLDER, M, 'black', np.array(liveries.BLACK, float) * tone[..., None], 0.5 * height,
                   np.dstack((shine,) * 3), 150 + 4 * broad, FINISH['black'])


def propeller(paths):
    """Paints the propeller's texture: each file's faces lie about its hub, the airscrew's axis along x. It is this
    aircraft's own painter, so that no other's change of wood reaches it: varnished mahogany, its plies a shade
    apart. No relief, and little shine on the wood: the blades' many small charts turn a slope from one to the next,
    which broke the highlight into flecks. The boss's plates are parts of their own (propeller-hub.obj)."""
    size = 2048
    faces = [f for path in paths for f in painters.faces_of(path, 'propeller')]
    if not faces:
        return
    pos, nrm = painters.raster(size, [uv for _, uv in faces], [p for p, _ in faces])
    flat = np.concatenate([p for p, _ in faces])[:, (UP, ACROSS)]
    blade = np.linalg.svd(flat - flat.mean(0), full_matrices=False)[2][0]      # the blades' line, in the disc
    along = pos[..., UP] * blade[0] + pos[..., ACROSS] * blade[1]
    chord = pos[..., ACROSS] * blade[0] - pos[..., UP] * blade[1]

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
    walnut, ash = np.array(MAHOGANY) * 0.9, np.array(MAHOGANY) * 1.1
    colour = np.where((k % 2 == 0)[..., None], walnut, ash) * (1 + 0.05 * rings + 0.02 * fibres + 0.05 * figure)[..., None]
    glue = np.clip(1 - edge / 0.06, 0, 1)
    colour *= (1 - 0.08 * glue)[..., None]
    shine = 34 * (1 + 0.03 * figure)
    gloss = 205 + 6 * figure
    painters.write_scaled(FOLDER, M, 'propeller', colour, np.zeros(fibres.shape), np.dstack((shine,) * 3), gloss,
                   FINISH['propeller'])


# ---- where each face goes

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


def texel(clean, uv):
    """The clean skin's colour under a face's middle."""
    u, v = np.mean(uv, axis=0)
    h, w = clean.shape[:2]
    return clean[min(h - 1, int((1 - v) * h)), min(w - 1, int(u * w))]


def sheet(clean):
    """Where the clean fuselage skin is the source's pale grey, its sheet metal: a picture of truths, in which the
    rivets and the panel lines that the source draws on that grey are filled."""
    pale = (np.ptp(clean, axis=2) < 32) & (clean.min(axis=2) > 110)
    return ndimage.uniform_filter(pale.astype(float), 13) > 0.5


def shown(mask, uv):
    """Whether a mask of a texture holds at a texture coordinate."""
    h, w = mask.shape
    return bool(mask[min(h - 1, max(0, int((1 - uv[1]) * h))), min(w - 1, max(0, int(uv[0] * w)))])


def cut(path, source, mask):
    """Cuts a file's faces of one material, ahead of NOSE, along the edge of a mask of its texture, so that each
    lies on one side of it. The source's paint changes within a face from the nose's sheet metal to the linen aft
    of it, and faces moved whole to another material would meet the linen in a saw's edge.

    An edge is cut where the mask changes along it, once, by the first face that finds it; every face of the
    material that has that edge, by its ends' places, is cut there, so that no corner is made on one face's edge
    and not on its neighbour's, where a crack would open. An edge that the mask crosses at an end is left whole,
    so the faces cut are not cut again. Says how many faces were cut."""
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:]] for l in lines if l.startswith('v ')])
    vt = [np.array([float(a) for a in l.split()[1:3]]) for l in lines if l.startswith('vt ')]
    vn = [np.array([float(a) for a in l.split()[1:4]]) for l in lines if l.startswith('vn ')]
    mine, material = {}, None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + source:
            corners = [[int(a) - 1 for a in c.split('/')] for c in line.split()[1:]]
            if len(corners) == 3 and v[[c[0] for c in corners]][:, X].mean() > NOSE:
                mine[k] = corners

    def edge(a, b):
        """An edge's name, by its ends' places, and whether it runs from a to b as its name does."""
        ends = tuple(v[a[0]][:3]), tuple(v[b[0]][:3])
        return (ends, True) if ends[0] <= ends[1] else (ends[::-1], False)

    made = {}                                   # an edge: how far along it the cut is, and the corner made there
    more = {'v': [], 'vt': [], 'vn': []}
    for corners in mine.values():
        for a, b in zip(corners, corners[1:] + corners[:1]):
            first = shown(mask, vt[a[1]])
            name, forward = edge(a, b)
            if first == shown(mask, vt[b[1]]) or name in made:
                continue
            low, high = 0.0, 1.0
            for _ in range(20):
                t = (low + high) / 2
                if shown(mask, vt[a[1]] + (vt[b[1]] - vt[a[1]]) * t) == first:
                    low = t
                else:
                    high = t
            t = (low + high) / 2
            if 0.005 < t < 0.995:
                more['v'].append('v ' + ' '.join('%.5f' % x for x in v[a[0]] + (v[b[0]] - v[a[0]]) * t))
                made[name] = (t if forward else 1 - t, len(v) + len(more['v']) - 1)
    if not made:
        return 0

    def between(a, b):
        """The corner on the edge from a to b where it is cut, with this face's own texture coordinate and normal
        there, or None."""
        name, forward = edge(a, b)
        if name not in made:
            return None
        t, place = made[name]
        t = t if forward else 1 - t
        normal = vn[a[2]] + (vn[b[2]] - vn[a[2]]) * t
        more['vt'].append('vt %.6f %.6f' % tuple(vt[a[1]] + (vt[b[1]] - vt[a[1]]) * t))
        more['vn'].append('vn %.5f %.5f %.5f' % tuple(normal / (np.linalg.norm(normal) or 1.0)))
        return [place, len(vt) + len(more['vt']) - 1, len(vn) + len(more['vn']) - 1]

    count = 0
    for k, (a, b, c) in mine.items():
        ab, bc, ca = between(a, b), between(b, c), between(c, a)
        cuts = sum(x is not None for x in (ab, bc, ca))
        if not cuts:
            continue
        if cuts == 3:
            faces = [(a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)]
        else:
            # turned so that the first edge is cut and, of two, the last: they meet at a
            while ab is None or (cuts == 2 and ca is None):
                (a, b, c), (ab, bc, ca) = (b, c, a), (bc, ca, ab)
            faces = [(a, ab, c), (ab, b, c)] if cuts == 1 else [(a, ab, ca), (ab, b, c), (ab, c, ca)]
        lines[k] = '\n'.join('f ' + ' '.join('%d/%d/%d' % (i + 1, j + 1, n + 1) for i, j, n in face)
                             for face in faces)
        count += 1
    while lines and not lines[-1]:
        lines.pop()
    open(path, 'w').write('\n'.join(lines + more['v'] + more['vt'] + more['vn']) + '\n')
    return count


def floor(path):
    """Raises the cockpit's floor board over the lower wing's centre section, and widens it to the cockpit's walls
    at that height. The board is the fittings' flat piece of twelve faces under the cockpit. Says whether it
    moved."""
    lines = open(path).read().split('\n')
    rows = [k for k, l in enumerate(lines) if l.startswith('v ')]
    v = np.array([[float(a) for a in lines[k].split()[1:4]] for k in rows])
    mine, material = [], None
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + 'fittings':
            mine.append([int(c.split('/')[0]) - 1 for c in line.split()[1:]])
    for part in painters.pieces([v[f] for f in mine]):
        ids = sorted({i for k in part for i in mine[k]})
        low, high = v[ids].min(0), v[ids].max(0)
        if len(part) == 12 and abs(high[UP] - FLOOR[0]) < 0.001 and high[UP] - low[UP] < 0.02 and high[ACROSS] > 0.2:
            for i in ids:
                words = lines[rows[i]].split()
                words[1 + UP] = '%.5f' % (v[i][UP] + FLOOR[1] - FLOOR[0])
                words[1 + ACROSS] = '%.5f' % (v[i][ACROSS] * FLOOR[2] / high[ACROSS])
                lines[rows[i]] = ' '.join(words)
            open(path, 'w').write('\n'.join(lines))
            return True
    return False


def lay_fuselage(places, uvs, mask, band):
    """The fuselage skin's sheet metal: the faces that the clean skin paints the source's pale grey (sheet), in its
    metal band or ahead of NOSE, where the source paints the decking, the sides' edge and the stubs under the
    centre struts in the same grey: the cowling and the nose's panels. The linen beside them stays, and the white
    of the markings, which is aft of there."""
    mine = [i for i, uv in enumerate(uvs)
            if shown(mask, np.mean(uv, axis=0)) and (np.mean(uv, axis=0)[1] < band or places[i][:, X].mean() > NOSE)]
    out = [None] * len(places)
    for i, laid in zip(mine, lay_sheet([places[i] for i in mine])):
        out[i] = laid
    return out


def spans(places, part):
    """A piece's length, breadth and thickness, along its own axes: a wire runs askew of the aircraft's."""
    at = np.concatenate([places[i] for i in part])
    at = at - at.mean(0)
    return np.sort(np.ptp(at @ np.linalg.svd(at, full_matrices=False)[2].T, axis=0))[::-1]


def lay_alloy(places, uvs):
    """The alloy's faces: the cowling's inside and the nose's round doors, large pieces, and the plate across the
    fuselage ahead of the cockpit, on the cowling's aluminium; the wires, the rods and the axle, thin and long, on
    gun steel; the horns, bolts, caps and the Clerget's crankcase on the casting."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        long, broad, thick = spans(places, part)
        if len(part) >= 1000 or (broad > 0.3 and thick < 0.03):
            for i, laid in zip(part, lay_sheet([places[i] for i in part])):
                out[i] = laid
        else:
            tiled(places, part, BLUED if long > 0.3 and broad < 0.06 and len(part) < 100 else CAST, out)
    return out


def lay_iron(places, uvs):
    """The Clerget, in dark steel: its cylinders with their fins and its back plate on gun steel, which is smooth
    (the casting's mottle read as fur on a round crankcase); the small pieces on the casting's grey."""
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


def lay_fittings(clean, bands):
    """The fittings' skin, by each piece's band of the atlas and the colour that the clean skin gives it: the tyres
    on rubber; the wheels' covers on doped fabric, flat along the axle; the struts and the tail skid on spruce;
    the undercarriage and the strut sockets on black enamel; the rest of the strut band on the casting. The
    cockpit's wood and leather stay on their skin."""
    h = clean.shape[0]

    def band_of(uv):
        row = (1 - np.mean(uv, axis=0)[1]) * h
        return next((name for name, (x0, y0, x1, y1) in bands.items() if y0 <= row < y1), None)

    def lay(places, uvs):
        out = [None] * len(places)
        for k, part in enumerate(painters.pieces(places)):
            band = band_of(uvs[part[0]])
            if band == 'tyre':
                tiled(places, part, RUBBER, out)
                continue
            if band != 'strut':
                continue
            rgb = texel(clean, uvs[part[0]]).astype(float)
            what = min(PALETTE, key=lambda c: np.abs(rgb - c).max())
            if np.abs(rgb - what).max() > 12:
                raise SystemExit('finishes: a piece of the fittings in %s, which is no colour of PALETTE' % rgb)
            what = PALETTE[what]
            middle, size = sized(places, part)
            if what == 'cover':
                for i in part:
                    out[i] = ('disc', [((q[X] - middle[X]) / 0.6 + 0.5, (q[UP] - middle[UP]) / 0.6 + 0.5)
                                       for q in places[i]])
            elif what in ('strut', 'skid'):
                for i, laid in zip(part, lay_wood([places[i] for i in part], k)):
                    out[i] = laid
            else:
                tiled(places, part, CAST if what == 'cast' else ENAMEL, out)
        return out
    return lay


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


def skins():
    """Each livery's .skin puts what liveries/sopwith-triplane.py's SWAPS names in another material."""
    for livery, swaps in sorted(liveries.SWAPS.items()):
        path = os.path.join(FOLDER, livery + '.skin')
        text = open(path).read()
        for name, to in sorted(swaps.items()):
            line = '%s%s,%s%s' % (M, name, M, to)
            if line not in text.split('\n'):
                text = text.rstrip('\n') + '\n' + line + '\n'
        open(path, 'w').write(text)


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    cowl()
    disc()
    black()
    propeller([p for p in paths if os.path.basename(p) == 'propeller.obj'])
    skins()
    atlas = json.load(open(os.path.join(CLEAN, 'atlas.json')))
    fuselage = sheet(np.asarray(Image.open(os.path.join(CLEAN, 'fuselage.jpg')).convert('RGB')).astype(int))
    fittings = np.asarray(Image.open(os.path.join(CLEAN, 'fittings.jpg')).convert('RGB')).astype(int)
    metal = 1 - atlas['fuselage']['metal'][1] / fuselage.shape[0]       # the fuselage's sheet metal lies under this v
    total, parted = {}, 0
    for path in paths:
        if os.path.basename(path) != 'propeller-hub.obj':
            parted += cut(path, 'fuselage', fuselage)
        if floor(path):
            print('the cockpit\'s floor raised over the lower wing')
        steps = [('fuselage', lay_all(BLUED) if os.path.basename(path) == 'propeller-hub.obj'
                  else lambda p, uv: lay_fuselage(p, uv, fuselage, metal)),
                 ('alloy', lay_alloy), ('iron', lay_iron), ('brass', lay_all(COPPER)), ('gun', lay_all(BLUED)),
                 ('fittings', lay_fittings(fittings, atlas['fittings']))]
        for source, lay in steps:
            total[source] = total.get(source, 0) + move(path, source, lay)
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    if parted:
        print('%d fuselage faces cut along the edge of the sheet metal' % parted)
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the finishes have their textures')


if __name__ == '__main__':
    main()
