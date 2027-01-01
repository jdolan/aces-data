#!/usr/bin/env python3
"""
Gives the parts of the Handley Page O/400 that are not fabric materials of their own, in the shipped OBJs.

The model wore one sheet, the Vimy's, on everything: its struts a blotched orange, its nacelles a strip that smeared
along their tops, its undercarriage near white. Here each part takes what it is made of:

- the engine nacelles: nacelle, a skin of their own, unrolled about each nacelle's axis so that no face is stretched,
  both nacelles on one chart, mirrored; their ends from ahead and behind. Painted sheet metal, in panels, with rivets.
- the radiators in the nacelles' fronts: the shared honeycomb. The slots that the exhausts leave by: soot, in nacelle.
- the struts and the tail skid: the shared spruce, its grain along each one.
- the undercarriage's legs: the shared blued steel, dark and smooth, as painted steel is. The exhaust pipes and the
  propellers' bosses: the shared cast metal.
- the tyres: the shared rubber, all the way round.
- the propellers: propeller, laminated mahogany, its grain along each blade.

    finishes.py

Which part a face is of is read from the source model, by the texture coordinates of the face's corners. Run it after
wartime.py, and acocclusion.py after it. Run with Python's -I; needs numpy, scipy and Pillow, and the sources
(ACES_SOURCES). Run it again and nothing moves.
"""
import glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import wartime
from wartime import Obj, FOLDER, M, ridge
from acmaps import noise, write_material

SKIN = M + 'texture'
SPRUCE, GUNSTEEL, CASTING, RUBBER, RADIATOR = 'aircraft/common/spruce', 'aircraft/common/gunsteel', 'aircraft/common/casting', \
    'aircraft/common/rubber', 'aircraft/common/radiator'
# the metres that one repeat of each shared picture covers (woods.py's TILE_CM, materials.py's FINISH)
EXHAUST = M + 'exhaust'                 # the pipes' own: burnt, rusted steel (fittings.py paints it)
TILE = {SPRUCE: (1.6, 1.6), GUNSTEEL: (0.25, 0.25), CASTING: (0.25, 0.25), EXHAUST: (0.25, 0.25), RUBBER: (0.2, 0.2), RADIATOR: (0.098, 0.097)}

# the source's parts that are rods, and what each is made of
RODS = (('montants', SPRUCE), ('pate', SPRUCE), ('essieus', GUNSTEEL), ('echappe', EXHAUST), ('bol', CASTING))

# A nacelle: its axis, in metres out from the centre line and up; where its chart begins, along; the texels to a metre.
AXIS = (2.38, -0.065)
START = 3.85
SCALE = 500.0
SIZE = 2048
FRONT, BACK, SOOT = (1550, 20), (1550, 720), (1750, 1600)      # the charts of its ends, and of its slots' soot
SLOT = (5.42, 6.56)                                            # the exhausts' slot in each side, along

# The propeller's chart: a blade's length and its width, in metres, across a picture of 2048 by 512.
BLADE = (1.7, 0.425)


def part_of(at, uv):
    """The source's parts that every corner of a face belongs to."""
    found = []
    for u, v in uv:
        x, y = wartime.texel(u, v)
        here = set()
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            here |= at.get((x + dx, y + dy), set())
        found.append(here)
    return set.intersection(*found)


def named(parts, name):
    return any(p.startswith(name) for p in parts)


def take(obj, at, test):
    """Takes the skin's faces that pass the test, which is given each face's parts, its corners and its facing."""
    kept, taken = [], []
    for face in obj.groups.get(SKIN, []):
        parts = part_of(at, [obj.t[c[1] - 1] for c in face])
        p = np.array([obj.p[c[0] - 1] for c in face])
        (taken if test(parts, p, obj.facing(face)) else kept).append(face)
    obj.groups[SKIN] = kept
    return taken


# --- rods ---------------------------------------------------------------------------------------------------------------

def components(obj, faces):
    """The faces in the groups that share corners."""
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    keys = [[tuple(np.round(obj.p[c[0] - 1], 4)) for c in face] for face in faces]
    for k in keys:
        for other in k[1:]:
            parent[find(other)] = find(k[0])
    groups = {}
    for face, k in zip(faces, keys):
        groups.setdefault(find(k[0]), []).append(face)
    return list(groups.values())


