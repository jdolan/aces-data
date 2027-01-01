#!/usr/bin/env python3
"""
Gives the Caudrons' metal cowls a material of their own, `aircraft/<name>/cowl`, in the shipped OBJs: the G.3's
engine cowl and the G.4's two engine nacelles, which wore a few texels of the airframe's skin, stretched over
their tops.

    finishes.py [caudron-g3 | caudron-g4]

Which part a face is of is read from the source model, by the texture coordinates of the face's corners, as the
S.E.5a's finishes.py reads them. Each face is then mapped flat, across the way it looks, at the tile's size, as
`materials.py --assign` maps one, so that nothing is stretched.

The material is a sheet of aluminium drawn here, with the finish of the shared aluminium (materials.py), which
is the Camel's as Jay approved it: its colour, shine and .mat values are that one's. Its relief is not: the
shared tile's brushing is two texels wide and steep, and over a part as large as the G.4's nacelles it reads as
hatching from every distance. This one has broad clouding, a faint streak in its colour alone, and no fine grain.

The bracing wires go onto the shared blued steel (materials.py's gunsteel): they wore the skin's swatch of
orange wood, as the struts did, and glinted brown along their length. A wire is a piece of the skin whose
faces are all under 8 mm across. The control horns and the axles' ends go with them: the horns are the small
pieces that no one part of the source owns (they share the frames' texels), which read as slabs of stone.

The propellers' blades (the source's helice) go onto `aircraft/<name>/propeller`, laminated wood drawn here: they
wore a few texels of the skin, a pink blur. A blade is mapped by where it is: along its length, and through the
airscrew's depth, so that the 2 cm plies it is carved from show as contours across its faces, and its grain runs
from tip to tip. Its colour is the honey of the propellers of the Musée de l'Air's G.4, C1720, in the photograph
that Jay sent. That machine's blades run straight through a small steel plate: the source's eye-shaped block
about the hub (bol) is not there, so its wooden faces are dropped, and the faces that its picture paints as
the plate go onto the shared blued steel, as C1720's dark plate is (the bright steel tile speckles on so small a part).
That leaves nothing between the two plates: boss.py puts a round boss there, once the model is baked.

The wheels (the source's roue) wore one picture of a tyre about a cover, whose edge was saw-toothed. Their
faces are split by where they are about the axle: the tyre's rings go onto the shared rubber, the hub onto the
blued steel. The cover between them is taken away, and steel spokes are laced from the hub's flanges to the rim
in its place, with a barrel between the flanges: the wheels of all four machines in the photographs
(~/Coding/aces-sources/photos/caudron-g3 and caudron-g4) are bare and spoked.

The G.4's Lewis gun and its ring wore pictures borrowed from two other aircraft, which read as flat black and
as a band of pale green: both go whole onto the blued steel (BORROWED).

The cowls' faces take normals of their own, smoothed across every edge that turns less than 50 degrees: they
were shaded in flat facets. The nacelle's linen where the skin is stretched more than three to one (the G.3's
nose under its cowl, which wore bars of brown) goes onto the covers' plain linen, with texels of its own. The G.3's
goes whole, every face that lies ahead of a station (NOSE): a face is ahead of it whose rearmost corner is, so that
the plain linen ends along one ring of the nacelle's edges. By the middle of a face it ended in a saw's teeth, a
triangle of each quad of the ring to either side. cover.py then cuts the plain linen from the skin beside it, when
that is built.

Run with Python's -I; needs numpy, scipy and Pillow, and the sources (ACES_SOURCES). Run it again and nothing moves.
"""
import collections, glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces, materials, rewood
from PIL import Image
from acmaps import noise, write_material
from acleather import MARK

