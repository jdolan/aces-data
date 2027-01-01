#!/usr/bin/env python3
"""
The ruins of aces's hangars: what a func_hangar is when its aerodrome is bombed out, and until it is repaired.

Each ruin is made from the hangar's own mesh (hangar.py's build), of the same footprint, so that it stands where
the hangar stood and its solid box, which the game cuts down to a heap of rubble, still holds it:

- the walls are brought down to a ragged top, a few metres at their highest, where the blast and the fire left
  them standing, and the door rails to stumps;
- the roof is burned away but for tatters, which hang on the rubble, and its vents lie in it;
- a heap of charred debris fills the floor, with the beams of the roof lying across it, and a few posts
  still standing.

Every texture is the hangar's own, charred, and computed: nothing in it is drawn from another image.

    hangar-ruin.obj          the same footprint as hangar.obj
    hangar-medium-ruin.obj   and as hangar-medium.obj (a ruin does not stand on its walls' height)
    hangar-large-ruin.obj    the bombers' hangar's

func_hangar takes its model's name with -ruin before the .obj for its ruin, and a `ruin` key names another.

Usage: python3 -I scripts/aces/hangar_ruin.py [OUT]
OUT defaults to this checkout's target/aces/models/mapobjects/buildings/hangar. Needs numpy and Pillow, and
$ACES_SOURCES/t2-hangar/source/t2 hangar 1.obj, as hangar.py does.
"""
import math, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
import acocclusion
import hangar as H

NAME = H.NAME
HIGHEST = 3.4           # the tallest that anything stands, under the 3.5 m that the game's box is cut to
rng = np.random.default_rng(1917)


# ---------------------------------------------------------------------------------------------------
# Textures: the hangar's, charred

def soot(h, w, dark, embers):
    """What fire does to a surface: a darkness that is patchy, thin where the wood was thick, and, here and
    there in the cracks, an ember."""
    n = H.noise(h, w, 40, 40) * 0.6 + H.noise(h, w, 9, 9) * 0.4
    k = dark + (1 - dark) * 0.55 * n
    glow = (H.noise(h, w, 5, 5) > 0.93 - embers)[..., None] * np.array((150, 52, 14), float)
    return k[..., None], glow


def charred(painter, dark, embers=0.0):
    def make():
        img, height = painter()
        k, glow = soot(*img.shape[:2], dark, embers)
        return img * k + glow, height + 0.7 * (H.noise(*img.shape[:2], 12, 12) - 0.5)
    return make


def ash():
    """The heap's own: charcoal and plank ends, grey ash in drifts, a few embers."""
    h = w = 1024
    img = np.zeros((h, w, 3)) + np.array((44, 41, 38), float)
    img += ((H.noise(h, w, 4, 4) - 0.5) * 22 + (H.noise(h, w, 60, 60) - 0.5) * 30)[..., None]
    drift = np.clip((H.noise(h, w, 90, 90) - 0.55) * 4, 0, 1)
    img = img * (1 - drift[..., None]) + np.array((112, 108, 100), float) * drift[..., None]
    height = (H.noise(h, w, 6, 6) - 0.5) * 2 + drift
    for _ in range(260):
        cx, cy = rng.integers(w), rng.integers(h)
        yy, xx = np.mgrid[0:h, 0:w]
        a = rng.uniform(0, math.pi)
        u = (xx - cx) * math.cos(a) + (yy - cy) * math.sin(a)
        v = -(xx - cx) * math.sin(a) + (yy - cy) * math.cos(a)
        chunk = (np.abs(u) < rng.uniform(10, 34)) & (np.abs(v) < rng.uniform(3, 8))
        img[chunk] = np.array((18, 16, 15), float) + rng.uniform(-4, 8)
        height[chunk] += 1.6
    glow = (H.noise(h, w, 4, 4) > 0.965)[..., None] * np.array((190, 70, 18), float)
    return np.clip(img + glow, 0, 255), height


# name: its painter and its normal map's steepness
RUIN_TEXTURES = {
    'planks-ruin': (charred(H.planks, 0.22, 0.03), 3.0),
    'trim-ruin': (charred(H.trim, 0.2, 0.02), 2.0),
    'doors-ruin': (charred(H.doors, 0.24, 0.03), 3.0),
    'canvas-ruin': (charred(H.canvas, 0.12), 3.0),
    'ash': (ash, 3.0),
}


