#!/usr/bin/env python3
"""
Gives every part of the Caproni Ca.3 that wore its one sheet a material of its own, in the shipped OBJs.

The model wore one sheet of 2048 on everything, at some 70 texels to the metre: its wings a blur, its nacelle and
booms a strip of the wings' linen, its struts a blotched orange, its wires, pipes and fittings single swatches. Here:

- the wings and ailerons: wings, a skin of their own at 4096, laid out by where they are, SCALE texels to the metre,
  each surface seen from above or below, the left and right halves on one chart, mirrored, but for the lower wing's
  underside, whose outer panels are red to starboard and green to port;
- the nacelle, the booms, the tailplane, the elevator, the three rudders and the wheels' covers: hull, likewise;
- the struts, the skids and the wooden rims: the shared spruce, its grain along each one;
- the wires, the undercarriage's legs, the bomb racks and the fittings: the shared blued steel; the pipes, the
  radiators' shells and the propellers' bosses: the shared cast metal; the radiators' cores: the shared honeycomb;
- the tyres: tyre, plain black rubber; the cockpits' rims: trim, dark walnut; the propellers' bosses: boss; the tanks behind the pilots: tank, sheet metal with its straps;
- the propellers: propeller, laminated walnut, its grain along each blade.

    finishes.py [--tidy]

Which part a face is of is read from the source model, by the texture coordinates of the face's corners, and by the
swatch of the old sheet that it wore. The laying functions are the Handley Page O/400's, imported. Run it after
acsurfaces.py and acdetail.py, and acocclusion.py after it. Run with Python's -I; needs numpy, scipy and Pillow, and
the sources (ACES_SOURCES). Run it again and nothing moves.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces'), os.path.join(HERE, '..', 'handley-page-o400')]
import acsurfaces
import wartime, finishes as o400
from wartime import Obj, ridge
from acmaps import noise, write_material

sys.path.insert(0, HERE)
import paint
from layout import *

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'caproni-ca3'))
M = 'aircraft/caproni-ca3/'
SKIN = M + 'texture'
o400.SKIN = SKIN                                 # the O/400's take() and lay_tyres() read their skin's name here

SPRUCE, GUNSTEEL, CASTING, RUBBER, RADIATOR = o400.SPRUCE, o400.GUNSTEEL, o400.CASTING, o400.RUBBER, o400.RADIATOR
WINGS, HULL, TANK, PROPELLER = M + 'wings', M + 'hull', M + 'tank', M + 'propeller'
TYRE, TRIM, BOSS = M + 'tyre', M + 'trim', M + 'boss'
INTERIOR, PLY, LINING = M + 'interior', M + 'ply', M + 'lining'
STRUT = M + 'strut'
o400.TILE[STRUT] = (1.1, 1.1)
o400.TILE[PLY] = (1.0, 1.0)
o400.TILE[LINING] = (0.5, 0.5)
o400.TILE[TANK] = (1.0, 1.0)
o400.TILE[TYRE] = (0.2, 0.2)
o400.TILE[TRIM] = (1.0, 1.0)
FLYING = ('ailes', 'aileron', 'profondeur', 'direction')


def parts_at():
    """The source's parts that have a corner at each texture coordinate, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'caproni-ca3.py'))
    at = collections.defaultdict(set)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        for tri in tris:
            for u, v in tri:
                at[wartime.texel(u, v)].add(path.split('/')[-1])
    return at


