#!/usr/bin/env python3
"""
Cleans the crosses of the Albatros B.II's skin, after the skin is upscaled (4096 px: upscale4096.py with remacri-4x):
each cross sits on a white square with a dirty edge and its stair-stepped edge is the source's own pixels.

    crosses.py UPSCALED.png OUT.png

The source's sheet (the model's texture.png, 2048 px) says where the crosses are and what shape they have. Each
cross's window is filled with the fabric about it (a harmonic fill, grained from the upscale's own fabric), and the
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


def harmonic(window, mask, steps=400):
    """`window` (h, w, 3) with the texels under `mask` filled smoothly from those about it."""
    out = window.copy()
    out[mask] = window[~mask].mean(0)
    for _ in range(steps):
        blur = ndimage.uniform_filter(out, size=(3, 3, 1), mode='nearest')
        out[mask] = blur[mask]
    return out


def main():
    up_path, out_path = sys.argv[1:3]
    src = np.asarray(Image.open(SOURCE).convert('RGB'))
    up = np.asarray(Image.open(up_path).convert('RGB')).astype(np.float32)
    k = up.shape[0] / SHEET
    out = up.copy()
    lum_src = src.astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)
    for y0, y1, x0, x1 in crosses(src):
        half = max(y1 - y0, x1 - x0) // 2 + MARGIN
        cy, cx = (y0 + y1) // 2, (x0 + x1) // 2
        cy, cx = min(max(cy, half), SHEET - half), min(max(cx, half), SHEET - half)
        y0, y1, x0, x1 = cy - half, cy + half, cx - half, cx + half
        # the cross, made symmetric (the source's is hand-cut) and smoothed at the source's size so that its
        # stairs go, then at the upscale's
        dark = (lum_src[y0:y1, x0:x1] < 110).astype(np.float32)
        dark = sum(np.rot90(m, r) for m in (dark, dark.T) for r in range(4)) / 8
        smooth = ndimage.gaussian_filter(dark, 1.6)
        big = ndimage.zoom(smooth, k, order=3)
        gy0, gy1, gx0, gx1 = [int(round(v * k)) for v in (y0, y1, x0, x1)]
        big = big[:gy1 - gy0, :gx1 - gx0]
        cross = np.clip((big - 0.40) / 0.2, 0, 1)
        dist = ndimage.distance_transform_edt(big < 0.5) / k            # source pixels from the cross
        edge = np.clip(EDGE + 0.5 - dist, 0, 1)
        win = up[gy0:gy1, gx0:gx1]
        mask = np.ones(win.shape[:2], bool)
        pad = int(round((MARGIN - 6) * k))
        mask[pad:-pad, pad:-pad] = True
        ring = np.zeros_like(mask)
        ring[:6, :] = ring[-6:, :] = ring[:, :6] = ring[:, -6:] = True
        fill = harmonic(win, ~ring)
        # grain: the upscale's own fabric, high-passed, from the window's neighbour
        shift = (x1 - x0) * k * 1.0
        sx = int(gx0 - shift) if gx0 - shift > 0 else int(gx1 + shift - 0)
        if sx + (gx1 - gx0) <= up.shape[1] and sx >= 0:
            patch = up[gy0:gy1, sx:sx + (gx1 - gx0)]
            if patch.shape == win.shape:
                high = patch - ndimage.gaussian_filter(patch, (6, 6, 0))
                fill = fill + high * 0.8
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
