#!/usr/bin/env python3
"""The Albatros D.III's skins, painted again over FlightGear's upscales: paint.py [ACES_SOURCES]

Reads albatros-d3/up/ (upscale.sh's) and writes albatros-d3/clean/, which the surfaces and liveries recipes take:

- every fuselage sheet: the plywood warmed to the amber of the Albatros D.Va's (the two aircraft match), the nose's
  panels, fairings, hatches and the spinner in one even grey-green paint where the author left them a blotched near
  white, the tailplane, elevator and rudder as flat doped fields with soft edges where the author shaded every bay,
  and the crosses drawn again with clean edges;
- bare.png: the factory sheet with no cross, serial or emblem, the clean skin that the relief and the wear are made
  from, so that no livery shows another's markings through its paint;
- plain.png: the default, a plain machine: the factory's green and brown, no serial (D.2958 is one machine's), no
  emblem, and the tail's cross whole on the rudder, as the factory photograph of a new D.III has it
  (photos/albatros-d3: "Albatros D.III German fighter c1917.jpg");
- every wing sheet, and barewings.png, the clean skin with no cross: each camouflage field one flat colour with a soft edge, the undersides one pale blue, the
  radiator kept, and the crosses drawn again;
- int-wood.png: the wheel cover in the metal's grey-green.

Nothing is taken from a photograph but what to aim at. Run with Python's -I; needs numpy, scipy, Pillow and OpenCV.
Every step is a function of the upscales alone: a rerun writes the same bytes.
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.cluster.vq import kmeans2

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces

_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(_ROOT, 'tools', 'aircraftfu'))
from original import original   # the originals: the public folder, then aces-data-private
UP = original('albatros-d3', 'prepared/albatros-d3/up')
OUT = os.environ.get('ACES_CLEAN', os.path.join(os.environ.get('ACES_OUT', os.path.join(_ROOT, 'build', 'aircraft')), 'albatros-d3.clean'))   # a build product: surfaces and liveries read it
N = 2048

# The colours aimed at. The plywood's and the grey-green's are the D.Va's (aircraft/albatros-d5/plywood.py and
# finishes.py), which its session matched to the Smithsonian's and the Vintage Aviator's machines.
PLYWOOD = (142, 93, 43)         # the median of the varnished plywood
GREYGREEN = (78, 88, 74)        # the paint of the nose's metal, the spinner and the fairings
LINEN = (226, 217, 194)         # clear-doped linen, the plain machine's rudder: a warm white, as the replica's
BLUE = (150, 186, 200)          # the undersides' pale blue, a little deeper than the author's, which glares
BLACK, WHITE = (30, 29, 28), (232, 230, 222)
# The factory's upper colours of 1917, which the author painted an orange brown on the wings and a darker one on the
# tail: one red-brown (Venetian red, as the type's colour photographs and the D.Va's lozenge browns have it, not
# orange) and one olive green for both. His pale green and his mauve stay as he mixed them.
BROWN, OLIVE = (112, 60, 40), (84, 88, 52)
PANEL = (890, 372)               # a clean panel of the fuselage's side, its upper left texel, as large as the fin

# sheet: (what the liveries recipe calls it, its camouflage fields above, its tail's fields, its rudder's treatment)
# tail: the fields of its tailplane above; rudder: 'linen', 'flat' (its own colour, evened) or as it is; border: the white
# about its author's crosses, of an arm's length
FUSES = {

    'basefuses': dict(tail=2, rudder='linen'),
    'basefuses2': dict(tail=2, rudder='linen'),
    'fuse': dict(tail=2, rudder='flat', border=0.13),           # Krefft's: a yellow rudder
    'vossfuses': dict(tail=None, rudder='flat', fin='flat', border=0.13,  # Voss's: the tail whitewashed, D.2958 under it
                      wreaths=((1217, 445), (1213, 835))),      # and the middle of the wreath on either side
    'Jasta5F': dict(tail=None, rudder=None, border=0.2),     # its tail is its own: green edged in red, Bavarian lozenges
    'mvrfuses': dict(tail=1, rudder=None, serial=False),          # red all over, the crosses dark in the red
}
# sheet: its camouflage fields above, and the sheet that its stripes were painted over, if it has any
WINGS = {'basewings': (2, None), 'basewings2': (3, None), 'wings1': (2, None), 'Jasta5W': (2, 'basewings'),
         'vosswings': (3, 'basewings2'), 'mvrwings': (1, None)}


def load(name):
    return np.asarray(Image.open(os.path.join(UP, name + '.png')).convert('RGB').resize((N, N), Image.LANCZOS),
                      np.float32)


def save(rgb, name):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(np.round(rgb), 0, 255).astype(np.uint8), 'RGB').save(os.path.join(OUT, name + '.png'))


def lum(rgb):
    return rgb @ np.array([0.299, 0.587, 0.114], np.float32)


def sat(rgb):
    return rgb.max(-1) - rgb.min(-1)


def masks(texture):
    """{object: the texels its faces cover} of the source's objects that wear `texture`."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'albatros-d3.py'))
    return {path.split('/')[-1]: np.asarray(acsurfaces.draw_mask(tris, N, N)) > 0
            for path, tris in acsurfaces.source_objects(recipe, texture).items()}


