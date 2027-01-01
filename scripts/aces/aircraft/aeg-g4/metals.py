#!/usr/bin/env python3
"""
Gives the AEG G.IV's engines, propellers and guns materials of their own, in the shipped OBJs. Its conversion gave
iron, alloy and exhaust one flat colour each, and the propellers and the Parabellums a blotched cut-out. Every texel
here is computed: nothing is drawn from another image.

The cylinders take cylinder, black steel unrolled about each: its flange and nuts, its barrel, its welded water
jacket and its head. The crankcases take crankcase, cast aluminium unrolled about each: its joint and bolts, the
webs under its bearings. The other castings and fittings take the shared casting, the same metal as a tile, and the exhaust pipes manifold, burnt
steel, each a tile laid at its scale along the part. The propellers keep their texture coordinates and take a new
picture, from where each texel is on the blade: plies of two woods, cut through by the blade's shape, the grain
along it, and a steel plate with its bolts on the boss. The radiators, which wore the fittings' skin, take radiator: a painted shell about two
cores of honeycomb; their caps take the shared brass, and the tyres the shared rubber. The tail skid takes skid, ash painted black, and its fork the gun steel; the wheels' covers take disc,
doped fabric; and the aileron horns' plates, which floated, are joined by posts through the wing. The Parabellums take gunjacket, the slotted jacket of the
barrel, the shared gun steel, and gunstock, the walnut of its butt and grip.

    metals.py

The engine metals, the gun jacket and stock, the propeller, skid and cover painters and the face-laying are
acpainters.py's, which other aircraft use too; this holds what is the AEG's own.

Run with Python's -I; needs numpy, scipy and Pillow. Run it after acweapon.py. Run it again and only the textures are
written, the same.
"""
import glob, os, sys, re
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import acpainters as painters
from acmaps import noise, write_material
from acpainters import (ACROSS, BLUED, BRASS, CAST, GUN, TILE, UP, X, about, box, bump, facing, grid, lay_gun, lay_tile,
                        lay_tyres, move, pieces, tile_of)
from acpainters import faces_of, raster          # crosses.py and night.py read them here

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'aeg-g4'))
M = 'aircraft/aeg-g4/'
SHEEN = 0.8                # the fabric skins' least specularity: the old sheen's peak, normalized by (p + 2) / 8
PLYWOOD, GRAIN = (92.0, 68.0, 46.0), 0.8     # the bulkhead's stain, and how much of the pine's grain shows
BULKHEAD = "# aeg-g4/metals.py: the bulkhead behind the pilot's board"
POSTS = "# aeg-g4/metals.py: the aileron horns' posts"
# the propeller's plies, one warm orange brown as the survivor's are (Ottawa, AEG_GIV_CASM_2012_4.jpg); the guns'
# walnut; the tail skid, ash painted black (Ottawa, AEG_GIV_CASM_2012_10.jpg); the wheels' covers, doped black
PROPELLER = ((72.0, 39.0, 15.0), (78.0, 43.0, 17.0))
STOCK = ((29.0, 17.0, 10.0), (18.0, 10.0, 6.0))
SKID = ((17.0, 16.0, 15.0), (13.0, 13.0, 13.0))
COVER = (19.0, 20.0, 21.0)
# A radiator, in metres: its depth along x, its height, and its width off the centre line; its cores and the slot
# between them, each ((across, up) from its lower inner corner, half its width, half its height).
RADIATOR = ((3.18, 3.385), (0.245, 1.075), (2.19, 2.59))
CORES = [((0.10, 0.455), 0.055, 0.32), ((0.31, 0.455), 0.055, 0.32)]
SLOT = ((0.2, 0.47), 0.012, 0.15)

# Each of its own materials' roughness and specularity, beside the shared painters'. surfaces/aeg-g4.py
# holds the same.
FINISH = dict(painters.FINISH, manifold=(1.25, 1.5), radiator=(1.25, 2.0))
painters.FOLDER, painters.M, painters.FINISH = FOLDER, M, FINISH
# the conversion's materials that nothing wears after this, and those of this script's that the shared ones replaced
FLAT = ('iron', 'alloy', 'exhaust', 'parabellum', 'aluminium', 'gunsteel', 'brass', 'casting', 'glass')
SOURCES = ('iron', 'alloy', 'exhaust', 'parabellum')


