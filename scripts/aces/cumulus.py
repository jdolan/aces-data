#!/usr/bin/env python3
"""Paints aces's cumulus puff sprites, target/aces/sprites/cumulus/cumulus_<n>.png: each a soft heap of
vapor, its alpha the vapor's coverage and its color the light that reaches it from above, as the sun
and the sky light a cloud. The puffs that ship are cut from photographs by cumulus_photos.py; this
paints procedural puffs in their place, should the photographs go, and replaces every one of them.

    cumulus.py [COUNT] [SIZE] [OUT]

The client game draws each puff of a cloud as a camera-facing sprite, upright, so that the image's top
is the cloud's top, and gives each puff one of these by the hash of its index, so that the many puffs
of a cloud, overlapping, are never the same twice side by side. A puff's sprite is 2.6 times its
sphere's radius across: the vapor fills the middle and frays out toward the edge, and the image's
edge is clear.

Each is drawn from nothing but seeded noise, so the same script draws the same images again, and they
carry no one's work:
- a heap of billows, a few round masses summed as metaballs about the middle, more of them in its
  upper half, as cumulus heaps up, and flatter beneath;
- its edge warped and eroded by fractal noise, so that it frays into wisps rather than ending in an
  outline, and its body heaped of smaller round bumps, the cauliflower of a cumulus, and thinned by
  finer noise, so that it is thick here and thin there;
- its coverage the vapor's optical depth, 1 - exp(-depth), soft where it is thin;
- its light the sun's from above: each texel is shaded by the vapor above it in its column, so that a
  billow's top is bright and the vapor beneath it gray, and thin vapor is lit through. The client
  colors it by the sun and the sky.

COUNT is the number of variants (24 by default), SIZE their width and height (320 by default), as many
and as large as the photographs' puffs, and OUT the directory they are written to
(target/aces/sprites/cumulus by default).
"""
import os, re, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))

COUNT = int(sys.argv[1]) if len(sys.argv) > 1 else 24
SIZE = int(sys.argv[2]) if len(sys.argv) > 2 else 320
OUT = sys.argv[3] if len(sys.argv) > 3 else os.path.normpath(os.path.join(HERE, '..', '..', 'target', 'aces', 'sprites', 'cumulus'))


def gradient_noise(rng, x, y, cells):
    """Perlin's gradient noise over the unit square at `cells` cells across, from about -1 to 1."""
    angles = rng.uniform(0, 2 * np.pi, (cells + 2, cells + 2))
    gx, gy = np.cos(angles), np.sin(angles)
    fx, fy = x * cells, y * cells
    ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
    tx, ty = fx - ix, fy - iy
    ix, iy = np.clip(ix, 0, cells), np.clip(iy, 0, cells)

    def corner(dx, dy):
        return gx[iy + dy, ix + dx] * (tx - dx) + gy[iy + dy, ix + dx] * (ty - dy)

    sx, sy = tx * tx * tx * (tx * (tx * 6 - 15) + 10), ty * ty * ty * (ty * (ty * 6 - 15) + 10)
    top = corner(0, 0) + sx * (corner(1, 0) - corner(0, 0))
    bottom = corner(0, 1) + sx * (corner(1, 1) - corner(0, 1))
    return (top + sy * (bottom - top)) * 1.4


def fbm(rng, x, y, base, octaves, gain=.5):
    """Fractal sums of gradient noise, octave on octave, from about -1 to 1."""
    total, amplitude, weight = 0., 1., 0.
    for o in range(octaves):
        total = total + amplitude * gradient_noise(rng, x, y, base * 2 ** o)
        weight += amplitude
        amplitude *= gain
    return total / weight


def billows(rng, x, y, points, octaves=2):
    """Round bumps about random points, summed as metaballs, octave on octave, smaller and more of
    them each: the cauliflower of a cumulus, with no seams between its cells, as Worley's would have."""
    total, amplitude, weight = 0., 1., 0.
    for o in range(octaves):
        n = points * 4 ** o
        px, py, pr = rng.random(n), rng.random(n), rng.uniform(.6, 1.2, n) / np.sqrt(n) * .55
        bumps = np.zeros(x.shape)
        for i in range(n):
            bumps += np.exp(-((x - px[i]) ** 2 + (y - py[i]) ** 2) / (2 * pr[i] * pr[i]))
        total = total + amplitude * (1. - np.exp(-1.3 * bumps))
        weight += amplitude
        amplitude *= .5
    return total / weight


def smoothstep(a, b, t):
    t = np.clip((t - a) / (b - a), 0., 1.)
    return t * t * (3. - 2. * t)