def grow(mask, by):
    return ndimage.binary_dilation(mask, iterations=by)


def soft(mask, sigma):
    return ndimage.gaussian_filter(mask.astype(np.float32), sigma)


# ---- crosses

def cross(shape, cx, cy, R, border=0.0):
    """An Eisernes Kreuz's coverage, and its white border's, about (cx, cy), R texels to an arm's end: the D.Va's
    shape (liveries/albatros-d5.py), arms flared."""
    Y, X = np.mgrid[0:shape[0], 0:shape[1]].astype(np.float32)
    u, v = np.abs(X - cx), np.abs(Y - cy)

    def arm(a, b):
        return np.minimum(R - a, R * (0.15 + 0.33 * np.clip(a / R, 0, 1) ** 1.7) - b)
    d = np.maximum(arm(u, v), arm(v, u))
    return np.clip(0.5 + d, 0, 1), np.clip(0.5 + d + border, 0, 1)


def stamp(rgb, cx, cy, R, border=0.0, ink=BLACK, within=None):
    inner, outer = cross(rgb.shape[:2], cx, cy, R, border)
    if within is not None:
        inner, outer = inner * within, outer * within
    rgb = rgb * (1 - outer[..., None]) + np.array(WHITE, np.float32) * outer[..., None]
    return rgb * (1 - inner[..., None]) + np.array(ink, np.float32) * inner[..., None]


def find_crosses(rgb, where, least=44, dark_below=62):
    """The black crosses within `where`: (cx, cy, R, whether a white border stands about it), by their bounds."""
    dark = (lum(rgb) < dark_below) & (sat(rgb) < 40) & where
    labels, n = ndimage.label(ndimage.binary_opening(ndimage.binary_closing(dark, iterations=3), iterations=2))
    found = []
    for k, sl in enumerate(ndimage.find_objects(labels)):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if min(h, w) < least or not 0.72 < w / h < 1.39:
            continue
        fill = (labels[sl] == k + 1).mean()
        if not 0.3 < fill < 0.72:
            continue
        cy, cx, R = (sl[0].start + sl[0].stop) / 2, (sl[1].start + sl[1].stop) / 2, (h + w) / 4
        ring = grow(labels == k + 1, int(R * 0.12) + 2) & ~grow(labels == k + 1, 2)
        bright = lum(rgb)[ring]
        found.append((cx, cy, R, bool((bright > 195).mean() > 0.45)))
    return found


# ---- flat fields

