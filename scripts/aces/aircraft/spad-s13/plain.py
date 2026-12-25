#!/usr/bin/env python3
"""The SPAD S.XIII's bare airframe: the package's skin with no pilot's or squadron's markings on it.

    plain.py [ACES_SOURCES]

The package's skin is one machine of the 94th Aero Squadron: the hat in the ring and a 1 on the fuselage, a 1 and the
squadron's stripe on the upper wing, a star on the wheel covers, its serial on the rudder, a red nose ring and banded
undercarriage legs. Made into the clean skin, those showed through every other livery, in its relief and its wear.
Here they are painted out, of the package's own skins and of their upscales alike, into spad13/up/:

- FUSO_bare.png, ALI_bare.png: at the package's size, which the surfaces recipe reads the relief from.
- FUSO_bare_ultrasharp-4x.png, ALI_bare_ultrasharp-4x.png: at 4096, the clean skins that every livery is painted on.

The markings on camouflage are filled in from their edges (OpenCV), with the paint's grain laid back. The rudder is
bare doped linen; the wheel covers and the undercarriage are one plain pale paint, as the Smithsonian's "Smith IV"
and the Musee de l'Air's S5295 wear them (photos/spad-s13/sources.md); the nose ring takes the cowl's own paint.
The cockades stay: every livery has them in the same places. Run with Python's -I. Every step is a function of the
source alone: a rerun writes the same bytes.
"""
import os, sys
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage

S = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
X = os.path.join(S, 'spad13/x/SPAD XIII/objects')
UP = os.path.join(S, 'spad13/up')

# Texels of the skins at 2048 px: (x0, y0, x1, y1).
# fuso: the hat in the ring and the 1, on each side.
MARKS = [(1226, 164, 1378, 352), (1442, 162, 1525, 336), (996, 672, 1150, 862), (852, 672, 934, 846)]
RUDDERS = [(0, 0, 327, 556), (0, 584, 327, 1150)]       # the rudder's two sides: stripes and serial
COVERS = (1140, 1152, 1520, 1512)                       # the outer wheel covers' star
LEGS = (1522, 1152, 2048, 1512)                         # the undercarriage's legs and the axle's fairing
RING = (231, 1150, 312, 1910)                           # the nose ring, red
COWLS = [(310, 1150, 890, 1910), (325, 20, 570, 510), (1800, 520, 2048, 985)]   # the cowl's panels, and each side's
COWL_PAINT = (112, 84, 46)                              # a dull chestnut brown
COWL = (340, 1300, 700, 1480)                           # clean cowl paint, which the ring takes
# ali: the 1 on the upper wing, and the squadron's stripe from one point to the other, this wide.
ONE = (1232, 22, 1388, 400)
STRIPE = ((500.0, 425.0), (885.0, 0.0), 80.0)

LINEN = (226, 221, 205)             # the rudder, before a livery paints its stripes
PALE = (176, 168, 140)              # legs and wheel covers: a cream, darker than it looks in the sun


def box(rect, shape, k):
    m = np.zeros(shape, bool)
    x0, y0, x1, y1 = [int(round(a * k)) for a in rect]
    m[y0:y1, x0:x1] = True
    return m


def paint_out(rgb, mask, k):
    """The masked texels filled in from their edges, a colour boundary carried through, and the grain of the paint
    about them laid back (aclivery.py's `inpaint`, at this picture's scale)."""
    r = max(1, int(round(k)))
    big = ndimage.binary_dilation(mask, iterations=2 * r)
    out = rgb.copy()
    ys, xs = np.nonzero(big)
    pad = 40 * r
    y0, y1, x0, x1 = max(ys.min() - pad, 0), ys.max() + pad, max(xs.min() - pad, 0), xs.max() + pad
    win, m = out[y0:y1, x0:x1], big[y0:y1, x0:x1]
    filled = cv2.inpaint(np.round(win * 255).astype(np.uint8), m.astype(np.uint8) * 255, 9 * r, cv2.INPAINT_NS)
    filled = filled.astype(np.float32) / 255
    filled = np.stack([ndimage.gaussian_filter(filled[..., c], 1.5 * r) for c in range(3)], -1)
    ring = ndimage.binary_dilation(m, iterations=24 * r) & ~ndimage.binary_dilation(m, iterations=4 * r)
    fine = np.stack([win[..., c] - ndimage.uniform_filter(win[..., c], 5 * r) for c in range(3)], -1)
    grain = np.random.default_rng(1).normal(0, 1, win.shape[:2]).astype(np.float32)
    grain = ndimage.gaussian_filter(grain, 0.5 * r) * (2.0 if r > 1 else 1.0)
    new = filled + grain[..., None] * fine[ring].std(0)
    a = ndimage.gaussian_filter(m.astype(np.float32), 1.5 * r)[..., None]
    out[y0:y1, x0:x1] = np.clip(np.where(m[..., None], new, win * (1 - a) + new * a), 0, 1)
    return out