def puff(index):
    rng = np.random.default_rng(1916 + 7 * index)

    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float64)
    x, y = (x + .5) / SIZE, (y + .5) / SIZE
    u, v = x - .5, y - .5  # v grows downward, as the image's rows do

    # the coordinates warped by noise, broadly and then finely, so that every outline that follows
    # from them is irregular, and frays
    warp = .07 + .04 * rng.random()
    wu = u + warp * fbm(rng, x, y, 2, 3) + .02 * fbm(rng, x, y, 8, 2)
    wv = v + warp * fbm(rng, x, y, 2, 3) + .02 * fbm(rng, x, y, 8, 2)

    # the heap: a broad mass about the middle, and billows about it, heaped up, strung out to one side,
    # towering, or few and loose for a ragged fragment, as the variant falls
    kind = index % 4
    masses = [(rng.uniform(-.04, .04), rng.uniform(.0, .05), rng.uniform(.14, .18), .35 if kind == 3 else 1.)]
    count = {0: 8, 1: 10, 2: 7, 3: 6}[kind]
    for _ in range(count):
        if kind == 2:  # long and low
            a, d = rng.uniform(-np.pi, 0.), rng.uniform(.12, .26)
            cu, cv = d * np.cos(a) * 1.3, d * np.sin(a) * .5 + .03
        elif kind == 1:  # tall, a tower of billows
            a, d = rng.uniform(-np.pi * .85, -np.pi * .15), rng.uniform(.08, .24)
            cu, cv = d * np.cos(a) * .75, d * np.sin(a) * 1.05
        elif kind == 3:  # a ragged fragment, its lobes apart
            a, d = rng.uniform(-np.pi * 1.1, np.pi * .1), rng.uniform(.15, .28)
            cu, cv = d * np.cos(a) * 1.1, d * np.sin(a) * .7
        else:  # a heap
            a, d = rng.uniform(-np.pi * 1.1, np.pi * .1), rng.uniform(.1, .25)
            cu, cv = d * np.cos(a), d * np.sin(a) * .85
        masses.append((cu, cv, rng.uniform(.07, .13), rng.uniform(.5, .95)))

    shape = np.zeros((SIZE, SIZE))
    for cu, cv, r, w in masses:
        shape += w * np.exp(-((wu - cu) ** 2 + (wv - cv) ** 2) / (2 * r * r))
    shape = 1. - np.exp(-1.6 * shape)

    # softer beneath, the base of a cumulus being level, though a puff is not its cloud's base
    shape *= smoothstep(.3, .1, wv) ** .7

    # the body: cauliflower bumps, finer noise, and broad thinning, so that it is thick here and thin
    # there
    cells = billows(rng, x + .03 * fbm(rng, x, y, 6, 2), y + .03 * fbm(rng, x, y, 6, 2), 18 + 4 * kind)
    detail = fbm(rng, x, y, 5, 5, .55)
    thin = .5 + .5 * fbm(rng, x, y, 3, 3)

    # the edge eroded by noise drawn out across, as the wind shears a cloud, which wears the edge far
    # more than the heart; the ragged ones the more
    wisps = .5 + .5 * fbm(rng, x * .55, y * 1.6, 7, 4, .6)
    erosion = (.6 if kind == 3 else .42) * wisps + .25 * (1. - cells)
    density = np.clip((shape - erosion * (1. - shape)) / (1. - .3 * erosion), 0., None)
    density *= (.7 + .3 * cells + .25 * detail) * (.6 + .55 * thin)

    # and wisps trailing from it, streaks of thin vapor across and below the heap
    streaks = smoothstep(.48, .8, .5 + .5 * fbm(rng, x * .35 + .15 * v, y * 1.3, 3, 3, .55))
    halo = smoothstep(.02, .3, shape) * (1. - smoothstep(.3, .8, shape))
    density += (.18 + .14 * (kind >= 2)) * streaks * halo

    # the vapor frays toward the image's edge, which is clear
    radius = np.sqrt(u * u + v * v)
    density *= smoothstep(.49, .36, radius)
    density = np.clip(density, 0., None)

    depth = rng.uniform(2., 2.8) * density
    alpha = 1. - np.exp(-depth)

    # lit from above: the vapor above each texel in its column shades it, softly, and each billow's top
    # catches the light, its underside a little less; the sky lights what the sun does not reach
    above = np.cumsum(depth, axis=0) - depth * .5
    sun = np.exp(-above / SIZE * 1.6)
    rise = np.zeros_like(cells)
    rise[1:-1] = (cells[2:] - cells[:-2]) * SIZE / 40.
    light = .74 + .22 * sun + .1 * np.clip(rise, -1., 1.) + .04 * detail
    light = np.clip(light, 0., 1.)

    rgba = np.zeros((SIZE, SIZE, 4))
    rgba[..., 0:3] = light[..., None]
    rgba[..., 3] = alpha
    return Image.fromarray((np.clip(rgba, 0., 1.) * 255. + .5).astype(np.uint8), 'RGBA')


os.makedirs(OUT, exist_ok=True)
for name in os.listdir(OUT):
    if re.match(r'cumulus_\d+\.png$', name):
        os.remove(os.path.join(OUT, name))

for i in range(COUNT):
    path = os.path.join(OUT, f'cumulus_{i + 1:02d}.png')
    puff(i).save(path, optimize=True)
    print(f'Wrote {path}')
