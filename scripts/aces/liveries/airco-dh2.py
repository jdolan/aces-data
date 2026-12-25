"""The Airco D.H.2's liveries: see aclivery.py. The default is the model's own paint, the clean skin that
aircraft/airco-dh2/skin.py draws: PC10 above, clear-doped linen below, a grey nacelle nose, roundels, and a rudder
striped blue, white and red from the hinge, with no serial."""
from PIL import Image, ImageDraw, ImageFont

import marks

AIRCRAFT = 'airco-dh2'
SERIF = '/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf'
INK = (22, 20, 20, 255)

# The rudder (direction) is flat, 0.97 m along x from its hinge at -2.93 to -3.90 and 1.37 m tall; its stripes
# change at x -3.17 and -3.52. The serial lies across the red and the white, a little above the middle.
SERIAL_AT = (-3.565, 0.60)          # its middle, x and y
SERIAL_HEIGHT = 0.15                # metres to a figure


def spaced(text, size=400, track=0.22, pad=8):
    """A picture of `text` with its figures set apart by `track` of an em, tight about them, and a figure's height
    in it."""
    f = ImageFont.truetype(SERIF, size)
    top, bottom = f.getbbox(text, anchor='ls')[1], f.getbbox(text, anchor='ls')[3]
    widths = [f.getlength(c) for c in text]
    w = int(sum(widths) + track * size * (len(text) - 1)) + 2 * pad
    im = Image.new('RGBA', (w, bottom - top + 2 * pad), (0, 0, 0, 0))
    d, x = ImageDraw.Draw(im), pad
    for c, cw in zip(text, widths):
        d.text((x, pad - top), c, font=f, fill=INK, anchor='ls')
        x += cw + track * size
    return im, bottom - top


def serial(text):
    """`text` on each side of the rudder, reading left to right to a man standing by either."""
    picture, figure = spaced(text)
    scale = SERIAL_HEIGHT / figure
    w, h = picture.width * scale, picture.height * scale
    cx, cy = SERIAL_AT

    def draw(P, N):
        return marks.side(picture, cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2, P, N)
    return dict(op='draw', draw=draw, parts=r'/direction$')


ABOUT, LIVERIES = {}, {}

ABOUT['hawker'] = ("5964 of No. 24 Squadron RFC, the D.H.2 that Major Lanoe Hawker VC flew on 23 November 1916: the "
                   "default's PC10 and clear-doped linen, with the serial in black across the rudder's stripes, as "
                   "the flying replica G-BFVH wears it.")
LIVERIES['hawker'] = {'texture': [serial('5964')]}
