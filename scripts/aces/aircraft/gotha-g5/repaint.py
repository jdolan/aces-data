#!/usr/bin/env python3
"""
Repaints the Gotha G.V's skin at 4096 texels a side: build/aircraft/gotha-g5/repaint/texture.png, which the
surfaces recipe takes as the skin's source, and the clean skin of src/aces/aircraft/gotha-g5 at that size.

    repaint.py

Run with Python's -I; needs numpy, scipy and Pillow. Every texel is computed, so a rerun writes the same
bytes.

The source model's skin is 2048 texels, its fabric an enlargement of something smaller and its markings a
few texels wide: the wings have 62 texels a metre. Nothing of its markings is enlarged here. Where each is,
and how large, is measured in the source; then each is drawn afresh, at four times the size and reduced:

- the fabric: the source's pale blue with its markings taken out and its blocks smoothed away, so that its
  soft shading stays;
- the night lozenge of the upper surfaces: regular hexagons 25 cm across on wings and tail alike (the
  source's are of one size in texels, so those of its tail are half its wings'), in the source's four colours;
- the crosses: a cross pattee of circular arcs with its white edge, at each of the source's, of its size;
- the serpent of each side: its body a curve fitted through the source's, of one width, tapering to its
  tail, with a head, jaws and an eye at the source's;
- the chevron of each side, between its corners in the source.

What is not fabric (the swatches along the bottom, the propeller, the colours of the glass) is the source's,
enlarged smoothly.
"""
import os, re, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.interpolate import UnivariateSpline

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools', 'aircraftfu', 'convert'))
import ac2obj
sys.path.insert(0, HERE)
import edges

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
MODEL = SOURCES + '/gotha-g5/dl/x/Gotha-G-V/Models/GV.ac'
SOURCE = SOURCES + '/gotha-g5/dl/x/Gotha-G-V/Models/texture.png'
OUT = os.path.join(ROOT, 'build', 'aircraft', 'gotha-g5', 'repaint', 'texture.png')
CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'gotha-g5', 'texture.jpg')

K = 2                   # the repaint's texels to one of the source's
SS = 4                  # a marking is drawn at this many times the repaint's size

# What is not fabric, in the source's texels (x0, y0, x1, y1): the swatches, the glass's colours and the
# propeller.
KEPT = [(0, 1792, 1540, 2048), (1792, 806, 2048, 1385), (1900, 1560, 2048, 2048)]

# The lozenge: where the source has it, and each place's texels a metre in the repaint (the wings' and the
# tailplane's faces, laid flat and to scale, measured from the source model).
LOZENGE = [dict(rect=(60, 620, 1640, 880), scale=124.2, curled=True),
           dict(rect=(60, 990, 1640, 1230), scale=124.2, curled=True),
           dict(rect=(10, 1400, 510, 1680), scale=211.3, curled=False)]
# The parts that wear it on their upper faces, and those the conversion drops.
WEARS_LOZENGE = r'^(ailes[HB2]|aileron[DG][BH]|profondeur)$'
DROPPED = r'^(propdisc|propblur|HDR)'
HEX = 0.25              # a hexagon across its flats, in metres
# The source's four colours, drawn nearer to one another: the viewer's sun turns its pale grey and its violet
# white, and beside the Fokker D.VII's the lozenge read as a tiled floor.
COLOURS = np.array([(42, 54, 76), (88, 84, 108), (58, 82, 46), (120, 122, 96)], np.float32) / 255

# The fabric: how much of the source's shading is kept, and what its colour is multiplied by.
FABRIC_SHADING = 0.5
FABRIC_TONE = np.array((0.78, 0.83, 0.88), np.float32)

# The propeller's picture, in the source's texels, and within it its boss's plate; a lamination's width in
# the repaint's texels (a blade is 80 across), and the wood's two colours, dark so that the varnish's shine
# does not turn them orange.
PROPELLER = (1900, 1560, 2048, 2048)
WHEEL = (0, 1792, 256, 2048)       # the wheel's swatch, in the source's texels
BOSS = (1925, 1984, 2020, 2034)
PROPELLER_PLY = 44.0       # a light and a dark lamination, in texels: seven or so across the blade
PLY_DARK = np.array((72, 43, 24), np.float32) / 255
PLY_LIGHT = np.array((94, 59, 32), np.float32) / 255
BOSS_STEEL = np.array((52, 54, 58), np.float32) / 255

