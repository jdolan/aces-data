#!/usr/bin/env python3
"""
The woods that the aircraft share: target/aces/models/aircraft/common/<name>.jpg, its normal and specular maps and
its .mat, each a tile that repeats without a seam, its grain along u, TILE_CM centimetres each way.

    woods.py [NAME ...]

Nothing here is drawn from another image: every texel is computed, so the woods are free of any licence but
aces's. Run with Python's -I; needs numpy and Pillow.

A wood is its growth rings, cut along the trunk: lines a few millimetres apart that waver, each darkening
across its width into the late wood and ending sharply; over them the fine fibres that run with the grain,
its pores, and a slow figure, broad patches a little lighter and darker.
"""
import os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acsaved

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'common')

SIZE = 2048
TILE_CM = 160.0         # 12.8 texels a centimetre

# Each wood: the early and late wood's colours, the range of its rings' widths in centimetres, how far and how
# long the grain wavers, its fibres' and pores' contrast, and its figure's.
WOODS = {
    # varnished pine, the orange-brown of a cockpit's boards
    'pine': dict(early=(174, 101, 38), late=(128, 68, 24), rings=(0.3, 1.1), waver=(0.9, 45.0),
                 fibres=0.07, pores=0.08, figure=0.12, seed=3),
    # varnished spruce, the struts': browned by its varnish, straight, its rings fine
    'spruce': dict(early=(138, 86, 40), late=(102, 61, 26), rings=(0.2, 0.6), waver=(0.3, 60.0),
                   fibres=0.06, pores=0.04, figure=0.09, seed=11),
}

MAT = """{
	diffusemap aircraft/common/%(name)s
	roughness 1.25
	specularity 3.25
	normalmap aircraft/common/%(name)s_norm
	specularmap aircraft/common/%(name)s_spec
}
"""


def noise(rng, along, across):
    """Noise of unit spread that repeats with the tile, its features `along` cm long with the grain and
    `across` cm wide."""
    fu = np.fft.rfftfreq(SIZE, d=TILE_CM / SIZE)[None, :]     # cycles a centimetre
    fv = np.fft.fftfreq(SIZE, d=TILE_CM / SIZE)[:, None]
    keep = np.exp(-2 * np.pi ** 2 * ((fu * along / 2) ** 2 + (fv * across / 2) ** 2))
    n = np.fft.irfft2(np.fft.rfft2(rng.standard_normal((SIZE, SIZE))) * keep, s=(SIZE, SIZE))
    return ((n - n.mean()) / n.std()).astype(np.float32)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def paint(name, spec):
    rng = np.random.default_rng(spec['seed'])
    v = (np.arange(SIZE, dtype=np.float32)[:, None] + 0.5) * TILE_CM / SIZE

    # the rings: widths at random, made to fill the tile, so that they repeat with it
    widths = []
    while sum(widths) < TILE_CM:
        widths.append(rng.uniform(*spec['rings']))
    widths = np.array(widths) * TILE_CM / sum(widths)
    edges = np.concatenate([[0], np.cumsum(widths)])
    strength = rng.uniform(0.35, 1.0, len(widths))

    amount, length = spec['waver']
    y = np.mod(v + amount * noise(rng, length, 7.0) + 0.12 * noise(rng, 9.0, 1.2), TILE_CM)
    ring = np.clip(np.searchsorted(edges, y, side='right') - 1, 0, len(widths) - 1)
    across = (y - edges[ring]) / widths[ring]
    late = (smoothstep(0.35, 0.92, across) * (1 - smoothstep(0.93, 1.0, across))) * strength[ring]

    fibres = noise(rng, 2.5, 0.12)
    pores = smoothstep(1.6, 2.6, noise(rng, 0.8, 0.09))
    figure = noise(rng, 28.0, 7.0) + 0.35 * noise(rng, 5.0, 2.5)

    early, dark = np.array(spec['early'], np.float32), np.array(spec['late'], np.float32)
    rgb = early + (dark - early) * late[..., None]
    rgb *= (1 + spec['fibres'] * 0.5 * fibres - spec['pores'] * 2.5 * pores + spec['figure'] * 0.6 * figure)[..., None]
    rgb = np.clip(rgb, 0, 255)

    # the relief: the late wood stands a little proud of the worn early wood, the pores sink
    height = 0.5 * late + 0.12 * fibres - 0.6 * pores
    gx = (np.roll(height, -1, axis=1) - np.roll(height, 1, axis=1)) / 2
    gy = (np.roll(height, -1, axis=0) - np.roll(height, 1, axis=0)) / 2
    n = np.stack([-0.35 * gx, -0.35 * gy, np.ones_like(height)], -1)       # red +u, green down the image
    n /= np.linalg.norm(n, axis=-1, keepdims=True)

    # varnished: a glossy coat, a little duller in the pores and late wood
    gloss = np.clip(236 - 22 * late - 60 * pores + 6 * fibres, 0, 255)
    # the reflectance of a varnish: 97 of 255, with the exponent that the gloss and a specularity of 3.25 give
    shine = 97 * (8 / ((1 + 3.25 * gloss / 255) ** 4 + 2)) ** (1 / 2.2)
    spec_map = np.dstack([shine, shine, shine, gloss])

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    Image.fromarray(np.rint(rgb).astype(np.uint8)).save(path + '.jpg', quality=92)
    Image.fromarray(np.rint((n * 0.5 + 0.5) * 255).astype(np.uint8)).save(path + '_norm.jpg', quality=95)
    Image.fromarray(np.rint(spec_map).astype(np.uint8), 'RGBA').save(path + '_spec.png', optimize=True)
    with open(path + '.mat', 'w') as f:
        f.write(MAT % dict(name=name))
    acsaved.keep('common')           # the finish Jay saved
    print('wrote aircraft/common/%s: %dx%d, %.1f texels a cm' % (name, SIZE, SIZE, SIZE / TILE_CM))


if __name__ == '__main__':
    for name in sys.argv[1:] or WOODS:
        paint(name, WOODS[name])
