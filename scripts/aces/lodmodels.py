#!/usr/bin/env python3
"""
lodmodels.py : the distant versions of the models that are not aircraft: vehicles, guns, balloons, buildings (#1367).

    lodmodels.py <folder under target/aces/models> [<folder> ...]       e.g. vehicles/german-lorry
    lodmodels.py --all                                                    every folder in LISTED
    lodmodels.py --plan                                                   only say what each would get

For every model of a folder with more than MIN_TRIANGLES (not a -lod, not hull.obj) it writes `<name>-lod.obj`, and
`<name>-lod2.obj` where the model is large, beside it, by the simplifier of aircraft/lod.py (borders and UV seams held, so
that a skin's colours and a wreck's keep their places), and gives the folder's model.cfg the `lod` blocks that switch to them.

The distance of a version is chosen by what it looks like. At 1080 lines and an 80 degree view, a metre across the
view is 643 / distance pixels. A version is shown from the distance at which the edge of one of its triangles is
PIXELS (two) pixels: distance = edge * 643 / PIXELS. The edge is that of an equilateral triangle of the area that one of
the version's triangles has, the model's surface over its count. A version is never nearer than MIN_DISTANCE.

The number of triangles of the last version is FINAL_PER_METRE * the model's size (its bounding box's diagonal), between
FINAL_MIN and FINAL_MAX: a lorry of 7 m gets 280. A model of more than TWO_LEVELS triangles has a middle version too, at
the geometric mean of the full count and the last.

Run with the python of the LOD venv (meshoptimizer, numpy, scipy). The models are in metres.
"""
import math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'aircraft'))
import numpy as np
import lod                                  # aircraft/lod.py: its simplifier and writer

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', 'target', 'aces'))
MODELS = os.path.join(ROOT, 'models')

MIN_TRIANGLES = 1000
TWO_LEVELS = 6000
FINAL_PER_METRE = 40
FINAL_MIN, FINAL_MAX = 120, 1500
PIXELS = 2.0
PIXELS_PER_METRE_AT_1 = 643.0               # 1080 / (2 tan 40 degrees)
MIN_DISTANCE = 40.0
MIN_SILHOUETTE = 0.9                         # a version covers this share of the full model's picture, seen along each axis
MIN_SILHOUETTE_LARGE = 0.8                   # a ship's rigging and a ruin's beams are thin: for a model over 30 m
MIN_PART = 60                               # the fewest triangles of a part (a wheel) in its last version
PATH_LIMIT = 63                             # a game path is cut at this many bytes, in silence

# the folders that are done, relative to models/
LISTED = [
    'vehicles/german-lorry', 'vehicles/liberty-truck', 'vehicles/jinty', 'vehicles/closed-rail-car',
    'vehicles/motor-pinnace', 'vehicles/v-class-destroyer', 'vehicles/tug', 'vehicles/barge',
    'mapobjects/artillery/machine-gun', 'mapobjects/artillery/heavy-howitzer', 'mapobjects/artillery/field-howitzer',
    'mapobjects/artillery/light-gun', 'mapobjects/artillery/aa-gun',
    'mapobjects/balloon', 'mapobjects/windsock', 'mapobjects/searchlight',
    'mapobjects/buildings/hangar', 'mapobjects/buildings/dovecote', 'mapobjects/buildings/townhouse',
    'mapobjects/buildings/thatchcottage', 'mapobjects/buildings/chapel',
    'mapobjects/buildings/ruin_stonehouse', 'mapobjects/buildings/ruin_longhouse', 'mapobjects/buildings/ruin_farmhouse',
]


def setup():
    lod.QUIET = True
    lod.GUNS, lod.COARSE, lod.FINE, lod.STRUTS = [], [], [], []
    lod.COARSE_STRUTS = False
    lod.LIVERY = set()                       # a seam in the UVs is not held: the UVs weigh in the error, which keeps a skin where it is
    lod.PRUNE_SIZE = 0
    lod.UV_WEIGHT = float(os.environ.get('LOD_UV', 1.0))
    lod.LOCKNOW = int(os.environ.get('LOD_LOCK', 0))     # the border of an open piece is held only on request


