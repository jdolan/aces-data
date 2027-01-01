#!/usr/bin/env python3
"""Make aces' hedge, a laurel, from Nobiax's HedgeLongRound (CC0; see models/mapobjects/hedge/SOURCES.md).

The model stands upright like an egg, 28 x 39 x 28 units: a closed core textured with painted leaves, and sprigs of leaves
standing out of it, each a single quad whose UVs sit in the atlas's top right corner. This script lays it on its side, the
long axis along X, scaled so that it is 1.4 m high and about 2 m long, its foot flat on y = 0, the sprigs that end up under
the ground deleted: hedge1.obj. hedge2 and hedge3 are the same model turned 120 and 240 degrees about its long axis. The
lod versions, hedgeN-lod.obj, are the core and the few dozen sprigs that stand out most. One material for all six.

Usage: python3 -I scripts/aces/laurel.py [SRC DIR] [target/aces]
SRC DIR holds HedgeLongRound.obj, diffuse.tga and normal.tga (default ~/Coding/aces-sources/hedges/free-hedges/x/LongRound).

The source's leaves are each a face to either side: run onesided.py on what this writes.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageEnhance

SCALE = 0.05
UP_HEIGHT = 2.3          # upright: metres, the sprigs' tips included
STRETCH = 1.2            # upright: taller than the artist's egg, so that 2.2 m stands above the ground at 1.7 m wide
SINK = 0.3               # upright: how far the egg's narrow foot is sunk, below its lowest core point's height above ground
FAR_SPRIGS = 40
FAR_WIDEN = 1.3          # the far core, sideways only, to where the sprigs' leaves reach
TARGET = (76, 95, 41)      # the bushes' summer green
PULL = 2.0 / 3.0


def load(path):
    v, vt, vn, faces = [], [], [], []
    for line in open(path):
        w = line.split()
        if not w:
            continue
        if w[0] == 'v': v.append([float(x) for x in w[1:4]])
        elif w[0] == 'vt': vt.append([float(x) for x in w[1:3]])
        elif w[0] == 'vn': vn.append([float(x) for x in w[1:4]])
        elif w[0] == 'f': faces.append([tuple(int(q) - 1 for q in c.split('/')) for c in w[1:]])
    return np.array(v), np.array(vt), np.array(vn), faces


def is_sprig(face, vt):
    uv = np.array([vt[c[1]] for c in face])
    return uv[:, 0].min() > 0.5 and uv[:, 1].min() > 0.5


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def write(path, tris, V, VT, VN, mat, note):
    """tris: list of 3 corners (vi, ti, ni) in the source's numbering; only what they use is written."""
    vs, ts, ns = {}, {}, {}
    for tri in tris:
        for vi, ti, ni in tri:
            vs.setdefault(vi, len(vs) + 1); ts.setdefault(ti, len(ts) + 1); ns.setdefault(ni, len(ns) + 1)
    lines = ['# ' + note]
    lines += ['v %.5f %.5f %.5f' % tuple(V[i]) for i in vs]
    lines += ['vt %.5f %.5f' % tuple(VT[i]) for i in ts]
    lines += ['vn %.5f %.5f %.5f' % tuple(VN[i]) for i in ns]
    lines.append('usemtl ' + mat)
    for tri in tris:
        lines.append('f ' + ' '.join('%d/%d/%d' % (vs[a], ts[b], ns[c]) for a, b, c in tri))
    with open(path, 'w') as fp:
        fp.write('\n'.join(lines) + '\n')


