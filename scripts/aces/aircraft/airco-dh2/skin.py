#!/usr/bin/env python3
"""
Draws the Airco D.H.2's clean skin afresh at 4096, from the source's sheet of 2048: `$ACES_SOURCES/dh2/up/skin.png`,
which surfaces/airco-dh2.py names as the skin's diffuse.

- The source inked every rib as a black line two texels wide, which the viewer showed as a ruled sheet. Each is taken
  out, filled from the fabric on either side, and drawn again as a tape: a soft line a little darker than the dope.
- Its roundels were 100 to 200 texels across, their edges a blur from as near as the viewer goes. Each is measured
  from the old one (its middle, its radii along and across the sheet, its rings) and drawn anew, smooth-edged.
- The rudder's stripes are drawn again between straight edges.
- The tops, a yellow green in the source, are PC10, and the brown undersides clear-doped linen.

    skin.py

Run with Python's -I, before acsurfaces.py; needs numpy, scipy and Pillow. It also enlarges the shipped texture.jpg
to 4096 when it is smaller, as the maps' size follows the shipped diffuse. Run again, it writes the same file.
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage

S = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
SOURCE = os.path.join(S, 'dh2/dl/x/Airco-DH2/Models/texture.png')
OUT = os.path.join(S, 'dh2/up/skin.png')
FOLDER = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target',
                                       'aces', 'models', 'aircraft', 'airco-dh2'))
SIZE, K = 4096, 2
SS = 4                                          # the roundels are drawn supersampled, then averaged down
WINGS = (0, 380, 1760, 1650)                    # the source's rectangle that holds the wings' four surfaces
# each roundel's blue, as a box of the source sheet: the nacelle's two, the upper wing's top, the lower wing's underside
ROUNDELS = ((324, 196, 450, 328), (1324, 196, 1450, 328), (78, 434, 282, 670), (1474, 434, 1678, 670),
            (78, 1352, 282, 1588), (1474, 1352, 1678, 1588))
# the rudder's two sides: each a box of the source sheet, and the order of its stripes from the left
RUDDERS = ((890, 1622, 1078, 1880, 'bwr'), (1078, 1622, 1268, 1880, 'rwb'))
TAPE = 0.12                                     # how much darker than the dope a tape's line is drawn
BLUE, WHITE, RED = (38.0, 44.0, 96.0), (176.0, 172.0, 160.0), (150.0, 36.0, 34.0)
# The dopes, from the photographs (photos/airco-dh2/sources.md). The source's tops were a yellow green and its
# undersides brown. The Great War Display Team's 5964 wears PC10, a dark brown olive, above; the Omaka machines
# (7855, and the Redfern replica) show the undersides as clear-doped linen, a pale cream that the light comes through.
PC10 = (90.0, 83.0, 50.0)
LINEN = (190.0, 177.0, 145.0)


def lines(a):
    """The source's inked rib lines: texels far darker than the fabric to either side, on the wings."""
    lum = a.mean(2)
    around = ndimage.median_filter(lum, size=(1, 21))
    mask = lum < 0.6 * around
    keep = np.zeros_like(mask)
    x0, y0, x1, y1 = WINGS
    keep[y0:y1, x0:x1] = True
    mask &= keep
    # a line is a tall run: drop specks
    tall = ndimage.binary_opening(mask, structure=np.ones((9, 1)))
    return ndimage.binary_dilation(tall, structure=np.ones((1, 3)))


def without(a, mask):
    """The sheet with the lines filled from the fabric on either side of each."""
    out = a.copy()
    weight = (~mask).astype(float)
    for c in range(3):
        num = ndimage.uniform_filter(a[..., c] * weight, size=(1, 9))
        den = ndimage.uniform_filter(weight, size=(1, 9))
        out[..., c] = np.where(mask, num / np.maximum(den, 1e-6), a[..., c])
    return out


