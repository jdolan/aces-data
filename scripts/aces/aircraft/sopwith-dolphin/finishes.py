#!/usr/bin/env python3
"""
Gives the parts of the Sopwith Dolphin that are not fabric materials of their own, in the shipped OBJs. Its conversion
gave the engine's cover, the cabane's tubes and every small fitting one flat pale colour, the exhausts one flat brown,
and baked the struts, wires, tyres, wheel covers and radiators into the fittings' skin, a few texels each: the nose
read as chalk, the tubes as white sticks, the struts as orange planks and the airscrew as grey card.

- the engine's cover between the guns: cowl, light grey paint on sheet metal, a tile of this
  aircraft's own with no relief;
- the cabane's frame, the undercarriage's legs and axle, the rudder's post, the strut ends, the radiators' frames
  and the other small fittings: tubes, steel in dark grey paint;
- the exhaust manifolds and their pipes: manifold, burnt steel, one even colour (a patched tile rings a thin pipe);
- the interplane struts and the tail skid: spruce, woods.py's in a paler honey of this aircraft's own, its grain
  along each; the cockpit's
  walls, floor and board, which were a few orange texels stretched: the shared pine;
- the wires: the shared gun steel; the tyres: the shared rubber; the radiators' cores: the shared radiator;
- the wheels' covers: disc, doped fabric in the airframe's khaki;
- the airscrew: propeller, a picture from where each texel is on the blade (its plies and its boss's plate, painted
  here), and its blades painted grey
  beyond the boss; its boss's plate and its bolts on gun steel.

    finishes.py

What a face of the fittings' skin is follows from the band of the atlas that its texture coordinates lie in and the
clean skin's colour there. Run with Python's -I, after the conversion's other steps and before acocclusion.py; needs
numpy, scipy and Pillow. Run it again and only the textures are written, the same.
"""
import glob, importlib.util, json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
ROOT = os.path.normpath(os.path.join(SCRIPTS, '..', '..'))
sys.path.insert(0, SCRIPTS)
import materials, woods
from acmaps import noise, write_material

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

NAME = 'sopwith-dolphin'
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', NAME)
CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', NAME)
M = 'aircraft/%s/' % NAME
painters.FOLDER, painters.M = FOLDER, M                   # its helpers find this aircraft's faces by its materials' names
PROPELLER = (0.5, 1.25, 3.0)                    # the airscrew's roughness, hardness and specularity
PLY = 0.028                                     # seven or so plies through the boss, as the photographs show
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
BLUED, RUBBER, CORE, SPRUCE = 'materials/gunsteel', 'materials/rubber', 'materials/radiator', M + 'spruce'
# The struts' spruce, pale honey under a clear varnish as C3988's are (photos/sopwith-dolphin/
# cosford-struts-fuselage-left.jpg): the shared spruce, browned by its varnish, read as mahogany beside them.
HONEY = dict(woods.WOODS['spruce'], early=(190, 140, 70), late=(150, 105, 48))
PINE = 'woods/pine'
BOSS = 0.20                                     # the airscrew's boss is varnished out to here, in metres from its axis
WOOD_TILE = 1.6                                 # metres to one repeat of a shared wood (woods.py)
WIRE = 0.012                                    # a wire is no thicker than this, in metres

# Each painted material of this aircraft's own: its colour, far darker than the paint looks (the viewer's sun is
# strong), its specular level and gloss, and its roughness, hardness and specularity. surfaces/sopwith-dolphin.py
# names them in MATERIALS, so that a rebuild leaves them alone.
PAINTS = {
    # the nose's sheet metal in light grey paint, as the RAF Museum's C3988 has it (hendon-nose-cowl-propeller-hub.jpg)
    'cowl': ((112.0, 118.0, 120.0), 138, 228, (3.15, 4.47, 2.36)),      # as shiny as the nose's sides (`nose`)
    # steel tube and fittings in dark grey paint; the radiators' frames, black on C3988
    'tubes': ((40.0, 42.0, 42.0), 44, 150, (1.0, 1.25, 2.0)),
    # an exhaust's steel in black enamel, burnt dull, a little brown (hendon-nose-exhaust-radiator-left.jpg)
    'manifold': ((27.0, 24.0, 22.0), 34, 110, (1.0, 1.0, 1.5)),
    # the airscrew's blades, painted grey beyond its varnished boss (hendon-nose-cowl-propeller-hub.jpg)
    'blade': ((66.0, 65.0, 58.0), 34, 120, None),
    # a wheel cover's doped fabric, in the airframe's khaki
    'disc': ((72.0, 70.0, 52.0), 30, 110, (1.0, 1.0, 1.25)),
}
FLAT = ('alloy', 'exhaust')                     # the conversion's materials that nothing wears after this


