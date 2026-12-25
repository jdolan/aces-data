#!/usr/bin/env python3
"""
The Albatros D.I's wing sheets drawn clean (and its cockpit sheet's bare metal darkened: see main()), the default's and each livery's: <sheet>_clean.png beside the upscale in
<ACES_SOURCES>/albatros-d1/up, which the surfaces recipe takes as the clean skin and the liveries recipe paints.

    cloth.py [ACES_SOURCES]

The source paints its ribs as light and dark stripes down every bay, and smears the pale blue underneath with grey:
the stripes fought the relief that the build gives the ribs, and the green read as smeared. A stripe runs the whole
chord, a column of the sheet: in each face of the wings and the tail, each column's median of what is narrower than a
bay is the stripe there, and is divided out; the camouflage's fields, the crosses and the fittings stay as they
were. Underneath, the blue's broad tone is evened. The printed plates by the lower wing's roots are painted out first.

No texel is copied from anywhere but the sheet itself. A rerun writes the same bytes. Run with Python's -I; needs
numpy, scipy and Pillow.
"""
import os, sys
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

SOURCES = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
UP = os.path.join(SOURCES, 'albatros-d1', 'up')
SHEETS = ('albd2_W', '460-16W', '1782-16W', '1773-16W', '910-16W')
GROUND = (58, 60, 57)               # the sheet between its islands
# The cloth, texels of the 2048 sheet (x0, y0, x1, y1), and whether it is an underside: the upper wing above and
# below, the lower wing's halves above and below, the tailplane and elevator above and below.
CLOTH = (((0, 0, 1860, 372), False), ((0, 372, 1860, 752), True),
         ((0, 760, 832, 1125), False), ((1005, 760, 1860, 1125), False),
         ((0, 1140, 838, 1515), True), ((1005, 1140, 1860, 1515), True),
         ((265, 1515, 850, 2045), False), ((850, 1515, 1435, 2045), True))
# the printed plates by the lower wing's roots, above and below; the right wing's are these mirrored
PLATES = ((722, 842, 803, 873), (722, 969, 803, 998), (788, 876, 818, 915), (766, 1202, 808, 1262),
          (722, 1287, 808, 1378))
ALUMINIUM = 0.6                     # how far the cockpit's palest bare metal is darkened
BLUE = (166, 190, 200)              # the undersides' pale blue
COAT = 0.95                         # how much of the underside is the even coat, the rest the source's own surface
SHIFT = 50                          # how far apart two colours are that the coat still makes one, of 255
BAY = 30                            # texels: broader than a painted stripe, narrower than a field of colour
STAIN = (1020, 1935, 1290, 2048)     # the speckled stain under the elevator's rear centre, in the sheet's texels
SMEAR = 60                          # texels: the breadth of the underside's grey smears


def plates(rgb):
    """The plates filled column by column, along the ribs, from the cloth above and below."""
    size = rgb.shape[1]
    for x0, y0, x1, y1 in PLATES + tuple((size - 207 - x1, y0, size - 207 - x0, y1) for x0, y0, x1, y1 in PLATES):
        above, below = rgb[y0 - 6:y0 - 2, x0:x1].mean(0), rgb[y1 + 2:y1 + 6, x0:x1].mean(0)
        t = np.linspace(0, 1, y1 - y0)[:, None, None]
        rgb[y0:y1, x0:x1] = np.round(above[None] * (1 - t) + below[None] * t).astype(np.uint8)