def rings(a, box):
    """A roundel's middle and its three radii along x and y, measured from the source: the blue's box gives the
    outer, the red's and the white's extent along the lines through the middle the others."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    red = (r > 1.5 * g) & (r > 1.5 * b)
    blue = (b > 1.3 * r) & (b > 1.3 * g)
    # the box is only near enough: the blue's own reach, from 12 texels about it
    x0, y0, x1, y1 = box[0] - 12, box[1] - 12, box[2] + 12, box[3] + 12
    ys, xs = np.where(blue[y0:y1, x0:x1])
    x0, y0, x1, y1 = x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    def reach(mask, axis):
        """How far a colour reaches from the middle, along one axis."""
        if axis == 0:
            run = mask[int(cy), x0:x1]
            at = np.where(run)[0] + x0 - cx
        else:
            run = mask[y0:y1, int(cx)]
            at = np.where(run)[0] + y0 - cy
        return at

    out = []
    for axis, outer in ((0, (x1 - x0) / 2), (1, (y1 - y0) / 2)):
        inner_red = np.abs(reach(red, axis)).max() + 0.5
        inner_blue = np.abs(reach(blue, axis)).min() - 0.5
        out.append((inner_red, inner_blue, outer))
    return (cx, cy), out


def roundel(big, a, box):
    """Draws one roundel into the 4096 sheet, over the old one and a little past it."""
    (cx, cy), ((rx, wx, bx), (ry, wy, by)) = rings(a, box)
    pad = 10
    x0, x1 = int((cx - bx) * K) - pad, int((cx + bx) * K) + pad + 1
    y0, y1 = int((cy - by) * K) - pad, int((cy + by) * K) + pad + 1
    h, w = (y1 - y0) * SS, (x1 - x0) * SS
    y, x = np.mgrid[0:h, 0:w]
    x = (x + 0.5) / SS + x0 - (cx + 0.5) * K + 0.5
    y = (y + 0.5) / SS + y0 - (cy + 0.5) * K + 0.5
    grow = 2.5 * K                                  # past the old one's soft edge
    d = lambda rx_, ry_: np.hypot(x / (rx_ * K), y / (ry_ * K))
    colour = np.zeros((h, w, 3))
    alpha = (np.hypot(x / (bx * K + grow), y / (by * K + grow)) < 1).astype(float)
    colour[:] = BLUE
    colour[d(wx, wy) < 1] = WHITE
    colour[d(rx, ry) < 1] = RED
    colour = colour.reshape(y1 - y0, SS, x1 - x0, SS, 3).mean((1, 3))
    alpha = alpha.reshape(y1 - y0, SS, x1 - x0, SS).mean((1, 3))[..., None]
    old = big[y0:y1, x0:x1]
    big[y0:y1, x0:x1] = old * (1 - alpha) + colour * alpha


def rudder(big, a, box):
    """A rudder's side: its three stripes between straight edges, found where the source's blue and red end, over
    the whole of its box: the source shaded each rib as a dark band across them."""
    x0, y0, x1, y1, order = box
    part = a[y0:y1, x0:x1]
    r, g, b = part[..., 0], part[..., 1], part[..., 2]
    blue = np.where(((b > 1.25 * r) & (b > 1.25 * g)).sum(0) > 20)[0] + x0
    red = np.where(((r > 2.0 * g) & (r > 2.0 * b)).sum(0) > 20)[0] + x0
    one, two = (blue.max() + 1, red.min()) if order == 'bwr' else (red.max() + 1, blue.min())
    paint = dict(b=BLUE, w=WHITE, r=RED)
    x = np.arange(x0 * K, x1 * K) + 0.5
    first = np.clip((x - one * K) / 1.5 + 0.5, 0, 1)[None, :, None]         # an edge a texel and a half wide
    second = np.clip((x - two * K) / 1.5 + 0.5, 0, 1)[None, :, None]
    c = [np.array(paint[k]) for k in order]
    big[y0 * K:y1 * K, x0 * K:x1 * K] = c[0] * (1 - first) + c[1] * first * (1 - second) + c[2] * second


def recolour(a):
    """Paints the green dope as PC10 and the brown undersides as clear-doped linen, each texel keeping some of its
    shade about its colour's median. The sheet's cream ground, lighter than either, is left."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mean = a.mean(2)
    brown = (r > 1.12 * g) & (b < 0.75 * g) & (mean < 175) & (mean > 30)
    green = (g >= 0.97 * r) & (r >= 0.85 * g) & (b < 0.8 * g) & (mean < 150) & (mean > 30)
    fabric = np.zeros(mean.shape, bool)
    fabric[:, :1765] = True                         # the swatches of the parts lie to the right of this
    out = a.copy()
    for mask, colour, keep in ((brown & fabric, LINEN, 0.35), (green & fabric, PC10, 0.45)):
        shade = mean / np.median(mean[mask])
        out[mask] = (np.array(colour) * (1 + keep * (shade[..., None] - 1)))[mask]
    return out


def main():
    a = np.asarray(Image.open(SOURCE).convert('RGB'), float)
    mask = lines(a)
    clean = recolour(without(a, mask))
    big = np.asarray(Image.fromarray(np.clip(clean, 0, 255).astype(np.uint8)).resize((SIZE, SIZE), Image.LANCZOS),
                     float)
    for box in RUDDERS:
        rudder(big, a, box)
    for box in ROUNDELS:
        roundel(big, a, box)
    # the tapes: each old line's middle, as a soft line a few texels wide, over the markings too
    thin = ndimage.binary_erosion(mask, structure=np.ones((1, 3))).astype(float)
    tape = np.asarray(Image.fromarray((thin * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BILINEAR), float) / 255
    tape = ndimage.gaussian_filter(tape, (0, 2.0))
    tape /= max(tape.max(), 1e-6)
    big *= (1 - TAPE * tape)[..., None]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(np.clip(big + 0.5, 0, 255).astype(np.uint8)).save(OUT)
    # the shipped maps take the shipped diffuse's size: enlarge it once
    src = os.path.normpath(os.path.join(FOLDER, '..', '..', '..', '..', '..', 'src', 'aces', 'aircraft', 'airco-dh2'))
    for path in (os.path.join(FOLDER, 'texture.jpg'), os.path.join(src, 'texture.jpg')):
        shipped = Image.open(path)
        if shipped.size != (SIZE, SIZE):
            shipped.convert('RGB').resize((SIZE, SIZE), Image.LANCZOS).save(path, quality=92)
    print('wrote %s: %d rib lines redrawn as tapes, %d roundels, %d rudder sides'
          % (OUT, ndimage.label(mask)[1], len(ROUNDELS), len(RUDDERS)))


if __name__ == '__main__':
    main()
