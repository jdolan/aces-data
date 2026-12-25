#!/usr/bin/env python3
"""The Albatros D.Va's rib tapes, which its wing skins paint as pale blue bars over the lozenge: painted out to a
faint lightening, as the Fokker D.VII's are.

    tapes.py [ACES_SOURCES]

Reads the two wing skins' upscales in albatros-d5a/up/ and writes each beside it as *_tapes_remacri-4x.png, which the
surfaces recipe takes for the wings' diffuse maps. Each tape is a short run of the tape's blue along a row of the
skin: it is filled from the lozenge on either side of it, and a little of the tape left over that. The tape along a
wing's edge, a long run, is left as it is. The relief's ribs are still found from the source's own tapes.
Run with Python's -I. A rerun writes the same bytes.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

S = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
UP = os.path.join(S, 'albatros-d5a/up')
TAPE = (114, 169, 185)          # the tapes' blue
NEAR = 34                       # how far from it a texel may be, in 0..255
WIDEST = 48                     # texels at 4096: a longer run is an edge's tape, or the skin's ground
LEFT = 0.16                     # how much of the tape stays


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


for side in ('left', 'right'):
    src = os.path.join(UP, 'Albatros_DVa_%s_wings_remacri-4x.png' % side)
    rgb = np.asarray(Image.open(src).convert('RGB'), np.float32)
    out, n = soften(rgb)
    path = os.path.join(UP, 'Albatros_DVa_%s_wings_tapes_remacri-4x.png' % side)
    Image.fromarray(np.round(out).astype(np.uint8), 'RGB').save(path)
    print('%s: %d texels of tape softened' % (path, n))
