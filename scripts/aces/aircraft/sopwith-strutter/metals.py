#!/usr/bin/env python3
"""
Gives the Sopwith 1 1/2 Strutter's engine, guns, struts, wires, wheels, propeller and cockpit woodwork materials of
their own, in the shipped OBJs. Its conversion gave iron, alloy, brass and the gun one flat colour each, and drew the
struts, wires, tyres and woodwork into the fittings' skin, a few texels to a part: orange planks, white rods.

- the Clerget's nine cylinders: cylinder, dark turned steel unrolled about each, browned by heat toward its head;
  its induction pipes on the shared copper;
- the cowling, inside and out, and its cheeks: cowl, dull sheet aluminium with no relief, wrapped about the engine's axis;
- the Scarff ring, its plate, posts and bow: the shared gun steel; the Vickers, the Lewis, the crankcase and the
  pushrods: steel, near black and near neutral; the Lewis's grip: gunstock, walnut;
- the interplane struts, the tail skid and the wing-tip skids: the shared spruce, the grain along each; the
  centre-section's steel tubes, the undercarriage's legs and axle, the struts' sockets and the fittings: paint, a
  dark grey;
- the wires: the shared casting, grey; the tyres: tyre, a near-black rubber; the wheels' covers: cover, doped fabric in khaki;
- the cockpits' walls, floors, bulkhead and board: cabin, dark varnished ply, at the pine's scale, the grain along the fuselage;
- the propeller: a picture from where each texel is on the blade (acpainters.py), in mahogany.

    metals.py

Which part a face of the fittings is of is read from the clean skin's colour under it, and from its piece's size and
place. Every texel is computed: nothing is drawn from another image. Run with Python's -I, after acweapon.py; needs
numpy, scipy and Pillow. Run it again and only the textures are written, the same.
"""
import glob, importlib.util, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
from acmaps import noise
from materials import emptied

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

ROOT = os.path.normpath(os.path.join(SCRIPTS, '..', '..'))
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-strutter')
CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-strutter')
M = 'aircraft/sopwith-strutter/'
painters.FOLDER, painters.M = FOLDER, M                   # its propeller's picture, written here
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
GUN = 64.0                                      # a gunner's gun is at 64 to the metre (acweapon.py)
BLUED, CAST, BRASS, RUBBER = 'aircraft/common/gunsteel', 'aircraft/common/casting', 'aircraft/common/brass', 'aircraft/common/rubber'
COPPER, SPRUCE, PINE = 'aircraft/common/copper', 'aircraft/common/spruce', 'aircraft/common/pine'
WOOD = 1.6                                      # metres to one repeat of a shared wood (woods.py)
AXIS = 0.05                                     # the engine's axis, above the OBJ's origin
SHEET = 0.5                                     # metres to one repeat of the cowl's aluminium

# Each material's roughness and specularity. surfaces/sopwith-strutter.py holds the same.
WOODS = ((72.0, 39.0, 15.0), (78.0, 43.0, 17.0))        # the airscrew's plies as they are first painted, before mahogany()
STOCK = ((29.0, 17.0, 10.0), (18.0, 10.0, 6.0))         # the guns' walnut
FINISH = {'cylinder': (1.0, 2.0), 'cowl': (0.5, 2.0), 'cover': (1.0, 1.25),
          'propeller': (0.75, 3.0), 'steel': (0.7, 1.5), 'paint': (1.0, 1.25),
          'tyre': (1.0, 1.0), 'cabin': (1.0, 1.5),
          'gunstock': (1.0, 2.5)}
# what each one's shine is multiplied by, to make its specularmap's reflectance (acpainters.write_scaled)
GAIN = {'cylinder': 1.5, 'cowl': 1.25, 'cover': 1.0, 'propeller': 1.0, 'steel': 1.0, 'paint': 1.0, 'tyre': 0.6, 'cabin': 1.0,
        'gunstock': 1.0}
# the conversion's materials that nothing wears after this
FLAT = ('iron', 'alloy', 'brass', 'gun', 'parabellum')

