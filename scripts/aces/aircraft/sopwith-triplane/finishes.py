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
The laying functions are the AEG G.IV's (aircraft/aeg-g4/metals.py), imported as the Fokker E.III's script does.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import rewood
from acmaps import noise, write_material
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

spec = importlib.util.spec_from_file_location('aeg_metals', os.path.join(SCRIPTS, 'aircraft', 'aeg-g4', 'metals.py'))
aeg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aeg)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft',
                                       'sopwith-triplane'))
M = 'aircraft/sopwith-triplane/'
aeg.FOLDER, aeg.M = FOLDER, M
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
VARNISH = (1.9, 1.45, 1.1)                   # aeg.propeller()'s dark walnut and ash, to a varnished mahogany
NOSE = 0.5                                  # a black piece of the airframe this large, in m2, is the nose's metal
BELLY = -0.52                               # below this the nose's piece is the undercarriage's legs
FIN = 0.05                                  # a black piece of the tail this large, in m2, is the fin
# what a Black Flight livery wears in black, written into its .skin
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
    for part in aeg.pieces(places):
        size = sum(area(places[i]) for i in part)
        for i in part:
            p = places[i]
            if file == 'sopwith-triplane.obj' and size > NOSE and p[:, 1].mean() > BELLY:
                to = 'cowl'
            elif file in ('tail.obj', 'rudder.obj') and (size > FIN or file == 'rudder.obj'):
                to = 'fin'
            else:
                to = 'black'
            out[i] = (to, aeg.box(p, (0.5, 0.5)))
    return out


LAY = {
    'wires': lambda q: aeg.lay_tile(q, BLUED),
    'struts': lambda q: aeg.lay_tile(q, SPRUCE),
    'tyres': lambda q: aeg.lay_tile(q, RUBBER),
    'covers': lambda q: [('covers', aeg.box(p, (0.5, 0.5))) for p in q],
    'pad': lambda q: [('coaming', aeg.box(p, (0.25, 0.25))) for p in q],
    'grey': lambda q: aeg.lay_tile(q, CAST),
    'olive': lambda q: aeg.lay_tile(q, IRON),
    'enamel': lambda q: aeg.lay_tile(q, ENAMEL),
}


def rods(places):
    """The faces, by index, of the fabric's sheets' round rods: the control cables, the tail's and the cabane's
    tubes and the rudder's post, which sampled whatever texel of the palette, most of them near white. A rod is a
    piece over 25 cm long, no more than 3 cm across and at least half as deep as it is wide: the ailerons' link rods are
    streamlined, 17 mm by 9, and a rib's strip is flat, 37 mm by 6."""
    found = []
    for part in aeg.pieces(places):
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


