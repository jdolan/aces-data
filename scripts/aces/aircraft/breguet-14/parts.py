#!/usr/bin/env python3
"""
Gives the parts of the Breguet 14 that are not fabric materials of their own, in the shipped OBJs.

The model wore one sheet on everything: its struts flat black, its wires brown, its exhaust orange, its radiator a
blur behind white bars, its nose the fuselage's smeared camouflage. Here each part takes what it is made of:

- the nose forward of the pilot (BAY), whose louvres are modelled: cowl, a sheet of its own, laid round the nose and
  along it, in the camouflage's paint over aluminium panels, with no relief.
- the radiator in the nose's front: the shared honeycomb; its bars, the filler cap, the propeller's boss, the
  windscreen's and windows' frames, the wires and the control horns: the shared cast metal, which reads as grey steel.
- the struts, the undercarriage and the fairing between the wheels: strut, a painted material of its own.
- the exhaust: exhaust, burnt steel. The tyres: the shared rubber. The wheel covers: cover, painted fabric.
- the tail skid: the struts' dark paint (bourget-3.jpg: a dull, dark skid). The propeller: propeller, laminated walnut, its grain along each blade.

    parts.py

Which part a face is of is read from the source model, by the texture coordinates of the face's corners. The laying
functions are the Handley Page O/400's (aircraft/handley-page-o400/finishes.py), imported. Run it on the OBJs as
convert.sh leaves them, and acocclusion.py after it. Run with Python's -I; needs numpy, scipy and Pillow, and the
sources (ACES_SOURCES). Run it again and nothing moves.
"""
import collections, glob, importlib.util, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
O400 = os.path.join(SCRIPTS, 'aircraft', 'handley-page-o400')
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces'), O400]
import acsurfaces
import wartime
from wartime import Obj, ridge
from acmaps import noise, write_material

spec = importlib.util.spec_from_file_location('o400_finishes', os.path.join(O400, 'finishes.py'))
hp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hp)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'breguet-14'))
M = 'aircraft/breguet-14/'
SKIN = M + 'texture'
SPRUCE, CASTING, RUBBER, RADIATOR = 'aircraft/common/spruce', 'aircraft/common/casting', 'aircraft/common/rubber', 'aircraft/common/radiator'
COWL, STRUT, EXHAUST, COVER, PROPELLER = M + 'cowl', M + 'strut', M + 'exhaust', M + 'cover', M + 'propeller'
BELLY, DECK = M + 'belly', M + 'deck'

hp.SKIN, hp.M, hp.FOLDER = SKIN, M, FOLDER
hp.BLADE = (1.4, 0.26)                          # a blade's length and its width, in metres
hp.TILE.update({STRUT: (0.25, 0.25), EXHAUST: (0.25, 0.25), BELLY: (0.5, 0.5), DECK: (0.5, 0.5)})

BAY = 2.35                  # the fuselage forward of this, in metres, is the engine's metal panels
COWL_SIZE = (2048, 1024)    # the cowl's sheet: along the nose, and round it
COWL_LENGTH = 2.0           # the metres that the sheet covers along, from BAY
WHEEL = (2.865, -1.245, 0.42)                   # a wheel's centre, along and up, and the radius of the cover's picture

# The paints, as the photographs show them (see ~/Coding/aces-sources/photos/breguet-14/sources.md), far darker than
# they look: the viewer's sun is strong.
PAINT = dict(
    cowl=(52.0, 64.0, 50.0),          # the dark green over the louvred panels (Le Bourget's no. 2016, bourget-3.jpg)
    strut=(50.0, 64.0, 54.0),         # its struts and undercarriage legs, the same green
    cover=(96.0, 92.0, 78.0),
    belly=(180.0, 180.0, 172.0),      # the undersides' pale grey-cream (bourget-2.jpg, bourget-3.jpg)
    deck=(62.0, 80.0, 56.0),          # the deck behind the cowl: the camouflage's dark green (bourget-3.jpg)
    exhaust=(26.0, 25.0, 25.0),       # its stack: black, dull
    walnut=(0.36, 0.38, 0.46),        # its propeller, dark walnut: the O/400's mahogany, times this
)


