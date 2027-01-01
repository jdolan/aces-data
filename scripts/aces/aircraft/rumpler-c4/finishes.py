#!/usr/bin/env python3
"""
Gives the Rumpler C.IV's engine, cowl, propeller, observer's gun and tyres materials of their own, in the shipped OBJs.
Its conversion gave the cylinders, castings, pipes and exhaust one flat colour each (a 16 texel picture), the gun and
the propeller a blotched cut-out, and the cowl a stretch of the fuselage's paint. It is the AEG G.IV's engine, by acpainters.py, which
the Rumpler's Mercedes D.IVa shares, with this aircraft's parts found by their places (a survey of the OBJs); every
texel is computed, nothing is drawn from another image.

    cylinders       the AEG's `cylinder`, unrolled about each: flange and nuts, grooved barrel, welded jacket, head
    crankcase       the AEG's, unrolled about its length
    other castings  the shared casting; the rods and rocker covers the shared enamel; the pipes the shared copper and
                    brass; the radiator's cores and shell the shared radiator; the wires the shared steel
    exhaust         the ports and pipes on the shared enamel, the stack on the shared casting
    propeller       plies of dark walnut, painted at 2048 from each texel's place on the blade (propeller(), its own)
    observer's gun  the AEG's gunjacket, gunstock and the shared gun steel
    cowl            a material of its own, painted sheet metal: its seams, its rows of rivets, in the fuselage's old colour
    tyres, skid     the shared rubber and spruce

    finishes.py      Run it after acweapon.py (convert.sh does), with Python's -I. Run again, it changes nothing.
"""
import glob, importlib.util, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
from acmaps import noise, write_material

_s = importlib.util.spec_from_file_location('acpainters', os.path.join(HERE, '..', '..', 'acpainters.py'))
painters = importlib.util.module_from_spec(_s)
_s.loader.exec_module(painters)
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'rumpler-c4')
CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'rumpler-c4')
painters.FOLDER, painters.M = FOLDER, 'aircraft/rumpler-c4/'
M = painters.M
X, UP, ACROSS = painters.X, painters.UP, painters.ACROSS
pieces, facing, about, box, lay_tile = painters.pieces, painters.facing, painters.about, painters.box, painters.lay_tile
COPPER, ENAMEL, STEEL, GUNSTEEL, RADIATOR = ('aircraft/common/copper', 'aircraft/common/enamel', 'aircraft/common/steel',
                                             painters.BLUED, 'aircraft/common/radiator')
STOCK = ((29.0, 17.0, 10.0), (18.0, 10.0, 6.0))     # the guns' walnut
COWL_PAINT = (76.0, 78.0, 62.0)          # the nose's dull olive-grey, as lozenge.py's and the museum's (photographs)
COWL_FINISH = (1.0, 2.25)         # painted sheet metal: roughness and specularity
COWL_SIZE = (4096, 1344)                # the fuselage skin's metal band, at its own density (the band is 4096 x 1320)
BAND_TOP = 2776                         # where that band starts in the fuselage's 4096 rows


def band_of(uv):
    """Whether a face's texture coordinates, in the fuselage's skin, lie in its metal band."""
    return (1 - uv[:, 1].mean()) * 4096 >= BAND_TOP


def lay_at(places, material, tile):
    """painters.lay_tile at a scale of our own, in metres to a repeat: a long part wrapped, any other flat by each face."""
    out = [None] * len(places)
    for part in pieces(places):
        some = [places[i] for i in part]
        uvs = painters.wrap(some, (tile, tile)) if painters.long(some) else [box(p, (tile, tile)) for p in some]
        for i, uv in zip(part, uvs):
            out[i] = (material, uv)
    return out


