#!/usr/bin/env python3
"""
Gives the Albatros C.III's wing radiator textures of its own, in the shipped OBJs. It drew its frame and core from a
corner of another model's sheet, 250 by 130 texels for a metre of radiator. Its core faces take radiator, a finned
core in a riveted frame laid across them; its header tank, sides and filler cap take radiator_case, painted aluminium.

    radiator.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and only the textures are written.
"""
import glob, os
import numpy as np
from PIL import Image
from scipy import ndimage

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces', 'models',
                      'aircraft', 'albatros-c3')
M = 'aircraft/albatros-c3/'
SKIN = M + 'avici_1'
CORE_LEFT, CORE_UP = (-0.554, 0.550), (1.015, 1.395)          # the core's rectangle, in metres
W, H = 1024, 352


def noise(shape, sigma, seed):
    a = ndimage.gaussian_filter(np.random.default_rng(seed).random(shape), sigma, mode='wrap')
    return (a - a.mean()) / a.std()


def save(a, name):
    Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(os.path.join(FOLDER, name), quality=92)


def maps(name, colour, height, shine, gloss, finish):
    """A material's textures and its .mat, from its colour, its relief in texels and its specular colour."""
    slope = lambda axis: (np.roll(height, -1, axis) - np.roll(height, 1, axis)) * 0.5
    n = np.dstack((-slope(1), slope(0), np.ones(height.shape)))
    save(colour, name + '.jpg')
    save((n / np.linalg.norm(n, axis=2)[..., None] * 0.5 + 0.5) * 255, name + '_norm.jpg')
    save(np.dstack((shine, np.full(height.shape, gloss))), name + '_spec.png')
    open(os.path.join(FOLDER, name + '.mat'), 'w').write(
        '{\n\tdiffusemap %s%s\n\troughness %g\n\thardness %g\n\tspecularity %g\n}\n' % ((M, name) + finish))


def textures():
    y, x = np.mgrid[0:H, 0:W].astype(float)
    fine = noise((H, W), 0.8, 1916)
    broad = noise((H, W), 30, 1917)
    # the core: upright water tubes 9 mm apart with flat fins across them
    tube = np.clip(np.cos(x * 2 * np.pi / 9.0) * 1.6, -1, 1) * 0.5 + 0.5
    fin = (np.cos(y * 2 * np.pi / 7.0) > 0.55).astype(float)
    lit = np.maximum(tube * 0.85, fin)
    gap, brass = np.array((16.0, 13.0, 11.0)), np.array((92.0, 72.0, 46.0))
    colour = gap + (brass - gap) * lit[..., None] * (1 + 0.08 * fine + 0.12 * broad)[..., None]
    height = 1.6 * tube + 1.0 * fin
    shine = np.array((140.0, 112.0, 72.0)) * lit[..., None] + 6.0
    # the frame about it, riveted
    edge = np.minimum(np.minimum(x, W - 1 - x), np.minimum(y, H - 1 - y))
    frame = edge < 18
    alloy = np.array((128.0, 130.0, 126.0))
    colour[frame] = (alloy * (1 + 0.05 * fine + 0.08 * broad)[..., None])[frame]
    height[frame] = np.clip(edge[frame] / 3.0, 0, 2)
    shine[frame] = 120.0
    for cx, cy in [(c, r) for c in np.arange(30, W - 20, 62) for r in (9, H - 10)] + \
                  [(c, r) for r in np.arange(40, H - 20, 56) for c in (9, W - 10)]:
        d = np.hypot(x - cx, y - cy)
        head = d < 4.5
        height[head] = 2 + 2.0 * np.sqrt(np.maximum(1 - (d[head] / 4.5) ** 2, 0))
        colour[(d >= 4.5) & (d < 6.0)] *= 0.55
    inner = (edge >= 18) & (edge < 24)
    colour[inner] *= 0.45                                    # the core sits back from its frame
    maps('radiator', colour, height, shine, 205, (1.25, 2.5, 2.0))

    fine, broad, mottle = noise((256, 256), 1.0, 7), noise((256, 256), 18, 8), noise((256, 256), 6, 9)
    colour = np.array((124.0, 126.0, 120.0))[None, None] * (1 + 0.04 * fine + 0.06 * broad + 0.02 * mottle)[..., None]
    shine = np.array((118.0, 120.0, 122.0))[None, None] * (1 + 0.08 * fine + 0.1 * broad)[..., None]
    maps('radiator_case', colour, 0.25 * fine + 0.5 * mottle, shine, 200, (1.5, 2.5, 2.25))


def main():
    textures()
    total = [0, 0]
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        lines = open(path).read().split('\n')
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
        kept, mapped, groups, material = [], [], {M + 'radiator': [], M + 'radiator_case': []}, None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == SKIN:
                corners = [c.split('/') for c in line.split()[1:]]
                p = v[[int(c[0]) - 1 for c in corners]]
                if 2.55 < p[:, 0].mean() < 2.85 and p[:, 1].mean() > 0.95:
                    n = np.cross(p[1] - p[0], p[2] - p[0])
                    n = np.abs(n) / max(np.linalg.norm(n), 1e-12)
                    core = n[0] > 0.7 and p[:, 1].max() < CORE_UP[1] + 0.005 and np.ptp(p[:, 2]) > 0.3
                    if core:
                        uv = [((q[2] - CORE_LEFT[0]) / (CORE_LEFT[1] - CORE_LEFT[0]),
                               (q[1] - CORE_UP[0]) / (CORE_UP[1] - CORE_UP[0])) for q in p]
                    else:
                        a, b = [i for i in range(3) if i != int(np.argmax(n))]
                        uv = [(q[a] / 0.2, q[b] / 0.2) for q in p]
                    for c, at in zip(corners, uv):
                        mapped.append('vt %.5f %.5f' % at)
                        c[1] = str(len(vt) + len(mapped))
                    groups[M + ('radiator' if core else 'radiator_case')].append(
                        'f ' + ' '.join('/'.join(c) for c in corners))
                    continue
            kept.append(line)
        if not mapped:
            continue
        while kept and not kept[-1]:
            kept.pop()
        kept += mapped
        for i, (name, fs) in enumerate(groups.items()):
            if fs:
                kept += ['usemtl ' + name] + fs
                total[i] += len(fs)
        open(path, 'w').write('\n'.join(kept) + '\n')
    print('%d core faces, %d case faces' % tuple(total) if any(total) else 'the radiator has its textures')


if __name__ == '__main__':
    main()
