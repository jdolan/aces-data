#!/usr/bin/env python3
"""Draws the Fokker Dr.I's fuselage and rudder crosses anew in every skin, where the model's own are stepped and
soft: the black cross with its flared arms and a white edge about it, at the proportions of the wings' (crosses.py),
each edge smooth, on the paint that the old cross stood on.

    python3 -I -B scripts/aces/aircraft/fokker-dr1/fuselage_crosses.py [directory]

The crosses are found in each skin as its dark blobs of the right size and shape at the four places that they lie (the model's UVs
are the same in every skin). Each is covered with the paint round it, then drawn over, supersampled. Run after
relief.py and red.py, whose stamp (relief.json) it carries on; run again it changes nothing. Needs numpy, scipy, Pillow.
"""
import hashlib, json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

DIRECTORY = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..',
                         'target', 'aces', 'models', 'aircraft', 'fokker-dr1')
SKINS = ['dr1', 'dr1-factory', 'dr1-jacobs', 'dr1-jasta18', 'dr1-jasta26', 'dr1-lothar', 'dr1-richthofen', 'dr1-voss']
# crosses.py's proportions, in units of the black cross's arm length 276: waist, arms' ends, length
BLACK = (82.0, 112.0, 276.0)
WHITE = (115.0, 154.0, 300.0)
LINEN = np.array((232, 230, 221), float)
INK = np.array((24, 24, 24), float)
SS = 4


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.sha1(f.read()).hexdigest()


def cross(waist, end, length):
    d = np.linspace(waist, length, 24)
    w = waist + (end - waist) * ((d - waist) / (length - waist)) ** 2
    arm = list(zip(d, w)) + list(zip(d[::-1], -w[::-1]))
    points = []
    for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        points += [(c * x - s * y, s * x + c * y) for x, y in arm]
    return points


# Where the model's four crosses lie in every skin (they share one layout): the fuselage's two and the rudder's two
PLACES = [(1128, 1079), (822, 1148), (245, 1324), (558, 1395)]
REACH = 70


def find(img):
    """The crosses' boxes (x0, y0, x1, y1): in each place, the dark blob that is about square, of a cross's size and
    fill. A skin that paints a cross otherwise (a dark ground, a band across it) gives none there."""
    lum = img.astype(np.float32).max(axis=2)
    found = []
    for px, py in PLACES:
        win = lum[py - REACH:py + REACH, px - REACH:px + REACH] < 75
        win = ndimage.binary_opening(win, iterations=2)
        labels, n = ndimage.label(win)
        for i, sl in enumerate(ndimage.find_objects(labels), 1):
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            fill = (labels[sl] == i).sum() / float(h * w)
            cx, cy = (sl[1].start + sl[1].stop) / 2.0 - REACH, (sl[0].start + sl[0].stop) / 2.0 - REACH
            if 70 <= w <= 110 and 70 <= h <= 110 and 0.8 < w / h < 1.25 and 0.45 < fill < 0.75 and abs(cx) < 25 and abs(cy) < 25:
                found.append((px - REACH + sl[1].start, py - REACH + sl[0].start, px - REACH + sl[1].stop, py - REACH + sl[0].stop))
                break
    return found