def manifold():
    """An exhaust pipe's steel, a tile: burnt brown, blued and rusted in patches, scaled, its length along u."""
    w = h = 512
    broad, patch, scale = noise((h, w), 34, 1929), noise((h, w), 12, 1930), noise((h, w), 3.5, 1931)
    streak = noise((h, w), (3, 40), 1932)
    rust = np.clip(0.4 + 0.3 * patch + 0.1 * scale, 0, 1)[..., None]
    blue = np.clip(0.5 * broad - 0.1, 0, 1)[..., None]
    colour = np.array((40.0, 33.0, 29.0)) * (1 - rust) + np.array((62.0, 40.0, 27.0)) * rust
    colour = colour * (1 - 0.6 * blue) + np.array((36.0, 38.0, 46.0)) * 0.6 * blue
    colour *= (1 + 0.05 * streak + 0.03 * scale)[..., None]
    shine = 46 * (1 - 0.45 * rust[..., 0]) * (1 + 0.1 * streak)
    write_material(FOLDER, M, 'manifold', colour, 0.4 * scale + 0.2 * patch, np.dstack((shine,) * 3),
                   105 - 30 * rust[..., 0], FINISH['manifold'])


def radiator():
    """A radiator from ahead: 40 cm across and 83 cm up. A painted shell, riveted about two cores of honeycomb, a
    slot between them; its edges plain, for its sides and top."""
    w, h = 512, 1024
    (_, _), (u0, u1), (a0, a1) = RADIATOR
    u, v = grid(w, h)
    across, up = u * (a1 - a0), v * (u1 - u0)           # metres
    broad, streak = noise((h, w), 40, 1951), noise((h, w), (40, 3), 1952)
    soft = noise((h, w), 5, 1953)
    # the shell in cream paint, as the survivor's is (Ottawa, AEG_GIV_CASM_2012_4.jpg); it was a pale grey green
    colour = np.array((128.0, 122.0, 104.0)) * (1 + 0.09 * broad + 0.05 * streak + 0.015 * soft)[..., None]
    shine = 58 * (1 + 0.1 * broad + 0.06 * streak)
    height = np.full((h, w), 4.0)
    rain = np.clip(0.5 * streak + 0.4 * broad, 0, 1) * np.clip((v - 0.1) * 1.5, 0, 1)
    colour *= (1 - 0.18 * rain)[..., None]              # what has run down it
    cell = 0.0075
    row = np.round(up / (cell * 0.866))
    col = np.round(across / cell - (row % 2) * 0.5)
    r = np.hypot(across - (col + (row % 2) * 0.5) * cell, up - row * cell * 0.866) / (cell * 0.5)
    wall = np.clip((r - 0.5) / 0.4, 0, 1)
    for middle, half_across, half_up in CORES:
        da, du = np.abs(across - middle[0]), np.abs(up - middle[1])
        d = np.maximum(da - half_across, du - half_up)          # metres outside the core
        core = d < 0
        colour[core] = (np.array((6.0, 6.0, 5.0)) + wall[..., None] * np.array((46.0, 35.0, 22.0)))[core]
        colour[core] *= (1 + 0.15 * broad[core] - 0.25 * rain[core])[..., None]
        height[core] = 1.5 * wall[core]
        shine[core] = 10 + 34 * wall[core]
        lip = (d >= 0) & (d < 0.012)
        height[lip] += 2.5 * np.sin(np.pi * d[lip] / 0.012)
        colour[(d >= 0) & (d < 0.002)] *= 0.5
        rivets = [(middle[0] + sa * (half_across + 0.022), middle[1] + t)
                  for sa in (-1, 1) for t in np.arange(-half_up, half_up + 0.01, half_up / 5)]
        rivets += [(middle[0] + t, middle[1] + su * (half_up + 0.022))
                   for su in (-1, 1) for t in (-half_across, 0, half_across)]
        for ca, cu in rivets:
            d = np.hypot(across - ca, up - cu) / 0.004
            head = d < 1
            colour[(d >= 1) & (d < 1.5)] *= 0.6
            colour[head] = (70.0, 72.0, 68.0)
            height[head] += 2.5 * bump(d[head])
            shine[head] = 85
    middle, half_across, half_up = SLOT
    d = np.maximum(np.abs(across - middle[0]) - half_across, np.abs(up - middle[1]) - half_up)
    colour[d < 0] = (7.0, 7.0, 7.0)
    shine[d < 0] = 12
    height[d < 0] = 0
    lip = (d >= 0) & (d < 0.006)
    colour[lip] = (64.0, 67.0, 64.0)
    plain = (u < 0.02) | (v > 0.988)                    # its sides and top
    colour[plain] = (np.array((46.0, 50.0, 49.0)) * (1 + 0.09 * broad)[..., None])[plain]
    height[plain] = 4
    shine[plain] = 58
    write_material(FOLDER, M, 'radiator', colour, height, np.dstack((shine,) * 3), 150 + 8 * broad,
                   FINISH['radiator'])


