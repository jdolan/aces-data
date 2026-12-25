#!/usr/bin/env python3
"""
Draws the Fokker Dr.I's underwing crosses anew in dr1trans.png, where FlightGear's have ragged edges: the
black cross with its flared arms, the white about it and the thin black line about that, at the same
proportions, each edge smooth, on a field of off-white linen. Run after a conversion.

    crosses.py

Run with Python's -I; needs numpy and Pillow.
"""
import os
import numpy as np
from PIL import Image, ImageDraw

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces',
                    'models', 'aircraft', 'fokker-dr1', 'dr1trans.png')

# in texels of a sheet 2048 square, scaled to the sheet's own size
FIELD = (0, 0, 992, 695)        # the cross's field
CENTRE = (370.0, 341.5)
# each cross's half-width at its waist and at its arms' ends, and its arms' length from the centre
BLACK = (82.0, 112.0, 276.0)
LINE_OUT = (122.0, 161.0, 307.0)
LINE = 7.0
LINEN = np.array((232, 230, 221), float)
INK = (24, 24, 24)
SS = 4                          # supersampled, then averaged down


def cross(waist, end, length):
    """The outline of a cross pattee about the origin: concave arms from a square waist."""
    d = np.linspace(waist, length, 24)
    w = waist + (end - waist) * ((d - waist) / (length - waist)) ** 2
    arm = list(zip(d, w)) + list(zip(d[::-1], -w[::-1]))        # the arm along +x
    points = []
    for turn in range(4):
        c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[turn]
        points += [(c * x - s * y, s * x + c * y) for x, y in arm]
    return points


def main():
    image = Image.open(PATH).convert('RGBA')
    k = image.width / 2048.0
    x0, y0, x1, y1 = (round(c * k) for c in FIELD)
    w, h = x1 - x0, y1 - y0
    over = Image.new('L', (w * SS, h * SS), 255)
    draw = ImageDraw.Draw(over)

    def place(points):
        return [((CENTRE[0] * k + x * k - x0) * SS, (CENTRE[1] * k + y * k - y0) * SS) for x, y in points]

    draw.polygon(place(cross(*LINE_OUT)), fill=0)
    draw.polygon(place(cross(LINE_OUT[0] - LINE, LINE_OUT[1] - LINE, LINE_OUT[2] - LINE)), fill=255)
    draw.polygon(place(cross(*BLACK)), fill=0)
    white = np.asarray(over.resize((w, h), Image.BOX), float)[..., None] / 255.0

    # the linen's weave and blotches
    rng = np.random.default_rng(1918)
    coarse = np.asarray(Image.fromarray((rng.random((h // 24, w // 24)) * 255).astype(np.uint8)).resize((w, h),
                                                                                              Image.BICUBIC), float)
    grain = 1.0 + (rng.random((h, w)) - 0.5) * 0.05 + (coarse / 255.0 - 0.5) * 0.07
    rgb = LINEN[None, None] * grain[..., None] * white + np.array(INK, float) * (1.0 - white)

    a = np.array(image)
    a[y0:y1, x0:x1, :3] = np.clip(rgb, 0, 255).round().astype(np.uint8)
    a[y0:y1, x0:x1, 3] = 255
    # the cross under the lower wing, half the sheet to the right (finishes.py moves its faces there): the plain
    # black cross on a white panel, as the replicas of 403/17 wear it (photos/fokker-dr1/sources.md)
    edge = Image.new('L', (w * SS, h * SS), 0)
    black = Image.new('L', (w * SS, h * SS), 0)
    ImageDraw.Draw(edge).polygon(place(cross(*LINE_OUT)), fill=255)
    ImageDraw.Draw(black).polygon(place(cross(*BLACK)), fill=255)
    cover = np.asarray(edge.resize((w, h), Image.BOX))
    ink = np.asarray(black.resize((w, h), Image.BOX), float)[..., None] / 255.0
    under = LINEN[None, None] * grain[..., None] * (1.0 - ink) + np.array(INK, float) * ink
    half = a.shape[1] // 2
    a[y0:y1, x0 + half:x1 + half, :3] = np.clip(under, 0, 255).round().astype(np.uint8)
    a[y0:y1, x0 + half:x1 + half, 3] = 255
    Image.fromarray(a, 'RGBA').save(PATH, optimize=True)
    print('drew the underwing crosses anew in dr1trans.png')


if __name__ == '__main__':
    main()