def parts_at():
    """The source's parts that have a corner at each texture coordinate, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'breguet-14.py'))
    recipe.DROPS = [d for d in recipe.DROPS if 'structure' not in d]       # every part, those that have left too
    at = collections.defaultdict(set)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        for tri in tris:
            for u, v in tri:
                at[wartime.texel(u, v)].add(path.split('/')[-1])
    return at


def only(parts, *names):
    return bool(parts) and all(any(p.startswith(n) for n in names) for p in parts)


def fuselage(parts, p):
    """Whether a face is the fuselage's: by its part, or, for the faces that cut() made at the cowl's edge, whose new
    corners are on no part's texel, by lying within the fuselage's width."""
    return parts == {'fuselage'} or (not parts and np.abs(p[:, 2]).max() < 0.7 and p[:, 0].min() > 1.2)


def cut(obj, at, x0):
    """Cuts the fuselage's faces that cross the plane at x0 in two, so that the cowl ends on one straight line."""
    kept, n_cut = [], 0
    for face in obj.groups.get(SKIN, []):
        p = np.array([obj.p[c[0] - 1] for c in face])
        if not (p[:, 0].min() < x0 - 1e-4 and p[:, 0].max() > x0 + 1e-4) or \
                hp.part_of(at, [obj.t[c[1] - 1] for c in face]) != {'fuselage'}:
            kept.append(face)
            continue
        n_cut += 1
        corners = [(obj.p[c[0] - 1], obj.t[c[1] - 1], obj.n[c[2] - 1], c) for c in face]
        for side in (1, -1):
            poly = []
            for i, a in enumerate(corners):
                b = corners[(i + 1) % len(corners)]
                da, db = side * (a[0][0] - x0), side * (b[0][0] - x0)
                if da >= 0:
                    poly.append(a[3])
                if (da > 0 and db < 0) or (da < 0 and db > 0):
                    k = da / (da - db)
                    normal = a[2] + k * (b[2] - a[2])
                    q = a[0] + k * (b[0] - a[0])
                    q[0] = x0
                    poly.append(obj.corner(q, a[1] + k * (b[1] - a[1]), normal / (np.linalg.norm(normal) + 1e-12)))
            kept += [[poly[0], poly[i], poly[i + 1]] for i in range(1, len(poly) - 1)]
    obj.groups[SKIN] = kept
    return n_cut


def lay_cowl(obj, faces):
    """The nose's faces round the nose's axis and along it: one chart, with no face stretched along."""
    out = obj.groups.setdefault(COWL, [])
    for face in faces:
        p = np.array([obj.p[c[0] - 1] for c in face])
        angle = np.arctan2(p[:, 2], -(p[:, 1] - 0.16))                   # from under, about the nose's middle
        angle = angle[0] + (angle - angle[0] + np.pi) % (2 * np.pi) - np.pi
        u = (p[:, 0] - BAY) / COWL_LENGTH
        v = angle / (2 * np.pi) + 0.5
        out.append([(c[0], obj.texture((round(u[i], 6), round(v[i], 6))), c[2]) for i, c in enumerate(face)])


def lay_covers(obj, faces):
    """The wheels' covers and hubs, seen from abeam."""
    out = obj.groups.setdefault(COVER, [])
    for face in faces:
        p = np.array([obj.p[c[0] - 1] for c in face])
        u = np.clip(0.5 + (p[:, 0] - WHEEL[0]) / (2 * WHEEL[2]), 0.01, 0.99)
        v = np.clip(0.5 + (p[:, 1] - WHEEL[1]) / (2 * WHEEL[2]), 0.01, 0.99)
        out.append([(c[0], obj.texture((round(u[i], 6), round(v[i], 6))), c[2]) for i, c in enumerate(face)])


