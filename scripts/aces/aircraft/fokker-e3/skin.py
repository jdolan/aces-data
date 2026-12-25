#!/usr/bin/env python3
"""
Lays the Fokker E.III's linen afresh in its clean skin, src/aces/aircraft/fokker-e3/texture.jpg.

The source drew its linen as a weave whose threads are two to three centimetres apart on the aircraft, a sackcloth
that shows from every distance, and shaded each island dark toward its edges, which the detail then took for dirt in
crevices: the wings' tops came out in broad smeared bands. Clear-doped linen, in every photograph, is one even cream
whose weave can't be seen from a wing's length away. So each linen texel that the source drew tan takes one cream,
with a weave of single texels, 2% deep, and a little unevenness of dope over half a metre. The crosses and their
white fields, and all that is not linen, stay as they were.

    skin.py

Run it before acsurfaces.py build, with Python's -I; needs numpy, scipy and Pillow. Where the tan was is kept beside
this script as linen.png, from the first run, and a skin whose linen is laid already is left alone.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from acmaps import noise

SOURCE = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'src', 'aces', 'aircraft', 'fokker-e3'))
LINEN = 1                               # the class map's index of linen
CREAM = (192.0, 176.0, 140.0)           # clear-doped linen, as the replicas' photographs show it
WEAVE, DOPE = 0.02, 0.015               # how deep the threads are drawn, and the dope's unevenness


def tan(rgb):
    """Where the source drew its linen's tan, and not a cross or its white field."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    return (r - b > 22) & (r > g) & (g > b) & (r > 70)


def main():
    path, kept = os.path.join(SOURCE, 'texture.jpg'), os.path.join(HERE, 'linen.png')
    rgb = np.asarray(Image.open(path).convert('RGB'), float)
    if not os.path.exists(kept):                # where the source's tan was, kept from the first run for every later
        linen = np.asarray(Image.open(os.path.join(SOURCE, 'texture_class.png'))) == LINEN
        where = ndimage.binary_opening(tan(rgb) & linen, iterations=2)      # a cross's soft edge is not linen
        Image.fromarray(where).save(kept, optimize=True)
    where = np.asarray(Image.open(kept).convert('1'))
    shape = rgb.shape[:2]
    tone = 1 + WEAVE * (noise(shape, (0.6, 5), 1915) + noise(shape, (5, 0.6), 1916)) / 1.4 \
        + DOPE * noise(shape, 60, 1917)
    laid = np.array(CREAM) * tone[..., None]
    if np.abs(rgb - laid)[where].mean() < 2.5:  # all but what a JPEG takes
        print('the linen is laid')
        return
    out = np.where(where[..., None], laid, rgb)
    Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(path, quality=95)
    print('linen laid over %d texels' % where.sum())


if __name__ == '__main__':
    main()