def make_models(src, out, upright=True):
    v, vt, vn, faces = load(os.path.join(src, 'HedgeLongRound.obj'))
    # a rotation, not a reflection: x -> -y, y -> x along the length, z stays
    if upright:
        base = np.eye(3)
        centre = 0.0
        scale = UP_HEIGHT / (v[:, 1].max() - v[:, 1].min())
    else:
        base = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], float)
        centre = (v[:, 1].min() + v[:, 1].max()) / 2
        scale = SCALE
    P = (v - np.array([0, centre, 0])) @ base.T * scale
    if upright:
        P[:, 1] *= STRETCH
    core = [f for f in faces if not is_sprig(f, vt)]
    sprig = [f for f in faces if is_sprig(f, vt)]
    corev = sorted({c[0] for f in core for c in f})
    counts = {}
    for k, ang in enumerate((0, 120, 240), 1):
        R = rot_y(math.radians(ang)) if upright else rot_x(math.radians(ang))
        V = P @ R.T
        V[:, 1] -= V[corev, 1].min() - (0.0 if not upright else -SINK)   # side: core's lowest point on the ground; upright: sunk
        N = vn @ base.T @ R.T
        keep = [f for f in sprig if np.mean([V[c[0], 1] for c in f]) > 0.02]
        # outwardness: how far a sprig's middle stands from the axis, against the core's radius there
        cy = V[corev, 1].mean()
        def radial(p):
            return np.hypot(p[0], p[2]) if upright else np.hypot(p[1] - cy, p[2])
        def along(p):
            return p[1] if upright else p[0]
        def outward(f):
            m = np.mean([V[c[0]] for c in f], axis=0)
            near = [i for i in corev if abs(along(V[i]) - along(m)) < 0.12]
            rc = max(radial(V[i]) for i in near) if near else 0.7
            return radial(m) / max(rc, 0.15)
        # the near model is the lod model's own core, the same vertices, with the sprigs where they stood on the artist's
        # core, so that they are half sunk in the wider one; those that end up wholly inside it are deleted
        Vn = V.copy()
        keep_near = keep
        if upright:
            Vn[corev, 0] *= FAR_WIDEN
            Vn[corev, 2] *= FAR_WIDEN
            def inside(f):
                for c in f:
                    p = V[c[0]]
                    near = [i for i in corev if abs(V[i, 1] - p[1]) < 0.12]
                    rc = max(np.hypot(Vn[i, 0], Vn[i, 2]) for i in near) if near else 0.0
                    if np.hypot(p[0], p[2]) >= rc * 0.97:
                        return False
                return True
            keep_near = [f for f in keep if not inside(f)]
        far = sorted(keep, key=outward, reverse=True)[:FAR_SPRIGS]
        def tris(fs):
            t = []
            for f in fs:
                for i in range(1, len(f) - 1):
                    t.append([f[0], f[i], f[i + 1]])
            return t
        mat = 'mapobjects/hedge/hedge1/hedge1'
        write(os.path.join(out, 'hedge%d.obj' % k), tris(core + keep_near), Vn if upright else V, vt, N, mat,
              'a laurel hedge, 2 m long, from Nobiax HedgeLongRound, by scripts/aces/laurel.py')
        Vf = V.copy()
        if upright:
            Vf[:, [0, 2]] *= FAR_WIDEN               # the bare core is thinner than the hedge with its sprigs
        write(os.path.join(out, 'hedge%d-lod.obj' % k), tris(core + far), Vf, vt, N, mat,
              'the same, its core and its most prominent sprigs')
        counts['hedge%d' % k] = (len(tris(core + keep_near)), len(tris(core + far)))
        print('hedge%d: %d triangles, far %d; size x %.2f y %.2f..%.2f z %.2f' % (
            k, counts['hedge%d' % k][0], counts['hedge%d' % k][1], np.ptp(V[:, 0]), V[:, 1].min(), V[:, 1].max(), np.ptp(V[:, 2])))
    return counts


def make_maps(src, out):
    d = Image.open(os.path.join(src, 'diffuse.tga')).convert('RGBA')
    rgb = ImageEnhance.Color(d.convert('RGB')).enhance(0.8)
    a = np.asarray(rgb).astype(np.float32)
    m = (np.asarray(d)[..., 3] > 128) & (a.mean(axis=2) > 28)
    mean = a[m].mean(axis=0)
    gain = (np.array(TARGET, np.float32) / mean) ** PULL
    print('leaf mean', mean.round(), 'gain', gain.round(2))
    a = np.clip(a * gain, 0, 255)
    diffuse = Image.fromarray(a.astype(np.uint8)).convert('RGBA')
    diffuse.putalpha(d.split()[3])
    diffuse.save(os.path.join(out, 'hedge1.png'), optimize=True)
    n = Image.open(os.path.join(src, 'normal.tga')).convert('RGB')
    n.putalpha(255)
    n.save(os.path.join(out, 'hedge1_norm.png'), optimize=True)
    lum = np.asarray(diffuse.convert('L')).astype(np.float32) / 255
    gloss = (70 + 150 * np.clip(lum * 3, 0, 1)).astype(np.uint8)
    # its reflectance: 40 of 255 times 0.3, with the exponent that the gloss and a specularity of 0.2 give
    shine = np.round(40 * 0.3 * (8 / ((1 + 0.2 * gloss / 255) ** 4 + 2)) ** (1 / 2.2)).astype(np.uint8)
    spec = np.dstack([shine, shine, shine, gloss])
    Image.fromarray(spec, 'RGBA').save(os.path.join(out, 'hedge1_spec.png'), optimize=True)
    with open(os.path.join(out, 'hedge1.mat'), 'w') as f:
        f.write('{\n\tdiffusemap mapobjects/hedge/hedge1/hedge1\n\troughness 0.6\n\tspecularity 0.2\n'
                '\tsurface "alpha_test"\n\talpha_test 0.5\n}\n')


