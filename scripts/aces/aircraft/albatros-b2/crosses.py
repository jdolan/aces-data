#!/usr/bin/env python3
"""
Cleans the crosses of the Albatros B.II's skin, after the skin is upscaled (4096 px: upscale4096.py with remacri-4x):
each cross sits on a white square with a dirty edge and its stair-stepped edge is the source's own pixels.

    crosses.py UPSCALED.png OUT.png

The source's sheet (the model's texture.png, 2048 px) says where the crosses are and what shape they have. Each
cross's window is filled with the fabric about it (a harmonic fill from the fabric about it; acsurfaces.py lays the weave and grain after), and the
cross is drawn into it from its own smoothed outline, black, with a narrow white edge in place of the square.
Run with Python's -I; needs numpy, scipy and Pillow.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

SOURCE = os.path.expanduser('~/Coding/aces-sources/albatros-dl/x/Albatros-BII/Models/texture.png')
SHEET = 2048
TYRE_FROM = 1690            # the sheet's last rows are the tyre, the engine's and the instruments' pictures
MARGIN = 26                 # the window about a cross, in source pixels
EDGE = 5.0                  # the white edge about a cross, in source pixels
BLACK = np.array((20, 18, 17), np.float32)
WHITE = np.array((232, 229, 218), np.float32)


def crosses(src):
    """The windows (y0, y1, x0, x1), in source pixels, of the sheet's crosses."""
    lum = src[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
    dark = lum[:TYRE_FROM] < 70
    label, n = ndimage.label(dark)
    found = []
    for i, box in enumerate(ndimage.find_objects(label), 1):
        h, w = box[0].stop - box[0].start, box[1].stop - box[1].start
        if (label[box] == i).sum() > 1200 and 60 < h < 260 and 0.8 < h / w < 1.25:
            found.append((box[0].start, box[0].stop, box[1].start, box[1].stop))
    return found


def harmonic(window, mask, known, steps=400):
    """`window` (h, w, 3) with the texels under `mask` filled smoothly from the `known` ones about it."""
    out = window.copy()
    out[mask] = window[known].mean(0)
    for _ in range(steps):
        blur = ndimage.uniform_filter(out, size=(3, 3, 1), mode='nearest')
        out[mask] = blur[mask]
    return out


HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
# Varnished plywood, honey to orange-brown, as the Sk 1 at Malmen and the Vienna B.II show it
# ("Albatros B.II (Sk-1) 04 (7713136876).jpg", "Albatros B.II im HGM Wien 2011.jpg" on Wikimedia Commons); the fabric,
# of the wings, fin, rudder and tailplane, cream-yellow as theirs, and not the sheet's grey-white.
VARNISH = np.array((150.0, 97.0, 50.0), np.float32)
FABRIC = np.array((1.05, 1.01, 0.86), np.float32)
WOOD, CLOTH = r'/fuselage$', r'/(ailes[HB2]|aileron[DG]|direction|profondeur)$'


def fin_triangles():
    """The texture triangles of the fin: the faces of tail.obj on the fuselage's part of the sheet that stand over the
    fuselage's top (more than 0.45 up). Read from the shipped OBJ, which finishes.py has already given its parts."""
    path = os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-b2', 'tail.obj')
    if not os.path.exists(path):
        return []
    v, vt, tris, material = [], [], [], None
    for line in open(path):
        p = line.split()
        if line.startswith('v '):
            v.append([float(a) for a in p[1:4]])
        elif line.startswith('vt '):
            vt.append((float(p[1]), float(p[2])))
        elif line.startswith('usemtl '):
            material = p[1]
        elif line.startswith('f ') and material in ('aircraft/albatros-b2/texture_fuselage', 'aircraft/albatros-b2/texture_tail'):
            c = [q.split('/') for q in p[1:]]
            if np.mean([v[int(q[0]) - 1][1] for q in c]) > 0.45:
                for k in range(1, len(c) - 1):
                    tris.append(tuple(vt[int(c[i][1]) - 1] for i in (0, k, k + 1)))
    return tris


def tint(up):
    """The upscaled sheet's fuselage in varnished plywood and its fabric in cream, by where each part lies on it."""
    import re
    sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
    import acsurfaces
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'albatros-b2.py'))
    h, w = up.shape[:2]
    wood, cloth = np.zeros((h, w), bool), np.zeros((h, w), bool)
    rudder = np.zeros((h, w), bool)
    other = np.zeros((h, w), bool)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        if re.search(WOOD, path):
            wood |= acsurfaces.draw_mask(tris, w, h)
        elif re.search(CLOTH, path):
            cloth |= acsurfaces.draw_mask(tris, w, h)
            if re.search(r'direction', path):
                rudder |= acsurfaces.draw_mask(tris, w, h)
        else:
            other |= acsurfaces.draw_mask(tris, w, h)
    fin = fin_triangles()
    if fin:                         # the fin is fabric on the Sk 1: its faces, in the fuselage's part of the sheet, are the cloth's
        f = acsurfaces.draw_mask(fin, w, h)
        wood &= ~ndimage.binary_dilation(f, iterations=2)
        cloth |= f
        rudder |= f
    wood = ndimage.binary_dilation(wood, iterations=4)
    cloth = ndimage.binary_dilation(cloth & ~wood, iterations=4)
    lum = up @ np.array([0.299, 0.587, 0.114], np.float32)
    bare = ~ndimage.binary_dilation(wood | cloth | other, iterations=2)
    ground = np.abs(up - np.median(up[bare], axis=0)).max(2) < 40        # the sheet's bare ground, by its colour
    ply = np.clip(lum / max(float(np.median(lum[wood])), 1.0), 0.35, 1.6)[..., None]
    up[wood] = np.clip(VARNISH[None] * ply[wood] ** 1.1, 0, 255)
    # the linen's brown streaks nearly gone (the Sk 1's linen is clean): each texel half way to the
    # cloth about it, a blur within the cloth alone, wider than the patches (some 400 texels)
    weight = ndimage.gaussian_filter(cloth.astype(np.float32), 320)
    about = np.stack([ndimage.gaussian_filter(up[..., i] * cloth, 320) for i in range(3)], -1) / np.maximum(weight, 1e-3)[..., None]
    up[cloth] = (0.12 * up + 0.88 * about)[cloth]
    # the cloth runs on past its parts' edges: the wings' leading edges' faces reach some 50 texels (of 4096) into the
    # sheet's bare ground between the upper side's part and the under side's, where a pale scalloped strip was drawn,
    # which showed as a ragged band along the edge
    spill = (ndimage.distance_transform_edt(~cloth) < 72 * w / 4096) & ~cloth & ground & ~ndimage.binary_dilation(wood | other, iterations=6)
    up[spill] = about[spill]
    cloth = cloth | spill
    # the rudder and fin, whose painted rib shadows band them: nearly all the way (the Sk 1's are plain cloth)
    rudder = ndimage.binary_dilation(rudder, iterations=4) & cloth
    up[rudder] = (0.3 * up + 0.7 * about)[rudder]
    up[cloth] = np.clip(up[cloth] * FABRIC[None], 0, 255)
    # the plywood's panel joints and the nail lines beside them: faint, a darker line a texel or two wide and rows of
    # dots, across the fuselage every 0.47 of the sheet's width a hundredth
    xs = np.arange(w)[None, :]
    ys = np.arange(h)[:, None]
    gap = int(round(w * 0.115))
    near = (xs - 300) % gap
    seam = wood & (np.minimum(near, gap - near) < max(2, w // 2000))
    nails = wood & (np.abs(np.minimum(near, gap - near) - w // 280) < max(2, w // 2000)) & (ys % max(8, w // 150) < max(2, w // 2000))
    up[seam] *= 0.90
    up[nails] *= 0.84
    return up


def main():
    up_path, out_path = sys.argv[1:3]
    src = np.asarray(Image.open(SOURCE).convert('RGB'))
    up = np.asarray(Image.open(up_path).convert('RGB')).astype(np.float32)
    up = tint(up)
    k = up.shape[0] / SHEET
    out = up.copy()
    lum_src = src.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
    for y0, y1, x0, x1 in crosses(src):
        half = max(y1 - y0, x1 - x0) // 2 + MARGIN
        cy, cx = (y0 + y1) // 2, (x0 + x1) // 2
        cy, cx = min(max(cy, half), SHEET - half), min(max(cx, half), SHEET - half)
        y0, y1, x0, x1 = cy - half, cy + half, cx - half, cx + half
        # the cross, drawn afresh: the source's is hand-cut, and its outline, however smoothed, wobbles. Its measures
        # are the source's (the arms' length, and their half-width at 0.5, 0.7 and 0.9 of it, of the eight ways it
        # can be turned and flipped together); its outline is a curve through them, half-width = a + b * t^p
        dark = (lum_src[y0:y1, x0:x1] < 110).astype(np.float32)
        dark = sum(np.rot90(m, r) for m in (dark, dark.T) for r in range(4)) / 8 > 0.5
        reach = np.nonzero(dark[half])[0]
        length = (reach.max() - reach.min() + 1) / 2
        w5, w7, w9 = [dark[:, half + int(round(f * length))].sum() / 2 for f in (0.5, 0.7, 0.9)]
        ratio = (w9 - w5) / max(w7 - w5, 0.25)
        power = min(np.arange(1.0, 4.01, 0.05), key=lambda q: abs((0.9 ** q - 0.5 ** q) / (0.7 ** q - 0.5 ** q) - ratio))
        grow = (w9 - w5) / (0.9 ** power - 0.5 ** power)
        waist = max(w5 - grow * 0.5 ** power, 1.0)
        gy0, gy1, gx0, gx1 = [int(round(v * k)) for v in (y0, y1, x0, x1)]
        yy, xx = np.mgrid[0:gy1 - gy0, 0:gx1 - gx0].astype(np.float32)
        yy, xx = np.abs(yy + 0.5 - (gy1 - gy0) / 2) / k, np.abs(xx + 0.5 - (gx1 - gx0) / 2) / k      # in source pixels
        far, near = np.maximum(xx, yy), np.minimum(xx, yy)
        inside = (far <= length) & (near <= waist + grow * (far / length) ** power)
        big = ndimage.gaussian_filter(inside.astype(np.float32), 0.9)
        cross = np.clip((big - 0.25) / 0.5, 0, 1)
        dist = ndimage.distance_transform_edt(big < 0.5) / k            # source pixels from the cross
        edge = np.clip(EDGE + 0.5 - dist, 0, 1)
        win = up[gy0:gy1, gx0:gx1]
        mask = np.ones(win.shape[:2], bool)
        pad = int(round((MARGIN - 6) * k))
        mask[pad:-pad, pad:-pad] = True
        ring = np.zeros_like(mask)
        ring[:6, :] = ring[-6:, :] = ring[:, :6] = ring[:, -6:] = True
        # the fabric about it alone: a window beside a metal island must not take the metal's colour
        median = np.median(win[ring], axis=0)
        known = ring & (np.abs(win - median).max(2) < 18)
        fill = harmonic(win, ~ring, known)
        tone = (fill.mean(2, keepdims=True) / max(float(fill.mean()), 1.0))
        white = WHITE[None, None] * np.clip(tone, 0.7, 1.15)
        img = fill * (1 - edge[..., None]) + white * edge[..., None]
        img = img * (1 - cross[..., None]) + (BLACK[None, None] * (0.8 + 0.4 * np.clip(tone, 0.8, 1.2))) * cross[..., None]
        out[gy0:gy1, gx0:gx1] = img
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))
    img.save(out_path)
    # acsurfaces.py takes each map's size from the diffuse that is shipped: seed it at the upscale's
    data = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')
    for path in ('target/aces/models/aircraft/albatros-b2/texture.jpg', 'src/aces/aircraft/albatros-b2/texture.jpg'):
        if Image.open(os.path.join(data, path)).size != img.size:
            img.save(os.path.join(data, path), quality=95, subsampling=0)
    print('cleaned the crosses of', out_path)


if __name__ == '__main__':
    main()
