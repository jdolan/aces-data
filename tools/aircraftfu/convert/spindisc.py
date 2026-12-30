"""Replaces a propeller "disc" made of wedges, which FlightGear spins to look round, with the round
disc a spinning eye sees: its texture and coverage averaged around each radius (colour weighted by
alpha), as a radially symmetric texture on a flat, two-sided fan at the wedges' plane and radius.

Usage: spindisc.py DIR OBJ   (rewrites DIR/OBJ and the PNG of its material, from disc.py's output)
OBJ files hold `v X Z Y` in game axes (x nose, y left, z up); faces are counter-clockwise seen from
their normal's side in the file's own axes, as ac2obj.py writes them.
"""
import sys
import numpy as np
from PIL import Image

SEGMENTS, RADII, ANGLES, SIZE = 48, 96, 1440, 128


def main():
    d, obj = sys.argv[1], sys.argv[2]
    v, vt, faces, header, mat = [], [], [], None, None
    for line in open('%s/%s' % (d, obj)):
        if line.startswith('#') and header is None:
            header = line.rstrip('\n')
        elif line.startswith('v '):
            a, b, c = (float(x) for x in line.split()[1:4])
            v.append((a, c, b))                                     # game x, y, z
        elif line.startswith('vt '):
            vt.append([float(x) for x in line.split()[1:3]])
        elif line.startswith('usemtl '):
            mat = line.split()[1]
        elif line.startswith('f '):
            faces.append([[int(i) - 1 for i in t.split('/')] for t in line.split()[1:4]])
    v, vt = np.array(v), np.array(vt)
    name = mat.rsplit('/', 1)[-1]
    tex = np.asarray(Image.open('%s/%s.png' % (d, name)).convert('RGBA')).astype(np.float64) / 255
    th, tw = tex.shape[:2]

    # One facing of each two-sided pair: in the propeller's plane they cover the same texels.
    seen, front = set(), []
    for f in faces:
        key = frozenset(a for a, b, c in f)
        if key not in seen:
            seen.add(key)
            front.append(f)

    radius = np.hypot(v[:, 1], v[:, 2]).max()
    plane = v[:, 0].mean()
    r = (np.arange(RADII) + 0.5) / RADII * radius
    t = np.arange(ANGLES) / ANGLES * 2 * np.pi
    R, T = np.meshgrid(r, t, indexing='ij')
    py, pz = R * np.cos(T), R * np.sin(T)
    rgba = np.zeros(R.shape + (4,))
    for f in front:
        p = v[[a for a, b, c in f]][:, 1:]
        uv = vt[[b for a, b, c in f]]
        dd = (p[1, 1] - p[2, 1]) * (p[0, 0] - p[2, 0]) + (p[2, 0] - p[1, 0]) * (p[0, 1] - p[2, 1])
        if abs(dd) < 1e-12:
            continue
        w0 = ((p[1, 1] - p[2, 1]) * (py - p[2, 0]) + (p[2, 0] - p[1, 0]) * (pz - p[2, 1])) / dd
        w1 = ((p[2, 1] - p[0, 1]) * (py - p[2, 0]) + (p[0, 0] - p[2, 0]) * (pz - p[2, 1])) / dd
        w2 = 1 - w0 - w1
        inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
        u = w0 * uv[0, 0] + w1 * uv[1, 0] + w2 * uv[2, 0]
        q = w0 * uv[0, 1] + w1 * uv[1, 1] + w2 * uv[2, 1]
        tx = np.clip((u * tw).astype(int), 0, tw - 1)
        ty = np.clip(((1 - q) * th).astype(int), 0, th - 1)
        rgba[inside] = tex[ty[inside], tx[inside]]
    alpha = rgba[..., 3].mean(axis=1)                                # coverage times opacity
    premul = (rgba[..., :3] * rgba[..., 3:]).sum(axis=1)
    weight = rgba[..., 3].sum(axis=1)
    colour = np.where(weight[:, None] > 0, premul / np.maximum(weight[:, None], 1e-9), 0.5)

    # The texture: the profile around its centre, its rim at the image's edge.
    yy, xx = np.mgrid[0:SIZE, 0:SIZE] + 0.5
    rr = np.hypot(xx - SIZE / 2, yy - SIZE / 2) / (SIZE / 2) * radius
    a = np.interp(rr, r, alpha, right=0.0)
    c = np.stack([np.interp(rr, r, colour[:, k]) for k in range(3)], axis=-1)
    img = np.dstack([c, a])
    Image.fromarray(np.clip(np.round(img * 255), 0, 255).astype(np.uint8), 'RGBA').save(
        '%s/%s.png' % (d, name), optimize=True)

    # The fan, in the file's axes (game x, z, y), both facings.
    ring = [(plane, radius * np.cos(k * 2 * np.pi / SEGMENTS), radius * np.sin(k * 2 * np.pi / SEGMENTS))
            for k in range(SEGMENTS)]
    pts = [(plane, 0.0, 0.0)] + ring                                 # game x, y, z
    fv = [(p[0], p[2], p[1]) for p in pts]                           # file x, y, z
    uvs = [(0.5 + p[1] / (2 * radius), 0.5 + p[2] / (2 * radius)) for p in pts]
    tris = []
    for k in range(SEGMENTS):
        a_, b_ = 1 + k, 1 + (k + 1) % SEGMENTS
        tris.append((0, a_, b_))
        tris.append((0, b_, a_))
    out = [header or '# %s: propeller disc' % obj,
           '# round: the wedges FlightGear spins, averaged around each radius, by spindisc.py']
    out += ['v %.5f %.5f %.5f' % p for p in fv]
    out += ['vt %.5f %.5f' % uv for uv in uvs]
    normals, lines = [], []
    for tri in tris:
        p0, p1, p2 = (np.array(fv[i]) for i in tri)
        n = np.cross(p1 - p0, p2 - p0)
        n /= np.linalg.norm(n)
        key = tuple(np.round(n, 5))
        if key not in normals:
            normals.append(key)
        ni = normals.index(key) + 1
        lines.append('f ' + ' '.join('%d/%d/%d' % (i + 1, i + 1, ni) for i in tri))
    out += ['vn %.5f %.5f %.5f' % n for n in normals]
    out.append('usemtl ' + mat)
    out += lines
    open('%s/%s' % (d, obj), 'w').write('\n'.join(out) + '\n')
    print('%s: round, radius %.3f, plane x %.3f, %d triangles; texture %s %dx%d, alpha at 0.25/0.5/0.75/0.95 R: %s' % (
        obj, radius, plane, len(tris), name, SIZE, SIZE,
        ' '.join('%.2f' % np.interp(f * radius, r, alpha) for f in (0.25, 0.5, 0.75, 0.95))))


main()
