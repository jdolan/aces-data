#!/usr/bin/env python3
"""The field stone wall that stands along a French field's border, made by script.

    python3 -I scripts/aces/hedges.py [wall] [CACHE]

CACHE (default ~/Coding/aces-sources/hedges) holds what the wall's maps come from, in dl/: Poly Haven's stone_wall,
its diffuse, DirectX normal and roughness maps at 2k (CC0, recorded in models/mapobjects/stonewall/SOURCES.md).

Its pieces join end to end in any order: a piece is 8 m long (x from -4 to 4), its two ends have the
same section as every other piece, and nothing of it crosses them. 1 unit is 1 m, the origin the middle of
the base, the length along +X, the height along +Y (as the trees are), and the geometry reaches 0.5 m under the origin,
so that a piece can stand on sloping ground. All the pieces share one material.

  stonewall/   wall1, wall2, wall3 (wall3 partly tumbled), wall-end (2 m, x -1 to 1, joins at -1)
"""
import os
import sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ACES = os.path.join(HERE, '..', '..', 'target', 'aces')
MODELS = os.path.join(ACES, 'models', 'mapobjects')
CACHE = os.path.expanduser('~/Coding/aces-sources/hedges')

# ---------------------------------------------------------------------------------------------------------------
# meshes: a section (a polyline of points, across and up) swept along x at stations, a quad strip between each pair


def smooth_normals(v, tris):
    n = np.zeros_like(v)
    for a, b, c in tris:
        f = np.cross(v[b] - v[a], v[c] - v[a])
        n[a] += f
        n[b] += f
        n[c] += f
    length = np.linalg.norm(n, axis=1)
    length[length == 0] = 1
    return n / length[:, None]


def sweep(stations, section, uv):
    """stations: [x, [(across, up) ...]] each a section as the same number of points; uv(x, i, p) the texture coordinates.
    Returns vertices (x, up, across), their uvs, and triangles wound so that the face looks out of the section's left
    side (the first point on the left, the last on the right), and the top is seen from above."""
    v, vt, tris = [], [], []
    n = len(section)
    for x, pts in stations:
        for i, (a, u) in enumerate(pts):
            v.append((x, u, a))
            vt.append(uv(x, i, pts))
    for s in range(len(stations) - 1):
        for i in range(n - 1):
            a, b = s * n + i, s * n + i + 1
            c, d = (s + 1) * n + i, (s + 1) * n + i + 1
            tris += [(a, b, d), (a, d, c)]
    return np.array(v, float), np.array(vt, float), tris


def write_obj(path, name, material, v, vt, vn, tris, comment):
    with open(path, 'w') as f:
        f.write('# %s\n' % comment)
        f.write('mtllib %s.mtl\n' % material if False else '')
        for p in v:
            f.write('v %.4f %.4f %.4f\n' % tuple(p))
        for p in vt:
            f.write('vt %.5f %.5f\n' % tuple(p))
        for p in vn:
            f.write('vn %.4f %.4f %.4f\n' % tuple(p))
        f.write('usemtl %s\n' % material)
        for a, b, c in tris:
            f.write('f %d/%d/%d %d/%d/%d %d/%d/%d\n' % (a + 1, a + 1, a + 1, b + 1, b + 1, b + 1, c + 1, c + 1, c + 1))


# ---------------------------------------------------------------------------------------------------------------
# the wall

WALL_TILE = 1.6         # metres of wall that one picture covers, both ways: 8 is five of them, so that pieces join


def wall_section(h, wl=0.0, wr=0.0, top_l=0.0, top_r=0.0, bulge=(0, 0, 0, 0, 0, 0), foot=0.0):
    """The wall's section: 0.6 m at the foot, 0.42 at the shoulders, rounded at the top, 0.5 m below the origin. Eight points
    from the left foot over the top to the right foot; h the height; w* widens each side; top_* lifts each side's coping;
    bulge moves the side points of each side across; foot spreads the foot (a tumbled wall's heap)."""
    L = [(-0.30 - foot, -0.5), (-0.27 - foot * 0.5 - wl + bulge[0], h * 0.5), (-0.21 - wl + bulge[1], h - 0.13 + top_l),
         (-0.11, h + top_l)]
    R = [(0.30 + foot, -0.5), (0.27 + foot * 0.5 + wr - bulge[3], h * 0.5), (0.21 + wr - bulge[4], h - 0.13 + top_r),
         (0.11, h + top_r)]
    return L + R[::-1]


