#!/usr/bin/env python3
"""Makes aces's skies, target/aces/sky/<family>_<time>.jpg, from photographs of the whole sky: the
high dynamic range panoramas, HDRIs, that target/aces/docs/sky-<family>.txt lists, by their Poly Haven
IDs, with the URL of each original and its SHA-256.

    skies.py [--cache DIR] [--family NAME] [--face PIXELS] [--sheet SHEET.png] [--check]

A family is a sky in three times of day, which the client game crossfades between by the sun's
elevation: its day, its golden hour, when the sun is low, which serves dawn and dusk alike, and its
night. Each original is downloaded once into the cache (~/.cache/aces/skies by default), politely, a
few seconds apart, and checked against its SHA-256; --check also fetches each photograph's page on
polyhaven.com and confirms that it states the CC0 licence that the docs quote. Then each, in the
photograph's own linear light:

- has its sun taken out, if it shows one, since the engine draws the sun itself, wherever the time of
  day puts it: the sky's light about the sun, by the angle from it, is held to its median at that
  angle, which clips the disc and the flare's spikes and rings, out to some 20 degrees; the glare that
  is left is divided out, wholly near the sun, where the engine draws a glow of its own, and in part
  beyond; and the place where it was is painted over with the sky about it, fitted smoothly across it,
  so that neither the disc's hue nor the flare's colors are left. A moon, in a night's photograph, is
  taken out alike;
- has what is bright on the horizon at one azimuth, as the glow of a town, which there was none of over
  the Western Front's blackout, evened out to the horizon's light all round;
- has its colour turned to the colour given, its hue, as a night photographed under a town's glow, which
  is bluer without it;
- has its horizon met to the world: below the horizon, where the land fades into the sky at a map's
  edges and toward its horizon, the photograph's own reflection of its sky is replaced by the colour of
  the horizon above it, darkening and evening out downward, as distant land seen through the haze;
- has its stars, at night, drawn sharp: the photograph's point sources are found, taken out of the
  sky's glow, and drawn back as points a texel across, as bright in sum and brighter, so that they are
  not smeared to nothing at the cubemap's size, and the eye finds them;
- is turned about the zenith so that the sun's side of the sky, where the sun was or the glow of one
  just set, is east, the world's +x, as the renderer expects: it turns a day or a golden-hour sky to the
  sun's bearing as the day passes. A night is turned as its family's table says;
- is projected into the engine's cubemap cross, 4 x 3 faces of FACE pixels (1024, as miramar's),
  supersampled, exposed for its time, its light compressed into what an 8-bit texture holds, keeping its
  hue, with the display's gamma, dithered as it is rounded to eight bits, so that a smooth gradient does not
  band, and written as a JPEG at full chroma and a quality that keeps the dither.

The same originals give the same skies.
"""
import argparse, hashlib, os, re, subprocess, sys, time, zlib
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, '..', '..', 'target', 'aces'))
DOCS = os.path.join(DATA, 'docs')
OUT = os.path.join(DATA, 'sky')

# each family's times of day: the photograph, by its Poly Haven ID, and how it is made a sky.
#
# exposure  the display value, from 0 to 1, that the median of the photograph's sky more than 5 degrees
#           above the horizon is brought to, before its highlights are compressed
# sun       take out the brightest blob, a sun or a moon, its disc held to the sky's light this many
#           degrees from its middle; 0, or none, leaves it as it is
# soften    how much of the glare left about it is divided out beyond a few degrees, from 0 to 1
# repaint   the radius, in degrees, within which the sky about it is painted over where it was, 14
#           unless it is given, and 0 for none, where the sun hid behind its clouds
# glow      even out what is bright on the horizon at one azimuth, up to this many degrees of elevation
# balance   the colour, as its hue, that the median of the sky more than 20 degrees up is turned to
# turn      turn the sky's sun side to the east (True), or by this many degrees (a number)
# stars     find and sharpen its stars, and draw them back this many times as bright
# tint      the colour the sky is multiplied by, as it is exposed
# saturation how far its colours stand from their gray, in its linear light, as it is exposed: more than 1
#           deepens a pale sky's blue, its brightness kept
FAMILIES = {
  'clear': {
    'day': dict(id='qwantani_puresky', exposure=.37, saturation=2.1, sun=3., repaint=25., turn=True, tint=(.92, .94, 1.)),
    'golden': dict(id='qwantani_dusk_2_puresky', exposure=.42, sun=0., turn=True, tint=(1., 1., 1.)),
    'night': dict(id='qwantani_night_puresky', exposure=.075, glow=30., balance=(.3, .45, 1.), turn=0., stars=3.),
  },
  'overcast': {
    'day': dict(id='mud_road_puresky', exposure=.55, sun=0., turn=True, tint=(1., 1., 1.)),
    'golden': dict(id='kloppenheim_01_puresky', exposure=.40, sun=3., soften=.3, repaint=0., turn=True, tint=(1., 1., 1.)),
    'night': dict(id='kloppenheim_07_puresky', exposure=.075, sun=3., repaint=6., glow=12., balance=(.5, .6, 1.), turn=0.),
  },
}