def redraw(img, box):
    x0, y0, x1, y1 = box
    cx, cy, lx, ly = (x0 + x1) / 2.0, (y0 + y1) / 2.0, (x1 - x0) / 2.0, (y1 - y0) / 2.0
    reach = 1.55 * max(lx, ly)
    X0, Y0 = int(max(cx - reach, 0)), int(max(cy - reach, 0))
    X1, Y1 = int(min(cx + reach, img.shape[1])), int(min(cy + reach, img.shape[0]))
    patch = img[Y0:Y1, X0:X1].astype(np.float32)
    lum = patch.mean(axis=2)
    black = patch.max(axis=2) < 75          # not a dark red, whose mean is as low
    yy, xx = np.mgrid[Y0:Y1, X0:X1]
    # the old cross and its white edge: the dark texels, and what lies within a fifth of the cross of them
    old = ndimage.binary_dilation(black, iterations=max(3, int(0.22 * max(lx, ly))))
    old &= (np.abs(xx - cx) < 1.17 * lx) & (np.abs(yy - cy) < 1.17 * ly)
    ring = ndimage.binary_dilation(old, iterations=5) & ~old
    pale = old & (lum > 170) & (patch.max(axis=2) - patch.min(axis=2) < 40)
    if ring.sum() < 50:
        return False
    # the paint that lay under the old cross, carried in from round it, then a little of the cloth's grain back
    # (by the nearest paint outside it, so that the edge of a panel or a band is kept where it lies, not blurred)
    idx = ndimage.distance_transform_edt(old, return_distances=False, return_indices=True)
    cover = patch[idx[0], idx[1]]
    cover = np.where(old[..., None], ndimage.gaussian_filter(cover, (1.0, 1.0, 0)), patch)
    grain = patch - ndimage.gaussian_filter(patch, (2.5, 2.5, 0))
    rng = np.random.default_rng(int(cx) * 7919 + int(cy))
    sample = grain[ring & ~ndimage.binary_dilation(old, iterations=6)] if (ring & ~ndimage.binary_dilation(old, iterations=6)).sum() > 200 else grain[ring]
    noise = ndimage.gaussian_filter(rng.normal(size=lum.shape), 0.8)
    noise /= max(noise.std(), 1e-6)
    cover = np.clip(cover + noise[..., None] * np.minimum(sample.std(axis=0), 6.0)[None, None, :] * 0.6, 0, 255)
    soft = np.clip(ndimage.gaussian_filter(old.astype(np.float32), 0.9) * 1.3, 0, 1)[..., None]
    out = patch * (1 - soft) + cover * soft
    # the white in the old edge tells the white's shade under this skin's shading; else linen as it is
    white = np.median(patch[pale], axis=0) if pale.sum() > 40 else LINEN
    white = np.clip(white, 150, 250)
    ink = INK * np.clip(float(np.median(lum[black & (lum < 40)])) / 24.0, 0.6, 1.8) if (black & (lum < 40)).sum() > 100 else INK
    h, w = Y1 - Y0, X1 - X0
    layers = []
    for dims in (WHITE, BLACK):
        img_l = Image.new('L', (w * SS, h * SS), 0)
        k = BLACK[2]            # both in the black cross's length
        pts = [((cx - X0 + x / k * lx) * SS, (cy - Y0 + y / k * ly) * SS) for x, y in cross(*dims)]
        ImageDraw.Draw(img_l).polygon(pts, fill=255)
        layers.append(np.asarray(img_l.resize((w, h), Image.BOX), np.float32)[..., None] / 255.0)
    out = out * (1 - layers[0]) + white * layers[0]
    out = out * (1 - layers[1]) + ink * layers[1]
    img[Y0:Y1, X0:X1] = np.clip(out + 0.5, 0, 255).astype(np.uint8)
    return True


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    done = stamp.setdefault('fuselage_crosses', {})
    for skin in SKINS:
        path = os.path.join(directory, skin + '.jpg')
        if not os.path.exists(path):
            continue
        was = digest(path)
        if done.get(skin) == was:
            continue
        img = np.array(Image.open(path).convert('RGB'))
        boxes = find(img)
        n = sum(redraw(img, b) for b in boxes)
        Image.fromarray(img).save(path, quality=95, subsampling=0)
        now = digest(path)
        for key in [k for k, v in stamp.items() if v == was and k != 'fuselage_crosses']:
            stamp[key] = now                    # relief.py's and red.py's: this skin is shaded, and deepened, already
        done[skin] = now
        print('%s: %d crosses drawn anew' % (skin, n))
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
