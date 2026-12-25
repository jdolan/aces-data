#!/usr/bin/env python3
"""
Prepares the Breguet 14's paint at 4096, from the source's army livery at 2048, as the diffuse that
surfaces/breguet-14.py names: $ACES_SOURCES/breguet-14-up/army4k.png.

- The sheet, twice the size (Lanczos): 99 texels to the metre showed as blur on wings of 14 m.
- The camouflage's drab browns, repainted in the colours of the surviving machine at Le Bourget.
- The four roundels, measured on the source and drawn again with clean edges, in paint's colours: the source's pure
  red read pink in the sun.
- The near-black rectangle that the source lays over each side about the pilot's cockpit: painted over with the
  camouflage's own colours, in blotches that take up the paint at its after edge.

    skin.py

It also seeds the clean skin under src/ at 4096 the first time, as acsurfaces.py makes its maps at that size.
Run with Python's -I; needs numpy, scipy and Pillow. Run it again and it writes the same file.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
from acmaps import noise

SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ARMY = SOURCES + '/dl-Breguet-14/x/Breguet-14/Models/Liveries/2048x2048/army.png'
OUT = SOURCES + '/breguet-14-up/army4k.png'
FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'breguet-14'))
K = 2                                                   # the scale

BLUE, WHITE, RED = (26.0, 44.0, 100.0), (214.0, 210.0, 200.0), (150.0, 26.0, 24.0)
# The camouflage, as Le Bourget's no. 2016 wears it (bourget-3.jpg, bourget-5.jpg): sand, a dark and a light green,
# chestnut and a little black, in soft lobes, over pale grey-cream undersides. The source's paint is the same lobes
# in drab browns. Each of its colours, known by its lightness and its warmth ((red - blue) / lightness), takes the
# photographs' colour, far darker than it looks, for the viewer's sun: source lightness, warmth, then the paint.
CAMOUFLAGE = (
    (90.0, 0.27, (150.0, 126.0, 84.0)),         # tan, on the fuselage: sand
    (70.0, 0.26, (150.0, 126.0, 84.0)),         # and on the wings, which the source shades darker
    (62.0, 0.39, (62.0, 80.0, 56.0)),           # olive brown: dark green
    (52.0, 0.42, (62.0, 80.0, 56.0)),
    (98.0, 0.10, (104.0, 118.0, 84.0)),         # grey green: light green
    (70.0, 0.10, (74.0, 58.0, 50.0)),           # grey brown: chestnut
    (28.0, 0.51, (74.0, 58.0, 50.0)),           # black brown: dark brown, for the survivor has little black
    (118.0, 0.05, (180.0, 180.0, 172.0)),       # the undersides' grey: pale grey-cream
    (152.0, 0.04, (180.0, 180.0, 172.0)),
    # the lower wing's top, which the source shades far darker: its olive is as dark as the black brown, and is told
    # from it by its warmth alone (0.36 against 0.51)
    (42.0, 0.36, (62.0, 80.0, 56.0)),
    (32.0, 0.36, (62.0, 80.0, 56.0)),
)
PALETTE = tuple(CAMOUFLAGE[i][2] for i in (0, 2, 4, 5, 6))
# the undersides' charts on the source (columns, rows): one paint there, whatever the source's shading makes of it
UNDERSIDES = (((0, 1460), (1096, 1313)), ((30, 1440), (1550, 1765)), ((480, 975), (1775, 1970)), ((1493, 1760), (1040, 1173)))
UNDER = (180.0, 180.0, 172.0)
LOWER_WING, UNDER_LOWER_WING = 1300.0, 1653.0     # the lower wing's top chart is below this row; its underside's middle row
# each rectangle on the source: its columns, its rows, and which of its ends is aft (the other is under the cowl)
PANELS = (((485, 878), (171, 464), 1), ((1083, 1476), (565, 857), -1))


def roundels(src):
    """Each roundel's centre and its three radii, from the source: its blue heart, then outward along a row."""
    r, g, b = src[..., 0], src[..., 1], src[..., 2]
    lab, n = ndimage.label((b > 55) & (r < 20) & (g < 50))
    found = []
    for i, s in enumerate(ndimage.find_objects(lab)):
        h, w = s[0].stop - s[0].start, s[1].stop - s[1].start
        if not (40 < w < 90 and 40 < h < 90):
            continue                                    # the rudder's stripes, and the hearts cut by a hinge line
        cx = (s[1].start + s[1].stop) / 2
        heart = w / 2
        found.append([cx, None, heart, s])
    out = []
    for cx, _, heart, s in found:
        # a hinge line may cut the heart: its true middle is where the red ring's two sides are as far apart
        col = int(round(cx))
        red = (r[:, col] > 120) & (g[:, col] < 60) & (b[:, col] < 60)
        rows = np.nonzero(red & (np.abs(np.arange(len(red)) - (s[0].start + s[0].stop) / 2) < 4.5 * heart))[0]
        cy = (rows.min() + rows.max() + 1) / 2
        outer = (rows.max() + 1 - rows.min()) / 2
        row = int(round(cy)) + 6
        reds = np.nonzero((r[row] > 120) & (g[row] < 60) & (b[row] < 60) & (np.abs(np.arange(src.shape[1]) - cx) < outer + 3))[0]
        inner = np.abs(reds - cx).min()
        out.append((cx, cy, heart, float(inner), float(outer)))
    return out


