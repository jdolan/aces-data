#!/usr/bin/env python3
"""The structure under an aircraft's skin, drawn into its maps from the model itself: where each texel of a material
lies on the aircraft, in metres, which way its surface faces and which UV island and model file it belongs to
(Texels), and tools to draw relief, gloss and reflectance by those places: ribs, tapes, stitches, stringers, laps,
rivets, lacing, hinge gaps, and the gloss's variation. An aircraft's own script (aircraft/<aircraft>/relief.py) says
what lies where; this file knows no aircraft.

Axes are the OBJ's: x toward the nose, y up, z toward the left wing, in metres. Heights are in metres too, and
Texels.normals turns a height into a tangent-space normal map by each island's own texels a metre, so that a
ridge of a millimetre has the same slope wherever its island's scale.

Convention (material.glsl): the normal map has red along +u and green down the image, is written as a JPEG at
quality 98 with no chroma subsampling; the specular map's rgb is the reflectance at normal incidence, sRGB-encoded, and
its alpha the gloss: the Blinn exponent is (1 + specularity * alpha)^4.
"""
import glob, os, zlib
import numpy as np
from PIL import Image
from scipy import ndimage


class Texels:
    """What each texel of one material's picture is, on the model: `used`, `pos` (x, y, z), `nrm` (the surface's
    normal), `du` and `dv` (the model's metres a texel along the image's columns and down its rows), `tpm` (texels a
    metre), `island` (a UV island's number, 0 where unused), `part` (the index into `files` of the OBJ that wears it)."""

    def __init__(self, folder, material, size, skip=('-lod', ), welded=()):
        """`welded`: pairs of OBJs' names whose islands, where they meet in the picture at one place of the model,
        are one surface (a tail that breaks off its fuselage), and not the two sides of a joint."""
        h, w = size
        self.size, self.files = size, []
        self.welded = [frozenset(pair) for pair in welded]
        self.used = np.zeros(size, bool)
        self.pos, self.nrm = np.zeros(size + (3, ), np.float32), np.zeros(size + (3, ), np.float32)
        self.du, self.dv = np.zeros(size + (3, ), np.float32), np.zeros(size + (3, ), np.float32)
        self.island, self.part = np.zeros(size, np.int32), np.zeros(size, np.int16) - 1
        self.islands = {}                      # number: dict(part, texels, lo, hi, normal)
        count = 0
        for path in sorted(glob.glob(os.path.join(folder, '*.obj'))):
            name = os.path.basename(path)[:-4]
            if any(s in name for s in skip):
                continue
            v, vt, vn, faces, mtl = [], [], [], [], None
            for line in open(path):
                if line.startswith('v '):
                    v.append([float(a) for a in line.split()[1:4]])
                elif line.startswith('vn '):
                    vn.append([float(a) for a in line.split()[1:4]])
                elif line.startswith('vt '):
                    vt.append([float(a) for a in line.split()[1:3]])
                elif line.startswith('usemtl '):
                    mtl = line.split()[1]
                elif line.startswith('f ') and mtl == material:
                    c = [[int(i or 0) for i in (c.split('/') + ['0'])[:3]] for c in line.split()[1:]]
                    for k in range(1, len(c) - 1):
                        faces.append((c[0], c[k], c[k + 1]))
            if not faces:
                continue
            self.files.append(name)
            v, vt, faces = np.array(v), np.array(vt), np.array(faces) - 1        # faces: n, 3, (v, vt, vn)
            vn = np.array(vn) if vn else np.zeros((0, 3))
            # islands: faces joined by shared vt
            parent = np.arange(len(vt))
            same = {}
            for k, uv in enumerate(np.round(vt, 5)):             # a vt written twice is one place
                parent[k] = same.setdefault((uv[0], uv[1]), k)

            def find(a):
                while parent[a] != a:
                    parent[a] = parent[parent[a]]
                    a = parent[a]
                return a
            for f in faces[:, :, 1]:
                a = find(f[0])
                for b in f[1:]:
                    parent[find(b)] = a
            roots = {}
            for f in faces:
                r = find(f[0, 1])
                if r not in roots:
                    count += 1
                    roots[r] = count
                facing = vn[f[:, 2]].sum(0) if len(vn) and f[:, 2].min() >= 0 else None
                self._draw(v[f[:, 0]], vt[f[:, 1]], roots[r], len(self.files) - 1, facing)
        for i in range(1, count + 1):
            m = self.island == i
            if m.any():
                p = self.pos[m]
                n = self.nrm[m].mean(0)
                self.islands[i] = dict(part=self.files[self.part[m][0]], texels=int(m.sum()), lo=p.min(0), hi=p.max(0),
                                       normal=n / max(np.linalg.norm(n), 1e-6), box=ndimage.find_objects(m.astype(int))[0])
        scale = np.linalg.norm(self.du, axis=2) * np.linalg.norm(self.dv, axis=2)
        self.tpm = np.where(self.used, 1 / np.sqrt(np.maximum(scale, 1e-12)), 0).astype(np.float32)

    def _draw(self, p, uv, island, part, facing=None):
        h, w = self.size
        t = np.stack((uv[:, 0] * w, (1 - uv[:, 1]) * h), 1)          # columns, rows
        e1, e2 = t[1] - t[0], t[2] - t[0]
        det = e1[0] * e2[1] - e1[1] * e2[0]
        if abs(det) < 1e-9:
            return
        n = np.cross(p[1] - p[0], p[2] - p[0])
        ln = np.linalg.norm(n)
        if ln < 1e-12:
            return
        n = n / ln
        c0, c1 = int(np.floor(t[:, 0].min() - 1)), int(np.ceil(t[:, 0].max() + 1))
        r0, r1 = int(np.floor(t[:, 1].min() - 1)), int(np.ceil(t[:, 1].max() + 1))
        c0, r0, c1, r1 = max(c0, 0), max(r0, 0), min(c1, w - 1), min(r1, h - 1)
        if c1 < c0 or r1 < r0:
            return
        rows, cols = np.mgrid[r0:r1 + 1, c0:c1 + 1]
        x, y = cols + 0.5 - t[0, 0], rows + 0.5 - t[0, 1]
        a = (x * e2[1] - y * e2[0]) / det
        b = (y * e1[0] - x * e1[1]) / det
        # a texel's width past each edge is drawn too, so that no seam shows between faces; a texel that lies inside
        # a face keeps that face
        tol = 0.75 / np.sqrt(abs(det))
        inside = (a >= 0) & (b >= 0) & (a + b <= 1)
        near = (a >= -tol) & (b >= -tol) & (a + b <= 1 + tol)
        sl = (slice(r0, r1 + 1), slice(c0, c1 + 1))
        take = inside | (near & ~self.used[sl])
        if not take.any():
            return
        pos = p[0] + a[..., None] * (p[1] - p[0]) + b[..., None] * (p[2] - p[0])
        # metres a texel along columns and rows
        dpu = ((p[1] - p[0]) * e2[1] - (p[2] - p[0]) * e1[1]) / det
        dpv = ((p[2] - p[0]) * e1[0] - (p[1] - p[0]) * e2[0]) / det
        if facing is not None and np.dot(n, facing) < 0:          # faces wind either way: the corners' normals say
            n = -n
        for arr, val in ((self.pos, pos[take]), (self.nrm, n), (self.du, dpu), (self.dv, dpv)):
            arr[sl][take] = val
        self.island[sl][take] = island
        self.part[sl][take] = part
        self.used[sl][take] = True

    # --- drawing by place -------------------------------------------------------------------------------------

    def slopes(self, height, mask=None):
        """The slopes, a texel, of a height in metres: along the columns and down the rows. Differences are taken
        only between texels of one island, so nothing steps at an island's edge."""
        sx, sy = np.zeros(self.size, np.float32), np.zeros(self.size, np.float32)
        for axis, out in ((1, sx), (0, sy)):
            fwd, back = np.roll(height, -1, axis), np.roll(height, 1, axis)
            okf, okb = self.joined(1, axis), self.joined(-1, axis)
            d = np.where(okf, fwd - height, 0) + np.where(okb, height - back, 0)
            n = okf.astype(np.float32) + okb
            out[:] = np.where(n > 0, d / np.maximum(n, 1), 0)
        # a rise in metres over a run of one texel, which is |du| or |dv| metres
        sx = sx / np.maximum(np.linalg.norm(self.du, axis=2), 1e-6)
        sy = sy / np.maximum(np.linalg.norm(self.dv, axis=2), 1e-6)
        if mask is not None:
            sx, sy = sx * mask, sy * mask
        sx[~self.used] = 0
        sy[~self.used] = 0
        return sx, sy

    def select(self, test):
        """The texels of the islands whose record (part, texels, lo, hi, normal, box) passes `test`."""
        ids = [i for i, s in self.islands.items() if test(s)]
        return np.isin(self.island, ids) & self.used

    def joined(self, step, axis):
        """Whether each texel and its neighbour `step` along `axis` are one surface: of one island, or of two that
        lie at one place of the model, in one OBJ or in two that are welded."""
        isl, part = self.island, self.part
        other, other_part = np.roll(isl, -step, axis), np.roll(part, -step, axis)
        close = np.abs(np.roll(self.pos, -step, axis) - self.pos).sum(2) < 0.03
        weld = other_part == part
        for pair in self.welded:
            ids = [self.files.index(n) for n in pair if n in self.files]
            if len(ids) == 2:
                weld |= np.isin(part, ids) & np.isin(other_part, ids)
        return self.used & (other > 0) & ((other == isl) | (close & weld))

    def boundary(self):
        """The used texels that lie at the edge of their surface."""
        b = np.zeros(self.size, bool)
        for axis in (0, 1):
            for step in (1, -1):
                b |= ~self.joined(step, axis)
        return b & self.used

    def edge_distance(self, edge=None):
        """Each texel's distance in metres from its island's edge, or from the texels `edge`."""
        d = ndimage.distance_transform_edt(~(self.boundary() if edge is None else edge))
        return np.where(self.used, d / np.maximum(self.tpm, 1e-6), 0).astype(np.float32)

    def joints(self, moving, reach=0.03):
        """The edge texels that lie where a moving part (an OBJ's name: an aileron, an elevator, a rudder) meets
        another part: its hinge line and the gaps at its ends, on both sides of them."""
        from scipy.spatial import cKDTree
        b = self.boundary()
        rows, cols = np.nonzero(b)
        p, part = self.pos[rows, cols], self.part[rows, cols]
        out = np.zeros(self.size, bool)
        for name in moving:
            if name not in self.files:
                continue
            k = self.files.index(name)
            mine, other = part == k, part != k
            if not mine.any() or not other.any():
                continue
            for a, c in ((mine, other), (other, mine)):
                d, _ = cKDTree(p[c]).query(p[a])
                out[rows[a][d < reach], cols[a][d < reach]] = True
        return out

    def fraction(self, mask, along, across, step=0.02):
        """Where each texel of `mask` lies across a part, 0 to 1, between the least and the greatest of the
        coordinate `across` (an axis, 0 to 2) among the texels at its place along the axis `along`: a wing's chord
        at each station of its span."""
        a, c = self.pos[..., along][mask], self.pos[..., across][mask]
        i = np.floor((a - a.min()) / step).astype(int)
        n = i.max() + 1
        lo, hi = np.full(n, np.inf), np.full(n, -np.inf)
        np.minimum.at(lo, i, c)
        np.maximum.at(hi, i, c)
        ok = np.isfinite(lo)
        x = np.arange(n)
        lo, hi = np.interp(x, x[ok], lo[ok]), np.interp(x, x[ok], hi[ok])
        lo, hi = ndimage.minimum_filter1d(lo, 3), ndimage.maximum_filter1d(hi, 3)
        out = np.zeros(self.size, np.float32)
        out[mask] = np.clip((c - lo[i]) / np.maximum(hi[i] - lo[i], 1e-6), 0, 1)
        return out

    def strokes(self, weight, count, length, direction, spread, seed):
        """Short straight marks, as scuffs and scratches are: `count` of them, each `length` metres long (least,
        most), laid where `weight` is high, along a direction of the model give or take `spread` radians. Gives how
        much of each texel a mark covers, 0 to 1. They are drawn in the picture, a texel wide, and stop at the
        edge of the surface they start on."""
        from PIL import ImageDraw
        rng = np.random.default_rng(seed)
        rows, cols = np.nonzero((weight > 0) & self.used)
        p = weight[rows, cols].astype(np.float64)
        pick = rng.choice(len(rows), int(count), p=p / p.sum())
        ax, ay = self.along(direction)
        h, w = self.size
        big = Image.new('L', (w * 2, h * 2), 0)
        draw = ImageDraw.Draw(big)
        for k in pick:
            r, c = rows[k], cols[k]
            a = np.arctan2(ay[r, c], ax[r, c]) + rng.normal() * spread
            half = rng.uniform(*length) * self.tpm[r, c] / 2
            dx, dy = np.cos(a) * half, np.sin(a) * half
            draw.line([(2 * (c - dx) + 1, 2 * (r - dy) + 1), (2 * (c + dx) + 1, 2 * (r + dy) + 1)],
                      fill=int(rng.uniform(90, 255)), width=2)
        out = np.asarray(big.resize((w, h), Image.BOX), np.float32) / 255
        return out * (weight > 0) * self.used

    def along(self, direction):
        """A unit direction of the model, as each texel's own direction in the image (columns, rows), unit or zero."""
        d = np.asarray(direction, np.float32)
        a, b = (self.du * d).sum(2), (self.dv * d).sum(2)
        ln = np.maximum(np.hypot(a, b), 1e-9)
        return a / ln, b / ln


