"""
What a conversion needs to give a model UVs of its own and paint it by place, for a model whose paint was
lost or never made (the Halberstadt D.III's and the Fokker D.VIII's), and to write and prove its OBJs.

A face is a Tri: its node, its role (what it is, which says how it is painted), its skin (`material`),
and its corners' places, normals and source UVs, in the game's axes (x toward the nose, y toward the
left wing, z up, in metres). `atlas` gives each skin's faces UVs, every texel one place on the model,
`bake` paints each texel for its place, `write_obj` writes them and `prove` reads them back.
"""
import collections, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
import acjson

# A piece of a role smaller than this, across its bounds in metres, is one chart.
SMALL = 0.05

Tri = collections.namedtuple('Tri', 'node role material p n uv')



def fail(msg):
    sys.exit('convert: ' + msg)


# ---------------------------------------------------------------------------------------------------
# Places

def points(tris):
    return np.array([t.p for t in tris]).reshape(-1, 3)


def fmt(x):
    s = '%.4f' % x
    s = s.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


def part_list(cfg):
    """The parts, flattened, as acjson.py has them."""
    num = lambda x: acjson.Number(fmt(x))
    return [{'name': name, 'model': name + '.obj', 'driver': driver, 'pivot': [num(x) for x in pivot],
             'axis': [num(x) for x in axis], 'travel': [[num(d), num(a)] for d, a in table], 'parent': None}
            for name, driver, pivot, axis, table in cfg]


# ---------------------------------------------------------------------------------------------------
# The six axes a face may face most, and the texture's two axes on the plane across each, (a, b) with
# a x b along the axis, so that no chart is mirrored.
AXES = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
BASES = {0: ((0, 1, 0), (0, 0, 1)), 1: ((0, -1, 0), (0, 0, 1)), 2: ((-1, 0, 0), (0, 0, 1)),
         3: ((1, 0, 0), (0, 0, 1)), 4: ((1, 0, 0), (0, 1, 0)), 5: ((1, 0, 0), (0, -1, 0))}


def face_normals(P):
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)


def components(P, groups):
    """A label for each face: faces of a group joined through a shared corner share one."""
    nf = len(P)
    keys, inv = np.unique(np.round(P.reshape(-1, 3), 5), axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    # Corners are told apart by their group too, so that faces of two groups never join.
    gk = groups.repeat(3) * (len(keys) + 1) + inv
    _, vid = np.unique(gk, return_inverse=True)
    rows = np.repeat(np.arange(nf), 3)
    graph = coo_matrix((np.ones(3 * nf), (rows, nf + vid)), shape=(nf + vid.max() + 1,) * 2)
    return connected_components(graph, directed=False)[1][:nf]


def raster_count(uv, scale):
    """How many of the triangles cover each texel of a grid at `scale` texels a metre: to find a
    chart that overlaps itself."""
    lo = uv.reshape(-1, 2).min(0)
    t = (uv - lo) * scale
    w, h = int(np.ceil(t[..., 0].max())) + 1, int(np.ceil(t[..., 1].max())) + 1
    if w * h > 4e6:
        return None
    count = np.zeros((h, w), np.int16)
    for tri in t:
        xs, ys, _ = barycentric_cover(tri, w, h)
        count[ys, xs] += 1
    return count


def barycentric_cover(t, w, h):
    """The texels (x, y) of a w by h grid whose centres the triangle t (3, 2), in texels, covers, and
    their barycentric weights."""
    x0, y0 = np.floor(t.min(0)).astype(int)
    x1, y1 = np.ceil(t.max(0)).astype(int)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w - 1), min(y1, h - 1)
    if x1 < x0 or y1 < y0:
        return np.zeros(0, int), np.zeros(0, int), np.zeros((0, 3))
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    px, py = xs.ravel() + 0.5, ys.ravel() + 0.5
    (ax, ay), (bx, by), (cx, cy) = t
    d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(d) < 1e-12:
        return np.zeros(0, int), np.zeros(0, int), np.zeros((0, 3))
    l0 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / d
    l1 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / d
    l2 = 1 - l0 - l1
    eps = -1e-6
    k = (l0 >= eps) & (l1 >= eps) & (l2 >= eps)
    return xs.ravel()[k], ys.ravel()[k], np.stack([l0[k], l1[k], l2[k]], 1)


class Chart:
    def __init__(self, faces, uv):
        self.faces = faces          # indices into the skin's triangles
        self.uv = uv                # (k, 3, 2) in metres, turned along its longest extent
        lo, hi = uv.reshape(-1, 2).min(0), uv.reshape(-1, 2).max(0)
        self.lo, self.extent = lo, hi - lo