def paint(name):
    """A painted material, a tile: one colour, clouded broadly and faintly, with no relief: a relief turns from
    face to face where faces are laid flat by their own axes, and flecks the highlight."""
    rgb, shine, gloss, finish = PAINTS[name]
    w = h = 256
    broad, soft = noise((h, w), 30, 1918), noise((h, w), 6, 1919)
    colour = np.array(rgb) * (1 + 0.05 * broad + 0.015 * soft)[..., None]
    write_material(FOLDER, M, name, colour, np.zeros((h, w)), np.dstack((shine * (1 + 0.06 * broad),) * 3),
                   gloss + 5 * broad, finish)


def spruce():
    """The struts' wood, a tile of this aircraft's own: woods.py's spruce in a paler colour."""
    woods.OUT, woods.MAT = FOLDER, woods.MAT.replace('woods/%(name)s', M + '%(name)s')
    woods.paint('spruce', HONEY)


def propeller(paths):
    """Paints the propeller's texture: each file's faces lie about its hub, the airscrew's axis along x. It is this
    aircraft's own painter, in walnut and ash by turns, as the Albatros C.III's is: the AEG G.IV's, which it once
    borrowed, now paints the one warm brown of the survivor in Ottawa."""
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
    write_material(FOLDER, M, 'propeller', colour, height, np.dstack((shine,) * 3), gloss, PROPELLER)


def blades(path):
    """Paints the airscrew's blades grey beyond its boss, over the wood that propeller() drew: the paint ends
    in a soft line across each blade."""
    faces = painters.faces_of(path, 'propeller')
    files = [os.path.join(FOLDER, 'propeller' + end) for end in ('.jpg', '_spec.png', '_norm.jpg')]
    colour, shine, normal = [np.array(Image.open(f)).astype(float) for f in files]
    size = colour.shape[0]
    pos, _ = painters.raster(size, [uv for _, uv in faces], [p for p, _ in faces])
    radius = np.hypot(pos[..., UP], pos[..., ACROSS])
    painted = np.clip((radius - BOSS) / 0.012, 0, 1)
    rgb, level, gloss, _ = PAINTS['blade']
    broad = noise((size, size), 40, 1920)
    colour += painted[..., None] * (np.array(rgb) * (1 + 0.05 * broad)[..., None] - colour)
    shine += painted[..., None] * (np.array((level, level, level, gloss)) - shine)
    normal += painted[..., None] * (np.array((127.5, 127.5, 255.0)) - normal)
    for a, f in zip((colour, shine, normal), files):
        Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(f, quality=92)


def move(path, source, lay):
    """Moves a file's faces of one material to those that `lay` gives each, at the texture coordinates it gives; a
    face that it gives nothing stays. `lay` takes each face's corners and its texture coordinates as they were."""
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    mine, material = {}, None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == source:
            mine[k] = [c.split('/') for c in line.split()[1:]]
    if not mine:
        return 0
    places = [v[[int(c[0]) - 1 for c in corners]] for corners in mine.values()]
    uvs = [vt[[int(c[1]) - 1 for c in corners]] for corners in mine.values()]
    laid = dict(zip(mine, lay(places, uvs)))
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
    kept = [l for i, l in enumerate(kept) if not (l.startswith('usemtl ') and materials.emptied(kept, i))]
    while kept and not kept[-1]:
        kept.pop()
    kept += mapped
    for target in sorted(groups):
        kept += ['usemtl ' + target] + groups[target]
    open(path, 'w').write('\n'.join(kept) + '\n')
    return sum(len(faces) for faces in groups.values())


def tiled(places, part, material, tile=None):
    return zip(part, painters.lay_tile([places[i] for i in part], material, tile))


def wooden(places, part):
    """A wooden part's faces on the shared spruce at its own scale, the grain along the part: a long part unrolled
    about its length, its seam where the angle turns over; any other flat by each face."""
    some = [places[i] for i in part]
    if not painters.long(some):
        return [(i, (SPRUCE, painters.box(p, (WOOD_TILE, WOOD_TILE)))) for i, p in zip(part, some)]
    points = np.concatenate(some)
    middle = points.mean(0)
    axes = np.linalg.svd(points - middle, full_matrices=False)[2]
    c = points - middle
    girth = 2 * np.pi * np.hypot(c @ axes[1], c @ axes[2]).mean()
    out = []
    for i, p in zip(part, some):
        q = p - middle
        out.append((i, (SPRUCE, list(zip(q @ axes[0] / WOOD_TILE,
                                          painters.about(q, axes[1], axes[2]) * girth / WOOD_TILE)))))
    return out


