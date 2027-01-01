#!/usr/bin/env python3
"""
Relief for surfaces whose normal maps were left flat: plywood, painted sheet metal and painted tube. Heights are in
texels, as acmaps.write_material takes them, and each is made for a sheet's texels a metre, so that joints, pins and
grain are of their true size. A skin that is partly flat takes them only where it is: compose().

Used by the aircraft's own scripts (siemens-schuckert-d4/finishes.py, ansaldo-sva5/relief.py), and run for those in
TABLE, after their builds:

    acrelief.py AIRCRAFT

which gives the flat texels of each of its materials there the relief of what it is. Run again it changes nothing.
"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acmaps import noise

MODELS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces',
                                       'models', 'aircraft'))
# each material's relief: 'ply', joints and pins along the sheet's columns; 'skin', the same with no pins to be seen;
# 'sheet', sheet metal; 'paint'; 'iron', pitted
TABLE = {
    'fokker-d8': dict(tube='paint'),            # (its wing's joints are aircraft/fokker-d8/relief.py's)
    'pfalz-d3': dict(exhaust='iron'),
}


def ripple(shape, size, slope, seed):
    """Smooth unevenness: bumps `size` texels across (a pair gives rows, then columns), their slopes about `slope`."""
    across = np.min(size)
    return noise(shape, size, seed) * slope * across


def domes(height, places, radius, rise):
    """Adds round heads, of pins or rivets, at (row, column) places."""
    r = int(np.ceil(radius))
    y, x = np.mgrid[-r:r + 1, -r:r + 1]
    head = np.sqrt(np.clip(1 - (x * x + y * y) / radius ** 2, 0, 1)) * rise
    h, w = height.shape
    for row, col in places:
        rows, cols = (np.arange(-r, r + 1) + int(row)) % h, (np.arange(-r, r + 1) + int(col)) % w
        height[np.ix_(rows, cols)] += head


def joint(distance, width, depth):
    """A groove `width` texels across at each place's distance from a joint's middle."""
    return -depth * np.clip(1 - np.abs(distance) / width, 0, 1)


def plywood(shape, tpm, seed=1917, pitch=0.55, along=None, pins=None):
    """A plywood skin's relief: sheets `pitch` metres long along the columns (or meeting at the columns `along`), each
    bellying a little between its joints, a row of pins down either side of every joint (`pins`: their texels from
    the joint, and their rows), faint ripples and the grain along the rows."""
    h, w = shape
    columns = np.arange(w)
    joints = np.asarray(along if along is not None else np.arange(0, w + 1, pitch * tpm), float)
    edges = np.concatenate(([joints[0] - pitch * tpm], joints, [joints[-1] + pitch * tpm]))
    i = np.clip(np.searchsorted(edges, columns, side='right') - 1, 0, len(edges) - 2)
    span = edges[i + 1] - edges[i]
    belly = 0.05 * span / np.pi * np.sin(np.pi * (columns - edges[i]) / span)
    near = np.min(np.abs(columns[:, None] - joints[None, :]), axis=1)
    height = np.zeros(shape) + (belly + joint(near, max(0.006 * tpm, 1.5), max(0.003 * tpm, 0.8)))[None, :]
    height += ripple(shape, max(0.05 * tpm, 3), 0.03, seed)
    height += ripple(shape, (max(0.003 * tpm, 0.8), max(0.06 * tpm, 8)), 0.05, seed + 1)
    radius = max(0.006 * tpm, 1.6)
    off, rows = pins if pins else (0.018 * tpm, np.arange(0, h, max(int(0.04 * tpm), 6)))
    places = [] if pins is False else [(row, c) for col in joints for c in (col - off, col + off) for row in rows]
    domes(height, places, radius, radius * 0.6)
    return height


def sheet_metal(shape, tpm, seed=1918, seam=0.5, wave=0.05, rivets=0.035):
    """Hand-formed sheet metal under paint: broad dents and waves (`wave` their slope), lapped seams every `seam`
    metres each way with a row of rivets beside them, and the paint's faint grain."""
    h, w = shape
    height = ripple(shape, max(0.06 * tpm, 4), wave, seed) + ripple(shape, max(0.015 * tpm, 2), wave * 0.5, seed + 1)
    height += ripple(shape, max(0.003 * tpm, 0.7), 0.04, seed + 2)
    places = []
    for axis, n in ((1, w), (0, h)):
        step = n / max(1, round(n / (seam * tpm)))              # a whole number of seams, so that a tile repeats
        lines = np.arange(0, n, step) + step / 2
        near = np.min(np.abs(np.arange(n)[:, None] - lines[None, :]), axis=1)
        lap = joint(near, max(0.006 * tpm, 1.5), max(0.004 * tpm, 1.0))
        height += lap[None, :] if axis else lap[:, None]
        if rivets:
            other = h if axis else w
            for line in lines:
                for at in np.arange(0, other, rivets * tpm):
                    q = line + 0.016 * tpm
                    places.append((at, q) if axis else (q, at))
    radius = max(0.005 * tpm, 1.5)
    domes(height, places, radius, radius * 0.6)
    return height


def paint(shape, tpm, seed=1919):
    """Brushed paint on tube and plate: the brush's strokes along the rows, its stipple, and the slight unevenness
    beneath."""
    return (ripple(shape, max(0.04 * tpm, 3), 0.05, seed)
            + ripple(shape, (max(0.002 * tpm, 0.8), max(0.03 * tpm, 4)), 0.09, seed + 1)
            + ripple(shape, max(0.002 * tpm, 0.7), 0.05, seed + 2))


