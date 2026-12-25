#!/usr/bin/env python3
"""
Gives the parts of the Sopwith Pup that are not fabric materials of their own, in the shipped OBJs. Its conversion
gave the Le Rhône, the cowling's inside, the wires and the gun one flat colour each, drew the cowling and the nose's
panels on the fuselage's fabric skin, pale and streaked, and the struts, tyres and wheel covers on the fittings',
orange under black speckle.

- the cowling and the nose's sheet panels: cowl, spun aluminium of this aircraft's own, plain and dark, with no
  relief, wrapped about the engine's axis;
- the Le Rhône: its cylinders and their fins, the rockers and the airscrew's plates on the shared gun steel, its
  crankcase, back plate and plugs on the shared casting, its induction pipes on the shared copper;
- the wires on the shared gun steel, the strut sockets, horns, hub caps and axle on the shared casting;
- the Vickers on the shared gun steel;
- the interplane and cabane struts, the undercarriage's legs and the tail skid on the shared spruce, the grain
  along each;
- the tyres on the shared rubber, and the wheels' covers on disc, doped fabric in the wings' khaki;
- the propeller: a picture from where each texel is on the blade, as the AEG G.IV's is (aircraft/aeg-g4/metals.py),
  in the red brown of varnished mahogany.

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
from acmaps import noise, write_material
from materials import emptied

_spec = importlib.util.spec_from_file_location('aeg_metals', os.path.join(SCRIPTS, 'aircraft', 'aeg-g4', 'metals.py'))
aeg = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(aeg)

ROOT = os.path.normpath(os.path.join(SCRIPTS, '..', '..'))
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-pup')
CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-pup')
M = 'aircraft/sopwith-pup/'
aeg.FOLDER, aeg.M = FOLDER, M                   # its propeller's picture, written here
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
CAST, BLUED, COPPER, RUBBER = 'materials/casting', 'materials/gunsteel', 'materials/copper', 'materials/rubber'
SPRUCE, GRAIN = 'woods/spruce', 1.6             # the shared spruce, and the metres that its tile covers
AXIS = 0.14                                     # the engine's axis, above the OBJ's origin
SHEET = 0.5                                     # metres to one repeat of the cowl's aluminium
ROUND = 5 * SHEET / (2 * np.pi)                 # the radius that it is wrapped at: five repeats about the nose
BAND = 1 - 1072 / 2048.0                        # the fuselage skin's sheet metal lies under this v (atlas.json)

# Each material's roughness, hardness and specularity. surfaces/sopwith-pup.py holds the same.
FINISH = {'cowl': (0.5, 1.75, 2.0), 'disc': (1.0, 1.0, 1.25), 'propeller': (0.75, 1.25, 3.0)}
aeg.FINISH = dict(aeg.FINISH, **FINISH)
KHAKI = (87.0, 81.0, 48.0)                      # the wings' paint, as the source has it
# the conversion's flat materials that nothing wears after this
FLAT = ('iron', 'alloy', 'brass', 'gun')


# ---- the pictures

def cowl():
    """Spun aluminium, a tile half a metre square: plain, far darker than it looks in the sun, its brushing about
    the nose (along v), broad clouding, and no relief at all: a slope from face to face shows as flecks."""
    size = 512
    brushed, broad = noise((size, size), (30, 1.2), 1916), noise((size, size), 80, 1917)
    colour = np.array((80.0, 82.0, 84.0)) * (1 + 0.02 * brushed + 0.03 * broad)[..., None]
    shine = 84 * (1 + 0.05 * brushed + 0.04 * broad)
    write_material(FOLDER, M, 'cowl', colour, np.zeros((size, size)), np.dstack((shine, shine, shine * 1.02)),
                   188 + 4 * broad, FINISH['cowl'])


def disc():
    """A wheel cover's doped fabric, 60 cm across, in the wings' khaki: clouded, a soft weave, a little dust toward
    the rim, hardly a shine."""
    size = 512
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size - 0.5
    radius = np.hypot(x, y) / 0.5
    broad, weave = noise((size, size), 40, 1965), noise((size, size), 0.8, 1966)
    tone = 1 + 0.04 * broad + 0.012 * weave - 0.05 * np.clip((radius - 0.6) / 0.4, 0, 1) ** 2
    write_material(FOLDER, M, 'disc', np.array(KHAKI) * tone[..., None], 0.06 * weave,
                   np.full((size, size, 3), 30.0), 70, FINISH['disc'])


def mahogany():
    """The propeller's wood, to the red brown of varnished mahogany, its plies close in colour: aeg.propeller()
    paints the AEG's dark walnut and ash by turns. The boss's steel, which is not brown, is left. Its relief goes,
    and most of its shine: the blades' many small charts turn a slope from one to the next, which broke the
    highlight into white flecks."""
    path = os.path.join(FOLDER, 'propeller.jpg')
    a = np.asarray(Image.open(path).convert('RGB'), float)
    wood = a[..., 0] > 1.25 * a[..., 2]
    if a[wood].mean() < 30:                             # as aeg.propeller() left it
        mean = a[wood].mean(0)
        a[wood] = (mean + 0.45 * (a[wood] - mean)) * (1.9, 1.35, 1.05)
        Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(path, quality=92)
    Image.new('RGB', a.shape[1::-1], (128, 128, 255)).save(os.path.join(FOLDER, 'propeller_norm.jpg'), quality=92)
    path = os.path.join(FOLDER, 'propeller_spec.png')
    shine = np.asarray(Image.open(path).convert('RGBA'), float)
    shine[..., :3] = np.where(wood[..., None], 34.0, shine[..., :3])
    Image.fromarray(shine.round().astype(np.uint8)).save(path)


# ---- laying each part

def lay_sheet(places):
    """The cowling and the panels, wrapped about the engine's axis at one radius, so that the aluminium runs on
    from panel to panel; what faces ahead or aft, flat."""
    out = []
    for p in places:
        if abs(aeg.facing(p)[X]) > 0.7:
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
        phi = aeg.about(q, axes[1], axes[2]) * 2 * np.pi
        out.append((SPRUCE, list(zip(q @ axes[0] / GRAIN + 0.37 * k, phi * around / GRAIN + 0.23 * k))))
    return out


def tiled(places, part, material, out):
    for i, laid in zip(part, aeg.lay_tile([places[i] for i in part], material)):
        out[i] = laid


def sized(places, part):
    points = np.concatenate([places[i] for i in part])
    return (points.min(0) + points.max(0)) / 2, np.ptp(points, axis=0)


def lay_fuselage(places, uvs, clean):
    """The fuselage skin's sheet metal: the faces in its metal band whose texel of the clean skin is the source's
    pale grey. The linen and the wood beside them stay."""
    size = clean.shape[0]
    mine = []
    for i, uv in enumerate(uvs):
        u, v = np.mean(uv, axis=0)
        if v < BAND:
            rgb = clean[min(size - 1, int((1 - v) * size)), min(size - 1, int(u * size))]
            if np.ptp(rgb) < 32 and rgb.min() > 110:
                mine.append(i)
    out = [None] * len(places)
    for i, laid in zip(mine, lay_sheet([places[i] for i in mine])):
        out[i] = laid
    return out


def lay_alloy(places, uvs):
    """The alloy's faces: the cowling's large pieces on its aluminium; the wires, thin and long, on gun steel; the
    sockets, horns, bolts and caps on the casting."""
    out = [None] * len(places)
    for part in aeg.pieces(places):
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
    for part in aeg.pieces(places):
        tiled(places, part, CAST if len(part) < 160 else BLUED, out)
    return out


def lay_all(material):
    def lay(places, uvs):
        out = [None] * len(places)
        tiled(places, list(range(len(places))), material, out)
        return out
    return lay


def lay_wheels(places, uvs):
    """A wheel file's fittings: the tyres, rings 70 cm across, on rubber; the covers, cones 57 cm across, on doped
    fabric, flat along the axle."""
    out = [None] * len(places)
    for part in aeg.pieces(places):
        middle, size = sized(places, part)
        if min(size[X], size[UP]) > 0.65:
            tiled(places, part, RUBBER, out)
        elif min(size[X], size[UP]) > 0.4:
            for i in part:
                out[i] = ('disc', [((q[X] - middle[X]) / 0.6 + 0.5, (q[UP] - middle[UP]) / 0.6 + 0.5)
                                   for q in places[i]])
    return out


def lay_struts(places, uvs):
    """A wing file's fittings: the interplane and cabane struts and the undercarriage's legs, long and of few
    faces, on spruce; the axle and what else is there on the casting."""
    out = [None] * len(places)
    for k, part in enumerate(aeg.pieces(places)):
        middle, size = sized(places, part)
        some = [places[i] for i in part]
        if len(part) <= 56 and size.max() > 0.4:
            for i, laid in zip(part, lay_wood(some, k)):
                out[i] = laid
        else:
            tiled(places, part, CAST, out)
    return out


def lay_tail(places, uvs):
    """The tail's fittings: the skid, the piece that lies along the fuselage, on spruce; its post and plate on the
    casting."""
    out = [None] * len(places)
    for k, part in enumerate(aeg.pieces(places)):
        middle, size = sized(places, part)
        if size[X] > 0.3:
            for i, laid in zip(part, lay_wood([places[i] for i in part], k)):
                out[i] = laid
        else:
            tiled(places, part, CAST, out)
    return out


def lay_airframe(places, uvs):
    """The airframe's fittings outside the cockpit: the axle's spreader, under the fuselage, on the casting, and
    the airscrew's boss on gun steel. The cockpit's own stay on their skin."""
    out = [None] * len(places)
    for part in aeg.pieces(places):
        middle, size = sized(places, part)
        if middle[UP] < -0.9:
            tiled(places, part, CAST, out)
        elif middle[X] > 2.8:
            tiled(places, part, BLUED, out)
    return out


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
    aeg.propeller([p for p in paths if os.path.basename(p).startswith('propeller')])
    mahogany()
    clean = np.asarray(Image.open(os.path.join(CLEAN, 'fuselage.jpg')).convert('RGB')).astype(int)
    total = {}
    for path in paths:
        name = os.path.basename(path)
        steps = [('fuselage', lambda p, uv: lay_fuselage(p, uv, clean)), ('alloy', lay_alloy), ('iron', lay_iron),
                 ('brass', lay_all(COPPER)), ('gun', lay_all(BLUED))]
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
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the finishes have their textures')


if __name__ == '__main__':
    main()
