"""Tangent-space normal maps for the aces aircraft, in Quetoo's convention.

Quetoo's OBJ loader negates v, so a texture's t, and the bitangent with it, runs down the image:
green is -dh/drow (the "Y-", DirectX-style, convention), as nearly all of quetoo-data's maps are.
Red is -dh/dcolumn. Mesh materials take no heightmap, so alpha is left opaque.

Two sources of relief, each confined to texels that some face of the model uses:
- detail: the diffuse's own fine luminance (wood grain, leather, weave, scratches, louvres), as the
  difference between it and an edge-preserving (guided) blur of itself, so that the flat colour
  steps of painted markings stay out of it; what step remains at a strong colour edge is faded out.
- ribs: rib tapes, rib stitching and the sag of the fabric between ribs, drawn in metres from each
  texel's position on the model, so they lie across the wing whatever the UV layout.

Usage: normalgen.py --jobs FILE JOB [JOB ...]: the jobs are the JOBS dict of FILE, an aircraft's
jobs.py (`--jobs sopwith-camel/jobs.py`).
"""
import importlib.util, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

_args = sys.argv[1:]
if _args[:1] != ['--jobs'] or len(_args) < 2:
    sys.exit('usage: normalgen.py --jobs <aircraft>/jobs.py [job ...]')
_jobs_file, _args = _args[1], _args[2:]
_spec = importlib.util.spec_from_file_location('jobs', _jobs_file)
jobs = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(jobs)


def load_obj(path, material):
    v, vt, tris, cur = [], [], [], None
    with open(path) as f:
        for line in f:
            if line.startswith('v '):
                v.append([float(a) for a in line.split()[1:4]])
            elif line.startswith('vt '):
                p = line.split()
                vt.append([float(p[1]), float(p[2])])
            elif line.startswith('usemtl '):
                cur = line.split()[1].strip()
            elif line.startswith('f ') and cur == material:
                idx = [tuple(int(a) - 1 for a in tok.split('/')[:2]) for tok in line.split()[1:]]
                for i in range(1, len(idx) - 1):
                    tris.append((idx[0], idx[i], idx[i + 1]))
    return np.array(v), np.array(vt), tris


def tangents(p, t, n):
    """The face's tangent and bitangent as Quetoo builds them (Winding_Tangents, Vec3_Tangents):
    along +s and +t, where t = -v runs down the image, made orthonormal about the face normal."""
    e1, e2 = p[1] - p[0], p[2] - p[0]
    x1, x2 = t[1, 0] - t[0, 0], t[2, 0] - t[0, 0]
    y1, y2 = -(t[1, 1] - t[0, 1]), -(t[2, 1] - t[0, 1])
    det = x1 * y2 - x2 * y1
    if abs(det) < 1e-12:
        return None, None
    sdir = (e1 * y2 - e2 * y1) / det
    tdir = (e2 * x1 - e1 * x2) / det
    tan = sdir - n * np.dot(sdir, n)
    if np.linalg.norm(tan) < 1e-12:
        return None, None
    tan /= np.linalg.norm(tan)
    bit = np.cross(n, tan)
    if np.dot(bit, tdir) < 0:
        bit = -bit
    return tan, bit


def rasterize(objs, material, w, h):
    """Per texel: the model-space position, face normal, metres per texel, coverage count, and the
    index of its face, with each face's tangent and bitangent."""
    pos = np.zeros((h, w, 3), np.float32)
    nrm = np.zeros((h, w, 3), np.float32)
    mpp = np.zeros((h, w), np.float32)
    count = np.zeros((h, w), np.uint8)
    index = np.full((h, w), -1, np.int32)
    faces = []
    for path in objs:
        v, vt, tris = load_obj(path, material)
        for tri in tris:
            p = v[[a for a, _ in tri]]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            faces.append((np.linalg.norm(n), p, n, vt[[b for _, b in tri]].copy()))
    # Where faces share texels (a cable mapped across a wing), the largest face keeps them.
    faces.sort(key=lambda f: -f[0])
    frames = np.zeros((len(faces), 2, 3), np.float32)
    for k, (area, p, n, t) in enumerate(faces):
        if area == 0:
            continue
        n = n / area
        tan, bit = tangents(p, t, n)
        if tan is None:
            continue
        frames[k] = tan, bit
        t -= np.floor(t.min(axis=0))
        x = t[:, 0] * w
        y = (1.0 - t[:, 1]) * h
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-9:
            continue
        x0, x1 = int(np.floor(x.min())), int(np.ceil(x.max()))
        y0, y1 = int(np.floor(y.min())), int(np.ceil(y.max()))
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
        w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
        w2 = 1 - w0 - w1
        eps = -1.0 / max(1.0, np.ptp(x), np.ptp(y))
        inside = (w0 >= eps) & (w1 >= eps) & (w2 >= eps)
        if not inside.any():
            continue
        px = (gx[inside] - 0.5).astype(int) % w
        py = (gy[inside] - 0.5).astype(int) % h
        free = count[py, px] == 0
        wp = w0[inside, None] * p[0] + w1[inside, None] * p[1] + w2[inside, None] * p[2]
        pos[py[free], px[free]] = wp[free]
        nrm[py[free], px[free]] = n
        mpp[py[free], px[free]] = np.sqrt(0.5 * area / (0.5 * abs(d)))
        index[py[free], px[free]] = k
        count[py, px] = np.minimum(count[py, px].astype(int) + 1, 255)
    return pos, nrm, mpp, count, index, frames


