"""An offline textured picture of the assembled aircraft: the merged OBJ (merged.py), every pixel sampling its texture by the UVs, perspective-correct,
z-buffered, lit by a sun behind the camera and the vertex normals. One view a picture.

    textured.py FOLDER OUT.png EYE_X,EYE_Y,EYE_Z [--size N] [--fov DEG] [--at X,Y,Z]      FOLDER is an import's (the merge is made beside it)
"""
import os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))


def load(folder, name):
    v, vt, vn, tris = [], [], [], []
    mat = None
    for line in open(os.path.join(folder, name + '.obj')):
        w = line.split()
        if not w:
            continue
        if w[0] == 'v':
            a, b, c = (float(x) for x in w[1:4]); v.append((a, c, b))
        elif w[0] == 'vt':
            vt.append((float(w[1]), float(w[2])))
        elif w[0] == 'vn':
            a, b, c = (float(x) for x in w[1:4]); vn.append((a, c, b))
        elif w[0] == 'usemtl':
            mat = w[1].rsplit('/', 1)[-1]
        elif w[0] == 'f':
            c = [tuple(int(t) - 1 if t else 0 for t in x.split('/')) for x in w[1:4]]
            tris.append((mat, c))
    return np.array(v), np.array(vt), np.array(vn), tris


def render(folder, name, eye, at, size=1400, fov=45.0, out='out.png'):
    v, vt, vn, tris = load(folder, name)
    tex = {}
    for m in {m for m, _ in tris}:
        p = os.path.join(folder, m + '.png')
        tex[m] = np.asarray(Image.open(p).convert('RGB')).astype(np.float32) / 255 if os.path.exists(p) else None
    eye, at = np.array(eye, float), np.array(at, float)
    fwd = at - eye; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 0, 1.0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    f = size / 2 / np.tan(np.radians(fov) / 2)
    q = v - eye
    zc = q @ fwd
    sx = (q @ right) / np.maximum(zc, 1e-3) * f + size / 2
    sy = -(q @ up) / np.maximum(zc, 1e-3) * f + size / 2
    sun = -fwd + 0.35 * up + 0.2 * right; sun /= np.linalg.norm(sun)
    img = np.full((size, size, 3), 0.86, np.float32)
    zb = np.full((size, size), np.inf)
    for m, corners in tris:
        i = [c[0] for c in corners]
        if np.any(zc[i] < 0.05):
            continue
        xs, ys, zs = sx[i], sy[i], zc[i]
        x0, x1 = int(max(np.floor(xs.min()), 0)), int(min(np.ceil(xs.max()), size - 1))
        y0, y1 = int(max(np.floor(ys.min()), 0)), int(min(np.ceil(ys.max()), size - 1))
        if x1 < x0 or y1 < y0:
            continue
        d = (xs[1] - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (ys[1] - ys[0])
        if abs(d) < 1e-9:
            continue
        gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        l1 = ((gx - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (gy - ys[0])) / d
        l2 = ((xs[1] - xs[0]) * (gy - ys[0]) - (gx - xs[0]) * (ys[1] - ys[0])) / d
        l0 = 1 - l1 - l2
        inside = (l0 >= -1e-4) & (l1 >= -1e-4) & (l2 >= -1e-4)
        if not inside.any():
            continue
        iw = np.stack([l0 / zs[0], l1 / zs[1], l2 / zs[2]])
        z = 1 / (iw.sum(axis=0))
        b = iw * z                                                  # perspective-correct barycentrics
        sub_y, sub_x = np.nonzero(inside)
        yy, xx = sub_y + y0, sub_x + x0
        zz = z[sub_y, sub_x]
        keep = zz < zb[yy, xx]
        if not keep.any():
            continue
        yy, xx, zz = yy[keep], xx[keep], zz[keep]
        bb = b[:, sub_y[keep], sub_x[keep]]
        uv = sum(bb[k][:, None] * vt[corners[k][1]] for k in range(3))
        nrm = sum(bb[k][:, None] * vn[corners[k][2]] for k in range(3))
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
        facing = nrm @ (eye - v[i[0]])
        shade = 0.45 + 0.55 * np.abs(nrm @ sun)
        t = tex.get(m)
        if t is None:
            col = np.full((len(xx), 3), 0.6, np.float32)
        else:
            h, w = t.shape[:2]
            u = np.mod(uv[:, 0], 1.0) * (w - 1)
            vv = np.mod(1 - uv[:, 1], 1.0) * (h - 1)
            x0i, y0i = np.floor(u).astype(int), np.floor(vv).astype(int)
            x1i, y1i = np.minimum(x0i + 1, w - 1), np.minimum(y0i + 1, h - 1)
            fx, fy = (u - x0i)[:, None], (vv - y0i)[:, None]
            col = (t[y0i, x0i] * (1 - fx) * (1 - fy) + t[y0i, x1i] * fx * (1 - fy) + t[y1i, x0i] * (1 - fx) * fy + t[y1i, x1i] * fx * fy)
        img[yy, xx] = np.clip(col * shade[:, None], 0, 1)
        zb[yy, xx] = zz
    Image.fromarray((img * 255).astype(np.uint8)).save(out)
    return out


def main(argv):
    if len(argv) < 3:
        print(__doc__); return 2
    folder, out, eye = argv[0], argv[1], [float(x) for x in argv[2].split(',')]
    opts = dict(zip(argv[3::2], argv[4::2]))
    at = [float(x) for x in opts.get('--at', '0,0,0.3').split(',')]
    from importer import merged
    dest, name = merged.merge(os.path.abspath(folder), os.path.abspath(folder).rstrip('/') + '.merged')
    print(render(dest, name, eye, at, int(opts.get('--size', 1400)), float(opts.get('--fov', 45)), out))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
