#!/usr/bin/env python3
"""The Ansaldo SVA.5's skins, at 4096: the plain machine, a varnished plywood fuselage with the factory's "S.V.A."
and a roundel and clean clear-doped linen; and 11721 of the 87a Squadriglia, with the lion of St Mark.

    plywood.py [ACES_SOURCES]

The package's one skin is 11721's, the Vigna di Valle machine: the lion of St Mark and its ribbons, the serial and the
list of its flights, on plywood painted a blotched red-brown, at a texel to 4 mm. It is read here from its upscale
(sva5/up/texture_4096.png, by tools/aircraftfu/convert/upscale.py --size 4096, which rebuild.sh makes once). The fuselage is drawn afresh,
from nothing but where its faces lie on the sheet:

- the plywood in the honey amber of the survivors' varnish (the SVA.9 at Volandia, volandia-sva9-riva-02 and -07 in
  photos/ansaldo-sva5), smooth, with a faint grain along the fuselage, the panels' joints and their rows of pins;
- the roundels, on the fuselage and the wings, measured from the source's and drawn clean;
- the aluminium under the nose, which the source paints as stained plaster, plain;
- the wings' and the tail's linen in one clean cream, above and below, with a quarter of the source's shading: the
  survivors' is clean, and the source's is blotched brown above and grey beneath.

It writes, in sva5/up/:

- texture_plain.png: the plain machine, with "S.V.A." in the dark blue of the factory's lettering. The clean skin
  that surfaces/ansaldo-sva5.py makes the relief and the wear from, and the default's.
- texture_serenissima.png: the same plywood with 11721's markings, taken from the upscale where the source paints
  them: the red field with its lion, the yellow lines, and every black letter. liveries/ansaldo-sva5.py lays it.

and, the first time, the skin's texture.jpg at 4096 beside the OBJs and in src/, whose size the maps follow.
Run with Python's -I; needs numpy, scipy, Pillow and OpenCV. A rerun writes the same bytes.
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces
from acmaps import noise

S = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
SRC = os.path.join(S, 'sva5/up/texture_4096.png')
OUT = os.path.join(S, 'sva5/up')
DATA = os.path.normpath(os.path.join(SCRIPTS, '..', '..'))
# acsurfaces.py takes each map's size from the diffuse that is there: both are seeded at this sheet's
SHIPPED = [os.path.join(DATA, d, 'ansaldo-sva5', 'texture.jpg')
           for d in ('target/aces/models/aircraft', 'src/aces/aircraft')]
SIZE = 4096
K = SIZE // 2048                                # the sheet's texels to one of the source's
SS = 2                                          # the markings are drawn this many times over, and reduced

AMBER = np.array((142.0, 84.0, 36.0))           # varnished plywood; the viewer's sun lightens it
ALUMINIUM = np.array((92.0, 94.0, 96.0))
LINEN = np.array((204.0, 194.0, 166.0))         # clear-doped linen, above and below
GREEN, WHITE, RED = (30, 124, 70), (224, 218, 200), (196, 36, 40)
BLUE = (30, 36, 66)                             # the factory's lettering
BLACK = np.array((24.0, 22.0, 22.0))            # 11721's lettering
# its field's edge and ribbons: the source's olive, as the yellow that the machine at Vigna di Valle wears
# (vigna-di-valle-flickr-1)
YELLOW = np.array((222.0, 190.0, 40.0))
RED_GAIN = np.array((1.45, 1.5, 1.3))
GOLD_GAIN = np.array((1.5, 1.4, 1.05))
PANEL = 150 * K                                 # texels between the plywood's joints: about 0.6 m
PINS = 9 * K                                    # texels between the pins along a joint
# the engine's panels and the radiator's face, which finishes.py takes off the sheet, in the source's texels
METAL = ((255, 128, 776, 241), (1230, 437, 1751, 551), (1536, 1533, 1794, 1797))
# "S.V.A." on each side: where the source letters it, its left end and its foot, and its height, in its texels
LETTERS = ((716, 333, 47), (1133, 650, 47))
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
ROWS = (100 * K, 780 * K)                       # the sheet's rows that the fuselage's two sides lie in


def fuselage():
    """The texels that the fuselage's faces cover, from the source model, a few texels wider all round."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'ansaldo-sva5.py'))
    mask = Image.new('L', (SIZE, SIZE), 0)
    draw = ImageDraw.Draw(mask)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        if path.endswith('/fuselage'):
            for tri in tris:
                draw.polygon([((u % 1) * SIZE, (1 - v % 1) * SIZE) for u, v in tri], fill=255, outline=255)
    wide = ndimage.binary_dilation(np.asarray(mask) > 0, iterations=7 * K)
    for x0, y0, x1, y1 in METAL:
        wide[y0 * K:y1 * K, x0 * K:x1 * K] = False
    return wide