def lay_iron(places):
    """The cylinders' faces, each unrolled about its own cylinder; a cap on the plain of the head."""
    points = np.concatenate(places)
    low, high = points[:, UP].min(), points[:, UP].max()
    out = [None] * len(places)
    one, two = np.eye(3)[X], np.eye(3)[ACROSS]
    for part in pieces(places):
        some = np.concatenate([places[i] for i in part])
        middle = (some.min(0) + some.max(0)) / 2
        for i in part:
            q = places[i] - middle
            if abs(facing(places[i])[UP]) > 0.7:
                out[i] = ('cylinder', [(0.5 + 1.2 * a[X], 0.94 + 0.3 * a[ACROSS]) for a in q])
            else:
                out[i] = ('cylinder', list(zip(about(q, one, two) + 0.5, (places[i][:, UP] - low) / (high - low))))
    return out


def lay_alloy(places):
    """The alloy's faces: the crankcase, the largest part, unrolled about its length; the airscrews' flanges on
    blued steel; the rest on the tile."""
    out = [None] * len(places)
    rest = []
    up, across = np.eye(3)[UP], np.eye(3)[ACROSS]
    for part in pieces(places):
        some = np.concatenate([places[i] for i in part])
        low, high = some.min(0), some.max(0)
        size = high - low
        if size[X] < 0.05 and min(size[UP], size[ACROSS]) > 0.2:        # an airscrew's flange: steel
            for i, laid in zip(part, lay_tile([places[i] for i in part], BLUED)):
                out[i] = laid
            continue
        if len(part) < 1000 or size[X] < 1.0:
            rest += part
            continue
        middle = (low + high) / 2
        for i in part:
            p = places[i]
            if abs(facing(p)[X]) > 0.8:
                rest.append(i)                          # its ends, on the plain casting
            else:
                out[i] = ('crankcase', list(zip((p[:, X] - low[X]) / (high[X] - low[X]),
                                                about(p - middle, up, across) + 0.5)))
    for i, laid in zip(rest, lay_tile([places[i] for i in rest], CAST)):
        out[i] = laid
    return out


def lay_radiator(places):
    """The radiators' faces, among the fittings: the slab that stands over each engine's nose, and the two cores on
    its front. Each is seen from ahead; its sides and top take the plain of the picture's edges."""
    (x0, x1), (u0, u1), (a0, a1) = RADIATOR
    out = [None] * len(places)
    for part in pieces(places):
        some = np.concatenate([places[i] for i in part])
        middle = (some.min(0) + some.max(0)) / 2
        if not (3.1 < middle[X] < 3.5 and u0 < middle[UP] < u1 and a0 < abs(middle[ACROSS]) < a1):
            continue
        for i in part:
            p = places[i]
            n = np.abs(facing(p))
            u = (np.abs(p[:, ACROSS]) - a0) / (a1 - a0)
            v = (p[:, UP] - u0) / (u1 - u0)
            if n[ACROSS] > 0.7:
                u = 0.004 + 0.012 * (p[:, X] - x0) / (x1 - x0)
            elif n[UP] > 0.7:
                v = 0.996 - 0.006 * (p[:, X] - x0) / (x1 - x0)
            out[i] = ('radiator', list(zip(u, v)))
    return out


