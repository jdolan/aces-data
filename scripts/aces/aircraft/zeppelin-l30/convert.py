#!/usr/bin/env python3
"""
Zeppelin L 30's model, from Rasmus.Eist's "Zeppelin" (Sketchfab, CC BY 4.0): its hull and fins,
without its ground and trees, in aces's axes (x toward the nose, y to the left, z up), scaled to
the L 30's 198 m by 23.9 m, painted for a night raid; four gondolas of boxes and cylinders,
and the propeller of its Lorenzen six.

Usage: convert.py [GLB]     (default $ACES_SOURCES/zeppelin/zeppelin_week_of_3d_model_nr.1.glb)
Writes target/aces/models/aircraft/zeppelin-l30/ (zeppelin-l30.obj, propeller.obj, texture.*, model.cfg),
then run scripts/aces/acocclusion.py zeppelin-l30. Needs numpy and Pillow.
"""
import io, json, math, os, struct, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(HERE))))
SOURCES = os.environ.get('ACES_SOURCES') or os.path.expanduser('~/Coding/aces-sources')
OUT = os.path.join(DATA, 'target', 'aces', 'models', 'aircraft', 'zeppelin-l30')
NAME = 'zeppelin-l30'

LENGTH, DIAMETER = 198.0, 23.9      # published, metres

# the gondolas: the forward control car, the two side cars, and the aft car, each (centre x, y, z), as the
# propellers of aircraft.json have it; a car and its engine hang from the hull by struts
CARS = [
    ('control', (58.0, 0.0, -14.0), (14.0, 3.2, 3.6)),
    ('side', (-8.0, 12.5, -13.0), (7.0, 2.4, 2.6)),
    ('side', (-8.0, -12.5, -13.0), (7.0, 2.4, 2.6)),
    ('aft', (-62.0, 0.0, -14.0), (7.0, 2.4, 2.6)),
    ('side', (-60.0, 13.5, -10.0), (7.0, 2.4, 2.6)),
    ('side', (-60.0, -13.5, -10.0), (7.0, 2.4, 2.6)),
]


def read_glb(path):
    f = open(path, 'rb').read()
    n = struct.unpack('<I', f[12:16])[0]
    j = json.loads(f[20:20 + n])
    off = 20 + n
    b = f[off + 8:off + 8 + struct.unpack('<I', f[off:off + 4])[0]]
    return j, b