# the source parts that are the cowls
PAINTED = {'caudron-g4': (176.0, 160.0, 124.0)}
# materials of other aircraft that a Caudron's parts wore, and go whole onto the blued steel
BORROWED = {'caudron-g4': ('aircraft/bristol-scout/lewis3', 'aircraft/albatros-c3/albatros_ciii_f')}
# ahead of this station the nacelle's linen goes whole onto the plain linen: stretched faces alone left a patchwork.
# The G.3's lies behind the ring of edges at 2.121, and the few corners at 2.06 that the windscreen's foot adds to
# it; the G.4's behind the ring at 3.11, where its crew nacelle's nose cap begins, whose skin was pale and crumpled
# at the foot of the front hoop. Its engine nacelles are other parts of the source, and are not taken
NOSE = {'caudron-g3': 2.05, 'caudron-g4': 3.05}
PARTS = {'caudron-g3': ('capot', 'trous'), 'caudron-g4': ('caches', 'caches2', 'trous')}


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


def parts_at(name):
    """The source's parts that have a corner at each texture coordinate, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', name + '.py'))
    at = collections.defaultdict(set)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        for tri in tris:
            for u, v in tri:
                at[texel(u, v)].add(path.split('/')[-1])
    return at


def part_of(at, uv):
    """The one part that every corner of a face belongs to, or None."""
    found = []
    for u, v in uv:
        x, y = texel(u, v)
        here = at.get((x, y)) or at.get((x + 1, y)) or at.get((x - 1, y)) or at.get((x, y + 1)) or at.get((x, y - 1))
        found.append(here or set())
    both = set.intersection(*found) if found else set()
    return next(iter(both)) if len(both) == 1 else None


TILE = 0.5          # metres that the cowl's picture covers, each way
BLADE = (1.0, 0.16) # metres that the propeller's picture covers: along the blade, and through eight plies
PLY = 0.02


def laminate(folder, name):
    """The propeller's material: varnished plies of walnut, darker and lighter by turns, a glue line between."""
    shape = (256, 1024)
    grain, fine, broad = noise(shape, (1.5, 90), 1921), noise(shape, (0.8, 30), 1922), noise(shape, (20, 200), 1923)
    depth = (np.arange(shape[0]) + 0.5)[:, None] / shape[0] * BLADE[1] / PLY     # in plies
    ply, within = np.floor(depth).astype(int), depth % 1
    glue = np.clip(1 - np.minimum(within, 1 - within) / 0.06, 0, 1)             # a line at each joint
    tone = (1 + 0.05 * np.where(ply % 2, 1, -1)) * (1 + 0.10 * grain + 0.05 * fine + 0.04 * broad) * (1 - 0.25 * glue)
    colour = np.array((178.0, 108.0, 46.0))[None, None] * np.broadcast_to(tone, shape)[..., None]
    height = np.broadcast_to(0.25 * grain + 0.1 * fine - 0.3 * glue, shape)
    shine = np.dstack((np.broadcast_to(150 * (1 + 0.05 * grain), shape),) * 3)
    # the shine is a reflectance (carries the finish's old gain of 1.5)
    write_material(folder, 'aircraft/%s/' % name, 'propeller', colour, height, shine * 0.803, 170, (1.0, 2.0))


def sheet(folder, name):
    """The cowl's material: aluminium sheet, at the shared aluminium's colour, shine and finish. It has no relief:
    each face is mapped across the way it looks, so any slope turns from face to face and flecks the highlight."""
    shape = (256, 256)
    broad, cloud, streak = noise(shape, 24, 1915), noise(shape, 9, 1916), noise(shape, (3, 40), 1917)
    tone = 1 + 0.03 * broad + 0.015 * cloud + 0.012 * streak
    if name in PAINTED:
        # the G.4's nacelles are painted cream, as C1720's are in the Musée de l'Air (the photograph that Jay sent)
        colour = np.array(PAINTED[name])[None, None] * tone[..., None]
        shine = np.dstack((70 * (1 + 0.04 * broad),) * 3)
        # the shine is a reflectance (carries the finish's old gain of 1.25)
        write_material(folder, 'aircraft/%s/' % name, 'cowl', colour, 0.0 * cloud, shine * 0.952, 150 + 4 * broad,
                       (0.5, 1.5))
        return
    colour = np.array((124.0, 129.0, 133.0))[None, None] * tone[..., None]
    shine = np.dstack((140 * (1 + 0.04 * broad + 0.02 * streak),) * 3)
    # the shine is a reflectance (carries the shared aluminium's old gain of 2.05)
    write_material(folder, 'aircraft/%s/' % name, 'cowl', colour, 0.0 * cloud, shine * 0.624,
                   206 + 4 * broad, materials.FINISH['aluminium'][0])