SERPENT = np.array((60, 86, 46), np.float32) / 255
SERPENT_EDGE = 0.72     # its rim, darker
BLACK = np.array((16, 16, 16), np.float32) / 255
WHITE = np.array((214, 214, 208), np.float32) / 255

# The cross: half its arm's width at the middle and at its end, of its whole size; and its white edge.
CROSS_WAIST, CROSS_END, CROSS_EDGE = 0.07, 0.29, 0.030


def luminance(rgb):
    return rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def reduce(mask):
    """A mask drawn at SS times the size, as coverage."""
    h, w = mask.shape
    return mask.reshape(h // SS, SS, w // SS, SS).mean((1, 3), dtype=np.float32)


def over(rgb, box, cover, colour):
    x0, y0, x1, y1 = box
    rgb[y0:y1, x0:x1] += (np.asarray(colour, np.float32) - rgb[y0:y1, x0:x1]) * cover[..., None]


def fabric(src, marked, kept):
    """The source with its markings taken out, what is fabric smoothed, at the repaint's size."""
    valid = (~marked).astype(np.float32)
    filled = np.stack([ndimage.gaussian_filter(src[..., c] * valid, 10) for c in range(3)], -1)
    near = ndimage.gaussian_filter(valid, 10)
    # Far inside a marking there is no fabric near to fill it from: the fabric's middle colour.
    middle = np.median(src[~marked & ~kept], axis=0)
    filled = np.where(near[..., None] > 0.05, filled / np.maximum(near, 0.05)[..., None], middle)
    plain = np.where(marked[..., None], filled, src)
    smooth = np.stack([ndimage.gaussian_filter(plain[..., c], 2.5) for c in range(3)], -1)
    # Its shading at half its depth, about the fabric's middle colour, and the whole darker and bluer: in
    # the viewer's sun the source's pale grey-blue is white.
    smooth = (middle + (smooth - middle) * FABRIC_SHADING) * FABRIC_TONE
    plain = np.where(kept[..., None], src, smooth)
    img = Image.fromarray(np.round(np.clip(plain, 0, 1) * 255).astype(np.uint8), 'RGB')
    size = (src.shape[1] * K, src.shape[0] * K)
    return np.asarray(img.resize(size, Image.BICUBIC)).astype(np.float32) / 255


def lozenge_mask(src, zone, crosses):
    """Where the skin wears lozenge, by the model's faces: those of the wings and the tail that the source
    paints in its dark blue, its violet and its green, and about them every texel that is nearer to one of
    them than to any other face, as far as 24 texels. So the lozenge ends at a wing's edge, not at the
    source's hexagons, and half way to the next part where two lie side by side."""
    r, g, b = src[..., 0], src[..., 1], src[..., 2]
    lum = luminance(src)
    coloured = ((b - r > 0.07) & (lum < 0.33)) | ((r - g > 0.02) & (b - g > 0.05)) | ((g - r > 0.06) & (g - b > 0.06))
    painted = np.zeros(src.shape[:2], bool)
    for place in LOZENGE:
        x0, y0, x1, y1 = place['rect']
        painted[y0:y1, x0:x1] = ndimage.binary_closing(coloured[y0:y1, x0:x1] & zone[y0:y1, x0:x1], iterations=14)
    painted = ndimage.binary_fill_holes(painted)
    # A cross at a wing's edge is no hole in the lozenge, but the lozenge is under it all the same.
    for cx, cy, size in crosses:
        x0, y0, x1, y1 = (int(a) for a in (cx - size / 2 - 6, cy - size / 2 - 6, cx + size / 2 + 6, cy + size / 2 + 6))
        ring = np.concatenate([painted[y0, x0:x1], painted[y1, x0:x1], painted[y0:y1, x0], painted[y0:y1, x1]])
        if ring.mean() > 0.5:
            painted[y0:y1, x0:x1] = True
    h, w = painted.shape
    label = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(label)
    # A lozenge face's metres to a texel of the source, along the texture's x and its y.
    metric = [Image.new('F', (w, h), 0.0), Image.new('F', (w, h), 0.0)]
    md = [ImageDraw.Draw(m) for m in metric]
    mats, world = ac2obj.read_ac(MODEL, 'GV')

    def visit(o, lozenge):
        if o.texture and os.path.basename(o.texture) == 'texture.png' and not re.search(DROPPED, o.name):
            for flags, mat, refs in o.surfs:
                if flags & 0xF or len(refs) < 3:
                    continue
                uv = np.array([(r[1] * o.texrep[0] + o.texoff[0], r[2] * o.texrep[1] + o.texoff[1]) for r in refs])
                if uv.min() < 0 or uv.max() > 1:
                    continue
                at = uv * (w, -h) + (0, h)
                # A face is of the lozenge where the source paints half its corners and its middle so: a
                # sliver along an aileron's edge has its middle in the gap.
                some = np.clip(np.concatenate([at, at.mean(0)[None]]), 0, (w - 1, h - 1)).astype(int)
                mine = bool(re.search(WEARS_LOZENGE, o.name)) and painted[some[:, 1], some[:, 0]].mean() >= 0.5
                if mine == lozenge:
                    d.polygon([tuple(a) for a in at], fill=2 if mine else 1, outline=2 if mine else 1)
                    if mine:
                        p = np.array([o.verts[r[0]] for r in refs])
                        j, *_ = np.linalg.lstsq(at[1:] - at[0], p[1:] - p[0], rcond=None)
                        if np.linalg.matrix_rank(at[1:] - at[0]) == 2:
                            for k in (0, 1):
                                md[k].polygon([tuple(a) for a in at], fill=float(np.linalg.norm(j[k])))
        for kid in o.kids:
            visit(kid, lozenge)

    visit(world, False)
    visit(world, True)
    label = np.asarray(label)
    far, (iy, ix) = ndimage.distance_transform_edt(label == 0, return_indices=True)
    return (label[iy, ix] == 2) & (far <= 24), painted, [np.asarray(m)[iy, ix] for m in metric]


def enlarge(mask):
    """A mask of the source's size at the repaint's, its edge smooth: as coverage."""
    soft = ndimage.gaussian_filter(mask.astype(np.float32), 1.5)
    big = ndimage.zoom(soft, K * 2, order=1)
    big = (big > 0.5).astype(np.float32)
    h, w = big.shape
    return big.reshape(h // 2, 2, w // 2, 2).mean((1, 3))


def flat_places(rect, scale):
    """Where each texel of a flat place (the tailplane) is on it, in metres along the texture's x and y, at the
    source's size."""
    x0, y0, x1, y1 = rect
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    return xs * K / scale, ys * K / scale


def wing_places():
    """Where each texel of the wings' upper faces and of their leading edges' strips (edges.py) is on its wing,
    at the repaint's size: metres along the span, and metres from the wing's foremost line back over the wing,
    along its surface (below that line, in a strip, counted negative); and which texels a face covers. From the
    shipped model's faces, since edges.py moves them. So hexagons of one size lie on the wing and run on round
    its edge, where the source's, of one size in texels, smeared into bands."""
    size = edges.SIZE
    X, Y, got = (np.zeros((size, size), np.float32) for _ in range(3))
    lines_of = edges.leading_edges()
    import glob
    for path in sorted(glob.glob(os.path.join(edges.MODEL, '*.obj'))):
        lines, v, vt, vn = edges.read(path)
        for i, corners in edges.skin_faces(lines):
            p = v[[c[0] - 1 for c in corners]]
            at = vt[[c[1] - 1 for c in corners]] * (size, -size) + (0, size)
            mid = at.mean(0)
            x0, y0, x1, y1 = edges.WINGS
            in_views = x0 < mid[0] < x1 and y0 < mid[1] < y1
            x0, y0, x1, y1 = edges.EDGE_RECT
            in_strips = x0 <= mid[0] < x1 and y0 <= mid[1] < y1
            wing = edges.which_wing(p) if in_views or in_strips else None
            if not wing or (in_views and vn[[c[2] - 1 for c in corners], 1].mean() <= 0):
                continue
            z, ex, ey = lines_of[wing]
            dx = np.interp(p[:, 2], z, ex) - p[:, 0]
            dy = p[:, 1] - np.interp(p[:, 2], z, ey)
            arc = 0.8 * np.hypot(dx, dy) + 0.2 * (np.abs(dx) + np.abs(dy))
            if in_strips:
                arc = np.where(dy < 0, -arc, arc)
            for k in range(1, len(corners) - 1):
                tri = [0, k, k + 1]
                a, b, c = at[tri]
                lo = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 1
                hi = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 2
                lo, hi = np.clip(lo, 0, size), np.clip(hi, 0, size)
                det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
                if abs(det) < 1e-9 or (hi <= lo).any():
                    continue
                ys, xs = np.mgrid[lo[1]:hi[1], lo[0]:hi[0]] + 0.5
                wb = ((xs - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (ys - a[1])) / det
                wc = ((b[0] - a[0]) * (ys - a[1]) - (xs - a[0]) * (b[1] - a[1])) / det
                inside = (wb >= -0.02) & (wc >= -0.02) & (wb + wc <= 1.02)
                box = (slice(lo[1], hi[1]), slice(lo[0], hi[0]))
                X[box][inside] = (p[tri[0], 2] + wb * (p[tri[1], 2] - p[tri[0], 2]) + wc * (p[tri[2], 2] - p[tri[0], 2]))[inside]
                Y[box][inside] = (arc[tri[0]] + wb * (arc[tri[1]] - arc[tri[0]]) + wc * (arc[tri[2]] - arc[tri[0]]))[inside]
                got[box][inside] = 1
    return X, Y, got > 0


def spread(X, Y, got):
    """The places of the texels that no face covers: those of the nearest that one does."""
    far, (iy, ix) = ndimage.distance_transform_edt(~got, return_indices=True)
    return X[iy, ix], Y[iy, ix]


def hexagons(X, Y, zoom=K):
    """Lozenge where each texel is at (X, Y) metres on its part: pointed hexagons in columns, no two that touch
    of one colour, each a little off its colour as a brush leaves it. X and Y are of the source's size, or with
    a zoom of 1 the repaint's; at the repaint's size."""
    n = 3
    h, w = X.shape[0] * zoom, X.shape[1] * zoom
    px = ndimage.zoom(X, zoom * n, order=1, mode='nearest', grid_mode=True) / (HEX / np.sqrt(3))     # in a hexagon's side
    py = ndimage.zoom(Y, zoom * n, order=1, mode='nearest', grid_mode=True) / (HEX / np.sqrt(3))
    q = np.sqrt(3) / 3 * px - py / 3
    r = 2 / 3 * py
    s = -q - r
    rq, rr, rs = np.round(q), np.round(r), np.round(s)
    dq, dr, ds = np.abs(rq - q), np.abs(rr - r), np.abs(rs - s)
    fix_q = (dq > dr) & (dq > ds)
    fix_r = ~fix_q & (dr > ds)
    rq = np.where(fix_q, -rr - rs, rq).astype(np.int64)
    rr = np.where(fix_r, -rq - rs, rr).astype(np.int64)
    which = (rq + 2 * rr) % 4
    shade = ((rq * 73856093) ^ (rr * 19349663)) % 1024 / 1023.0        # each hexagon's own
    rgb = COLOURS[which] * (0.95 + 0.10 * shade[..., None]).astype(np.float32)
    # A brushed edge, not a ruled one.
    return ndimage.gaussian_filter(rgb.reshape(h, n, w, n, 3).mean((1, 3)), (0.8, 0.8, 0))


def blobs(src, zone):
    """The source's black markings: its crosses as (centre x, centre y, size), and its chevrons as the
    arrays of their texels' (x, y)."""
    dark = (luminance(src) < 0.2) & zone
    labels, n = ndimage.label(dark)
    crosses, chevrons = [], []
    for k, box in enumerate(ndimage.find_objects(labels)):
        w, h = box[1].stop - box[1].start, box[0].stop - box[0].start
        if w < 40 or h < 40:
            continue
        if 0.8 < w / h < 1.25 and (labels[box] == k + 1).mean() > 0.4:
            crosses.append(((box[1].start + box[1].stop) / 2, (box[0].start + box[0].stop) / 2, (w + h) / 2))
        else:
            ys, xs = np.nonzero(labels[box] == k + 1)
            chevrons.append(np.stack([xs + box[1].start, ys + box[0].start], -1))
    return crosses, chevrons


def cross(size):
    """A cross pattee `size` texels across, drawn at SS: (its black, its white edge) as masks, with a
    margin of SS * pad texels, and pad."""
    pad = int(np.ceil(size * CROSS_EDGE)) + 2
    n = (int(np.ceil(size)) + 2 * pad) * SS
    c = (np.arange(n) + 0.5) / SS - n / SS / 2
    x, y = np.meshgrid(c / size, c / size)
    radius = (0.25 + (CROSS_END - CROSS_WAIST) ** 2) / (2 * (CROSS_END - CROSS_WAIST))

    def arm(along, across):
        inside = np.abs(along) <= 0.5
        edge = CROSS_WAIST + radius - np.sqrt(np.maximum(radius ** 2 - along ** 2, 0))
        return inside & (np.abs(across) <= edge)

    black = arm(x, y) | arm(y, x)
    white = ndimage.distance_transform_edt(~black) <= size * CROSS_EDGE * SS
    return black, white, pad


def chevron(points):
    """A chevron's corners in the source's texels, from its texels: its point, outside and inside, and each
    arm's end, cut square to the fuselage."""
    xs, ys = points[:, 0], points[:, 1]
    middle = (ys.min() + ys.max()) / 2
    left = xs[np.abs(ys - middle) < 3].min() < xs.mean() - (xs.max() - xs.min()) * 0.25      # points left: <
    tip_x = xs.min() if left else xs.max()
    tip_y = ys[np.abs(xs - tip_x) <= 1].mean()
    row = xs[np.abs(ys - tip_y) < 1.5]
    reach = row.max() - row.min() + 1                                      # the stroke, along the fuselage
    end_x = xs.max() if left else xs.min()
    sign = 1 if left else -1
    near = np.abs(xs - (end_x - sign * 3)) < 1.5                         # the columns just short of the ends
    upper, lower = ys[near & (ys < middle)], ys[near & (ys > middle)]
    cut = ((upper.max() - upper.min()) + (lower.max() - lower.min())) / 2 + 1
    top, bottom = ys.min(), ys.max() + 1
    return [(tip_x + (0 if left else 1), tip_y + 0.5), (end_x + (1 if left else 0), top), (end_x + (1 if left else 0), top + cut),
            (tip_x + sign * reach + (0 if left else 1), tip_y + 0.5), (end_x + (1 if left else 0), bottom - cut),
            (end_x + (1 if left else 0), bottom)]


def sides(w, h, margin):
    """The texels of the fuselage's two sides, less `margin` texels at their edges: its faces that are not
    slivers (aircraft/gotha-g5/deck.py gives those texels of their own)."""
    img = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(img)
    mats, world = ac2obj.read_ac(MODEL, 'GV')

    def visit(o):
        if o.name == 'fuselage':
            for flags, mat, refs in o.surfs:
                if flags & 0xF or len(refs) < 3:
                    continue
                at = np.array([(r[1] * o.texrep[0] + o.texoff[0], r[2] * o.texrep[1] + o.texoff[1]) for r in refs]) * (w, -h) + (0, h)
                p = np.array([o.verts[r[0]] for r in refs])
                area = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0]))
                e1, e2 = at[1] - at[0], at[2] - at[0]
                if area > 1e-9 and np.sqrt(abs(e1[0] * e2[1] - e1[1] * e2[0]) / area) > 75:      # texels a metre
                    d.polygon([tuple(a) for a in at], fill=255)
        for kid in o.kids:
            visit(kid)

    visit(world)
    return ndimage.binary_erosion(np.asarray(img) > 0, iterations=margin)