def fields(rgb, region, valid, k, seed=3, lightness=0.6):
    """The camouflage fields of `region`: each texel's field, 0 to k - 1, and the fields' colours. The author shaded
    every rib bay light and dark, so the fields are told apart in a picture with the bays taken out: the valid
    texels' colours spread over the rest, reduced to a quarter, and a broad median taken."""
    ok = valid & region
    _, (iy, ix) = ndimage.distance_transform_edt(~ok, return_indices=True)
    spread = np.clip(rgb[iy, ix], 0, 255).astype(np.uint8)
    small = cv2.medianBlur(cv2.resize(spread, (N // 4, N // 4), interpolation=cv2.INTER_AREA), 31)
    calm = cv2.resize(small, (N, N), interpolation=cv2.INTER_LINEAR)
    feat = cv2.cvtColor(calm.astype(np.float32) / 255, cv2.COLOR_RGB2LAB) * np.array([lightness, 1, 1], np.float32)
    ys, xs = np.nonzero(ok)
    if k == 1:
        return np.zeros((N, N), int), np.median(rgb[ys, xs], axis=0)[None]
    pick = np.random.default_rng(seed).choice(len(ys), min(len(ys), 60000), replace=False)
    centres, _ = kmeans2(feat[ys[pick], xs[pick]].astype(np.float64), k, minit='++', seed=seed, iter=40)
    centres = centres[np.argsort(centres[:, 0] + 0.01 * centres[:, 1])]         # a stable order, whatever the start
    label = np.zeros((N, N), int)
    best = np.full((N, N), np.inf, np.float32)
    for c in range(k):
        d = ((feat - centres[c].astype(np.float32)) ** 2).sum(-1)
        label[d < best] = c
        best = np.minimum(best, d)
    colours = np.stack([np.median(rgb[ok & (label == c)], axis=0) if (ok & (label == c)).any() else np.zeros(3)
                        for c in range(k)])
    return label, colours


def factory_paint(colour):
    """A field's colour as the factory's: the author's orange browns as the one red-brown, his olives as the one."""
    r, g, b = (float(a) for a in colour)
    if 1.6 * g < r < 2.7 * g and b < 0.62 * g and r < 185:
        return np.array(BROWN, np.float32)
    if abs(r - g) < 14 and b < 0.66 * g and g < 120:
        return np.array(OLIVE, np.float32)
    return np.asarray(colour, np.float32)


def flatten(rgb, region, valid, k, sigma=9.0, factory=False, **kw):
    """`region` of the picture as `k` flat fields with soft edges, each its field's median colour. The texels that
    are not valid (a cross, a fitting, a shaded strip) take the field about them."""
    label, colours = fields(rgb, region, valid, k, **kw)
    if factory:
        colours = np.stack([factory_paint(c) for c in colours])
    weight = np.stack([ndimage.gaussian_filter((label == c).astype(np.float32), sigma) for c in range(len(colours))], -1)
    weight = weight ** 3
    weight /= weight.sum(-1, keepdims=True)
    out = rgb.copy()
    out[region] = (weight[..., None] * colours[None, None]).sum(-2)[region]
    return out


def marks_of(rgb, fittings=True):
    """The texels of a cross, its white border or a grey fitting: not a camouflage field's."""
    L, C = lum(rgb), sat(rgb)
    m = grow((L < 62) & (C < 40), 5) | grow((L > 212) & (C < 30), 3)
    return m | ((C < 16) & (L < 200)) if fittings else m


# ---- the fuselage sheets

def wood_of(base, body):
    """The base sheet's bare plywood: within the fuselage and fin, warm, neither black, white nor grey."""
    r, g, b = base[..., 0], base[..., 1], base[..., 2]
    return body & (r - b > 38) & (r > g) & (lum(base) > 70)


def metal_of(base, body):
    """The base sheet's metal: the grey and near-white panels, fairings, hatches and steps."""
    return body & (sat(base) < 34) & (lum(base) > 96)


def greygreen(base, metal):
    """The metal in one even coat: the paint's colour, with the author's rivets and seams kept as faint, small
    shading, and none of his blotches."""
    L = lum(base)
    fine = L - ndimage.gaussian_filter(L, 1.5)
    shade = 1 + np.clip(fine / 255 * 1.2, -0.14, 0.05)
    return np.array(GREYGREEN, np.float32)[None, None] * shade[..., None]


def unpainted(sheet, base):
    """Where a livery's sheet is the base sheet still: its bare wood and metal."""
    d = np.abs(sheet - base).max(-1)
    return ndimage.gaussian_filter(d, 1.5) < 22


def matching_wood(base, hole, wood, reach=20):
    """The part of the sheet to lay into the box `hole`: the one whose surroundings are most like the hole's, so that
    the seams and nail rows that run into the hole run on across it, and with no seam of its own down it. Returns its
    slices. `wood` is the texels that may be copied or compared."""
    y0, y1, x0, x1 = hole[0].start - reach, hole[0].stop + reach, hole[1].start - reach, hole[1].stop + reach
    ring = np.ones((y1 - y0, x1 - x0), bool)
    ring[reach:-reach, reach:-reach] = False
    ring &= wood[y0:y1, x0:x1]
    ys, xs = np.nonzero(ring)
    here = base[ys + y0, xs + x0]
    dark = np.clip(ndimage.gaussian_filter(lum(base), 4) - lum(base), 0, None)     # seams and nail heads
    foreign = (base[..., 0] - base[..., 2] < 24) & (lum(base) > 60)                # fittings, and their grey
    wide, best = x1 - x0 - reach, (np.inf, 0, 0)
    for dx in list(range(-wide - 300, -wide + 20, 2)) + list(range(wide - 20, wide + 240, 2)):
        for dy in range(-16, 17):
            sy, sx = slice(hole[0].start + dy, hole[0].stop + dy), slice(hole[1].start + dx, hole[1].stop + dx)
            if sx.start < reach or sx.stop >= N - reach or not wood[sy, sx].all() or foreign[sy, sx].mean() > 0.002:
                continue
            there = base[ys + y0 + dy, xs + x0 + dx]
            shade = np.median(here, axis=0) / np.median(there, axis=0)
            cost = np.abs(here - there * shade).mean() + dark[sy, sx].mean(0).max()
            if cost < best[0]:
                best = (cost, dy, dx)
    _, dy, dx = best
    return slice(hole[0].start + dy, hole[0].stop + dy), slice(hole[1].start + dx, hole[1].stop + dx)


def cloned(sheet, into, hole, source, margin=6):
    """The sheet with the texels `into`, within the box `hole`, taken from the box `source`, its tones run into their
    surroundings (Poisson blending)."""
    def about(box):
        return tuple(slice(a.start - margin, a.stop + margin) for a in box)
    mask = grow(into[about(hole)], 2).astype(np.uint8) * 255
    mask[0, :] = mask[-1, :] = mask[:, 0] = mask[:, -1] = 0
    patch = np.clip(np.round(sheet[about(source)]), 0, 255).astype(np.uint8)
    x, y, w, h = cv2.boundingRect(mask)
    centre = (hole[1].start - margin + x + w // 2, hole[0].start - margin + y + h // 2)
    whole = np.clip(np.round(sheet), 0, 255).astype(np.uint8)
    return cv2.seamlessClone(patch, whole, mask, centre, cv2.NORMAL_CLONE).astype(np.float32)


def bare_of(base, M):
    """The base sheet with its crosses, serial and emblem painted out of the wood."""
    out = base.copy()
    body = M['fuselage'] | M['fin']
    hole = np.zeros((N, N), bool)
    L, C = lum(base), sat(base)
    # a cross's black, white and shaded grey, a little wider, and not the wood between its arms, whose seams and nails stay
    ink = grow((L < 62) | (C < 45), 5)
    for cx, cy, R, _ in find_crosses(base, body):
        r = int(R * 1.22) + 8
        box = slice(int(cy) - r, int(cy) + r), slice(int(cx) - r, int(cx) + r)
        hole[box] = ink[box]
    fin = grow(M['fin'], 3)
    hole |= fin & grow((L < 95) & (C < 60), 6)                # the serial's black, and the cross's half on the fin
    hole |= fin & grow((L > 205) & (C < 40), 4)               # its white border
    # the wood of each hole on the fuselage: the sheet's own, from where its panels' seams and nail rows run on
    labels, n = ndimage.label(hole & M['fuselage'] & ~fin)
    for k, sl in enumerate(ndimage.find_objects(labels)):
        out = cloned(out, labels == k + 1, sl, matching_wood(base, sl, M['fuselage'] & ~hole))
    # the fin's holes take a whole panel of the fuselage's side, toned to the fin's own wood: grown in from their
    # edges instead, the serial's and the cross's wood smears
    fins, n = ndimage.label(M['fin'])
    clean = wood_of(base, M['fin']) & ~hole
    for k, sl in enumerate(ndimage.find_objects(fins)):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        panel = base[PANEL[1]:PANEL[1] + h, PANEL[0]:PANEL[0] + w]
        panel = panel * (np.median(base[sl][clean[sl]], axis=0) / np.median(panel, axis=(0, 1)))
        m = soft(hole[sl] & grow(fins[sl] == k + 1, 4), 2.5)[..., None]
        out[sl] = out[sl] * (1 - m) + panel * m
    return out, hole


def tail_strip(base, M):
    """The fuselage's end that the author drew across the tailplane's middle, and its fittings: plywood and grey in
    the base sheet's green and mauve."""
    tail = M['stabilizer'] | M['elevator']
    r, g, b = base[..., 0], base[..., 1], base[..., 2]
    return tail & grow(((r - b > 45) & (r > g + 12)) | (sat(base) < 16), 6)


# ---- Voss's wreaths

def crisp(mask, sigma, fine=4):
    """A mark's coverage, drawn again at the sheet's own texels: the author's blocks, some four texels across, smoothed
    to the shape that they stand for, then cut at its edge and covered a texel at a time."""
    big = ndimage.zoom(mask.astype(np.float32), fine, order=1)
    big = ndimage.gaussian_filter(big, sigma * fine) > 0.5
    return big.reshape(N, fine, N, fine).mean((1, 3))


# the bow, traced from the author's, in texels of 2048 from its wreath's middle: the loops' blue lines, the two tails,
# and the knot's outline
BOW_LOOPS = [
    [(-8, 69), (-8, 64), (-10, 60), (-13, 56), (-16, 54), (-21, 53), (-25, 55), (-28, 57), (-30, 61), (-29, 66),
     (-26, 68), (-22, 70), (-17, 71), (-12, 72)],
    [(4, 69), (4, 64), (7, 60), (11, 56), (15, 55), (19, 54), (22, 55), (24, 58), (26, 61), (26, 65), (24, 68),
     (19, 71), (14, 72), (9, 74)],
    [(-10, 74), (-15, 75), (-21, 75), (-27, 76), (-31, 78), (-34, 81), (-34, 84), (-33, 87), (-30, 89), (-25, 90),
     (-19, 89), (-15, 87), (-11, 84), (-8, 82)],
    [(9, 74), (15, 75), (20, 75), (25, 77), (29, 80), (30, 83), (30, 86), (27, 89), (23, 90), (17, 90), (12, 88),
     (8, 86), (4, 84), (2, 81)],
]
BOW_TAILS = [[(-4, 82), (-7, 86), (-9, 90)], [(0, 82), (4, 87), (7, 91)]]
BOW_KNOT = [(-11, 72), (-6, 69), (-1, 69), (4, 69), (8, 72), (7, 77), (5, 80), (0, 82), (-4, 85), (-6, 83), (-8, 80),
            (-11, 78)]


def curve(points, closed, steps=8):
    """A smooth curve (Catmull-Rom) through `points`, as many short straight pieces."""
    p = np.array(points, float)
    n = len(p)
    out = []
    for i in range(n if closed else n - 1):
        a, b, c, d = (p[(i + k) % n] if closed else p[min(max(i + k, 0), n - 1)] for k in (-1, 0, 1, 2))
        for t in np.arange(steps) / steps:
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2
                              + (3 * b - a - 3 * c + d) * t ** 3))
    out.append(p[0] if closed else p[-1])
    return np.array(out)


def stroke(lines, at, width):
    """The coverage of strokes `width` texels wide along `lines` of points from `at`, over the whole sheet."""
    Y, X = np.mgrid[at[1] + 40:at[1] + 100, at[0] - 45:at[0] + 42]
    near = np.full(X.shape, np.inf)
    for line in lines:
        q = line + at
        for a, b in zip(q[:-1], q[1:]):
            v = b - a
            t = np.clip(((X - a[0]) * v[0] + (Y - a[1]) * v[1]) / max(v @ v, 1e-9), 0, 1)
            near = np.minimum(near, np.hypot(X - a[0] - t * v[0], Y - a[1] - t * v[1]))
    cover = np.zeros((N, N))
    cover[Y, X] = np.clip(width / 2 + 0.5 - near, 0, 1)
    return cover


def wreath_of(sheet, cx, cy):
    """The laurel and its bow about (cx, cy), drawn again from the author's shapes and colours, as (coverage, colour) to
    lay over the cross's white border, as his lie over it. Inside them he painted a good-luck sign, which a release may
    not show: nothing is drawn there."""
    Y, X = np.mgrid[0:N, 0:N]
    about = (np.abs(X - cx) < 105) & (np.abs(Y - cy) < 98)
    r, g, b = sheet[..., 0], sheet[..., 1], sheet[..., 2]
    leaves = ndimage.binary_closing(about & (g > r + 25) & (g > b), structure=np.ones((3, 3)))    # faint stems too
    bow = about & (Y > cy + 42) & (np.abs(X - cx) < 46)
    blue = bow & (b > r + 55) & (b >= g)
    white = bow & (lum(sheet) > 190) & (b >= r) & ~blue
    # the stems, too thin to smooth as the leaves are, a texel wider: the parts that no 5 texel disc fits in and that
    # join two leaves or run long, not a leaf's own corners
    Yd, Xd = np.mgrid[-2:3, -2:3]
    blades = ndimage.binary_opening(leaves, Xd * Xd + Yd * Yd <= 4)
    leaf = ndimage.label(blades)[0]
    parts, n = ndimage.label(leaves & ~blades, structure=np.ones((3, 3)))
    stem = np.zeros(n + 1, bool)
    for k, sl in enumerate(ndimage.find_objects(parts)):
        by = tuple(slice(a.start - 2, a.stop + 2) for a in sl)
        joins = np.unique(leaf[by][ndimage.binary_dilation(parts[by] == k + 1, iterations=2)])
        stem[k + 1] = np.count_nonzero(joins) > 1 or max(sl[0].stop - sl[0].start, sl[1].stop - sl[1].start) >= 12
    stems = ndimage.binary_dilation(stem[parts])
    at = np.array((cx, cy))
    loops = [curve(p, True) for p in BOW_LOOPS]
    tails = [curve(p, False) for p in BOW_TAILS]
    knot = curve(BOW_KNOT, True)
    inside = np.zeros((N, N))
    inside[within(knot + at)] = 1
    green, pale, line = (np.median(sheet[m], axis=0) for m in (leaves, white, blue))
    return [(np.maximum(crisp(leaves, sigma=1.2), crisp(stems, sigma=0.7)), green),
            (np.maximum(stroke(loops + tails, at, 5.2), stroke([knot], at, 3.0)), pale),
            (np.maximum(np.maximum(stroke(loops + tails, at, 2.0), stroke([knot], at, 1.0)), inside), line)]


def within(polygon):
    """The texels within a polygon."""
    m = Image.new('L', (N, N), 0)
    ImageDraw.Draw(m).polygon([(float(x), float(y)) for x, y in polygon], fill=1)
    return np.asarray(m) > 0


def blank_of(base, M):
    """The sheet's white ground: its near white that no face covers, or that is part of one of its wide blanks, whose
    edges faces reach into. A fairing's highlight or a cross's border is as white, but small and covered, and is paint:
    taken for ground, it was left out of the fairing's colour and then filled in jagged streaks from its neighbours."""
    white = (lum(base) > 236) & (sat(base) < 12)
    labels, _ = ndimage.label(white)
    wide = np.bincount(labels.ravel()) > 50000
    wide[0] = False
    return white & (wide[labels] | ~np.logical_or.reduce(list(M.values())))


def fuse_sheet(name, base, bare, hole, M, spec, plain=False, crossless=False):
    sheet = load(name)
    crosses = [] if crossless else find_crosses(sheet, M['fuselage'] | M['fin'] | M['rudder'])
    # about each wreath the wood is laid bare, so that the cross stands clean, and the wreath is drawn again over it
    wreaths, bared = [], np.zeros((N, N), bool)
    for cx, cy in spec.get('wreaths', ()):
        wreaths += wreath_of(sheet, cx, cy)
        bared[cy - 92:cy + 102, cx - 105:cx + 266] = True
    bared &= M['fuselage']
    sheet[bared] = bare[bared]
    Y, X = np.mgrid[0:N, 0:N]
    # the fuselage's part of the sheet, its unused margins too, which a face's edge may sample: all but the tail's
    # doped surfaces
    body = (Y < 1235) & ~grow(M['rudder'], 6) | M['fin']
    spinner = grow(M['spinner'], 8)
    same = unpainted(sheet, base)
    factory = plain or crossless or name.startswith('basefuses')
    wood = wood_of(base, body) | (bared & body)
    same = same | bared
    ground = blank_of(base, M)
    nose = (X < 165) & (Y < 1235) & (sat(base) < 34)                    # the nose ring, near white and blotched
    metal = ((metal_of(base, body) & ~ground) | (spinner & (sat(base) < 34)) | nose) & ~hole
    out = sheet.copy()
    if factory:
        # the crosses, serial and emblem off the wood, to be drawn again
        m = soft(hole, 2)[..., None]
        out = out * (1 - m) + bare * m
        same = same | hole
        wood = wood | (hole & body)
    # the plywood, warmed: the base's wood takes the D.Va's amber at its median
    tint = np.array(PLYWOOD, np.float32) / np.median(base[wood_of(base, M['fuselage'])], axis=0)
    w = soft(wood & same, 1.2)[..., None]
    out = out * (1 - w) + np.clip(out * tint, 0, 255) * w
    # the fin, of the fuselage's own wood: the author's is darker and streaked, and the two are one plywood. Each
    # side takes a whole clean panel of the fuselage's side, tinted as the fuselage is
    fins, n = ndimage.label(M['fin'])
    for k, sl in enumerate(ndimage.find_objects(fins)):
        h, wide = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        panel = np.clip(base[PANEL[1]:PANEL[1] + h, PANEL[0]:PANEL[0] + wide] * tint, 0, 255)
        f = soft((fins[sl] == k + 1) & same[sl] & (wood[sl] | hole[sl]), 1.5)[..., None]
        out[sl] = out[sl] * (1 - f) + panel * f
    # the metal, in grey-green
    m = soft(metal & same, 1.0)[..., None]
    out = out * (1 - m) + greygreen(base, metal) * m
    # the tail's doped surfaces as flat fields: above, the camouflage; below, the pale blue
    # (the margins are wide: shape.py's rounded outlines reach past the author's faces, and take their texels there)
    tail = grow(M['stabilizer'] | M['elevator'], 30) & (Y > 1240) & (X > 1000)
    if spec['tail']:
        out = flatten(out, tail & (X < 1524), ~marks_of(sheet) & ~tail_strip(base, M), spec['tail'], lightness=0.15,
                      factory=True)
    out[tail & (X >= 1524)] = BLUE
    # the whole rudder, to its head, so that no part of the author's cross is left behind the one drawn again; but for the
    # maker's badge there, on the left side's
    badge = (np.abs(X - 1933) < 30) & (Y > 142) & (Y < 181) & ~((Y > 172) & (X < 1925))     # nor the author's seam
    badge &= np.abs(sheet - np.median(sheet[badge], axis=0)).sum(-1) > 120         # it, not the paint about it
    badge = ndimage.binary_fill_holes(grow(badge, 1))
    rudder = grow(M['rudder'], 30) & ~M['fin'] & ~M['fuselage'] & (X > 1500) & (Y > 126) & (Y < 1012) & ~badge
    if spec.get('fin'):
        # a fin painted over with the rudder's paint, the serial showing through it: one even coat for both
        rudder = rudder | grow(M['fin'], 4)
    if spec['rudder']:
        out = flatten(out, rudder, ~marks_of(sheet) & (lum(sheet) > 120) & M['rudder'], 1)
        if spec['rudder'] == 'linen':
            out[rudder] = LINEN
    # the white ground beside the fuselage takes the colour next to it, so that no seam shows white
    blank = ground & (Y < 1235) & same & ~metal
    _, (iy, ix) = ndimage.distance_transform_edt(blank, return_indices=True)
    near = blank & (np.hypot(iy - Y, ix - X) < 14)
    out[near] = out[iy[near], ix[near]]
    # the crosses, drawn again
    for cx, cy, R, border in crosses:
        on_tail = cx > 1780 and cy < 900
        if on_tail and factory:
            # whole on the rudder, aft of the hinge, as the factory painted it
            row = int(cy + R * 0.4)
            hinge, end = np.nonzero(M['fin'][row])[0].max(), np.nonzero(M['rudder'][row])[0].max()
            R = min(R * 0.85, (end - hinge) / 2 - 8)
            out = stamp(out, (hinge + end) / 2 + 2, cy + R * 0.35, R)
            if plain:
                print('the rudder\'s cross: centre %.0f, %.0f, arm %.0f' % ((hinge + end) / 2 + 2, cy + R * 0.35, R))
        elif factory and M['fuselage'][int(cy), int(cx)]:
            # on the fuselage's side, within its panel of the sheet: the author's reached past it, and lost an arm's
            # end and its border at the seam
            y0 = y1 = int(cy)
            while M['fuselage'][y0 - 1, int(cx)]:
                y0 -= 1
            while M['fuselage'][y1 + 1, int(cx)]:
                y1 += 1
            whole = min(R * 0.92 * 1.085, (y1 - y0) / 2 - 5)
            out = stamp(out, cx, (y0 + y1) / 2, whole / 1.085, whole - whole / 1.085)
        elif spec.get('border') and R > 50:
            # at the author's own size and border: a smaller cross leaves his edges showing about it
            out = stamp(out, cx, cy, R, R * spec['border'])
        else:
            out = stamp(out, cx, cy, R * (0.92 if border else 1.0), R * 0.085 if border else 0.0)
    for cover, colour in wreaths:
        out = out * (1 - cover[..., None]) + colour * cover[..., None]
    if spec.get('serial') is False:
        out = unnumbered(out, M)
    return spine(out)


def spine(out):
    """The fuselage's top, a wedge along the sheet's upper edge, with its own wood carried 12 texels past its two
    long edges, and over the black within 16 texels of them: the author's sheet is black beside the wedge and a
    little way into it, and the black showed as a jagged dark seam where the top meets the left side."""
    Y, X = np.mgrid[0:176, 0:N]
    top, bottom = 21 + (X - 908) * 0.0386, 140 - (X - 908) * 0.0386       # the wedge's edges, from the model's UVs
    strip = out[:176]
    dark = lum(strip) < 60
    inside = (X > 908) & (Y > top + 2) & (Y < bottom - 2)
    rim = inside & ((Y < top + 16) | (Y > bottom - 16)) & ndimage.binary_dilation(dark, iterations=2)
    wood = inside & ~rim
    margin = (X > 908) & (Y > top - 12) & (Y < bottom + 12) & ~wood
    iy, ix = ndimage.distance_transform_edt(~wood, return_indices=True)[1]
    strip[margin] = strip[iy, ix][margin]
    return out


def unnumbered(out, M):
    """The sheet with no serial on its fin: the author's D.2958 is another machine's. The fin's darker texels ahead
    of its cross take the paint about them."""
    X = np.mgrid[0:N, 0:N][1]
    fin = M['fin'] & (X < 1748)
    L = lum(out)
    ink = grow(fin & (L < np.median(L[fin]) - 14), 3) & grow(fin, 2)
    keep = (grow(fin, 6) & ~ink).astype(np.float32)
    near = ndimage.gaussian_filter(keep, 10)
    for c in range(3):
        fill = ndimage.gaussian_filter(out[..., c] * keep, 10) / np.maximum(near, 1e-3)
        out[..., c][ink] = fill[ink]
    return out


# ---- the wing sheets

def wing_sheet(name, k, places, under=None):
    """A wing sheet: `k` fields above. `under` is the sheet that it was painted over, where it has stripes of its
    own: the fields are that sheet's, and the stripes, whatever differs from it, are kept in their own flat
    colours."""
    sheet = load(name)
    Y, X = np.mgrid[0:N, 0:N]
    above = (Y < 393) | ((Y >= 1084) & (Y < 1430))        # the upper wing above, and the lower wing above
    below = (Y >= 396) & (Y < 1082)                       # both wings below
    # the radiator and its pipes, above and below the upper wing, kept
    radiator = ((Y < 230) & (X >= 1050) & (X < 1190)) | ((Y >= 410) & (Y < 610) & (X >= 1045) & (X < 1185))
    radiator &= grow((sat(sheet) < 26) & (lum(sheet) < 175), 3)
    # off the wings: the cut-out's purple and white, which the cut-out's edge samples, and the fuselage's wood
    # that the author drew between the lower wings
    off = ((Y >= 225) & (Y < 393) & (X >= 860) & (X < 1195)) | ((Y >= 1084) & (X >= 970) & (X < 1056))
    ground = load(under) if under else sheet
    ok = ~marks_of(ground, fittings=False) & ~off & ~radiator
    if name == 'mvrwings':
        ok = ~off & ~radiator
    out = flatten(sheet, above, ok, k, factory=name != 'mvrwings')
    if under:
        stripe = above & (ndimage.gaussian_filter(np.abs(sheet - ground).max(-1), 2) > 34) & ~radiator
        stripe = ndimage.binary_opening(stripe, iterations=3)
        paint = flatten(sheet, above, stripe & ~marks_of(sheet, fittings=False) | (stripe & (lum(sheet) > 150)), 2,
                        sigma=2.0)
        m = soft(stripe, 1.5)[..., None]
        out = out * (1 - m) + paint * m
    out[below] = BLUE
    for cx, cy, R, border in places:
        ink = (74, 16, 20) if name == 'mvrwings' else BLACK
        out = stamp(out, cx, cy, R * (0.93 if border else 1.0), R * 0.07 if border and name != 'mvrwings' else 0.0, ink)
    m = soft(radiator, 1.0)[..., None]
    return out * (1 - m) + sheet * 0.8 * m


def wheels(M):
    """int-wood: the wheel cover, the author's red, in the undersides' pale blue, even, with a dark rim."""
    sheet = load('int-wood')
    disc = (sheet[..., 0] > sheet[..., 1] * 1.6) & (sheet[..., 0] > 70) & grow(M['leftwheel'] | M['rightwheel'], 2)
    disc = ndimage.binary_fill_holes(ndimage.binary_closing(disc, iterations=6))
    labels, n = ndimage.label(disc)
    disc = labels == 1 + int(np.argmax(ndimage.sum(disc, labels, range(1, n + 1))))
    ys, xs = np.nonzero(disc)
    cy, cx, r = ys.mean(), xs.mean(), (np.ptp(ys) + np.ptp(xs)) / 4
    Y, X = np.mgrid[0:N, 0:N].astype(np.float32)
    d = np.hypot(X - cx, Y - cy)
    cover = np.clip(r - d + 0.5, 0, 1)[..., None]
    shade = 1 - 0.10 * np.clip((d - 0.88 * r) / (0.12 * r), 0, 1) - 0.25 * np.clip(1 - d / (0.06 * r), 0, 1)
    out = sheet * (1 - cover) + np.array(GREYGREEN, np.float32) * shade[..., None] * cover
    print('wheel cover: centre %.1f, %.1f, radius %.1f of %d' % (cx, cy, r, N))
    return out


def main():
    MF, MI = masks('fuse.png'), masks('int-wood.png')
    base = load('basefuses')
    bare, hole = bare_of(base, MF)
    spec = dict(tail=2, rudder='linen')
    # the bare sheet as the others are finished, with no cross: a factory sheet whose crosses are never drawn
    save(fuse_sheet('basefuses', base, bare, hole, MF, spec, crossless=True), 'bare')
    for name, spec in FUSES.items():
        save(fuse_sheet(name, base, bare, hole, MF, spec), name)
    save(fuse_sheet('basefuses2', base, bare, hole, MF, FUSES['basefuses2'], plain=True), 'plain')
    Y = np.mgrid[0:N, 0:N][0]
    # the upper wing's crosses are shaded to grey at their middles, the lower wing's are black
    places = find_crosses(load('basewings2'), Y < 393, least=100, dark_below=118) + \
        find_crosses(load('basewings2'), (Y >= 396) & (Y < 1082), least=100)
    print('wing crosses:', [tuple(round(float(a)) for a in p[:3]) + (p[3],) for p in places])
    save(wing_sheet('basewings2', 3, [], None), 'barewings')        # the clean skin: no cross stands in the relief
    for name, (k, under) in WINGS.items():
        save(wing_sheet(name, k, places, under), name)
    save(wheels(MI), 'int-wood')


if __name__ == '__main__':
    main()