def repaint(up):
    """The camouflage in the photographs' colours: each texel takes the paint whose source colour it is nearest, with
    a third of the source's own shading kept. The source's lobes have stepped edges at twice its size, so the paints
    are chosen first, their borders smoothed, and the colours laid after, a texel soft."""
    light = up.mean(2)
    warmth = (up[..., 0] - up[..., 2]) / np.maximum(light, 1.0)
    spread = up.max(2) - up.min(2)
    paint = (spread < 45) & (light < 170) & ~((np.abs(up - np.array((204.0, 197.0, 197.0), np.float32)).max(2) < 6))
    k = up.shape[0] // 2048
    under = np.zeros(light.shape, np.float32)
    for (x0, x1), (y0, y1) in UNDERSIDES:
        under[y0 * k:y1 * k, x0 * k:x1 * k] = 1
    paints = sorted(set(rgb for _, _, rgb in CAMOUFLAGE))
    best = np.zeros(light.shape, np.float32)
    which = np.zeros(light.shape, np.uint8)
    total = np.zeros(light.shape, np.float32)
    level = np.zeros(light.shape, np.float32)
    for l0, w0, rgb in CAMOUFLAGE:
        # the undersides' paint lies on the undersides' charts alone: a greyed strip of an upper surface is camouflage
        mask = under if rgb == UNDER else 1.0
        weight = mask * np.exp(-((light - l0) / 14.0) ** 2 - ((warmth - w0) / 0.07) ** 2).astype(np.float32) + 1e-6
        which[weight > best] = paints.index(rgb)
        best = np.maximum(best, weight)
        level += weight * l0
        total += weight
    which = ndimage.median_filter(which, size=21)
    out = ndimage.gaussian_filter(np.array(paints, np.float32)[which], (1.0, 1.0, 0))
    # a third of the source's shading: its painted rib shadows crossed the wings as streaks (bourget-5.jpg: hardly a rib)
    out *= (1 + 0.3 * (np.clip(light / (level / total), 0.7, 1.2) - 1))[..., None]
    for (x0, x1), (y0, y1) in UNDERSIDES:
        box = (slice(y0 * k, y1 * k), slice(x0 * k, x1 * k))
        out[box] = (1 + 0.3 * (np.clip(light[box] / 118.0, 0.6, 1.15) - 1))[..., None] * np.array(UNDER, np.float32)
    return np.where(paint[..., None], out, up)


# The rudder's stripes on the sheet (columns, rows of the source), and what the survivor's rudder says (bourget-3.jpg):
# small black letters, the type above and the number below. Its weights, smaller still, can't be read in the
# photographs and are left off.
RUDDERS = (((1773, 1967), (53, 387)), ((0, 191), (453, 780)))
LETTERS = (('Bre 14 A2', 46), ('N\u00b0 2016', 38))
FONT = '/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf'


