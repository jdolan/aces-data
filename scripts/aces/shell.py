#!/usr/bin/env python3
"""Cuts aces' artillery shell, models/projectiles/shell/, from the bullet of a 9x39 mm cartridge: the
projectile alone, as a shell flies once it has left its case, scaled to a calibre of one unit, so that
the client game scales it by each gun's calibre in metres.

    shell.py SOURCE [OUT]

The source is "Magazine with 9x39mm cartridges" by Kutejnikov, CC-BY 4.0, from opengameart.org (see
SOURCES.md in OUT): SOURCE is its magazine2.7z, extracted. Its magazine2_tris.obj, 3ds Max's own
triangulation of magazine2.obj, holds the magazine and three rounds, in groups cartridge, cartridge001
and cartridge002, which are one round copied (this checks it), so the first is taken. A round is two
pieces that share no vertex, its case and its bullet; the bullet is the one that reaches farthest along
the round's axis. Every triangle of it is kept, and nothing is decimated. Its base, which sits in the
case's mouth, is open, and is closed with a fan about its centre, facing aft.

The source is a Blender-style OBJ, y up, each face counterclockwise seen from outside in the file's own
axes, in inches: the round lies along +z, its nose forward. Quetoo's game axes are x forward, y left and
z up, and its OBJ loader reads `v a b c` as game (a, c, b), so the source as it loads has its nose along
game +y; turned -90 degrees about game z, a source point (a, b, c) is game (c, -a, b), its nose along
+x. That is a rotation, which turns no face inside out, so each face keeps its order. The shell is then
centred on its bounding box, which puts its axis on x, and scaled so that its greatest diameter across y
and z, from one corner of its 14 sides to the opposite one, is 1. It is written v X Z Y, as the engine
reads it, each face a triangle with v/vt/vn; the source's normals are turned with it, and the base's are
-x. The checks printed at the end read the written OBJ back as the engine does: each face's normal from
its corners (clockwise in game space, the engine's front face, since its loader's swap is a mirror)
against its vn normals and against the axis, outward on the sides and the nose, and aft at the base.

The source's maps are 1024 square, shared with the magazine and the case, and specular-glossiness: D is
the diffuse, near black on a metal, whose colour is in S, the specular. Quetoo's material has a
diffusemap and takes its sheen from it, so the diffusemap is D + S, which on the bullet is the copper of
its jacket. N is the normal map, its green up the image (OpenGL's: this measures it), and Quetoo's runs
down it, since its loader negates v, so the green is inverted. The glossiness, G, is not carried, for
the renderer takes its gloss from the normal map. Each map is cropped to the bullet's UV island, with
a margin of MARGIN texels, its texels kept as they are, and the UVs moved to match: skin.jpg, at quality
92, and skin_norm.jpg, at 98, neither with chroma subsampling, and skin.mat beside them. The base has no
UVs of its own: it takes a disc of the jacket at the island's centre, at the sides' density of texels.

Needs numpy and Pillow.
"""
import argparse, collections, hashlib, math, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(DATA, 'target', 'aces', 'models', 'projectiles', 'shell')
MATERIAL = 'projectiles/shell/skin'

OBJ = 'magazine2_tris.obj'
MAPS = ('D.tga', 'S.tga', 'N.tga')
ROUND = 'cartridge'
COPIES = ('cartridge001', 'cartridge002')

MARGIN = 4          # texels kept about the island, for filtering and mipmaps
MAX_SIZE = 2048     # no map is larger than this

MAT = """{
	diffusemap %s
	normalmap %s_norm
	roughness 1.0
	specularity 1.5
}
"""

HEADER = """# The shell: the bullet of "Magazine with 9x39mm cartridges" by Kutejnikov, CC-BY 4.0, from
# https://opengameart.org/content/magazine-with-9x39mm-cartridges (see SOURCES.md), cut from its case,
# closed at its base, its nose along +X and its greatest diameter 1, made by scripts/aces/shell.py.
"""


def fail(msg):
    sys.exit('shell: ' + msg)


def sha256(path):
    with open(path, 'rb') as f:
        return hashlib.sha256(f.read()).hexdigest()


