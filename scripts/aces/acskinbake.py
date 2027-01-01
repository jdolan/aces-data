"""Where on the aircraft each texel of a skin lies, and the maps that follow from a relief drawn there.

A skin's relief is drawn from knowledge of the part: a rib at its station, a hinge at its line, a panel's edge where
the panel ends. For that a recipe needs, for each texel, the place in metres that it paints, and this module gives it:

    bake = acskinbake.bake(directory, ['raf-se5a.obj', 'tail.obj'], ('texture', 'texture_cowl'), 2048)
    bake.P          (H, W, 3) the place of each texel, in the model's metres
    bake.N          (H, W, 3) the face's normal there
    bake.part       (H, W) which OBJ it is of, as an index into the list given, -1 where no face is
    bake.mat        (H, W) which of the materials given it wears
    bake.su, bake.sv    (H, W) metres a texel, along the image's columns and down its rows

The recipe then writes a height in metres for each texel as a function of P, and hands it to `normals`, which knows
the texel's size in metres and so gives a true slope: a 2 mm tape has the same slope on a wing at 160 texels a metre
as on a fuselage at 300. A height that is a function of the place alone is the same on either side of a seam between
two charts, so no seam shows. `pad` carries a map past the charts' edges, so that no mip reads the sheet's ground.

The maps as the engine reads them (quetoo's material.glsl and light.glsl): the normal map is in tangent space, red
along +u and green down the image; the specular map's rgb is the reflectance at normal incidence, sRGB-encoded, and
its alpha the gloss, exponent = (1 + specularity * alpha)^4. `gloss_alpha` and `reflectance` convert to them.
"""
import os
import numpy as np
from scipy import ndimage
from PIL import Image


class Bake:
    pass


def read_obj(path):
    """An OBJ's corners, as arrays a triangle: places (n, 3, 3), texture coordinates (n, 3, 2), normals (n, 3, 3),
    and the material's last name for each triangle."""
    V, VT, VN, tris, mats = [], [], [], [], []
    mat = None
    with open(path) as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            if p[0] == 'v':
                V.append([float(c) for c in p[1:4]])
            elif p[0] == 'vt':
                VT.append([float(c) for c in p[1:3]])
            elif p[0] == 'vn':
                VN.append([float(c) for c in p[1:4]])
            elif p[0] == 'usemtl':
                mat = p[1].split('/')[-1]
            elif p[0] == 'f':
                c = [[int(i) - 1 if i else -1 for i in (s.split('/') + ['', ''])[:3]] for s in p[1:]]
                for i in range(1, len(c) - 1):
                    tris.append((c[0], c[i], c[i + 1]))
                    mats.append(mat)
    V, VT = np.array(V), np.array(VT) if VT else np.zeros((1, 2))
    VN = np.array(VN) if VN else np.zeros((1, 3))
    t = np.array(tris).reshape(-1, 3, 3)
    return V[t[:, :, 0]], VT[t[:, :, 1]], VN[t[:, :, 2]], np.array(mats)


def bake(directory, files, materials, size, keep=None, edge=0.75):
    """Rasterizes the faces of `files` that wear one of `materials` into the skin's sheet. `keep`, if given, is asked
    of each face, with its corners' places (3, 3) and its corners in texels (3, 2), and a face that it refuses is
    left out: an end cap that the source spread over other faces' texels, say. `size` is the sheet's side in
    texels, or (its width, its height) for one that is not square. `edge` is how far past its edges a face is drawn,
    in texels: 0 to learn which faces truly wear a texel, where two charts lie side by side."""
    W, H = size if isinstance(size, tuple) else (size, size)
    b = Bake()
    b.files, b.materials = list(files), list(materials)
    b.P = np.zeros((H, W, 3), np.float32)
    b.N = np.zeros((H, W, 3), np.float32)
    b.part = np.full((H, W), -1, np.int16)
    b.mat = np.full((H, W), -1, np.int16)
    b.su = np.zeros((H, W), np.float32)
    b.sv = np.zeros((H, W), np.float32)
    for fi, name in enumerate(files):
        P, T, N, M = read_obj(os.path.join(directory, name))
        for mi, m in enumerate(materials):
            for k in np.nonzero(M == m)[0]:
                p, n = P[k], N[k]
                # a picture repeats: a face drawn a whole picture off, as the Fokker Dr.I's are, lies on it all the same
                t = (T[k] - np.floor(T[k].min(0) + 1e-6)) * (W, H)
                t[:, 1] = H - t[:, 1]                              # the image's rows run down
                t -= 0.5                                           # a texel's centre
                e1, e2 = t[1] - t[0], t[2] - t[0]
                det = e1[0] * e2[1] - e1[1] * e2[0]
                if abs(det) < 1e-9:
                    continue
                if keep is not None and not keep(p, t):
                    continue
                x0, x1 = int(np.floor(t[:, 0].min())) - 1, int(np.ceil(t[:, 0].max())) + 2
                y0, y1 = int(np.floor(t[:, 1].min())) - 1, int(np.ceil(t[:, 1].max())) + 2
                x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W), min(y1, H)
                if x1 <= x0 or y1 <= y0:
                    continue
                gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
                dx, dy = gx - t[0, 0], gy - t[0, 1]
                u = (dx * e2[1] - dy * e2[0]) / det
                v = (dy * e1[0] - dx * e1[1]) / det
                # half a texel past each edge, so that neighbours leave no gap; a later face may write over it
                eps = edge / max(np.sqrt(abs(det)), 1e-6)
                inside = (u >= -eps) & (v >= -eps) & (u + v <= 1 + eps)
                if not inside.any():
                    continue
                w = np.stack([1 - u - v, u, v], -1)[inside]
                sl = (gy[inside], gx[inside])
                b.P[sl] = w @ p
                nn = w @ n
                if not np.any(n):
                    nn = np.broadcast_to(np.cross(p[1] - p[0], p[2] - p[0]), nn.shape)
                b.N[sl] = nn / np.maximum(np.linalg.norm(nn, axis=-1, keepdims=True), 1e-9)
                b.part[sl] = fi
                b.mat[sl] = mi
                # the place's change for a texel along the columns and down the rows
                d1, d2 = p[1] - p[0], p[2] - p[0]
                b.su[sl] = np.linalg.norm((d1 * e2[1] - d2 * e1[1]) / det)
                b.sv[sl] = np.linalg.norm((d2 * e1[0] - d1 * e2[0]) / det)
    b.inside = b.part >= 0
    return b