def letter(up):
    """Takes the source's large olive lettering off the rudder's stripes, each column of a stripe being one colour,
    and writes the survivor's in its place."""
    from PIL import ImageDraw, ImageFont
    for (x0, x1), (y0, y1) in RUDDERS:
        box = (slice(y0 * K, y1 * K), slice(x0 * K, x1 * K))
        part = up[box]
        stripe = np.median(part, axis=0)[None]
        old = np.abs(part - stripe).max(2) > 8
        ys, xs = np.nonzero(old & (part.max(2) < 150) & (part[..., 0] > part[..., 2]) & (stripe[..., 2] > 60).repeat(part.shape[0], 0))
        cx, cy = (np.median(xs), np.median(ys)) if len(xs) > 200 else (part.shape[1] / 2, part.shape[0] * 0.23)
        part = np.where(old[..., None], np.broadcast_to(stripe, part.shape), part)
        # black can't be read on the dark blue: the letters keep to the red and the white, as most of the survivor's do
        row = stripe[0]
        blue = np.nonzero((row[:, 2] > row[:, 0] + 40) & (row[:, 2] > row[:, 1] + 40))[0]
        red = np.nonzero((row[:, 0] > row[:, 1] + 60) & (row[:, 0] > row[:, 2] + 60))[0]
        # from the red's outer edge to the blue's near one
        middle = (red.min() + blue.min()) / 2 if red.mean() < blue.mean() else (red.max() + blue.max()) / 2
        ink = Image.new('L', (part.shape[1], part.shape[0]), 0)
        draw = ImageDraw.Draw(ink)
        y = cy - 50
        for text, size in LETTERS:
            font = ImageFont.truetype(FONT, size)
            w = draw.textlength(text, font=font)
            draw.text((middle - w / 2, y), text, fill=255, font=font)
            y += size + 10
        a = (np.asarray(ink).astype(np.float32) / 255)[..., None]
        up[box] = part * (1 - a) + np.array((30.0, 28.0, 26.0), np.float32) * a
        print('rudder lettered at %d, %d' % (x0 * K + cx, y0 * K + cy))


def wipe(up, cx, cy, radius):
    """Paints a disc out: each of its rows takes the paint beside the disc, mirrored in from its left and its right."""
    lo, hi = 60 * K, 1420 * K                           # the wing's chart, across
    for y in range(int(cy - radius), int(cy + radius) + 1):
        half = np.sqrt(max(radius ** 2 - (y + 0.5 - cy) ** 2, 0.0))
        if half < 1:
            continue
        x = np.arange(int(cx - half), int(cx + half) + 1)
        left = np.clip(np.round(2 * (cx - half) - x).astype(int), lo, hi)
        right = np.clip(np.round(2 * (cx + half) - x).astype(int), lo, hi)
        w = np.clip((x - (cx - half)) / (2 * half), 0, 1)[:, None]
        w = w * w * (3 - 2 * w)
        up[y, x] = (1 - w) * up[y, left] + w * up[y, right]


def glass():
    """The fuselage's side window, which wore the source's sky-blue swatch and a bright glint, outside and in: dark,
    plain glass (bourget-1.jpg and bourget-3.jpg show a small dark opening there)."""
    for name in ('texture_b2b2b2_glass.png', 'interior_glass.png'):
        pane(os.path.join(FOLDER, name))


def pane(path):
    a = np.asarray(Image.open(path).convert('RGBA')).copy()
    a[..., :3] = (58, 64, 68)
    Image.fromarray(a).save(path)
    spec = np.asarray(Image.open(path.replace('.png', '_spec.png')).convert('RGBA')).copy()
    spec[..., :3] = 24
    Image.fromarray(spec).save(path.replace('.png', '_spec.png'))
    # and no sky in it: the fleet's glass mirrors the sky, which turned this pane sky blue from ahead
    mat = path.replace('.png', '.mat')
    body = open(mat).read()
    if 'envmap' in body:
        open(mat, 'w').write(body[:body.index('\t{')].rstrip() + '\n}\n')