def lay_cylinders(places):
    """The cylinders (a part tall in `up`, narrow across) unrolled each about itself; the rods and covers on enamel."""
    out = [None] * len(places)
    one, two = np.eye(3)[X], np.eye(3)[ACROSS]
    for part in pieces(places):
        some = [places[i] for i in part]
        pts = np.concatenate(some)
        size = np.ptp(pts, axis=0)
        if size[UP] > 0.4 and max(size[X], size[ACROSS]) < 0.3:
            low, high = pts[:, UP].min(), pts[:, UP].max()
            middle = (pts.min(0) + pts.max(0)) / 2
            for i in part:
                q = places[i] - middle
                if abs(facing(places[i])[UP]) > 0.7:
                    out[i] = ('cylinder', [(0.5 + 1.2 * a[X], 0.94 + 0.3 * a[ACROSS]) for a in q])
                else:
                    out[i] = ('cylinder', list(zip(about(q, one, two) + 0.5, (places[i][:, UP] - low) / (high - low))))
        else:
            for i, laid in zip(part, lay_tile(some, ENAMEL, 0.25)):
                out[i] = laid
    return out


def lay_castings(places):
    """The alloy's faces: the crankcase and its upper half, over a metre long, unrolled about their length; the
    observer's ring's plate and the wheels' hubs on blued steel; the wires, thin and long, on steel; the rest on the
    casting."""
    out = [None] * len(places)
    up, across = np.eye(3)[UP], np.eye(3)[ACROSS]
    for part in pieces(places):
        some = [places[i] for i in part]
        pts = np.concatenate(some)
        low, high = pts.min(0), pts.max(0)
        size = high - low
        if size[X] > 1.0 and len(part) < 1000:
            middle = (low + high) / 2
            for i in part:
                p = places[i]
                if abs(facing(p)[X]) > 0.8:
                    out[i] = lay_tile([p], painters.CAST)[0]
                else:
                    out[i] = ('crankcase', list(zip((p[:, X] - low[X]) / (high[X] - low[X]),
                                                    about(p - middle, up, across) + 0.5)))
        elif len(part) > 1000 or (max(size) < 0.115 and len(part) > 150):
            for i, laid in zip(part, lay_tile(some, GUNSTEEL)):
                out[i] = laid
        elif len(part) <= 24 and max(size) > 0.5:                       # a flying wire: a wire, however it lies
            for i, uv in zip(part, painters.wrap(some, WIRE_TILE)):
                out[i] = ('wire', uv)
        else:
            for i, laid in zip(part, lay_tile(some, painters.CAST)):
                out[i] = laid
    return out


def lay_pipes(places):
    """The brass pieces: the long water rail on copper, the unions and elbows on brass."""
    out = [None] * len(places)
    for part in pieces(places):
        some = [places[i] for i in part]
        tile = COPPER if np.ptp(np.concatenate(some), axis=0).max() > 0.5 else painters.BRASS
        for i, laid in zip(part, lay_at(some, tile, 0.06)):
            out[i] = laid
    return out


def lay_radiator(places):
    """The radiator in the upper wing's middle: its two cores and the box between, on the shared honeycomb."""
    out = [None] * len(places)
    for part in pieces(places):
        some = [places[i] for i in part]
        mid = np.concatenate(some).mean(0)
        if 2.3 < mid[X] < 3.0 and mid[UP] > 1.0 and abs(mid[ACROSS]) < 0.4:
            for i, laid in zip(part, lay_tile(some, RADIATOR)):
                out[i] = laid
    return out


def lay_skid(places):
    """The tail skid, among the tail's fittings: a wooden shoe, the part that hangs lowest and is wood-brown."""
    out = [None] * len(places)
    for part in pieces(places):
        pts = np.concatenate([places[i] for i in part])
        size = np.ptp(pts, axis=0)
        if pts[:, UP].mean() < -0.1 and size[X] > 0.4 and size[ACROSS] < 0.1:
            for i in part:
                out[i] = ('aircraft/common/spruce', box(places[i], (1.6, 1.6)))
    return out