def make_charts(P, groups):
    """The charts of a set of triangles, P (k, 3, 3) in metres: by group (its role and node), by the
    axis each face faces most, and by the faces joined through shared corners. A piece smaller than
    SMALL is one chart, along the axis it shows most of itself to, as a bolt or a spark plug is: what
    overlaps in it is too small to tell apart."""
    n = face_normals(P)
    area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
    axis = np.argmax(n @ AXES.T, axis=1)
    piece = components(P, groups)
    small = np.zeros(len(P), bool)
    charts = []
    for lab in np.unique(piece):
        faces = np.nonzero(piece == lab)[0]
        q = P[faces].reshape(-1, 3)
        if np.linalg.norm(np.ptp(q, 0)) < SMALL:
            shown = np.abs(n[faces] * area[faces, None]).sum(0)
            ax = int(np.argmax(shown)) * 2
            charts.append(Chart(faces, turned(project(P, faces, ax))))
            small[faces] = True
    label = components(P, groups * 6 + axis)
    for lab in np.unique(label[~small]):
        faces = np.nonzero((label == lab) & ~small)[0]
        charts.extend(chart_of(P, faces, int(axis[faces[0]])))
    return charts


def project(P, faces, ax):
    a, b = (np.array(v, float) for v in BASES[ax])
    q = P[faces]
    return np.stack([q @ a, q @ b], axis=-1)


def turned(uv):
    """The chart turned, not mirrored, so that its longest extent runs along u."""
    pts = uv.reshape(-1, 2)
    c = pts - pts.mean(0)
    if len(pts) >= 3 and np.ptp(c, 0).max() > 1e-6:
        _, _, vt = np.linalg.svd(c, full_matrices=False)
        d = vt[0]
        rot = np.array([[d[0], d[1]], [-d[1], d[0]]])
        uv = (uv - pts.mean(0)) @ rot.T
    return uv


def chart_of(P, faces, ax):
    """The chart of the faces; or, where it overlaps itself, as a skin and the lining beneath it do, the
    charts of its layers: cut at the widest gap in the depth of its faces along the axis (or at their
    middle, where none is wide), each side's joined faces charted again."""
    uv = turned(project(P, faces, ax))
    count = raster_count(uv, 400.0)
    if len(faces) == 1 or count is None or (count > 1).sum() <= max(2, 0.002 * (count > 0).sum()):
        return [Chart(faces, uv)]
    depth = P[faces].mean(1) @ AXES[ax]
    order = np.argsort(depth, kind='stable')
    gaps = np.diff(depth[order])
    k = int(np.argmax(gaps)) + 1 if gaps.max() > 0.005 else len(faces) // 2
    out = []
    for side in (order[:k], order[k:]):
        sub = faces[side]
        label = components(P[sub], np.zeros(len(sub), int))
        for lab in np.unique(label):
            out.extend(chart_of(P, sub[label == lab], ax))
    return out


def pack(charts, scale, width, margin):
    """Packs the charts at `scale` texels a metre into a band `width` wide, on shelves, each chart on the
    first shelf that has room for it, the tallest first: returns each chart's (x, y, turned), y from
    the band's top, and the band's height, or (None, None) if a chart is too long for it even turned."""
    sizes = [(int(np.ceil(c.extent[0] * scale)) + 1 + 2 * margin, int(np.ceil(c.extent[1] * scale)) + 1 + 2 * margin)
             for c in charts]
    order = sorted(range(len(charts)), key=lambda i: (-(sizes[i][0] if sizes[i][0] > width else sizes[i][1]),
                                                      -sizes[i][0]))
    shelves = []                    # [top, height, used width]
    height = 0
    out = [None] * len(charts)
    for i in order:
        w, h = sizes[i]
        turn = w > width
        if turn:
            w, h = h, w
            if w > width:
                return None, None
        for shelf in shelves:
            if shelf[1] >= h and shelf[2] + w <= width:
                out[i] = (shelf[2], shelf[0], turn)
                shelf[2] += w
                break
        else:
            shelves.append([height, h, w])
            out[i] = (0, height, turn)
            height += h
    return out, height


