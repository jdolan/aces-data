#!/usr/bin/env python3
"""
Sharpens the Fokker E.III's iron crosses. Its skin, a sheet 2048 square, drew each on so few texels that the viewer
showed ragged edges, the fuselage's most. The skin and its maps are enlarged to 4096, and each cross is drawn anew over
its old place, in the shape measured from the old one, its edges smooth; its field and its ink keep their grime.
Run after a conversion and the weathering.

    crosses.py

Run with Python's -I; needs numpy, scipy and Pillow. It marks the texture.jpg that it writes, and leaves one so marked
alone: a weathering run again writes one without the mark.
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces',
                      'models', 'aircraft', 'fokker-e3')
SIZE = 4096
# the square of the old sheet that holds each cross and nothing else dark: the wings', the fuselage's, the rudder's
BOXES = ((196, 909, 466, 1180), (1193, 909, 1463, 1180), (868, 272, 1008, 414), (1185, 682, 1325, 824),
         (890, 1612, 1170, 1920), (1292, 1612, 1572, 1920))
SS = 4                          # supersampled, then averaged down
MARK = b'crosses drawn anew'       # the comment of the JPEG that this wrote


def shape(dark):
    """A cross pattee's centre, its half-width at its waist and at its arms' ends, and its arms' length, measured from
    the texels of its ink."""
    ys, xs = np.nonzero(dark)
    cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
    length = ((xs.max() + 1 - xs.min()) + (ys.max() + 1 - ys.min())) / 4
    y, x = np.mgrid[0:dark.shape[0], 0:dark.shape[1]] + 0.5

    def half(at):
        """The half-width of the arms at a share of their length from the centre."""
        widths = []
        for along, across in ((x - cx, y - cy), (y - cy, x - cx)):
            for sign in (1, -1):
                line = dark & (np.abs(sign * along - at * length) < 1.0)
                if not line.any():
                    continue
                run = np.unique(np.floor(across[line]))             # this arm's: the unbroken run about its axis
                mine = run[np.argmin(np.abs(run))]
                breaks = np.flatnonzero(np.diff(run) > 2)
                low = run[max([b + 1 for b in breaks if run[b + 1] <= mine], default=0)]
                high = run[min([b for b in breaks if run[b] >= mine], default=len(run) - 1)]
                widths.append((high - low + 1) / 2)
        return float(np.median(widths))

    waist, far = half(0.3), half(0.92)
    end = waist + (far - waist) * ((1 - 0.3) / (0.92 - 0.3)) ** 2
    return cx, cy, waist, max(end, waist), length


def outline(waist, end, length):
    """A cross pattee about the origin: arms that flare in a curve from a square waist."""
    d = np.linspace(waist, length, 32)
    w = waist + (end - waist) * ((d - waist) / (length - waist)) ** 2
    arm = list(zip(d, -w)) + list(zip(d[::-1], w[::-1]))       # each arm ends where the next begins
    points = []
    for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        points += [(c * x - s * y, s * x + c * y) for x, y in arm]
    return points


def spread(image, known):
    """An image with each texel that is not known taken from the nearest that is."""
    _, at = ndimage.distance_transform_edt(~known, return_indices=True)
    return image[at[0], at[1]]


def redraw(sheet, box):
    """Draws the cross in a box of the 4096 sheet anew."""
    x0, y0, x1, y1 = (c * SIZE // 2048 for c in box)
    area = sheet[y0:y1, x0:x1].astype(float)
    light = area.mean(2)
    mid = (np.percentile(light, 5) + np.percentile(light, 75)) / 2
    lab, n = ndimage.label(light < mid)
    dark = lab == 1 + int(np.argmax(ndimage.sum(light < mid, lab, range(1, n + 1))))     # the cross, not the grime
    cx, cy, waist, end, length = shape(dark)
    over = Image.new('L', ((x1 - x0) * SS, (y1 - y0) * SS), 0)
    ImageDraw.Draw(over).polygon([((cx + x) * SS, (cy + y) * SS) for x, y in outline(waist, end, length)], fill=255)
    cover = np.asarray(over.resize((x1 - x0, y1 - y0), Image.BOX), float)[..., None] / 255
    grown = ndimage.binary_dilation(dark, iterations=16)        # with the soft edge the enlargement left about it
    # what lay under the old cross: the nearest of the field, softened, with the weave's own strength of grain
    soft = ndimage.gaussian_filter(spread(area, ~grown), (9, 9, 0))
    weave = (area - ndimage.gaussian_filter(area, (3, 3, 0))).mean(2)[~grown].std()
    grain = ndimage.gaussian_filter(np.random.default_rng(1915).standard_normal(grown.shape), 0.8)
    field = np.where(grown[..., None], soft + (grain / grain.std() * weave)[..., None], area)
    core = ndimage.binary_erosion(dark, iterations=5)
    cloud = ndimage.gaussian_filter(np.random.default_rng(1916).standard_normal(grown.shape), 9)
    ink = np.median(area[core], axis=0) * (1 + 0.1 * cloud / cloud.std())[..., None]
    # only where the old cross or the new one lies: the field's own weave is left as it is
    touched = (grown | (cover[..., 0] > 0))[..., None]
    sheet[y0:y1, x0:x1] = np.clip(np.where(touched, field * (1 - cover) + ink * cover, area), 0, 255).round()
    return int(round(2 * length))


def main():
    path = os.path.join(FOLDER, 'texture.jpg')
    if Image.open(path).info.get('comment') == MARK:
        print('the skin is sharp already')
        return
    sheet = np.array(Image.open(path).convert('RGB').resize((SIZE, SIZE), Image.LANCZOS))
    print('crosses %s texels across' % ', '.join(str(redraw(sheet, box)) for box in BOXES))
    Image.fromarray(sheet).save(path, quality=90, comment=MARK)
    for name, extra in (('texture_norm.jpg', dict(quality=90)), ('texture_spec.png', dict(optimize=True))):
        p = os.path.join(FOLDER, name)
        Image.open(p).resize((SIZE, SIZE), Image.LANCZOS).save(p, **extra)


if __name__ == '__main__':
    main()