def read_obj(path):
    """The source's positions, UVs and normals, and its faces by group, each a triangle of (v, vt, vn)
    indices from 0."""
    v, vt, vn, groups = [], [], [], collections.OrderedDict()
    group = groups.setdefault('', [])
    with open(path, encoding='latin-1') as f:
        for line in f:
            p = line.split()
            if not p:
                continue
            if p[0] == 'v':
                v.append([float(a) for a in p[1:4]])
            elif p[0] == 'vt':
                vt.append([float(a) for a in p[1:3]])
            elif p[0] == 'vn':
                vn.append([float(a) for a in p[1:4]])
            elif p[0] == 'g':
                group = groups.setdefault(p[1], [])
            elif p[0] == 'f':
                corners = [c.split('/') for c in p[1:]]
                if len(corners) != 3 or any(len(c) != 3 or not all(c) for c in corners):
                    fail('%s: a face that is not a triangle with v/vt/vn: %s' % (path, line.strip()))
                group.append([tuple(int(a) - 1 for a in c) for c in corners])
    return np.array(v), np.array(vt), np.array(vn), groups


def pieces(faces):
    """The faces, split into pieces that share no vertex."""
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for f in faces:
        for c in f[1:]:
            parent[find(c[0])] = find(f[0][0])
    out = collections.OrderedDict()
    for f in faces:
        out.setdefault(find(f[0][0]), []).append(f)
    return list(out.values())


def check_copies(v, vt, vn, groups):
    """The rounds are one round copied: the same faces, UVs and normals, moved."""
    ref = groups[ROUND]
    for name in COPIES:
        faces = groups[name]
        if len(faces) != len(ref):
            fail('%s has %d faces, and %s %d' % (name, len(faces), ROUND, len(ref)))
        a = np.array([[v[c[0]] for c in f] for f in faces]).reshape(-1, 3)
        b = np.array([[v[c[0]] for c in f] for f in ref]).reshape(-1, 3)
        d = a - b
        if np.abs(d - d.mean(0)).max() > 1e-3:
            fail('%s is not %s moved' % (name, ROUND))
        for arr, k in ((vt, 1), (vn, 2)):
            x = np.array([[arr[c[k]] for c in f] for f in faces])
            y = np.array([[arr[c[k]] for c in f] for f in ref])
            if np.abs(x - y).max() > 1e-4:
                fail('%s differs from %s in its %s' % (name, ROUND, 'UVs' if k == 1 else 'normals'))


def open_loop(faces):
    """The bullet's open edges, as they run in its faces, which must be one loop."""
    edges = {}
    for f in faces:
        for k in range(3):
            edges[(f[k][0], f[(k + 1) % 3][0])] = f
    loop = [e for e in edges if (e[1], e[0]) not in edges]
    nxt = dict(loop)
    if len(nxt) != len(loop):
        fail('the bullet\'s open edges branch')
    a, n = loop[0][0], 0
    while True:
        a, n = nxt[a], n + 1
        if a == loop[0][0]:
            break
    if n != len(loop):
        fail('the bullet\'s open edges are not one loop')
    return loop


def game(p):
    """A source point (a, b, c), y up, as the engine reads it, (a, c, b), turned -90 degrees about game
    z: (c, -a, b), the round's axis, the source's +z, along game +x."""
    p = np.asarray(p, dtype=np.float64)
    return np.stack([p[..., 2], -p[..., 0], p[..., 1]], -1)


def crop_box(uvs, size):
    """The texels, (left, top, right, bottom), that the UVs cover, with MARGIN about them."""
    w, h = size
    u, v = uvs[:, 0], uvs[:, 1]
    box = (math.floor(u.min() * w) - MARGIN, math.floor((1 - v.max()) * h) - MARGIN,
           math.ceil(u.max() * w) + MARGIN, math.ceil((1 - v.min()) * h) + MARGIN)
    return max(box[0], 0), max(box[1], 0), min(box[2], w), min(box[3], h)


def green_direction(normals):
    """Which way a normal map's green points: +1 down the image, -1 up it. For the slopes of a height,
    d(x slope)/d(row) and d(y slope)/d(column) agree if green points down the image, and are opposed if
    it points up."""
    n = normals.astype(np.float64) / 255 * 2 - 1
    nz = np.clip(n[..., 2], 0.05, 1)
    sx, sy = n[..., 0] / nz, n[..., 1] / nz
    c = np.corrcoef(np.gradient(sx, axis=0).ravel(), np.gradient(sy, axis=1).ravel())[0, 1]
    return (1 if c > 0 else -1), c


def fmt(*xs):
    """Numbers to six places, with no negative zero."""
    return ' '.join('%.6f' % (round(float(x), 6) + 0.0) for x in xs)


def write_obj(path, positions, uvs, normals, faces):
    with open(path, 'w') as f:
        f.write(HEADER)
        f.write('usemtl %s\n' % MATERIAL)
        for x, y, z in positions:
            f.write('v %s\n' % fmt(x, z, y))
        for u, v in uvs:
            f.write('vt %s\n' % fmt(u, v))
        for x, y, z in normals:
            f.write('vn %s\n' % fmt(x, z, y))
        for tri in faces:
            f.write('f %s\n' % ' '.join('%d/%d/%d' % (a + 1, b + 1, c + 1) for a, b, c in tri))