def wearing(name, picture):
    """A material that wears another's picture, so that a livery can change it alone."""
    with open(os.path.join(FOLDER, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s%s\n\troughness %g\n\thardness %g\n\tspecularity %g\n'
                '\tnormalmap %s%s_norm\n\tspecularmap %s%s_spec\n}\n' % ((M, picture) + PAINT + (M, picture) * 2))


def skins():
    """Each Black Flight livery's .skin puts the cowl, the fin and the wheels' covers in black."""
    for livery in BLACK_FLIGHT:
        path = os.path.join(FOLDER, livery + '.skin')
        if not os.path.exists(path):
            continue
        lines = open(path).read().rstrip('\n').split('\n')
        for name in SWAPS:
            line = '%s%s,%sblack' % (M, name, M)
            if line not in lines:
                lines.append(line)
        open(path, 'w').write('\n'.join(lines) + '\n')


def propeller(path):
    """The airscrew, which wore a photograph of one, blotched orange, with red tips, and whose faces' texture
    coordinates were scattered over that sheet: each face is laid flat on the airscrew's disc, what faces ahead
    on one half of a picture of its own and what faces aft on the other, the blades' length up the picture.
    aeg.propeller() paints it from where each texel is on the blade (its plies and its boss's plate), and the
    varnish warms that to mahogany. Faces already laid so are left."""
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
    # which face of the blade a face is of: ahead of the blade's middle there, or aft of it. The faces' winding
    # doesn't say: by it, faces of both sides fell on the same texels, and the plies showed as shards.
    cell = lambda q: (np.clip(((q[..., 1] / reach[1] + 1) * 60).astype(int), 0, 119),
                      np.clip(((q[..., 2] / reach[2] + 1) * 8).astype(int), 0, 15))
    total, count = np.zeros((120, 16)), np.zeros((120, 16))
    np.add.at(total, cell(points), points[:, 0])
    np.add.at(count, cell(points), 1)
    near = ndimage.distance_transform_edt(count == 0, return_distances=False, return_indices=True)
    middle = (total / np.maximum(count, 1))[near[0], near[1]]
    fresh, laid, same = [], [], True
    for _, corners in mine:
        q = v[[int(c[0]) - 1 for c in corners]]
        side = 0.05 if q[:, 0].mean() >= middle[cell(q.mean(0))] else 0.55
        for c, one in zip(corners, q):
            uv = (side + 0.4 * (one[2] / reach[2] + 1) / 2, (one[1] / reach[1] + 1) / 2)
            same = same and material == M + 'airscrew' and np.abs(vt[int(c[1]) - 1] - uv).max() < 2e-5
            fresh.append('vt %.5f %.5f' % uv)
            c[1] = str(len(vt) + len(fresh))
        laid.append('f ' + ' '.join('/'.join(c) for c in corners))
    if not same:
        gone = {k for k, _ in mine}
        kept = [l for k, l in enumerate(body) if k not in gone]
        kept = [l for i, l in enumerate(kept)
                if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
        rewood.write_obj(path, kept, rest, len(vt), fresh, {M + 'airscrew': laid})
    for file in glob.glob(os.path.join(FOLDER, 'propeller.*')) + glob.glob(os.path.join(FOLDER, 'propeller_*')):
        if not file.endswith('.obj'):
            os.remove(file)                                             # the old sheet
    # aeg.propeller() names its material propeller: here it is airscrew, as an installed copy's propeller.png
    # would be found before this one's propeller.jpg
    faces_of, write = aeg.faces_of, aeg.write_material
    aeg.faces_of = lambda file, name, scale=1.0: faces_of(file, 'airscrew', scale)
    aeg.write_material = lambda folder, prefix, name, *more: write(folder, prefix, 'airscrew', *more)
    # each texel's place is known from the layout, and its depth from the blade as a section at each station along
    # it: the chord's line (a fit through that station's points), and a parabola of the blade's thickness either
    # side of it. Read from the faces that cover a texel, a stray inner face shows as a shard of another ply; read
    # from the points' own heights, smoothed, the plies' edges swirl like marble. So the edges of the plies run
    # in fair curves along the blade, as a laminated airscrew's do.
    rows = 120
    row = np.clip(((points[:, 1] / reach[1] + 1) * rows / 2).astype(int), 0, rows - 1)
    section = np.full((rows, 6), np.nan)                    # level, slope, top, bottom, the chord's middle, its half
    for k in range(rows):
        q = points[row == k]
        if len(q) >= 8 and np.ptp(q[:, 2]) > 0.01:
            slope, level = np.polyfit(q[:, 2], q[:, 0], 1)
            left = q[:, 0] - (level + slope * q[:, 2])
            section[k] = (level, slope, left.max(), left.min(), (q[:, 2].max() + q[:, 2].min()) / 2,
                          np.ptp(q[:, 2]) / 2)
    known = ~np.isnan(section[:, 0])
    section = np.stack([ndimage.gaussian_filter1d(np.interp(np.arange(rows), np.flatnonzero(known), s[known]), 2.5)
                        for s in section.T], 1)
    raster = aeg.raster

    def placed(size, uvs, places):
        pos, nrm = raster(size, uvs, places)
        y, x = (np.mgrid[0:size, 0:size] + 0.5) / size
        back = x >= 0.5
        up = ((1 - y) * 2 - 1) * reach[1]
        across = (((x - np.where(back, 0.55, 0.05)) / 0.4) * 2 - 1) * reach[2]
        at = np.clip((up / reach[1] + 1) * rows / 2 - 0.5, 0, rows - 1)
        level, slope, top, bottom, mid, half = (np.interp(at, np.arange(rows), s) for s in section.T)
        swell = np.clip(1 - ((across - mid) / np.maximum(half, 1e-4)) ** 2, 0, 1)
        depth = level + slope * across + np.where(back, bottom, top) * swell
        return np.dstack((depth, up, across)), nrm

    aeg.raster = placed
    aeg.propeller([path])
    aeg.faces_of, aeg.write_material, aeg.raster = faces_of, write, raster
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
            if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
    while kept and not kept[-1]:
        kept.pop()
    rewood.write_obj(path, kept, rest, len(vt), fresh, {to: groups[to] for to in sorted(groups)})
    return {what: len(faces) for what, faces in kinds.items()}


def strays(path, name):
    """The rudder's rib strips and edges, which each sampled one texel of the palette, most of them white, across
    the red and the blue of its stripes: each such face of `name`'s takes the colour of the skin beside it, the
    middle of the nearest face that has a picture (one facing its way, if there is one)."""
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
    normal = np.cross(places[:, 1] - places[:, 0], places[:, 2] - places[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1), 1e-12)[:, None]
    good = np.flatnonzero(pictured)
    tree = cKDTree(places[good].mean(1))
    fresh, laid, gone = [], [], set()
    for i in np.flatnonzero(~pictured):
        k, corners = mine[i]
        near = good[tree.query(places[i].mean(0), k=min(24, len(good)))[1]]
        sided = near[normal[near] @ normal[i] > 0.5]
        near = sided if len(sided) else near
        # one point of that face's picture, its middle: a corner laid by where it falls on the face strays off the
        # face's swatch, and the palette has another colour there
        uv = uvs[near[0]].mean(0)
        if np.abs(uvs[i] - uv).max() < 2e-5:
            continue                                                    # laid already
        fresh.append('vt %.5f %.5f' % tuple(uv))
        laid.append('f ' + ' '.join('/'.join((c[0], str(len(vt) + len(fresh))) + tuple(c[2:])) for c in corners))
        gone.add(k)
    if laid:
        rewood.write_obj(path, [l for k, l in enumerate(body) if k not in gone], rest, len(vt), fresh,
                         {M + name: laid})
    return len(laid)


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    total = collections.Counter()
    for path in paths:
        total.update(move(path))
    total['stray'] += strays(os.path.join(FOLDER, 'rudder.obj'), 'fuselage')
    total += collections.Counter()                              # none is no count
    paint('black', (24, 24, 25), 50, 140)           # far darker than it reads in the viewer's sun
    paint('cowl', COWL, 60, 165, cloud=0.012)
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
