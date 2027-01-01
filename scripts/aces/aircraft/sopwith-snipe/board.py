#!/usr/bin/env python3
"""board.py : the Sopwith Snipe's instrument board, with dials that a pilot can see.

The conversion's board is a plain wooden panel at the front of the cockpit, 0.39 m across, which the pilot sees 35 to 45
degrees below his eye; the maker's dials stand behind it, where nobody sees them. This moves the panel's faces off the
cockpit's sheet onto a picture of their own, flat, and draws that picture: varnished plywood, an altimeter, an air
speed indicator in knots, a revolution counter, the air pressure gauge, and the magneto switches' plates.

No photograph of a Snipe's board was found (photos/sopwith-snipe/sources.md): this is a fair guess at a Sopwith board
of 1918, after the X-Plane Triplane's (aircraft/sopwith-triplane/fittings.py, until mgg8's model took its place),
whose dials it draws the same way.

    finishes.py runs it: move(path) after the fittings are laid, then paint().

Run again it moves nothing and paints the same picture.
"""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-snipe')
LETTERS = os.path.join(ROOT, 'target', 'aces', 'ui', 'fonts', 'LibreFranklin-SemiBold.ttf')    # aces-data's own
X, UP, ACROSS = 0, 1, 2
DEPTH = (1.53, 1.565)               # the panel leans back: its face lies here, in metres along the fuselage
HEIGHT = (0.47, 0.645)              # and between these heights
HALF = 0.2                          # half its width
LEFT, WIDE = 0.2, 0.4               # the picture's left edge (the pilot's left is +z), and its width, in metres
FOOT, TALL = 0.457, 0.2             # its foot and height: the picture is twice as wide as it is tall
SIZE = (1024, 512)
FINISH = (1.0, 2.0)
# the dials: across (the pilot's left is +z) and up in metres, radius
ALTIMETER = (0.128, 0.567, 0.034)
AIR_SPEED = (0.038, 0.567, 0.04)
REVOLUTIONS = (-0.058, 0.567, 0.04)
PRESSURE = (-0.142, 0.6, 0.018)
SWITCHES = ((-0.142, 0.546, 'MAGNETO', 'ON  OFF'), (-0.142, 0.508, 'MAGNETO', 'ON  OFF'))


def lay(places):
    """The panel's face, which looks at the pilot, onto the board's picture; any other face stays."""
    out = []
    for p in places:
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n /= np.linalg.norm(n) + 1e-12
        c = p.mean(0)
        if (n[X] < -0.8 and DEPTH[0] < c[X] < DEPTH[1] and HEIGHT[0] < c[UP] < HEIGHT[1]
                and np.abs(p[:, ACROSS]).max() < HALF):
            out.append(('board', [(min(max((LEFT - q[ACROSS]) / WIDE, 0.002), 0.998),
                                   min(max((q[UP] - FOOT) / TALL, 0.002), 0.998)) for q in p]))
        else:
            out.append(None)
    return out