def lay_skid(places):
    """The tail skid, among the tail's fittings: what hangs lowest. It wore one flat orange. The skid itself, a plank
    on edge, takes black-painted ash, the grain along it; the wider fork that it hangs in, blued steel."""
    out = [None] * len(places)
    for part in pieces(places):
        some = np.concatenate([places[i] for i in part])
        if (some.min(0)[UP] + some.max(0)[UP]) / 2 < -0.6:
            fork = np.ptp(some[:, ACROSS]) >= 0.1
            for i in part:
                out[i] = (BLUED, box(places[i], tile_of(BLUED))) if fork else ('skid', box(places[i], (0.4, 0.4)))
    return out


def lay_discs(places):
    """The wheels' covers, among a wheel file's fittings: discs of half a metre and more, a few centimetres through.
    They wore the struts' paint; doped fabric, flat across each."""
    out = [None] * len(places)
    for part in pieces(places):
        size = np.ptp(np.concatenate([places[i] for i in part]), axis=0)
        if min(size[X], size[UP]) > 0.4 and size[ACROSS] < 0.08:
            for i in part:
                out[i] = ('disc', [(q[X] / 0.5, q[UP] / 0.5) for q in places[i]])
    return out


def bulkhead_wood():
    """The bulkhead's own picture: the shared pine's grain, desaturated and darkened to a stained plywood near
    (92, 68, 46), where the pine itself is a loud orange (163, 93, 35). Its relief and shine are the pine's; its
    finish is the instrument board's (the fittings'). Written as bulkhead.jpg, _norm.jpg, _spec.png and .mat."""
    from PIL import Image
    pine = os.path.join(os.path.dirname(FOLDER), '..', 'woods')
    luma = np.asarray(Image.open(os.path.join(pine, 'pine.jpg')).convert('RGB'), float) @ (0.30, 0.59, 0.11)
    grain = 1 + GRAIN * (luma / luma.mean() - 1)
    colour = np.clip(np.array(PLYWOOD) * grain[..., None], 0, 255).round().astype(np.uint8)
    Image.fromarray(colour).save(os.path.join(FOLDER, 'bulkhead.jpg'), quality=92)
    for name in ('pine_norm.jpg', 'pine_spec.png'):
        Image.open(os.path.join(pine, name)).save(os.path.join(FOLDER, name.replace('pine', 'bulkhead')), quality=92)
    open(os.path.join(FOLDER, 'bulkhead.mat'), 'w').write(
        '{\n\tdiffusemap aircraft/aeg-g4/bulkhead\n\troughness 2\n\tspecularity 2.5\n'
        '\tnormalmap aircraft/aeg-g4/bulkhead_norm\n\tspecularmap aircraft/aeg-g4/bulkhead_spec\n}\n')


def unglazed(path):
    """Takes the pilot's windscreen away: the source stands a loose pane on his coaming, and the survivor has none
    (Ottawa, AEG_GIV_CASM_2012_8.jpg). The faces moved."""
    lines, kept, glass, n = open(path).read().split('\n'), [], False, 0
    for line in lines:
        if line.startswith('usemtl '):
            glass = line.split()[1] == M + 'glass'
            if glass:
                continue
        if glass and line.startswith('f '):
            n += 1
            continue
        kept.append(line)
    if n:
        open(path, 'w').write('\n'.join(kept))
    return n


