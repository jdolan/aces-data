#!/usr/bin/env python3
"""Cuts aces's cumulus puff sprites, target/aces/sprites/cumulus/cumulus_<n>.png, from photographs of
cumulus against a clear sky: those that target/aces/docs/sprites-cumulus.txt lists, by their pxhere
IDs, with the URL of each original and its SHA-256.

    cumulus_photos.py [--cache DIR] [--count N] [--size PIXELS] [--sheet SHEET.png]

Each original is downloaded once into the cache (~/.cache/aces/cumulus by default), politely, a few
seconds apart, and checked against its SHA-256; then, for each photograph in the order listed:

- the sky is keyed out: a smooth gradient is fitted through the surely blue sky, and each pixel taken
  as a gray cloud over it, so that the difference of its red and its blue, which the gray cloud has
  none of, gives the cloud's coverage, and then its gray;
- puffs are found, square windows about whole clouds or clusters of billows, at several sizes, whose
  middle is solid cloud and whose rim is mostly sky on every side, so that each has its own ragged
  edge, not one cut through a cloud, nor a hazy or stratiform bank; none touches the photograph's
  edge, nor holds anything that is not cloud or sky. Photographs with the sun in them are not listed;
- each puff's large-scale shading, the photograph's own sun and the shadow of its base seen from
  below, is flattened away, since the client game shades each puff by its height and by the sun, and
  its finest detail is softened a little, which is noise as much as cloud at the sprite's size, while
  its billows and its wisps are kept;
- it is scaled to the sprite's size, faded to clear at its rim, and written gray, with its coverage as
  its alpha.

The best puffs of each photograph, by how whole they are, are taken in turn from each, so that every
photograph gives some, until there are COUNT (24 by default) of SIZE pixels (320): so many, so large,
fit in the client game's sprite atlas without growing it. The same originals give the same sprites.
cumulus.py paints procedural puffs in their place, should the photographs go.
"""
import argparse, hashlib, os, re, subprocess, sys, time
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, '..', '..', 'target', 'aces'))
DOC = os.path.join(DATA, 'docs', 'sprites-cumulus.txt')
OUT = os.path.join(DATA, 'sprites', 'cumulus')

# the width, in pixels, at which each photograph is worked, which tames its noise and is still finer
# than any puff is drawn
WORK = 3072


def photos():
    """The photographs that the docs list: each its ID, its original's URL and its SHA-256."""
    text = open(DOC).read()
    entries = []
    for m in re.finditer(r'^(\d+)\n((?:  .*\n?)+)', text, re.M):
        body = m.group(2)
        url = re.search(r'(https://get\.pxhere\.com/\S+\.jpg)', body)
        sha = re.search(r'sha256 ([0-9a-f]{64})', body)
        if url and sha:
            entries.append((m.group(1), url.group(1), sha.group(1)))
    return entries


def download(cache, pid, url, sha, last=[0.]):
    path = os.path.join(cache, f'{pid}.jpg')
    if not os.path.exists(path):
        wait = 3. - (time.time() - last[0])
        if wait > 0:
            time.sleep(wait)
        last[0] = time.time()
        print(f'Downloading {pid}', flush=True)
        subprocess.run(['curl', '-s', '-f', '-A', 'Mozilla/5.0 (compatible; aces-data)', '-o', path, url], check=True)
    digest = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    if digest != sha:
        sys.exit(f'{pid}: SHA-256 {digest} is not the {sha} that the docs record')
    return path


def blur(a, sigma):
    """A Gaussian blur, near enough: three box blurs, by running sums, along each axis."""
    r = max(1, int(round(sigma * 1.73 / 2)))  # three boxes of 2r+1 have about the variance of sigma²
    out = a.astype(np.float64)
    for axis in (0, 1):
        for _ in range(3):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (r + 1, r)
            c = np.cumsum(np.pad(out, pad, mode='edge'), axis=axis)
            if axis == 0:
                out = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
            else:
                out = (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)
    return out