def seed_of(*parts):
    return zlib.crc32('/'.join(str(p) for p in parts).encode()) & 0x7fffffff


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(d, half, soft):
    """1 within `half` of 0, falling smoothly to 0 over `soft` beyond."""
    return 1 - smooth(half, half + soft, np.abs(d))


def hash3(ix, iy, iz, seed):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + iz.astype(np.int64) * 2147483647
         + seed * 974711) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffff) / float(0xffffff)


def value3(p, cell, seed):
    """Smooth noise of 0 to 1 by place in the model, `cell` metres across (one, or one for each axis): the same on
    both sides of a UV seam."""
    q = p / np.asarray(cell, np.float32)
    i = np.floor(q).astype(np.int64)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                wgt = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * \
                      (f[..., 2] if dz else 1 - f[..., 2])
                out = out + wgt * hash3(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


def fbm3(p, cell, seed, octaves=4, gain=0.5):
    """Clouds of -1 to 1 by place: `octaves` of value3, each half the size."""
    out, amp, total = 0, 1.0, 0
    cell = np.asarray(cell, np.float32)
    for o in range(octaves):
        out = out + amp * (value3(p, cell / 2 ** o, seed + 31 * o) * 2 - 1)
        total += amp
        amp *= gain
    return out / total


def image_noise(shape, sigma, seed):
    """Noise of about -1 to 1 in the image, smooth over `sigma` texels (a pair: rows, columns)."""
    a = ndimage.gaussian_filter(np.random.default_rng(seed).standard_normal(shape).astype(np.float32), sigma, mode='wrap')
    return a / max(float(a.std()), 1e-9) / 2.5


def encode_normal(sx, sy):
    """Slopes (rise a texel along the columns, and down the rows) as a normal map's bytes."""
    n = np.dstack((-sx, -sy, np.ones_like(sx)))
    n /= np.linalg.norm(n, axis=2)[..., None]
    return np.clip((n * 0.5 + 0.5) * 255 * 1.004, 0, 255).round().astype(np.uint8)


def write_normal(sx, sy, path):
    Image.fromarray(encode_normal(sx, sy)).save(path, quality=98, subsampling=0)


def srgb(linear):
    linear = np.clip(linear, 0, 1)
    return np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)