def linen(folder, name, cream=(206.0, 188.0, 140.0)):
    """The plain linen's material, `cover`, which the nacelle's stretched faces go onto: doped linen in the cream
    that cream.py gives the airframe's, until cover.py cuts it from the weathered skin beside it."""
    shape = (256, 256)
    broad, cloud = noise(shape, 30, 1931), noise(shape, 8, 1932)
    colour = np.array(cream, float)[None, None] * (1 + 0.03 * broad + 0.015 * cloud)[..., None]
    shine = np.dstack((45 * (1 + 0.04 * broad),) * 3)
    # the shine is a reflectance
    write_material(folder, 'aircraft/%s/' % name, 'cover', colour, 0.0 * cloud, shine * 0.980, 120 + 4 * broad, (0.5, 1.25))


def spoke(folder, name):
    """The spokes' and the rim's material: dull dark steel, with little shine, so that from far off they read as a
    fine grey web and no spoke catches the sun white."""
    shape = (256, 256)
    broad, cloud = noise(shape, 30, 1941), noise(shape, 8, 1942)
    colour = np.array((70.0, 72.0, 76.0))[None, None] * (1 + 0.04 * broad + 0.02 * cloud)[..., None]
    shine = np.dstack((22 * (1 + 0.05 * broad),) * 3)
    # the shine is a reflectance
    write_material(folder, 'aircraft/%s/' % name, 'spoke', colour, 0.0 * cloud, shine * 1.322, 60 + 4 * broad, (0.8, 1.0))


def stretch(p, uv):
    """How many times longer a face's texels are one way than the other, on the model."""
    e = np.array([p[1] - p[0], p[2] - p[0]])
    t = np.array([np.subtract(uv[1], uv[0]), np.subtract(uv[2], uv[0])])
    if abs(np.linalg.det(t)) < 1e-12:
        return np.inf
    lengths = np.linalg.svd(np.linalg.solve(t, e), compute_uv=False)
    return lengths[0] / max(lengths[1], 1e-12)


def smooth(faces, v, vn, limit=50.0):
    """Normals for the faces' corners, as lines to add and each corner's index among them: a corner's is the mean of
    the faces about it that turn less than `limit` degrees from its own. A face's own points the way its first had."""
    own, about = [], collections.defaultdict(list)
    for corners in faces:
        p = v[[int(c[0]) - 1 for c in corners]]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n = n / max(np.linalg.norm(n), 1e-12)
        if len(corners[0]) > 2 and corners[0][2] and n @ vn[int(corners[0][2]) - 1] < 0:
            n = -n
        own.append(n)
        for c in corners:
            about[tuple(np.round(v[int(c[0]) - 1], 4))].append(n)
    lines, index = [], []
    for corners, n in zip(faces, own):
        for c in corners:
            near = [m for m in about[tuple(np.round(v[int(c[0]) - 1], 4))] if m @ n > np.cos(np.radians(limit))]
            mean = np.sum(near, axis=0)
            lines.append('vn %.5f %.5f %.5f' % tuple(mean / max(np.linalg.norm(mean), 1e-12)))
            index.append(len(lines))
    return lines, index


def wheel_face(at, uv):
    """Whether every corner of a face is at a texel of the source's wheels."""
    def here(u, w):
        x, y = texel(u, w)
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) in at:
                return at[(x + dx, y + dy)]
        return set()
    return all(any(part.startswith('roue') for part in here(u, w)) for u, w in uv)


