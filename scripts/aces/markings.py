#!/usr/bin/env python3
"""
Redraws a black iron cross (a cross pattee) in a texture with smooth edges, at the proportions and place of
the one that is there, where an upscale or a low source has left its edges stepped or ragged.

    redraw(image, box)        image a (h, w, 3) uint8 array, box (x0, y0, x1, y1) holding one black cross
                              and some of the field about it

Imported by the aircraft's scripts; needs numpy, scipy and Pillow.
"""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SS = 4          # drawn this much larger, then averaged down


def _run(line):
    """The length and middle of the black in a line of booleans."""
    at = np.nonzero(line)[0]
    return (len(at), (at[0] + at[-1] + 1) / 2.0) if len(at) else (0, 0.0)


def _measure(shape):
    """A cross's middle, half-lengths, and its arms' half-widths near their ends and at their waists."""
    ys, xs = np.nonzero(shape)
    left, right, top, bottom = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    cx, cy = (left + right) / 2.0, (top + bottom) / 2.0
    lx, ly = (right - left) / 2.0, (bottom - top) / 2.0

    def across(d, vertical):
        k = int(round((cy if vertical else cx) + d))
        return _run(shape[k, :] if vertical else shape[:, k])[0] / 2.0

    inset = max(2.0, 0.04 * min(lx, ly))
    end = np.mean([across(s * (ly - inset), True) for s in (1, -1)] + [across(s * (lx - inset), False) for s in (1, -1)])
    waist = np.mean([across(s * ly * 0.45, True) for s in (1, -1)] + [across(s * lx * 0.45, False) for s in (1, -1)])
    return cx, cy, lx, ly, min(waist, end), end


def _draw(size, measures):
    """The coverage (h, w, 1) of a cross of these measures: concave arms from a square waist."""
    cx, cy, lx, ly, waist, end = measures
    h, w = size
    mask = Image.new('L', (w * SS, h * SS), 0)
    points = []
    for turn in range(4):
        length = lx if turn % 2 == 0 else ly
        d = np.linspace(waist, length, 24)
        half = waist + (end - waist) * ((d - waist) / (length - waist)) ** 2
        arm = list(zip(d, half)) + list(zip(d[::-1], -half[::-1]))
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[turn]
        points += [((cx + c * u - s * v) * SS, (cy + s * u + c * v) * SS) for u, v in arm]
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return np.asarray(mask.resize((w, h), Image.BOX), float)[..., None] / 255.0


def redraw(image, box):
    """Redraws the cross in box, and the white border about it if it has one, in place; returns its
    middle and half-length, in texels."""
    x0, y0, x1, y1 = box
    a = image[y0:y1, x0:x1].astype(float)
    lum, spread = a.mean(-1), a.max(-1) - a.min(-1)
    dark = lum < 80
    label, n = ndimage.label(dark)
    if not n:
        raise ValueError('no cross in %s' % (box,))
    cross = label == 1 + int(np.argmax(ndimage.sum(dark, label, range(1, n + 1))))
    cx, cy, lx, ly, waist, end = inner = _measure(cross)

    # a white border: what is white and joined to the cross, within a fifth of an arm of it
    white = (lum > 175) & (spread < 45) & ndimage.binary_dilation(cross, iterations=max(int(0.2 * min(lx, ly)), 2))
    whole = ndimage.binary_fill_holes(cross | white)
    bordered = whole.sum() > 1.25 * cross.sum() and white.sum() > 0.5 * (whole & ~cross).sum()
    if not bordered:
        whole = cross

    # the field, from what lies about the old cross and its rough edge, goes over them
    old = ndimage.binary_dilation(whole, iterations=max(int(0.05 * min(lx, ly)), 2))
    _, (iy, ix) = ndimage.distance_transform_edt(old, return_indices=True)
    out = a.copy()
    out[old] = a[iy[old], ix[old]]

    if bordered:
        k = _draw(lum.shape, _measure(whole))
        out = out * (1 - k) + np.median(a[white & ~cross], axis=0) * k
    k = _draw(lum.shape, inner)
    out = out * (1 - k) + np.median(a[cross], axis=0) * k
    image[y0:y1, x0:x1] = np.clip(out, 0, 255).round().astype(np.uint8)
    return (x0 + cx, y0 + cy), (lx + ly) / 2.0