def check_obj(path):
    """Reads the OBJ back as the engine does, and checks its faces against their normals and the axis."""
    v, vt, vn, groups = read_obj(path)
    v, vn = v[:, [0, 2, 1]], vn[:, [0, 2, 1]]
    faces = [f for g in groups.values() for f in g]
    lo, hi = v.min(0), v.max(0)
    tip = int(np.argmax(v[:, 0]))
    stats = collections.Counter()
    for f in faces:
        p = v[[c[0] for c in f]]
        n = np.cross(p[2] - p[0], p[1] - p[0])
        n /= np.linalg.norm(n)
        centroid = p.mean(0)
        radial = np.dot(n[1:], centroid[1:]) / max(np.linalg.norm(centroid[1:]), 1e-9)
        stats['faces'] += 1
        stats['agree with vn'] += all(np.dot(n, vn[c[2]]) > 0 for c in f)
        if np.allclose(p[:, 0], lo[0], atol=1e-6):
            kind, out = 'base', n[0] < 0
        elif any(c[0] == tip for c in f):
            kind, out = 'nose', n[0] > 0 and radial > 0
        else:
            kind, out = 'sides', radial > 0
        stats[kind] += 1
        stats[kind + ' outward'] += bool(out)
        stats['outward'] += bool(out)
        stats['away from centre'] += np.dot(n, centroid) > 0
    return lo, hi, stats