def raster(size, uvs, places):
    """painters.raster, for a picture of any width: each texel's place on the model, and its face's normal."""
    w, h = size
    pos, nrm = np.zeros((h, w, 3)), np.zeros((h, w, 3))
    got = np.zeros((h, w), bool)
    for uv, p in zip(uvs, places):
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n = n / max(np.linalg.norm(n), 1e-12)
        for k in range(1, len(p) - 1):
            t = np.array([uv[0], uv[k], uv[k + 1]])
            q = np.array([p[0], p[k], p[k + 1]])
            x, y = t[:, 0] * w - 0.5, (1 - t[:, 1]) * h - 0.5
            gx, gy = np.meshgrid(np.arange(max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), w - 1) + 1),
                                 np.arange(max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), h - 1) + 1))
            det = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(det) < 1e-9 or not gx.size:
                continue
            a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / det
            b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / det
            c = 1 - a - b
            inside = (a >= -0.01) & (b >= -0.01) & (c >= -0.01)
            pos[gy[inside], gx[inside]] = (a[inside][:, None] * q[0] + b[inside][:, None] * q[1]
                                           + c[inside][:, None] * q[2])
            nrm[gy[inside], gx[inside]] = n
            got[gy[inside], gx[inside]] = True
    near = ndimage.distance_transform_edt(~got, return_distances=False, return_indices=True)
    return pos[near[0], near[1]], nrm[near[0], near[1]], got


def cowl_faces(path):
    """The metal band's faces of one OBJ, as (corners, uv with v measured down the cowl's own picture)."""
    v, vt, found, current = [], [], [], None
    for line in open(path):
        if line.startswith('v '):
            v.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('vt '):
            vt.append([float(a) for a in line.split()[1:3]])
        elif line.startswith('usemtl '):
            current = line.split()[1]
        elif line.startswith('f ') and current == M + 'fuselage':
            corners = [c.split('/') for c in line.split()[1:]]
            uv = np.array([vt[int(c[1]) - 1] for c in corners])
            if band_of(uv):
                found.append((np.array([v[int(c[0]) - 1] for c in corners]), uv))
    return found