def lay_rods(obj, faces, material):
    """Maps each rod along itself, at the scale of its material's picture: about its axis if it is one straight rod,
    and else each face along its longest edge."""
    tile = TILE[material]
    out = obj.groups.setdefault(material, [])
    for group in components(obj, faces):
        pts = np.unique(np.round(np.array([obj.p[c[0] - 1] for face in group for c in face]), 5), axis=0)
        centre = pts.mean(0)
        w, vecs = np.linalg.eigh(np.cov((pts - centre).T)) if len(pts) > 3 else (np.ones(3), np.eye(3))
        axis = vecs[:, 2]
        if axis[np.argmax(np.abs(axis))] < 0:
            axis = -axis
        rod = w[1] < 0.04 * w[2]
        e1 = np.cross(axis, (0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(axis, e1)
        d = pts - centre
        radius = float(np.mean(np.hypot(d @ e1, d @ e2)))
        for face in group:
            p = np.array([obj.p[c[0] - 1] for c in face])
            if rod:
                d = p - centre
                angle = np.arctan2(d @ e2, d @ e1)
                angle = angle[0] + (angle - angle[0] + np.pi) % (2 * np.pi) - np.pi
                uv = np.stack(((p @ axis) / tile[0], angle * radius / tile[1]), axis=1)
            else:
                edges = [p[(i + 1) % 3] - p[i] for i in range(3)]
                along = max(edges, key=np.linalg.norm)
                along = along / (np.linalg.norm(along) + 1e-12)
                if along[np.argmax(np.abs(along))] < 0:
                    along = -along
                across = np.cross(obj.facing(face), along)
                uv = np.stack(((p @ along) / tile[0], (p @ across) / tile[1]), axis=1)
            uv -= np.floor(uv.min(0))
            out.append([(v, obj.texture(np.round(t, 5)), n) for (v, _, n), t in zip(face, uv)])


def lay_flat(obj, faces, material, axes):
    """Maps faces flat across two of the model's axes, at the scale of the material's picture."""
    tile = TILE[material]
    out = obj.groups.setdefault(material, [])
    for face in faces:
        out.append([(v, obj.texture((round(obj.p[v - 1][axes[0]] / tile[0], 5), round(obj.p[v - 1][axes[1]] / tile[1], 5))), n)
                    for v, _, n in face])


# --- the tyres ----------------------------------------------------------------------------------------------------------

def lay_tyres(obj, at):
    """The tyres, which are each wheel's faces outside its rim, in rubber: round the wheel, and across it."""
    wheels = take(obj, at, lambda parts, p, n: named(parts, 'roue'))
    if not wheels:
        return 0
    tile = TILE[RUBBER]
    out = obj.groups.setdefault(RUBBER, [])
    back = obj.groups.setdefault(SKIN, [])
    count = 0
    for group in components(obj, wheels):
        pts = np.array([obj.p[c[0] - 1] for face in group for c in face])
        centre = (pts[:, :2].min(0) + pts[:, :2].max(0)) / 2
        outer = np.hypot(*(pts[:, :2] - centre).T).max()
        for face in group:
            p = np.array([obj.p[c[0] - 1] for c in face])
            r = np.hypot(*(p[:, :2] - centre).T)
            if outer < 0.3 or r.min() < 0.6 * outer:
                back.append(face)                                # the wheel's cover, and its hub
                continue
            angle = np.arctan2(p[:, 1] - centre[1], p[:, 0] - centre[0])
            angle = angle[0] + (angle - angle[0] + np.pi) % (2 * np.pi) - np.pi
            uv = np.stack((angle * outer / tile[0], (p[:, 2] + (r - outer)) / tile[1]), axis=1)
            uv -= np.floor(uv.min(0))
            out.append([(v, obj.texture(np.round(t, 5)), n) for (v, _, n), t in zip(face, uv)])
            count += 1
    return count


# --- the nacelles -------------------------------------------------------------------------------------------------------

def outline(objs):
    """A nacelle's girth by the angle about its axis, from under it: the distance round its widest section, in metres."""
    pts = []
    for obj in objs:
        for face in obj.groups.get(M + 'nacelle', []):
            for c in face:
                p = obj.p[c[0] - 1]
                if 5.3 < p[0] < 6.6:
                    pts.append((abs(p[2]) - AXIS[0], p[1] - AXIS[1]))
    pts = np.array(pts)
    angle = np.arctan2(pts[:, 0], -pts[:, 1])
    radius = np.hypot(pts[:, 0], pts[:, 1])
    bins = np.linspace(-np.pi, np.pi, 73)
    far = np.array([radius[(angle >= a) & (angle < b)].max() if ((angle >= a) & (angle < b)).any() else np.nan
                    for a, b in zip(bins[:-1], bins[1:])])
    mid = (bins[:-1] + bins[1:]) / 2
    far = np.interp(mid, mid[~np.isnan(far)], far[~np.isnan(far)], period=2 * np.pi)
    x, y = far * np.sin(mid), -far * np.cos(mid)
    step = np.hypot(np.diff(np.append(x, x[0])), np.diff(np.append(y, y[0])))
    girth = np.concatenate(([0.0], np.cumsum(step)))
    return np.append(mid, mid[0] + 2 * np.pi) - mid[0], girth, mid[0]


def lay_nacelles(obj, at, shape):
    """Each nacelle's faces: unrolled about its axis, its ends seen from ahead and behind."""
    faces = obj.groups.get(M + 'nacelle', [])
    angles, girth, first = shape
    for face in faces:
        p = np.round(np.array([obj.p[c[0] - 1] for c in face]), 6)
        n = obj.facing(face)
        out, up = np.abs(p[:, 2]) - AXIS[0], p[:, 1] - AXIS[1]
        at_ = obj.t[face[0][1] - 1] * SIZE
        if abs(at_[0] - SOOT[0]) < 180 and abs(SIZE - at_[1] - SOOT[1]) < 120:     # a slot's faces, put there: soot
            x, y = SOOT[0] + (p[:, 0] - 6.0) * 100, SOOT[1] + up * 100
        elif abs(n[0]) > 0.75:
            corner = FRONT if p[:, 0].mean() > 5 else BACK
            x, y = corner[0] + (out + 0.45) * SCALE, corner[1] + (0.66 - up) * SCALE
        else:
            angle = (np.arctan2(out, -up) - first) % (2 * np.pi)
            angle = angle[0] + (angle - angle[0] + np.pi) % (2 * np.pi) - np.pi
            y = np.interp(angle % (2 * np.pi), angles, girth) / girth[-1]
            y = (y[0] + (y - y[0] + 0.5) % 1.0 - 0.5) * SIZE     # a face that crosses the seam goes past the edge
            x = (p[:, 0] - START) * SCALE
        for i, (v, t, nn) in enumerate(face):
            face[i] = (v, obj.texture((round(x[i] / SIZE, 6), round(1 - y[i] / SIZE, 6))), nn)


def periodic(a, band=128):
    """A picture of noise that meets itself from its last row to its first."""
    out = a[:SIZE].copy()
    t = (np.arange(band, dtype=np.float32) / band)[:, None]
    out[:band] = a[:band] * t + a[SIZE:SIZE + band] * (1 - t)
    return out


def paint_nacelle(shape):
    angles, girth, first = shape
    tall = SIZE + 128
    cloud = periodic(noise((tall, SIZE), 70, 2101).astype(np.float32))
    mottle = periodic(noise((tall, SIZE), 16, 2102).astype(np.float32))
    streak = periodic(noise((tall, SIZE), (4, 90), 2103).astype(np.float32))        # along the nacelle
    drip = periodic(noise((tall, SIZE), (60, 5), 2104).astype(np.float32))          # round it, as oil runs
    ys, xs = np.mgrid[0:SIZE, 0:SIZE]
    along = (START + (xs + 0.5) / SCALE).astype(np.float32)
    round_ = ((ys + 0.5) / SIZE * girth[-1]).astype(np.float32)                     # metres round, from under
    angle = np.interp(round_, girth, angles).astype(np.float32) + first             # from under: pi is the top
    angle = (angle + np.pi) % (2 * np.pi) - np.pi
    body = xs < 1520

    paint = np.array((58.0, 57.0, 45.0), np.float32)                                # PC10 over sheet metal
    tone = 1 + 0.08 * cloud + 0.04 * mottle + 0.03 * streak
    c = paint[None, None] * tone[..., None]
    z = np.zeros((SIZE, SIZE), np.float32)
    s = 38 + 4 * cloud
    g = np.full((SIZE, SIZE), 128, np.float32)

    # the panels: joints round the nacelle and along it, each with its rivets
    lines = np.zeros((SIZE, SIZE), np.float32)
    rivets = np.zeros((SIZE, SIZE), np.float32)
    for station in (4.26, 4.76, 5.42, 6.02, 6.53):
        lines = np.maximum(lines, ridge(along - station, 0.003))
        row = ridge(np.abs(along - station) - 0.022, 0.0045) * ridge((round_ % 0.06) - 0.03, 0.0045)
        rivets = np.maximum(rivets, row)
    top = girth[-1] / 2
    for at_, to in ((top, 6.6), (top - 0.62, 6.6), (top + 0.62, 6.6), (0.0, 6.6), (girth[-1], 6.6)):
        d = round_ - at_
        lines = np.maximum(lines, ridge(d, 0.003) * (along < to))
        row = ridge(np.abs(d) - 0.022, 0.0045) * ridge((along % 0.06) - 0.03, 0.0045) * (along < to)
        rivets = np.maximum(rivets, row)
    lines *= body
    rivets *= body
    z -= 0.6 * lines
    z += 0.7 * rivets
    c *= (1 - 0.3 * lines)[..., None] * (1 + 0.10 * rivets)[..., None]
    # louvres in each side's panel, below the slot
    for side in (-1, 1):
        d_round = round_ - (top + side * 1.25)
        for k in range(6):
            d_along = along - (5.56 + 0.075 * k)
            inside = (np.abs(d_round) < 0.11) & body
            z += 0.8 * ridge(d_along, 0.007) * inside - 0.5 * ridge(d_along - 0.016, 0.006) * inside
            c *= (1 - 0.35 * ridge(d_along - 0.016, 0.006) * inside)[..., None]
    # soot aft of each slot, and oil underneath
    slot = np.abs(np.abs(angle) - 2.16)
    soot = ridge(slot, 0.22) * np.clip((SLOT[1] - along) / 0.5, 0, 1) * np.clip((along - 3.9) / 1.6, 0.25, 1)
    soot = np.clip(soot * (0.75 + 0.35 * streak), 0, 1) * body
    c *= (1 - 0.45 * soot)[..., None]
    s = s * (1 - 0.5 * soot)
    g = g - 50 * soot
    under = np.clip(1 - np.abs(angle) / 1.0, 0, 1) * np.clip(0.55 + 0.45 * drip + 0.3 * streak, 0, 1) * body
    c *= (1 - 0.3 * under)[..., None]
    s = s + 10 * under
    g = g + 30 * under

    # the ends, plain; and the slots' soot
    ends = ~body
    c[ends] = (paint[None, None] * (1 + 0.08 * cloud + 0.04 * mottle)[..., None])[ends]
    z[ends] = 0
    patch = (slice(SOOT[1] - 120, SOOT[1] + 120), slice(SOOT[0] - 180, SOOT[0] + 180))
    c[patch] = np.array((17.0, 16.0, 15.0), np.float32) * (1 + 0.1 * mottle[patch])[..., None]
    s[patch], g[patch] = 10, 40
    s = np.round(s / 2) * 2
    s = s * 1.5 * (8 / ((1 + 2.5 * g / 255) ** 4 + 2)) ** (1 / 2.2)      # a reflectance
    write_material(FOLDER, M, 'nacelle', c, z, np.dstack((s,) * 3), g, (1.0, 2.5))
    with open(os.path.join(FOLDER, 'nacelle.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %snacelle\n\troughness 1\n\tspecularity 2.5\n\tnormalmap %snacelle_norm\n'
                '\tspecularmap %snacelle_spec\n}\n' % (M, M, M))


# --- the propellers -----------------------------------------------------------------------------------------------------

def lay_propeller(obj, faces):
    """Each blade along the picture, from the boss to its tip, the blades' two faces alike."""
    out = obj.groups.setdefault(M + 'propeller', [])
    pts = np.array([obj.p[c[0] - 1] for face in faces for c in face])
    far = pts[np.argmax(np.hypot(pts[:, 1], pts[:, 2]))]
    first = np.arctan2(far[1], far[2])
    for face in faces:
        p = np.array([obj.p[c[0] - 1] for c in face])
        mid = p.mean(0)
        blade = first + np.round((np.arctan2(mid[1], mid[2]) - first) / (np.pi / 2)) * (np.pi / 2)
        along = np.array((0.0, np.sin(blade), np.cos(blade)))
        across = np.array((0.0, np.cos(blade), -np.sin(blade)))
        u = np.clip((p @ along) / BLADE[0], 0.002, 0.998)
        v = np.clip(0.5 + (p @ across) / BLADE[1], 0.002, 0.998)
        out.append([(c[0], obj.texture((round(u[i], 6), round(v[i], 6))), c[2]) for i, c in enumerate(face)])


def paint_propeller():
    """Laminated mahogany, varnished: its grain along u, its laminations' edges across the blade."""
    h, w = 512, 2048
    grain = noise((h, w), (1.5, 60), 2201)
    fine = noise((h, w), (0.8, 18), 2202)
    broad = noise((h, w), (30, 120), 2203)
    across = ((np.arange(h) + 0.5) / h * BLADE[1])[:, None] * np.ones((1, w))
    along = ((np.arange(w) + 0.5) / w * BLADE[0])[None, :] * np.ones((h, 1))
    layer = np.floor((across + 0.004 * broad) / 0.02)                               # 2 cm laminations
    # by the boss, where two blades' charts meet on a diagonal, the wood is plain: no grain or ply to break there
    root = np.clip((along - 0.12) / 0.2, 0, 1) ** 2 * (3 - 2 * np.clip((along - 0.12) / 0.2, 0, 1))
    shade = 1 - root * np.where(layer % 2 == 0, 0.0, 0.14)
    glue = root * ridge((across + 0.004 * broad) % 0.02, 0.0012)
    grain, broad = grain * root, broad * root
    tone = shade * (1 + 0.09 * grain + 0.05 * fine + 0.07 * broad) * (1 - 0.3 * glue)
    colour = np.array((84.0, 45.0, 24.0)) * tone[..., None]
    boss = np.clip(1 - along / 0.16, 0, 1)
    colour *= (1 - 0.3 * boss)[..., None]
    height = 0.2 * grain - 0.3 * glue
    # (a brighter varnish turned the blade that faces the sun pale beside its neighbour, a hard edge at the boss)
    shine = 32.5 * (1 + 0.06 * grain)        # a reflectance
    write_material(FOLDER, M, 'propeller', colour, height, np.dstack((shine,) * 3), 110, (1.0, 2.0))
    with open(os.path.join(FOLDER, 'propeller.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %spropeller\n\troughness 1\n\tspecularity 2\n\tnormalmap %spropeller_norm\n'
                '\tspecularmap %spropeller_spec\n}\n' % (M, M, M))


def main():
    at = wartime.parts_at()
    objs = [Obj(path) for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
            if not path.endswith(('-gun.obj', '-post.obj'))]
    said = []
    for obj in objs:
        before = len(obj.groups.get(SKIN, []))
        if not before:
            continue
        # the nacelles, the radiators in their fronts, and the slots in their sides
        near = lambda p: p[:, 0].min() > 3.8 and 1.9 < np.abs(p[:, 2]).mean() < 2.9 and -0.8 < p[:, 1].mean() < 0.7
        nacelle = obj.groups.setdefault(M + 'nacelle', [])
        # (a face keeps no coordinate of the old sheet, which might lie where the slots' soot is)
        nowhere = obj.texture((0.0, 1.0))
        nacelle += [[(v, nowhere, n) for v, t, n in face]
                    for face in take(obj, at, lambda parts, p, n: 'moteurs' in parts and near(p))]
        lay_flat(obj, take(obj, at, lambda parts, p, n: named(parts, 'trous') and near(p) and n[0] > 0.9
                           and p[:, 0].min() > 6.7), RADIATOR, (2, 1))
        slots = take(obj, at, lambda parts, p, n: named(parts, 'trous') and near(p))
        soot = obj.texture((SOOT[0] / SIZE, 1 - SOOT[1] / SIZE))
        nacelle += [[(v, soot, n) for v, t, n in face] for face in slots]
        for name, material in RODS:
            lay_rods(obj, take(obj, at, lambda parts, p, n: named(parts, name) and not named(parts, 'cables')), material)
        lay_tyres(obj, at)
        blades = take(obj, at, lambda parts, p, n: named(parts, 'helice'))
        if blades:
            lay_propeller(obj, blades)
        moved = before - len(obj.groups.get(SKIN, []))
        if moved:
            said.append('%d of %s' % (moved, os.path.basename(obj.path)))
    shape = outline(objs)
    for obj in objs:
        lay_nacelles(obj, at, shape)
        obj.groups = {k: v for k, v in obj.groups.items() if v}
        obj.write()
    paint_nacelle(shape)
    paint_propeller()
    print(('faces to their own materials: ' + ', '.join(said)) if said else 'every part wears its own')


if __name__ == '__main__':
    main()
