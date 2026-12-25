#!/usr/bin/env python3
"""
Gives the parts of the Airco D.H.2 that are not fabric materials of their own, in the shipped OBJs. Its conversion
drew them all from swatches at the edge of the airframe's skin: the struts were banded red and white as one flight's
were, the booms read as plaster, the Lewis and its drums as white noise, and the propeller as an orange plank.

- the interplane and centre section struts, the uprights between the booms and the tail skid: the shared spruce, its
  grain along each;
- the tail booms, their cross members, the undercarriage, the axle and the rudder's post: paint, the grey that the D.H.2's
  steel tube and wooden members were both painted, a small tile of this aircraft's own with no relief;
- the wires: the shared gun steel;
- the Lewis and its spare drums: the shared gun steel; the drums' racks: the grey paint;
- the control horns, the arches behind the seat and the fittings: the shared casting;
- the tyres: the shared rubber; the wheels' covers: cover, plain doped fabric, a tile of this aircraft's own;
- the propeller: propeller, laminated and varnished, each of its four blades along the picture, painted as the
  Handley Page O/400's are (aircraft/handley-page-o400/finishes.py).

    finishes.py

Which part a face of the skin is of is read from the source model, by the texture coordinates of its corners, as the
Fokker E.III's finishes.py does; the laying is acpainters.py's, imported. Run with Python's
-I, after the conversion and acleather.py; needs numpy, scipy and Pillow, and the sources (ACES_SOURCES). Run it again
and only the textures are written, the same.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces, rewood
from acmaps import noise, write_material
from PIL import Image


def borrowed(name, *path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, 'aircraft', *path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


painters = borrowed('acpainters', '..', 'acpainters.py')
sys.path.append(os.path.join(SCRIPTS, 'aircraft', 'handley-page-o400'))        # its finishes.py imports its wartime.py
o400 = borrowed('o400_finishes', 'handley-page-o400', 'finishes.py')

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'airco-dh2'))
M = 'aircraft/airco-dh2/'
SKIN = M + 'texture'
X, UP, ACROSS = 0, 1, 2                         # an OBJ's axes: toward the nose, up, toward a wing
CAST, BLUED, RUBBER, SPRUCE = 'materials/casting', 'materials/gunsteel', 'materials/rubber', 'woods/spruce'
GRAIN = 1.6                                     # metres to one repeat of the shared spruce (woods.py)
COVER = 0.262                                   # a wheel's cover reaches this far from its axle; the tyre lies beyond
BLADE = (1.3, 0.3)                              # the propeller's chart: a blade's length and its width, in metres
# roughness, hardness, specularity
PAINT = (1.0, 1.0, 1.5)
LINEN = (1.0, 1.0, 1.5)
# the paint's colour and the wheel covers': photos/airco-dh2/sources.md says which photographs settled them
GREY = (104.0, 108.0, 108.0)
CLOTH = (196.0, 184.0, 152.0)               # linen: the Omaka machine's inner covers; a flight's red is a marking
WIRES = ('cable', 'liaison')


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


def parts_at():
    """The source's parts that have a corner at each texture coordinate of the skin, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'airco-dh2.py'))
    recipe.DROPS = [r'^dh2/(propdisc|propblur|freins)$']            # every part, those that this has moved too
    at = collections.defaultdict(set)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        for tri in tris:
            for u, v in tri:
                at[texel(u, v)].add(path.split('/')[-1])
    return at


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


FABRIC = ('ailes', 'aileron', 'derive', 'direction', 'profondeur', 'fuselage', 'coutures')


def kind(parts, p, uv):
    """What a face of the skin is, from its source's parts: None for fabric and its stitches."""
    if not parts:
        # the horns and fittings that the recipe's SPLITS once gave texels of their own, among the swatches at the
        # sheet's right; a face of the fabric that no part claims (edges() lays some so) stays fabric
        return 'fittings' if uv[:, 0].min() > 0.86 else None
    if any(name.startswith(WIRES) for name in parts):
        return 'wires'
    if 'structure' in parts:
        return 'structure'
    if parts & {'roueD', 'roueG'}:
        return 'wheel'
    for name, what in (('helice', 'propeller'), ('patte', 'skid'), ('gun', 'gun'), ('portemunitions', 'rack'),
                       ('trous', 'fittings'), ('anneaux', 'fittings'), ('elevators', 'fittings')):
        if name in parts:
            return what
    return None