def box(a, r):
    return ndimage.uniform_filter(a, 2 * r + 1, mode='wrap')


def guided(i, r, eps):
    """He et al.'s guided filter, guided by the image itself: smooths below eps, keeps edges."""
    mean = box(i, r)
    var = box(i * i, r) - mean * mean
    a = var / (var + eps)
    b = mean - a * mean
    return box(a, r) * i + box(b, r)


def luminance(rgb):
    return rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722


def grad(hgt):
    """Central differences, wrapping: d/dcolumn and d/drow."""
    gx = (np.roll(hgt, -1, axis=1) - np.roll(hgt, 1, axis=1)) * 0.5
    gy = (np.roll(hgt, -1, axis=0) - np.roll(hgt, 1, axis=0)) * 0.5
    return gx, gy


def detail(rgb, job):
    lum = luminance(rgb)
    hgt = np.zeros_like(lum)
    for r, eps, weight in job['detail_bands']:
        hgt += weight * (lum - guided(lum, r, eps))
    gx, gy = grad(hgt)
    # Fade what survives of strong colour steps: the edges of markings, roundels and crosses.
    soft = ndimage.gaussian_filter(rgb, (1.5, 1.5, 0), mode='wrap')
    edge = np.zeros_like(lum)
    for c in range(3):
        ex = ndimage.sobel(soft[..., c], axis=1, mode='wrap')
        ey = ndimage.sobel(soft[..., c], axis=0, mode='wrap')
        edge = np.maximum(edge, np.hypot(ex, ey) / 8.0)
    lo, hi = job.get('edge_fade', (0.02, 0.06))
    fade = np.clip((edge - lo) / (hi - lo), 0, 1)
    fade = ndimage.maximum_filter(fade, job.get('edge_grow', 7), mode='wrap')
    fade = ndimage.gaussian_filter(fade, 2.0, mode='wrap')
    keep = 1.0 - fade
    for x0, y0, x1, y1 in job.get('edge_exempt', []):
        h, w = lum.shape
        keep[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 1.0
    s = job['detail_strength']
    return gx * keep * s, gy * keep * s


def bump(d, half, soft):
    """A flat-topped bump of half-width `half`, rising smoothly over `soft` (metres; soft may vary
    per texel)."""
    x = np.clip((half + soft - np.abs(d)) / soft, 0, 1)
    return x * x * (3 - 2 * x)


def profile(P, rs, soft):
    """The height, in metres, of the rib set's surface at positions P (a dict of axis arrays)."""
    s = P[rs['span']]
    if rs.get('mirror'):
        s = np.abs(s)
    u = (s - rs.get('offset', 0.0)) / rs['spacing']
    d = (u - np.round(u)) * rs['spacing']                   # metres to the nearest rib
    hgt = bump(d, rs.get('tape', 0.018), soft) * rs.get('tape_height', 0.0012)
    hgt = hgt - (1 - np.cos(2 * np.pi * d / rs['spacing'])) * 0.5 * rs.get('sag', 0.004)
    if rs.get('stitch'):
        c = P[rs['chord']] / rs['stitch']
        dc = (c - np.round(c)) * rs['stitch']
        hgt = hgt + bump(d, 0.0025, soft) * bump(dc, 0.003, soft) * rs.get('stitch_height', 0.0008)
    return hgt


def ribs(pos, nrm, mpp, count, index, frames, job):
    """Slopes along each texel's tangent and bitangent, from the rib sets' height in metres. The
    height's gradient is taken in model space, by central differences of 0.5 mm along each axis,
    then projected on the texel's face's own tangent frame, so it is continuous across faces
    however the UVs are laid out."""
    h, w = count.shape
    sx = np.zeros((h, w), np.float32)
    sy = np.zeros((h, w), np.float32)
    used = np.zeros((h, w), bool)
    P = {'x': pos[..., 0], 'y': pos[..., 1], 'z': pos[..., 2]}
    N = {'x': nrm[..., 0], 'y': nrm[..., 1], 'z': nrm[..., 2]}
    axes = {'x': 0, 'y': 1, 'z': 2}
    eps = 0.0005
    for rs in job['ribs']:
        m = (count > 0) & (index >= 0)
        for axis, (lo, hi) in rs.get('range', {}).items():
            m &= (P[axis] >= lo) & (P[axis] <= hi)
        for axis, lo in rs.get('normal', {}).items():
            m &= np.abs(N[axis]) >= lo
        if 'where' in rs:
            m &= rs['where'](P, N)
        if not m.any():
            sys.exit('rib set %s selects no texels' % rs['name'])
        p = {a: P[a][m] for a in axes}
        # Soften edges to at least a texel and a half, so that they do not alias.
        soft = np.maximum(rs.get('tape_soft', 0.003), 1.5 * mpp[m])
        g = np.zeros((m.sum(), 3), np.float32)
        for a, k in axes.items():
            if a not in (rs['span'], rs.get('chord')):
                continue
            hi = dict(p); hi[a] = p[a] + eps
            lo = dict(p); lo[a] = p[a] - eps
            g[:, k] = (profile(hi, rs, soft) - profile(lo, rs, soft)) / (2 * eps)
        f = frames[index[m]]
        sx[m] = (g * f[:, 0]).sum(-1)
        sy[m] = (g * f[:, 1]).sum(-1)
        used |= m
    # Pad into the unused texels around them, from the nearest, as a bake dilates: so that a seam
    # inside an island, or mipmapping at its edge, does not break the ribs off.
    dist, (iy, ix) = ndimage.distance_transform_edt(~used, return_indices=True)
    pad = (count == 0) & (dist <= 8)
    sx[pad] = sx[iy[pad], ix[pad]]
    sy[pad] = sy[iy[pad], ix[pad]]
    k = job.get('rib_exaggeration', 1.0)
    return sx * k, sy * k


def run(name):
    job = jobs.JOBS[name]
    img = Image.open(job['diffuse'])
    img.load()
    rgb = np.asarray(img.convert('RGB')).astype(np.float32) / 255.0
    h, w = rgb.shape[:2]
    if job.get('mask', True):
        pos, nrm, mpp, count, index, frames = rasterize(job['objs'], job['material'], w, h)
        covered = count > 0
        print('%s: %dx%d, %.1f%% of texels used' % (name, w, h, 100 * covered.mean()))
    else:
        # A tiling material texture: all of it is the surface.
        pos, nrm, mpp, index, frames = None, None, None, None, None
        count = np.ones((h, w), np.uint8)
        covered = count > 0
        print('%s: %dx%d, tiling' % (name, w, h))
    gx, gy = detail(rgb, job) if job.get('detail_strength') else (0.0, 0.0)
    for x0, y0, x1, y1 in job.get('flat', []):
        if isinstance(gx, np.ndarray):
            gx[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 0
            gy[int(y0 * h):int(y1 * h), int(x0 * w):int(x1 * w)] = 0
    rx, ry = ribs(pos, nrm, mpp, count, index, frames, job) if job.get('ribs') else (0.0, 0.0)
    if job.get('mask', True):
        # Confine relief to used texels, faded in from their edges so UV seams stay flat.
        mask = ndimage.binary_erosion(covered, iterations=job.get('erode', 3))
        mask = ndimage.gaussian_filter(mask.astype(np.float32), 1.5, mode='wrap')
    else:
        mask = 1.0
    sx = gx * mask + rx
    sy = gy * mask + ry
    limit = job.get('max_slope', 0.6)
    mag = np.hypot(sx, sy)
    over = mag > limit
    sx = np.where(over, sx / np.maximum(mag, 1e-9) * limit, sx)
    sy = np.where(over, sy / np.maximum(mag, 1e-9) * limit, sy)
    n = np.stack([-sx, -sy, np.ones_like(sx)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    out = np.clip(np.round((n * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)
    Image.fromarray(out, 'RGB').save(job['out'], optimize=True)
    tilt = np.degrees(np.arccos(n[..., 2][covered]))
    print('  -> %s, tilt over used texels: mean %.2f, p99 %.2f, max %.1f degrees' % (
        job['out'], tilt.mean(), np.percentile(tilt, 99), tilt.max()))


if __name__ == '__main__':
    for arg in _args:
        run(arg)