def propeller(rgb):
    """The propeller's picture, drawn afresh over the source's (a glossy red, like plastic): laminated wood,
    light and dark by turns, a few broad laminations running straight along the blade, as the Halberstadt
    CL.IV's at the Udvar-Hazy Center shows them, under a fine grain; and at its root the boss's plate (bol), which samples the same texels, in dark
    steel."""
    x0, y0, x1, y1 = (a * K for a in PROPELLER)
    ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    across = xs + 5 * np.sin(ys / 330.0)
    wave = 0.5 + 0.5 * np.tanh(np.sin(across * 2 * np.pi / PROPELLER_PLY) * 2.0)
    wood = PLY_DARK + (PLY_LIGHT - PLY_DARK) * wave[..., None]
    rng = np.random.default_rng(7)
    grain = ndimage.gaussian_filter(rng.normal(size=wave.shape).astype(np.float32), (40, 1.2))
    wood = wood * (1 + 0.03 * grain / grain.std())[..., None]
    bx0, by0, bx1, by1 = (a * K for a in BOSS)
    steel = (ys >= by0) & (ys < by1) & (xs >= bx0) & (xs < bx1)
    cloud = ndimage.gaussian_filter(rng.normal(size=wave.shape).astype(np.float32), 9)
    plate = BOSS_STEEL * (1 + 0.04 * cloud / cloud.std())[..., None]
    rgb[y0:y1, x0:x1] = np.where(steel[..., None], plate, wood)