# The fittings' colours in the clean skin, and what each is: (colour, kind).
PALETTE = [((0xc8, 0x57, 0x1d), 'strut'), ((0x4c, 0x41, 0x3b), 'cabane'), ((0x9a, 0x9d, 0x9c), 'wire'),
           ((0xc8, 0xc2, 0xab), 'fitting'), ((0x1b, 0x1b, 0x1b), 'black'), ((0x2a, 0x25, 0x26), 'disc'),
           ((0x2a, 0x25, 0x24), 'tyre'), ((0xa8, 0x78, 0x44), 'interior'), ((0x97, 0x76, 0x46), 'skid'),
           ((0x40, 0x2a, 0x18), 'leather')]


# ---- the pictures

def cylinder():
    """A Clerget's cylinder unrolled, once about it across and from its foot to its head up: steel turned all over,
    dark with oil, browned by heat toward the head. Its fins are the model's own, so the picture has no relief."""
    w = h = 256
    u, v = painters.grid(w, h)
    broad, turned = noise((h, w), 30, 1971), noise((h, w), (1.5, 50), 1972)
    heat = np.clip((v - 0.45) / 0.5, 0, 1)[..., None]
    colour = np.array((40.0, 40.0, 41.0)) * (1 - heat) + np.array((46.0, 40.0, 35.0)) * heat
    colour *= (1 + 0.07 * broad + 0.03 * turned)[..., None]
    shine = 62 * (1 + 0.08 * broad + 0.04 * turned)
    painters.write_scaled(FOLDER, M, 'cylinder', colour, np.zeros((h, w)), np.dstack((shine,) * 3), 175 + 6 * broad,
                   FINISH['cylinder'])


def cowl():
    """The cowling's sheet aluminium, a tile half a metre square: dull, clouded, a faint brushing about the nose, and
    no relief at all, so that no face turns the light against its neighbour."""
    w = h = 512
    broad, brushed = noise((h, w), 60, 1973), noise((h, w), (60, 2.0), 1974)
    colour = np.array((68.0, 70.0, 70.0)) * (1 + 0.04 * broad + 0.015 * brushed)[..., None]
    shine = 42 * (1 + 0.06 * broad + 0.04 * brushed)
    painters.write_scaled(FOLDER, M, 'cowl', colour, np.zeros((h, w)), np.dstack((shine,) * 3), 150 + 6 * broad,
                   FINISH['cowl'])


def cover():
    """A wheel cover's doped fabric, a tile: white gone to cream, clouded, a soft weave, hardly a shine."""
    w = h = 256
    broad, soft = noise((h, w), 30, 1975), noise((h, w), 2.5, 1976)
    colour = np.array(CREAM) * (1 + 0.06 * broad + 0.02 * soft)[..., None]
    painters.write_scaled(FOLDER, M, 'cover', colour, 0.1 * soft, np.dstack((30 * (1 + 0.08 * broad),) * 3),
                   110 + 6 * broad, FINISH['cover'])


KHAKI = (70.0, 64.0, 46.0)
CREAM = (150.0, 146.0, 132.0)               # a wheel cover's white dope: Le Bourget's, the RAF Museum's


def cabin():
    """The cockpits' woodwork, a tile: varnished plywood gone dark, the grain along u, hardly any relief. The shared
    pine is a bright orange from the pilot's seat."""
    w, h = 1024, 512
    broad, grain, ring = noise((h, w), 40, 1983), noise((h, w), (1.2, 50), 1984), noise((h, w), (6, 160), 1985)
    colour = np.array((88.0, 58.0, 36.0)) * (1 + 0.06 * broad + 0.07 * grain + 0.05 * ring)[..., None]
    painters.write_scaled(FOLDER, M, 'cabin', colour, 0.15 * grain, np.dstack((38 * (1 + 0.08 * broad),) * 3),
                   150 + 6 * broad, FINISH['cabin'])