def layers(directory, files, materials, size, group, deep=4, apart=0.03):
    """Every wearer of each texel. A skin's charts may lie on one another: a tailplane's top on its elevator's, one
    stretch of a wing on the next. `bake` keeps the last face drawn there; this keeps them all, so that a map may
    hold only what is true of every part that wears it.

    `group` is asked of each face, with its file's index, its corners' places (3, 3) and its normal, and answers a
    whole number from 0 that names the surface it belongs to, or -1 to leave the face out. Faces are drawn to their
    edges and no further. Within a texel, faces of one group whose places are within `apart` metres are one wearer
    (neighbours along an edge); anything else is another, to `deep` of them.

    Returns a Bake whose P, N, group and chart have a first axis of `deep`; `count`, the wearers of each texel;
    `charts`, the texels that each chart holds, a chart being the faces of one group that join at corners of the
    picture; `faces`, each group's faces' places (n, 3, 3); and `lost`, the wearers past `deep`."""
    W, H = size if isinstance(size, tuple) else (size, size)
    b = Bake()
    b.files, b.materials = list(files), list(materials)
    b.P = np.zeros((deep, H, W, 3), np.float32)
    b.N = np.zeros((deep, H, W, 3), np.float32)
    b.group = np.full((deep, H, W), -1, np.int16)
    b.chart = np.full((deep, H, W), -1, np.int32)
    b.count = np.zeros((H, W), np.int8)
    b.lost = 0
    faces, parent, corner = [], [], {}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for fi, name in enumerate(files):
        P, T, N, M = read_obj(os.path.join(directory, name))
        for k in np.nonzero(np.isin(M, materials))[0]:
            p, n = P[k], N[k]
            flat = np.cross(p[1] - p[0], p[2] - p[0])
            length = np.linalg.norm(flat)
            if length < 1e-12:
                continue
            flat = flat / length
            if np.any(n) and np.dot(n.sum(0), flat) < 0:
                flat = -flat                                       # wound the other way: the corners' normals know
            g = group(fi, p, flat)
            if g < 0:
                continue
            i = len(faces)
            parent.append(i)
            for c in T[k]:
                key = (g, round(float(c[0]), 5), round(float(c[1]), 5))
                j = corner.setdefault(key, i)
                if j != i:
                    parent[root(i)] = root(j)
            faces.append((g, p, flat, T[k]))
    b.faces = {}
    for i, (g, p, flat, T) in enumerate(faces):
        b.faces.setdefault(g, []).append(p)
        chart = root(i)
        t = (T - np.floor(T.min(0) + 1e-6)) * (W, H)
        t[:, 1] = H - t[:, 1]
        t -= 0.5
        e1, e2 = t[1] - t[0], t[2] - t[0]
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-9:
            continue
        x0, x1 = max(int(np.floor(t[:, 0].min())), 0), min(int(np.ceil(t[:, 0].max())) + 1, W)
        y0, y1 = max(int(np.floor(t[:, 1].min())), 0), min(int(np.ceil(t[:, 1].max())) + 1, H)
        if x1 <= x0 or y1 <= y0:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
        dx, dy = gx - t[0, 0], gy - t[0, 1]
        u = (dx * e2[1] - dy * e2[0]) / det
        v = (dy * e1[0] - dx * e1[1]) / det
        inside = (u >= 0) & (v >= 0) & (u + v <= 1)
        if not inside.any():
            continue
        rows, cols = gy[inside], gx[inside]
        place = (np.stack([1 - u - v, u, v], -1)[inside] @ p).astype(np.float32)
        todo = np.ones(len(rows), bool)
        for layer in range(deep):
            was = b.group[layer, rows, cols]
            same = todo & (was == g) & (np.linalg.norm(b.P[layer, rows, cols] - place, axis=-1) < apart)
            todo &= ~same                                          # this wearer is there already
            free = todo & (was < 0)
            b.P[layer, rows[free], cols[free]] = place[free]
            b.N[layer, rows[free], cols[free]] = flat
            b.group[layer, rows[free], cols[free]] = g
            b.chart[layer, rows[free], cols[free]] = chart
            b.count[rows[free], cols[free]] += 1
            todo &= ~free
        b.lost += int(todo.sum())
    b.faces = {g: np.array(v) for g, v in b.faces.items()}
    b.charts = np.bincount(b.chart[b.chart >= 0], minlength=max(len(faces), 1))
    return b