def write_textures(out):
    for name, (painter, bump) in RUIN_TEXTURES.items():
        img, height = painter()
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(os.path.join(out, name + '.png'), optimize=True)
        dy, dx = np.gradient(height.astype(float))
        n = np.stack([-dx * bump, -dy * bump, np.ones_like(dx)], -1)
        n /= np.linalg.norm(n, axis=-1, keepdims=True)
        Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(out, name + '_norm.jpg'),
                                                                       quality=95)
        # no specularmap of its own: the texture's grey times 0.4234, a reflectance (0.3 * (8 / (p + 2)) ** (1 / 2.2), p = (1 + 0.15) ** 4)
        grey = np.clip(img, 0, 255).astype(np.uint8).mean(axis=2) * 0.4234
        Image.fromarray(np.clip(grey + 0.5, 0, 255).astype(np.uint8), 'L').save(os.path.join(out, name + '_spec.jpg'), quality=95, subsampling=0)
        with open(os.path.join(out, name + '.mat'), 'w') as f:
            f.write('{\n\tdiffusemap %s%s\n\tnormalmap %s%s_norm\n\troughness 1\n'
                    '\tspecularity 0.15\n}\n' % (NAME, name, NAME, name))


# ---------------------------------------------------------------------------------------------------
# The mesh

class Field:
    """A smooth field over the floor, from 0 to 1: a few waves of random direction, so that it is continuous
    and a ruin's heights are too."""
    def __init__(self, scale, waves=4):
        self.k = [(rng.normal(0, 1 / scale), rng.normal(0, 1 / scale), rng.uniform(0, 2 * math.pi))
                  for _ in range(waves)]

    def __call__(self, x, z):
        s = sum(math.sin(2 * math.pi * (a * x + b * z) + p) for a, b, p in self.k)
        return min(max(0.5 + 0.5 * s / math.sqrt(len(self.k) / 2), 0.0), 1.0)


def scraps(p, uv, longest):
    """A triangle of the roof cut into triangles whose longest edge is no more than `longest`, as the fire
    leaves it: scraps, not sheets. Each is its corners' places and texture coordinates."""
    edges = [np.linalg.norm(p[(i + 1) % 3] - p[i]) for i in range(3)]
    if max(edges) <= longest:
        return [(p, uv)]
    m = [(p[i] + p[(i + 1) % 3]) / 2 for i in range(3)]
    mu = [(uv[i] + uv[(i + 1) % 3]) / 2 for i in range(3)]
    out = []
    for tri, tuv in (([p[0], m[0], m[2]], [uv[0], mu[0], mu[2]]), ([m[0], p[1], m[1]], [mu[0], uv[1], mu[1]]),
                     ([m[2], m[1], p[2]], [mu[2], mu[1], uv[2]]), ([m[0], m[1], m[2]], [mu[0], mu[1], mu[2]])):
        out += scraps(tri, tuv, longest)
    return out


