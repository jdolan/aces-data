#!/usr/bin/env python3
"""
Cleans the Albatros C.III's paint, on the upscaled sheets that its skins are made from. The source paints a worn
machine: brown lines across the wings at every rib, heavier than any photograph shows, a fin and rudder greener
than the wings, little stencilled boxes along the hinges, grey-green grime and thick black panel lines on the
plywood, scorch marks round the cockpits, and a mottle on the nose's metal.

- the linen (the wings' sheet): one clear-doped cream on every surface that is cream, the fin and rudder too, with
  a third of the source's fine drawing left, so that the ribs are faint tapes; a livery's blue undersides keep their
  own colour. The crosses and the serial are drawn again from their own shapes, solid and sharp; the small dark
  boxes and stencils go.
- the plywood (the fuselage's sheet): the warm amber of the Albatros D.Va's varnished skin, as the Kraków C.I's
  bare panels are, with the grain's fine figure kept and the broad stains taken out; the panel lines thinned to
  half their darkness.
- the nose's painted metal: its own grey-green, even.

    clean.py

Reads $ACES_SOURCES/albatros-c3/up/{albatros_ciii_w,ciii1359-16W}.png and the fuselage sheets that nose.py wrote,
{albatros_ciii_F,ciii1359-16F}-nose.png, and writes each beside them as <name>-clean.png, which
surfaces/albatros-c3.py and liveries/albatros-c3.py take. Every texel is computed from the sheet's own. Run with
Python's -I, after nose.py and before acsurfaces.py; needs numpy, scipy and Pillow. Run it again and it writes the
same.
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage

UP = os.path.join(os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources')), 'albatros-c3', 'up')
GROUND = 30                     # a texel within this of the sheet's corner colour is no part's
KEEP = 0.33                     # how much of the linen's fine drawing is left: rib lines as faint tapes
FINE = 9.0                      # texels: what is finer than this is drawing, what is broader a stain
MARKING = 2500                  # a dark shape of this many texels is a cross
INK = (34.0, 34.0, 33.0)        # the crosses' and the serial's black
LETTER = 150                    # and one of this many, with a stroke three texels wide, a letter of the serial
TAIL = 1750                     # the fin and rudder, which carry the serial, lie below this row of the wings' sheet
# what is not linen on the wings' sheet: the radiator's tank strips and the old airscrew's wood
OTHER = (0, 1340, 830, 1860)
AMBER = (178.0, 134.0, 80.0)    # varnished birch plywood, between the D.Va's skin (162, 105, 46) and the B.II's paler one
GRAIN = 1.4                     # the plywood's fine figure, drawn a little stronger than the source's
LINES = 0.5                     # and of its panel lines' darkness
STAIN = 0.3                     # and of its broad tone, panel to panel
FIELD = (226.0, 224.0, 214.0)   # a cross's white field
PALE = (470, 585)               # the columns beside the pilot's rim where the source smears a pale patch
RIM = (560, 860, 1080, 1100)     # the cockpits' rims on the fuselage's sheet, which are no smear
BROAD = 45.0                    # texels: a stain or a scorch mark is broader than the grain


def blurred(values, mask, sigma):
    """A blur of `values` over `mask` alone, so that nothing outside it bleeds in."""
    weight = ndimage.gaussian_filter(mask.astype(float), sigma)
    if values.ndim == 2:
        return ndimage.gaussian_filter(values * mask, sigma) / np.maximum(weight, 1e-3)
    return np.dstack([ndimage.gaussian_filter(values[..., k] * mask, sigma) for k in range(values.shape[2])]) / \
        np.maximum(weight, 1e-3)[..., None]


def edge(mask):
    """A mask's shape drawn again with a clean, soft edge a texel wide."""
    return np.clip((ndimage.gaussian_filter(mask.astype(float), 1.2) - 0.5) * 2.5 + 0.5, 0, 1)