def wall_piece(index, tumbled=False, end=False, half=False):
    rng = np.random.RandomState(1000 + index)
    xs = [-1, -0.5, 0, 0.5, 1] if end else list(range(-2, 3)) if half else list(range(-4, 5))
    stations = []
    for k, x in enumerate(xs):
        edge = k == 0 or (not end and k == len(xs) - 1)
        if edge:
            stations.append((x, wall_section(1.1)))
            continue
        h = 1.1 + rng.uniform(-0.03, 0.03)
        args = dict(wl=rng.uniform(-0.02, 0.03), wr=rng.uniform(-0.02, 0.03), top_l=rng.uniform(-0.04, 0.04),
                    top_r=rng.uniform(-0.04, 0.04), bulge=tuple(rng.uniform(-0.05, 0.05, 6)))
        if end:
            t = k / (len(xs) - 1)                    # the end rounds off: narrower and lower to the last station
            args['wl'] = args['wr'] = -0.12 * t * t * 4 if k == len(xs) - 1 else -0.05 * t
            h = 1.1 - 0.3 * t * t
        if tumbled:
            d = abs(x) / 4.0                           # 0 at the middle, where it is down
            fall = max(0.0, 1 - (d / 0.7) ** 2)
            h = 1.1 - 0.72 * fall + rng.uniform(-0.12, 0.12) * fall
            args['foot'] = 0.30 * fall
            args['wl'] += rng.uniform(0.0, 0.14) * fall
            args['wr'] += rng.uniform(0.0, 0.14) * fall
            args['top_l'] += rng.uniform(-0.18, 0.18) * fall
            args['top_r'] += rng.uniform(-0.18, 0.18) * fall
        stations.append((x, wall_section(h, **args)))
    return stations


