#!/usr/bin/env python3
"""
Mends the Nieuport 11's clean skin, from which acdetail.py makes the default and every livery.

FlightGear's model wears a die on each side of the fuselage and on its wheel covers, a machine's of no record:
each fuselage die takes the camouflage beside it, and each wheel's the cover's green, its hub and valve kept.
And its two cover plates behind the cowling (caches) are painted as brown boards: they are aluminium, each with
a row of louvres and the engine's exhaust port. And the belly, which belly_uvs.py lays flat in a band of its own,
takes the linen of the lower wing's underside. And the upper wing's underside is painted short of where the
rim's faces reach, which showed as saw teeth along the tips: its paint is carried out past them. And its camouflage
is painted in long dark streaks, which read as timber on the fuselage and as bark on the wings, where doped linen is
even: each colour of it is calmed to its own local tone, a quarter of the streaks left. And the edge strips along the
fuselage (baguette) are a varnished orange, which showed as a bright line down each side: a dull brown.
And the roundels are soft at their rings' edges and a pure red and blue: each is drawn again where it was, its rings
measured from the source, with clean edges and the colours of French paint. And the cockpit's timber, an orange with
a figure a hand wide, which read as swirls on its walls: a pale dull spruce, a third of the figure left, and the
instrument board a dark walnut.
And the rudder's lettering, N 131 and its weights, showed through every livery's own number as a ghost, in the paint
and in the maps: it is painted out of the clean skin, and liveries/nieuport-11.py writes it on the default alone.

    mend_skin.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and nothing changes.
"""
import json, os
import numpy as np
from PIL import Image
from scipy import ndimage

SKIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'src', 'aces',
                    'aircraft', 'nieuport-11', 'texture.jpg')

DECK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'deck.json')   # deck_uvs.py's: where the decking lay

# each fuselage die, a rectangle of the 2048 sheet about it, and how far along the camouflage beside it is
SIDES = [((1112, 114, 1260, 264), -170), ((505, 457, 653, 607), 170)]
FEATHER = 4

# the belly's band (belly_uvs.py's), and the lower wing's underside that stands for its linen
BELLY, UNDERSIDE = (4, 629, 500, 749), (720, 1700)

# the two cover plates, each a rectangle of the sheet that only the caches map
PLATES = [(1786, 772, 1918, 1124), (1918, 772, 2048, 1124)]

# the upper wing's underside on the sheet, how far its paint is carried out, and a rim texel it falls short of
RIM, BLEED, SHORT = (0, 1120, 1750, 1500), 26, (1722, 1300)

# the fabric's pieces of the sheet, and how much of the paint's streaks is left in them
FABRIC = [(0, 0, 1786, 750), (0, 750, 1750, 1500), (0, 1520, 1500, 1890), (0, 1890, 1050, 2048)]
MARKS = [(190, 928, 123), (1546, 928, 123), (132, 1779, 60), (1364, 1779, 60)]         # the roundels, left alone
STREAKS, TONE, PROBE = 0.25, 36, (100, 80, 600, 300)
STRIP, TRIM = (1898, 1138, 2024, 1224), (88, 72, 52)                                    # the edge strips' swatch

