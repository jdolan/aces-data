#!/usr/bin/env python3
"""
Prepares the Breguet 14's paint at 4096, from the source's army livery at 2048, as the diffuse that
surfaces/breguet-14.py names: $ACES_SOURCES/breguet-14-up/army4k.png.

- The sheet, twice the size (Lanczos): 99 texels to the metre showed as blur on wings of 14 m.
- The four roundels, measured on the source and drawn again with clean edges, in paint's colours: the source's pure
  red read pink in the sun.
- The near-black rectangle that the source lays over each side about the pilot's cockpit: painted over with the
  camouflage's own colours, in blotches that take up the paint at its after edge.

    skin.py

It also seeds the clean skin under src/ at 4096 the first time, as acsurfaces.py makes its maps at that size.
Run with Python's -I; needs numpy, scipy and Pillow. Run it again and it writes the same file.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
from acmaps import noise

SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ARMY = SOURCES + '/dl-Breguet-14/x/Breguet-14/Models/Liveries/2048x2048/army.png'
OUT = SOURCES + '/breguet-14-up/army4k.png'
FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'breguet-14'))
K = 2                                                   # the scale

BLUE, WHITE, RED = (26.0, 44.0, 100.0), (214.0, 210.0, 200.0), (150.0, 26.0, 24.0)
# the camouflage's colours, from the sheet: tan, olive brown, grey green, grey brown and a little black brown
PALETTE = ((112.0, 100.0, 84.0), (74.0, 66.0, 48.0), (104.0, 103.0, 90.0), (80.0, 74.0, 70.0), (58.0, 52.0, 40.0))
# each rectangle on the source: its columns, its rows, and which of its ends is aft (the other is under the cowl)
PANELS = (((485, 878), (171, 464), 1), ((1083, 1476), (565, 857), -1))


def roundels(src):
    """Each roundel's centre and its three radii, from the source: its blue heart, then outward along a row."""
    r, g, b = src[..., 0], src[..., 1], src[..., 2]
    lab, n = ndimage.label((b > 55) & (r < 20) & (g < 50))
    found = []
    for i, s in enumerate(ndimage.find_objects(lab)):
        h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
        if not (40 < w < 90 and 40 < h < 90):
            continue                                    # the rudder's stripes, and the hearts cut by a hinge line
        cx = (s[1].start + s[1].stop) / 2
        heart = w / 2
        found.append([cx, None, heart, s])
    out = []
    for cx, _, heart, s in found:
        # a hinge line may cut the heart: its true middle is where the red ring's two sides are as far apart
        col = int(round(cx))
        red = (r[:, col] > 120) & (g[:, col] < 60) & (b[:, col] < 60)
        rows = np.nonzero(red & (np.abs(np.arange(len(red)) - (s[0].start + s[0].stop) / 2) < 4.5 * heart))[0]
        cy = (rows.min() + rows.max() + 1) / 2
        outer = (rows.max() + 1 - rows.min()) / 2
        row = int(round(cy)) + 6
        reds = np.nonzero((r[row] > 120) & (g[row] < 60) & (b[row] < 60) & (np.abs(np.arange(src.shape[1]) - cx) < outer + 3))[0]
        inner = np.abs(reds - cx).min()
        out.append((cx, cy, heart, float(inner), float(outer)))
    return out


def cover(d, width=0.7):
    return np.clip(0.5 + d / width, 0, 1)


def main():
    src = np.asarray(Image.open(ARMY).convert('RGB')).astype(np.float32)
    n = src.shape[0] * K
    up = np.asarray(Image.open(ARMY).convert('RGB').resize((n, n), Image.LANCZOS)).astype(np.float32)

    # the dark rectangles: each row's paint at the after edge runs on into the rectangle, as far as a wavy line, and
    # beyond that the camouflage's colours lie in blotches of their own
    wave = noise((n, n), 90, 6101).astype(np.float32)
    fields = np.stack([noise((n, n), 170, 6140 + i).astype(np.float32) + bias
                       for i, bias in enumerate((0.3, 0.25, 0.1, -0.1, -0.9))])
    which = fields.argmax(0)
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32)
    for (x0, x1), (y0, y1), aft in PANELS:
        X0, X1, Y0, Y1 = x0 * K - 6, x1 * K + 6, y0 * K - 6, y1 * K + 6
        edge = X1 + 6 if aft > 0 else X0 - 6
        box = (slice(Y0, Y1), slice(X0, X1))
        beyond = np.median(up[Y0:Y1, edge - 3:edge + 4], axis=1)                # each row's paint past the edge
        beyond = ndimage.median_filter(beyond, size=(9, 1))
        t = aft * (edge - xs[box])                                              # texels in from the edge
        reach = 180 + 220 * (0.5 + 0.5 * np.clip(wave[box], -1, 1))
        blotch = np.array(PALETTE, np.float32)[which[box]]
        patch = np.where((t < reach)[..., None], np.broadcast_to(beyond[:, None, :], blotch.shape), blotch)
        up[box] = ndimage.gaussian_filter(patch, (2.0, 2.0, 0))

    # the roundels
    for cx, cy, heart, inner, outer in roundels(src):
        d = np.hypot(xs + 0.5 - cx * K, ys + 0.5 - cy * K)
        for radius, rgb in ((outer, RED), (inner, WHITE), (heart, BLUE)):
            a = cover(radius * K - d, 1.2)[..., None]
            up = up * (1 - a) + np.array(rgb, np.float32)[None, None] * a
        print('roundel at %.1f, %.1f: radii %.1f, %.1f, %.1f' % (cx, cy, heart, inner, outer))

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(np.clip(up, 0, 255).round().astype(np.uint8)).save(OUT)
    print(OUT)
    # acsurfaces.py makes its maps at the size of the clean skin (src/aces/aircraft/breguet-14/texture.jpg)
    clean = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'src', 'aces', 'aircraft', 'breguet-14', 'texture.jpg'))
    if Image.open(clean).size[0] != n:
        Image.open(OUT).save(clean, quality=92)
        print('seeded', clean)


if __name__ == '__main__':
    main()