def bulkhead(path):
    """Stands a bulkhead across the cockpits' tub behind the pilot's instrument board, which hung free in it: the
    source's tub is one trough from the nose gunner to the pilot, who saw the gunner's legs under his board. The
    bulkhead is the fuselage's section there, in stained plywood of its own (bulkhead_wood), drawn from both sides. A file that has it is
    left."""
    text = open(path).read()
    if BULKHEAD in text:
        return 0
    lines = text.split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    normals = sum(l.startswith('vn ') for l in lines)
    faces, material = [], None
    for l in lines:
        if l.startswith('usemtl '):
            material = l.split()[1]
        elif l.startswith('f ') and material in (M + 'fittings', M + 'dials', M + 'fuselage'):
            corners = [[int(a) for a in c.split('/')] for c in l.split()[1:]]
            faces.append((material, corners))
    places = [v[[c[0] - 1 for c in corners]] for _, corners in faces]
    skin = [i for i, (material, _) in enumerate(faces) if material == M + 'fuselage']
    inner = [i for i in range(len(faces)) if faces[i][0] != M + 'fuselage']
    tub = board = None
    for part in pieces([places[i] for i in inner]):
        part = [inner[i] for i in part]
        some = np.concatenate([places[i] for i in part])
        size = np.ptp(some, axis=0)
        if faces[part[0]][0] == M + 'dials':
            board = some if board is None else np.concatenate([board, some])
        elif size[X] > 3 and (tub is None or len(part) > len(tub)):
            tub = part
    if tub is None or board is None:
        sys.exit('metals.py: found no tub or no dials for the bulkhead in ' + path)
    x = board[:, X].max() + 0.035                       # a board's thickness ahead of the dials
    # the fuselage's section there (the tub is only a floor between the cockpits): where its skin's edges cross
    # the plane, their hull, a little inside it
    cut = []
    for i in skin:
        p = places[i]
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (p[a][X] - x) * (p[b][X] - x) < 0:
                t = (x - p[a][X]) / (p[b][X] - p[a][X])
                cut.append((p[a] + t * (p[b] - p[a]))[[ACROSS, UP]])
    cut = np.array(cut)
    middle = cut.mean(0)
    from scipy.spatial import ConvexHull
    hull = cut[ConvexHull(cut).vertices]
    hull = middle + 0.985 * (hull - middle)
    grain = sum(l.startswith('vt ') for l in lines)       # the pine's own, drawn across the plane at 0.8 m a repeat
    out = [BULKHEAD]
    base = len(v)
    out += ['v %.5f %.5f %.5f 0.70 0.70 0.70' % (x, q[1], q[0]) for q in hull]        # x, up, across
    out += ['vt %.4f %.4f' % (q[0] / 0.8, q[1] / 0.8) for q in hull]
    out += ['vn -1 0 0', 'vn 1 0 0', 'usemtl ' + M + 'bulkhead']
    aft, fore = normals + 1, normals + 2
    for k in range(1, len(hull) - 1):
        a, b, c = base + 1, base + k + 1, base + k + 2
        ta, tb, tc = grain + 1, grain + k + 1, grain + k + 2
        out.append('f %d/%d/%d %d/%d/%d %d/%d/%d' % (a, ta, aft, b, tb, aft, c, tc, aft))
        out.append('f %d/%d/%d %d/%d/%d %d/%d/%d' % (a, ta, fore, c, tc, fore, b, tb, fore))
    while lines and not lines[-1]:
        lines.pop()
    open(path, 'w').write('\n'.join(lines + out) + '\n')
    return len(hull) - 2