def serpent(src, zone, rows, side):
    """A side's serpent, measured in the rows (y0, y1) of the source: its body's curve as (x, y) every
    quarter texel from its tail's tip to its neck, its width, and the way its head faces (-1: left)."""
    y0, y1 = rows
    r, g, b = src[y0:y1, :, 0], src[y0:y1, :, 1], src[y0:y1, :, 2]
    green = (g - r > 0.05) & (g - b > 0.08) & (g < 0.5) & zone[y0:y1]
    green = ndimage.binary_opening(green, iterations=1)
    count = green.sum(0)
    cols = np.nonzero(count >= 3)[0]
    ys = np.arange(y0, y1)[:, None]
    centre = (green * ys).sum(0) / np.maximum(count, 1)
    first, last = cols.min(), cols.max()
    # The head is the thick end: the source's is 34 texels long.
    head = -1 if count[first:first + 30].max() > count[last - 30:last + 1].max() else 1
    body = cols[(cols > first + 36) if head < 0 else (cols < last - 36)]
    # Where a cross or the chevron lies over it, its columns are not its whole width: leave them out.
    thick = np.median(count[body])
    whole = body[np.abs(count[body] - thick) <= 0.35 * thick + 2]
    spline = UnivariateSpline(whole, centre[whole], k=3, s=len(whole) * 0.6)
    x = np.arange(body.min(), body.max() + 0.01, 0.25)
    y = spline(x)
    slope = spline.derivative()(whole)
    width = float(np.median(count[whole] * np.cos(np.arctan(slope))))
    if head > 0:
        x, y = x, y                 # tail first already
    else:
        x, y = x[::-1], y[::-1]
    # The source's tail runs off the side's upper edge, onto the deck: it begins where the whole of it is
    # on the side.
    on = side[np.clip(np.round(y).astype(int), 0, side.shape[0] - 1), np.clip(np.round(x).astype(int), 0, side.shape[1] - 1)]
    first = int(np.argmax(on))
    return np.stack([x[first:], y[first:]], -1), width, head


