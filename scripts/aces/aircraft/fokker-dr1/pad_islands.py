#!/usr/bin/env python3
"""
Mends the Fokker Dr.I's upscaled skin. The upscale blends each part's edge with the white ground between
them, a pale fringe that shows on the aircraft as a zipper along its seams: the fringe and the ground beside it
take the colour of the paint just inside, the instruments' faces left alone. And the crosses on its fuselage and
rudder, whose edges the upscale left stepped, are drawn anew, smooth.

    pad_islands.py

Run with Python's -I; needs numpy, scipy and Pillow. The upscale is kept beside as <name>.orig.png, from
which it is padded again.
"""
import os, shutil, sys
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import markings

SKIN = os.path.join(os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources')), 'up', 'dr1_dr1.png')

FRINGE = 6          # texels of the 2048 sheet inside a part's edge that the upscale paled
BEYOND = 16         # and of ground about a part that are painted as it
# the instruments' faces, rectangles of the 2048 sheet, which are left as they are
GAUGES = [(0, 0, 1050, 1060), (1510, 1400, 1840, 1720), (340, 1440, 630, 1720)]
# each cross on the fuselage and rudder, a rectangle of the 2048 sheet about it
CROSSES = [(1060, 995, 1180, 1125), (760, 1090, 880, 1205), (200, 1270, 310, 1375), (500, 1340, 630, 1460)]


def main():
    orig = os.path.splitext(SKIN)[0] + '.orig.png'
    if not os.path.exists(orig):
        shutil.copyfile(SKIN, orig)
    image = Image.open(orig)
    a = np.array(image.convert('RGB'))
    k = a.shape[1] // 2048                  # the upscale's texels to one of the sheet's

    # the ground is the white that reaches the sheet's edge
    label, _ = ndimage.label(a.min(-1) > 232)
    border = np.concatenate([label[0], label[-1], label[:, 0], label[:, -1]])
    ground = np.isin(label, np.unique(border[border > 0]))

    fringe = ndimage.binary_dilation(ground, iterations=FRINGE * k)
    inside = ~fringe
    away, (iy, ix) = ndimage.distance_transform_edt(~inside, return_indices=True)
    paint = fringe & (away <= (FRINGE + BEYOND) * k)
    for x0, y0, x1, y1 in GAUGES:
        paint[y0 * k:y1 * k, x0 * k:x1 * k] = False
    a[paint] = a[iy[paint], ix[paint]]
    for box in CROSSES:
        middle, length = markings.redraw(a, tuple(c * k for c in box))
        print('cross at %.0f %.0f of the sheet, arms %.0f long' % (middle[0] / k, middle[1] / k, length / k))
    Image.fromarray(a).save(SKIN)
    print('padded %d texels of %s' % (paint.sum(), os.path.basename(SKIN)))


if __name__ == '__main__':
    main()