# ---- laying each kind

def lay_structure(places):
    """The struts between the wings and under the centre section, upright and ahead of the engine, on spruce, the
    grain along each; the booms, their struts, the undercarriage and the rudder's post on the grey paint."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        some = [places[i] for i in part]
        points = np.concatenate(some)
        size = np.ptp(points, axis=0)
        strut = points[:, X].min() > 1.0 and points[:, UP].min() > -0.3 and size[UP] > 0.8 and size[X] < 0.2
        # the uprights between the booms are varnished wood on 5964 and NX292EM (photos/airco-dh2), the booms grey
        strut |= points[:, X].max() < 1.0 and size[UP] > 0.6 and size[X] < 0.2 and size[ACROSS] < 0.1
        if strut:
            laid = painters.lay_tile(some, SPRUCE, GRAIN)
        else:
            laid = painters.lay_tile(some, M + 'paint', 0.5)
        for i, one in zip(part, laid):
            out[i] = one
    return out


def lay_rack(places):
    """The drums' racks on the nacelle's sides, trays a hand deep, in the nacelle's grey paint, as the Omaka machine's
    are; the spare drums in them, thin discs, on gun steel."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        some = [places[i] for i in part]
        tray = np.ptp(np.concatenate(some)[:, ACROSS]) > 0.05
        for i, one in zip(part, painters.lay_tile(some, M + 'paint', 0.5) if tray else painters.lay_tile(some, BLUED)):
            out[i] = one
    return out


def lay_wheel(places):
    """The wheels: each cover, within COVER of the axle, flat across the wheel; its tyre on rubber."""
    points = np.concatenate(places)
    axle = (points.min(0) + points.max(0)) / 2
    out = [None] * len(places)
    tyre = []
    for i, p in enumerate(places):
        if np.hypot(p[:, X] - axle[X], p[:, UP] - axle[UP]).max() < COVER:
            out[i] = (M + 'cover', [((q[X] - axle[X]) / 0.6 + 0.5, (q[UP] - axle[UP]) / 0.6 + 0.5) for q in p])
        else:
            tyre.append(i)
    for i, laid in zip(tyre, painters.lay_tile([places[i] for i in tyre], RUBBER)):
        out[i] = laid
    return out


def lay_propeller(places):
    """Each blade along the picture, from the boss to its tip, the blades' two faces alike (the O/400's laying)."""
    points = np.concatenate(places)
    far = points[np.argmax(np.hypot(points[:, UP], points[:, ACROSS]))]
    first = np.arctan2(far[UP], far[ACROSS])
    out = []
    for p in places:
        mid = p.mean(0)
        blade = first + np.round((np.arctan2(mid[UP], mid[ACROSS]) - first) / (np.pi / 2)) * (np.pi / 2)
        along = np.array((0.0, np.sin(blade), np.cos(blade)))
        across = np.array((0.0, np.cos(blade), -np.sin(blade)))
        u = np.clip((p @ along) / BLADE[0], 0.002, 0.998)
        v = np.clip(0.5 + (p @ across) / BLADE[1], 0.002, 0.998)
        out.append((M + 'propeller', list(zip(u, v))))
    return out


LAY = {
    'structure': lay_structure,
    'wheel': lay_wheel,
    'propeller': lay_propeller,
    'skid': lambda q: painters.lay_tile(q, M + 'skid', GRAIN),
    'wires': lambda q: painters.lay_tile(q, BLUED),
    'gun': lambda q: painters.lay_tile(q, BLUED),
    'rack': lay_rack,
    'fittings': lambda q: painters.lay_tile(q, CAST),
}


