#!/usr/bin/env python3
"""Make aces' bushes, for hedgerows, from the crowns of its own broadleaved trees.

A bush is made as the trees are (fgtrees.py): a few quads, each with both windings, alpha-tested, lit by vertex normals
that point out from the axis and up. Two upright quads cross, and a third, a cap, lies nearly level (tilted 15 degrees)
at two thirds of the height, a little narrower than the bush, which shows from above where crossed uprights vanish.

The bush's picture is the crown of a tree, its trunk cut away, laid twice, one copy behind the other and flipped, so that
the foliage reaches the ground; the cap's is a round patch of that, with a ragged edge. Each season's picture is made
from that season's picture of the tree, so that the bushes turn with the trees; and the four bushes' colours are drawn
two thirds of the way toward one hedge green, so that a row of them does not read as patchwork.

The OBJs are in metres (the trees' are one unit tall): a bush is 2.5 to 3 m wide and about 2 m high, its lowest row
0.12 m below the origin. 512 x 512: the bush above, 512 x 320, the cap below, 512 x 192. 16 triangles.

Usage: python3 -I scripts/aces/bushes.py [target/aces]
"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fgtrees

W, H = 512, 384          # a bush as composed
BH, CH = 320, 192        # its rows in the picture, and the cap's
TARGET = (76, 95, 41)    # summer's hedge green: the oak crowns' own mean
PULL = 2.0 / 3.0         # how far each bush's colour is drawn toward it
WIDTH_M = 2.8
SINK = 0.12
SEASONS = ('', '-autumn', '-spring', '-winter')

# name -> (tree, flip the front crown, shift of the back one in px, size in metres, how much of the crown is cut away)
BUSHES = {
    'bush1': ('beech2', False, 60, 2.8, 0.30),
    'bush2': ('beech3', True, -70, 2.5, 0.25),
    'bush3': ('oak2', False, -40, 3.0, 0.30),
    'bush4': ('elm2', True, 50, 2.7, 0.30),
}


def crown_box(summer):
    """The crown of a summer tree: its box (left, top, right, bottom), without the trunk below it."""
    a = np.asarray(summer)[..., 3] > 128
    rows = a.sum(axis=1)
    top = int(np.argmax(rows > 0))
    cols = np.nonzero(a.any(axis=0))[0]
    left, right = int(cols.min()), int(cols.max()) + 1
    width = right - left
    full = np.nonzero(rows >= 0.25 * width)[0]
    bottom = int(full.max())
    return left, top, right, bottom


def compose(src, box, back_shift, flip, cut, fill):
    """Two copies of the crown's upper part on a canvas W x H, the flipped one behind."""
    left, top, right, bottom = box
    cut_y = int(top + (bottom - top) * (1 - cut))
    crop = src.crop((left, top, right, cut_y))
    s = min(W / float(crop.width), (H - 6) / float(crop.height))
    crop = crop.resize((max(1, int(crop.width * s)), max(1, int(crop.height * s))), Image.LANCZOS)
    front = crop.transpose(Image.FLIP_LEFT_RIGHT) if flip else crop
    big = crop.resize((int(crop.width * 1.12), int(crop.height * 1.12)), Image.LANCZOS).transpose(Image.FLIP_LEFT_RIGHT)
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    layer.alpha_composite(big, ((W - big.width) // 2 + back_shift // 3, 3))      # behind, bigger, the other way about
    layer.alpha_composite(front, ((W - front.width) // 2, H - front.height))
    return layer


def noise_field(shape, seed, sigma):
    """A smooth random field of the given shape, spread evenly over 0..1 (so a threshold is a share of the area)."""
    from PIL import ImageFilter
    r = np.random.RandomState(seed)
    img = Image.fromarray((r.rand(*shape) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sigma))
    a = np.asarray(img).astype(np.float32)
    order = a.ravel().argsort().argsort().reshape(a.shape)
    return order / float(a.size - 1)


def leafy_edges(layer, seed):
    """Cut the picture's outline into its alpha to the edges of the card: leaf-sized holes, thick toward the left and
    right edges, so that no straight edge stands out."""
    w, h = layer.size
    n = noise_field((h, w), seed, 4.0)
    x = np.arange(w, dtype=np.float32)
    d = np.minimum(x, w - 1 - x)[None, :]
    thr = 0.07 + 0.62 * np.exp(-d / 48.0)
    keep = np.clip((n - thr) / 0.06, 0, 1)
    a = np.asarray(layer.split()[3]).astype(np.float32) * keep
    out = layer.copy()
    out.putalpha(Image.fromarray(a.astype(np.uint8)))
    return out


def ragged_cap(layer, seed):
    """A round patch, with a ragged edge, cut from the dense middle of the composed bush: CH rows of the picture."""
    patch = layer.crop((60, 60, 452, 340)).resize((W, CH), Image.LANCZOS)
    r = np.random.RandomState(seed)
    ang = np.linspace(0, 2 * np.pi, 64, endpoint=False)
    rad = 1.0 + 0.10 * np.interp(np.linspace(0, 1, 512 * 4), np.linspace(0, 1, 65), np.append(r.randn(64), r.randn(1)[0]).clip(-2, 2))
    ys, xs = np.mgrid[0:CH, 0:W].astype(np.float32)
    dx, dy = (xs - W / 2) / (W / 2), (ys - CH / 2) / (CH / 2)
    th = (np.arctan2(dy, dx) + np.pi) / (2 * np.pi)
    lim = 0.9 * np.interp(th, np.linspace(0, 1, 65), 1.0 + 0.16 * np.append(r.randn(64), 0).clip(-2, 2))
    d = np.hypot(dx, dy)
    # leafy fringe: the edge is broken by a coarse noise of the crown's own alpha
    mask = np.clip((lim - d) / 0.06, 0, 1)
    holes = noise_field((CH, W), seed + 50, 3.0)
    mask = mask * np.clip((holes - 0.08 - 0.5 * np.clip(d - 0.5, 0, 1)) / 0.06, 0, 1)
    a = np.asarray(patch.split()[3]).astype(np.float32) / 255 * mask
    patch.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    return patch


def write_obj(path, name, rng, size, height):
    half = size / 2
    lines = ['# a bush: two crossed quads and two caps, as the trees, by scripts/aces/bushes.py',
             'vt 0.000000 0.375000', 'vt 1.000000 0.375000', 'vt 1.000000 1.000000', 'vt 0.000000 1.000000',
             'vt 0.000000 0.000000', 'vt 1.000000 0.000000', 'vt 1.000000 0.375000', 'vt 0.000000 0.375000']
    quads = []                                  # (corners, normals, first vt)
    a0 = rng.uniform(0, math.pi)
    for k in range(2):
        a = a0 + math.pi / 2 * k
        dx, dz = math.cos(a), math.sin(a)
        c, nm = [], []
        for side, h in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
            c.append((side * half * dx, -SINK + h * height, side * half * dz))
            nm.append((side * dx * 0.8, 0.6, side * dz * 0.8))
        quads.append((c, nm, 0))
    a1 = rng.uniform(0, math.pi)
    for yaw, lift, sc in ((a1, 0.60, 0.55), (a1 + 1.3, 0.80, 0.42)):    # two small caps, one over the other, domed by their normals
        dx, dz = math.cos(yaw), math.sin(yaw)
        px, pz = -dz, dx
        hw, hd = half * sc * 1.2, half * sc
        cy = lift * height
        tilt = math.sin(math.radians(18)) * hd
        c, nm = [], []
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            x, z = sx * hw * dx + sz * hd * px, sx * hw * dz + sz * hd * pz
            c.append((x, cy + sz * tilt, z))
            o = math.hypot(x, z) or 1.0
            n = (x / o * 0.8, 1.0, z / o * 0.8)
            l = math.sqrt(sum(q * q for q in n))
            nm.append(tuple(q / l for q in n))
        quads.append((c, nm, 4))
    for c, _, _ in quads:
        for p in c:
            lines.append('v %.6f %.6f %.6f' % p)
    for _, nm, _ in quads:
        for p in nm:
            lines.append('vn %.6f %.6f %.6f' % p)
    lines.append('usemtl mapobjects/bushes/%s/%s' % (name, name))
    for k, (_, _, t0) in enumerate(quads):
        v = [4 * k + 1 + j for j in range(4)]
        t = [t0 + 1 + j for j in range(4)]
        f = lambda a, b, c: 'f %d/%d/%d %d/%d/%d %d/%d/%d' % (v[a], t[a], v[a], v[b], t[b], v[b], v[c], t[c], v[c])
        lines += [f(0, 1, 2), f(0, 2, 3), f(0, 2, 1), f(0, 3, 2)]
    with open(path, 'w') as fp:
        fp.write('\n'.join(lines) + '\n')


def main():
    target = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces')
    trees = os.path.join(target, 'models', 'mapobjects', 'trees')
    out_root = os.path.join(target, 'models', 'mapobjects', 'bushes')
    made = {}                                   # (name, season, suffix) -> image
    for name, (tree, flip, shift, size, cut) in sorted(BUSHES.items()):
        summer = Image.open(os.path.join(trees, tree, tree + '.png')).convert('RGBA')
        box = crown_box(summer)
        seed = int(name[-1])
        for season in SEASONS:
            for suffix in ('', '_norm'):
                path = os.path.join(trees, tree, tree + season + suffix + '.png')
                if not os.path.exists(path):
                    continue
                src = Image.open(path).convert('RGBA')
                if suffix == '_norm':
                    src.putalpha(Image.open(os.path.join(trees, tree, tree + season + '.png')).convert('RGBA').split()[3])
                layer = leafy_edges(compose(src, box, shift, flip, cut, (0, 0, 0, 0)), seed)
                cap = ragged_cap(layer, seed)
                sheet = Image.new('RGBA', (W, BH + CH), (0, 0, 0, 0))
                sheet.paste(layer.resize((W, BH), Image.LANCZOS), (0, 0))
                sheet.paste(cap, (0, BH))
                if suffix == '_norm':
                    img = Image.new('RGBA', sheet.size, fgtrees.NORMAL_FLAT)
                    img.alpha_composite(sheet)
                    img.putalpha(255)
                else:
                    img = sheet
                made[(name, season, suffix)] = img
    # the colours, two thirds of the way to one green: summer's is a dark hedge green, the others' the four bushes' mean
    for season in SEASONS:
        means = {}
        for name in BUSHES:
            a = np.asarray(made[(name, season, '')]).astype(np.float32)
            m = (a[..., 3] > 128) & (a[..., :3].mean(axis=2) > 28)
            means[name] = a[..., :3][m].mean(axis=0)
        goal = np.array(TARGET, np.float32) if season == '' else np.exp(np.mean([np.log(v) for v in means.values()], axis=0))
        for name in BUSHES:
            gain = (goal / means[name]) ** PULL
            a = np.asarray(made[(name, season, '')]).astype(np.float32)
            a[..., :3] = np.clip(a[..., :3] * gain, 0, 255)
            made[(name, season, '')] = Image.fromarray(a.astype(np.uint8))
    for name, (tree, flip, shift, size, cut) in sorted(BUSHES.items()):
        d = os.path.join(out_root, name)
        if os.path.isdir(d):
            for f in os.listdir(d):
                os.remove(os.path.join(d, f))
        os.makedirs(d, exist_ok=True)
        for (n, season, suffix), img in made.items():
            if n == name:
                if suffix == '':
                    img = Image.fromarray(fgtrees.dilate(np.array(img)))
                img.save(os.path.join(d, name + season + suffix + '.png'), optimize=True)
        with open(os.path.join(d, name + '.mat'), 'w') as fp:
            fp.write('{\n\tdiffusemap mapobjects/bushes/%s/%s\n\troughness %g\n'
                     '\tspecularity 0.163265\n\tsurface "alpha_test"\n\talpha_test 0.5\n}\n' % (name, name, fgtrees.ROUGHNESS))
        Image.new('L', made[(name, '', '')].size, 0).save(os.path.join(d, name + '_spec.jpg'), quality=95)  # no highlight: a black specularmap
        write_obj(os.path.join(d, name + '.obj'), name, np.random.RandomState(900 + int(name[-1])), size, size * H / W)
        print(name, tree)


main()