def wheels(faces, v):
    """The wheels' faces, by index, as (tyre, cover, hub): by how far each is from its wheel's axle, which lies
    across the aircraft."""
    tyre, cover, hub, cones = [], [], [], []
    for piece in rewood.pieces([['/'.join(c) for c in f] for f in faces], v):
        points = v[sorted({int(c[0]) - 1 for i in piece for c in faces[i]})]
        centre = (points.min(0) + points.max(0)) / 2
        far = np.hypot(points[:, 0] - centre[0], points[:, 1] - centre[1]).max()
        if far < 0.15:                                  # a brake or an axle's end, not a wheel
            hub.extend(piece)
            continue
        for i in piece:
            p = v[[int(c[0]) - 1 for c in faces[i]]]
            r = np.hypot(p[:, 0] - centre[0], p[:, 1] - centre[1])
            (tyre if r.min() > 0.7 * far else hub if r.max() < 0.25 * far else cover).append(i)
        # the cover's two cones, each as (centre, the hub's radius and place along the axle, the rim's)
        r = np.hypot(points[:, 0] - centre[0], points[:, 1] - centre[1])
        inner, outer = points[r < 0.25 * far], points[(r > 0.5 * far) & (r < 0.8 * far)]
        if len(inner) and len(outer):
            middle = inner[:, 2].mean()
            for side in (inner[:, 2] < middle, inner[:, 2] >= middle):
                if side.any():
                    z = inner[side, 2].mean()
                    rim = outer[np.abs(outer[:, 2] - z) <= np.abs(outer[:, 2] - z).min() + 0.03]
                    cones.append((centre[:2], r[r < 0.25 * far][side].max(), z,
                                  np.hypot(rim[:, 0] - centre[0], rim[:, 1] - centre[1]).mean(), rim[:, 2].mean()))
    return tyre, cover, hub, cones


RIM_SIDES = 48
SPOKES, SPOKE, LACE = 16, 0.003, 0.45       # to a flange; a spoke's radius in metres; how far round it leans, radians


def rod(a, b, radius, sides=3):
    """A rod from a to b as triangles, each three points wound so that it faces out."""
    along = (b - a) / np.linalg.norm(b - a)
    u = np.cross(along, (0.0, 0.0, 1.0) if abs(along[2]) < 0.9 else (1.0, 0.0, 0.0))
    u /= np.linalg.norm(u)
    w = np.cross(along, u)
    ring = [radius * (np.cos(t) * u + np.sin(t) * w) for t in np.linspace(0, 2 * np.pi, sides, endpoint=False)]
    out = []
    for k in range(sides):
        p, q = ring[k], ring[(k + 1) % sides]
        out += [(a + p, a + q, b + q), (a + p, b + q, b + p)]
    return out


def spokes(cones):
    """The triangles of a wheel's spokes, laced from each flange to the rim leaning one way and the other by
    turns, and of the barrel between its flanges."""
    out = []
    for centre, hub, z, rim, at in cones:
        for k in range(SPOKES):
            t = 2 * np.pi * k / SPOKES
            lean = t + (LACE if k % 2 else -LACE)
            out += rod(np.array((centre[0] + hub * np.cos(t), centre[1] + hub * np.sin(t), z)),
                       np.array((centre[0] + rim * np.cos(lean), centre[1] + rim * np.sin(lean), at)), SPOKE)
    for one, other in zip(cones[::2], cones[1::2]):
        out += rod(np.array((*one[0], one[2])), np.array((*other[0], other[2])), 0.4 * one[1], 10)
        # the rim: a band at the spokes' ends, between the two flanges' ends, facing out
        centre, radius, z0, z1 = one[0], one[3], one[4], other[4]
        for k in range(RIM_SIDES):
            a, b = (2 * np.pi * (k + j) / RIM_SIDES for j in (0, 1))
            q = [np.array((centre[0] + radius * np.cos(t), centre[1] + radius * np.sin(t), z)) for t, z in
                 ((a, z0), (b, z0), (b, z1), (a, z1))]
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                out_ = np.array([(tri[0] + tri[1] + tri[2]) / 3 - np.array((*centre, tri[0][2]))])[0]
                if np.cross(tri[1] - tri[0], tri[2] - tri[0]) @ np.array((out_[0], out_[1], 0.0)) < 0:
                    tri = tri[::-1]
                out.append(tri)
    return out