def collapse(groups, length, width):
    """The mesh's triangles by material, brought down: walls and rails to a ragged top, the roof to tatters on
    the heap, and the heap's own height under them."""
    standing = Field(7.0)
    drifts = Field(9.0)
    tatters = Field(5.0)

    def wall_height(x, z):
        # most of a wall is down to a stump, and a few stretches of it are left, up to HIGHEST
        s = standing(x, z)
        return 0.45 + (HIGHEST - 0.45) * min(max((s - 0.5) / 0.5, 0.0), 1.0) ** 1.3

    def heap_height(x, z):
        edge = min(length / 2 - abs(x), width / 2 - abs(z))
        return 0.35 + 0.9 * drifts(x, z) + 0.55 * math.exp(-max(edge, 0.0) / 3.0)

    out = {}

    def add(kind, places, uvs, n):
        out.setdefault(kind, []).append((places, uvs, n))

    for kind, tris in groups.items():
        for places, uvs, n in tris:
            p = [np.array(v, float) for v in places]
            if kind in ('planks', 'trim', 'doors'):
                q = [np.array((v[0], min(v[1], wall_height(v[0], v[2])) if v[1] > 0 else v[1], v[2])) for v in p]
                if np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) < 1e-3:
                    continue
                add(kind + '-ruin', q, uvs, n)
            elif kind == 'canvas':
                # the roof is burned away but for scraps, which hang on the heap where they fell
                for sp, suv in scraps(p, [np.array(u, float) for u in uvs], 1.6):
                    c = sum(sp) / 3
                    if tatters(c[0], c[2]) < 0.7 or rng.random() < 0.35:
                        continue
                    q = [np.array((v[0], heap_height(v[0], v[2]) + 0.12 + 0.35 * rng.random(), v[2])) for v in sp]
                    if np.linalg.norm(np.cross(q[1] - q[0], q[2] - q[0])) < 1e-3:
                        continue
                    add('canvas-ruin', q, suv, np.array((0.0, 1.0, 0.0)))
            # the vents are gone with the roof

    # the heap, a skin of triangles over the whole floor
    step = 1.25
    nx, nz = int(length / step), int(width / step)
    xs = np.linspace(-length / 2 + 0.3, length / 2 - 0.3, nx + 1)
    zs = np.linspace(-width / 2 + 0.3, width / 2 - 0.3, nz + 1)
    grid = [[np.array((x, heap_height(x, z), z)) for z in zs] for x in xs]
    for i in range(nx):
        for j in range(nz):
            a, b, c, d = grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]
            for tri in ((a, d, c), (a, c, b)):
                n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                n = n / (np.linalg.norm(n) or 1)
                if n[1] < 0:
                    tri = (tri[0], tri[2], tri[1])
                    n = -n
                add('ash', list(tri), [np.array((v[0] / 3.0, v[2] / 3.0)) for v in tri], n)

    # the roof's beams across it, and the posts that stand
    def beam(centre, size, yaw, tilt, kind):
        sx, sy, sz = size
        corners = np.array([(sx * a, sy * b, sz * c) for a in (-.5, .5) for b in (-.5, .5) for c in (-.5, .5)])
        cy, sy_, ct, st = math.cos(yaw), math.sin(yaw), math.cos(tilt), math.sin(tilt)
        ry = np.array(((cy, 0, sy_), (0, 1, 0), (-sy_, 0, cy)))
        rz = np.array(((ct, -st, 0), (st, ct, 0), (0, 0, 1)))
        pts = [ry @ (rz @ c) + centre for c in corners]
        faces = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
        for f in faces:
            quad = [pts[i] for i in f]
            n = np.cross(quad[1] - quad[0], quad[2] - quad[0])
            n = n / (np.linalg.norm(n) or 1)
            if np.dot(n, sum(quad) / 4 - centre) < 0:
                quad = quad[::-1]
                n = -n
            for t in range(1, 3):
                tri = [quad[0], quad[t], quad[t + 1]]
                add(kind, tri, [np.array((v[0] / 4.0, v[1] / 4.0 + v[2] / 4.0)) for v in tri], n)

    for _ in range(int(length * width / 14)):
        x = rng.uniform(-length / 2 + 1.5, length / 2 - 1.5)
        z = rng.uniform(-width / 2 + 1.5, width / 2 - 1.5)
        size = (rng.uniform(2.5, 8.0), rng.uniform(.16, .3), rng.uniform(.16, .3))
        beam(np.array((x, heap_height(x, z) + 0.25, z)), size, rng.uniform(0, math.pi), rng.uniform(-.25, .25),
             'planks-ruin' if rng.random() < .6 else 'trim-ruin')
    for _ in range(int(length * width / 160)):
        # a charred post of the roof's frame, still standing, against a wall or among the rubble
        x = rng.uniform(-length / 2 + 1, length / 2 - 1)
        z = (1 if rng.random() < .5 else -1) * (width / 2 - rng.uniform(.4, 1.2))
        top = rng.uniform(1.8, HIGHEST)
        beam(np.array((x, top / 2, z)), (.3, top, .3), 0.0, rng.uniform(-.05, .05), 'trim-ruin')
    return out


def write_ruin(path, groups):
    H.write_obj(path, {k: [(p, uv, n) for p, uv, n in v] for k, v in groups.items()})


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(H.DATA, 'target', 'aces', 'models', NAME)
    os.makedirs(out, exist_ok=True)
    mesh = H.read_mesh(os.path.join(H.SOURCES, 't2-hangar', 'source', 't2 hangar 1.obj'))
    write_textures(out)
    for name, (length, width, height) in H.SIZES.items():
        groups = collapse(H.build(*mesh, length, width, height), length, width)
        path = os.path.join(out, name + '-ruin.obj')
        write_ruin(path, groups)
        top = max(p[1] for tris in groups.values() for places, _, _ in tris for p in places)
        print('%s-ruin: %d triangles, %.2f m at its highest' % (name, sum(len(t) for t in groups.values()), top))
        acocclusion.one(os.path.abspath(path))


if __name__ == '__main__':
    main()