def atlas(tris, skin, spec, cls_of):
    """Gives a skin's triangles UVs of their own, at one scale for the skin, each class's charts in a
    band of rows of its own. `spec` holds the skin's size, its margin about each chart, its classes in
    their bands' order and, for a skin of one colour, `point`; `cls_of` gives a face's class. Returns: returns (UV (k, 3, 2) in OBJ's convention, the pixel coordinates (k, 3, 2),
    the scale, in texels a metre, and each class's band as (x0, y0, x1, y1))."""
    W, H = spec['size']
    m = spec['margin']
    P = np.array([t.p for t in tris])
    cls = np.array([cls_of(t) for t in tris])
    keys = sorted({(t.role, t.node) for t in tris})
    gid = {k: i for i, k in enumerate(keys)}
    groups = np.array([gid[(t.role, t.node)] for t in tris])
    classes = spec['classes']
    if set(cls) != set(classes):
        fail("%s: its faces' classes are %s, its bands %s" % (skin, sorted(set(cls)), classes))
    if spec.get('point'):
        px = np.full((len(tris), 3, 2), (W / 2.0, H / 2.0))
        print('%s: %d faces at its middle' % (skin, len(tris)))
        return np.stack([px[..., 0] / W, 1.0 - px[..., 1] / H], -1), px, 1.0, {classes[0]: (0, 0, W, H)}
    idx = {c: np.nonzero(cls == c)[0] for c in classes}
    charts = {c: make_charts(P[idx[c]], groups[idx[c]]) for c in classes}
    area = sum(ch.extent[0] * ch.extent[1] for c in classes for ch in charts[c])

    def layout(s):
        out, top = {}, 0
        for c in classes:
            placed, height = pack(charts[c], s, W, m)
            if placed is None:
                return None
            height = int(np.ceil(height / 8.0) * 8)
            out[c] = (placed, top, height)
            top += height
        return out if top <= H else None

    lo, hi, best = 1.0, np.sqrt(W * H / max(area, 1e-9)), None
    for _ in range(32):
        s = (lo + hi) / 2
        placed = layout(s)
        if placed is None:
            hi = s
        else:
            lo, best = s, (s, placed)
    if best is None:
        fail('%s: its charts do not fit' % skin)
    s, placed = best
    px = np.zeros((len(tris), 3, 2))
    bands = {}
    for n, c in enumerate(classes):
        where, top, height = placed[c]
        bottom = H if n == len(classes) - 1 else top + height
        bands[c] = (0, top, W, bottom)
        for ch, (x, y, turn) in zip(charts[c], where):
            uv = ch.uv
            if turn:
                uv = np.stack([uv[..., 1], -uv[..., 0]], -1)
            lo2 = uv.reshape(-1, 2).min(0)
            ext = uv.reshape(-1, 2).max(0) - lo2
            u = x + m + 0.5 + (uv[..., 0] - lo2[0]) * s
            v = top + y + m + 0.5 + (lo2[1] + ext[1] - uv[..., 1]) * s
            px[idx[c][ch.faces]] = np.stack([u, v], -1)
        print('%s: %s, %d faces in %d charts, rows %d-%d' % (skin, c, len(idx[c]), len(charts[c]), top, bottom))
    print('%s: %.0f texels a metre' % (skin, s))
    uv = np.stack([px[..., 0] / W, 1.0 - px[..., 1] / H], -1)
    return uv, px, s, bands


# ---------------------------------------------------------------------------------------------------
# Paint

def lattice_noise(p, cell, seed):
    """Smooth value noise of the places p (n, 3), on a lattice `cell` metres apart."""
    rng = np.random.RandomState(seed)
    table = rng.rand(32, 32, 32)
    q = p / cell + 100.0
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = np.zeros(len(p))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out += w * table[(i[:, 0] + dx) % 32, (i[:, 1] + dy) % 32, (i[:, 2] + dz) % 32]
    return out


def mottle(p, amount, cell=0.05, seed=7):
    """A faint unevenness of the paint, so that no colour is flat."""
    return 1.0 + amount * (lattice_noise(p, cell, seed) - 0.5)


def bake(tris, px, uvm, size, paint):
    """A skin of `size`, each texel painted by paint(role, places, normals, chart places in metres) for the place, facing and role of the face that covers it, and
    the texels no face covers given the colour of the nearest that one does."""
    W, H = size
    out = np.zeros((H, W, 3), np.float32)
    used = np.zeros((H, W), bool)
    by_role = collections.defaultdict(lambda: [[], [], [], [], []])
    for k, t in enumerate(tris):
        xs, ys, bary = barycentric_cover(px[k], W, H)
        if not len(xs):
            # a sliver no texel centre falls in: its nearest texel
            c = px[k].mean(0)
            xs, ys = np.array([min(int(c[0]), W - 1)]), np.array([min(int(c[1]), H - 1)])
            bary = np.array([[1 / 3, 1 / 3, 1 / 3]])
        nrm = t.n
        geo = face_normals(t.p[None])[0]
        if (nrm @ geo).mean() < 0:
            nrm = -nrm
        acc = by_role[t.role]
        acc[0].append(xs)
        acc[1].append(ys)
        acc[2].append(bary @ t.p)
        acc[3].append(bary @ nrm)
        acc[4].append(bary @ uvm[k])
    for role, (xs, ys, p, n, uv) in by_role.items():
        xs, ys = np.concatenate(xs), np.concatenate(ys)
        n = np.concatenate(n)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        out[ys, xs] = paint(role, np.concatenate(p), n, np.concatenate(uv))
        used[ys, xs] = True
    _, (iy, ix) = ndimage.distance_transform_edt(~used, return_indices=True)
    out = out[iy, ix]
    return np.clip(out, 0, 255).astype(np.uint8), used