def accessor(j, b, i):
    a = j['accessors'][i]
    bv = j['bufferViews'][a['bufferView']]
    n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    dt = {5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']]
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(b, dtype=dt, count=a['count'] * n, offset=o).reshape(a['count'], n)


def node_matrix(n):
    if 'matrix' in n:
        return np.array(n['matrix']).reshape(4, 4).T
    M = np.eye(4)
    if 'scale' in n:
        M = np.diag(list(n['scale']) + [1]) @ M
    if 'rotation' in n:
        x, y, z, w = n['rotation']
        R = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                      [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                      [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        R4 = np.eye(4)
        R4[:3, :3] = R
        M = R4 @ M
    if 'translation' in n:
        T = np.eye(4)
        T[:3, 3] = n['translation']
        M = T @ M
    return M


def hull(j, b):
    """The 'Sphere001' mesh, in world space: positions, normals, uvs, indices."""
    found = []

    def walk(i, M):
        n = j['nodes'][i]
        M = M @ node_matrix(n)
        if 'mesh' in n and (n.get('name') or '').startswith('Sphere'):
            found.append((n['mesh'], M))
        for c in n.get('children', []):
            walk(c, M)

    for s in j['scenes'][j.get('scene', 0)]['nodes']:
        walk(s, np.eye(4))

    mesh, M = found[0]
    p = j['meshes'][mesh]['primitives'][0]
    P = accessor(j, b, p['attributes']['POSITION']).astype(float)
    N = accessor(j, b, p['attributes']['NORMAL']).astype(float)
    UV = accessor(j, b, p['attributes']['TEXCOORD_0']).astype(float)
    I = accessor(j, b, p['indices']).ravel().astype(int)
    W = (np.c_[P, np.ones(len(P))] @ M.T)[:, :3]
    NW = N @ np.linalg.inv(M[:3, :3])      # the inverse transpose, applied on the right
    return W, NW, UV, I


class Obj:
    def __init__(self):
        self.v, self.vt, self.vn, self.f = [], [], [], []   # f: (material, [(v, vt, vn)] * 3)

    def tri(self, material, a, b, c):
        self.f.append((material, (a, b, c)))

    def vert(self, p, uv, n):
        self.v.append(p)
        self.vt.append(uv)
        self.vn.append(n)
        return len(self.v) - 1

    def write(self, path, header, materials):
        with open(path, 'w') as f:
            f.write('# %s\n' % header)
            for p in self.v:
                f.write('v %.5f %.5f %.5f 1 1 1\n' % tuple(p))
            for t in self.vt:
                f.write('vt %.5f %.5f\n' % tuple(t))
            for n in self.vn:
                f.write('vn %.5f %.5f %.5f\n' % tuple(n))
            current = None
            for m, tri in self.f:
                if m != current:
                    f.write('usemtl aircraft/%s/%s\n' % (NAME, m))
                    current = m
                f.write('f ' + ' '.join('%d/%d/%d' % (i + 1, i + 1, i + 1) for i in tri) + '\n')


def add_box(obj, material, lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float)
    for axis in range(3):
        for sign in (-1, 1):
            u, v = [a for a in range(3) if a != axis]
            n = np.zeros(3)
            n[axis] = sign
            corners = []
            for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = np.zeros(3)
                p[axis] = hi[axis] if sign > 0 else lo[axis]
                p[u] = hi[u] if du else lo[u]
                p[v] = hi[v] if dv else lo[v]
                corners.append(obj.vert(p, (du * .5, dv * .5), n))
            a, b, c, d = corners
            # counter-clockwise seen from outside
            e1, e2 = np.cross(np.eye(3)[u], np.eye(3)[v]), None
            if (e1[axis] > 0) == (sign > 0):
                obj.tri(material, a, b, c)
                obj.tri(material, a, c, d)
            else:
                obj.tri(material, a, c, b)
                obj.tri(material, a, d, c)


def add_cylinder(obj, material, centre, radius, length, segments=14, axis=0):
    """A cylinder about the x axis, closed at both ends."""
    cx, cy, cz = centre
    ring = []
    for s in range(segments):
        a = 2 * math.pi * s / segments
        ring.append((math.cos(a), math.sin(a)))
    for end, sign in ((-1, -1), (1, 1)):
        x = cx + end * length / 2
        c = obj.vert((x, cy, cz), (.75, .75), (sign, 0, 0))
        vs = [obj.vert((x, cy + radius * r[0], cz + radius * r[1]), (.75 + .2 * r[0], .75 + .2 * r[1]), (sign, 0, 0)) for r in ring]
        for s in range(segments):
            a, b = vs[s], vs[(s + 1) % segments]
            if sign > 0:
                obj.tri(material, c, a, b)
            else:
                obj.tri(material, c, b, a)
    for s in range(segments):
        a0, a1 = ring[s], ring[(s + 1) % segments]
        vs = []
        for r in (a0, a1):
            for end in (-1, 1):
                vs.append(obj.vert((cx + end * length / 2, cy + radius * r[0], cz + radius * r[1]), (.25 * end + .25, .25), (0, r[0], r[1])))
        p, q, r_, s_ = vs
        obj.tri(material, p, r_, q)
        obj.tri(material, q, r_, s_)


def build():
    j, b = read_glb(sys.argv[1] if len(sys.argv) > 1 else os.path.join(SOURCES, 'zeppelin', 'zeppelin_week_of_3d_model_nr.1.glb'))
    W, N, UV, I = hull(j, b)

    # its axes: the long one is the length, nose toward the blunt end (the tail tapers to its fins)
    c = W.mean(0)
    _, _, Vt = np.linalg.svd(W - c, full_matrices=False)
    A = (W - c) @ Vt.T
    if np.linalg.det(Vt) < 0:
        Vt[2] = -Vt[2]
        A = (W - c) @ Vt.T
    lo, hi = A[:, 0].min(), A[:, 0].max()
    if (A[A[:, 0] > hi - 10][:, 1:].std() < A[A[:, 0] < lo + 10][:, 1:].std()):
        Vt[0], Vt[1] = -Vt[0], -Vt[1]
        A = (W - c) @ Vt.T
        lo, hi = A[:, 0].min(), A[:, 0].max()

    # to metres: the length to 198, its widest to 23.9
    radius = max(A[:, 1].max(), A[:, 2].max())
    sx, sr = LENGTH / (hi - lo), DIAMETER / 2 / radius
    mid = .5 * (hi + lo)
    P = np.c_[(A[:, 0] - mid) * sx, A[:, 1] * sr, A[:, 2] * sr]
    Nn = (N @ Vt.T) / np.array([sx, sr, sr])
    Nn /= np.linalg.norm(Nn, axis=1)[:, None]

    obj = Obj()
    for p, uv, n in zip(P, UV, Nn):
        obj.vert(p, (uv[0], 1 - uv[1]), n)
    for t in range(0, len(I), 3):
        a, bb, cc = I[t:t + 3]
        obj.tri('texture', a, bb, cc)

    # the platform on its back, for the gunner there
    add_box(obj, 'gondola', (18, -1.3, 11.5), (22.5, 1.3, 12.2))
    add_box(obj, 'gondola', (18, -1.3, 12.2), (18.15, 1.3, 13.3))
    add_box(obj, 'gondola', (22.35, -1.3, 12.2), (22.5, 1.3, 13.3))

    # gondolas, of boxes and cylinders
    for kind, (x, y, z), (length, width, height) in CARS:
        if kind == 'control':
            add_box(obj, 'gondola', (x - length / 2, y - width / 2, z - height / 2), (x + length / 2, y + width / 2, z + height / 2))
            # its windows' band, a darker box, and the bomb bay beneath
            add_box(obj, 'gondola', (x - length / 2 + 1, y - width / 2 - .05, z + .3), (x + length / 2 - 1, y + width / 2 + .05, z + height / 2 - .4))
        else:
            # an engine car: its body a cylinder, with the engine's box
            add_cylinder(obj, 'gondola', (x, y, z), height / 2, length)
        # struts to the hull
        rr = DIAMETER / 2 * .8
        for dy in ((-1, 1) if kind != 'side' else (0,)):
            yy = y + dy * width * .35 if kind != 'side' else y
            add_box(obj, 'gondola', (x - .25, yy - .15, z + height / 2), (x + .25, yy + .15, -rr * .85 if abs(y) < 1 else -rr * .55))
        if kind == 'side':
            for dx in (-2.5, 2.5):
                add_box(obj, 'gondola', (x + dx - .2, min(y, y * .5) - .1 if y > 0 else y * .5 - .1, z + height / 2),
                        (x + dx + .2, max(y, y * .5) + .1 if y > 0 else y + .1, z + height / 2 + 1.6))
        # the propeller's shaft, from the engine's nose to the hub
    os.makedirs(OUT, exist_ok=True)
    obj.write(os.path.join(OUT, NAME + '.obj'),
              'Zeppelin L 30 from Rasmus.Eist\'s "Zeppelin" (CC BY 4.0), by scripts/aces/aircraft/zeppelin-l30/convert.py', None)

    # the propeller: a Lorenzen, two blades of 5.5 m, as a pair of wide flat blades, about x, its hub at the origin
    prop = Obj()
    r = 2.75
    for sgn in (1, -1):
        sections = [(.4, .12), (1.2, .38), (2.2, .34), (r, .16)]
        pts = []
        for rad, chord in sections:
            for dx in (-chord / 2, chord / 2):
                pts.append((dx, 0, sgn * rad))
        vs = []
        for p in pts:
            vs.append(prop.vert(p, (.5, .5), (0, 1, 0)))
        for k in range(0, len(vs) - 2, 2):
            a, bq, cq, d = vs[k], vs[k + 1], vs[k + 2], vs[k + 3]
            prop.tri('gondola', a, bq, cq)
            prop.tri('gondola', bq, d, cq)
            prop.tri('gondola', a, cq, bq)
            prop.tri('gondola', bq, cq, d)
    prop.write(os.path.join(OUT, 'propeller.obj'), 'propeller of the Zeppelin L 30, its hub at the origin', None)

    # its night paint: the model's baked texture, dark
    k = j['images'][0]
    bv = j['bufferViews'][k['bufferView']]
    img = Image.open(io.BytesIO(b[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])).convert('RGB')
    a = np.asarray(img).astype(float)
    lum = a.mean(2, keepdims=True) / 255.0
    paint = np.array([34, 37, 46], float) * (.35 + lum * 1.0)
    Image.fromarray(np.clip(paint, 0, 255).astype(np.uint8)).resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, 'texture.jpg'), quality=88)
    Image.fromarray(np.full((16, 16, 3), (30, 32, 36), np.uint8)).save(os.path.join(OUT, 'gondola.jpg'), quality=90)
    for m, rough in (('texture', 3), ('gondola', 3)):
        open(os.path.join(OUT, m + '.mat'), 'w').write('{\n\tdiffusemap aircraft/%s/%s\n\troughness %d\n\thardness 1\n\tspecularity 1\n}\n' % (NAME, m, rough))
    open(os.path.join(OUT, 'model.cfg'), 'w').write('{\n"type" "eye"\n"origin" "58 0 -13.5"\n}\n')
    print('hull length %.1f, widest %.1f, %d triangles' % (P[:, 0].max() - P[:, 0].min(), 2 * max(P[:, 1].max(), P[:, 2].max()), len(obj.f)))


if __name__ == '__main__':
    build()
