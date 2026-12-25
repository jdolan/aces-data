#!/usr/bin/env python3
"""
The Albatros D.I's fuselage sheets, varnished: the default's and each livery's upscale, with the plywood turned from
the source's salmon orange toward the amber of varnished birch, and the pale grey-green of the cowl, the spinner and
the fittings darkened, as the Albatros D.Va's plywood.py does. In the game's sun the source's wood read pink, and the
spinner near white.

    plywood.py [ACES_SOURCES]

Writes <sheet>_varnished.png beside each upscale in albatros-d1/up; the livery recipe names those. It also writes
the bare airframe, the default's sheet with its four crosses painted out (albd2_F_bare.png, and albd2_F_bare_source.png
at the source's 1024 texels): the surfaces recipe makes the clean skin and the relief from those, so that no livery
shows the default's crosses through its paint, in the normal and specular maps either. The default's crosses are then
a livery step (liveries/albatros-d1.py, DEFAULT), as the Albatros D.Va's are. The
flying D.II replicas (photos/albatros-d1) and the surviving D.Vas (photos/albatros-d5) are amber to honey under a
clear gloss, their metal a mid grey-green. Run with Python's -I; needs numpy, scipy and Pillow. A rerun writes the same.
"""
import os, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw
from scipy.spatial import ConvexHull
from scipy import ndimage

SOURCES = sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
UP = os.path.join(SOURCES, 'albatros-d1', 'up')
SHEETS = ('albd2_F', '460-16F', '1782-16F', '1773-16F', '910-16F')
VARNISH = (143, 96, 40)             # the wood's middle tone on every sheet: amber, toward the honey of the D.II
METAL = 0.74                        # the grey-green: the spinner's (129, 131, 108) to about (95, 97, 80)
EVEN = 0.75                         # how far the plywood's broad stains are evened out, 0 to 1
# the nose on the sheet, in the upscale's 2048 texels from its top left: the cowl's top panels, the ring behind the
# spinner at the fuselage's forward end, and the spinner
NOSE = ((1500, 1000, 2048, 1125), (1500, 1295, 2048, 1420), (1930, 640, 2048, 1800), (1760, 0, 2048, 300))
# the two wheels on the sheet
WHEELS = (0, 230, 540, 512)
# the plywood ahead of the louvre on either side; and the fuselage's islands, above the skid
FORWARD = ((1655, 640, 1960, 1005), (1655, 1395, 1960, 1765))
FUSELAGE = (0, 735, 1960, 1790)
# the plywood's panel seams, as the source has them: rings about the fuselage (columns of the sheet), and those along
# it (a row, from a column to a column)
SEAMS_X = (200, 524, 822, 1124, 1398, 1662)
SEAMS_Y = ((905, 1345, 1745), (1487, 1345, 1745), (1002, 822, 1500), (1397, 822, 1500))
# the sheet between its islands, and within the cockpit's opening; the rim's leather, and its roll's breadth in texels
TAIL = ((0, 1030, 560, 1420), (0, 1640, 620, 2048))     # the fin and rudder's two sides
SEAM = 0.15                         # how dark a panel seam is drawn: at 0.3 the stations ringed the fuselage like hoops
PAINTED = '910-16F'                 # Jasta 16's: its fuselage is painted all over
SHIFT = 46                          # how far apart two colours are that the repaint still makes one, of 255
GROUND = (58, 60, 57)
LEATHER = (92, 50, 38)
ROLL = 26
# the cockpit's opening and its rim, whose dark leather is no stain
RIM = (1140, 1040, 1420, 1350)
# the engine's bay in the nose's top, in the OBJ's metres: along x, and across z; its shadow; and the box of the sheet
# where the source drew the exhaust stubs' holes
BAY = ((2.50, 3.53), (-0.094, 0.082))
SHADOW = (24, 26, 24)
STUBS = (1655, 1240, 1905, 1310)
# the default's crosses with their white fields, in the upscale's 2048 texels from its top left: the fuselage's two,
# and the two on the fin and rudder
CROSSES = ((578, 818, 778, 1020), (578, 1374, 778, 1573), (52, 1086, 272, 1301), (280, 1714, 497, 1930))