def flat(rgb, mask, colour, k, seed):
    """One plain paint over the masked texels, clouded a little so that it is not a flat fill."""
    rng = np.random.default_rng(seed)
    cloud = ndimage.gaussian_filter(rng.normal(0, 1, rgb.shape[:2]).astype(np.float32), 30 * k)
    cloud /= max(cloud.std(), 1e-6)
    out = rgb.copy()
    out[mask] = (np.array(colour, np.float32) / 255 * (1 + 0.025 * cloud[..., None]))[mask]
    return out


def fuso(rgb, k):
    shape = rgb.shape[:2]
    for rect in MARKS:
        rgb = paint_out(rgb, box(rect, shape, k), k)
    for i, rect in enumerate(RUDDERS):
        rgb = flat(rgb, box(rect, shape, k), LINEN, k, 11 + i)
    rgb = flat(rgb, box(COVERS, shape, k), PALE, k, 21)
    rgb = flat(rgb, box(LEGS, shape, k), PALE, k, 22)
    # the fuselage's greens: the upscale drew their grain as blades of grass, which is smoothed to the paint under it
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    green = (g > 1.12 * r) & (g > 1.3 * b) & box((327, 0, 2048, 1150), shape, k)
    a = ndimage.gaussian_filter(green.astype(np.float32), 2 * k)[..., None]
    soft = np.stack([ndimage.gaussian_filter(rgb[..., c], 3.5 * k) for c in range(3)], -1)
    rgb = rgb * (1 - a) + soft * a
    # the cowl's panels: the package's bright orange, dulled toward the brown of the camouflage that the surviving
    # machines' cowls are painted in (Smith IV, S3836: photos/spad-s13/sources.md); its light and dark are kept
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    orange = (rgb[..., 0] > 1.25 * rgb[..., 1]) & (rgb[..., 1] > 1.6 * rgb[..., 2])
    panels = orange & (box(COWLS[0], shape, k) | box(COWLS[1], shape, k) | box(COWLS[2], shape, k))
    a = 0.75 * ndimage.gaussian_filter(panels.astype(np.float32), k)[..., None]
    dull = np.array(COWL_PAINT, np.float32) / 255
    rgb = np.clip(rgb * (1 - a) + (lum / 0.36)[..., None] * dull * a, 0, 1)
    # the ring: the cowl's paint, with the ring's own light and dark (its rivets and seams)
    ring = box(RING, shape, k)
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    red = ring & (rgb[..., 0] > 1.35 * rgb[..., 1])
    cowl = np.median(rgb[box(COWL, shape, k)], axis=0)
    rgb[red] = np.clip(cowl[None] * (lum[red] / np.median(lum[red]))[:, None], 0, 1)
    return rgb


def ali(rgb, k):
    shape = rgb.shape[:2]
    Y, Xs = np.mgrid[0:shape[0], 0:shape[1]].astype(np.float32) / k
    a, b, width = np.array(STRIPE[0]), np.array(STRIPE[1]), STRIPE[2]
    t = np.clip(((Xs - a[0]) * (b[0] - a[0]) + (Y - a[1]) * (b[1] - a[1])) / np.dot(b - a, b - a), 0, 1)
    stripe = (np.hypot(Xs - (a[0] + t * (b[0] - a[0])), Y - (a[1] + t * (b[1] - a[1]))) < width) & (Y < 418)
    # only the markings' own paint, white, red and blue, so that the camouflage about and between them stays
    r, g, b_ = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    marking = ((b_ > 0.62) & (g > 0.62)) | (r > 1.6 * g) | (b_ > 1.4 * r)
    grow = lambda m: ndimage.binary_dilation(m, iterations=max(1, int(round(4 * k))))
    rgb = paint_out(rgb, grow(stripe & marking), k)
    return paint_out(rgb, grow(box(ONE, shape, k) & marking), k)


def bare(src, out, paint):
    img = Image.open(src)
    alpha = img.getchannel('A') if img.mode == 'RGBA' else None
    rgb = np.asarray(img.convert('RGB'), np.float32) / 255
    new = Image.fromarray(np.round(paint(rgb, rgb.shape[1] / 2048.0) * 255).astype(np.uint8))
    if alpha is not None:
        new.putalpha(alpha)
    new.save(out)
    print(out)


def main():
    for name, paint in (('FUSO', fuso), ('ALI', ali)):
        bare(os.path.join(X, name + '.png'), os.path.join(UP, name + '_bare.png'), paint)
        bare(os.path.join(UP, name + '_ultrasharp-4x.png'), os.path.join(UP, name + '_bare_ultrasharp-4x.png'), paint)


if __name__ == '__main__':
    main()