def key(rgb):
    """Keys the sky out of the photograph: its cloud's coverage and gray, and a mask of what is not
    cloud or sky."""
    h, w, _ = rgb.shape
    y, x = np.mgrid[0:h, 0:w] / np.array([h, w], dtype=np.float64)[:, None, None]

    blueness = rgb[..., 2] - rgb[..., 0]
    sky_mask = blueness > np.quantile(blueness, .7)

    A = np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], axis=-1)
    sky = np.empty_like(rgb)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A[sky_mask][::7], rgb[..., c][sky_mask][::7], rcond=None)
        sky[..., c] = A @ coef

    sky_blueness = np.maximum(sky[..., 2] - sky[..., 0], .05)
    alpha = np.clip(1. - blueness / sky_blueness, 0., 1.)
    alpha = np.clip((blur(alpha, 1.) - .07) / .93, 0., 1.)

    lum = rgb.mean(axis=2)
    gray = (lum - (1. - alpha) * sky.mean(axis=2)) / np.maximum(alpha, .05)
    gray = np.clip(np.where(alpha > .03, gray, 1.), 0., 1.)

    # what is neither cloud nor sky: colored or dark where it covers
    chroma = rgb.max(axis=2) - rgb.min(axis=2)
    foreign = (alpha > .3) & ((lum < .25) | ((chroma > .18) & (rgb[..., 1] > rgb[..., 2])))
    return alpha, gray, foreign