def linen(name):
    a = np.asarray(Image.open(os.path.join(UP, name + '.png')).convert('RGB'), float)
    h, w = a.shape[:2]
    lum = a.mean(2)
    part = np.abs(a - a[2, 2]).max(2) > GROUND
    part = ndimage.binary_opening(part, iterations=2)
    part[OTHER[1]:OTHER[3], OTHER[0]:OTHER[2]] = False
    labels, count = ndimage.label(ndimage.binary_closing(part, iterations=3))
    out = a.copy()
    cream = np.median(a[part & (lum > 150) & (a[..., 0] > a[..., 2] + 25)], axis=0)
    for island in range(1, count + 1):
        here = labels == island
        if here.sum() < 4000:
            continue
        box = ndimage.find_objects(here.astype(int))[0]
        box = (slice(max(box[0].start - 30, 0), box[0].stop + 30), slice(max(box[1].start - 30, 0), box[1].stop + 30))
        # with the notches that a dark stain bit out of its edge
        m = ndimage.binary_fill_holes(ndimage.binary_closing(here[box], iterations=12))
        others = np.flatnonzero(np.bincount(labels[box].ravel()) >= 4000)
        m &= ~ndimage.binary_dilation(np.isin(labels[box], others[(others > 0) & (others != island)]), iterations=2)
        c, l = a[box], lum[box]
        tone = np.median(l[m])
        # the markings: dark shapes as large as a cross, and the serial's letters; a white field or border stays
        # a cross is dark, large, about as wide as it is tall and clear of the surface's edge: a stain is not. It is
        # drawn again as the mean of its own eight reflections, which mends an arm that a wash or a hinge has eaten
        inside = ndimage.binary_erosion(m, iterations=6)
        ink = np.zeros(m.shape)
        # a stain joins a cross at one tone and a wash parts it at another: each is looked for at several
        for dark, stroke in ((0.68, 6), (0.6, 6), (0.68, 4), (0.75, 4)):
            solid = ndimage.binary_opening(inside & (l < dark * tone) & (ink < 0.5), iterations=stroke)
            shapes, n = ndimage.label(solid)
            for i, where in enumerate(ndimage.find_objects(shapes), 1):
                shape = shapes[where] == i
                # less the hinge's dark line, which runs on from an arm's end
                rows, columns = shape.sum(1), shape.sum(0)
                ys, xs = np.flatnonzero(rows > 0.2 * rows.max()), np.flatnonzero(columns > 0.2 * columns.max())
                where = (slice(where[0].start + ys[0], where[0].start + ys[-1] + 1),
                         slice(where[1].start + xs[0], where[1].start + xs[-1] + 1))
                shape = shapes[where] == i
                high, wide = shape.shape
                if shape.sum() < MARKING or not 0.7 < wide / high < 1.43 or shape.mean() < 0.28:
                    continue
                corner = max(high, wide) // 5
                if max(q.mean() for q in (shape[:corner, :corner], shape[:corner, -corner:], shape[-corner:, :corner],
                                          shape[-corner:, -corner:])) > 0.15:
                    continue                                # a cross's corners are empty: a blot's are not
                half = max(high, wide) // 2 + 3
                y, x = (where[0].start + where[0].stop) // 2, (where[1].start + where[1].stop) // 2
                darkness = np.clip((0.8 * tone - l) / (0.3 * tone), 0, 1) * m

                def about(y, x):
                    return darkness[y - half:y + half, x - half:x + half]
                # its centre is where it is most its own reflection, which an eaten arm's end does not move
                places = [(y + dy, x + dx) for dy in range(-14, 15, 2) for dx in range(-14, 15, 2)
                          if y + dy >= half and x + dx >= half and y + dy + half <= m.shape[0]
                          and x + dx + half <= m.shape[1]]
                if not places:
                    continue
                y, x = max(places, key=lambda p: (about(*p) * about(*p)[::-1, ::-1] * about(*p)[:, ::-1]).sum())
                square = about(y, x)
                mean = sum(f(g) for g in (square, square.T) for f in (lambda q: q, np.flipud, np.fliplr,
                                                                     lambda q: q[::-1, ::-1])) / 8
                ink[y - half:y + half, x - half:x + half] = np.maximum(ink[y - half:y + half, x - half:x + half],
                                                                        edge(ndimage.binary_fill_holes(mean > 0.5)))
        crosses = ink > 0.5
        if box[0].stop - 30 > TAIL:                     # the serial: the large letters, and the small ones beside them
            solid = ndimage.binary_opening(inside & ~ndimage.binary_dilation(crosses, iterations=4) &
                                           (l < 0.7 * tone), iterations=1)
            solid[:max(TAIL - box[0].start, 0)] = False
            shapes, n = ndimage.label(solid)
            boxes = ndimage.find_objects(shapes)
            big = np.zeros_like(m)
            for i, where in enumerate(boxes, 1):
                high, wide = where[0].stop - where[0].start, where[1].stop - where[1].start
                if (shapes[where] == i).sum() >= LETTER and 20 < high < 90 and wide < 90:
                    big[where] = True
            beside = ndimage.binary_dilation(big, structure=np.ones((1, 3)), iterations=60) & \
                ndimage.binary_dilation(big, structure=np.ones((3, 1)), iterations=12)
            beside = ndimage.binary_dilation(beside, iterations=6)
            for i, where in enumerate(boxes, 1):
                shape = shapes[where] == i
                if shape.sum() >= 10 and beside[where].all() and where[0].stop - where[0].start < 90:
                    ink[where] = np.maximum(ink[where], edge(shape) * shape)
            # and the paler small ones, the year after the stroke
            solid = ndimage.binary_opening(inside & ~ndimage.binary_dilation(crosses, iterations=4) & beside &
                                           (ink < 0.5) & (l < 0.86 * tone), iterations=1)
            solid[:max(TAIL - box[0].start, 0)] = False
            shapes, n = ndimage.label(solid)
            boxes = ndimage.find_objects(shapes)
            for i, where in enumerate(boxes, 1):
                shape = shapes[where] == i
                if shape.sum() >= 10 and beside[where].all() and where[0].stop - where[0].start < 90:
                    ink[where] = np.maximum(ink[where], edge(shape) * shape)
        letters = ink > 0.5
        white = m & (l > 1.18 * tone) & (np.ptp(c, axis=2) < 30)
        white = ndimage.binary_opening(white, iterations=3)
        cloth = m & ~letters & ~white
        colour = np.median(c[cloth], axis=0)
        if np.abs(colour - cream).max() < 45:           # every cream surface the one cream, the fin too
            colour = cream
        # the fine drawing: each texel's tone against its neighbourhood's, with the markings left out of both
        plain = m & ~ndimage.binary_dilation(letters | white, iterations=3)
        near = blurred(l, plain, FINE)
        fine = np.where(plain, l / np.maximum(near, 1), 1.0)
        fine = np.clip(fine, 0.6, 1.25)
        painted = colour[None, None] * (1 + KEEP * (fine - 1))[..., None]
        painted = np.where(white[..., None], c, painted)
        k = ink[..., None]
        painted = painted * (1 - k) + np.array(INK) * k
        # to the island's edge and a little past it, so that no dark rim is left to bleed in
        grown = ndimage.binary_dilation(m, iterations=4)
        fill = np.where(m[..., None], painted, colour[None, None])
        out[box] = np.where(grown[..., None], fill, out[box])
    Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(os.path.join(UP, name + '-clean.png'))
    return cream