def pad(a, inside, reach=None):
    """`a` with each texel outside `inside` taking its nearest inside one's value, all of them or within `reach`."""
    d, idx = ndimage.distance_transform_edt(~inside, return_indices=True)
    out = a[idx[0], idx[1]]
    if reach is not None:
        far = d > reach
        out = np.where(far if a.ndim == 2 else far[..., None], a, out)
    return out


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def band(d, half, soft):
    """1 within `half` of a line at distance `d`, falling to 0 over `soft` beyond it."""
    return 1.0 - smoothstep(half, half + soft, np.abs(d))


def noise(shape, scale, seed, octaves=4, stretch=(1.0, 1.0)):
    """Smooth noise in -1 to 1, its largest features `scale` texels across, drawn out by `stretch` (rows, columns)."""
    rng = np.random.default_rng(seed)
    out = np.zeros(shape, np.float32)
    amp, total = 1.0, 0.0
    for o in range(octaves):
        s = scale / 2 ** o
        if s < 0.7:
            break
        n = ndimage.gaussian_filter(rng.standard_normal(shape).astype(np.float32), (s * stretch[0], s * stretch[1]), mode='wrap')
        out += amp * n / max(n.std(), 1e-9)
        total += amp
        amp *= 0.5
    return np.clip(out / total / 2.0, -1, 1)


def normals(height, su, sv, inside, limit=1.2):
    """The tangent-space normal map of a height in metres, whose texels are `su` by `sv` metres: red along +u, green
    down the image. The height is carried past the charts' edges first, so an edge is no cliff. `limit` is the
    steepest slope kept."""
    h = pad(height.astype(np.float32), inside)
    su = np.maximum(pad(su, inside), 1e-5)
    sv = np.maximum(pad(sv, inside), 1e-5)
    gx = np.zeros_like(h)
    gy = np.zeros_like(h)
    gx[:, 1:-1] = (h[:, 2:] - h[:, :-2]) / 2
    gy[1:-1, :] = (h[2:, :] - h[:-2, :]) / 2
    sx = np.clip(gx / su, -limit, limit)
    sy = np.clip(gy / sv, -limit, limit)
    return sx, sy


def encode_normals(sx, sy):
    n = np.stack([-sx, -sy, np.ones_like(sx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(np.clip(np.round(n * 127.5 + 127.5), 0, 255).astype(np.uint8), 'RGB')


def save_normals(img, path):
    img.save(path, quality=98, subsampling=0)


def gloss_alpha(exponent, specularity):
    """The specular map's alpha that gives a Blinn exponent under a material's `specularity`."""
    return np.clip((np.power(np.maximum(exponent, 1.0), 0.25) - 1.0) / specularity, 0.0, 1.0)


def reflectance(linear):
    """A linear reflectance as the sRGB value that the specular map stores, 0 to 1."""
    linear = np.clip(linear, 0.0, 1.0)
    return np.where(linear <= 0.0031308, linear * 12.92, 1.055 * np.power(linear, 1 / 2.4) - 0.055)


def save_specular(rgb, alpha, path):
    """`rgb` the linear reflectance (H, W, 3) or (H, W), `alpha` the gloss 0 to 1."""
    if rgb.ndim == 2:
        rgb = np.repeat(rgb[..., None], 3, -1)
    a = np.concatenate([reflectance(rgb), alpha[..., None]], -1)
    Image.fromarray(np.clip(np.round(a * 255), 0, 255).astype(np.uint8), 'RGBA').save(path, optimize=True)