def unsrgb(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def gloss_alpha(exponent, specularity):
    """The alpha that gives a Blinn exponent under a material's specularity."""
    return np.clip((np.maximum(exponent, 1.0) ** 0.25 - 1) / specularity, 0, 1)


def write_spec(f0, exponent, specularity, path, used=None, reach=8):
    """A specular map: the reflectance (linear, h x w x 3) and the gloss as an exponent."""
    rgb = np.clip(srgb(f0) * 255, 0, 255)
    a = gloss_alpha(exponent, specularity) * 255
    out = np.dstack((rgb, a)).astype(np.float32)
    if used is not None:
        out = pad(out, used, reach, np.array([59, 59, 59, 64], np.float32))
    Image.fromarray(out.round().astype(np.uint8), 'RGBA').save(path, optimize=True)


def pad(a, used, reach=8, fill=None):
    """Carries used texels' values out over the unused, so that filtering brings nothing in; past `reach` texels
    the unused take `fill`, if it is given."""
    d, idx = ndimage.distance_transform_edt(~used, return_indices=True)
    out = a[idx[0], idx[1]]
    if fill is not None:
        out[d > reach] = fill
    return out


def members(coord, stations):
    """For a coordinate in metres and the stations of the members that cross it (ribs, frames, stringers): each
    texel's distance from the nearest, and how far it is toward the middle of its bay, 0 at a member and 1 midway."""
    st = np.sort(np.asarray(stations, np.float32))
    i = np.clip(np.searchsorted(st, coord), 1, len(st) - 1)
    lo, hi = st[i - 1], st[i]
    d = np.minimum(np.abs(coord - lo), np.abs(coord - hi))
    inside = (coord >= st[0]) & (coord <= st[-1])
    mid = np.where(inside, np.clip(2 * d / np.maximum(hi - lo, 1e-6), 0, 1), np.clip(d / 0.15, 0, 1))
    return d, mid


def covering(d, mid, run=None, cap=0.0015, width=0.022, tape=0.0004, tape_width=0.045, sag=0.003, stitch=0.04,
             knot=0.0005, turn=0.012):
    """Cloth over members, in metres of height: the cloth sags `sag` between them (most midway), each member stands
    `cap` proud over `width`, a tape `tape` thick and `tape_width` wide is doped over it, and the stitching under the
    tape shows as knots every `stitch` metres of `run` (the coordinate along the member). Gives the height, and where
    the tape is, 0 to 1. The cloth turns over a member within `turn` metres of it, and not at a crease."""
    mid = mid * (np.sqrt(d * d + turn * turn) - turn) / np.maximum(d, 1e-6)
    h = -sag * (1 - (1 - mid) ** 2)
    h = h + cap * bump(d, width * 0.25, width * 0.5)
    on = bump(d, tape_width * 0.5 - 0.003, 0.006)
    h = h + tape * on
    if run is not None and knot:
        phase = (run / stitch) % 1 - 0.5
        h = h + knot * bump(phase * stitch, 0.003, 0.006) * bump(d, 0.004, 0.008)
    return h, on