def entries(family):
    """The photographs that a family's docs list: each its ID, its original's URL and its SHA-256."""
    text = open(os.path.join(DOCS, f'sky-{family}.txt')).read()
    found = {}
    for m in re.finditer(r'^(\w+)\n((?:  .*\n?)+)', text, re.M):
        body = m.group(2)
        url = re.search(r'original (https://\S+\.hdr)', body)
        sha = re.search(r'sha256 ([0-9a-f]{64})', body)
        page = re.search(r'page (https://\S+)', body)
        if url and sha and page:
            found[m.group(1)] = (page.group(1), url.group(1), sha.group(1))
    return found


def polite(last=[0.]):
    wait = 3. - (time.time() - last[0])
    if wait > 0:
        time.sleep(wait)
    last[0] = time.time()


def download(cache, pid, url, sha):
    path = os.path.join(cache, os.path.basename(url))
    if not os.path.exists(path):
        polite()
        print(f'Downloading {pid}', flush=True)
        subprocess.run(['curl', '-s', '-f', '-A', 'Mozilla/5.0 (compatible; aces-data)', '-o', path + '.part', url],
                       check=True)
        os.rename(path + '.part', path)
    digest = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    if digest != sha:
        sys.exit(f'{pid}: SHA-256 {digest} is not the {sha} that the docs record')
    return path


def check_licence(pid, page):
    """Fetches the photograph's page, and confirms that it states the CC0 licence."""
    polite()
    html = subprocess.run(['curl', '-s', '-f', '-L', '-A', 'Mozilla/5.0 (compatible; aces-data)', page],
                          check=True, capture_output=True).stdout.decode('utf-8', 'replace')
    ok = ('"license":"https://creativecommons.org/publicdomain/zero/1.0/"' in html and
          'CC0 1.0 Universal - public domain dedication, no attribution required' in html)
    print(f'{pid}: {"CC0, as its page states" if ok else "its page does not state CC0"}')
    return ok


def read_hdr(path):
    """Reads a Radiance RGBE image, run-length encoded or flat, into linear RGB."""
    data = open(path, 'rb').read()
    pos = 0
    while True:
        end = data.index(b'\n', pos)
        line, pos = data[pos:end], end + 1
        if not line:
            break
    end = data.index(b'\n', pos)
    m = re.match(r'-Y (\d+) \+X (\d+)', data[pos:end].decode())
    if not m:
        sys.exit(f'{path}: unsupported orientation')
    h, w = int(m.group(1)), int(m.group(2))
    buf = np.frombuffer(data, dtype=np.uint8, offset=end + 1)
    rgbe = np.empty((h, w, 4), dtype=np.uint8)
    i = 0
    for y in range(h):
        if buf[i] == 2 and buf[i + 1] == 2 and not buf[i + 2] & 0x80:
            i += 4
            for c in range(4):
                row, x = rgbe[y, :, c], 0
                while x < w:
                    n = int(buf[i])
                    if n > 128:
                        n -= 128
                        row[x:x + n] = buf[i + 1]
                        i += 2
                    else:
                        row[x:x + n] = buf[i + 1:i + 1 + n]
                        i += n + 1
                    x += n
        else:
            rgbe[y] = buf[i:i + 4 * w].reshape(w, 4)
            i += 4 * w
    e = rgbe[..., 3].astype(np.int32)
    scale = np.where(e > 0, np.ldexp(1., e - 136), 0.).astype(np.float32)
    return rgbe[..., :3].astype(np.float32) * scale[..., None]


def luminance(rgb):
    return rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)