def draw_serpent(curve, width, head):
    """A serpent in the repaint: (the box it is drawn in, its whole shape and its rim's inside, as coverage,
    and its eye's white and black as coverage)."""
    k = K * SS
    b = width * k                                   # the body's width as drawn
    pad = 5 * width
    x0, y0 = np.floor(curve.min(0) - pad).astype(int)
    x1, y1 = np.ceil(curve.max(0) + pad).astype(int)
    size = (int(x1 - x0) * k, int(y1 - y0) * k)
    p = (curve - (x0, y0)) * k
    img = Image.new('L', size, 0)
    d = ImageDraw.Draw(img)
    n = len(p)
    taper = np.clip(np.arange(n) / (0.10 * n), 0.12, 1.0) ** 0.7       # to its tail's tip
    for (cx, cy), t in zip(p, taper):
        rad = b * t / 2
        d.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=255)
    # The head, from the neck: along the body's way there, and up the fuselage (the image's -y).
    neck = p[-1]
    way = p[-1] - p[-12]
    way /= np.linalg.norm(way)
    up = np.array([way[1], -way[0]]) if head > 0 else np.array([-way[1], way[0]])
    if up[1] > 0:
        up = -up
    at = lambda a, c: tuple(neck + way * a * b + up * c * b)
    upper = [(-0.6, 0.5), (0.5, 0.8), (1.3, 1.05), (2.0, 1.0), (2.9, 0.62), (3.7, 0.32), (3.85, 0.12), (3.7, -0.02),
             (2.6, -0.02), (1.5, -0.12), (1.3, -0.5), (-0.6, -0.5)]
    lower = [(-0.6, 0.0), (1.5, -0.1), (2.2, -0.45), (3.1, -0.72), (3.3, -0.92), (3.0, -1.02), (2.0, -0.98),
             (1.2, -0.8), (0.4, -0.55), (-0.6, -0.5)]
    for shape in (upper, lower):
        d.polygon([at(a, c) for a, c in shape], fill=255)
    # Round every corner by a tenth of the body's width.
    whole = ndimage.gaussian_filter(np.asarray(img, np.float32) / 255, 0.10 * b) > 0.5
    inner = ndimage.binary_erosion(whole, iterations=max(1, int(round(0.09 * b))))
    eye = Image.new('L', size, 0)
    pupil = Image.new('L', size, 0)
    ex, ey = at(1.75, 0.55)
    for layer, rad in ((eye, 0.24 * b), (pupil, 0.11 * b)):
        ImageDraw.Draw(layer).ellipse((ex - rad, ey - rad, ex + rad, ey + rad), fill=255)
    box = (int(x0) * K, int(y0) * K, int(x1) * K, int(y1) * K)
    return box, reduce(whole), reduce(inner), reduce(np.asarray(eye) > 0), reduce(np.asarray(pupil) > 0)


