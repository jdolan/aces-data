"""Quick software renders of an aces OBJ, to check a conversion: orthographic side, top and front
views, and optionally a perspective view from an eye. Faces take their texture's colour at their
UV centroid, lit by a fixed sun, z-buffered.

Usage: render.py DIR NAME OUT [--eye X,Y,Z] [--look PITCH_DEG] [--fov DEG] [--prop]
Game axes: x nose, y left, z up (the OBJ is written v X Z Y).
"""
import argparse, os
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('dir'); ap.add_argument('name'); ap.add_argument('out')
ap.add_argument('--eye'); ap.add_argument('--look', type=float, default=-8.0)
ap.add_argument('--yaw', type=float, default=0.0)
ap.add_argument('--fov', type=float, default=90.0)
ap.add_argument('--prop', default='')
ap.add_argument('--size', type=int, default=700)
ap.add_argument('--box', help='x0,y0,z0,x1,y1,z1: draw only faces centred inside')
ap.add_argument('--mats', action='store_true', help='print the materials of the faces drawn')
args = ap.parse_args()


def load(path, offset=(0, 0, 0)):
    v, vt, tris, mats, cur = [], [], [], [], None
    for line in open(path):
        if line.startswith('v '):
            a, b, c = (float(x) for x in line.split()[1:4])
            v.append((a + offset[0], c + offset[1], b + offset[2]))     # game (x, y, z)
        elif line.startswith('vt '):
            p = line.split(); vt.append((float(p[1]), float(p[2])))
        elif line.startswith('usemtl '):
            cur = line.split()[1].rsplit('/', 1)[-1]
        elif line.startswith('f '):
            idx = [tuple(int(t) - 1 for t in tok.split('/')[:2]) for tok in line.split()[1:4]]
            tris.append(idx); mats.append(cur)
    return np.array(v), np.array(vt), tris, mats


V, VT, T, MT = load(os.path.join(args.dir, args.name + '.obj'))
for spec in filter(None, args.prop.split(';')):
    f, at = spec.split('@')
    off = tuple(float(x) for x in at.split(','))
    v2, vt2, t2, m2 = load(os.path.join(args.dir, f), off)
    T += [[(a + len(V), b + len(VT)) for a, b in tri] for tri in t2]
    MT += m2
    V = np.vstack([V, v2]); VT = np.vstack([VT, vt2])

images = {}
cols = np.zeros((len(T), 3))
for k, (tri, m) in enumerate(zip(T, MT)):
    if m not in images:
        p = os.path.join(args.dir, m + '.png')
        images[m] = np.asarray(Image.open(p).convert('RGB')).astype(float) / 255 if os.path.exists(p) else None
    im = images[m]
    if im is None:
        cols[k] = (1, 0, 1); continue
    uv = VT[[b for a, b in tri]].mean(axis=0)
    h, w = im.shape[:2]
    x = int((uv[0] % 1) * w) % w; y = int((1 - uv[1] % 1) * h) % h
    cols[k] = im[y, x]
P = V[[[a for a, b in tri] for tri in T]]                               # (n, 3, 3)
if args.box:
    b = np.array([float(x) for x in args.box.split(',')])
    cen = P.mean(axis=1)
    keep = np.all((cen >= b[:3]) & (cen <= b[3:]), axis=1)
    P, cols = P[keep], cols[keep]
    MT = [m for m, k in zip(MT, keep) if k]
    if args.mats:
        import collections
        print(collections.Counter(MT).most_common())
N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)
sun = np.array([0.4, 0.5, 0.75]); sun /= np.linalg.norm(sun)
shade = 0.35 + 0.65 * np.abs(N @ sun)
cols = np.clip(cols * shade[:, None], 0, 1)


def raster(xy, depth, size, cull=None):
    """xy: (n,3,2) pixel coords, depth: (n,3), nearer = smaller."""
    img = np.full((size, size, 3), 0.85); zb = np.full((size, size), np.inf)
    for k in np.argsort(-depth.mean(axis=1)):
        x, y, z = xy[k, :, 0], xy[k, :, 1], depth[k]
        if not np.all(np.isfinite(z)):
            continue
        x0, x1 = max(int(x.min()), 0), min(int(x.max()) + 1, size - 1)
        y0, y1 = max(int(y.min()), 0), min(int(y.max()) + 1, size - 1)
        if x0 > x1 or y0 > y1:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(d) < 1e-9:
            continue
        w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
        w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
        w2 = 1 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        zz = w0 * z[0] + w1 * z[1] + w2 * z[2]
        sub = zb[y0:y1 + 1, x0:x1 + 1]
        upd = inside & (zz < sub)
        sub[upd] = zz[upd]
        img[y0:y1 + 1, x0:x1 + 1][upd] = cols[k]
    return img


S = args.size
lo, hi = V.min(axis=0), V.max(axis=0)
if args.box:
    lo, hi = b[:3], b[3:]
ext = (hi - lo).max() * 1.05
c = (lo + hi) / 2
views = []
# side from the left (+y): screen x = -x? show nose to the right: screen x = x, screen y = -z
for (ax, ay, sx, sy, dz) in [(0, 2, 1, -1, -1), (0, 1, 1, -1, 2), (1, 2, -1, -1, 0)]:
    xy = np.stack([(P[..., ax] - c[ax]) * sx / ext * S + S / 2, (P[..., ay] - c[ay]) * sy / ext * S + S / 2], -1)
    if dz == -1:
        depth = -P[..., 1]                                              # seen from +y
    elif dz == 2:
        depth = -P[..., 2]                                              # seen from above
    else:
        depth = -P[..., 0]                                              # seen from the front
    views.append(raster(xy, depth, S))
out = np.concatenate(views, axis=1)
if args.eye:
    e = np.array([float(x) for x in args.eye.split(',')])
    pitch, yaw = np.radians(args.look), np.radians(args.yaw)
    fwd = np.array([np.cos(pitch) * np.cos(yaw), np.cos(pitch) * np.sin(yaw), np.sin(pitch)])
    left = np.array([-np.sin(yaw), np.cos(yaw), 0.0])
    up = np.cross(fwd, left)
    q = P - e
    zc = q @ fwd; xc = -(q @ left); yc = q @ up
    f = S / 2 / np.tan(np.radians(args.fov) / 2)
    ok = np.all(zc > 0.02, axis=1)
    xy = np.stack([xc / np.maximum(zc, 1e-3) * f + S / 2, -yc / np.maximum(zc, 1e-3) * f + S / 2], -1)
    depth = np.where(ok[:, None], zc, np.inf)
    persp = raster(xy, depth, S)
    out = np.concatenate([out, persp], axis=1)
Image.fromarray((out * 255).astype(np.uint8)).save(args.out)
print('bounds', lo.round(3), hi.round(3))
