#!/usr/bin/env python3
"""
Mends the Nieuport 11's clean skin, from which acdetail.py makes the default and every livery.

FlightGear's model wears a die on each side of the fuselage and on its wheel covers, a machine's of no record:
each fuselage die takes the camouflage beside it, and each wheel's the cover's green, its hub and valve kept.
And its two cover plates behind the cowling (caches) are painted as brown boards: they are aluminium, each with
a row of louvres and the engine's exhaust port. And the belly, which belly_uvs.py lays flat in a band of its own,
takes the linen of the lower wing's underside. And the upper wing's underside is painted short of where the
rim's faces reach, which showed as saw teeth along the tips: its paint is carried out past them.

    mend_skin.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and nothing changes.
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage

SKIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'src', 'aces',
                    'aircraft', 'nieuport-11', 'texture.jpg')

# each fuselage die, a rectangle of the 2048 sheet about it, and how far along the camouflage beside it is
SIDES = [((1112, 114, 1260, 264), -170), ((505, 457, 653, 607), 170)]
FEATHER = 4

# the belly's band (belly_uvs.py's), and the lower wing's underside that stands for its linen
BELLY, UNDERSIDE = (4, 629, 500, 749), (720, 1700)

# the two cover plates, each a rectangle of the sheet that only the caches map
PLATES = [(1786, 772, 1918, 1124), (1918, 772, 2048, 1124)]

# the upper wing's underside on the sheet, how far its paint is carried out, and a rim texel it falls short of
RIM, BLEED, SHORT = (0, 1120, 1750, 1500), 26, (1722, 1300)

WHEEL = (1923, 386)
COVER, HUB = 99.0, 15.0             # the cover's radius and the hub's
VALVE = (1878, 443, 13.0)


def side(a, box, shift):
    x0, y0, x1, y1 = box
    u, v = np.arange(x1 - x0), np.arange(y1 - y0)
    w = np.minimum(np.minimum(u + 1, u[::-1] + 1)[None, :], np.minimum(v + 1, v[::-1] + 1)[:, None])
    w = np.clip(w / (FEATHER + 1), 0, 1)[..., None]
    a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - w) + a[y0:y1, x0 + shift:x1 + shift] * w


def wheel(a):
    """The cover repainted whole, its green that of its rim, lit from the upper left as the source's is."""
    Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]].astype(float)
    r = np.hypot(X - WHEEL[0], Y - WHEEL[1])
    keep = (r < HUB) | (np.hypot(X - VALVE[0], Y - VALVE[1]) < VALVE[2])
    rim = (r < COVER) & (r > 0.9 * COVER) & (a.min(-1) < 100) & (a[..., 1] > a[..., 2] + 4) & ~keep
    green = np.median(a[rim], axis=0)
    lit = 1.0 + 0.16 * ((WHEEL[0] - X) + (WHEEL[1] - Y)) / (1.41 * COVER) + 0.05 * (1.0 - r / COVER)
    weave = 1.0 + (np.random.default_rng(1916).random(r.shape) - 0.5) * 0.06
    k = np.clip(COVER - r, 0, 1)[..., None] * ~keep[..., None]
    a[:] = a * (1 - k) + green[None, None] * (lit * weave)[..., None] * k


def pale(a):
    """The sheet's bare tone, paler than the underside's paint."""
    return a.sum(-1) > 356


def bleed(a):
    """The underside's paint, its large piece, carried BLEED texels out over the sheet's bare tone."""
    x0, y0, x1, y1 = RIM
    part = a[y0:y1, x0:x1]
    bare = pale(part)
    pieces, n = ndimage.label(~bare & (part.sum(-1) > 180))
    sizes = ndimage.sum(np.ones_like(pieces), pieces, np.arange(1, n + 1))
    paint = pieces == 1 + int(np.argmax(sizes))
    far, (row, column) = ndimage.distance_transform_edt(~paint, return_indices=True)
    fill = bare & (far <= BLEED)
    part[fill] = part[row[fill], column[fill]]
    soft = ndimage.gaussian_filter(part, (2.5, 2.5, 0))      # unstreaked
    part[fill] = soft[fill]


def plate(a, box):
    """A cover plate of brushed aluminium, riveted about its edge, with louvres and an exhaust port low down."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    rng = np.random.default_rng(1916 + x0)
    grain = ndimage.gaussian_filter1d(rng.random((h, w)), 9, axis=1)
    out = np.array((150, 151, 147), float)[None, None] * (0.9 + 0.35 * (grain - 0.5) + rng.random((h, w)) * 0.06)[..., None]
    Y, X = np.mgrid[0:h, 0:w].astype(float)

    def shade(mask, k):
        out[mask] *= k

    # the rivets, a row just inside the edge
    step = 26.0
    for cx, cy in ([(10 + i * step, 9) for i in range(int((w - 20) / step) + 1)]
                   + [(10 + i * step, h - 10) for i in range(int((w - 20) / step) + 1)]
                   + [(9, 10 + i * step) for i in range(int((h - 20) / step) + 1)]
                   + [(w - 10, 10 + i * step) for i in range(int((h - 20) / step) + 1)]):
        d = np.hypot(X - cx, Y - cy)
        shade(d < 3.5, 0.72)
        shade((d < 2.2) & (Y < cy), 1.45)
    # the louvres, slots lifted along their upper lips
    for i in range(4):
        cy = h * 0.22 + i * h * 0.11
        slot = (np.abs(X - w / 2) < w * 0.30) & (np.abs(Y - cy) < 4.5)
        shade(slot, 0.35)
        shade((np.abs(X - w / 2) < w * 0.31) & (Y >= cy - 10) & (Y < cy - 4.5), 1.25)
    # the exhaust port, a sooted oval, and the soot it throws aft
    port = ((X - w * 0.5) / (w * 0.17)) ** 2 + ((Y - h * 0.80) / (h * 0.055)) ** 2
    shade(port < 1.6, 0.75)
    shade(port < 1.0, 0.22)
    soot = np.exp(-((Y - h * 0.82) / (h * 0.09)) ** 2) * np.clip((X - w * 0.5) / (w * 0.5), 0, 1)
    out *= (1.0 - 0.45 * soot)[..., None]
    a[y0:y1, x0:x1] = out


def main():
    a = np.array(Image.open(SKIN).convert('RGB'), float)
    if a.shape[0] != 2048:
        raise SystemExit('%s is not 2048 square' % SKIN)
    x0, y0, x1, y1 = BELLY
    u, v = UNDERSIDE
    linen = a[v:v + y1 - y0, u:u + x1 - x0].copy()
    changed = []
    if (a[114:264, 1112:1260].min(-1) > 190).mean() >= 0.1:
        for box, shift in SIDES:
            side(a, box, shift)
        wheel(a)
        for box in PLATES:
            plate(a, box)
        changed.append('the dice painted out and the cover plates aluminium')
    if np.abs(a[y0:y1, x0:x1] - linen).mean() > 6:
        a[y0:y1, x0:x1] = linen
        changed.append('the belly linen')
    if pale(a[SHORT[1], SHORT[0]]):
        bleed(a)
        changed.append("the underside's paint carried past the rim")
    if not changed:
        print('the skin is mended')
        return
    Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(SKIN, quality=97, subsampling=0)
    print('mended texture.jpg: %s' % ', '.join(changed))


if __name__ == '__main__':
    main()