def edges(path, at):
    """The upright faces of the wings' edges at the cut-out for the propeller are laid across a whole chord of the
    sheet, squeezed into a few centimetres, and showed every rib line of it as a band of stripes, like bare wood.
    Each takes one chordwise place instead, its middle: the dope there, plain. Returns how many moved."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    fresh, material, moved = [], None, 0
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == SKIN:
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            if abs(painters.facing(p)[X]) < 0.8 or p[:, X].max() > 1.0 or np.ptp(uv[:, 1]) < 1e-6:
                continue
            parts = parts_of(at, uv)
            if not parts or not all(name.startswith('ailes') for name in parts):
                continue
            for c, (u, w) in zip(corners, uv):
                fresh.append('vt %.5f %.5f' % (u, uv[:, 1].mean()))
                c[1] = str(len(vt) + len(fresh))
            body[k] = 'f ' + ' '.join('/'.join(c) for c in corners)
            moved += 1
    if moved:
        rewood.write_obj(path, body, rest, len(vt), fresh, {})
    return moved


# ---- this aircraft's own pictures

def smooth(path, picks):
    """Rounds what was modelled as a few flat sides: each corner of the chosen faces takes the average of the normals
    of the chosen faces that meet at it, so that a tyre and a boom shade round. `picks` maps a material to a test on a
    piece's corners (the faces that share corners); a piece that passes is smoothed. Run again, it writes the same."""
    lines = open(path).read().split('\n')
    v, vn, made = [], [], []
    last = 0
    for i, s in enumerate(lines):
        if s.startswith('v '):
            v.append([float(a) for a in s.split()[1:4]])
        elif s.startswith('vn '):
            vn.append(s)
            last = i
    v = np.array(v)
    have = {s: k for k, s in enumerate(vn)}
    faces, material = [], None
    for i, s in enumerate(lines):
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f ') and material in picks:
            faces.append((i, material, [[int(a) - 1 for a in c.split('/')] for c in s.split()[1:]]))
    if not faces:
        return 0
    normals = np.array([[float(a) for a in s.split()[1:4]] for s in vn])
    chosen = []
    for name, test in picks.items():
        mine = [f for f in faces if f[1] == name]
        if not mine:
            continue
        places = [v[[c[0] for c in f[2]]] for f in mine]
        for part in painters.pieces(places):
            if test(np.concatenate([places[i] for i in part])):
                chosen += [mine[i] for i in part]
    key = lambda i: tuple(np.round(v[i], 4))
    total = collections.defaultdict(lambda: np.zeros(3))
    area = {}
    for i, _, face in chosen:
        p = v[[c[0] for c in face]]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if n @ normals[[c[2] for c in face]].mean(0) < 0:
            n = -n
        area[i] = n
        for c in face:
            total[key(c[0])] += n
    out = list(lines)
    fresh = []
    for i, _, face in chosen:
        corners = []
        for c in face:
            n = total[key(c[0])]
            text = 'vn %.5f %.5f %.5f' % tuple(n / max(np.linalg.norm(n), 1e-12))
            if text not in have:
                have[text] = len(vn) + len(fresh)
                fresh.append(text)
            corners.append('%d/%d/%d' % (c[0] + 1, c[1] + 1, have[text] + 1))
        out[i] = 'f ' + ' '.join(corners)
    out[last + 1:last + 1] = fresh
    if out != lines:
        open(path, 'w').write('\n'.join(out))
    return len(chosen)


def paint():
    """The grey paint of the booms and the undercarriage: one even colour, broad faint clouding, no relief, so
    that a thin member shows its shape by the light alone."""
    size = 256
    broad = noise((size, size), 40, 1915)
    colour = np.array(GREY) * (1 + 0.025 * broad)[..., None]
    write_material(FOLDER, M, 'paint', colour, np.zeros((size, size)), np.full((size, size, 3), 36.0), 110, PAINT)