# the roundels: centre, and the radii of the blue, the white and the red across the sheet; each is 1.088 as tall
ROUNDELS = [(190, 928, 33, 70.5, 111), (1546, 928, 33, 70.5, 111), (132, 1779, 14, 34, 52), (1364, 1779, 14, 34, 52)]
TALL = 1.088
FRENCH = ((38, 62, 138), (226, 223, 212), (188, 38, 34))                               # blue, white, red
LETTERS = [(1855, 1306, 1939, 1541), (1841, 1576, 1925, 1811)]                         # the rudder's white bands
INTERIOR = os.path.join(os.path.dirname(SKIN), 'interior.jpg')
PANEL = os.path.join(os.path.dirname(SKIN), '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                     'nieuport-11', 'panel.jpg')        # the instrument board's sheet, which no build remakes
SPRUCE, WALNUT, FIGURE = (132, 108, 74), (84, 60, 40), 0.33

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


def streaked(a):
    """How strongly the paint is streaked, in the fuselage's side: the deviation of what a broad blur leaves."""
    x0, y0, x1, y1 = PROBE
    part = a[y0:y1, x0:x1].mean(-1)
    return float((part - ndimage.gaussian_filter(part, 12)).std())


def calm(a):
    """Each colour of the camouflage brought toward its own local tone: the green and the brown are told apart by
    their red and green, and each texel takes the mean of its own colour about it and STREAKS of what it differed by."""
    Y, X = np.mgrid[0:a.shape[0], 0:a.shape[1]]
    keep = np.zeros(a.shape[:2], bool)
    for x, y, r in MARKS:
        keep |= np.hypot(X - x, Y - y) < r + 8
    for x0, y0, x1, y1 in FABRIC:
        part = a[y0:y1, x0:x1]
        soft = ndimage.gaussian_filter(part, (5, 5, 0))
        paint = (soft.sum(-1) < 356) & ~keep[y0:y1, x0:x1]
        difference = ndimage.gaussian_filter(part[..., 0] - part[..., 1], 1.5)
        crisp = 1.0 / (1.0 + np.exp(-(difference - 5) / 1.2))       # brown against green, the edge about a texel wide
        brown = difference > 5
        out = part.copy()
        tones = []
        for kind in (paint & brown, paint & ~brown):
            weight = ndimage.gaussian_filter(kind.astype(float), TONE)
            tone = ndimage.gaussian_filter(part * kind[..., None], (TONE, TONE, 0)) / np.maximum(weight, 1e-3)[..., None]
            tones.append(tone if kind.sum() >= 100 else None)
        if tones[0] is None or tones[1] is None:
            continue
        mixed = [t + STREAKS * (part - t) for t in tones]
        paint_k = ndimage.gaussian_filter(paint.astype(float), 1.0)[..., None]
        made = mixed[0] * crisp[..., None] + mixed[1] * (1 - crisp[..., None])
        out = out * (1 - paint_k) + made * paint_k
        a[y0:y1, x0:x1] = out


def roundels(a):
    """Each roundel drawn again, four samples a texel each way."""
    n = 4
    for cx, cy, blue, white, red in ROUNDELS:
        r = int(red * TALL) + 4
        y, x = (np.mgrid[0:2 * r * n, 0:2 * r * n] + 0.5) / n - r
        d = np.hypot(x, y / TALL)
        fine = np.zeros(d.shape + (4,))
        for radius, rgb in ((red, FRENCH[2]), (white, FRENCH[1]), (blue, FRENCH[0])):
            fine[d < radius] = rgb + (1.0,)
        small = fine.reshape(2 * r, n, 2 * r, n, 4).mean((1, 3))
        part = a[cy - r:cy + r, cx - r:cx + r]
        k = small[..., 3:]
        part[:] = part * (1 - k) + small[..., :3] / np.maximum(k, 1e-6) * k


def unlettered(a):
    """The rudder's white bands with their lettering painted out: each dark texel, and those about it, takes the
    band's own white, clouded as the band is. Says whether there was any."""
    found = False
    for x0, y0, x1, y1 in LETTERS:
        part = a[y0:y1, x0:x1]
        ink = ndimage.binary_dilation(part.min(-1) < 170, iterations=3)
        if ink.sum() < 150:
            continue
        white = np.median(part[~ink], axis=0)
        cloud = ndimage.gaussian_filter(np.where(ink, white.mean(), part.mean(-1)), 8) / white.mean()
        k = ndimage.gaussian_filter(ink.astype(float), 1.0)[..., None]
        part[:] = part * (1 - k) + white[None, None] * cloud[..., None] * k
        found = True
    return found


def timber(path, tone):
    """A cockpit sheet's two pieces of orange timber, the upper half, to a dull wood of `tone`."""
    a = np.array(Image.open(path).convert('RGB'), float)
    top = a[:512]
    wood = (top[..., 0] - top[..., 2] > 70) & (top[..., 2] < 140)
    wood[:130, :258] = False                                    # the sheet's two swatches of plain colour
    if wood.mean() < 0.5:
        return False
    light = top.mean(-1)
    figure = light / np.maximum(ndimage.gaussian_filter(light, 40), 1) - 1
    new = np.array(tone, float)[None, None] * (1 + FIGURE * ndimage.gaussian_filter(figure, 1.0))[..., None]
    k = ndimage.gaussian_filter(wood.astype(float), 1.0)[..., None]
    a[:512] = top * (1 - k) + new * k
    Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(path, quality=95, subsampling=0)
    return True


def plate(a, box):
    """A cover plate of brushed aluminium, riveted about its edge, with louvres and an exhaust port low down."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    rng = np.random.default_rng(1916 + x0)
    grain = ndimage.gaussian_filter1d(rng.random((h, w)), 9, axis=1)
    out = np.array((112, 114, 112), float)[None, None] * (0.97 + 0.2 * (grain - 0.5))[..., None]     # no speckle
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


def decking(a):
    """The paint of the decking's two parts of the sheet (deck_uvs.py's): each half takes the paint of its own side
    of the fuselage, from that side's upper edge at the decking's rim to deeper in it at the middle, so that the
    camouflage's patches run on over the top and meet along it."""
    d = json.load(open(DECK))
    e = np.array(d['edges'])
    x0, x1, split = d['x0'], d['x1'], d['split']
    sides = []
    for sign in (1, -1):
        q = e[(sign * e[:, 1] > 0.05) & (e[:, 0] > -1.5)]
        along = np.polyfit(q[:, 0], q[:, 2], 1)                 # the side's column for a place along the fuselage
        marks = np.linspace(-1.5, x1, 40)
        rim = np.array([np.percentile(q[np.abs(q[:, 0] - m) < 0.15, 3], 90) if (np.abs(q[:, 0] - m) < 0.15).any()
                        else np.nan for m in marks])
        ok = ~np.isnan(rim)
        rim = ndimage.gaussian_filter1d(np.interp(marks, marks[ok], rim[ok]), 2, mode='nearest')
        sides.append((along, marks, rim))
    painted = []
    for box, fore in ((d['aft'], False), (d['fore'], True)):
        c0, r0, c1, r1 = box
        R, C = np.mgrid[r0:r1, c0:c1].astype(float)
        if fore:
            x, across = split + (R - r0) / (r1 - r0) * (x1 - split), (C - c0) / (c1 - c0)
        else:
            x, across = x0 + (C - c0) / (c1 - c0) * (split - x0), (r1 - R) / (r1 - r0)
        x = np.clip(x, -1.9, x1 - 0.04)
        depth = 6 + (1.0 - np.abs(across - 0.5) * 2) * np.interp(x, [-1.9, 0.5, x1], [36, 110, 130])
        halves = []
        for along, marks, rim in sides:
            at = [np.interp(x, marks, rim) + depth, np.polyval(along, x)]
            halves.append(np.stack([ndimage.map_coordinates(a[..., k], at, order=1, mode='nearest')
                                    for k in range(3)], -1))
        w = np.clip((across - 0.5) / 0.06, -1, 1)
        w = (0.5 + 0.5 * w * (1.5 - 0.5 * w * w))[..., None]
        painted.append((box, halves[0] * w + halves[1] * (1 - w)))
    return painted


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
    if streaked(a) > 1.0:
        calm(a)
        changed.append('the streaks calmed')
    x0, y0, x1, y1 = STRIP
    if a[1180, 1960, 0] - a[1180, 1960, 2] > 60:
        grain = ndimage.gaussian_filter1d(np.random.default_rng(1911).random((y1 - y0, x1 - x0)), 6, axis=1)
        a[y0:y1, x0:x1] = np.array(TRIM, float)[None, None] * (0.94 + 0.12 * grain)[..., None]
        changed.append('the edge strips dull')
    if a[928, 190 + 90, 0] > 205:                               # the source's pure red
        roundels(a)
        changed.append('the roundels drawn again')
    if unlettered(a):
        changed.append("the rudder's lettering painted out")
    for (c0, r0, c1, r1), paint in decking(a):
        if np.abs(a[r0:r1, c0:c1] - paint).mean() > 3:
            a[r0:r1, c0:c1] = paint
            if 'the decking painted' not in changed:
                changed.append('the decking painted')
    if timber(INTERIOR, SPRUCE):
        print('mended interior.jpg: the timber a dull spruce')
    if timber(PANEL, WALNUT):
        print('mended panel.jpg: the board a dark walnut')
    print('streaks %.2f' % streaked(a))
    if not changed:
        print('the skin is mended')
        return
    Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(SKIN, quality=97, subsampling=0)
    print('mended texture.jpg: %s' % ', '.join(changed))


if __name__ == '__main__':
    main()