def bare(rgb):
    """A sheet without the default's crosses: each column of a cross's box runs from the texel above it to the one
    below, so that wood stays wood and the rudder's cloth stays cloth either side of its hinge, which stands upright
    on the sheet."""
    out = rgb.astype(np.float32)
    scale = rgb.shape[0] / 2048
    for x0, y0, x1, y1 in CROSSES:
        x0, y0, x1, y1 = (int(round(c * scale)) for c in (x0, y0, x1, y1))
        top, foot = out[y0 - 3:y0].mean(0), out[y1:y1 + 3].mean(0)
        t = ((np.arange(y0, y1) - y0 + 0.5) / (y1 - y0))[:, None, None]
        out[y0:y1, x0:x1] = top[None, x0:x1] * (1 - t) + foot[None, x0:x1] * t
    return np.round(out).astype(np.uint8)


def low(img, mask, sigma):
    """An image's broad tone within a mask: its blur, counting the mask's texels alone."""
    weight = np.maximum(ndimage.gaussian_filter(mask, sigma), 1e-4)
    if img.ndim == 2:
        return ndimage.gaussian_filter(img * mask, sigma) / weight
    return np.dstack([ndimage.gaussian_filter(img[..., c] * mask, sigma) / weight for c in range(img.shape[-1])])


def clean(img, wood, metal):
    """Clean panels under clear varnish, and smooth paint on the nose, as the flying D.II's are (photos/albatros-d1,
    tval-d2-zk-jnb-cavit-51008317136.jpg). The source paints dark stains about the plywood's fittings and brown grime
    forward, and a blotched, scratched cowl: the wood's broad tone is evened, its figure and its seams kept; the
    grey-green of the nose (NOSE) becomes one even coat, which keeps only its fine dark detail, the rivets, the
    seams and the latches' outlines."""
    lum = img.mean(-1)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    brown = wood.copy()
    x0, y0, x1, y1 = RIM
    brown[y0:y1, x0:x1] = 0
    tone = low(lum, brown, 30)
    level = np.median(lum[wood > 0.9])
    gain = np.clip(level / np.maximum(tone, 1e-3), 0.85, 1.8) ** EVEN
    out = img * (1 + (gain - 1) * brown)[..., None]
    nose = np.zeros(lum.shape, np.float32)
    for x0, y0, x1, y1 in NOSE:
        nose[y0:y1, x0:x1] = 1
    # on the nose the paint's dark blotches and painted shadows are the coat as well
    sat = (img.max(-1) - img.min(-1)) / np.maximum(img.max(-1), 1e-6)
    paint = (1 - ramp(sat, 0.22, 0.32)) * ramp(lum, 0.13, 0.2) * (1 - ramp(lum, 0.62, 0.74)) * (1 - wood)
    metal = np.maximum(metal, ndimage.gaussian_filter(paint, 1.0))
    nose = ndimage.gaussian_filter(nose, 2) * metal
    coat = np.median(out[(metal > 0.9) & (nose > 0.9)], axis=0)
    fine = out - low(out, np.maximum(metal, 1e-3), 4)
    fine = np.where(fine > 0, 0.25 * fine, 1.3 * fine)           # pale scratches go, dark lines are crisper
    flat = coat[None, None] + fine
    out = out * (1 - nose[..., None]) + flat * nose[..., None]
    # the wheel covers: the source's pale blue cloth to the same grey-green (the flying D.II's are the cowl's colour,
    # tval-d2-zk-jnb-cavit-46529308644.jpg), keeping its light and shade; a livery's red cover is no blue, and stays
    x0, y0, x1, y1 = WHEELS
    part = out[y0:y1, x0:x1]
    blue = ndimage.gaussian_filter(ramp(part[..., 2] - part[..., 0], 0.015, 0.05), 1.0)[..., None]
    shade = part.mean(-1, keepdims=True)
    shade = 1 + 0.5 * (shade / np.maximum(np.median(shade[blue[..., 0] > 0.5]), 1e-3) - 1)
    out[y0:y1, x0:x1] = part * (1 - blue) + coat[None, None] * shade * blue
    return out