def skid():
    """The tail skid's varnish: the shared spruce, darkened and browned, the replicas' skids (NX292EM, 5964) being
    stained a deep brown and not the pale honey of their struts. The relief and shine are the spruce's own."""
    from PIL import Image
    spruce = os.path.join(FOLDER, '..', '..', 'woods', 'spruce.jpg')
    a = np.asarray(Image.open(spruce).convert('RGB'), float) * (0.50, 0.40, 0.34)
    Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(FOLDER, 'skid.jpg'), quality=92)
    text = '{\n\tdiffusemap aircraft/airco-dh2/skid\n\troughness 1.25\n\thardness 1\n\tspecularity 3.25\n' \
           '\tnormalmap woods/spruce_norm\n\tspecularmap woods/spruce_spec\n}\n'
    path = os.path.join(FOLDER, 'skid.mat')
    if not os.path.exists(path) or open(path).read() != text:
        open(path, 'w').write(text)


def cover():
    """The wheel covers' linen, 60 cm across: plain, a faint weave, the spokes barely showing, a little dust toward the rim."""
    size = 512
    y, x = (np.mgrid[0:size, 0:size] + 0.5) / size - 0.5
    radius = np.hypot(x, y) / 0.5
    broad, weave = noise((size, size), 40, 1915), noise((size, size), 0.8, 1916)
    tone = 1 + 0.03 * broad + 0.012 * weave - 0.05 * np.clip((radius - 0.6) / 0.4, 0, 1) ** 2
    # the spokes under the cloth, as the Omaka machine's inner covers show them: sixteen faint lines from the hub
    # to the rim, the cloth a little hollow between; a plate at the hub and a seam by the rim
    angle = np.arctan2(y, x)
    spoke = np.cos(angle * 16) ** 8 * np.clip((radius - 0.12) / 0.1, 0, 1) * np.clip((0.95 - radius) / 0.1, 0, 1)
    tone *= 1 + 0.012 * spoke
    tone *= 1 - 0.12 * np.exp(-((radius - 0.9) / 0.012) ** 2) - 0.25 * (radius < 0.1) - 0.2 * np.exp(-((radius - 0.1) / 0.01) ** 2)
    write_material(FOLDER, M, 'cover', np.array(CLOTH) * tone[..., None], 0.05 * weave + 0.5 * spoke,
                   np.full((size, size, 3), 28.0), 60, LINEN)


def propeller():
    """Laminated wood, varnished: the O/400's painting, at this propeller's size."""
    o400.FOLDER, o400.M, o400.BLADE = FOLDER, M, BLADE
    o400.paint_propeller()
    # the O/400's is a dark mahogany; the replicas' airscrews are a lighter, honey-coloured varnished wood
    path = os.path.join(FOLDER, 'propeller.jpg')
    wood = np.asarray(Image.open(path).convert('RGB'), float) * (1.5, 1.7, 1.65)
    Image.fromarray(np.clip(wood, 0, 255).astype(np.uint8)).save(path, quality=92)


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
        elif line.startswith('f ') and material == SKIN:
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            what = kind(parts_of(at, uv), p, uv)
            if what:
                kinds[what].append((k, corners, p))
    if not kinds:
        return {}
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        for (k, corners, _), (target, uv) in zip(faces, LAY[what]([f[2] for f in faces])):
            for c, one in zip(corners, uv):
                fresh.append('vt %.5f %.5f' % tuple(one))
                c[1] = str(len(vt) + len(fresh))
            groups[target].append('f ' + ' '.join('/'.join(c) for c in corners))
            gone.add(k)
    kept = [l for k, l in enumerate(body) if k not in gone]
    kept = [l for i, l in enumerate(kept)                        # no group is left empty
            if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
    while kept and not kept[-1]:
        kept.pop()
    rewood.write_obj(path, kept, rest, len(vt), fresh, {to: groups[to] for to in sorted(groups)})
    return {what: len(faces) for what, faces in kinds.items()}


def main():
    at = parts_at()
    total = collections.Counter()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        total.update(move(path, at))
        total['edge'] += edges(path, at)
        smooth(path, {RUBBER: lambda points: True,
                      M + 'paint': lambda points: np.ptp(points[:, X]) > 1.2})      # the tyres, and the tail booms
    paint()
    skid()
    cover()
    propeller()
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items()) if n) or 'the parts have their materials')


if __name__ == '__main__':
    main()