def fields(part, under):
    """A face without its painted stripes; the ground about it is left."""
    cloth = np.abs(part.astype(int) - np.array(GROUND)).max(-1) > 5
    cloth = ndimage.binary_fill_holes(ndimage.binary_opening(cloth, iterations=2))
    if cloth.sum() < 1000:
        return part
    src = part.astype(np.float32)
    w = cloth.astype(np.float32)
    tone = np.log(np.maximum(src.mean(-1), 1.0))
    # what of the tone is narrower than a bay, across the ribs: the stripes, and whatever else is small
    broad = ndimage.gaussian_filter1d(tone * w, BAY, axis=1) / np.maximum(ndimage.gaussian_filter1d(w, BAY, axis=1), 1e-3)
    narrow = tone - broad
    # not beside a cross's edge or a fitting, where the tone steps: a stripe is faint
    plain = cloth & ~ndimage.maximum_filter1d(np.abs(narrow) > 0.22, 3 * BAY, axis=1)
    # a stripe runs the whole chord: each column's median is the stripe there, where enough of the column is plain
    stripe = np.zeros(part.shape[1], np.float32)
    for x in np.flatnonzero(plain.sum(0) > 0.35 * np.maximum(cloth.sum(0), 1)):
        stripe[x] = np.median(narrow[plain[:, x], x])
    stripe = np.clip(stripe, -0.3, 0.3)
    out = src / np.exp(stripe)[None, :, None]
    if under:
        # underneath, the pale blue's grey smears evened out
        lum = out.mean(-1)
        blue = cloth & (lum > 0.5 * np.median(lum[cloth]))             # not the cross
        soft = ndimage.gaussian_filter(blue.astype(np.float32), 4) * blue
        local = ndimage.gaussian_filter(lum * blue, SMEAR) / np.maximum(ndimage.gaussian_filter(blue.astype(np.float32), SMEAR), 1e-3)
        gain = np.clip(np.median(lum[blue]) / np.maximum(local, 1.0), 0.85, 1.7)
        out = out * (1 + (gain - 1) * soft)[..., None]
        # and its stains: the blue laid as one coat (a mean shift, as plywood.py's repaint()), of one pale blue on
        # every sheet, where the source's read a murky grey-green from below. The cross and the fittings stay.
        flat = np.round(np.clip(out, 0, 255)).astype(np.uint8)
        for _ in range(2):
            flat = cv2.pyrMeanShiftFiltering(np.ascontiguousarray(flat), 30, SHIFT)
        flat = flat.astype(np.float32)
        blue = ndimage.binary_erosion(blue, iterations=2)
        if blue.sum() > 1000:
            flat *= np.array(BLUE, np.float32) / np.median(flat[blue], axis=0)
            w = ndimage.gaussian_filter(blue.astype(np.float32), 1.5)[..., None] * COAT
            out = out * (1 - w) + flat * w
    return np.where(cloth[..., None], np.round(np.clip(out, 0, 255)), part).astype(np.uint8)


def main():
    for name in SHEETS:
        rgb = np.asarray(Image.open(os.path.join(UP, name + '.png')).convert('RGB')).copy()
        plates(rgb)
        for (x0, y0, x1, y1), under in CLOTH:
            rgb[y0:y1, x0:x1] = fields(rgb[y0:y1, x0:x1], under)
        # the source's rust-brown and black speckle at the elevator's rear centre, underneath: the coat laid over
        # it. (Tried over all the undersides, by colour: it ate the crosses' edges.)
        x0, y0, x1, y1 = STAIN
        wide = rgb[y0:y1, x0 - 160:x1 + 160].astype(np.float32)
        cloth = np.abs(wide - np.array(GROUND)).max(-1) > 5
        cloth = ndimage.binary_fill_holes(ndimage.binary_closing(cloth, iterations=4))      # its black specks too
        beside = cloth.copy()
        beside[:, 160:-160] = False
        if beside.sum() > 100:
            coat = np.median(wide[beside], axis=0)          # the coat beside the stain, in the same rows
            stain = cloth & (np.abs(wide - coat).max(-1) > 8)
            stain[:, :160] = stain[:, -160:] = False
            w = ndimage.gaussian_filter(ndimage.binary_dilation(stain, iterations=4).astype(np.float32), 2) * cloth
            wide = wide * (1 - w[..., None]) + coat * w[..., None]
            rgb[y0:y1, x0 - 160:x1 + 160] = np.round(wide).astype(np.uint8)
        Image.fromarray(rgb).save(os.path.join(UP, name + '_clean.png'))
        print(name)

    # The cockpit's sheet: its ammunition boxes' lids and its other bare metal are a pale silver that reads white in
    # the sun, where the flying D.II's are brushed aluminium, a middle grey (tval-d2-cockpit-cavit-15866705884.jpg).
    # What is grey is darkened the more the paler it is, smoothly, so that no edge is made.
    rgb = np.asarray(Image.open(os.path.join(UP, 'albintwalls.png')).convert('RGB')).astype(np.float32)
    grey = np.clip((0.2 - (rgb.max(-1) - rgb.min(-1)) / np.maximum(rgb.max(-1), 1)) / 0.08, 0, 1)
    pale = np.clip((rgb.mean(-1) - 85) / 70, 0, 1)
    rgb *= (1 - (1 - ALUMINIUM) * grey * pale)[..., None]
    Image.fromarray(np.round(rgb).astype(np.uint8)).save(os.path.join(UP, 'albintwalls_clean.png'))
    print('albintwalls')


if __name__ == '__main__':
    main()