def wall_uv(x, i, pts):
    """The picture is laid level: u from the length, v from the height, so that a dip in the wall cuts its courses off
    instead of bending them down with it. The top, which has no height of its own, takes v from the way across."""
    a, y = pts[i]
    n = len(pts)
    if i in (n // 2 - 1, n // 2):                      # the two top points: v follows the way across from the shoulder
        edge = pts[n // 2 - 2] if i == n // 2 - 1 else pts[n // 2 + 1]
        return ((x + 4.0) / WALL_TILE, (edge[1] + abs(a - edge[0])) / WALL_TILE)
    return ((x + 4.0) / WALL_TILE, y / WALL_TILE)


def loose_stones(rng, centre, count, v, vt, tris):
    """A few loose stones at the foot of a tumbled wall: squashed octahedra, eight triangles each, with their own vertices
    so that each face takes a flat patch of the wall's picture at the wall's own scale, projected along the axis it
    faces most."""
    for k in range(count):
        cx = centre + rng.uniform(-1.2, 1.2)
        cz = (1 if k % 2 == 0 else -1) * rng.uniform(0.6, 0.9)
        r = rng.uniform(0.22, 0.32)
        sx, sy, sz = r * rng.uniform(1.0, 1.5), r * rng.uniform(0.6, 0.9), r * rng.uniform(0.9, 1.3)
        cy = sy * 0.9
        corner = []
        for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            j = rng.uniform(0.85, 1.15)
            corner.append([cx + dx * sx * j, cy + dy * sy * j, cz + dz * sz * j])
        corner = np.array(corner)
        off = rng.uniform(0, 4, 2)
        for a, b, c in ((0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (0, 4, 3), (4, 1, 3), (1, 5, 3), (5, 0, 3)):
            n = np.abs(np.cross(corner[b] - corner[a], corner[c] - corner[a]))
            axis = int(np.argmax(n))
            base = len(v)
            for i in (a, b, c):
                x, y, z = corner[i]
                u, w = ((z, y), (x, z), (x, y))[axis]
                v.append(list(corner[i]))
                vt.append([u / WALL_TILE + off[0], w / WALL_TILE + off[1]])
            tris.append((base, base + 1, base + 2))


def make_wall(out):
    os.makedirs(out, exist_ok=True)
    names = [('wall1', dict(index=1)), ('wall2', dict(index=2)), ('wall3', dict(index=5)),
             ('wall4', dict(index=3, tumbled=True)), ('wall-half', dict(index=6, half=True)), ('wall-end', dict(index=4, end=True))]
    counts = {}
    for name, kw in names:
        stations = wall_piece(**kw)
        v, vt, tris = sweep(stations, None if False else stations[0][1], wall_uv)
        if kw.get('end'):                                  # a cap on the last station: a fan from its middle
            last = len(stations) - 1
            n = len(stations[0][1])
            base = last * n
            mid = np.mean(v[base:base + n], axis=0)
            v = np.vstack([v, mid])
            vt = np.vstack([vt, vt[base:base + n].mean(axis=0)])
            for i in range(n - 1):
                tris.append((len(v) - 1, base + i + 1, base + i))
        if kw.get('tumbled'):
            v, vt = list(v), list(vt)
            loose_stones(np.random.RandomState(77), 0.0, 4, v, vt, tris)
            v, vt = np.array(v), np.array(vt)
        vn = smooth_normals(v, tris)
        write_obj(os.path.join(out, name + '.obj'), name, 'mapobjects/stonewall/stonewall', v, vt, vn, tris,
                  '%s: a piece of field stone wall, by scripts/aces/hedges.py' % name)
        counts[name] = len(tris)
    return counts


def make_wall_maps(out):
    dl = os.path.join(CACHE, 'dl')
    diff = Image.open(os.path.join(dl, 'stone_wall_diff_2k.png'))
    nor = Image.open(os.path.join(dl, 'stone_wall_nor_dx_2k.png'))
    rough = Image.open(os.path.join(dl, 'stone_wall_rough_2k.png'))

    def to8(im, mode):
        a = np.asarray(im)
        if a.dtype == np.uint16:
            a = (a / 257.0).round().astype(np.uint8)
        return Image.fromarray(a).convert(mode)

    size = 1024
    d = to8(diff, 'RGB').resize((size, size), Image.LANCZOS)
    n = to8(nor, 'RGB').resize((size, size), Image.LANCZOS)
    r = np.asarray(to8(rough, 'L').resize((size, size), Image.LANCZOS)).astype(np.float32) / 255
    gloss = np.clip((1 - r) * 1.3, 0, 1)                   # stone's sheen: a little, and in the smoother stones
    spec = np.zeros((size, size, 4), np.uint8)
    spec[..., 3] = (gloss * 255).astype(np.uint8)
    # its reflectance: 70 of 255 times 0.6, with the exponent that the gloss and a specularity of 0.5 give
    spec[..., :3] = np.round(70 * 0.6 * (8 / ((1 + 0.5 * spec[..., 3:4] / 255.0) ** 4 + 2)) ** (1 / 2.2)).astype(np.uint8)
    na = np.asarray(n)
    norm = np.dstack([na, np.full((size, size), 255, np.uint8)])
    d.save(os.path.join(out, 'stonewall.jpg'), quality=93)
    Image.fromarray(norm, 'RGBA').save(os.path.join(out, 'stonewall_norm.png'), optimize=True)
    Image.fromarray(spec, 'RGBA').save(os.path.join(out, 'stonewall_spec.png'), optimize=True)
    with open(os.path.join(out, 'stonewall.mat'), 'w') as f:
        f.write('{\n\tdiffusemap mapobjects/stonewall/stonewall\n\troughness 1.2\n\tspecularity 0.5\n}\n')


# ---------------------------------------------------------------------------------------------------------------
if __name__ == '__main__':
    which = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if len(sys.argv) > 2:
        CACHE = os.path.expanduser(sys.argv[2])
    if which in ('wall', 'all'):
        out = os.path.join(MODELS, 'stonewall')
        print(make_wall(out))
        make_wall_maps(out)