def thickness(points):
    """A piece's second greatest extent about its own axes: a wire's or a strut's chord."""
    c = points - points.mean(0)
    return np.sort(np.ptp(c @ np.linalg.svd(c, full_matrices=False)[2].T, axis=0))[1]


# ---- the fittings' skin

def fittings(skin, bands):
    """What lays the fittings' faces, by the clean skin's picture and its atlas's bands."""
    h, w = skin.shape[:2]

    def band(uv):
        y = (1 - np.mean(uv[:, 1])) * h
        return next((name for name, (x0, y0, x1, y1) in bands.items() if y0 <= y < y1), None)

    def colour(uv):
        u, v = np.mean(uv, axis=0)
        return skin[int((1 - v) * h) % h, int(u * w) % w].astype(float)

    def lay(places, uvs):
        out = [None] * len(places)
        for part in painters.pieces(places):
            kind = band(uvs[part[0]])
            points = np.concatenate([places[i] for i in part])
            size = np.ptp(points, axis=0)
            if kind == 'tyre':
                laid = tiled(places, part, RUBBER)
            elif kind == 'metal':                       # a side radiator's core
                laid = tiled(places, part, CORE)
            elif kind == 'strut':
                r, g, b = np.median([colour(uvs[i]) for i in part], axis=0)
                if r > 120 and r - b > 50:              # the palette's orange: wood
                    laid = wooden(places, part)
                elif min(size[X], size[UP]) > 0.4 and size[ACROSS] < 0.08:      # a wheel's cover
                    laid = [(i, ('disc', [(q[X] / 0.5, q[UP] / 0.5) for q in places[i]])) for i in part]
                elif thickness(points) < WIRE:
                    laid = tiled(places, part, BLUED)
                else:
                    laid = tiled(places, part, 'tubes')
            elif kind == 'interior' and points[:, X].mean() < -2:      # the tail skid, a flat orange
                laid = wooden(places, part)
            elif kind == 'interior':                    # the cockpit's walls, floor and board, which were orange
                laid = [(i, (PINE, painters.box(places[i], (WOOD_TILE, WOOD_TILE)))) for i in part]
            else:
                continue                                # the cockpit's leather keeps the skin
            for i, one in laid:
                out[i] = one
        return out
    return lay


# ---- the flat colours

def lay_alloy(places, uvs):
    """The pale alloy's faces: the engine's cover, the great piece on the nose, and the cabane's frame on the cowl's
    grey; the rest, tubes,
    fittings and the radiators' frames, on the dark grey."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        points = np.concatenate([places[i] for i in part])
        low, high = points.min(0), points.max(0)
        size = high - low
        cover = len(part) > 1000 and size[X] > 1.0
        # the cabane: the frame over the cockpit and its uprights, pale grey as the nose on C3988
        cover = cover or (low[UP] > 0.45 and 0.8 < low[X] and high[X] < 2.2 and abs(points[:, ACROSS].mean()) < 0.5)
        for i, one in tiled(places, part, 'cowl' if cover else 'tubes'):
            out[i] = one
    return out


def lay_exhaust(places, uvs):
    """The exhaust's faces: the manifolds and pipes on burnt steel; the airscrew's bolts and the other small things
    of its colour on gun steel."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        points = np.concatenate([places[i] for i in part])
        small = np.ptp(points, axis=0).max() < 0.16 and len(part) > 500
        for i, one in tiled(places, part, BLUED if small else 'manifold'):
            out[i] = one
    return out


def lay_boss(places, uvs):
    """The airscrew's boss plate, which wore the fuselage's skin: gun steel. C3988's is copper, but the shared copper
    is hammered and orange, and read as a lump of ore on a flat plate."""
    return [one for _, one in tiled(places, range(len(places)), BLUED)]


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    for name in PAINTS:
        if PAINTS[name][3]:
            paint(name)
    spruce()
    propeller([p for p in paths if os.path.basename(p) == 'propeller.obj'])
    blades(os.path.join(FOLDER, 'propeller.obj'))
    skin = np.array(Image.open(os.path.join(CLEAN, 'fittings.jpg')).convert('RGB'))
    lay_fittings = fittings(skin, json.load(open(os.path.join(CLEAN, 'atlas.json')))['fittings'])
    total = dict.fromkeys(('fittings', 'alloy', 'exhaust', 'boss'), 0)
    for path in paths:
        total['fittings'] += move(path, M + 'fittings', lay_fittings)
        total['alloy'] += move(path, M + 'alloy', lay_alloy)
        total['exhaust'] += move(path, M + 'exhaust', lay_exhaust)
        if os.path.basename(path) == 'propeller-hub.obj':
            total['boss'] += move(path, M + 'fuselage', lay_boss)
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the finishes have their textures')


if __name__ == '__main__':
    main()