def posts(path):
    """Joins each aileron horn's two plates, which float a hand above and below the upper wing, with a post through
    it: a square rod of cast metal. A file that has its posts is left."""
    text = open(path).read()
    if POSTS in text:
        return 0
    lines = text.split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vn = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('vn ')])
    vts = sum(l.startswith('vt ') for l in lines)
    faces, material, sign = [], None, 0.0
    for l in lines:
        if l.startswith('usemtl '):
            material = l.split()[1]
        elif l.startswith('f '):
            corners = [[int(a) for a in c.split('/')] for c in l.split()[1:]]
            if not sign and len(corners[0]) == 3:       # which way a face winds, against its normal
                p = v[[c[0] - 1 for c in corners]]
                sign = np.sign(np.cross(p[1] - p[0], p[2] - p[0]) @ vn[corners[0][2] - 1])
            if material == CAST:
                faces.append(v[[c[0] - 1 for c in corners]])
    plates = []
    for part in pieces(faces):
        some = np.concatenate([faces[i] for i in part])
        low, high = some.min(0), some.max(0)
        if abs(high[ACROSS] + low[ACROSS]) / 2 > 6 and (high - low)[ACROSS] < 0.02 and (high - low).max() < 0.1:
            plates.append((low, high))
    plates.sort(key=lambda p: (round(p[0][ACROSS], 1), p[0][UP]))
    out, sides, n = [POSTS], [], 0
    for lower, upper in zip(plates[::2], plates[1::2]):
        x, a = (lower[0][X] + lower[1][X]) / 2, (lower[0][ACROSS] + lower[1][ACROSS]) / 2
        y0, y1, r = lower[1][UP], upper[0][UP], 0.006
        base = len(v) + 8 * n
        corners = [(x + sx * r, y, a + sa * r) for y in (y0, y1) for sx, sa in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        out += ['v %.5f %.5f %.5f 0.70 0.70 0.70' % c for c in corners]
        for k, normal in enumerate(((0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0))):
            out.append('vn %d %d %d' % normal)
            quad = [k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k]
            p = np.array([corners[i] for i in quad])
            if np.sign(np.cross(p[1] - p[0], p[2] - p[0]) @ np.array(normal)) != sign:
                quad = quad[::-1]
            vt = []
            for i in quad:
                out.append('vt %.5f %.5f' % (corners[i][UP] / 0.25, (corners[i][X] + corners[i][ACROSS]) / 0.25))
                vts += 1
                vt.append(vts)
            index = len(vn) + 4 * n + k + 1
            corner = ['%d/%d/%d' % (base + i + 1, t, index) for i, t in zip(quad, vt)]
            sides += ['f ' + ' '.join(corner[:3]), 'f ' + ' '.join((corner[0], corner[2], corner[3]))]
        n += 1
    while lines and not lines[-1]:
        lines.pop()
    open(path, 'w').write('\n'.join(lines + out + ['usemtl ' + CAST] + sides) + '\n')
    return n


def lay_exhaust(places):
    """The exhaust's faces: the pipes on burnt steel; the hubs' small nuts, of its colour, on blued steel; the
    radiators' caps on brass."""
    out = [None] * len(places)
    for part in pieces(places):
        some = [places[i] for i in part]
        points = np.concatenate(some)
        size = np.ptp(points, axis=0).max()
        cap = size < 0.1 and points[:, UP].mean() > 0.9         # the radiator's filler cap
        laid = lay_tile(some, BRASS if cap else BLUED if size < 0.03 else 'manifold', TILE / 2)
        for i, one in zip(part, laid):
            out[i] = one
    return out


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    for paint in (painters.cylinder, painters.crankcase, manifold, radiator, painters.gunjacket, bulkhead_wood):
        paint()
    painters.gunstock(STOCK)
    painters.skid(SKID)
    painters.disc(COVER)
    painters.propeller([p for p in paths if os.path.basename(p).startswith('propeller')], PROPELLER)
    total = dict.fromkeys(SOURCES + ('fittings', 'posts', 'glass', 'bulkhead'), 0)
    for path in paths:
        scale = GUN if os.path.basename(path).endswith('-gun.obj') else 1.0
        total['iron'] += move(path, 'iron', lay_iron)
        total['alloy'] += move(path, 'alloy', lay_alloy)
        total['exhaust'] += move(path, 'exhaust', lay_exhaust)
        total['parabellum'] += move(path, 'parabellum', lay_gun, scale)
        total['fittings'] += move(path, 'fittings', lay_radiator)
        if os.path.basename(path) == 'tail.obj':
            total['fittings'] += move(path, 'fittings', lay_skid)
        if os.path.basename(path).startswith('wheels'):
            total['fittings'] += move(path, 'fittings', lay_tyres)
            total['fittings'] += move(path, 'fittings', lay_discs)
        if os.path.basename(path).startswith('wing-'):
            total['posts'] += posts(path)
        if os.path.basename(path) == 'aeg-g4.obj':
            total['glass'] += unglazed(path)
            total['bulkhead'] += bulkhead(path)
    # the night finish's sheen: the tops of the fuselage and tailplane turn pale where they catch the light (Ottawa,
    # AEG_GIV_CASM_2012_3.jpg). acdetail.py writes these skins' materials with a specularity of 1, which already gives a broad shine
    for name in ('fuselage', 'wings', 'tail'):
        file = os.path.join(FOLDER, name + '.mat')
        text = open(file).read()
        shiny = re.sub(r'(?m)^(\s*specularity\s+)(\S+)', lambda m: m.group(1) + ('%g' % max(float(m.group(2)), SHEEN)), text)
        if shiny != text:
            open(file, 'w').write(shiny)
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the metals have their textures')


if __name__ == '__main__':
    main()