def swatch_of(uv):
    """The swatch of the old sheet that a face wore, by the middle of its coordinates."""
    u, v = np.mean(uv, axis=0)
    x, y = int((u % 1) * 2048) % 2048, int((1 - v % 1) * 2048) % 2048
    if y > 1790 and x < 1536:
        return ('disc', 'orange', 'radiator', 'pale', 'grey', 'black')[x // 256]
    if x > 1900 and y > 1580:
        return 'prop'
    return 'linen'


def facing(obj, face):
    """A face's facing, from its corners' normals: the faces wind either way."""
    n = np.sum([obj.n[c[2] - 1] for c in face], axis=0)
    return n / (np.linalg.norm(n) + 1e-12)


def is_main(parts):
    """A face of one of the large surfaces alone: where several parts share texels, it is a small fitting's."""
    return len(parts) < 3 and any(p.startswith(FLYING + ('fuselage', 'supports')) for p in parts)


# --- the wings ----------------------------------------------------------------------------------------------------------

def wing_chart(p, n):
    upper = p[:, 1].mean() > 0.5
    if n[1] >= 0:
        return 'upper-top' if upper else 'lower-top'
    if upper:
        return 'upper-under'
    return 'lower-under-left' if p[:, 2].mean() > 0 else 'lower-under-right'


def wing_place(chart, p):
    return G + abs(p[2]) * SCALE, WING_TOP[chart] + CHORD - (p[0] - STATION) * SCALE


def wing_chart_at(y):
    return WING_ROWS[int(np.clip((y - G / 2) // (CHORD + G), 0, len(WING_ROWS) - 1))]


# --- the hull -----------------------------------------------------------------------------------------------------------

def hull_chart(parts, p, n, cover=False):
    if cover:
        return 'cover'
    if o400.named(parts, 'direction'):
        return 'rudder'
    if o400.named(parts, 'ailes2') or o400.named(parts, 'profondeur'):
        return 'tail-top' if n[1] >= 0 else 'tail-under'
    axis = int(np.argmax(np.abs(n)))
    if o400.named(parts, 'fuselage'):
        if axis == 0:
            return 'nacelle-front' if n[0] > 0 else 'nacelle-back'
        if axis == 2:
            return 'nacelle-side' if n[2] > 0 else 'nacelle-starboard'
        return 'nacelle-top' if n[1] > 0 else 'nacelle-under'
    if axis == 0:
        return 'boom-end'
    if axis == 1:
        return 'boom-top' if n[1] > 0 else 'boom-under'
    return 'boom-outer' if n[2] * p[:, 2].mean() > 0 else 'boom-inner'


def hull_place(chart, p, centre=None):
    x0, y0, w, h = CHARTS[chart]
    if chart == 'cover':
        return x0 + w / 2 + (p[0] - centre[0]) * HS, y0 + h / 2 - (p[1] - centre[1]) * HS
    if chart == 'rudder':
        return x0 + (p[0] - RUDDER[0]) * HS, y0 + h - (p[1] - RUDDER[1]) * HS
    if chart.startswith('tail'):
        return x0 + abs(p[2]) * HS, y0 + h - (p[0] - TAIL) * HS
    if chart in ('nacelle-side', 'nacelle-starboard'):
        return x0 + (p[0] - NACELLE[0]) * HS, y0 + h - (p[1] - NACELLE[1]) * HS
    if chart in ('nacelle-front', 'nacelle-back'):
        return x0 + w / 2 + p[2] * HS, y0 + h - (p[1] - NACELLE[1]) * HS
    if chart in ('nacelle-top', 'nacelle-under'):
        return x0 + (p[0] - NACELLE[0]) * HS, y0 + abs(p[2]) * HS
    if chart == 'boom-end':
        return x0 + (abs(p[2]) - BOOM[2]) * HS, y0 + h - (p[1] - BOOM[1]) * HS
    if chart in ('boom-outer', 'boom-inner'):
        return x0 + (p[0] - BOOM[0]) * HS, y0 + h - (p[1] - BOOM[1]) * HS
    return x0 + (p[0] - BOOM[0]) * HS, y0 + (abs(p[2]) - BOOM[2]) * HS


def hull_chart_at(x, y):
    away = lambda b: max(b[0] - x, x - b[0] - b[2], b[1] - y, y - b[1] - b[3], 0)
    best = min(CHARTS, key=lambda name: away(CHARTS[name]))
    assert away(CHARTS[best]) < G / 2, (x, y, best)
    return best


def wheel_centres(objs):
    """Each wheel's middle, along and up, by its place across: a cover's faces are laid about it."""
    centres = []
    for obj in objs:
        faces = [f for f in obj.groups.get(RUBBER, [])]
        for group in o400.components(obj, faces):
            pts = np.array([obj.p[c[0] - 1] for face in group for c in face])
            centres.append(((pts[:, :2].min(0) + pts[:, :2].max(0)) / 2, pts[:, 2].mean()))
    return centres


# --- the propellers -----------------------------------------------------------------------------------------------------


def lay_propeller(obj, faces):
    """Each of the two blades along the picture, from the boss to its tip, the blades' two faces alike. A propeller's
    part has its boss at its own middle, and turns about x."""
    out = obj.groups.setdefault(PROPELLER, [])
    pts = np.array([obj.p[c[0] - 1] for face in faces for c in face])
    far = pts[np.argmax(np.hypot(pts[:, 1], pts[:, 2]))]
    along = np.array((0.0, far[1], far[2])) / np.hypot(far[1], far[2])
    across = np.array((0.0, along[2], -along[1]))
    for face in faces:
        p = np.array([obj.p[c[0] - 1] for c in face])
        u = np.clip(np.abs(p @ along) / BLADE[0], 0.002, 0.998)
        v = np.clip(0.5 + (p @ across) / BLADE[1], 0.002, 0.998)
        out.append([(c[0], obj.texture((round(u[i], 6), round(v[i], 6))), c[2]) for i, c in enumerate(face)])


def lay_boss(obj, faces):
    """A boss turns about x at its own middle: its two faces on the left half of its picture, its side round the right."""
    out = obj.groups.setdefault(BOSS, [])
    pts = np.array([obj.p[c[0] - 1] for face in faces for c in face])
    radius = np.hypot(pts[:, 1], pts[:, 2]).max()
    lo, hi = pts[:, 0].min(), pts[:, 0].max()
    for face in faces:
        p = np.array([obj.p[c[0] - 1] for c in face])
        if abs(facing(obj, face)[0]) > 0.7:
            u = 0.25 + 0.23 * p[:, 2] / radius
            v = 0.5 + 0.46 * p[:, 1] / radius
        else:
            angle = np.arctan2(p[:, 1], p[:, 2])
            angle = angle[0] + (angle - angle[0] + np.pi) % (2 * np.pi) - np.pi
            u = 0.52 + 0.46 * (angle % (2 * np.pi) if np.ptp(angle % (2 * np.pi)) < np.pi else angle + np.pi) / (2 * np.pi)
            v = 0.02 + 0.96 * (p[:, 0] - lo) / (hi - lo)
        out.append([(c[0], obj.texture((round(float(u[i]), 6), round(float(v[i]), 6))), c[2]) for i, c in enumerate(face)])


# --- every part ---------------------------------------------------------------------------------------------------------

def lay_bound(obj, faces, material, inset=0.10):
    """o400.lay_rods, but a straight rod's picture starts at one end of it, so that its first cord binding (a dark band
    in the picture each 0.55 m, at 0 along it) lies `inset` metres in from that end, and not wherever the rod's
    distance from the model's origin puts it. A rod that is not straight is laid as lay_rods lays it."""
    tile = o400.TILE[material]
    out = obj.groups.setdefault(material, [])
    for group in o400.components(obj, faces):
        pts = np.unique(np.round(np.array([obj.p[c[0] - 1] for face in group for c in face]), 5), axis=0)
        centre = pts.mean(0)
        w, vecs = np.linalg.eigh(np.cov((pts - centre).T)) if len(pts) > 3 else (np.ones(3), np.eye(3))
        if not w[1] < 0.04 * w[2]:
            o400.lay_rods(obj, group, material)
            continue
        axis = vecs[:, 2]
        if axis[np.argmax(np.abs(axis))] < 0:
            axis = -axis
        e1 = np.cross(axis, (0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0))
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(axis, e1)
        d = pts - centre
        radius = float(np.mean(np.hypot(d @ e1, d @ e2)))
        end = (pts @ axis).min() + inset
        for face in group:
            p = np.array([obj.p[c[0] - 1] for c in face])
            d = p - centre
            angle = np.arctan2(d @ e2, d @ e1)
            angle = angle[0] + (angle - angle[0] + np.pi) % (2 * np.pi) - np.pi
            uv = np.stack(((p @ axis - end) / tile[0] + 1.0, angle * radius / tile[1]), axis=1)
            uv[:, 1] -= np.floor(uv[:, 1].min())
            out.append([(v, obj.texture(np.round(t, 5)), n) for (v, _, n), t in zip(face, uv)])


def split(obj, at):
    """Takes every face off the old sheet, to the material that its part is made of."""
    faces = obj.groups.get(SKIN, [])
    if not faces:
        return 0
    obj.groups[SKIN] = []
    rods = collections.defaultdict(list)
    wheels, wings, hull, blades, cores = [], [], [], [], []
    rims = ([], [])
    bosses = []
    for face in faces:
        uv = [obj.t[c[1] - 1] for c in face]
        parts = o400.part_of(at, uv)
        swatch = swatch_of(uv)
        p = np.array([obj.p[c[0] - 1] for c in face])
        n = facing(obj, face)
        if is_main(parts) and swatch == 'linen':
            if o400.named(parts, 'ailes2') or o400.named(parts, 'profondeur') or o400.named(parts, 'direction') \
                    or o400.named(parts, 'fuselage') or o400.named(parts, 'supports'):
                hull.append((face, hull_chart(parts, p, n)))
            else:
                wings.append((face, wing_chart(p, n)))
        elif o400.named(parts, 'roues') and swatch == 'disc':
            wheels.append(face)
        elif swatch == 'prop' and o400.named(parts, 'helice'):
            blades.append(face)
        elif swatch == 'prop' and os.path.basename(obj.path).endswith('-hub.obj'):
            bosses.append(face)
        elif swatch == 'radiator':
            cores.append(face)
        elif swatch == 'pale' and o400.named(parts, 'reservoirs'):
            rods[TANK].append(face)
        elif swatch == 'orange' and (o400.named(parts, 'avant') or o400.named(parts, 'rebord')):
            rims[1 if abs(n[1]) > 0.7 else 0].append(face)      # the cockpits' rims: one grain, along the nacelle
        elif swatch in ('orange', 'prop'):
            rods[STRUT].append(face)                    # struts, legs and skids: bound spruce                   # struts, skids
        elif swatch == 'pale' or o400.named(parts, 'tuyeaux') or o400.named(parts, 'radiators'):
            rods[CASTING].append(face)                  # pipes, pulleys, the radiators' shells
        else:
            rods[GUNSTEEL].append(face)                 # wires, legs, racks, straps, horns
    for material, taken in rods.items():
        (lay_bound if material == STRUT else o400.lay_rods)(obj, taken, material)
    o400.lay_flat(obj, cores, RADIATOR, (2, 1))
    o400.lay_flat(obj, rims[0], TRIM, (0, 1))
    o400.lay_flat(obj, rims[1], TRIM, (0, 2))
    # the wheels: a tyre is a wheel's faces beyond its cover, in rubber, round the wheel and across it
    tile = o400.TILE[TYRE]
    rubber = obj.groups.setdefault(TYRE, [])
    skin = obj.groups.setdefault(HULL, [])
    for group in o400.components(obj, wheels):
        pts = np.array([obj.p[c[0] - 1] for face in group for c in face])
        centre = (pts[:, :2].min(0) + pts[:, :2].max(0)) / 2
        outer = np.hypot(*(pts[:, :2] - centre).T).max()
        for face in group:
            p = np.array([obj.p[c[0] - 1] for c in face])
            r = np.hypot(*(p[:, :2] - centre).T)
            if r.mean() < paint.COVER * outer:
                # every wheel's cover is one picture, a disc as wide as the largest wheel's cover
                k = paint.COVER_RADIUS / (paint.COVER * outer)
                q = np.column_stack((centre[0] + (p[:, 0] - centre[0]) * k, centre[1] + (p[:, 1] - centre[1]) * k))
                skin.append([(v, obj.texture(texel(hull_place('cover', q[i], centre))), nn)
                             for i, (v, t, nn) in enumerate(face)])
                continue
            angle = np.arctan2(p[:, 1] - centre[1], p[:, 0] - centre[0])
            angle = angle[0] + (angle - angle[0] + np.pi) % (2 * np.pi) - np.pi
            uv = np.stack((angle * outer / tile[0], (p[:, 2] + (r - outer)) / tile[1]), axis=1)
            uv -= np.floor(uv.min(0))
            rubber.append([(v, obj.texture(np.round(t, 5)), nn) for (v, _, nn), t in zip(face, uv)])
    out = obj.groups.setdefault(WINGS, [])
    for face, chart in wings:
        out.append([(v, obj.texture(texel(wing_place(chart, obj.p[v - 1]))), nn) for v, t, nn in face])
    for face, chart in hull:
        skin.append([(v, obj.texture(texel(hull_place(chart, obj.p[v - 1]))), nn) for v, t, nn in face])
    if blades:
        lay_propeller(obj, blades)
    if bosses:
        lay_boss(obj, bosses)
    return len(faces)


def split_interior(obj):
    """The cockpits' sheet was six plain swatches, at 40 texels a metre over the walls and floor. Each face goes to
    what its swatch stood for: the frames to spruce, the walls and floor to plywood, its grain along the nacelle, the
    rings, rails and fittings to gunsteel, and the cloth seen from inside to a plain lining."""
    faces = obj.groups.get(INTERIOR, [])
    if not faces:
        return 0
    obj.groups[INTERIOR] = []
    rods = collections.defaultdict(list)
    flat = collections.defaultdict(list)
    for face in faces:
        uv = np.mean([obj.t[c[1] - 1] for c in face], axis=0)
        u, v = uv[0] % 1.0, (1 - uv[1]) % 1.0
        if v < 0.5 and u < 0.25:
            rods[SPRUCE].append(face)
        elif (v < 0.5 and u >= 0.5) or (v >= 0.5 and u >= 0.5):
            n = np.abs(facing(obj, face))
            axes = ((2, 1), (0, 2), (0, 1))[int(np.argmax(n))]
            flat[(PLY if v < 0.5 else LINING, axes)].append(face)
        else:
            rods[GUNSTEEL].append(face)
    for material, taken in rods.items():
        o400.lay_rods(obj, taken, material)
    for (material, axes), taken in flat.items():
        o400.lay_flat(obj, taken, material, axes)
    return len(faces)


def smooth(obj):
    """The booms' noses under the outer engines are a few flat faces each, and were lit as such. Each corner there
    takes the mean of the normals of the faces that meet at it, less any that turn more than 70 degrees from its own."""
    faces = [f for f in obj.groups.get(HULL, [])
             if all(1.7 < abs(obj.p[c[0] - 1][2]) < 2.5 for c in f) and max(obj.p[c[0] - 1][0] for c in f) > 2.15]
    at = collections.defaultdict(list)
    normals = []
    for face in faces:
        p = np.array([obj.p[c[0] - 1] for c in face])
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if np.dot(n, facing(obj, face)) < 0:
            n = -n
        normals.append(n)                               # its length is twice the face's area, which weighs it
        for c in face:
            at[tuple(np.round(obj.p[c[0] - 1], 4))].append(n)
    for face, own in zip(faces, normals):
        unit = own / max(np.linalg.norm(own), 1e-12)
        for i, c in enumerate(face):
            near = [n for n in at[tuple(np.round(obj.p[c[0] - 1], 4))]
                    if np.dot(n, unit) > 0.342 * np.linalg.norm(n)]
            mean = np.sum(near, axis=0) if near else own
            mean = mean / max(np.linalg.norm(mean), 1e-12)
            face[i] = (c[0], c[1], obj.normal(np.round(mean, 4)))


def texel(xy):
    assert -2 <= xy[0] <= SIZE + 2 and -2 <= xy[1] <= SIZE + 2, xy
    return (round(float(xy[0]) / SIZE, 6), round(1 - float(xy[1]) / SIZE, 6))


def main():
    at = parts_at()
    said = []
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        if path.endswith(('-gun.obj', '-post.obj')):
            continue
        obj = Obj(path)
        moved = split(obj, at) + split_interior(obj)
        if moved:                       # once, as its faces leave the old sheet: the booms are the wings' parts
            smooth(obj)
        obj.groups = collections.OrderedDict((k, v) for k, v in obj.groups.items() if v)
        obj.write()
        if moved:
            said.append('%d of %s' % (moved, os.path.basename(path)))
    if '--tidy' in sys.argv:            # only writes each OBJ again, after a script that appends to one (acgunmetal.py)
        return
    paint.wings(FOLDER, M)
    paint.hull(FOLDER, M)
    paint.tank(FOLDER, M)
    paint.propeller(FOLDER, M)
    paint.tyre(FOLDER, M)
    paint.trim(FOLDER, M)
    paint.boss(FOLDER, M)
    paint.ply(FOLDER, M)
    paint.lining(FOLDER, M)
    paint.strut(FOLDER, M)
    paint.liveries(FOLDER, M)
    print(('faces to their own materials: ' + ', '.join(said)) if said else 'every part wears its own')


if __name__ == '__main__':
    main()