def noise(shape, sigma, seed):
    from PIL import ImageFilter
    r = np.random.RandomState(seed)
    a = np.asarray(Image.fromarray((r.rand(*shape) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sigma))).astype(np.float32)
    o = a.ravel().argsort().argsort().reshape(a.shape)
    return o / float(a.size - 1)


def make_seasons(out):
    """A laurel is evergreen: autumn is a duller, yellower green with a few leaves gone yellow and russet, spring is fresher
    and lighter with new leaves, winter is close to summer, darker, with a dusting of snow on the lit leaves."""
    d = Image.open(os.path.join(out, 'hedge1.png')).convert('RGBA')
    alpha = d.split()[3]
    hsv = np.asarray(d.convert('RGB').convert('HSV')).astype(np.float32)
    h, s, v = hsv[..., 0] / 255, hsv[..., 1] / 255, hsv[..., 2] / 255
    lum = np.asarray(d.convert('L')).astype(np.float32) / 255

    def save(name, h, s, v):
        rgb = Image.fromarray(np.dstack([np.clip(h, 0, 1) * 255, np.clip(s, 0, 1) * 255, np.clip(v, 0, 1) * 255]).astype(np.uint8), 'HSV').convert('RGB')
        img = rgb.convert('RGBA')
        img.putalpha(alpha)
        img.save(os.path.join(out, name), optimize=True)

    # autumn: yellower, duller, darker; patches of leaves turned yellow-brown
    patch = np.clip((noise(h.shape, 14, 5) - 0.78) / 0.06, 0, 1) * np.clip(lum * 3, 0, 1)
    ha = h + (0.25 - h) * 0.25 * (1 - patch) + (0.12 - h) * 0.85 * patch
    save('hedge1-autumn.png', ha, s * (0.85 + 0.1 * patch), v * (0.92 + 0.25 * patch))
    # spring: fresher, lighter, yellower new leaves among the old
    fresh = np.clip((noise(h.shape, 9, 6) - 0.45) / 0.3, 0, 1)
    hs = h + (0.21 - h) * (0.25 + 0.45 * fresh)
    save('hedge1-spring.png', hs, s * (0.95 + 0.05 * fresh), np.clip(v * (1.12 + 0.3 * fresh), 0, 1))
    # winter: darker and greyer, the lit leaves under a dusting of snow
    snow = np.clip((noise(h.shape, 5, 7) - 0.84) / 0.08, 0, 1) * np.clip((lum - 0.12) * 6, 0, 1)
    img = Image.fromarray(np.dstack([np.clip(h, 0, 1) * 255, np.clip(s * 0.75, 0, 1) * 255, np.clip(v * 0.82, 0, 1) * 255]).astype(np.uint8), 'HSV').convert('RGB')
    a = np.asarray(img).astype(np.float32)
    white = np.array([232, 238, 246], np.float32) * (0.75 + 0.25 * np.clip(lum * 4, 0, 1))[..., None]
    a = a * (1 - snow[..., None]) + white * snow[..., None]
    w = Image.fromarray(a.astype(np.uint8)).convert('RGBA')
    w.putalpha(alpha)
    w.save(os.path.join(out, 'hedge1-winter.png'), optimize=True)


if __name__ == '__main__':
    src = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else '~/Coding/aces-sources/hedges/free-hedges/x/LongRound')
    target = sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith('--') else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces')
    out = os.path.join(target, 'models', 'mapobjects', 'hedge', 'hedge1')
    os.makedirs(out, exist_ok=True)
    make_models(src, out, upright='--side' not in sys.argv)
    if '--side' not in sys.argv:
        make_maps(src, out)
        make_seasons(out)
