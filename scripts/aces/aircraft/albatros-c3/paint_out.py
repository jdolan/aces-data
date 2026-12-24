#!/usr/bin/env python3
"""
Paints out, of the Albatros C.III's wing textures, the part of each upper wing's painted aileron that lies
inboard of the aileron: FlightGear's author draws it 45 cm further in than the model's aileron reaches, with a
control slot of its own, which reads as the hinge line stepping. Run after upscale.sh, on its textures in
$ACES_SOURCES/albatros-c3/up; each is kept beside as <name>.orig.png, from which it is painted again.

    paint_out.py

Run with Python's -I; needs numpy and Pillow.
"""
import os, shutil
import numpy as np
from PIL import Image

UP = os.path.join(os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources')), 'albatros-c3', 'up')
TEXTURES = ('albatros_ciii_w', 'ciii1359-16W')

# Each patch, in texels of the 2048 sheet: the columns, the rows, the clean columns beside it from which the
# change of the fabric's shade down the wing is read, and the row from which the sheet's ground may show beyond
# the wing's edge. The rows of fabric ABOVE texels higher stand in for it.
PATCHES = [
    dict(columns=(377, 453), rows=(183, 310), beside=(458, 500), edge=296),     # the left upper wing
    dict(columns=(557, 624), rows=(491, 613), beside=(510, 552), edge=605),     # the right
]
ABOVE = 125
FEATHER = 3
SMOOTH = 8                                      # rows over which the change of shade is averaged
GROUND = np.array((59, 61, 57))                 # the sheet's colour between its parts


def main():
    for name in TEXTURES:
        path = os.path.join(UP, name + '.png')
        orig = os.path.join(UP, name + '.orig.png')
        if not os.path.exists(orig):
            shutil.copyfile(path, orig)
        image = Image.open(orig)
        a = np.array(image.convert('RGBA'), float)
        out = a.copy()
        for patch in PATCHES:
            (u0, u1), (r0, r1), (b0, b1) = patch['columns'], patch['rows'], patch['beside']
            rows, columns = np.arange(r1 - r0), np.arange(u1 - u0)
            source = a[r0 - ABOVE:r1 - ABOVE, u0:u1, :3]
            shade = (np.median(a[r0:r1, b0:b1, :3], axis=1) - np.median(a[r0 - ABOVE:r1 - ABOVE, b0:b1, :3], axis=1))
            shade = np.stack([np.convolve(np.pad(shade[:, k], SMOOTH, 'edge'), np.ones(2 * SMOOTH + 1) / (2 * SMOOTH + 1),
                                          'valid') for k in range(3)], axis=1)
            fill = np.clip(source + shade[:, None], 0, 255)
            across = np.minimum(np.minimum(columns + 1, columns[::-1] + 1) / (FEATHER + 1), 1.0)
            down = np.minimum((rows + 1) / (2 * FEATHER + 1), 1.0)
            # the sheet's ground beyond the wing's edge, below, is left as it is
            ground = (np.abs(a[r0:r1, u0:u1, :3] - GROUND).sum(-1) < 30) & (rows + r0 >= patch['edge'])[:, None]
            w = (down[:, None] * across[None, :] * ~ground)[..., None]
            out[r0:r1, u0:u1, :3] = a[r0:r1, u0:u1, :3] * (1 - w) + fill * w
        Image.fromarray(out.round().astype(np.uint8), 'RGBA').convert(image.mode).save(path)
        print('painted out the painted ailerons\' inboard ends of %s' % name)


if __name__ == '__main__':
    main()