WIRE = 0.008        # metres: a wire's faces are narrower than this
STEEL = 'aircraft/common/gunsteel'


def flat(p, tile=(TILE, TILE)):
    """A face's texture coordinates, across the way it looks: x, the nose's way, comes first."""
    n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
    i, j = [k for k in range(3) if k != int(np.argmax(n))]
    return [(q[i] / tile[0], q[j] / tile[1]) for q in p]


def wires(faces, v):
    """The faces, by index, of the pieces that are wires: every face of one is narrow."""
    def narrow(corners):
        p = v[[int(c[0]) - 1 for c in corners]]
        sides = [np.linalg.norm(p[k] - p[k - 1]) for k in range(len(p))]
        area = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0]))
        return area / max(max(sides), 1e-9) < WIRE
    found = set()
    for piece in rewood.pieces([['/'.join(c) for c in f] for f in faces], v):
        if all(narrow(faces[i]) for i in piece):
            found.update(piece)
    return found


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'caudron-g3'
    folder = os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', name)
    skin, metal = 'aircraft/%s/texture' % name, 'aircraft/%s/cowl' % name
    sheet(folder, name)
    laminate(folder, name)
    linen(folder, name)
    spoke(folder, name)
    at = parts_at(name)
    clean = np.asarray(Image.open(os.path.join(SCRIPTS, '..', '..', 'src', 'aces', 'aircraft', name, 'texture.jpg'))
                       .convert('RGB')).astype(float)

    def grey(uv):
        """Whether the clean skin paints a face as the hub's plate: grey, where the block's wood is orange."""
        u, w = np.mean(uv, axis=0)
        r, g, b = clean[int((1 - w % 1) * clean.shape[0]) % clean.shape[0], int((u % 1) * clean.shape[1]) % clean.shape[1]]
        return max(r, g, b) - min(r, g, b) < 40
    total = wired = bladed = 0
    for path in sorted(glob.glob(os.path.join(folder, '*.obj'))):
        lines = open(path).read().split('\n')
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
        vn = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('vn ')])
        # the new coordinates go in before acleather.py's block, which has its own: they are numbered from the
        # ones before it, and the block's faces are numbered on past them
        body = next((i for i, l in enumerate(lines) if l.startswith(MARK)), len(lines))
        first = {kind: sum(1 for l in lines[:body] if l.startswith(kind + ' ')) for kind in ('vt', 'vn')}
        kept, found, rest, blade, plate, round_, lent, nose, material = [], [], [], [], [], [], [], [], None
        hub = 'hub' in os.path.basename(path)
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material in BORROWED.get(name, ()):
                lent.append([c.split('/') for c in line.split()[1:]])
                continue
            if line.startswith('f ') and material == skin:
                corners = [c.split('/') for c in line.split()[1:]]
                part = part_of(at, [vt[int(c[1]) - 1] for c in corners])
                if part in PARTS[name]:
                    found.append(corners)
                elif part == 'fuselage' and (v[[int(c[0]) - 1 for c in corners]][:, 0].min() > NOSE.get(name, 99) or (
                        len(corners) == 3 and stretch(
                            v[[int(c[0]) - 1 for c in corners]], [vt[int(c[1]) - 1] for c in corners]) > 3)):
                    nose.append(corners)
                elif part and part.startswith('helice'):
                    blade.append(corners)
                elif wheel_face(at, [vt[int(c[1]) - 1] for c in corners]):
                    round_.append(corners)
                elif (part and part.startswith('bol')) or (hub and part is None):
                    if grey([vt[int(c[1]) - 1] for c in corners]):
                        plate.append(corners)
                else:
                    rest.append((len(kept), corners, part))
                    kept.append(line)
                continue
            kept.append(line)
        wire = wires([corners for _, corners, _ in rest], v) if rest else set()
        # the control horns, small pieces of no one part, and the axles' ends
        loose = [i for i, (_, _, part) in enumerate(rest) if part is None or part.startswith('axe')]
        for piece in rewood.pieces([['/'.join(c) for c in rest[i][1]] for i in loose], v) if loose else []:
            points = v[sorted({int(c[0]) - 1 for k in piece for c in rest[loose[k]][1]})]
            if len(piece) >= 20 and np.ptp(points, axis=0).max() < 0.5:
                wire.update(loose[k] for k in piece)
        if not found and not wire and not blade and not plate and not round_ and not lent and not nose:
            continue
        mapped, moved, steel, wood = [], [], [], []
        for corners in blade:
            for c in corners:
                x, up = v[int(c[0]) - 1][:2]
                mapped.append('vt %.5f %.5f' % (up / BLADE[0], x / BLADE[1]))
                c[1] = str(first['vt'] + sum(1 for l in mapped if l.startswith('vt ')))
            wood.append('f ' + ' '.join('/'.join(c) for c in corners))
        rounded, index = smooth(found + nose, v, vn) if found or nose else ([], [])
        mapped += rounded
        index = iter(index)
        for corners in found:
            for c, uv in zip(corners, flat(v[[int(c[0]) - 1 for c in corners]])):
                mapped.append('vt %.5f %.5f' % uv)
                c[1] = str(first['vt'] + sum(1 for l in mapped if l.startswith('vt ')))
                c[2:] = [str(first['vn'] + next(index))]
            moved.append('f ' + ' '.join('/'.join(c) for c in corners))
        rolled = {}
        for corners in nose:
            for c, uv in zip(corners, flat(v[[int(c[0]) - 1 for c in corners]])):
                mapped.append('vt %.5f %.5f' % uv)
                c[1] = str(first['vt'] + sum(1 for l in mapped if l.startswith('vt ')))
                c[2:] = [str(first['vn'] + next(index))]
            rolled.setdefault('aircraft/%s/cover' % name, []).append('f ' + ' '.join('/'.join(c) for c in corners))
        if round_:
            tyre, _, hub, cones = wheels(round_, v)
            # the file's winding: does a face's own normal lie along the one it names?
            sample = next(c for c in round_ if len(c[0]) > 2 and c[0][2])
            q = v[[int(c[0]) - 1 for c in sample]]
            turn = 1 if np.cross(q[1] - q[0], q[2] - q[0]) @ vn[int(sample[0][2]) - 1] > 0 else -1
            for tri in spokes(cones):
                tri = tri[::turn]
                n = np.cross(tri[1] - tri[0], tri[2] - tri[0]) * turn
                mapped.append('vn %.5f %.5f %.5f' % tuple(n / max(np.linalg.norm(n), 1e-12)))
                corners = []
                for point, uv in zip(tri, flat(np.array(tri), materials.FINISH['gunsteel'][1])):
                    # with the shade the model's vertices carry for their ambient occlusion: a spoke's is a wheel's, half lit
                    mapped += ['v %.5f %.5f %.5f 0.55 0.55 0.55' % tuple(point), 'vt %.5f %.5f' % uv]
                    corners.append('%d/%d/%d' % (len(v) + sum(1 for l in mapped if l.startswith('v ')),
                                                 first['vt'] + sum(1 for l in mapped if l.startswith('vt ')),
                                                 first['vn'] + sum(1 for l in mapped if l.startswith('vn '))))
                rolled.setdefault('aircraft/%s/spoke' % name, []).append('f ' + ' '.join(corners))
            for to, tile, some in zip(('aircraft/common/rubber', STEEL),
                                      (materials.FINISH['rubber'][1], materials.FINISH['gunsteel'][1]),
                                      (tyre, hub)):
                for i in some:
                    corners = round_[i]
                    for c, uv in zip(corners, flat(v[[int(c[0]) - 1 for c in corners]], tile)):
                        mapped.append('vt %.5f %.5f' % uv)
                        c[1] = str(first['vt'] + sum(1 for l in mapped if l.startswith('vt ')))
                    rolled.setdefault(to, []).append('f ' + ' '.join('/'.join(c) for c in corners))
        bright = []
        for corners in lent:
            for c, uv in zip(corners, flat(v[[int(c[0]) - 1 for c in corners]], materials.FINISH['gunsteel'][1])):
                mapped.append('vt %.5f %.5f' % uv)
                c[1] = str(first['vt'] + sum(1 for l in mapped if l.startswith('vt ')))
            steel.append('f ' + ' '.join('/'.join(c) for c in corners))
        for corners in plate:
            for c, uv in zip(corners, flat(v[[int(c[0]) - 1 for c in corners]], materials.FINISH['gunsteel'][1])):
                mapped.append('vt %.5f %.5f' % uv)
                c[1] = str(first['vt'] + sum(1 for l in mapped if l.startswith('vt ')))
            bright.append('f ' + ' '.join('/'.join(c) for c in corners))
        gone = set()
        for i in sorted(wire):
            at_line, corners, _ = rest[i]
            for c, uv in zip(corners, flat(v[[int(c[0]) - 1 for c in corners]], materials.FINISH['gunsteel'][1])):
                mapped.append('vt %.5f %.5f' % uv)
                c[1] = str(first['vt'] + sum(1 for l in mapped if l.startswith('vt ')))
            steel.append('f ' + ' '.join('/'.join(c) for c in corners))
            gone.add(at_line)
        kept = [l for i, l in enumerate(kept) if i not in gone]
        # no group of the skin's is left empty; the new faces go before acleather.py's mark, which ends the model
        emptied = ['usemtl ' + m for m in (skin,) + BORROWED.get(name, ())]
        kept = [l for i, l in enumerate(kept)
                if l not in emptied or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
        end = next((i for i, l in enumerate(kept) if l.startswith(MARK)), len(kept))
        while end and not kept[end - 1]:
            end -= 1
        kept[end:end] = (mapped + (['usemtl ' + metal] + moved if moved else [])
                         + (['usemtl ' + STEEL] + steel if steel else [])
                         + (['usemtl aircraft/%s/propeller' % name] + wood if wood else [])
                         + (['usemtl ' + STEEL] + bright if bright else [])
                         + [l for to in sorted(rolled) for l in ['usemtl ' + to.strip()] + rolled[to]])
        added = {kind: sum(1 for l in mapped if l.startswith(kind + ' ')) for kind in ('vt', 'vn')}
        after = next((i for i, l in enumerate(kept) if l.startswith(MARK)), len(kept))
        for i in range(after, len(kept)):
            if kept[i].startswith('f '):
                corners = [c.split('/') for c in kept[i].split()[1:]]
                for c in corners:
                    for k, kind in ((1, 'vt'), (2, 'vn')):
                        if len(c) > k and c[k] and int(c[k]) > first[kind]:
                            c[k] = str(int(c[k]) + added[kind])
                kept[i] = 'f ' + ' '.join('/'.join(c) for c in corners)
        open(path, 'w').write('\n'.join(kept).rstrip('\n') + '\n')
        total += len(moved)
        wired += len(steel)
        bladed += len(wood)
    print('%s: %d faces to %s, %d to %s, %d to the propeller' % (name, total, metal, wired, STEEL, bladed))


if __name__ == '__main__':
    main()
