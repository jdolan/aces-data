#!/usr/bin/env python3
"""The SPAD S.XIII's cockpit in its own colours: doped linen walls and a painted tank.

    cockpit.py [ACES_SOURCES]

The package's interior skin (DENTRO) paints the cockpit's walls as a dark red, streaked wood and the tank ahead of
the stick a pale blue. A SPAD XIII's walls are the inside of its unpainted doped linen, a pale cream-buff, and its
tank is painted metal. Here those two are repainted, of the package's skin and of its upscale alike, into spad13/up/:

- DENTRO_plain.png: at the package's size, which the surfaces recipe reads the relief from.
- DENTRO_plain_ultrasharp-4x.png: at 2048, which the diffuse map is made from.

The skin is a few islands, one a material. An island is taken by its hue: one that is mostly dark red is the walls,
one that is mostly blue is the tank, and each is repainted whole, so that the wood's yellow streaks go with the red.
The walls keep their light and dark at a fraction of its contrast, and only its broad part, so that no grain of the
wood is left in the linen; the tank keeps all of its shading. The board, the seat, the floor and the metal are not
touched. Run with Python's -I. Every step is a function of the source alone: a rerun writes the same bytes.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

S = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
X = os.path.join(S, 'spad13/x/SPAD XIII/objects')
UP = os.path.join(S, 'spad13/up')

LINEN = (176, 164, 134)             # the inside of doped linen, unpainted: a cream-buff
PAINT = (104, 110, 96)              # the tank: a dull grey-green paint
CONTRAST = 0.3                      # of the walls' own light and dark, how much the linen keeps
SPREAD = 0.12                       # and the most it is lighter or darker by: the wood's yellow patches are far lighter
BROAD = 6.0                         # texels at 512 px: the walls' light and dark finer than this is the wood's grain
MOST = 0.5                          # an island is the walls, or the tank, when this much of it is of that hue

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def islands(rgb, alpha):
    """The skin's islands, labelled: its texels that are not the blank white between them."""
    inked = (rgb.min(-1) < 0.97) & (alpha > 0.5)
    return ndimage.label(inked)


def repaint(rgb, alpha, k):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    red = (r > 2.2 * g) & (r > 2.2 * b)                 # the walls' dark red: the board's amber is r < 2 g
    blue = (b > 1.15 * r) & (b > 1.05 * g)              # the tank's pale blue
    labels, count = islands(rgb, alpha)
    lum = rgb @ LUMA
    out = rgb.copy()
    index = np.arange(1, count + 1)
    size = ndimage.sum(np.ones_like(lum), labels, index)
    for hue, colour, contrast, spread, broad in ((red, LINEN, CONTRAST, SPREAD, BROAD * k),
                                                 (blue, PAINT, 1.0, 0.5, 0.0)):
        share = ndimage.sum(hue, labels, index) / np.maximum(size, 1)
        mask = np.isin(labels, index[(share > MOST) & (size > 64 * k * k)])
        if not mask.any():
            continue
        shade = lum
        if broad:   # the broad part of its light and dark alone, taken within the island
            w = ndimage.gaussian_filter(mask.astype(np.float32), broad)
            shade = ndimage.gaussian_filter(np.where(mask, lum, 0).astype(np.float32), broad) / np.maximum(w, 1e-6)
        ratio = shade[mask] / max(float(np.median(lum[mask])), 1e-6)
        ratio = np.clip(1 + contrast * (ratio - 1), 1 - spread, 1 + spread)
        out[mask] = np.clip(np.array(colour, np.float32)[None] / 255 * ratio[:, None], 0, 1)
    return out


def plain(src, out):
    img = Image.open(src).convert('RGBA')
    a = np.asarray(img, np.float32) / 255
    new = repaint(np.ascontiguousarray(a[..., :3]), a[..., 3], img.size[0] / 512.0)
    new = Image.fromarray(np.round(new * 255).astype(np.uint8))
    new.putalpha(img.getchannel('A'))
    new.save(out)
    print(out)


def main():
    plain(os.path.join(X, 'DENTRO.png'), os.path.join(UP, 'DENTRO_plain.png'))
    plain(os.path.join(UP, 'DENTRO_ultrasharp-4x.png'), os.path.join(UP, 'DENTRO_plain_ultrasharp-4x.png'))


if __name__ == '__main__':
    main()