def steel():
    """The guns' and the engine's dark steel, a tile: near black and near neutral, so that it reads as neither white
    in the sun nor navy in the shade; clouded, a faint streak along u, no relief."""
    w = h = 256
    broad, streak = noise((h, w), 20, 1977), noise((h, w), (1.5, 20), 1978)
    colour = np.array((25.0, 25.0, 26.0)) * (1 + 0.05 * broad + 0.02 * streak)[..., None]
    shine = 46 * (1 + 0.06 * broad + 0.04 * streak)
    painters.write_scaled(FOLDER, M, 'steel', colour, np.zeros((h, w)), np.dstack((shine,) * 3), 165 + 5 * broad,
                   FINISH['steel'])


def paint():
    """The undercarriage's and the fittings' dark grey paint, a tile: plain, clouded, hardly a shine, so that a tube
    in the sun stays grey."""
    w = h = 256
    broad, soft = noise((h, w), 30, 1979), noise((h, w), 3.0, 1980)
    colour = np.array((40.0, 42.0, 40.0)) * (1 + 0.05 * broad + 0.015 * soft)[..., None]
    painters.write_scaled(FOLDER, M, 'paint', colour, np.zeros((h, w)), np.dstack((30 * (1 + 0.08 * broad),) * 3),
                   115 + 6 * broad, FINISH['paint'])


def tyre():
    """The tyres' rubber, a tile: near black, clouded, dull. The shared rubber reads a mottled grey-brown here."""
    w = h = 256
    broad, soft = noise((h, w), 30, 1981), noise((h, w), 3.0, 1982)
    colour = np.array((24.0, 24.0, 25.0)) * (1 + 0.05 * broad + 0.02 * soft)[..., None]
    painters.write_scaled(FOLDER, M, 'tyre', colour, np.zeros((h, w)), np.dstack((18 * (1 + 0.08 * broad),) * 3),
                   90 + 6 * broad, FINISH['tyre'])


def mahogany():
    """The propeller's wood, redder: painters.propeller() paints the walnut and ash of WOODS, and a Sopwith's airscrew is
    mahogany, its plies close in colour."""
    path = os.path.join(FOLDER, 'propeller.jpg')
    image = np.asarray(Image.open(path).convert('RGB')).astype(float)
    wood = image[..., 0] > image[..., 2] * 1.25               # not the boss's steel
    soft = np.dstack([ndimage.gaussian_filter(image[..., k], 14) for k in range(3)])
    image[wood] = (0.15 * image + 0.85 * soft)[wood]          # the plies nearer one another, or they read as stripes
    # its mean held at the dark red-brown it has worn, whatever the AEG's woods: brighter read as orange
    image[wood] = np.clip(image[wood] * np.array((37.0, 21.0, 12.0)) / image[wood].mean(0), 0, 255)
    Image.fromarray(image.round().astype(np.uint8)).save(path, quality=92)


# ---- laying faces

def tiled(some, material, tile=None):
    return painters.lay_tile(some, material, tile)


def along(part, material, rng):
    """A long part's faces wrapped about its length on a wood: u along it, the grain's way, and v about it at the
    wood's own scale, the seam at one edge."""
    points = np.concatenate(part)
    middle = points.mean(0)
    axes = np.linalg.svd(points - middle, full_matrices=False)[2]
    c = points - middle
    radius = np.hypot(c @ axes[1], c @ axes[2]).mean()
    start = rng.uniform(0, 1, 2)
    out = []
    for p in part:
        q = p - middle
        if abs(painters.facing(p) @ axes[0]) > 0.8:
            out.append((material, [(start[0] + a / WOOD, start[1] + b / WOOD) for a, b in zip(q @ axes[1], q @ axes[2])]))
        else:
            out.append((material, list(zip(start[0] + q @ axes[0] / WOOD,
                                           start[1] + painters.about(q, axes[1], axes[2]) * 2 * np.pi * radius / WOOD))))
    return out


