#!/usr/bin/env python3
"""The Albatros D.Va's rib tapes, which its wing skins paint as pale blue bars over the lozenge: painted out to a
faint lightening, as the Fokker D.VII's are.

    tapes.py [ACES_SOURCES]

Reads the two wing skins' upscales in albatros-d5a/up/ and writes each beside it as *_tapes_remacri-4x.png, which the
surfaces recipe takes for the wings' diffuse maps. Each tape is a short run of the tape's blue along a row of the
skin: it is filled from the lozenge on either side of it, and a little of the tape left over that. The tape along a
wing's edge, a long run, is left as it is. The relief's ribs are still found from the source's own tapes.
The wings' crosses, whose edges the upscale left ragged, are cut again: each one's black and its white border are
smoothed as shapes and laid back with a clean edge.
Run with Python's -I. A rerun writes the same bytes.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

S = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
UP = os.path.join(S, 'albatros-d5a/up')
TAPE = (114, 169, 185)          # the tapes' blue
NEAR = 42                       # how far from it a texel may be, in 0..255
WIDEST = 48                     # texels at 4096: a longer run is an edge's tape, or the skin's ground
LEFT = 0.16                     # how much of the tape stays
# each skin's crosses, as boxes in its 4096 texels
CROSSES = dict(left=[(600, 110, 1620, 1110), (1620, 3300, 2330, 4010)],
               right=[(2160, 50, 3170, 1050), (490, 3310, 1200, 4010)])
BLACK, WHITE = (44, 42, 40), (226, 224, 216)
SMOOTH = 5.0                    # texels: how far an edge's raggedness is smoothed away


def recut(rgb, box):
    """One cross, its black and its border cut again with clean edges."""
    x0, y0, x1, y1 = box
    part = rgb[y0:y1, x0:x1]
    lum, sat = part.mean(-1), part.max(-1) - part.min(-1)
    grey = sat < 40
    black = ndimage.binary_opening(grey & (lum < 90), iterations=4)
    lab, n = ndimage.label(black)
    if not n:
        return
    black = lab == 1 + int(np.argmax(ndimage.sum(black, lab, range(1, n + 1))))      # the cross alone
    black = ndimage.binary_fill_holes(black)
    near = ndimage.binary_dilation(black, iterations=60)
    white = ndimage.binary_opening(grey & (lum > 165) & near, iterations=3) | black
    white = ndimage.binary_fill_holes(white)
    for mask, colour in ((white, WHITE), (black, BLACK)):
        soft = ndimage.gaussian_filter(mask.astype(np.float32), SMOOTH)
        a = np.clip((soft - 0.5) * 4 + 0.5, 0, 1)[..., None]                         # an edge two texels soft
        # the upscale's own shading of the paint is kept, faintly
        shade = (ndimage.gaussian_filter(lum, 3) / max(float(np.median(lum[mask])), 1) - 1) * 0.25 + 1
        part[:] = part * (1 - a) + np.clip(np.array(colour, np.float32) * shade[..., None], 0, 255) * a


def runs(m):
    """Of the texels in the tape's colour, those in a run along their row short enough to be a rib's tape, with
    the nearest texel that is no tape to the left and to the right of each."""
    h, w = m.shape
    m = ndimage.binary_dilation(m, structure=np.ones((1, 7), bool))          # its blended edges too
    cols = np.broadcast_to(np.arange(w), (h, w))
    left = np.maximum.accumulate(np.where(~m, cols, -1), axis=1)             # the nearest texel that is no tape
    right = np.minimum.accumulate(np.where(~m, cols, w)[:, ::-1], axis=1)[:, ::-1]
    return m & (left >= 0) & (right < w) & (right - left - 1 <= WIDEST)


def soften(rgb):
    h, w = rgb.shape[:2]
    m = np.linalg.norm(rgb - np.array(TAPE, np.float32), axis=-1) < NEAR
    m = ndimage.binary_dilation(m, structure=np.ones((1, 7), bool))          # its blended edges too
    cols = np.broadcast_to(np.arange(w), (h, w))
    left = np.maximum.accumulate(np.where(~m, cols, -1), axis=1)             # the nearest texel that is no tape
    right = np.minimum.accumulate(np.where(~m, cols, w)[:, ::-1], axis=1)[:, ::-1]
    run = m & (left >= 0) & (right < w) & (right - left - 1 <= WIDEST)
    rows = np.broadcast_to(np.arange(h)[:, None], (h, w))
    a, b = rgb[rows, np.clip(left, 0, w - 1)], rgb[rows, np.clip(right, 0, w - 1)]
    t = ((cols - left) / np.maximum(right - left, 1))[..., None]
    fill = a * (1 - t) + b * t
    fill = fill * (1 - LEFT) + np.array(TAPE, np.float32) * LEFT
    out = rgb.copy()
    out[run] = fill[run]
    return out, int(run.sum())


def main():
    for side in ('left', 'right'):
        src = os.path.join(UP, 'Albatros_DVa_%s_wings_remacri-4x.png' % side)
        rgb = np.asarray(Image.open(src).convert('RGB'), np.float32)
        out, n = soften(rgb)
        for box in CROSSES[side]:
            recut(out, box)
        path = os.path.join(UP, 'Albatros_DVa_%s_wings_tapes_remacri-4x.png' % side)
        Image.fromarray(np.round(out).astype(np.uint8), 'RGB').save(path)
        print('%s: %d texels of tape softened' % (path, n))


if __name__ == '__main__':
    main()