# ---------------------------------------------------------------------------------------------------
# OBJ

def write_obj(path, name, tris, uv, origin, comment):
    """Writes tris as ac2obj.py does, each material's faces under one usemtl: `v X Z Y`, faces reversed
    to stay counter-clockwise in the file's own mirrored coordinates, with the origin subtracted."""
    v, vt, vn, faces = {}, {}, {}, []
    by_material = collections.defaultdict(list)
    for k, t in enumerate(tris):
        by_material[t.material].append(k)
    for material in sorted(by_material):
        # a material of the aircraft's own, or a shared one's path, as aircraft/common/spruce
        faces.append('usemtl %s' % (material if '/' in material else 'aircraft/%s/%s' % (name, material)))
        for k in by_material[material]:
            t = tris[k]
            corner = []
            for c in (0, 2, 1):
                p, n = t.p[c] - origin, t.n[c]
                a = v.setdefault('%.5f %.5f %.5f' % (p[0], p[2], p[1]), len(v) + 1)
                b = vt.setdefault('%.6f %.6f' % tuple(uv[k][c]), len(vt) + 1)
                d = vn.setdefault('%.5f %.5f %.5f' % (n[0], n[2], n[1]), len(vn) + 1)
                corner.append('%d/%d/%d' % (a, b, d))
            faces.append('f ' + ' '.join(corner))
    text = ['# ' + comment] + ['v ' + k for k in v] + ['vt ' + k for k in vt] + ['vn ' + k for k in vn] + faces
    open(path, 'w').write('\n'.join(s.replace('-0.00000', '0.00000') for s in text) + '\n')
    print('wrote %s: %d triangles (%s)' % (os.path.basename(path), len(tris), ', '.join(
        '%s %d' % (m, len(k)) for m, k in sorted(by_material.items()))))


def read_obj(path, origin=(0, 0, 0)):
    """An OBJ's triangles as (material, P (3, 3), N (3, 3)) in the game's frame, moved by origin."""
    v, vn, tris, material = [], [], [], None
    for line in open(path):
        key, _, rest = line.rstrip('\n').partition(' ')
        if key == 'v':
            x, z, y = (float(a) for a in rest.split())
            v.append(np.array([x, y, z]) + origin)
        elif key == 'vn':
            x, z, y = (float(a) for a in rest.split())
            vn.append(np.array([x, y, z]))
        elif key == 'usemtl':
            material = rest.split('/', 2)[2] if rest.startswith('aircraft/') else rest
        elif key == 'f':
            c = [tuple(int(i) - 1 for i in s.split('/')) for s in rest.split()]
            c = [c[0], c[2], c[1]]
            tris.append((material, np.array([v[a] for a, _, _ in c]), np.array([vn[n] for _, _, n in c])))
    return tris


def tri_key(material, p, n):
    """A triangle's identity: its material and its corners, in any order, to 1e-4."""
    return (material, tuple(sorted(tuple(np.round(np.concatenate([p[k], n[k]]) * 1e4).astype(int)) for k in range(3))))


def prove(everything, files):
    """Fails unless the files, read back, hold exactly the triangles of everything, each material's
    and corner's, to 1e-4 (a propeller's, moved back by its hub, to within a rounding of the file's)."""
    want = collections.Counter(tri_key(t.material, t.p, t.n) for t in everything)
    have = collections.Counter()
    for path, origin in files:
        have.update(tri_key(m, p, n) for m, p, n in read_obj(path, origin))
    missing, extra = want - have, have - want
    if missing or extra:
        loose = []
        for k in list(missing.elements()):
            hit = next((e for e in extra.elements() if k[0] == e[0] and all(
                any(max(abs(x - y) for x, y in zip(p, q)) <= 2 for q in e[1]) for p in k[1])), None)
            if hit is None:
                loose.append(k)
            else:
                extra[hit] -= 1
                if extra[hit] <= 0:
                    del extra[hit]
        if loose or +extra:
            fail('the files do not hold what was converted: %d triangles missing, %d extra' % (
                len(loose), sum((+extra).values())))
    print('proved: %d files hold all %d triangles converted, corner for corner and material for material, '
          'none twice' % (len(files), len(everything)))


# ---------------------------------------------------------------------------------------------------
# Materials

def write_mat(out, name, body):
    open(os.path.join(out, name + '.mat'), 'w').write('{\n%s}\n' % ''.join('\t%s\n' % line for line in body))


def save_jpeg(img, path):
    Image.fromarray(img).save(path, quality=95, subsampling=0, optimize=True)