def boards(part, material, rng, grain=X):
    """Faces laid flat on a wood, each across the axis that it most faces, the grain along `grain` where the face
    holds it."""
    start = rng.uniform(0, 1, 2)
    out = []
    for p in part:
        a, b = [i for i in range(3) if i != int(np.argmax(np.abs(painters.facing(p))))]
        if b == grain:
            a, b = b, a
        out.append((material, [(start[0] + q[a] / WOOD, start[1] + q[b] / WOOD) for q in p]))
    return out


def each(places, lay):
    """Lays the faces piece by piece: lay(the piece's faces, their points, its lowest and highest corners)."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        some = [places[i] for i in part]
        points = np.concatenate(some)
        laid = lay(some, points, points.min(0), points.max(0))
        if laid:
            for i, one in zip(part, laid):
                out[i] = one
    return out


def lay_iron(places, colours):
    """The Clerget: each cylinder unrolled about its own line, out from the engine's axis; the crankcase and the
    back plate on the casting; the rest on gun steel."""
    def lay(some, points, low, high):
        if len(some) > 2000:
            middle = (low + high) / 2
            out_ = np.array((0.0, middle[UP] - AXIS, middle[ACROSS]))
            out_ /= np.linalg.norm(out_)
            side = np.cross(out_, np.eye(3)[X])
            reach = (points - (0, AXIS, 0)) @ out_
            laid = []
            for p in some:
                q = p - middle
                laid.append(('cylinder', list(zip(painters.about(q, np.eye(3)[X], side) + 0.5,
                                                  ((p - (0, AXIS, 0)) @ out_ - reach.min()) / np.ptp(reach)))))
            return laid
        return tiled(some, 'steel')
    return each(places, lay)


def wrapped(some):
    """Faces of the cowling on its sheet, wrapped about the engine's axis; those that face ahead or aft, flat."""
    turns = round(2 * np.pi * 0.55 / SHEET)
    laid = []
    for p in some:
        q = p - (0, AXIS, 0)
        if abs(painters.facing(p)[X]) > 0.8:
            laid.append(('cowl', [(a[UP] / SHEET, a[ACROSS] / SHEET) for a in q]))
        else:
            laid.append(('cowl', list(zip(painters.about(q, np.eye(3)[UP], np.eye(3)[ACROSS]) * turns, q[:, X] / SHEET))))
    return laid


def lay_alloy(places, colours):
    """The cowling's alloy wrapped about the engine's axis; the Scarff ring's plate, posts and bow on gun steel; the
    struts' sockets and the wings' plates on the casting."""
    def lay(some, points, low, high):
        if low[X] > 3.2 and len(some) > 500:
            return wrapped(some)
        if 0.2 < low[X] and high[X] < 1.2 and low[UP] > 0.45 and abs(points[:, ACROSS].mean()) < 0.5:
            return tiled(some, BLUED)
        return tiled(some, 'paint')
    return each(places, lay)


def lay_brass(places, colours):
    """The induction pipes, ahead, on copper; the tank on brass."""
    return each(places, lambda some, points, low, high: tiled(some, COPPER if low[X] > 3.0 else BRASS))


def lay_gun(places, colours):
    """The Scarff ring on gun steel; the Vickers on the dark steel."""
    return each(places, lambda some, points, low, high: tiled(some, BLUED if high[X] < 1.2 else 'steel'))


def lay_lewis(places, colours):
    """The observer's Lewis: its grip, which hangs, on walnut; the rest on the dark steel."""
    return each(places, lambda some, points, low, high: tiled(
        some, 'gunstock' if np.ptp(points[:, UP]) > 2 * np.ptp(points[:, X]) else 'steel', 0.12))


def lay_cowl(places, colours):
    """The cowling's outside and its cheeks, which the conversion paints khaki as the fabric is: sheet aluminium."""
    return each(places, lambda some, points, low, high: wrapped(some) if low[X] > 3.25 else None)


def lay_covers(places, colours):
    return [('cover', [(q[X] / 0.5, q[UP] / 0.5) for q in p]) for p in places]