def roundels(a):
    """Each roundel that the source paints, on the fuselage and the wings: its middle and its radius, from its green
    ring, which is as wide as it is high and mostly hollow. The wings' green tips are neither."""
    r, g, b = (a[..., i].astype(int) for i in range(3))
    green = (g > r + 40) & (g > b + 20)
    labels, n = ndimage.label(ndimage.binary_closing(green, iterations=3))
    found = []
    for k, sl in enumerate(ndimage.find_objects(labels), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if min(h, w) < 60 * K or abs(h - w) > 0.08 * max(h, w):
            continue
        if (labels[sl] == k).sum() > 0.62 * h * w:
            continue
        found.append(((sl[1].start + sl[1].stop) / 2, (sl[0].start + sl[0].stop) / 2, (h + w) / 4))
    return sorted(found)


def plywood(shape):
    """Varnished plywood over the whole sheet: amber, clouded a little, a faint grain along the fuselage, a joint
    every PANEL texels and a row of pins either side of it."""
    h, w = shape
    grain, figure = noise((h, w), (1.5 * K, 70 * K), 1917), noise((h, w), (10 * K, 160 * K), 1918)
    broad = noise((h, w), 90 * K, 1919)
    tone = 1 + 0.025 * grain + 0.025 * figure + 0.03 * broad
    x = np.arange(w)
    sheet = (x // PANEL) % 2                                        # each sheet a shade from its neighbour
    tone = tone * (1 + 0.025 * (sheet - 0.5))[None, :]
    at = x % PANEL
    tone[:, at < 2] *= 0.82                                         # the joint
    y = np.arange(h)
    pin = (((at >= 8) & (at < 10)) | ((at >= PANEL - 10) & (at < PANEL - 8)))[None, :] & (y % PINS < 2)[:, None]
    tone[pin] *= 0.84
    return AMBER[None, None] * tone[..., None]


def marks(found, letters):
    """The roundels and the lettering, drawn large and reduced: their colours, and how much of each texel they cover."""
    big = SIZE * SS
    colour = Image.new('RGB', (big, big), 0)
    cover = Image.new('L', (big, big), 0)
    for image, fills in ((colour, (GREEN, WHITE, RED, BLUE)), (cover, (255,) * 4)):
        draw = ImageDraw.Draw(image)
        for cx, cy, radius in found:
            for part, fill in zip((1.0, 0.66, 0.33), fills):
                q = radius * part * SS
                draw.ellipse((cx * SS - q, cy * SS - q, cx * SS + q, cy * SS + q), fill=fill)
        for left, foot, height in letters:
            font = ImageFont.truetype(FONT, int(round(height * K * SS / 0.716)))    # Arial's capitals are 0.716 em
            draw.text((left * K * SS, foot * K * SS), 'S.V.A.', font=font, fill=fills[3], anchor='ls')
    small = lambda image: np.asarray(image.resize((SIZE, SIZE), Image.LANCZOS), float)
    return small(colour), small(cover)[..., None] / 255


def linen(a, keep):
    """The fabric, clean: every pale, grey texel off the fuselage is doped linen, upper side and under, in one cream
    with a quarter of the source's own shading; the stripes keep their colours, smoothed."""
    spread, tone = a.max(2) - a.min(2), a.mean(2)
    cloth = ~keep & (spread < 48) & (tone > 90)
    smooth = ndimage.gaussian_filter(tone, 12 * K)
    shade = 1 + 0.25 * (tone - smooth) / np.maximum(smooth, 1)
    out = cv2.bilateralFilter(a.astype(np.float32), 0, 28, 6 * K).astype(float)
    return np.where(cloth[..., None], LINEN[None, None] * shade[..., None], out)


def serenissima(a, mask):
    """11721's markings, where the source paints them on the fuselage: how much of each texel is the red field with
    its lion or a yellow line, which keep the source's colours; how much is black lettering; and how much is a
    yellow line, which takes a truer yellow."""
    r, g, b = (a[..., i] for i in range(3))
    inside = ndimage.binary_erosion(mask, iterations=10 * K)
    inside[:ROWS[0]] = inside[ROWS[1]:] = False
    yellow = (r > 140) & (g > 120) & (b < 110) & (r - b > 70)
    field = (r > 100) & (g < 0.3 * r) & (b < 0.5 * r) & inside     # not the wings' red tips, nor the rudder's
    field = ndimage.binary_opening(field, iterations=2)
    labels, n = ndimage.label(field)
    sizes = ndimage.sum(field, labels, range(1, n + 1))
    field = np.isin(labels, 1 + np.nonzero(sizes > 2000 * K * K)[0])
    # the field about the lion, each side's largest piece of red, is closed over him with its yellow edge, which
    # his wing and tail touch; the ribbons keep their gaps
    paint = yellow | field
    body = np.zeros_like(field)
    labels, n = ndimage.label(field)
    sizes = ndimage.sum(field, labels, range(1, n + 1))
    grow = 20 * K
    for k in 1 + np.argsort(sizes)[-2:]:
        sl = ndimage.find_objects((labels == k).astype(int))[0]
        box = (slice(max(sl[0].start - grow, 0), sl[0].stop + grow), slice(max(sl[1].start - grow, 0), sl[1].stop + grow))
        piece = np.pad((labels[box] == k) | ndimage.binary_dilation(yellow[box], iterations=2), grow)
        closed = ndimage.binary_fill_holes(ndimage.binary_closing(piece, iterations=4 * K))[grow:-grow, grow:-grow]
        body[box] |= closed & ~field[box] & ~yellow[box]
        paint[box] |= closed
    paint = ndimage.gaussian_filter((paint & inside).astype(float), 0.8)
    tone = a.mean(2)
    ink = np.clip((46 - tone) / 20, 0, 1) * inside * (1 - np.clip(paint * 2, 0, 1))
    # the lines' steps are the source's own texels, upscaled: rounded off before the lines are drawn
    line = ndimage.gaussian_filter((yellow & inside).astype(float), 2.0 * K) > 0.42
    line = np.where(ndimage.binary_dilation(body, iterations=4 * K), yellow & inside, line)     # not the lion's book
    gold = ndimage.gaussian_filter(line.astype(float), 0.8)
    soft = lambda m: ndimage.gaussian_filter((m & inside).astype(float), 1.0)[..., None]
    return paint[..., None], ndimage.gaussian_filter(ink, 0.5)[..., None], gold[..., None], soft(field), soft(body)


def save(a, name):
    path = os.path.join(OUT, name)
    Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(path)
    return path


def main():
    a = np.asarray(Image.open(SRC).convert('RGB'), float)
    mask = fuselage()
    found = roundels(a)
    out = linen(a, mask)
    # under the nose and the tail the source paints pale metal: what is light and grey there
    spread = a.max(2) - a.min(2)
    pale = mask & (spread < 40) & (a.mean(2) > 110)
    y, x = np.ogrid[0:SIZE, 0:SIZE]
    for cx, cy, radius in found:
        pale &= np.hypot(x - cx, y - cy) > radius + 3 * K
    pale = ndimage.binary_opening(pale, iterations=2 * K)
    metal = ALUMINIUM[None, None] * (1 + 0.03 * noise((SIZE, SIZE), 60 * K, 1920))[..., None]
    bare = np.where(mask[..., None], np.where(pale[..., None], metal, plywood((SIZE, SIZE))), out)
    os.makedirs(OUT, exist_ok=True)

    colour, cover = marks(found, LETTERS)
    plain = save(bare * (1 - cover) + colour * cover, 'texture_plain.png')

    paint, ink, gold, field, body = serenissima(a, mask & ~pale)
    # the source's field is a maroon and its lion a dull brown: the machine's are a red and a gold
    # (vigna-di-valle-flickr-1), so each is lifted, and keeps its drawing
    lit = a * (1 + field * (RED_GAIN - 1)) * (1 + body * (GOLD_GAIN - 1))
    lion = bare * (1 - paint) + lit * paint
    lion = lion * (1 - gold) + YELLOW[None, None] * gold
    lion = lion * (1 - ink) + BLACK[None, None] * ink
    colour, cover = marks(found, ())
    save(lion * (1 - cover) + colour * cover, 'texture_serenissima.png')

    for path in SHIPPED:
        if not os.path.exists(path) or Image.open(path).size != (SIZE, SIZE):
            Image.open(plain).save(path, quality=92)
    print('%s: %d roundels at %s' % (plain, len(found), ', '.join('(%d, %d) r %d' % f for f in found)))


if __name__ == '__main__':
    main()