def mat(name, roughness, specularity):
    with open(os.path.join(FOLDER, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s%s\n\troughness %g\n\tspecularity %g\n\tnormalmap %s%s_norm\n'
                '\tspecularmap %s%s_spec\n}\n' % (M, name, roughness, specularity, M, name, M, name))


def wrapped(shape, scale, seed, band=96):
    """Noise that meets itself from its last row to its first."""
    a = noise((shape[0] + band, shape[1]), scale, seed).astype(np.float32)
    out = a[:shape[0]].copy()
    t = (np.arange(band, dtype=np.float32) / band)[:, None]
    out[:band] = a[:band] * t + a[shape[0]:] * (1 - t)
    return out


def paint_cowl():
    """Aluminium panels in the camouflage's paint: plain, a little clouded, its panels' joints and their rivets drawn
    in colour and shine alone. Relief on a cowl whose faces turn flecks its highlight."""
    w, h = COWL_SIZE
    cloud = wrapped((h, w), 90, 5101)
    mottle = wrapped((h, w), 22, 5102)
    streak = wrapped((h, w), (5, 120), 5103)
    ys, xs = np.mgrid[0:h, 0:w]
    along = BAY + (xs + 0.5) / w * COWL_LENGTH
    round_ = (ys + 0.5) / h                                               # 0 and 1 underneath, 0.5 on top
    lines = np.zeros((h, w), np.float32)
    rivets = np.zeros((h, w), np.float32)
    for station in (2.42, 2.70, 2.98, 3.40, 3.84):                                    # joints round the nose
        lines = np.maximum(lines, ridge(along - station, 0.003))
        rivets = np.maximum(rivets, ridge(np.abs(along - station) - 0.02, 0.004) * ridge((round_ * 3.2) % 0.06 - 0.03, 0.004))
    for at in (0.5,):                                                     # and along it: the top's hinge
        d = (round_ - at) * 3.2
        lines = np.maximum(lines, ridge(d, 0.003))
        rivets = np.maximum(rivets, ridge(np.abs(d) - 0.02, 0.004) * ridge(along % 0.06 - 0.03, 0.004))
    tone = (1 + 0.06 * cloud + 0.03 * mottle + 0.025 * streak) * (1 - 0.45 * lines) * (1 + 0.22 * rivets)
    under = np.clip(1 - np.abs(round_ - 0.5) * 2, 0, 1)
    under = np.clip((0.22 - under) / 0.22, 0, 1)                          # oil, underneath
    tone *= 1 - 0.22 * under * (0.6 + 0.4 * np.clip(streak, -1, 1))
    colour = np.array(PAINT['cowl'], np.float32)[None, None] * tone[..., None]
    shine = 52.2 + 5.4 * cloud + 8.7 * under + 32.7 * rivets   # painted metal: a sheen that fabric has not; a reflectance
    write_material(FOLDER, M, 'cowl', colour, np.zeros((h, w), np.float32), np.dstack((shine,) * 3),
                   120 + 30 * under, (1.0, 2.0))
    mat('cowl', 1, 2)


def paint_plain(name, rgb, shine, gloss, finish, seed):
    """One even paint, faintly clouded, with no grain along or across."""
    n = 256
    cloud = noise((n, n), 40, seed)
    colour = np.array(rgb)[None, None] * (1 + 0.04 * cloud)[..., None]
    write_material(FOLDER, M, name, colour, np.zeros((n, n)), np.dstack((np.full((n, n), float(shine)),) * 3), gloss, finish)
    mat(name, *finish)


def paint_cover():
    """A wheel's cover of painted fabric over its spokes, which show as faint rays; its hub and rim darker."""
    n = 512
    ys, xs = np.mgrid[0:n, 0:n]
    x, y = (xs + 0.5) / n - 0.5, (ys + 0.5) / n - 0.5
    r = np.hypot(x, y) * 2 * WHEEL[2]
    angle = np.arctan2(y, x)
    cloud = noise((n, n), 50, 5201)
    rays = np.cos(angle * 16) * np.clip((r - 0.06) / 0.1, 0, 1) * np.clip((0.3 - r) / 0.05, 0, 1)
    tone = 1 + 0.05 * cloud + 0.02 * rays
    tone *= 1 - 0.35 * np.clip((0.045 - r) / 0.01, 0, 1)                  # the hub's cap
    colour = np.array(PAINT['cover'])[None, None] * tone[..., None]
    height = 0.5 * rays
    write_material(FOLDER, M, 'cover', colour, height, np.dstack((np.full((n, n), 26.8),) * 3), 90, (1.0, 1.5))   # a reflectance
    mat('cover', 1, 1.5)


def main():
    at = parts_at()
    objs = [Obj(path) for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
            if not path.endswith(('-gun.obj', '-post.obj'))]
    said = []
    for obj in objs:
        before = len(obj.groups.get(SKIN, []))
        if not before:
            continue
        take = lambda test: hp.take(obj, at, test)
        cut(obj, at, BAY)
        lay_cowl(obj, take(lambda parts, p, n: parts == {'fuselage'} and p[:, 0].mean() > BAY))
        # the fuselage is drawn from abeam, so its underside wore the sides' lowest row of texels, in blocks
        hp.lay_flat(obj, take(lambda parts, p, n: fuselage(parts, p) and n[1] < -0.35), BELLY, (0, 2))
        # and its deck between the cowl and the windscreen wore their top row, smeared along
        hp.lay_flat(obj, take(lambda parts, p, n: fuselage(parts, p) and n[1] > 0.3 and p[:, 0].min() > 1.6), DECK, (0, 2))
        hp.lay_flat(obj, take(lambda parts, p, n: parts == {'trous'} and p[:, 0].min() > 4.1 and n[0] > 0.9), RADIATOR, (2, 1))
        # wires and control horns share a swatch; the struts' feet share one with the fuselage
        hp.lay_rods(obj, take(lambda parts, p, n: 'cables' in parts or only(parts, 'aileron', 'direction', 'profondeur')
                              and len(parts) > 1 and 'ailesH' not in parts and 'ailes2' not in parts), CASTING)
        hp.lay_rods(obj, take(lambda parts, p, n: 'structure' in parts or parts == {'axes'}), STRUT)
        hp.lay_flat(obj, take(lambda parts, p, n: parts == {'entreroues'}), STRUT, (0, 2))
        hp.lay_rods(obj, take(lambda parts, p, n: only(parts, 'grille', 'bouchon', 'bol', 'tourparbrise', 'tourvitres')), CASTING)
        # the radiator frame's thin sides and bottom, between the grille and the cowl, wore the sheet's orange and tan
        hp.lay_rods(obj, take(lambda parts, p, n: 4.15 < p[:, 0].min() and p[:, 0].max() < 4.215 and p[:, 1].min() > -0.19
                              and p[:, 1].max() < 0.57 and np.abs(p[:, 2]).max() < 0.33
                              and np.ptp(p[:, 0]) > 0.02), STRUT)
        hp.lay_rods(obj, take(lambda parts, p, n: parts == {'echappe'}), EXHAUST)
        hp.lay_rods(obj, take(lambda parts, p, n: parts == {'pate'}), STRUT)
        if hp.lay_tyres(obj, at):
            lay_covers(obj, take(lambda parts, p, n: only(parts, 'roue')))
        blades = take(lambda parts, p, n: parts == {'helice'})
        if blades:
            hp.lay_propeller(obj, blades)
        moved = before - len(obj.groups.get(SKIN, []))
        if moved:
            said.append('%d of %s' % (moved, os.path.basename(obj.path)))
    for obj in objs:
        obj.groups = collections.OrderedDict((k, v) for k, v in obj.groups.items() if v)
        obj.write()
    paint_cowl()
    paint_plain('strut', PAINT['strut'], 34.8, 110, (1.0, 2.0), 5301)   # the shines are reflectances
    paint_plain('belly', PAINT['belly'], 17.7, 60, (1.0, 1.25), 5303)
    paint_plain('deck', PAINT['deck'], 17.7, 60, (1.0, 1.25), 5304)
    paint_plain('exhaust', PAINT['exhaust'], 20.5, 70, (1.0, 1.0), 5302)
    paint_cover()
    hp.paint_propeller()
    path = os.path.join(FOLDER, 'propeller.jpg')
    dark = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) * np.array(PAINT['walnut'], np.float32)
    Image.fromarray(dark.round().astype(np.uint8)).save(path, quality=92)
    print(('faces to their own materials: ' + ', '.join(said)) if said else 'every part wears its own')


if __name__ == '__main__':
    main()