def blur(a, sigma, wrap=True):
    """A Gaussian blur, near enough, of an equirectangular image: three box blurs along each axis, the
    rows wrapping about the azimuth."""
    r = max(1, int(round(sigma * 1.73 / 2)))
    out = a.astype(np.float64)
    for axis in (0, 1):
        for _ in range(3):
            pad = [(0, 0)] * out.ndim
            pad[axis] = (r + 1, r)
            mode = 'wrap' if axis == 1 and wrap else 'edge'
            c = np.cumsum(np.pad(out, pad, mode=mode), axis=axis)
            sl1 = [slice(None)] * out.ndim
            sl2 = [slice(None)] * out.ndim
            sl1[axis] = slice(2 * r + 1, None)
            sl2[axis] = slice(None, -2 * r - 1)
            out = (c[tuple(sl1)] - c[tuple(sl2)]) / (2 * r + 1)
    return out.astype(np.float32)


def grid(h, w):
    """The elevation and the azimuth, in degrees, of each pixel of an equirectangular image: the
    azimuth increasing to the left, as the yaw does, from the image's left edge."""
    elevation = 90. - (np.arange(h, dtype=np.float32) + .5) / h * 180.
    azimuth = -(np.arange(w, dtype=np.float32) + .5) / w * 360.
    return elevation, azimuth


def angle_between(el, az, el0, az0):
    """The angle, in degrees, between each direction and the one given."""
    a, b = np.radians(el), np.radians(el0)
    c = np.sin(a)[:, None] * np.sin(b) + np.cos(a)[:, None] * np.cos(b) * np.cos(np.radians(az[None, :] - az0))
    return np.degrees(np.arccos(np.clip(c, -1., 1.)))


def brightest(rgb, el, below=90., above=-90.):
    """The elevation and the azimuth of the brightest blob between the elevations."""
    lum = blur(luminance(rgb), max(1., rgb.shape[1] / 2048.))
    rows = (el <= below) & (el >= above)
    sub = np.where(rows[:, None], lum, -1.)
    y, x = np.unravel_index(np.argmax(sub), sub.shape)
    return y, x