def models_of(folder):
    out = []
    for f in sorted(os.listdir(folder)):
        if f.endswith('.obj') and f != 'hull.obj' and not re.search(r'-lod\d*\.obj$', f):
            out.append(f[:-4])
    return out


def measure(path):
    """-> triangles, size (the bounding box's diagonal), the surface area, in square metres"""
    v, col, vt, vn, faces = lod.parse_obj(path)
    tris = np.array([[c[0] for c in f] for _, f in faces])
    a = v[tris[:, 1]] - v[tris[:, 0]]
    b = v[tris[:, 2]] - v[tris[:, 0]]
    area = float(np.linalg.norm(np.cross(a, b), axis=1).sum() / 2)
    used = v[np.unique(tris)]
    return len(faces), float(np.linalg.norm(used.max(0) - used.min(0))), area


def targets(count, size):
    final = int(min(max(FINAL_PER_METRE * size, FINAL_MIN), FINAL_MAX))
    final = min(final, count // 3)
    if count > TWO_LEVELS:
        return [int(math.sqrt(count * final)), final]
    return [final]


def distance(area, triangles):
    """Where a triangle of a version of `triangles` over `area` has an edge of PIXELS pixels."""
    edge = math.sqrt(4 * area / triangles / math.sqrt(3))
    return max(MIN_DISTANCE, 5 * round(edge * PIXELS_PER_METRE_AT_1 / PIXELS / 5))


TEXTURES = {}


def texture(material):
    """The diffuse picture of a material, as an array (H, W, 3), or None."""
    if material not in TEXTURES:
        from PIL import Image
        img = None
        mat = os.path.join(MODELS, material + '.mat')
        if os.path.exists(mat):
            m = re.search(r'diffusemap\s+(\S+)', open(mat).read())
            if m:
                for base in (MODELS, os.path.join(ROOT, 'textures')):
                    for ext in ('.jpg', '.png'):
                        p = os.path.join(base, m.group(1) + ext)
                        if img is None and os.path.exists(p):
                            from PIL import ImageFilter
                            img = np.asarray(Image.open(p).convert('RGB').filter(ImageFilter.GaussianBlur(2)), np.float32)     # a place, not a texel
        TEXTURES[material] = img
    return TEXTURES[material]


def sample(img, uv):
    h, w = img.shape[:2]
    u, v = uv[..., 0] % 1.0, uv[..., 1] % 1.0
    return img[np.clip(((1 - v) * h).astype(int), 0, h - 1), np.clip((u * w).astype(int), 0, w - 1)]


def simplified(path, error):
    """The model simplified by `error` metres, as its welded surface (a seam in the UVs does not part it), a material at a
    time; the picture is then put back: each corner of a new triangle takes the UV of the old triangle about its vertex that
    faces most nearly as the new one does. -> lines, triangles"""
    v, col, vt, vn, faces = lod.parse_obj(path)
    by_mat = {}
    for fi, (m, f) in enumerate(faces):
        by_mat.setdefault(m, []).append(fi)
    old = np.array([[c[0] for c in f] for _, f in faces], np.int64)
    a, b, c = v[old[:, 0]], v[old[:, 1]], v[old[:, 2]]
    fn = np.cross(b - a, c - a)
    fn /= np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
    at = {}
    for fi in range(len(old)):
        for k in range(3):
            at.setdefault((faces[fi][0], int(old[fi, k])), []).append(fi)
    A = np.zeros((len(v), 8), np.float32)
    W = np.zeros(8, np.float32)
    out = []                                    # (material, a, b, c) over the old vertices
    for m, ids in by_mat.items():
        tris = old[ids].astype(np.uint32)
        t = lod.simplify_group(v, A, W, tris, error, lod.LOCKNOW, False)
        for x, y, z in t:
            out.append((m, int(x), int(y), int(z)))
    if not out:
        return None, 0
    nn = []
    for m, x, y, z in out:
        n = np.cross(v[y] - v[x], v[z] - v[x])
        ln = np.linalg.norm(n)
        nn.append(n / ln if ln > 1e-12 else np.array([0, 1, 0], np.float32))
    nn = np.array(nn)
    around = {}
    for i, (m, x, y, z) in enumerate(out):
        for k in (x, y, z):
            around.setdefault(k, []).append(i)
    used = sorted({k for _, x, y, z in out for k in (x, y, z)})
    remap = {k: i + 1 for i, k in enumerate(used)}
    uvs, normals, body = [], [], []
    cos = math.cos(math.radians(lod.SMOOTH))
    current = None
    order = sorted(range(len(out)), key=lambda i: out[i][0])
    from scipy.spatial import cKDTree
    centre = (a + b + c) / 3
    mid_uv = np.array([np.mean([vt[corner[1]] for corner in f], axis=0) if all(corner[1] >= 0 for corner in f) else [0.0, 0.0]
                       for _, f in faces])
    areas = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    trees = {}
    for m, ids in by_mat.items():
        trees[m] = (np.array(ids), cKDTree(centre[ids]))
    # a triangle that has come to face the other way from the old surface beside it is turned about
    flipped = 0
    for i, (m, x, y, z) in enumerate(out):
        ids_, tree_ = trees[m]
        _, j = tree_.query((v[x] + v[y] + v[z]) / 3)
        if float(fn[int(ids_[j])] @ nn[i]) < -0.2:
            out[i] = (m, x, z, y)
            nn[i] = -nn[i]
            flipped += 1
    if flipped:
        print('    %d triangles turned about' % flipped)
    flat = {}                                   # the colour of each old triangle, from its picture
    spots_of = {}                               # and nine places on it, each with its colour
    grid = [(1 / 3, 1 / 3, 1 / 3), (0.7, 0.15, 0.15), (0.15, 0.7, 0.15), (0.15, 0.15, 0.7),
            (0.45, 0.45, 0.1), (0.1, 0.45, 0.45), (0.45, 0.1, 0.45), (0.5, 0.25, 0.25), (0.25, 0.5, 0.25)]
    for m, ids in by_mat.items():
        img = texture(m)
        if img is not None:
            for fi in ids:
                if all(corner[1] >= 0 for corner in faces[fi][1]):
                    p = np.array([vt[corner[1]] for corner in faces[fi][1]])
                    uv = np.array([w[0] * p[0] + w[1] * p[1] + w[2] * p[2] for w in grid])
                    col_ = sample(img, uv)
                    flat[fi] = col_.mean(0)
                    spots_of[fi] = (uv, col_)
    order = sorted(range(len(out)), key=lambda i: out[i][0])
    for i in order:
        m, x, y, z = out[i]
        if m != current:
            body.append('usemtl ' + m)
            current = m
        # the new triangle's picture: at several places across it, the colour of the nearest surface of the old model that
        # faces the same way, averaged; then the place on the old picture whose colour is nearest to that
        ids, tree = trees[m]
        pa, pb, pc = v[x], v[y], v[z]
        spots = [(pa + pb + pc) / 3, (2 * pa + pb + pc) / 4, (pa + 2 * pb + pc) / 4, (pa + pb + 2 * pc) / 4,
                 (pa + pb) / 2 * 0.8 + (pc * 0.2), (pb + pc) / 2 * 0.8 + (pa * 0.2), (pc + pa) / 2 * 0.8 + (pb * 0.2)]
        picked, seen = [], set()
        for spot in spots:
            _, js = tree.query(spot, k=min(12, len(ids)))
            for j in np.atleast_1d(js):
                fi = int(ids[j])
                if float(fn[fi] @ nn[i]) > 0.5 and fi in flat:
                    picked.append(fi)
                    break
            else:
                fi = int(ids[np.atleast_1d(js)[0]])
                if fi in flat:
                    picked.append(fi)
        if picked:
            mean = np.mean([flat[fi] for fi in picked], axis=0)
            best = None
            for fi in set(picked):
                uv_, col_ = spots_of[fi]
                dist = np.linalg.norm(col_ - mean, axis=1)
                j = int(dist.argmin())
                if best is None or dist[j] < best[0]:
                    best = (float(dist[j]), tuple(uv_[j]))
            chosen_uv = best[1]
        else:
            near = [int(ids[j]) for j in np.atleast_1d(tree.query(spots[0], k=min(6, len(ids)))[1])]
            chosen_uv = tuple(mid_uv[max(near, key=lambda fi: float(fn[fi] @ nn[i]))])
        uvs.append(chosen_uv)
        row = []
        for k in (x, y, z):
            s = np.zeros(3)
            for j in around[k]:
                if float(nn[j] @ nn[i]) > cos:
                    s = s + nn[j]
            ln = np.linalg.norm(s)
            normals.append(s / ln if ln > 1e-12 else nn[i])
            row.append((remap[k], len(uvs), len(normals)))
        body.append(row)
    lines = ['# low-poly version for the far view, by scripts/aces/lodmodels.py']
    for k in used:
        lines.append('v %.5f %.5f %.5f %.2f %.2f %.2f' % (*v[k], *col[k]))
    for u in uvs:
        lines.append('vt %.5f %.5f' % u)
    for n in normals:
        lines.append('vn %.5f %.5f %.5f' % tuple(n))
    for r in body:
        lines.append(r if isinstance(r, str) else 'f ' + ' '.join('%d/%d/%d' % c for c in r))
    return lines, len(out)


def reach(path, target, error0):
    """The error that leaves about `target` triangles, by bisection in the logarithm of the error: -> lines, count, error.
    The answer is the nearest count that was found."""
    lo, hi = None, None                       # the error that leaves too many, and the one that leaves too few
    error, best = error0, None
    for _ in range(14):
        lines, n = simplified(path, error)
        if lines is not None and n > 0:
            if best is None or abs(n - target) < abs(best[1] - target):
                best = (lines, n, error)
            if 0.85 * target <= n <= 1.2 * target:
                break
        if lines is None or n < target:
            hi = error
        else:
            lo = error
        if lo is None:
            error = hi / 2
        elif hi is None:
            error = lo * 2
        else:
            error = math.sqrt(lo * hi)
    return best


def triangles_of_lines(lines):
    v, tris = [], []
    for l in lines:
        w = l.split()
        if w and w[0] == 'v':
            v.append([float(a) for a in w[1:4]])
        elif w and w[0] == 'f':
            c = [int(a.split('/')[0]) - 1 for a in w[1:4]]
            tris.append(c)
    return np.array(v, np.float32), np.array(tris, np.int64)


def silhouettes(v, tris, lo, hi, span=192):
    """The shares of a picture, in each of the three axis views, that the surface covers: filled triangles."""
    from PIL import Image, ImageDraw
    out = []
    for a, b in ((0, 1), (0, 2), (1, 2)):
        scale = span / max(hi[a] - lo[a], hi[b] - lo[b], 1e-6)
        img = Image.new('L', (span + 2, span + 2), 0)
        d = ImageDraw.Draw(img)
        p = np.stack([(v[:, a] - lo[a]) * scale, (v[:, b] - lo[b]) * scale], axis=1)
        for t_ in tris:
            d.polygon([tuple(p[k]) for k in t_], fill=255)
        out.append(float((np.asarray(img) > 0).sum()))
    return out


def game_path(folder, name):
    return 'models/%s/%s' % (os.path.relpath(folder, MODELS), name)


def write_config(folder, distances, named=False):
    cfg = os.path.join(folder, 'model.cfg')
    text = open(cfg).read() if os.path.exists(cfg) else ''
    text = re.sub(r'\{\s*"type"\s+"lod"[^}]*\}\s*', '', text)
    text = text.rstrip('\n') + ('\n' if text.strip() else '')
    for i, d in enumerate(distances):
        text += '{\n"type" "lod"\n%s"distance" "%d"\n}\n' % ('"model" "%s"\n' % ('lod' if not i else 'lod%d' % (i + 1)) if named else '', d)
    open(cfg, 'w').write(text)


def do_folder(rel, plan_only=False):
    folder = os.path.join(MODELS, rel)
    names = [n for n in models_of(folder)]
    info = {}
    for n in names:
        count, size, area = measure(os.path.join(folder, n + '.obj'))
        info[n] = (count, size, area)
    big = [n for n in names if info[n][0] > MIN_TRIANGLES]
    if not big:
        print('%s: nothing over %d' % (rel, MIN_TRIANGLES))
        return
    main = max(big, key=lambda n: info[n][0])
    levels = targets(info[main][0], info[main][1])
    distances = []
    prev = 0
    for t in levels:
        d = distance(info[main][2], t)
        d = max(d, prev * 1.6) if prev else d
        d = 5 * math.ceil(d / 5)
        distances.append(d)
        prev = d
    # a path over 63 bytes is cut in silence: such a folder (it holds one model that is drawn) names its versions `lod`, `lod2`
    long_ = any(len(game_path(folder, n + '-lod2.obj').encode()) > PATH_LIMIT for n in big)
    named = long_ and len(big) == 1
    print('%s: main %s %d triangles, %.1f m: versions %s at %s m%s' % (rel, main, info[main][0], info[main][1], levels, distances, ', named lod' if named else ''))
    if plan_only:
        return
    full_sil = {}
    written = set()                            # the levels the main model got
    last_count = None
    big = [main] + [n for n in big if n != main]
    for n in big:
        count, size, area = info[n]
        if n == main:
            mine = levels
        else:
            # a part of the folder is made fit for the folder's distances: no triangle of it under PIXELS pixels there
            mine = []
            for d in distances:
                edge = d * PIXELS / PIXELS_PER_METRE_AT_1
                mine.append(max(MIN_PART, int(4 * area / math.sqrt(3) / (edge * edge))))
        for i, t in enumerate(mine):
            suffix = '-lod' if i == 0 else '-lod%d' % (i + 1)
            if n != main and i not in written:
                continue
            if t >= 0.7 * count:
                print('    %s%s: %d of %d is not worth a version' % (n, suffix, t, count))
                continue
            path = os.path.join(folder, n + '.obj')
            if n not in full_sil:
                fv, ft, _a = None, None, None
                v0, c0, vt0, vn0, f0 = lod.parse_obj(path)
                fv, ft = v0, np.array([[c[0] for c in f] for _, f in f0], np.int64)
                lo_, hi_ = fv[np.unique(ft)].min(0), fv[np.unique(ft)].max(0)
                full_sil[n] = (lo_, hi_, silhouettes(fv, ft, lo_, hi_))
            lo_, hi_, base = full_sil[n]
            tries = 0
            while True:
                lines, got, err = reach(path, t, 0.004 * size)
                sv, st = triangles_of_lines(lines)
                share = min(a / max(b, 1) for a, b in zip(silhouettes(sv, st, lo_, hi_), base))
                if share >= (MIN_SILHOUETTE if size < 30 else MIN_SILHOUETTE_LARGE) or t >= 0.7 * count or tries >= 5:
                    break
                t = int(t * 1.5)
                tries += 1
            if t >= 0.7 * count and share < (MIN_SILHOUETTE if size < 30 else MIN_SILHOUETTE_LARGE):
                print('    %s%s: no version keeps %.2f of the picture under %d triangles' % (n, suffix, share, int(0.7 * count)))
                continue
            fname = (n + suffix) if not named else suffix[1:]
            out = os.path.join(folder, fname + '.obj')
            gp = game_path(folder, fname + '.obj')
            if len(gp.encode()) > PATH_LIMIT:
                print('    WARNING %s is %d bytes: over %d' % (gp, len(gp.encode()), PATH_LIMIT))
            if n == main and last_count is not None and got > 0.65 * last_count:
                print('    %s: %d is not far enough under the %d before it' % (fname, got, last_count))
                continue
            if n == main:
                written.add(i)
                last_count = got
            open(out, 'w').write('\n'.join(lines) + '\n')
            print('    %s %d -> %d (picture kept %.2f), error %.3f' % (fname, count, got, share, err))
    write_config(folder, [d for i, d in enumerate(distances) if i in written] or distances[:1], named)


def main():
    args = sys.argv[1:]
    plan = '--plan' in args
    args = [a for a in args if a != '--plan']
    setup()
    for rel in (LISTED if '--all' in args else args):
        do_folder(rel, plan)


if __name__ == '__main__':
    main()