def windows(alpha, bad):
    """Candidate puffs: square windows, at several sizes, scored by how whole a cloud they hold."""
    h, w = alpha.shape
    ia = np.pad(alpha.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    ib = np.pad(bad.astype(np.float64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))

    def box(i, x0, y0, s):
        return i[y0 + s, x0 + s] - i[y0, x0 + s] - i[y0 + s, x0] + i[y0, x0]

    # where the cloud is solid, which a hazy, distant cloud, or a thin bank of stratus, is nowhere
    solid = blur(alpha, 4.) > .85
    isolid = np.pad(solid.astype(np.float64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))

    found = []
    size = int(.12 * h)
    while size + 16 <= min(h, w):
        size = int(size * 1.2)
        if size + 16 > min(h, w):
            break
        step = max(8, size // 10)
        band = max(1, size // 10)
        for y0 in range(8, h - size - 8, step):
            for x0 in range(8, w - size - 8, step):
                whole = box(ia, x0, y0, size) / (size * size)
                inner = box(ia, x0 + size // 5, y0 + size // 5, size * 3 // 5) / (size * 3 // 5) ** 2
                if inner < .45 or box(ib, x0, y0, size) > .002 * size * size:
                    continue

                # its rim mostly sky on every side, so that no cloud runs through it, as a bank would
                sides = (box(ia, x0, y0, band) + box(ia, x0 + size - band, y0, band) +
                         box(ia, x0, y0 + size - band, band) + box(ia, x0 + size - band, y0 + size - band, band))
                rims = []
                for k in range(1, 9):
                    t = x0 + k * size // 10
                    rims.append(box(ia, t, y0, band) + box(ia, t, y0 + size - band, band))
                    t = y0 + k * size // 10
                    rims.append(box(ia, x0, t, band) + box(ia, x0 + size - band, t, band))
                rim = (sum(rims) + sides) / (36 * band * band)
                worst = max(rims) / (2 * band * band)
                if rim > .18 or worst > .6:
                    continue

                body = box(isolid, x0 + size // 5, y0 + size // 5, size * 3 // 5) / (size * 3 // 5) ** 2
                if body < .15:
                    continue

                score = inner - 2.5 * rim - .3 * abs(whole - .45) + .3 * body
                found.append((score, x0, y0, size))
    found.sort(reverse=True)

    # the best, each overlapping none better by more than a fifth of itself
    chosen = []
    for score, x0, y0, size in found:
        if all(min(x0 + size, cx + cs) - max(x0, cx) <= .2 * size or
               min(y0 + size, cy + cs) - max(y0, cy) <= .2 * size for _, cx, cy, cs in chosen):
            chosen.append((score, x0, y0, size))
    return chosen


def puff(alpha, gray, x0, y0, size, out):
    """Cuts the puff in the window: its shading flattened, its finest detail softened, scaled, and
    faded to clear at its rim."""
    a = alpha[y0:y0 + size, x0:x0 + size]
    g = gray[y0:y0 + size, x0:x0 + size]
    k = size / out  # the photograph's pixels to the sprite's

    # the large-scale shading, by a blur weighted by coverage, which the sky does not darken: mostly
    # flattened away, so that only a hint of the photograph's own light is left
    sigma = size / 7.
    low = blur(g * a, sigma) / np.maximum(blur(a, sigma), 1e-3)
    flat = np.clip(g / np.maximum(low, .2) ** .85, 0., 1.6)

    # its billows kept, its finest grain, a sprite's pixel or so, softened, and its contrast eased; the
    # grain of the coverage too, where the key is thin
    fine = blur(flat, 1.1 * k)
    detail = blur(fine, 6. * k)
    shade = np.clip(.86 + .7 * (fine - detail) + .25 * (detail - 1.), .55, 1.)
    a = blur(a, .6 * k)

    rgba = np.dstack([shade, shade, shade, a])
    im = Image.fromarray((np.clip(rgba, 0., 1.) * 255. + .5).astype(np.uint8), 'RGBA')
    im = im.resize((out, out), Image.Resampling.LANCZOS)

    rgba = np.asarray(im, dtype=np.float64) / 255.
    yy, xx = np.mgrid[0:out, 0:out]
    r = np.sqrt(((xx + .5) / out - .5) ** 2 + ((yy + .5) / out - .5) ** 2)
    t = np.clip((.49 - r) / .1, 0., 1.)
    rgba[..., 3] *= t * t * (3. - 2. * t)
    rgba[..., 0:3] = np.where(rgba[..., 3:4] > .004, rgba[..., 0:3], .9)
    return Image.fromarray((np.clip(rgba, 0., 1.) * 255. + .5).astype(np.uint8), 'RGBA')


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--cache', default=os.path.expanduser('~/.cache/aces/cumulus'))
    parser.add_argument('--count', type=int, default=24)
    parser.add_argument('--size', type=int, default=320)
    parser.add_argument('--sheet', help='also write a contact sheet of the puffs, to look them over')
    args = parser.parse_args()

    os.makedirs(args.cache, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)

    candidates = []
    for pid, url, sha in photos():
        path = download(args.cache, pid, url, sha)
        im = Image.open(path).convert('RGB')
        im = im.resize((WORK, round(im.height * WORK / im.width)), Image.Resampling.LANCZOS)
        rgb = np.asarray(im, dtype=np.float64) / 255.
        alpha, gray, bad = key(rgb)
        found = windows(alpha, bad)
        print(f'{pid}: {len(found)} puffs', flush=True)
        candidates.append([(pid, alpha, gray, w) for w in found])

    # each photograph's best in turn, until there are enough
    chosen = []
    for rank in range(max((len(c) for c in candidates), default=0)):
        for c in candidates:
            if rank < len(c) and len(chosen) < args.count:
                chosen.append(c[rank])

    for name in os.listdir(OUT):
        if re.match(r'cumulus_\d+\.png$', name):
            os.remove(os.path.join(OUT, name))

    sprites = []
    for i, (pid, alpha, gray, (score, x0, y0, size)) in enumerate(chosen):
        sprite = puff(alpha, gray, x0, y0, size, args.size)
        sprite.save(os.path.join(OUT, f'cumulus_{i + 1:02d}.png'), optimize=True)
        sprites.append(sprite)
        print(f'cumulus_{i + 1:02d}.png: {pid} at {x0},{y0}, {size} px, score {score:.2f}')

    if args.sheet and sprites:
        cols = 8
        rows = (len(sprites) + cols - 1) // cols
        sheet = Image.new('RGB', (cols * 192, rows * 192), (107, 146, 196))
        for i, s in enumerate(sprites):
            sheet.paste(s.resize((192, 192)), ((i % cols) * 192, (i // cols) * 192), s.resize((192, 192)))
        sheet.save(args.sheet)


if __name__ == '__main__':
    main()