def cockpit():
    """The cockpit's wood, which the source paints as bright orange planks: its walls in a muted plywood brown, the
    source's own grain kept, and its board in dark walnut with a fine grain along it (bourget-5.jpg: a dark board,
    plain pale-brown plywood about it)."""
    interior = SOURCES + '/dl-Breguet-14/x/Breguet-14/Models/Interior/interior.png'
    a = np.asarray(Image.open(interior).convert('RGB')).astype(np.float32)
    light = a.mean(2)
    wood = (a[..., 0] - a[..., 2] > 50) & (a[..., 0] > a[..., 1])
    plywood = np.array((98.0, 76.0, 52.0), np.float32) * (light / np.median(light[wood]))[..., None]
    a = np.where(wood[..., None], plywood, a)
    Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(SOURCES + '/breguet-14-up/interior.png')
    n = 1024
    grain = noise((n, n), (1.5, 70), 6201)
    broad = noise((n, n), (40, 200), 6202)
    board = np.array((58.0, 38.0, 25.0))[None, None] * (1 + 0.10 * grain + 0.08 * broad)[..., None]
    Image.fromarray(np.clip(board, 0, 255).round().astype(np.uint8)).save(SOURCES + '/breguet-14-up/panel.png')
    shipped = os.path.join(FOLDER, 'panel.jpg')
    if Image.open(shipped).size[0] != n:        # acsurfaces.py makes the board's maps at its shipped size
        Image.open(SOURCES + '/breguet-14-up/panel.png').save(shipped, quality=92)
        print('seeded', shipped)


def cover(d, width=0.7):
    return np.clip(0.5 + d / width, 0, 1)


def main():
    src = np.asarray(Image.open(ARMY).convert('RGB')).astype(np.float32)
    n = src.shape[0] * K
    up = np.asarray(Image.open(ARMY).convert('RGB').resize((n, n), Image.LANCZOS)).astype(np.float32)

    up = repaint(up)

    # the dark rectangles: each row's paint at the after edge runs on into the rectangle, as far as a wavy line, and
    # beyond that the camouflage's colours lie in blotches of their own
    wave = noise((n, n), 90, 6101).astype(np.float32)
    fields = np.stack([noise((n, n), 170, 6140 + i).astype(np.float32) + bias
                       for i, bias in enumerate((0.3, 0.25, 0.1, -0.1, -0.9))])
    which = fields.argmax(0)
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32)
    for (x0, x1), (y0, y1), aft in PANELS:
        X0, X1, Y0, Y1 = x0 * K - 6, x1 * K + 6, y0 * K - 6, y1 * K + 6
        edge = X1 + 6 if aft > 0 else X0 - 6
        box = (slice(Y0, Y1), slice(X0, X1))
        beyond = np.median(up[Y0:Y1, edge - 3:edge + 4], axis=1)                # each row's paint past the edge
        beyond = ndimage.median_filter(beyond, size=(9, 1))
        t = aft * (edge - xs[box])                                              # texels in from the edge
        reach = 180 + 220 * (0.5 + 0.5 * np.clip(wave[box], -1, 1))
        blotch = np.array(PALETTE, np.float32)[which[box]]
        patch = np.where((t < reach)[..., None], np.broadcast_to(beyond[:, None, :], blotch.shape), blotch)
        up[box] = ndimage.gaussian_filter(patch, (2.0, 2.0, 0))

    # The roundels. French machines wore them on the upper wing's top and the lower wing's underside, where the source
    # paints them on both wings' tops. The survivor at Le Bourget shows none on its lower wing's top from the root to
    # mid-span (bourget-5.jpg); the tips are out of that photograph's frame, so the practice settles it. On the lower
    # wing's top each row's camouflage is carried across the disc from either side of it.
    for cx, cy, heart, inner, outer in roundels(src):
        if cy > LOWER_WING:
            wipe(up, cx * K, cy * K, (outer + 4) * K)
            cy = UNDER_LOWER_WING
        d = np.hypot(xs + 0.5 - cx * K, ys + 0.5 - cy * K)
        # (the red a little wide: the source's own soft edge beyond it was left as a dotted line about the ring)
        for radius, rgb in ((outer + 2.5, RED), (inner, WHITE), (heart, BLUE)):
            a = cover(radius * K - d, 1.2)[..., None]
            up = up * (1 - a) + np.array(rgb, np.float32)[None, None] * a
        print('roundel at %.1f, %.1f: radii %.1f, %.1f, %.1f' % (cx, cy, heart, inner, outer))

    letter(up)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    cockpit()
    glass()
    Image.fromarray(np.clip(up, 0, 255).round().astype(np.uint8)).save(OUT)
    print(OUT)
    # acsurfaces.py makes its maps at the size of the clean skin (src/aces/aircraft/breguet-14/texture.jpg)
    clean = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'src', 'aces', 'aircraft', 'breguet-14', 'texture.jpg'))
    if Image.open(clean).size[0] != n:
        Image.open(OUT).save(clean, quality=92)
        print('seeded', clean)


if __name__ == '__main__':
    main()
