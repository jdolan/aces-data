"""Rasterize an OBJ's faces for one material into its texture's UV space.

Writes an .npz with, per texel: world position (pos), geometric face normal (nrm), the number of
faces covering it (count), and the index of the last face drawn (face), plus a preview PNG coloured
by face normal. Usage: uvraster.py OBJ MATERIAL SIZE OUT_PREFIX [OBJ ...]
"""
import sys
import numpy as np
from PIL import Image


def load(path, material):
    v, vt, tris = [], [], []
    cur = None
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
                idx = []
                for tok in line.split()[1:]:
                    parts = tok.split('/')
                    idx.append((int(parts[0]) - 1, int(parts[1]) - 1))
                for i in range(1, len(idx) - 1):
                    tris.append((idx[0], idx[i], idx[i + 1]))
    return np.array(v), np.array(vt), tris


def main():
    size, prefix = int(sys.argv[3]), sys.argv[4]
    material = sys.argv[2]
    pos = np.zeros((size, size, 3), np.float32)
    nrm = np.zeros((size, size, 3), np.float32)
    count = np.zeros((size, size), np.int32)
    face = np.full((size, size), -1, np.int32)
    fid = 0
    for path in [sys.argv[1]] + sys.argv[5:]:
        v, vt, tris = load(path, material)
        for tri in tris:
            p = v[[a for a, _ in tri]]
            t = vt[[b for _, b in tri]].copy()
            n = np.cross(p[1] - p[0], p[2] - p[0])
            ln = np.linalg.norm(n)
            if ln == 0:
                fid += 1
                continue
            n /= ln
            # OBJ v is up; image rows go down. Wrap tiled coordinates by the triangle's floor.
            t -= np.floor(t.min(axis=0))
            x = t[:, 0] * size
            y = (1.0 - t[:, 1]) * size
            x0, x1 = int(np.floor(x.min())), int(np.ceil(x.max()))
            y0, y1 = int(np.floor(y.min())), int(np.ceil(y.max()))
            xs = np.arange(x0, x1 + 1) + 0.5
            ys = np.arange(y0, y1 + 1) + 0.5
            gx, gy = np.meshgrid(xs, ys)
            d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(d) < 1e-12:
                fid += 1
                continue
            w0 = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / d
            w1 = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / d
            w2 = 1 - w0 - w1
            eps = -0.5 / max(1.0, np.ptp(x), np.ptp(y))
            inside = (w0 >= eps) & (w1 >= eps) & (w2 >= eps)
            if not inside.any():
                fid += 1
                continue
            px = (gx[inside] - 0.5).astype(int) % size
            py = (gy[inside] - 0.5).astype(int) % size
            wp = w0[inside, None] * p[0] + w1[inside, None] * p[1] + w2[inside, None] * p[2]
            pos[py, px] = wp
            nrm[py, px] = n
            count[py, px] += 1
            face[py, px] = fid
            fid += 1
    np.savez_compressed(prefix + '.npz', pos=pos, nrm=nrm, count=count, face=face)
    img = np.where(count[..., None] > 0, (nrm * 0.5 + 0.5) * 255, 0).astype(np.uint8)
    Image.fromarray(img).save(prefix + '_nrm.png')
    ov = np.clip(count, 0, 3) * 85
    Image.fromarray(ov.astype(np.uint8)).save(prefix + '_count.png')
    print(prefix, 'faces', fid, 'covered', (count > 0).mean(), 'overlapped', (count > 1).mean())


main()