def plywood(name):
    a = np.asarray(Image.open(os.path.join(UP, name + '-nose.png')).convert('RGB'), float)
    lum = a.mean(2)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    part = np.abs(a - a[2, 2]).max(2) > GROUND
    sat = (a.max(2) - a.min(2)) / np.maximum(a.max(2), 1)
    wood = part & (r > g) & (g > b) & (sat > 0.22) & (lum > 40)
    wood = ndimage.binary_closing(ndimage.binary_opening(wood, iterations=2), iterations=2)
    # the panel lines and small stains: thin dark things within the wood
    thin = ndimage.binary_closing(wood, iterations=6) & ~wood & part & (lum < 150)
    thin &= ~ndimage.binary_opening(part & ~wood, iterations=5)
    # and the stains: dull brown smears within the skin, which are neither a grey fitting nor a hole nor a white field
    within = ndimage.binary_closing(wood, iterations=14) & part & ~wood
    stain = within & (lum > 55) & (lum < 185) & ~((sat < 0.16) & (lum > 95))
    stain = ndimage.binary_opening(stain, iterations=1) & ~thin
    field = wood | thin | stain
    labels, count = ndimage.label(field)
    sizes = ndimage.sum(field, labels, range(1, count + 1))
    field = np.isin(labels, 1 + np.flatnonzero(sizes >= 20000))         # the skin's panels, not a strut's swatch
    wood &= field
    thin &= field
    stain &= field
    out = a.copy()
    near = blurred(lum, wood, 6.0)
    broad = blurred(lum, wood, BROAD)
    level = np.median(lum[wood])
    figure = np.clip(np.where(wood, lum / np.maximum(near, 1), 1.0), 0.75, 1.2)
    line = np.clip(np.where(thin, lum / np.maximum(broad, 1), 1.0), 0.3, 1.0)
    tone = 1 + STAIN * (np.clip(broad / level, 0.7, 1.3) - 1)
    shade = tone * (1 + GRAIN * (figure - 1)) * (1 - LINES * (1 - line))
    # a dark smear broader than a panel line, on the wood itself: the exhaust's and the oil's
    smear = ndimage.binary_opening(field & (lum < 0.8 * broad) & (lum > 40), iterations=4)
    smear = ndimage.binary_dilation(smear, iterations=8) & field
    smear[RIM[1]:RIM[3], RIM[0]:RIM[2]] = False
    shade = np.where(stain | smear, 1 + 0.5 * (tone - 1), shade)
    painted = np.array(AMBER)[None, None] * shade[..., None]
    k = ndimage.gaussian_filter(field.astype(float), 0.8)[..., None] * field[..., None]
    out = a * (1 - k) + painted * k
    # the nose's painted metal: grey-green and mid-toned, ahead of the wood on each chart; even
    metal = part & ~field & (sat < 0.22) & (lum > 85) & (lum < 175) & (g >= b) & (r >= b)
    metal = ndimage.binary_opening(metal, iterations=3)
    labels, count = ndimage.label(metal)
    sizes = ndimage.sum(metal, labels, range(1, count + 1))
    metal = np.isin(labels, 1 + np.flatnonzero(sizes >= 6000))
    # with the dark mottle and the shading painted within it
    metal = ndimage.binary_closing(metal, iterations=8) & part & ~field & (sat < 0.3) & (lum > 60) & (lum < 190) & (g >= b) & (r >= b)
    if metal.any():
        colour = np.median(a[metal], axis=0)
        near = blurred(lum, metal, 5.0)
        figure = np.clip(np.where(metal, lum / np.maximum(near, 1), 1.0), 0.8, 1.15)
        painted = colour[None, None] * (1 + 0.5 * (figure - 1))[..., None]
        painted = np.where((lum < 0.85 * np.median(lum[metal]))[..., None] & ~ndimage.binary_opening(lum < 0.85 * np.median(lum[metal]), iterations=3)[..., None], painted, colour[None, None] * np.ones_like(a))
        k = ndimage.gaussian_filter(metal.astype(float), 0.8)[..., None] * metal[..., None]
        out = out * (1 - k) + painted * k
    # the pale smear beside the pilot's rim
    y0, y1, x0, x1 = RIM[1], RIM[3], PALE[0], PALE[1]
    pale = (sat[y0:y1, x0:x1] < 0.2) & (lum[y0:y1, x0:x1] > 135) & part[y0:y1, x0:x1]
    k = ndimage.gaussian_filter(pale.astype(float), 1.5)[..., None]
    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - k) + np.array(AMBER) * k
    # each cross on its white field: the field a clean rectangle, the cross the mean of its own reflections
    white = ndimage.binary_opening(part & (lum > 160) & (sat < 0.24), iterations=3)
    labels, count = ndimage.label(ndimage.binary_closing(white, iterations=4))
    fields = 0
    for i, where in enumerate(ndimage.find_objects(labels), 1):
        high, wide = where[0].stop - where[0].start, where[1].stop - where[1].start
        if (labels[where] == i).sum() < 5000 or not 0.8 < wide / high < 1.25:
            continue
        half = min(high, wide) // 2
        y, x = (where[0].start + where[0].stop) // 2, (where[1].start + where[1].stop) // 2
        square = np.clip((150 - lum[y - half:y + half, x - half:x + half]) / 60, 0, 1)
        mean = sum(f(g) for g in (square, square.T) for f in (lambda q: q, np.flipud, np.fliplr,
                                                             lambda q: q[::-1, ::-1])) / 8
        cross = ndimage.binary_fill_holes(mean > 0.5)
        if not 0.2 < cross.mean() < 0.6:
            continue
        k = edge(cross)[..., None]
        out[y - half:y + half, x - half:x + half] = np.array(FIELD) * (1 - k) + np.array(INK) * k
        fields += 1
    Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(os.path.join(UP, name + '-clean.png'))
    return int(wood.sum()), int(metal.sum()), fields


def main():
    for name in ('albatros_ciii_w', 'ciii1359-16W'):
        print('%s: linen %s' % (name, linen(name).round().astype(int).tolist()))
    for name in ('albatros_ciii_F', 'ciii1359-16F'):
        print('%s: %d texels of plywood, %d of painted metal, %d crosses on white fields' % ((name,) + plywood(name)))


if __name__ == '__main__':
    main()