def paint(noise, write_material, M):
    """Varnished plywood, the dials white on black behind glass in brass rims, and the switches' plates."""
    w, h = SIZE
    s = 2                                               # drawn at twice the size, then halved
    scale = w / WIDE * s                                # texels to the metre, as drawn
    at = lambda x, y: ((LEFT - x) * scale, (FOOT + TALL - y) * scale)
    layers = {k: Image.new('L', (w * s, h * s), 0) for k in ('marks', 'faces', 'rims', 'plates', 'hands')}
    font = lambda metres: ImageFont.truetype(LETTERS, max(8, int(metres * scale)))

    def dial(place, low, high, step, minor, name, unit, value, sweep=270, divide=1, rim=True, every=None):
        (cx, cy), r = at(place[0], place[1]), place[2] * scale
        if rim:
            ImageDraw.Draw(layers['rims']).ellipse((cx - 1.13 * r, cy - 1.13 * r, cx + 1.13 * r, cy + 1.13 * r), fill=255)
        ImageDraw.Draw(layers['faces']).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
        d = ImageDraw.Draw(layers['marks'])
        start = 90 + sweep / 2                          # the scale's low end, in degrees from the right, counter-clockwise
        turn = lambda val: math.radians(start - sweep * (val - low) / (high - low))
        edge = 0.9 * r
        if sweep < 360:
            d.arc((cx - edge, cy - edge, cx + edge, cy + edge), 360 - start, 360 - start + sweep, fill=255,
                  width=max(2, int(0.02 * r)))
        count = round((high - low) / minor)
        for i in range(count + (1 if sweep < 360 else 0)):
            val = low + i * minor
            a = turn(val)
            major = abs(val / step - round(val / step)) < 1e-6
            inner = edge - (0.17 if major else 0.09) * r
            d.line((cx + inner * math.cos(a), cy - inner * math.sin(a), cx + edge * math.cos(a), cy - edge * math.sin(a)),
                   fill=255, width=max(2, int((0.04 if major else 0.02) * r)))
            if major and abs(val / (every or step) - round(val / (every or step))) < 1e-6:
                out = edge - 0.34 * r
                d.text((cx + out * math.cos(a), cy - out * math.sin(a)), '%d' % round(val / divide),
                       font=font(0.23 * place[2]), fill=255, anchor='mm')
        if name:
            d.text((cx, cy - 0.24 * r), name, font=font(0.105 * place[2]), fill=255, anchor='mm')
        if unit:
            d.text((cx, cy + 0.27 * r), unit, font=font(0.105 * place[2]), fill=255, anchor='mm')
        a = turn(value)
        n = ImageDraw.Draw(layers['hands'])
        tip, tail, half = 0.74 * r, 0.2 * r, 0.05 * r
        n.polygon([(cx + tip * math.cos(a), cy - tip * math.sin(a)),
                   (cx + half * math.sin(a), cy + half * math.cos(a)),
                   (cx - tail * math.cos(a), cy + tail * math.sin(a)),
                   (cx - half * math.sin(a), cy - half * math.cos(a))], fill=255)
        n.ellipse((cx - 0.08 * r, cy - 0.08 * r, cx + 0.08 * r, cy + 0.08 * r), fill=255)

    dial(ALTIMETER, 0, 20, 2, 1, 'HEIGHT', '1000 FT', 2, sweep=360)
    dial(AIR_SPEED, 20, 160, 20, 5, 'AIR SPEED', 'KNOTS', 95)
    dial(REVOLUTIONS, 200, 1600, 200, 50, 'REVS PER MIN', 'x 100', 1250, divide=100)
    dial(PRESSURE, 0, 5, 1, 0.5, '', 'LBS', 2.5)
    d, ink = ImageDraw.Draw(layers['plates']), ImageDraw.Draw(layers['marks'])
    for x, y, first, second in SWITCHES:
        (cx, cy), (half, tall) = at(x, y), (0.024 * scale, 0.011 * scale)
        d.rectangle((cx - half, cy - tall, cx + half, cy + tall), fill=255)
        ink.text((cx, cy - 0.42 * tall), first, font=font(0.0085), fill=255, anchor='mm')
        ink.text((cx, cy + 0.42 * tall), second, font=font(0.0085), fill=255, anchor='mm')
    get = lambda im: np.asarray(im.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255
    marks, faces, rims, plates, hands = (get(layers[k]) for k in ('marks', 'faces', 'rims', 'plates', 'hands'))

    grain = noise((h, w), (0.6, 30), 1801)              # plywood: its grain across the cockpit
    fine = noise((h, w), (0.35, 6), 1802)
    broad = noise((h, w), (15, 60), 1803)
    figure = np.sin((np.mgrid[0:h, 0:w][0] / h * 13 + 1.2 * grain + 0.7 * broad) * 2 * np.pi)
    tone = 1 + 0.06 * figure + 0.07 * grain + 0.035 * fine + 0.06 * broad
    colour = np.array((104.0, 70.0, 36.0)) * tone[..., None]     # the cockpit's varnished wood (cowl.py's WOOD)
    height = 0.18 * figure + 0.18 * grain
    shine = 38 * (1 + 0.06 * grain)
    gloss = np.full((h, w), 130.0)

    def put(mask, rgb, bright, high, sheen=None):
        nonlocal colour, height, shine, gloss
        m = mask[..., None]
        colour = colour * (1 - m) + np.array(rgb, float) * m
        height = height * (1 - mask) + high * mask
        shine = shine * (1 - mask) + bright * mask
        if sheen:
            gloss = gloss * (1 - mask) + sheen * mask

    plate = np.clip(plates, 0, 1)
    put(rims, (118.0, 90.0, 42.0), 120, 2.5, 190)       # brass, proud of the board
    put(faces, (11.0, 11.0, 12.0), 70, 0.5, 220)        # a black face behind glass
    put(plate, (196.0, 190.0, 170.0), 45, 0.6)          # ivorine
    put(marks * plate, (20.0, 18.0, 16.0), 30, 0.6)     # the plates' letters
    put(marks * (1 - plate), (222.0, 218.0, 202.0), 70, 0.5, 220)
    put(hands, (228.0, 226.0, 215.0), 80, 0.5, 220)
    # the shine is a reflectance (carries the finish's old gain of 1.5)
    write_material(FOLDER, M, 'board', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims(1.5 * (8 / ((1 + 2 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, FINISH)
