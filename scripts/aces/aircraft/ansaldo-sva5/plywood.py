#!/usr/bin/env python3
"""The Ansaldo SVA.5's plain machine: a varnished plywood fuselage with the factory's "S.V.A." and a roundel, clean
clear-doped linen, and no squadron's or pilot's markings.

    plywood.py [ACES_SOURCES]

The package's one skin is 11721's, the Vigna di Valle machine: the lion of St Mark and its ribbons, the serial and the
list of its flights, on plywood painted a blotched red-brown, at a texel to 4 mm. Here the fuselage is drawn afresh,
from nothing but where its faces lie on the sheet:

- the plywood in the honey amber of the survivors' varnish (the SVA.9 at Volandia, walkaround-riva-02 and -07 in
  photos/ansaldo-sva5), smooth, with a faint grain along the fuselage, the panels' joints and their rows of pins;
- the roundels, measured from the source's and drawn clean; "S.V.A." in the dark blue of the factory's lettering;
- the aluminium under the nose, which the source paints as stained plaster, plain;
- the wings' and the tail's linen in one clean cream, above and below, with a quarter of the source's shading: the
  survivors' is clean, and the source's is blotched brown above and grey beneath.

It writes sva5/up/texture_plain.png, the clean skin that surfaces/ansaldo-sva5.py makes the relief and the wear from.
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
SRC = os.path.join(S, 'sva5/dl/x/Ansaldo-SVA5/Models/texture.png')
OUT = os.path.join(S, 'sva5/up/texture_plain.png')
SIZE = 2048
SS = 4                                          # the markings are drawn this many times over, and reduced

AMBER = np.array((142.0, 84.0, 36.0))            # varnished plywood; the viewer's sun lightens it
ALUMINIUM = np.array((92.0, 94.0, 96.0))
LINEN = np.array((204.0, 194.0, 166.0))         # clear-doped linen, above and below
GREEN, WHITE, RED = (30, 124, 70), (224, 218, 200), (196, 36, 40)
BLUE = (30, 36, 66)                             # the factory's lettering
PANEL = 150                                     # texels between the plywood's joints: about 0.6 m
PINS = 9                                        # texels between the pins along a joint
# the engine's panels and the radiator's face, which finishes.py takes off the sheet
METAL = ((255, 128, 776, 241), (1230, 437, 1751, 551), (1536, 1533, 1794, 1797))
# "S.V.A." on each side: where the source letters it, its left end and its foot, and its height, in texels
LETTERS = ((716, 333, 47), (1133, 650, 47))
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
ROWS = (100, 780)                               # the sheet's rows that the fuselage's two sides lie in


def fuselage():
    """The texels that the fuselage's faces cover, from the source model, a texel wider all round."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'ansaldo-sva5.py'))
    mask = Image.new('L', (SIZE, SIZE), 0)
    draw = ImageDraw.Draw(mask)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        if path.endswith('/fuselage'):
            for tri in tris:
                draw.polygon([((u % 1) * SIZE, (1 - v % 1) * SIZE) for u, v in tri], fill=255, outline=255)
    m = np.asarray(mask) > 0
    for x0, y0, x1, y1 in METAL:
        m[y0:y1, x0:x1] = False
    wide = ndimage.binary_dilation(m, iterations=7)
    for x0, y0, x1, y1 in METAL:
        wide[y0:y1, x0:x1] = False
    return wide


def roundels(a, mask):
    """Each roundel on the fuselage, as the source paints it: its middle and its radius, from its green ring."""
    r, g, b = (a[..., i].astype(int) for i in range(3))
    green = mask & (g > r + 40) & (g > b + 20)
    green[:ROWS[0]] = green[ROWS[1]:] = False
    labels, n = ndimage.label(ndimage.binary_closing(green, iterations=3))
    found = []
    for k in range(1, n + 1):
        ys, xs = np.nonzero(labels == k)
        if len(ys) > 2000:
            cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
            found.append((cx, cy, (np.ptp(xs) + np.ptp(ys) + 2) / 4))
    return sorted(found)


def plywood(shape):
    """Varnished plywood over the whole sheet: amber, clouded a little, a faint grain along the fuselage, a joint
    every PANEL texels and a row of pins either side of it."""
    h, w = shape
    grain, figure, broad = noise((h, w), (1.5, 70), 1917), noise((h, w), (10, 160), 1918), noise((h, w), 90, 1919)
    tone = 1 + 0.025 * grain + 0.025 * figure + 0.03 * broad
    x = np.arange(w)
    sheet = (x // PANEL) % 2                                        # each sheet a shade from its neighbour
    tone = tone * (1 + 0.025 * (sheet - 0.5))[None, :]
    at = x % PANEL
    tone[:, at == 0] *= 0.84                                        # the joint
    y = np.arange(h)
    pin = ((at == 4) | (at == PANEL - 4))[None, :] & (y % PINS == 0)[:, None]
    tone[pin] *= 0.86
    return AMBER[None, None] * tone[..., None]


def marks(found):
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
        for left, foot, height in LETTERS:
            font = ImageFont.truetype(FONT, int(round(height * SS / 0.716)))        # Arial's capitals are 0.716 em
            draw.text((left * SS, foot * SS), 'S.V.A.', font=font, fill=fills[3], anchor='ls')
    small = lambda image: np.asarray(image.resize((SIZE, SIZE), Image.LANCZOS), float)
    return small(colour), small(cover)[..., None] / 255


def linen(a, keep):
    """The fabric, clean: every pale, grey texel off the fuselage is doped linen, upper side and under, in one cream
    with a quarter of the source's own shading; the stripes and roundels keep their colours, smoothed."""
    spread, tone = a.max(2) - a.min(2), a.mean(2)
    cloth = ~keep & (spread < 48) & (tone > 90)
    smooth = ndimage.gaussian_filter(tone, 12)
    shade = 1 + 0.25 * (tone - smooth) / np.maximum(smooth, 1)
    out = cv2.bilateralFilter(a.astype(np.float32), 0, 28, 6).astype(float)
    return np.where(cloth[..., None], LINEN[None, None] * shade[..., None], out)


def main():
    a = np.asarray(Image.open(SRC).convert('RGB'), float)
    mask = fuselage()
    found = roundels(a, mask)
    out = linen(a, mask)
    # under the nose and the tail the source paints pale metal: what is light and grey there
    spread = a.max(2) - a.min(2)
    pale = mask & (spread < 40) & (a.mean(2) > 110)
    for cx, cy, radius in found:
        y, x = np.ogrid[0:SIZE, 0:SIZE]
        pale &= np.hypot(x - cx, y - cy) > radius + 3
    pale = ndimage.binary_opening(pale, iterations=2)
    metal = ALUMINIUM[None, None] * (1 + 0.03 * noise((SIZE, SIZE), 60, 1920))[..., None]
    wood = plywood((SIZE, SIZE))
    skin = np.where(pale[..., None], metal, wood)
    colour, cover = marks(found)
    skin = skin * (1 - cover) + colour * cover
    out = np.where(mask[..., None], skin, out)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(OUT)
    print('%s: %d roundels at %s' % (OUT, len(found), ', '.join('(%d, %d) r %d' % f for f in found)))


if __name__ == '__main__':
    main()
