#!/usr/bin/env python3
"""Make aces' apple tree, for the villages' orchards, from FlightGear's elm (fgtrees.py's elm2).

An old apple stands low: a short trunk, forked, and a broad round crown about as wide as it is tall. elm2's picture has that
fork and an open, rounded crown, and its spring picture has blossom. The picture is squashed to the apple's proportions
(its width 1.16 of its height), so that the trunk is short and the crown broad; two upright quads cross, as the trees do, and
a second copy of the crown, flipped, fills it out behind the first, and two small caps lie nearly level over the crown's middle, as the bushes' do, to show from above, which is how an orchard is
mostly seen. One unit high, on its origin, so that the game scales it. Each season's picture and normal map are made from
elm2's of the same season, so the apple turns with the other trees: blossom in spring, bare in winter. 16 triangles.

512 x 512: the upright, 512 x 340, above the cap, 512 x 172.

Usage: python3 -I scripts/aces/apple.py [target/aces]
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fgtrees

SOURCE = 'elm2'
NAME = 'apple1'
W, UH, CH = 512, 340, 172
ASPECT = 1.16                    # width over height
SEASONS = ('', '-autumn', '-spring', '-winter')


def noise_field(shape, seed, sigma):
    r = np.random.RandomState(seed)
    img = Image.fromarray((r.rand(*shape) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sigma))
    a = np.asarray(img).astype(np.float32)
    order = a.ravel().argsort().argsort().reshape(a.shape)
    return order / float(a.size - 1)


def squash(img, box):
    """The tree's box, to the upright's size: the trunk shortens and the crown broadens."""
    up = img.crop(box).resize((W, UH), Image.LANCZOS)
    # a second copy of the crown behind the first, flipped, a little larger and lower, fills what an elm leaves open
    top = up.crop((0, 0, W, int(UH * 0.66)))
    back = top.transpose(Image.FLIP_LEFT_RIGHT)
    back = back.resize((int(W * 1.06), int(back.height * 1.06)), Image.LANCZOS)
    layer = Image.new('RGBA', (W, UH), (0, 0, 0, 0))
    layer.alpha_composite(back, (-(back.width - W) // 2, 14))
    layer.alpha_composite(up)
    return layer


def cap_of(upright, seed):
    """A round patch with a ragged edge from the dense middle of the crown."""
    patch = upright.crop((70, 40, 442, 230)).resize((W, CH), Image.LANCZOS)
    r = np.random.RandomState(seed)
    ys, xs = np.mgrid[0:CH, 0:W].astype(np.float32)
    dx, dy = (xs - W / 2) / (W / 2), (ys - CH / 2) / (CH / 2)
    th = (np.arctan2(dy, dx) + np.pi) / (2 * np.pi)
    lim = 0.9 * np.interp(th, np.linspace(0, 1, 65), 1.0 + 0.16 * np.append(r.randn(64), 0).clip(-2, 2))
    d = np.hypot(dx, dy)
    mask = np.clip((lim - d) / 0.06, 0, 1)
    holes = noise_field((CH, W), seed + 50, 3.0)
    mask = mask * np.clip((holes - 0.08 - 0.5 * np.clip(d - 0.5, 0, 1)) / 0.06, 0, 1)
    a = np.asarray(patch.split()[3]).astype(np.float32) / 255 * mask
    patch.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    return patch


def write_obj(path):
    half = ASPECT / 2
    lines = ['# an apple tree: two crossed quads and two caps, as the trees, by scripts/aces/apple.py',
             'vt 0.000000 %.6f' % (CH / 512.0), 'vt 1.000000 %.6f' % (CH / 512.0), 'vt 1.000000 1.000000', 'vt 0.000000 1.000000',
             'vt 0.000000 0.000000', 'vt 1.000000 0.000000', 'vt 1.000000 %.6f' % (CH / 512.0), 'vt 0.000000 %.6f' % (CH / 512.0)]
    quads = []
    for k in range(2):
        a = math.pi / 4 + math.pi / 2 * k
        dx, dz = math.cos(a), math.sin(a)
        c, nm = [], []
        for side, h in ((-1, 0), (1, 0), (1, 1), (-1, 1)):
            c.append((side * half * dx, h, side * half * dz))
            nm.append((side * dx * 0.8, 0.6, side * dz * 0.8))
        quads.append((c, nm, 0))
    for yaw, lift, sc in ((0.3, 0.62, 0.48), (1.6, 0.80, 0.34)):
        dx, dz = math.cos(yaw), math.sin(yaw)
        px, pz = -dz, dx
        hw, hd = ASPECT / 2 * sc * 1.2, ASPECT / 2 * sc
        tilt = math.sin(math.radians(18)) * hd
        c, nm = [], []
        for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            x, z = sx * hw * dx + sz * hd * px, sx * hw * dz + sz * hd * pz
            c.append((x, lift + sz * tilt, z))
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
    lines.append('usemtl mapobjects/trees/%s/%s' % (NAME, NAME))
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
    out = os.path.join(trees, NAME)
    os.makedirs(out, exist_ok=True)
    summer = Image.open(os.path.join(trees, SOURCE, SOURCE + '.png')).convert('RGBA')
    box = summer.getchannel('A').point(lambda v: 255 if v > 128 else 0).getbbox()
    for season in SEASONS:
        for suffix in ('', '_norm'):
            path = os.path.join(trees, SOURCE, SOURCE + season + suffix + '.png')
            if not os.path.exists(path):
                continue
            src = Image.open(path).convert('RGBA')
            alpha_of = Image.open(os.path.join(trees, SOURCE, SOURCE + season + '.png')).convert('RGBA').getchannel('A')
            if suffix == '_norm':
                src.putalpha(alpha_of)
            up = squash(src, box)
            cap = cap_of(squash(Image.open(os.path.join(trees, SOURCE, SOURCE + season + '.png')).convert('RGBA'), box), 7) \
                if suffix == '_norm' else cap_of(up, 7)
            if suffix == '_norm':                     # the normals follow the same patch: cut from the normal's own upright
                capn = up.crop((70, 40, 442, 230)).resize((W, CH), Image.LANCZOS)
                capn.putalpha(cap.getchannel('A'))
                cap = capn
            sheet = Image.new('RGBA', (W, UH + CH), (0, 0, 0, 0))
            sheet.paste(up, (0, 0))
            sheet.paste(cap, (0, UH))
            if suffix == '_norm':
                img = Image.new('RGBA', sheet.size, fgtrees.NORMAL_FLAT)
                img.alpha_composite(sheet)
                img.putalpha(255)
            else:
                img = Image.fromarray(fgtrees.dilate(np.array(sheet)))
            img.save(os.path.join(out, NAME + season + suffix + '.png'), optimize=True)
    with open(os.path.join(out, NAME + '.mat'), 'w') as fp:
        fp.write('{\n\tdiffusemap mapobjects/trees/%s/%s\n\troughness %g\n'
                 '\tspecularity 0.163265\n\tsurface "alpha_test"\n\talpha_test 0.5\n}\n' % (NAME, NAME, fgtrees.ROUGHNESS))
    Image.new('L', (8, 8), 0).save(os.path.join(out, NAME + '_spec.jpg'), quality=95)  # no highlight: a black specularmap
    write_obj(os.path.join(out, NAME + '.obj'))
    print(NAME, 'from', SOURCE)


main()