def figure(colour, depth=1.2, sigma=2.0):
    """The relief of what a picture already draws finer than a few texels, as grain, stitching and pitting: its light
    above and below its surroundings'."""
    light = colour.mean(-1) if colour.ndim == 3 else colour
    return np.clip((light - ndimage.gaussian_filter(light, sigma)) / 32.0, -1, 1) * depth


def normals(height):
    """A height's normal map, as acmaps.write_material makes it: unit vectors."""
    slope = lambda axis: (np.roll(height, -1, axis) - np.roll(height, 1, axis)) * 0.5
    n = np.dstack((-slope(1), slope(0), np.ones(height.shape)))
    return n / np.linalg.norm(n, axis=2)[..., None]


def worn(shape, tpm, seed):
    """Bare aluminium in service, as the Camel's and the Snipe's noses are weathered: small pits, short scratches, a few
    scuffed patches and the sheet's shallow unevenness. In the game's sun a scratch of any depth or brightness reads as
    a white fleck, so they are slight. Gives its relief in texels, and two maps of 0 to 1 to paint it
    by: the pits and scuffs, which darken and dull it, and the scratches, which brighten it. It tiles."""
    from acdetail import impulses, scratches
    area = shape[0] * shape[1] / tpm ** 2
    # the pits gather in places, as corrosion does
    gather = np.clip(0.6 + 0.6 * noise(shape, 0.05 * tpm, seed + 5), 0, 1.6)
    pits = -impulses(shape, 700 / tpm ** 2, seed, (max(0.001 * tpm, 0.6), max(0.0034 * tpm, 1.5))) * np.clip(gather, 0, 1)
    lines = scratches(shape, 140 * area, seed + 1, (0.006 * tpm, 0.03 * tpm))
    patches = np.clip((noise(shape, 0.035 * tpm, seed + 2) - 0.4) / 0.8, 0, 1)
    scuffs = patches * scratches(shape, 1500 * area, seed + 3, (0.004 * tpm, 0.018 * tpm), angle=0.5, spread=0.25)
    height = ripple(shape, 0.05 * tpm, 0.022, seed + 4) - 1.5 * pits - 0.15 * np.maximum(lines, scuffs)
    return height, np.clip(pits + 0.3 * patches, 0, 1), np.clip(lines + 0.8 * scuffs, 0, 1)


def compose(path, height, where):
    """Lays a height's relief into a normal map where `where` says and the map is flat; False where it has been."""
    n = np.asarray(Image.open(path).convert('RGB'), np.float64) / 127.5 - 1
    flat = np.hypot(n[..., 0], n[..., 1]) < 0.02
    if flat[where].mean() < 0.5:
        return False
    add = normals(height)
    take = where & flat
    n[take] = add[take]
    n /= np.maximum(np.linalg.norm(n, axis=2)[..., None], 1e-6)
    Image.fromarray(np.clip((n * 0.5 + 0.5) * 255, 0, 255).round().astype(np.uint8)).save(path, quality=92)
    return True


def laid(folder, aircraft, material, size):
    """The texels of a material's picture that the faces wear, and how many of them make a metre."""
    used = Image.new('L', size[::-1], 0)
    draw = ImageDraw.Draw(used)
    h, w = size
    scales = []
    for path in glob.glob(os.path.join(folder, '*.obj')):
        lines = open(path).read().split('\n')
        v = [[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')]
        vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
        name = None
        for line in lines:
            if line.startswith('usemtl '):
                name = line.split()[1]
            elif line.startswith('f ') and name == 'aircraft/%s/%s' % (aircraft, material):
                corners = [c.split('/') for c in line.split()[1:4]]
                p = np.array([v[int(c[0]) - 1] for c in corners])
                uv = np.array([vt[int(c[1]) - 1] for c in corners])
                uv = uv - np.floor(uv.min(0))
                at = [(a * w, (1 - b % 1 if b != 1 else 0) * h) for a, b in uv]
                if np.ptp(uv, axis=0).max() >= 1:
                    used.paste(255, (0, 0, w, h))           # it repeats: all of it is worn
                else:
                    draw.polygon(at, fill=255, outline=255)
                area = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0]))
                drawn = abs((uv[1] - uv[0])[0] * (uv[2] - uv[0])[1] - (uv[1] - uv[0])[1] * (uv[2] - uv[0])[0]) * w * h
                if area > 1e-5 and drawn > 1:
                    scales.append(np.sqrt(drawn / area))
    return ndimage.binary_dilation(np.asarray(used) > 0, iterations=4), float(np.median(scales))


def main(aircraft):
    folder = os.path.join(MODELS, aircraft)
    for material, kind in TABLE[aircraft].items():
        norm = os.path.join(folder, material + '_norm.jpg')
        colour = np.asarray(Image.open(os.path.join(folder, material + '.jpg')).convert('RGB'), float)
        if not os.path.exists(norm):
            Image.new('RGB', colour.shape[1::-1], (128, 128, 255)).save(norm, quality=92)
        shape = np.asarray(Image.open(norm)).shape[:2]
        if shape != colour.shape[:2]:
            colour = np.asarray(Image.fromarray(colour.astype(np.uint8)).resize(shape[::-1]), float)
        where, tpm = laid(folder, aircraft, material, shape)
        make = dict(ply=plywood, skin=lambda shape, tpm: plywood(shape, tpm, pins=False), sheet=sheet_metal,
                    paint=paint, iron=lambda shape, tpm: ripple(shape, max(0.012 * tpm, 4), 0.035, 7))[kind]
        done = compose(norm, make(shape, tpm), where)
        print('%s %s: %s, %d texels a metre' % (aircraft, material, kind if done else 'it has its relief', tpm))


if __name__ == '__main__':
    main(sys.argv[1])