def cowl(faces):
    """The cowl's texture: painted sheet metal in the colour that the conversion's fuselage skin had there, a seam
    about it every 0.45 m and one down each side and over the top, a double row of rivets along each, the paint
    clouded and a little worn on the seams' edges. Its faces' coordinates are moved to the picture's own."""
    w, h = COWL_SIZE
    uvs = [np.column_stack((uv[:, 0], 1 - ((1 - uv[:, 1]) * 4096 - BAND_TOP) / h)) for _, uv in faces]
    pos, nrm, got = raster(COWL_SIZE, uvs, [p for p, _ in faces])
    old = np.array(Image.open(os.path.join(CLEAN, 'fuselage.jpg')).convert('RGB')).astype(float)[BAND_TOP:]
    covered = got[:old.shape[0]]
    base = np.array(COWL_PAINT)
    x = pos[..., X]
    phi = np.arctan2(pos[..., ACROSS], pos[..., UP])                # 0 on top, +-pi underneath, +-pi/2 each side
    r = np.maximum(np.hypot(pos[..., UP], pos[..., ACROSS]), 0.05)
    broad, mottle = noise((h, w), 40, 2917), noise((h, w), 5.0, 2918)
    colour = base * (1 + 0.02 * broad + 0.008 * mottle)[..., None]      # an even coat: more mottle read as blotches
    shine = 50 * (1 + 0.03 * broad)
    gloss = 170.0 + 4 * broad
    height = 0.05 * mottle
    # rings every 0.45 m from the cowl's rear edge, and four lines along it: over the top, each side, underneath
    ring = np.abs(((x - 2.89 + 0.225) % 0.45) - 0.225)
    line = np.full((h, w), 9.0)
    for at in (0.0, np.pi / 2, -np.pi / 2, np.pi):
        line = np.minimum(line, np.abs(((phi - at + np.pi) % (2 * np.pi)) - np.pi) * r)
    seam = np.minimum(ring, line)
    d = seam / 0.0035
    groove = d < 1
    height[groove] -= 2.6 * np.sqrt(np.clip(1 - d[groove] ** 2, 0, 1))
    colour[groove] *= 0.55
    # the paint rubbed to bright metal beside a seam, in places
    edge = (np.abs(seam - 0.007) < 0.0025) & (noise((h, w), 3.0, 2919) > 0.35)
    colour[edge] = base * 1.15 + 18
    shine[edge] = 85
    # rivets: a row 0.014 m either side of each seam, every 0.03 m along it
    cell_s = np.abs(((phi * r + 0.015) % 0.03) - 0.015)
    cell_x = np.abs(((x + 0.015) % 0.03) - 0.015)
    rivet = ((np.abs(ring - 0.014) < 0.0035) & (cell_s < 0.0045)) | ((np.abs(line - 0.014) < 0.0035) & (cell_x < 0.0045))
    height[rivet] += 2.2
    colour[rivet] = base * 0.9 + 14
    shine[rivet] = 75
    colour = np.clip(colour, 0, 255)
    spinner(base)
    # the shine is a reflectance (carries the finish's old gain of 1.75)
    write_material(FOLDER, M, 'cowl', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims(1.75 * (8 / ((1 + 2.25 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, COWL_FINISH)
    return uvs


def move_cowl(path, faces_uv):
    """Moves a file's fuselage faces in the metal band to the cowl, at the coordinates that cowl() gave."""
    lines = open(path).read().split('\n')
    v, vt = [], []
    mine, current = {}, None
    for k, line in enumerate(lines):
        if line.startswith('v '):
            v.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('vt '):
            vt.append([float(a) for a in line.split()[1:3]])
        elif line.startswith('usemtl '):
            current = line.split()[1]
        elif line.startswith('f ') and current == M + 'fuselage':
            corners = [c.split('/') for c in line.split()[1:]]
            if band_of(np.array([vt[int(c[1]) - 1] for c in corners])):
                mine[k] = corners
    if not mine:
        return 0
    w, h = COWL_SIZE
    count = sum(l.startswith('vt ') for l in lines)
    mapped = []
    for k, corners in mine.items():
        for c in corners:
            u, vv = vt[int(c[1]) - 1]
            mapped.append('vt %.5f %.5f' % (u, 1 - ((1 - vv) * 4096 - BAND_TOP) / h))
            c[1] = str(count + len(mapped))
    kept = [l for k, l in enumerate(lines) if k not in mine]
    kept = [l for i, l in enumerate(kept)
            if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
    while kept and not kept[-1]:
        kept.pop()
    kept += mapped + ['usemtl ' + M + 'cowl'] + ['f ' + ' '.join('/'.join(c) for c in corners) for corners in mine.values()]
    open(path, 'w').write('\n'.join(kept) + '\n')
    return len(mine)


STRUT_FINISH = (1.0, 2.0)
STRUT_TILE = (0.5, 0.25)        # metres along a strut, and round it, to one repeat of its picture (1024 x 512)
STRUT_PAINT = (74.0, 78.0, 66.0)    # the museum's dull grey-green, far darker than it looks: the sun is strong


STRUT_LOZENGE = [(90, 70, 38), (78, 46, 38), (60, 43, 60), (32, 49, 40), (35, 46, 66)]     # lozenge.py's dark set


def strut():
    """A strut's picture: wrapped in the printed lozenge cloth, as the museum's are, its dark set, in polygons that
    repeat with the picture (0.5 m along, 0.25 m round); the weave a faint relief."""
    h, w = 512, 1024
    broad = noise((h, w), 30, 2941)
    fibres = noise((h, w), (1.2, 40), 2942)
    rings = noise((h, w), (7, 60), 2943)
    rng = np.random.default_rng(2944)
    along, round_ = STRUT_TILE
    n = 14
    px, py = rng.uniform(0, along, n), rng.uniform(0, round_, n)
    hue = np.arange(n) % len(STRUT_LOZENGE)
    rng.shuffle(hue)
    u, v = np.meshgrid((np.arange(w) + 0.5) / w * along, (np.arange(h) + 0.5) / h * round_)
    best, pick = np.full((h, w), 9.0), np.zeros((h, w), int)
    for i in range(n):
        du = np.abs(u - px[i]); du = np.minimum(du, along - du)
        dv = np.abs(v - py[i]); dv = np.minimum(dv, round_ - dv)
        d = np.maximum(np.abs(du), np.abs(du) * 0.5 + np.abs(dv) * 0.87)     # six-sided cells, not round ones
        near = d < best
        best[near], pick[near] = d[near], hue[i]
    colour = np.array(STRUT_LOZENGE, float)[pick] * (1 + 0.03 * broad)[..., None]
    height = 0.12 * fibres + 0.1 * rings
    shine = 46 * (1 + 0.1 * broad)
    # the shine is a reflectance (carries the finish's old gain of 1.5)
    write_material(FOLDER, M, 'strut', colour, height, np.dstack((shine * 0.826,) * 3), 165.0 + 10 * broad, STRUT_FINISH)


WIRE_TILE = (0.25, 0.012)      # metres along a wire, and round it, to one repeat of its picture (512 x 24)


def wire():
    """A wire's picture: dark drawn steel, a faint lay along it, drawn to the wire's own proportions."""
    h, w = 24, 512
    streak = noise((h, w), (0.6, 30), 2951)
    colour = np.array((64.0, 66.0, 70.0)) * (1 + 0.08 * streak)[..., None]
    # the shine is a reflectance (carries the finish's old gain of 1.5)
    write_material(FOLDER, M, 'wire', colour, 0.4 * streak, np.dstack((np.full((h, w), 70.0) * 0.780,) * 3), 175.0, (0.8, 2.0))


def thin(part):
    """Whether a part is a wire or a small rod: its mean radius under 1.75 cm. The wires measure 0.2 cm and the small
    rods up to 1.3; the struts start at 1.9, and the interplane struts are 2.95, which a limit of 3 took for wires."""
    c = np.concatenate(part)
    c = c - c.mean(0)
    axes = np.linalg.svd(c, full_matrices=False)[2]
    return np.hypot(c @ axes[1], c @ axes[2]).mean() < 0.0175


def lay_wires(places, uvs=None):
    """Thin long parts wrapped on the wire's picture: along the wire, once round."""
    out = [None] * len(places)
    for part in pieces(places):
        some = [places[i] for i in part]
        if thin(some) and painters.long(some):
            for i, uv in zip(part, painters.wrap(some, WIRE_TILE)):
                out[i] = ('wire', uv)
    return out


def lay_struts(places, uvs):
    """The fittings' strut-class parts: rods, wires and rails, on the strut paint, the grain along each; not the wheels'
    discs, nor the observer's ring, which stay in the skin."""
    out = [None] * len(places)
    for part in pieces(places):
        if not all(960 <= (1 - uvs[i][:, 1].mean()) * 2048 < 1792 for i in part):
            continue                                       # a part of another class
        some = [places[i] for i in part]
        size = np.ptp(np.concatenate(some), axis=0)
        s = np.sort(size)
        if s[1] > 0.3 and s[0] < 0.1 and s[2] < 1.5 * s[1]:      # a disc or a ring, broad both ways
            continue
        if thin(some) and painters.long(some):
            for i, uv in zip(part, painters.wrap(some, WIRE_TILE)):
                out[i] = ('wire', uv)
            continue
        for i, laid in zip(part, lay_at(some, 'strut', STRUT_TILE[0])):
            out[i] = laid
    return out


def lay_bay(places, uvs):
    """The engine bay's and the cockpit's small fittings, which the conversion left in the fuselage's paint: the
    control column, the rudder bar and the pipes on strut paint or the wire, the engine's lugs and plates on enamel.
    The markings (aft of x 1.4) and the shell (over 0.8 m) stay."""
    out = [None] * len(places)
    for part in pieces(places):
        some = [places[i] for i in part]
        pts = np.concatenate(some)
        size, mid = np.ptp(pts, axis=0), pts.mean(0)
        if mid[X] < 1.4 or size.max() > 0.8 or not all((1 - uvs[i][:, 1].mean()) * 4096 < BAND_TOP for i in part):
            continue
        if thin(some) and painters.long(some):                   # on the wire's steel: the strut's picture is lozenge cloth
            for i, uv in zip(part, painters.wrap(some, WIRE_TILE)):
                out[i] = ('wire', uv)
        else:
            for i, laid in zip(part, lay_at(some, ENAMEL, 0.25)):
                out[i] = laid
    return out


def lay_nose(places, uvs):
    """The fuselage's skin within the engine's box (aft of x 2.15), which is the engine bay's metal sides: faces
    on the plain painted-metal tile, as the spinner's, a half metre to a repeat. They wore the plywood's picture."""
    out = [None] * len(places)
    for i, (p, uv) in enumerate(zip(places, uvs)):
        if p[:, X].mean() > 2.15 and (1 - uv[:, 1].mean()) * 4096 < BAND_TOP:
            out[i] = ('spinner', box(p, (0.5, 0.5)))
    return out


def move_uv(path, source, lay):
    """painters.move, for a lay that wants each face's texture coordinates, in the source's, as well as its corners."""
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
    laid = dict(zip(mine, lay([v[[int(c[0]) - 1 for c in cs]] for cs in mine.values()],
                              [vt[[int(c[1]) - 1 for c in cs]] for cs in mine.values()])))
    mapped, groups = [], {}
    for k, corners in mine.items():
        if laid[k] is None:
            continue
        target, uv = laid[k]
        for c, at in zip(corners, uv):
            mapped.append('vt %.5f %.5f' % tuple(at))
            c[1] = str(len(vt) + len(mapped))
        groups.setdefault(target if '/' in target else M + target, []).append('f ' + ' '.join('/'.join(c) for c in corners))
    if not groups:
        return 0
    kept = [l for k, l in enumerate(lines) if laid.get(k) is None]
    kept = [l for i, l in enumerate(kept)
            if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
    while kept and not kept[-1]:
        kept.pop()
    kept += mapped
    for target in sorted(groups):
        kept += ['usemtl ' + target] + groups[target]
    open(path, 'w').write('\n'.join(kept) + '\n')
    return sum(len(f) for f in groups.values())


def lay_hub(places):
    """The propeller's hub, a painted dome, which wore the cowl's paint: the plain tile of it."""
    return lay_tile(places, 'spinner', 0.5)


def lay_exhaust(places):
    """The exhaust: the stack that rises over the wing in cast grey (it is lagged, in the museum's machine), the
    ports and pipes in black enamel, the small nuts on blued steel."""
    out = [None] * len(places)
    for part in pieces(places):
        some = [places[i] for i in part]
        points = np.concatenate(some)
        size = np.ptp(points, axis=0)
        tile = GUNSTEEL if size.max() < 0.03 else painters.BRASS if (size.max() < 0.1 and points[:, UP].mean() > 0.9) else \
            painters.CAST if size[UP] > 0.6 else ENAMEL
        for i, laid in zip(part, lay_at(some, tile, 0.08)):
            out[i] = laid
    return out


PLY = 0.02                                      # the propeller's plies, in metres
PROPELLER_FINISH = (0.75, 3.0)


def propeller(paths):
    """Paints the propeller's texture: each file's faces lie about its hub, the airscrew's axis along x. It is this
    aircraft's own painter, after the Albatros C.III's, in dark walnut, its plies close in colour: the AEG G.IV's,
    which it once borrowed, painted it a bright orange."""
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
    tile = 1024
    fibres, rings = noise((tile, tile), (3.0, 40), 1941), noise((tile, tile), (5.0, 120), 1942)
    figure = noise((tile, tile), (25, 90), 1943)
    at = (np.round(chord / 0.0006).astype(int) % tile, np.round(along / 0.002).astype(int) % tile)
    fibres, rings, figure = fibres[at], rings[at], figure[at]
    t = pos[..., X] / PLY + 0.06 * figure
    k, f = np.floor(t), t - np.floor(t)
    edge = np.minimum(f, 1 - f)
    dark, light = np.array((21.0, 13.0, 9.0)), np.array((27.0, 17.0, 11.0))     # walnut, and walnut a shade lighter
    colour = np.where((k % 2 == 0)[..., None], dark, light) * (1 + 0.07 * rings + 0.03 * fibres + 0.06 * figure)[..., None]
    colour *= (1 - 0.2 * np.clip(1 - edge / 0.06, 0, 1))[..., None]             # a glue line between the plies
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
    # the shine is a reflectance (carries the finish's old gain of 1.25)
    write_material(FOLDER, M, 'propeller', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims(1.25 * (8 / ((1 + 3 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, PROPELLER_FINISH)


def spinner(base):
    """The propeller hub's dome, which is the cowl's nose in paint: the same paint as a plain tile, 0.5 m to a repeat."""
    h = w = 512
    broad, mottle = noise((h, w), 40, 2931), noise((h, w), 5.0, 2932)
    # a plain coat: its faces are laid flat one by one, so any figure in the tile shows each face's edge
    colour = base * (1 + 0.006 * mottle)[..., None]
    shine = np.full((h, w), 50.0)
    # the shine is a reflectance (carries the finish's old gain of 1.75)
    write_material(FOLDER, M, 'spinner', colour, 0.03 * mottle, np.dstack((shine * 0.832,) * 3), np.full((h, w), 170.0), COWL_FINISH)


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    painters.FINISH['cylinder'] = (1.0, 1.5)         # the museum's are black enamel, dull; the AEG's shone
    painters.GAIN['cylinder'] = 1.0
    for paint in (painters.cylinder, painters.crankcase, painters.gunjacket):
        paint()
    painters.gunstock(STOCK)
    strut()
    wire()
    propeller([p for p in paths if os.path.basename(p).startswith('propeller')])
    faces = [f for p in paths if os.path.basename(p) != 'propeller-hub.obj' for f in cowl_faces(p)]
    cowl_uvs = cowl(faces) if faces else None
    total = {}
    def count(name, n):
        total[name] = total.get(name, 0) + n
    for path in paths:
        name = os.path.basename(path)
        scale = painters.GUN if name.endswith('-gun.obj') else 1.0
        count('iron', painters.move(path, 'iron', lay_cylinders))
        count('alloy', painters.move(path, 'alloy', lay_castings))
        count('brass', painters.move(path, 'brass', lay_pipes))
        count('exhaust', painters.move(path, 'exhaust', lay_exhaust))
        count('parabellum', painters.move(path, 'parabellum', painters.lay_gun, scale))
        count('radiator', painters.move(path, 'fittings', lay_radiator))
        count('struts', move_uv(path, 'fittings', lay_struts))
        count('bay', move_uv(path, 'fuselage', lay_bay))
        count('nose', move_uv(path, 'fuselage', lay_nose))
        if name == 'tail.obj':
            count('skid', painters.move(path, 'fittings', lay_skid))
        if name.startswith('wheels'):
            count('tyres', painters.move(path, 'fittings', painters.lay_tyres))
        if name == 'propeller-hub.obj':
            count('hub', painters.move(path, 'fuselage', lay_hub))
        else:
            count('cowl', move_cowl(path, cowl_uvs))
    # parabellum stays: the Zeppelin L 30's gun.obj wears aircraft/rumpler-c4/parabellum
    for name in ('iron', 'alloy', 'exhaust', 'brass'):
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, k) for k, n in total.items()) if any(total.values())
          else 'the metals have their textures')


if __name__ == '__main__':
    main()