def main():
    ap = argparse.ArgumentParser(usage=__doc__)
    ap.add_argument('source', help='the extracted magazine2.7z')
    ap.add_argument('out', nargs='?', default=OUT, help='where to write the shell (default %(default)s)')
    args = ap.parse_args()

    for name in (OBJ,) + MAPS:
        path = os.path.join(args.source, name)
        if not os.path.exists(path):
            fail('no %s in %s' % (name, args.source))
        print('%s  %s' % (sha256(path), name))

    v, vt, vn, groups = read_obj(os.path.join(args.source, OBJ))
    check_copies(v, vt, vn, groups)
    parts = pieces(groups[ROUND])
    if len(parts) != 2:
        fail('%s is %d pieces, not a case and a bullet' % (ROUND, len(parts)))
    bullet = max(parts, key=lambda faces: max(v[c[0]][2] for f in faces for c in f))
    case = [f for f in parts if f is not bullet][0]
    print('%s: the bullet is %d triangles, and the case, left behind, %d' % (ROUND, len(bullet), len(case)))

    # the base: one loop, square to the axis, closed by a fan about its centre
    loop = open_loop(bullet)
    rim = sorted({a for a, b in loop})
    if np.ptp(v[rim][:, 2]) > 1e-4:
        fail('the bullet\'s open edges are not square to its axis')
    centre = v[rim].mean(0)
    print('its base is open: a loop of %d edges, at z %.4f, which a fan of %d triangles closes' % (
        len(loop), centre[2], len(loop)))

    # positions, UVs and normals, in the order the faces first use them, and in game space
    used = {k: list(collections.OrderedDict.fromkeys(c[k] for f in bullet for c in f)) for k in range(3)}
    remap = [{old: new for new, old in enumerate(used[k])} for k in range(3)]
    positions = list(game(v[used[0]])) + [game(centre)]
    uvs = [tuple(vt[i]) for i in used[1]]
    normals = [n / np.linalg.norm(n) for n in game(vn[used[2]])] + [np.array([-1.0, 0.0, 0.0])]
    faces = [[(remap[0][c[0]], remap[1][c[1]], remap[2][c[2]]) for c in f] for f in bullet]

    positions = np.array(positions)
    lo, hi = positions.min(0), positions.max(0)
    mid = (lo + hi) / 2
    diameter = max(hi[1] - lo[1], hi[2] - lo[2])
    positions = (positions - mid) / diameter
    axis = np.abs(game(np.array([v[i] for i in rim]).mean(0))[1:] - mid[1:]).max() / diameter
    print('in the source, %.4f long and %.4f across at most, which is 1 here; its base\'s centre is %.5f '
          'from the axis' % (hi[0] - lo[0], diameter, axis))

    # the base's UVs: a disc of the jacket at the island's centre, at the sides' density of texels
    maps = {name: Image.open(os.path.join(args.source, name)).convert('RGB') for name in MAPS}
    w, h = maps['D.tga'].size
    tri = np.array([[vt[c[1]] for c in f] for f in bullet])
    e1, e2 = tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    area = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2
    uc, vc = (tri.mean(1) * area[:, None]).sum(0) / area.sum()
    edge_uvs = {(f[k][0], f[(k + 1) % 3][0]): (vt[f[k][1]], vt[f[(k + 1) % 3][1]]) for f in bullet for k in range(3)}
    girth = sum(np.hypot((p[0] - q[0]) * w, (p[1] - q[1]) * h) for p, q in (edge_uvs[e] for e in loop))
    across = girth / math.pi
    hub_uv = len(uvs)
    uvs.append((uc, vc))
    rim_uv = {}
    for a in rim:
        rim_uv[a] = len(uvs)
        y, z = positions[remap[0][a]][1:]
        uvs.append((uc - y * across / w, vc + z * across / h))
    hub, aft = len(positions) - 1, len(normals) - 1
    for a, b in loop:
        faces.append([(remap[0][b], rim_uv[b], aft), (remap[0][a], rim_uv[a], aft), (hub, hub_uv, aft)])

    # the maps, cropped to the island
    uvs = np.array(uvs)
    box = crop_box(uvs, (w, h))
    cw, ch = box[2] - box[0], box[3] - box[1]
    uvs = np.stack([(uvs[:, 0] * w - box[0]) / cw, 1 - ((1 - uvs[:, 1]) * h - box[1]) / ch], 1)
    rgb = {name: np.asarray(img.crop(box)).astype(np.int32) for name, img in maps.items()}
    diffuse = np.clip(rgb['D.tga'] + rgb['S.tga'], 0, 255).astype(np.uint8)
    direction, corr = green_direction(np.asarray(maps['N.tga']))
    normal = rgb['N.tga'].copy()
    if direction < 0:
        normal[..., 1] = 255 - normal[..., 1]
    normal = normal.astype(np.uint8)
    print('N.tga\'s green runs %s the image (%.3f), so it is %s' % (
        'down' if direction > 0 else 'up', corr, 'kept' if direction > 0 else 'inverted'))
    size = (cw, ch)
    if max(size) > MAX_SIZE:
        size = tuple(max(1, round(s * MAX_SIZE / max(size))) for s in size)

    os.makedirs(args.out, exist_ok=True)
    # its specularmap, as the skin has none of its own: the diffuse's grey as a reflectance, 2 * (8 / (p + 2)) ** (1 / 2.2)
    # times it, p = (1 + 1.5) ** 4
    grey = (diffuse.astype(np.uint16).sum(axis=2) // 3 * 0.9509 + 0.5).astype(np.uint8)
    for name, img, quality in (('skin.jpg', diffuse, 92), ('skin_norm.jpg', normal, 98), ('skin_spec.jpg', grey, 95)):
        img = Image.fromarray(img, 'RGB' if img.ndim == 3 else 'L')
        if img.size != size:
            img = img.resize(size, Image.LANCZOS)
        img.save(os.path.join(args.out, name), quality=quality, subsampling=0)
    with open(os.path.join(args.out, 'skin.mat'), 'w') as f:
        f.write(MAT % (MATERIAL, MATERIAL))
    path = os.path.join(args.out, 'shell.obj')
    write_obj(path, positions, uvs, normals, faces)

    print('the base: a disc %.1f texels across, about (%.4f, %.4f) in the source\'s UVs' % (across, uc, vc))
    print('the maps: texels %d..%d by %d..%d of %dx%d, %dx%d' % (box[0], box[2], box[1], box[3], w, h, *size))
    lo, hi, stats = check_obj(path)
    ext = hi - lo
    print('%s: %d triangles, %d positions; %.6f long, %.6f by %.6f across, from %s to %s' % (
        path, stats['faces'], len(positions), ext[0], ext[1], ext[2], np.round(lo, 6), np.round(hi, 6)))
    print('length: %.3f calibres' % (ext[0] / max(ext[1], ext[2])))
    print('normals: %d/%d faces agree with their vn; %d/%d face out (sides %d/%d, nose %d/%d, base %d/%d '
          'aft); %d/%d away from the centre' % (
              stats['agree with vn'], stats['faces'], stats['outward'], stats['faces'],
              stats['sides outward'], stats['sides'], stats['nose outward'], stats['nose'],
              stats['base outward'], stats['base'], stats['away from centre'], stats['faces']))
    if stats['agree with vn'] != stats['faces'] or stats['outward'] != stats['faces']:
        fail('some faces face the wrong way')

    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
    import acocclusion  # the ambient occlusion of what was written, which writing it dropped
    acocclusion.one(path)


if __name__ == '__main__':
    main()
