#!/usr/bin/env python3
"""
Gives the Rumpler C.IV's engine, cowl, propeller, observer's gun and tyres materials of their own, in the shipped OBJs.
Its conversion gave the cylinders, castings, pipes and exhaust one flat colour each (a 16 texel picture), the gun and
the propeller a blotched cut-out, and the cowl a stretch of the fuselage's paint. It is the AEG G.IV's metals.py, which
the Rumpler's Mercedes D.IVa shares, with this aircraft's parts found by their places (a survey of the OBJs); every
texel is computed, nothing is drawn from another image.

    cylinders       the AEG's `cylinder`, unrolled about each: flange and nuts, grooved barrel, welded jacket, head
    crankcase       the AEG's, unrolled about its length
    other castings  the shared casting; the rods and rocker covers the shared enamel; the pipes the shared copper and
                    brass; the radiator's cores and shell the shared radiator; the wires the shared steel
    exhaust         the AEG's `manifold` (burnt steel), a tile laid along each pipe
    propeller       the AEG's plies of walnut and ash, repainted at 2048 from each texel's place on the blade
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

_s = importlib.util.spec_from_file_location('aeg_metals', os.path.join(HERE, '..', 'aeg-g4', 'metals.py'))
aeg = importlib.util.module_from_spec(_s)
_s.loader.exec_module(aeg)
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'rumpler-c4')
CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'rumpler-c4')
aeg.FOLDER, aeg.M = FOLDER, 'aircraft/rumpler-c4/'
M = aeg.M
X, UP, ACROSS = aeg.X, aeg.UP, aeg.ACROSS
pieces, facing, about, box, lay_tile = aeg.pieces, aeg.facing, aeg.about, aeg.box, aeg.lay_tile
COPPER, ENAMEL, STEEL, GUNSTEEL, RADIATOR = ('materials/copper', 'materials/enamel', 'materials/steel',
                                             aeg.BLUED, 'materials/radiator')
COWL_FINISH = (1.0, 1.75, 2.25)         # painted sheet metal: roughness, hardness, specularity
COWL_SIZE = (4096, 1344)                # the fuselage skin's metal band, at its own density (the band is 4096 x 1320)
BAND_TOP = 2776                         # where that band starts in the fuselage's 4096 rows


def band_of(uv):
    """Whether a face's texture coordinates, in the fuselage's skin, lie in its metal band."""
    return (1 - uv[:, 1].mean()) * 4096 >= BAND_TOP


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
                    out[i] = lay_tile([p], aeg.CAST)[0]
                else:
                    out[i] = ('crankcase', list(zip((p[:, X] - low[X]) / (high[X] - low[X]),
                                                    about(p - middle, up, across) + 0.5)))
        elif len(part) > 1000 or (max(size) < 0.115 and len(part) > 150):
            for i, laid in zip(part, lay_tile(some, GUNSTEEL)):
                out[i] = laid
        elif len(part) <= 24 and max(size) > 0.5:                       # a flying wire's turn: a wire, however it lies
            for i, laid in zip(part, lay_tile(some, STEEL)):
                out[i] = laid
        else:
            for i, laid in zip(part, lay_tile(some, aeg.CAST)):
                out[i] = laid
    return out


def lay_pipes(places):
    """The brass pieces: the long water rail on copper, the unions and elbows on brass."""
    out = [None] * len(places)
    for part in pieces(places):
        some = [places[i] for i in part]
        tile = COPPER if np.ptp(np.concatenate(some), axis=0).max() > 0.5 else aeg.BRASS
        for i, laid in zip(part, lay_tile(some, tile, 0.1)):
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
                out[i] = (aeg.SPRUCE, box(places[i], aeg.tile_of(aeg.SPRUCE)))
    return out


def raster(size, uvs, places):
    """aeg.raster, for a picture of any width: each texel's place on the model, and its face's normal."""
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
    base = old[covered].mean(0) * 0.8 if covered.any() else np.array((100.0, 56.0, 40.0))
    x = pos[..., X]
    phi = np.arctan2(pos[..., ACROSS], pos[..., UP])                # 0 on top, +-pi underneath, +-pi/2 each side
    r = np.maximum(np.hypot(pos[..., UP], pos[..., ACROSS]), 0.05)
    broad, mottle = noise((h, w), 40, 2917), noise((h, w), 5.0, 2918)
    colour = base * (1 + 0.07 * broad + 0.03 * mottle)[..., None]
    shine = 50 * (1 + 0.08 * broad)
    gloss = 170.0 + 12 * broad
    height = 0.2 * mottle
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
    write_material(FOLDER, M, 'cowl', colour, height, np.dstack((shine,) * 3), gloss, COWL_FINISH)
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
            if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
    while kept and not kept[-1]:
        kept.pop()
    kept += mapped + ['usemtl ' + M + 'cowl'] + ['f ' + ' '.join('/'.join(c) for c in corners) for corners in mine.values()]
    open(path, 'w').write('\n'.join(kept) + '\n')
    return len(mine)


def lay_hub(places):
    """The propeller's hub, which wore the cowl's paint: blued steel."""
    return lay_tile(places, GUNSTEEL)


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    for paint in (aeg.cylinder, aeg.crankcase, aeg.manifold, aeg.gunjacket, aeg.gunstock):
        paint()
    aeg.propeller([p for p in paths if os.path.basename(p).startswith('propeller')])
    faces = [f for p in paths if os.path.basename(p) != 'propeller-hub.obj' for f in cowl_faces(p)]
    cowl_uvs = cowl(faces) if faces else None
    total = {}
    def count(name, n):
        total[name] = total.get(name, 0) + n
    for path in paths:
        name = os.path.basename(path)
        scale = aeg.GUN if name.endswith('-gun.obj') else 1.0
        count('iron', aeg.move(path, 'iron', lay_cylinders))
        count('alloy', aeg.move(path, 'alloy', lay_castings))
        count('brass', aeg.move(path, 'brass', lay_pipes))
        count('exhaust', aeg.move(path, 'exhaust', aeg.lay_exhaust))
        count('parabellum', aeg.move(path, 'parabellum', aeg.lay_gun, scale))
        count('radiator', aeg.move(path, 'fittings', lay_radiator))
        if name == 'tail.obj':
            count('skid', aeg.move(path, 'fittings', lay_skid))
        if name.startswith('wheels'):
            count('tyres', aeg.move(path, 'fittings', aeg.lay_tyres))
        if name == 'propeller-hub.obj':
            count('hub', aeg.move(path, 'fuselage', lay_hub))
        else:
            count('cowl', move_cowl(path, cowl_uvs))
    for name in ('iron', 'alloy', 'exhaust', 'parabellum', 'brass'):
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, k) for k, n in total.items()) if any(total.values())
          else 'the metals have their textures')


if __name__ == '__main__':
    main()