def kind(colour):
    return min(PALETTE, key=lambda entry: np.abs(np.array(entry[0]) - colour).sum())[1]


def lay_fittings(places, colours):
    """The fittings, each piece by the clean skin's colour under it. The coamings and cushions stay, in leather."""
    rng = np.random.default_rng(1916)
    out = [None] * len(places)
    for part in painters.pieces(places):
        some = [places[i] for i in part]
        points = np.concatenate(some)
        low, high = points.min(0), points.max(0)
        what = kind(np.median(colours[part], axis=0))
        if what == 'cabane':
            laid = tiled(some, 'paint')                 # steel tube, painted dark: the RAF Museum's, Le Bourget's
        elif what in ('strut', 'skid'):
            laid = along(some, SPRUCE, rng)
        elif what == 'interior':
            laid = boards(some, 'cabin', rng, ACROSS if (high - low)[X] < 0.05 else X)
        elif what == 'tyre':
            laid = tiled(some, 'tyre')
        elif what == 'disc':
            laid = [('cover', [(q[X] / 0.5, q[UP] / 0.5) for q in p]) for p in some]
        elif what == 'wire':
            laid = tiled(some, CAST)                    # grey, as steel wire is: gun steel reads as black cord
        elif what == 'fitting' or (what == 'black' and high[UP] < -0.4):
            laid = tiled(some, 'paint')                 # the undercarriage's legs and axle, the hubs
        elif what == 'black':
            laid = tiled(some, 'steel')
        else:
            continue
        for i, one in zip(part, laid):
            out[i] = one
    return out


def move(path, source, lay, skin=None, scale=1.0):
    """Moves a file's faces of one material to those that `lay` gives each, at the texture coordinates it gives; a
    face that it gives nothing stays. `lay` takes the faces' corners and the clean skin's colour at each one's
    middle."""
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')]) / scale
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    mine, material = {}, None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + source:
            mine[k] = [c.split('/') for c in line.split()[1:]]
    if not mine:
        return 0
    colours = None
    if skin is not None:
        h, w = skin.shape[:2]
        at = np.array([vt[[int(c[1]) - 1 for c in corners]].mean(0) for corners in mine.values()])
        colours = skin[((1 - at[:, 1] % 1) * h).astype(int) % h, ((at[:, 0] % 1) * w).astype(int) % w]
    laid = dict(zip(mine, lay([v[[int(c[0]) - 1 for c in corners]] for corners in mine.values()], colours)))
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
    skin = np.asarray(Image.open(os.path.join(CLEAN, 'fittings.jpg')).convert('RGB')).astype(float)
    total = dict.fromkeys(FLAT + ('fittings',), 0)
    for path in paths:
        scale = GUN if path.endswith(('-gun.obj', '-post.obj')) else 1.0
        total['iron'] += move(path, 'iron', lay_iron, None, scale)
        total['alloy'] += move(path, 'alloy', lay_alloy, None, scale)
        total['brass'] += move(path, 'brass', lay_brass, None, scale)
        total['gun'] += move(path, 'gun', lay_gun, None, scale)
        total['parabellum'] += move(path, 'parabellum', lay_lewis, None, scale)
        total['fittings'] += move(path, 'fittings', lay_fittings, skin, scale)
        total['fittings'] += move(path, 'fuselage', lay_cowl)
        if os.path.basename(path).startswith('wheels'):         # the covers' outer faces, in a squadron's red and white
            total['fittings'] += move(path, 'fuselage', lay_covers)
    painters.FINISH = dict(painters.FINISH, propeller=FINISH['propeller'], gunstock=FINISH['gunstock'])
    painters.GAIN = dict(painters.GAIN, **GAIN)
    for picture in (cylinder, cowl, cover, steel, paint, tyre, cabin):
        picture()
    painters.gunstock(STOCK)
    painters.propeller([p for p in paths if os.path.basename(p).startswith('propeller')], WOODS)
    mahogany()
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the metals have their textures')


if __name__ == '__main__':
    main()