def find_stars(rgb, el):
    """Finds the point sources that stand above the sky's glow about them, and takes them out of it.
    Returns the sky without them, and each one's pixel and its light, in sum."""
    lum = luminance(rgb)
    h, w = lum.shape
    background = blur(lum, 4.)
    pad = np.pad(lum, 1, mode='edge')
    local = sum(pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9.
    # the sky's grain, by the median of its deviation in bands of rows, which the few stars do not move
    deviation = np.abs(lum - background)
    noise = np.empty_like(lum)
    for y in range(0, h, 32):
        noise[y:y + 32] = 1.4826 * np.median(deviation[y:y + 32])
    peak = (local > background + 3. * noise) & (el[:, None] > 2.)
    # a peak is a local maximum of its 3 x 3 neighborhood
    pad = np.pad(local, 1, mode='edge')
    neighbors = np.stack([pad[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]
                          for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx])
    peak &= local >= neighbors.max(axis=0)
    ys, xs = np.nonzero(peak)

    # each one's light, in sum over the pixels it spreads across, less the glow beneath it, which is
    # what is left in its place
    flux = np.zeros((len(ys), 3), dtype=np.float32)
    clean = rgb.copy()
    glow = blur(rgb, 6.)
    for dy in range(-3, 4):
        for dx in range(-3, 4):
            yy, xx = np.clip(ys + dy, 0, h - 1), (xs + dx) % w
            excess = np.maximum(rgb[yy, xx] - glow[yy, xx], 0.)
            flux += excess
            clean[yy, xx] = np.minimum(rgb[yy, xx], glow[yy, xx])
    return clean, ys, xs, flux


def stars(rgb, el):
    """Finds the stars, twice over, so that the halo a bright one leaves is found too, and gathered
    into it: the sky without them, and each star's pixel and its light, in sum."""
    clean, ys, xs, flux = find_stars(rgb, el)
    clean, ys2, xs2, flux2 = find_stars(clean, el)
    return clean, np.concatenate([ys, ys2]), np.concatenate([xs, xs2]), np.concatenate([flux, flux2])


def meet_horizon(rgb, el, darken=.6, fall=12.):
    """Replaces the sky below the horizon with the horizon's color above it, at each azimuth,
    darkening downward, and evening out, as distant land does through the haze."""
    h, w, _ = rgb.shape
    band = (el > .5) & (el < 3.)
    horizon = np.median(rgb[band], axis=0)  # (w, 3)
    horizon = blur(np.tile(horizon[None], (3, 1, 1)), w / 90.)[1]
    mean = horizon.mean(axis=0)
    below = el < 0.
    t = np.clip(-el[below] / fall, 0., 1.)
    t = (t * t * (3. - 2. * t))[:, None, None]
    out = rgb.copy()
    out[below] = (horizon[None] * (1. - t) + mean[None, None] * t) * (1. - t * (1. - darken))
    # and the last degrees above it, blended, so that the seam does not show
    near = (el >= 0.) & (el < 2.)
    s = (el[near] / 2.)[:, None, None]
    s = s * s * (3. - 2. * s)
    out[near] = rgb[near] * s + horizon[None] * (1. - s)
    return out


def flatten_horizon(rgb, el, top, ratio=1.1):
    """Evens out what is bright on the horizon at one azimuth, as the glow of a town, which there was
    none of over the Western Front's blackout: each pixel up to the elevation given, in degrees, is
    held to a little above the median of its elevation all round, less so the higher it is."""
    out = rgb.copy()
    lum = luminance(rgb)
    rows = np.where((el > -2.) & (el < top))[0]
    for y in rows:
        ceiling = ratio * float(np.median(lum[y]))
        t = np.clip((top - el[y]) / (.5 * top), 0., 1.)
        t = t * t * (3. - 2. * t)
        over = lum[y] > ceiling
        scale = np.where(over, ceiling / np.maximum(lum[y], 1e-9), 1.)
        out[y] = rgb[y] * (1. - t + t * scale)[:, None]
    return out


def balance(rgb, el, color):
    """Turns the sky's own color, the median of it more than 20 degrees up, to the color given, as its
    hue, keeping its luminance: a night photographed under a town's glow is bluer without it."""
    median = np.median(rgb[el > 20.].reshape(-1, 3), axis=0)
    target = np.asarray(color, dtype=np.float32)
    gain = target / np.maximum(median, 1e-9)
    gain *= luminance(median[None])[0] / max(luminance((median * gain)[None])[0], 1e-9)
    return rgb * gain.astype(np.float32)


def remove_sun(rgb, el, az, el0, az0, core, strength, reach=60.):
    """Takes a sun, and its glare, out of the sky: the sky's light about the sun, by the angle from it,
    is its median at that angle, so that the disc, held to the light at the core's radius, in degrees,
    and the flare's spikes and rings, above the median, are clipped to it; and then the glare that is
    left, the light's excess over the sky's far from the sun, is divided out as much as the strength,
    from 0, none, to 1, all of it, which the engine draws about its own sun."""
    angle = angle_between(el, az, el0, az0)
    lum = luminance(rgb)
    sky = np.broadcast_to(el[:, None] > 1., lum.shape)
    step = .5
    bins = np.arange(0., 180. + step, step)
    index = np.clip((angle / step).astype(np.int64), 0, len(bins) - 2)
    counts = np.bincount(index[sky], minlength=len(bins) - 1)
    profile = np.zeros(len(bins) - 1, dtype=np.float64)
    order = np.argsort(index[sky], kind='stable')
    values = lum[sky][order]
    starts = np.concatenate([[0], np.cumsum(counts)])
    for i in range(len(bins) - 1):
        if counts[i] > 8:
            profile[i] = np.median(values[starts[i]:starts[i + 1]])
    # bins with too few pixels take their neighbor's, and the core is held to the light at its edge
    for i in range(len(profile) - 2, -1, -1):
        if profile[i] <= 0.:
            profile[i] = profile[i + 1]
    r = int(reach / step)
    base = np.median(profile[r:r + int(30 / step)])
    c = int(core / step)
    profile[:c] = profile[c]
    # smoothed, so that no ring shows, and never brighter outward
    profile = np.convolve(np.pad(profile, 3, mode='edge'), np.ones(7) / 7., mode='valid')
    profile = np.maximum.accumulate(profile[::-1])[::-1]

    # the flare's spikes and rings reach some 20 degrees: within them, nothing is brighter than the
    # sky's median at its angle, and beyond, the sky is as it was, its horizon and its clouds
    ceiling = profile[index] * 1.08
    clipped = np.where(lum > ceiling, ceiling / np.maximum(lum, 1e-9), 1.)
    near = np.clip((24. - angle) / 10., 0., 1.)
    near = near * near * (3. - 2. * near)
    out = rgb * (1. - near + near * clipped)[..., None]

    # the glare's excess, tapering to nothing at the reach, divided out wholly near the sun, where the
    # engine draws its own, and as much as the strength beyond
    theta = (np.arange(len(profile)) + .5) * step
    excess = np.maximum(profile / max(base, 1e-9), 1.)
    taper = np.clip((reach - theta) / (.4 * reach), 0., 1.)
    excess = 1. + (excess - 1.) * taper * taper * (3. - 2. * taper)
    s = np.clip((theta - 6.) / 14., 0., 1.)
    power = 1. + (strength - 1.) * s * s * (3. - 2. * s)
    factor = excess ** power
    return out / factor[index][..., None]


def repaint(rgb, el, az, el0, az0, radius):
    """Paints over the place where a sun was, within the radius, in degrees, with the sky about it: a
    smooth surface of each channel's logarithm is fitted, robustly, through the ring from the radius to
    twice it, and blended in over the place, so that neither the hue of the sun's disc nor the colors
    of its flare's rings are left there, as clipping its light leaves them."""
    angle = angle_between(el, az, el0, az0)
    rows = np.where(angle.min(axis=1) < 2.2 * radius)[0]
    sub = angle[rows]
    cols = np.where(sub.min(axis=0) < 2.2 * radius)[0]
    sub = sub[:, cols]
    patch = rgb[np.ix_(rows, cols)]

    E, A = np.meshgrid(el[rows], az[cols], indexing='ij')
    dA = (A - az0 + 540.) % 360. - 180.
    u, v = dA * np.cos(np.radians(el0)) / radius, (E - el0) / radius
    basis = np.stack([np.ones_like(u), u, v, u * u, u * v, v * v], axis=-1)
    ring = (sub >= radius) & (sub <= 2. * radius) & (E > .3)
    logp = np.log(np.maximum(patch, 1e-6))
    fitted = np.empty_like(patch)
    for c in range(3):
        keep = ring.copy()
        for _ in range(5):
            coef, *_ = np.linalg.lstsq(basis[keep], logp[..., c][keep], rcond=None)
            residual = basis @ coef - logp[..., c]
            keep = ring & (np.abs(residual) < 2. * max(residual[keep].std(), .01))
        fitted[..., c] = np.exp(basis @ coef)

    t = np.clip((radius - sub) / (.35 * radius), 0., 1.)
    weight = (t * t * (3. - 2. * t))[..., None]
    out = rgb.copy()
    out[np.ix_(rows, cols)] = patch * (1. - weight) + fitted * weight
    return out


# the engine's cubemap cross: each cube face, +x -x +y -y +z -z as the GPU addresses it, is the cell of
# the 4 x 3 grid, turned counter-clockwise this many quarters, as R_LoadImage reads it
CELLS = [((2, 1), 1), ((0, 1), 3), ((3, 1), 2), ((1, 1), 0), ((1, 0), 0), ((1, 2), 2)]


def face_coords(px, py, n, rotation):
    """The cube face's texel that the cell's pixel is turned to."""
    if rotation == 0:
        return px, py
    if rotation == 1:
        return py, n - 1 - px
    if rotation == 2:
        return n - 1 - px, n - 1 - py
    return n - 1 - py, px


def cell_directions(face, n, rotation, supersample):
    """The world direction of each pixel of the cell, supersampled, as the sky shader looks it up: the
    cubemap is addressed with x mirrored."""
    s = supersample
    p = (np.arange(n * s, dtype=np.float64) + .5) / s - .5
    py, px = np.meshgrid(p, p, indexing='ij')
    x, y = face_coords(px, py, n, rotation)
    sc, tc = 2. * (x + .5) / n - 1., 2. * (y + .5) / n - 1.
    one = np.ones_like(sc)
    c = [(one, -tc, -sc), (-one, -tc, sc), (sc, one, tc), (sc, -one, -tc), (sc, -tc, one), (-sc, -tc, -one)][face]
    d = np.stack([-c[0], c[1], c[2]], axis=-1)
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def sample(img, d, turn):
    """Samples the equirectangular image bilinearly in the directions, the sky turned by the yaw."""
    h, w, _ = img.shape
    el = np.degrees(np.arcsin(np.clip(d[..., 2], -1., 1.)))
    yaw = np.degrees(np.arctan2(d[..., 1], d[..., 0])) - turn
    fx = ((-yaw / 360.) % 1.) * w - .5
    fy = (90. - el) / 180. * h - .5
    x0 = np.floor(fx).astype(np.int64)
    y0 = np.clip(np.floor(fy).astype(np.int64), 0, h - 2)
    ax = (fx - x0)[..., None]
    ay = np.clip(fy - y0, 0., 1.)[..., None]
    x0 %= w
    x1 = (x0 + 1) % w
    top = img[y0, x0] * (1. - ax) + img[y0, x1] * ax
    bottom = img[y0 + 1, x0] * (1. - ax) + img[y0 + 1, x1] * ax
    return top * (1. - ay) + bottom * ay


def to_cross(img, n, turn, supersample=2):
    cross = np.zeros((3 * n, 4 * n, 3), dtype=np.float32)
    for face, ((cx, cy), rotation) in enumerate(CELLS):
        d = cell_directions(face, n, rotation, supersample)
        c = sample(img, d, turn)
        c = c.reshape(n, supersample, n, supersample, 3).mean(axis=(1, 3))
        cross[cy * n:(cy + 1) * n, cx * n:(cx + 1) * n] = c
    return cross


def cross_texel(d, n):
    """The pixel of the cross that the world direction is drawn at, for each direction."""
    c = np.stack([-d[:, 0], d[:, 1], d[:, 2]], axis=-1)
    a = np.abs(c)
    major = np.argmax(a, axis=-1)
    face = np.where(major == 0, np.where(c[:, 0] > 0, 0, 1),
                    np.where(major == 1, np.where(c[:, 1] > 0, 2, 3), np.where(c[:, 2] > 0, 4, 5)))
    ma = a[np.arange(len(c)), major]
    sc = np.select([face == 0, face == 1, face == 2, face == 3, face == 4, face == 5],
                   [-c[:, 2], c[:, 2], c[:, 0], c[:, 0], c[:, 0], -c[:, 0]]) / ma
    tc = np.select([face == 0, face == 1, face == 2, face == 3, face == 4, face == 5],
                   [-c[:, 1], -c[:, 1], c[:, 2], -c[:, 2], -c[:, 1], -c[:, 1]]) / ma
    x = (sc + 1.) / 2. * n - .5
    y = (tc + 1.) / 2. * n - .5
    px = np.empty_like(x)
    py = np.empty_like(y)
    for f, ((cx, cy), rotation) in enumerate(CELLS):
        m = face == f
        # the inverse of face_coords
        if rotation == 0:
            u, v = x[m], y[m]
        elif rotation == 1:
            u, v = n - 1 - y[m], x[m]
        elif rotation == 2:
            u, v = n - 1 - x[m], n - 1 - y[m]
        else:
            u, v = y[m], n - 1 - x[m]
        px[m] = u + cx * n
        py[m] = v + cy * n
    return px, py


def make(spec, path, n):
    print(f'{spec["id"]}: reading', flush=True)
    rgb = read_hdr(path)
    h, w, _ = rgb.shape
    el, az = grid(h, w)

    # the sun, or the brightest of the sky, whose side is turned east
    y, x = brightest(rgb, el, above=-1.)
    sun_el, sun_az = float(el[y]), float(az[x])
    print(f'  brightest at {sun_el:.1f} degrees, azimuth {sun_az:.1f}')

    if spec.get('sun'):
        rgb = remove_sun(rgb, el, az, sun_el, sun_az, spec['sun'], spec.get('soften', 0.))
        if spec.get('repaint', 14.):
            rgb = repaint(rgb, el, az, sun_el, sun_az, spec.get('repaint', 14.))

    if spec.get('glow'):
        rgb = flatten_horizon(rgb, el, spec['glow'])

    if spec.get('balance'):
        rgb = balance(rgb, el, spec['balance'])

    rgb = meet_horizon(rgb, el)

    found = None
    if spec.get('stars'):
        rgb, ys, xs, flux = stars(rgb, el)
        found = (ys, xs, flux)
        print(f'  {len(ys)} stars')

    turn = -sun_az if spec.get('turn') is True else float(spec.get('turn') or 0.)

    # exposed from the median of the sky, which the stars are taken out of, and the same factor for
    # the stars, which are drawn back sharp
    lum = luminance(rgb)
    median = float(np.median(lum[el > 5.]))
    k = (spec['exposure'] ** 2.2) / max(median, 1e-9)

    lin = to_cross(rgb, n, turn) * k * np.asarray(spec.get('tint', (1., 1., 1.)), dtype=np.float32)

    if spec.get('saturation', 1.) != 1.:
        gray = luminance(lin)[..., None]
        lin = np.maximum(gray + np.float32(spec['saturation']) * (lin - gray), 0.)

    if found:
        ys, xs, flux = found
        d = np.stack([np.cos(np.radians(el[ys])) * np.cos(np.radians(az[xs] + turn)),
                      np.cos(np.radians(el[ys])) * np.sin(np.radians(az[xs] + turn)),
                      np.sin(np.radians(el[ys]))], axis=-1)
        px, py = cross_texel(d, n)
        # a star's light, in sum, is the photograph's pixels' and so spread over as many of the
        # cross's texels as they make, which it is gathered into
        area = (360. / w) * (180. / h) / ((90. / n) ** 2)
        light = flux * k * area * spec['stars'] * np.asarray(spec.get('tint', (1., 1., 1.)), dtype=np.float32)
        ix, iy = np.round(px).astype(np.int64), np.round(py).astype(np.int64)
        np.add.at(lin, (iy, ix), light)

    # compressed, keeping hue, into what the texture holds, with the display's gamma
    L = luminance(lin)
    white = 4.
    Lm = L * (1. + L / (white * white)) / (1. + L)
    scale = np.where(L > .05, Lm / np.maximum(L, 1e-9), 1.)
    out = lin * scale[..., None]
    peak = out.max(axis=-1, keepdims=True)
    out = np.where(peak > 1., out / np.maximum(peak, 1e-9), out)
    out = np.clip(out, 0., 1.) ** (1. / 2.2)

    # the corners of the cross, which no face is, are black, as miramar's
    mask = np.zeros((3, 4), dtype=bool)
    for (cx, cy), _ in CELLS:
        mask[cy, cx] = True
    out *= np.repeat(np.repeat(mask, n, axis=0), n, axis=1)[..., None]

    # dithered as it is rounded to the texture's eight bits, a texel's worth of noise either way, the same
    # for the same photograph, so that a smooth gradient, as a deep blue sky's, rounds to its steps in
    # noise too fine to see rather than in bands
    rng = np.random.default_rng(zlib.crc32(spec['id'].encode()))
    noise = rng.triangular(-1., 0., 1., out.shape).astype(np.float32)
    texels = np.clip(out * 255. + noise + .5, 0., 255.) * (out > 0.)
    return Image.fromarray(texels.astype(np.uint8), 'RGB')


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--cache', default=os.path.expanduser('~/.cache/aces/skies'))
    parser.add_argument('--family', action='append', help='make only these families')
    parser.add_argument('--time', action='append', help='make only these times of day')
    parser.add_argument('--face', type=int, default=1024)
    parser.add_argument('--quality', type=int, default=97)
    parser.add_argument('--check', action='store_true', help='confirm each licence on its page')
    parser.add_argument('--sheet', help='also write a contact sheet of the skies, to look them over')
    args = parser.parse_args()

    os.makedirs(args.cache, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)

    sheet = []
    for family, times in FAMILIES.items():
        if args.family and family not in args.family:
            continue
        listed = entries(family)
        for t, spec in times.items():
            if args.time and t not in args.time:
                continue
            if spec['id'] not in listed:
                sys.exit(f'{spec["id"]} is not listed in docs/sky-{family}.txt')
            page, url, sha = listed[spec['id']]
            if args.check and not check_licence(spec['id'], page):
                sys.exit(f'{spec["id"]}: its page does not state CC0, and it is not taken')
            path = download(args.cache, spec['id'], url, sha)
            im = make(spec, path, args.face)
            out = os.path.join(OUT, f'{family}_{t}.jpg')
            # at full chroma, and a quality that keeps the dither, which a lower one smooths into its blocks' steps
            im.save(out, quality=args.quality, subsampling=0, optimize=True)
            print(f'{out}: {os.path.getsize(out)} bytes')
            sheet.append((f'{family}_{t}', im))

    if args.sheet and sheet:
        tw, th = 1024, 768
        s = Image.new('RGB', (2 * tw, ((len(sheet) + 1) // 2) * th))
        for i, (name, im) in enumerate(sheet):
            s.paste(im.resize((tw, th)), ((i % 2) * tw, (i // 2) * th))
        s.save(args.sheet)


if __name__ == '__main__':
    main()