def main():
    src = np.asarray(Image.open(SOURCE).convert('RGB')).astype(np.float32) / 255
    h, w = src.shape[:2]
    kept = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in KEPT:
        kept[y0:y1, x0:x1] = True
    zone = ~kept
    lum = luminance(src)
    r, g, b = src[..., 0], src[..., 1], src[..., 2]
    crosses, chevrons = blobs(src, zone)
    lozenge, painted, _ = lozenge_mask(src, zone, crosses)
    marked = zone & ((lum < 0.45) | (lum > 0.78) | (g - (r + b) / 2 > 0.03) | lozenge | painted)
    marked = ndimage.binary_dilation(marked, iterations=4)
    rgb = fabric(src, marked, kept)

    cover = enlarge(lozenge)
    WX, WY, on_wing = wing_places()
    # What edges.py and the wheels take of the swatches: plain fabric first.
    plain = np.median(rgb[40:200, 2300:3300].reshape(-1, 3), axis=0)
    x0, y0, x1, y1 = edges.EDGE_RECT
    rgb[y0:y1, x0:x1] = plain
    # The leading edges' strips: lozenge from the wing's foremost line up, as the upper face has it, and the
    # underside's plain fabric below it.
    strip = on_wing[y0:y1, x0:x1]
    sx, sy = spread(WX[y0:y1, x0:x1], WY[y0:y1, x0:x1], strip)
    above = ndimage.gaussian_filter((sy >= 0).astype(np.float32), 0.7)[..., None]
    rgb[y0:y1, x0:x1] = hexagons(sx, sy, zoom=1) * above + rgb[y0:y1, x0:x1] * (1 - above)
    # The nacelles' fronts, backs, tops and bellies: their sides' paint.
    x0, y0, x1, y1 = edges.NACELLE_RECT
    rgb[y0:y1, x0:x1] = np.median(rgb[3000:3300, 2200:2900].reshape(-1, 3), axis=0)       # the middle of a side
    # The wheels' covers: the source's are smeared to the hub. Plain doped fabric, a little darker than the
    # airframe's, as a cover in the undercarriage's shade is; the tyre about it stays.
    x0, y0, x1, y1 = (a * K for a in WHEEL)
    disc = np.kron(luminance(src[WHEEL[1]:WHEEL[3], WHEEL[0]:WHEEL[2]]) > 0.3, np.ones((K, K), bool))
    disc = ndimage.binary_fill_holes(ndimage.binary_opening(disc, iterations=3))
    soft = ndimage.gaussian_filter(disc.astype(np.float32), 1.5)[..., None]
    rgb[y0:y1, x0:x1] = rgb[y0:y1, x0:x1] * (1 - soft) + plain * 0.9 * soft
    for place in LOZENGE:
        x0, y0, x1, y1 = (a * K for a in place['rect'])
        if place['curled']:
            paint = hexagons(*spread(WX[y0:y1, x0:x1], WY[y0:y1, x0:x1], on_wing[y0:y1, x0:x1]), zoom=1)
        else:
            paint = hexagons(*flat_places(place['rect'], place['scale']))
        c = cover[y0:y1, x0:x1, None]
        rgb[y0:y1, x0:x1] = rgb[y0:y1, x0:x1] * (1 - c) + paint * c

    propeller(rgb)
    side = sides(w, h, 5)
    for rows in ((243, 432), (432, 620)):
        curve, width, head = serpent(src, zone, rows, side)
        box, whole, inner, eye, pupil = draw_serpent(curve, width, head)
        over(rgb, box, whole, SERPENT * SERPENT_EDGE)
        over(rgb, box, inner, SERPENT)
        over(rgb, box, eye, WHITE)
        over(rgb, box, pupil, BLACK)
        print('serpent: rows %d to %d, %d texels long, %.1f wide, its head to the %s'
              % (rows[0], rows[1], abs(curve[-1, 0] - curve[0, 0]), width, 'left' if head < 0 else 'right'))

    for points in chevrons:
        corners = np.array(chevron(points))
        x0, y0 = np.floor(corners.min(0)).astype(int) - 8
        x1, y1 = np.ceil(corners.max(0)).astype(int) + 8
        k = K * SS
        img = Image.new('L', (int(x1 - x0) * k, int(y1 - y0) * k), 0)
        ImageDraw.Draw(img).polygon([tuple((c - (x0, y0)) * k) for c in corners], fill=255)
        black = np.asarray(img) > 0
        white = ndimage.distance_transform_edt(~black) <= 1.2 * k
        box = (int(x0) * K, int(y0) * K, int(x1) * K, int(y1) * K)
        over(rgb, box, reduce(white), WHITE)
        over(rgb, box, reduce(black), BLACK)
        print('chevron: at %d, %d' % tuple(corners.mean(0)))

    for cx, cy, size in sorted(crosses):
        black, white, pad = cross(size * K)
        n = black.shape[0] // SS
        x0, y0 = int(round(cx * K - n / 2)), int(round(cy * K - n / 2))
        box = (x0, y0, x0 + n, y0 + n)
        over(rgb, box, reduce(white), WHITE)
        over(rgb, box, reduce(black), BLACK)
        print('cross: at %d, %d, %d texels' % (cx, cy, size))

    out = Image.fromarray(np.round(np.clip(rgb, 0, 1) * 255).astype(np.uint8), 'RGB')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out.save(OUT, optimize=False, compress_level=6)
    out.save(CLEAN, quality=95, subsampling=0)
    print('wrote %s and %s, %dx%d' % (OUT, CLEAN, out.width, out.height))


if __name__ == '__main__':
    main()