def figure(size):
    """Birch plywood's figure over the whole sheet, as a share of its tone: long flowing bands, as a rotary-cut
    veneer shows them, fine streaks along the grain, and pores; each panel between two rings of seams a sheet of
    its own, with its own bands and a tone of its own. The grain runs along the fuselage, the sheet's columns."""
    rng = np.random.default_rng(1916)
    unit = lambda a: (a - a.mean()) / max(a.std(), 1e-9)
    yy = np.arange(size, dtype=np.float32)[:, None]
    warp = unit(ndimage.gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), (50, 150)))
    wide = unit(ndimage.gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), (120, 300)))
    streak = unit(ndimage.gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), (1.0, 24)))
    pores = unit(ndimage.gaussian_filter(rng.standard_normal((size, size)).astype(np.float32), (0.6, 5)))
    out = np.zeros((size, size), np.float32)
    edges = (0,) + SEAMS_X + (size,)
    for x0, x1 in zip(edges, edges[1:]):
        period, phase, tone = rng.uniform(34, 60), rng.uniform(0, 1), rng.uniform(-0.025, 0.025)
        bands = np.sin(2 * np.pi * (yy / period + phase + 2.4 * warp[:, x0:x1] + 1.5 * wide[:, x0:x1]))
        out[:, x0:x1] = 0.028 * bands + tone
    return out + 0.022 * streak + 0.012 * pores


def rim(out, img):
    """The cockpit's rim drawn afresh: the source's is a ragged dark stain about the opening. A padded roll of brown
    leather of one width all round it, lighter along its crown, with a thin shadow where it meets the wood
    (tval-d2-cockpit-cavit-15866705884.jpg)."""
    x0, y0, x1, y1 = RIM
    part = img[y0:y1, x0:x1]
    hole = np.abs(part - np.array(GROUND, np.float32) / 255).max(-1) < 0.03
    labels, n = ndimage.label(ndimage.binary_opening(hole, iterations=2))
    if not n:
        return out
    hole = labels == 1 + np.argmax(ndimage.sum(hole, labels, range(1, n + 1)))
    # the opening is convex: its hull, for the source's edge is ragged
    ys, xs = np.nonzero(hole)
    points = np.stack([xs, ys], 1)
    hull = Image.new('L', (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(hull).polygon([tuple(int(c) for c in points[i]) for i in ConvexHull(points).vertices], fill=255)
    hole = np.asarray(hull) > 0
    away = ndimage.distance_transform_edt(~hole)
    t = np.clip(away / ROLL, 0, 1)                              # 0 at the opening, 1 at the roll's outer edge
    crown = np.sin(np.pi * t) ** 0.7                            # the roll's light, across it
    leather = np.array(LEATHER, np.float32) / 255 * (0.55 + 0.6 * crown)[..., None]
    cover = np.clip((ROLL - away) / 1.5, 0, 1)                  # the roll, its outer edge cut soft
    cover[ndimage.binary_erosion(hole, iterations=4)] = 0       # (and a little within the opening, past the mesh's edge)
    shadow = np.clip(1 - (away - ROLL) / 5, 0, 1) * (away > ROLL)                  # on the wood beside it
    piece = out[y0:y1, x0:x1] * (1 - 0.35 * shadow)[..., None]
    out[y0:y1, x0:x1] = piece * (1 - cover)[..., None] + leather * cover[..., None]
    return out


def island(obj):
    """Where an OBJ's faces lie on the fuselage's sheet."""
    lines = open(obj).read().split('\n')
    vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
    mask, material = Image.new('L', (2048, 2048)), None
    draw = ImageDraw.Draw(mask)
    for l in lines:
        if l.startswith('usemtl '):
            material = l.split()[1].split('/')[-1]
        elif l.startswith('f ') and material == 'albd2_f':
            uv = [vt[int(c.split('/')[1]) - 1] for c in l.split()[1:]]
            draw.polygon([(u * 2048, (1 - v) * 2048) for u, v in uv], fill=255)
    return np.asarray(mask) > 0


def repaint(out, name):
    """Paint laid even. The source's paint is a mosaic of blocks with rust stains and speckle; each field of one
    colour is flattened to that colour (a mean shift: what is near in place and in colour becomes one), and its
    edges, the crosses, the numbers and the dark fittings stay. The rudder on every sheet (and the wood that the
    sheet's neighbour bleeds into its hinge edge is painted over); the wheels' covers; and all of Jasta 16's painted
    fuselage."""
    img = np.round(np.clip(out, 0, 1) * 255).astype(np.uint8)
    lum = out @ np.array((0.299, 0.587, 0.114), np.float32)
    sat = (out.max(-1) - out.min(-1)) / np.maximum(out.max(-1), 1e-6)
    woody = (out[..., 0] - out[..., 2] > 0.2) & (out[..., 1] - out[..., 2] > 0.1)
    region = ndimage.binary_dilation(RUDDER, iterations=6)
    x0, y0, x1, y1 = WHEELS
    region[y0:y1, x0:x1] = True
    for x0, y0, x1, y1 in TAIL:                                 # the fin's paint too, not its plywood
        region[y0:y1, x0:x1] |= ~woody[y0:y1, x0:x1]
    if name == PAINTED:
        x0, y0, x1, y1 = FUSELAGE
        region[615:y1, x0:x1] = True
    flat = img
    for _ in range(2):
        flat = cv2.pyrMeanShiftFiltering(np.ascontiguousarray(flat), 24, SHIFT)
    flat = flat.astype(np.float32) / 255
    # the hinge edge: wood within the rudder's island takes the nearest paint
    stray = ndimage.binary_dilation(RUDDER, iterations=6) & woody
    if 0 < stray.sum() < 0.05 * RUDDER.sum():
        stray = ndimage.binary_dilation(stray, iterations=2)
        paint = RUDDER & ~stray & (lum > 0.27) & ~((lum > 0.66) & (sat < 0.22))
        _, (iy, ix) = ndimage.distance_transform_edt(~paint, return_indices=True)
        flat[stray] = flat[iy[stray], ix[stray]]
    else:
        stray[:] = False
    if name == SHEETS[0]:
        # the default's fin and rudder one grey-green, the rudder's: the fin's leading triangle was another
        tail = np.zeros(lum.shape, bool)
        for x0, y0, x1, y1 in TAIL:
            tail[y0:y1, x0:x1] = True
        ground = np.abs(out - np.array(GROUND, np.float32) / 255).max(-1) < 0.03
        tail &= ~woody & ~ground & (lum > 0.27) & ~((lum > 0.66) & (sat < 0.22))
        coat = np.median(flat[RUDDER & tail], axis=0)
        tone = flat[tail].mean(-1, keepdims=True) / coat.mean()
        flat[tail] = coat * np.clip(tone, 0.96, 1.04)
    keep = ndimage.binary_dilation(((lum > 0.66) & (sat < 0.22)) | (lum < 0.27), iterations=2) & ~stray
    w = ndimage.gaussian_filter((region & ~keep).astype(np.float32), 1.0)[..., None]
    out = out * (1 - w) + flat * w
    if name == SHEETS[0]:
        # the crosses' white fields one white: the source's had paler strips and grey stains down them
        white = (lum > 0.45) & (sat < 0.25)
        for x0, y0, x1, y1 in CROSSES:
            box, part = white[y0:y1, x0:x1], out[y0:y1, x0:x1]
            if box.sum() > 100:
                middle = np.median(part[box], axis=0)
                part[box] = middle * (1 + 0.2 * (part[box].mean(-1, keepdims=True) / middle.mean() - 1))
    return out


def opening(obj):
    """Where the engine's bay lies on the sheet: the texels of the nose's top whose place is under the cylinders. The
    nose is a closed skin, and the engine stands through it; the source drew a pit there, black with pale rims."""
    lines = open(obj).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    mask, material = np.zeros((2048, 2048), bool), None
    (x0, x1), (z0, z1) = BAY
    for l in lines:
        if l.startswith('usemtl '):
            material = l.split()[1].split('/')[-1]
        elif l.startswith('f ') and material == 'albd2_f':
            corners = [c.split('/') for c in l.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            if not (p[:, 1].min() > 0.38 and abs(p[:, 2]).max() < 0.25 and p[:, 0].max() > x0 and p[:, 0].min() < x1):
                continue
            uv = vt[[int(c[1]) - 1 for c in corners]] * (2048, -2048) + (0, 2048)
            for k in range(1, len(corners) - 1):
                t, q = uv[[0, k, k + 1]], p[[0, k, k + 1]]
                lo, hi = np.floor(t.min(0)).astype(int), np.ceil(t.max(0)).astype(int)
                ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
                m = np.array([[t[1][0] - t[0][0], t[2][0] - t[0][0]], [t[1][1] - t[0][1], t[2][1] - t[0][1]]])
                if abs(np.linalg.det(m)) < 1e-9:
                    continue
                w = np.linalg.solve(m, np.stack((xs.ravel() + 0.5 - t[0][0], ys.ravel() + 0.5 - t[0][1])))
                inside = (w[0] >= -0.01) & (w[1] >= -0.01) & (w[0] + w[1] <= 1.01)
                place = q[0] + np.outer(w[0], q[1] - q[0]) + np.outer(w[1], q[2] - q[0])
                under = inside & (place[:, 0] > x0) & (place[:, 0] < x1) & (place[:, 2] > z0) & (place[:, 2] < z1)
                mask[np.clip(ys.ravel()[under], 0, 2047), np.clip(xs.ravel()[under], 0, 2047)] = True
    return mask


def bay(out):
    """The engine's bay painted as an opening in shadow, one even dark, where the source drew a black pit with
    white rings in it that showed between the cylinders as marbling; and the holes that it drew for the exhaust's
    stubs on the starboard panel painted over in the panel's own grey-green, for the stubs pass above it now."""
    x0, y0, x1, y1 = STUBS
    box = out[y0:y1, x0:x1]
    lum = box @ np.array((0.299, 0.587, 0.114), np.float32)
    dark = (lum < 0.3) & ~ndimage.binary_dilation(OPENING, iterations=4)[y0:y1, x0:x1]
    if dark.any():
        plain = ~ndimage.binary_dilation(lum < 0.3, iterations=8) & ~OPENING[y0:y1, x0:x1]
        paint = np.median(box[plain], axis=0)
        over = ndimage.gaussian_filter(ndimage.binary_dilation(dark, iterations=6).astype(np.float32), 1.5)[..., None]
        out[y0:y1, x0:x1] = box * (1 - over) + paint * over
    soft = ndimage.gaussian_filter(OPENING.astype(np.float32), 1.2)[..., None]
    return out * (1 - soft) + np.array(SHADOW, np.float32) / 255 * soft


def ramp(x, a, b):
    return np.clip((x - a) / (b - a), 0, 1)


FIGURE = figure(2048)
RUDDER = island(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))), 'target/aces/models/aircraft/albatros-d1/rudder.obj'))
OPENING = opening(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))))), 'target/aces/models/aircraft/albatros-d1/albatros-d1.obj'))
for name in SHEETS:
    img = np.asarray(Image.open(os.path.join(UP, name + '.png')).convert('RGB'), np.float32) / 255
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    sat = (img.max(-1) - img.min(-1)) / np.maximum(img.max(-1), 1e-6)
    # wood: orange, red over green over blue, well saturated
    # (green well over blue: a livery's red band or brown paint is no wood)
    wood = ramp(r - b, 0.12, 0.24) * ramp(r - g, 0.04, 0.10) * ramp((g - b) / np.maximum(r, 1e-3), 0.16, 0.26)
    wood[WHEELS[1]:WHEELS[3], WHEELS[0]:WHEELS[2]] = 0          # a livery's red wheel cover is no wood
    wood = ndimage.gaussian_filter(wood, 1.0)[..., None]
    # each sheet's own wood to the one amber: the liveries' authors painted theirs paler or redder
    varnish = np.array(VARNISH, np.float32) / 255 / np.median(img[wood[..., 0] > 0.9], axis=0)
    out = img * (1 - wood) + img * varnish * wood
    # grey-green paint: hardly saturated, no bluer than green, between dark and pale: not the crosses' white
    metal = (1 - ramp(sat, 0.18, 0.26)) * ramp(g - b, -0.01, 0.02) * ramp(lum, 0.25, 0.35) * (1 - ramp(lum, 0.62, 0.74))
    metal = ndimage.gaussian_filter(metal, 1.0)[..., None] * (1 - wood)
    out = out * (1 - metal) + out * METAL * metal
    out = clean(out, wood[..., 0], metal[..., 0])
    if wood.mean() > 0.2:
        # The plywood drawn afresh, as the Albatros D.Va's is, rather than the source's mended: one amber, a figure
        # that is computed (figure(): no patch of the source, so no knot repeats), and thin panel seams where the
        # source has them. What is not wood stays: fittings, crosses, a livery's bands. On
        # the default every coloured texel of the fuselage's islands is wood, its stains and smudges too; on a
        # livery, what is wood-coloured, and all that is coloured ahead of the louvre.
        coloured = 1 - ndimage.maximum_filter(((sat < 0.22) | (r - b < 0.07)).astype(np.float32), 5)
        over = np.zeros(lum.shape, np.float32)
        if name == SHEETS[0]:
            for x0, y0, x1, y1 in (FUSELAGE, (720, 615, 1960, 735)):       # and its sides' tops, clear of the skid
                over[y0:y1, x0:x1] = 1
        else:
            # (closed over 25 texels: a stain is a streak within the wood, a band of paint is broader)
            over = (wood[..., 0] > 0.3).astype(np.float32)
            over = ndimage.minimum_filter(ndimage.maximum_filter(over, 25), 25)
            x0, y0, x1, y1 = FUSELAGE
            over[:615] = 0
            over[615:y0, :720] = 0
            over[y1:] = 0
            for x0, y0, x1, y1 in FORWARD:
                over[y0:y1, x0:x1] = 1
        x0, y0, x1, y1 = RIM                                    # the old rim's dark stain is wood again: rim()
        over[y0:y1, x0:x1] = 1
        coloured[y0:y1, x0:x1] = np.abs(img[y0:y1, x0:x1] - np.array(GROUND, np.float32) / 255).max(-1) > 0.03
        seams = np.zeros(lum.shape, np.float32)
        for x in SEAMS_X:
            seams[:, x:x + 2] = 1
        for y, x0, x1 in SEAMS_Y:
            seams[y:y + 2, x0:x1] = 1
        seams = ndimage.gaussian_filter(seams, 0.7)[..., None]
        fresh = np.array(VARNISH, np.float32) / 255 * (1 + FIGURE[..., None] * np.array((0.8, 1.0, 1.5), np.float32))
        fresh = fresh * (1 - SEAM * seams)
        # the wood goes on a few texels into the ground about its islands: a face's edge that lies on an island's
        # very border drew the ground's dark as spikes where the belly's faces pinch together at the tail
        ground = np.abs(img - np.array(GROUND, np.float32) / 255).max(-1) < 0.03
        grown = ndimage.binary_dilation(over * coloured > 0.5, iterations=6) & ground
        x0, y0, x1, y1 = RIM
        grown[y0:y1, x0:x1] = False
        over = ndimage.gaussian_filter(np.maximum(over * coloured, grown), 1.5)[..., None]
        out = out * (1 - over) + fresh * over
    out = rim(out, img)
    out = repaint(out, name)
    out = bay(out)
    out = np.round(np.clip(out, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(out).save(os.path.join(UP, name + '_varnished.png'))
    if name == SHEETS[0]:
        Image.fromarray(bare(out)).save(os.path.join(UP, name + '_bare.png'))
        small = Image.open(os.path.join(UP, name + '.png')).convert('RGB').resize((1024, 1024), Image.LANCZOS)
        Image.fromarray(bare(np.asarray(small))).save(os.path.join(UP, name + '_bare_source.png'))
    print(name, 'wood %.2f metal %.2f' % (wood.mean(), metal.mean()))
