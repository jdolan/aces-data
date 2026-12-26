#!/usr/bin/env python3
"""fittings.py : the Sopwith Triplane's instrument board, with dials that a pilot can read.

The conversion's board is a sheet of plywood from a photograph, with a pressure pump, two switches and a lamp on it and
not one dial: an empty brass ring marks where one was. This moves the board's faces off the cockpit's sheet onto a
picture of their own, flat, and draws that picture: varnished plywood, a tachometer, an air speed indicator in knots,
an altimeter, the air pressure gauge inside the model's own ring, and the switches' plates.

    python3 scripts/aces/aircraft/sopwith-triplane/fittings.py

Run it again and nothing changes. finishes.py runs it.
"""

import math, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'aces')]
import rewood
from acmaps import noise, write_material
from PIL import Image, ImageDraw, ImageFont

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'sopwith-triplane'))
M = 'aircraft/sopwith-triplane/'
LETTERS = os.path.join(FOLDER, '..', '..', '..', 'ui', 'fonts', 'LibreFranklin-SemiBold.ttf')    # aces-data's own
PLY = (0.17, 0.375, 1.0, 0.765)             # the cockpit's sheet: the plywood that the board samples
DEPTH = (1.37, 1.41)                        # the board stands here, in metres from the model's middle
LEFT, WIDE = 0.28, 0.64                     # the pilot's left edge of the picture, and its width, in metres
FOOT, TALL = 0.12, 0.32
SIZE = (2048, 1024)
# the dials: name, the pilot's left to right and up in metres, radius
TACHOMETER = (0.112, 0.287, 0.04)        # clear of the gun's wooden handle, which hangs before the board's right
AIR_SPEED = (0.2, 0.213, 0.042)
ALTIMETER = (-0.168, 0.28, 0.035)
PRESSURE = (-0.1425, 0.2045, 0.0185)        # inside the model's own brass ring
DEEP_RED, GLASS_BLUE = (105.0, 24.0, 20.0), (44.0, 62.0, 98.0)
SWITCHES = ((0.025, 0.277, 'LEADING', 'MAGNETO'), (0.025, 0.232, 'TRAILING', 'MAGNETO'))


def board(path):
    """The board's faces off the cockpit's sheet, flat on the board's picture; how many moved."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    material, fresh, faces, gone = None, [], [], set()
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + 'cockpit':
            corners = [c.split('/') for c in line.split()[1:]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            p = v[[int(c[0]) - 1 for c in corners]]
            if not (uv[:, 0].min() > PLY[0] and uv[:, 1].min() > PLY[1] and uv[:, 0].max() <= PLY[2]
                    and uv[:, 1].max() < PLY[3] and p[:, 0].min() > DEPTH[0] and p[:, 0].max() < DEPTH[1]):
                continue
            for c, at in zip(corners, p):
                fresh.append('vt %.5f %.5f' % (min(max((LEFT - at[2]) / WIDE, 0.002), 0.998),
                                               min(max((at[1] - FOOT) / TALL, 0.002), 0.998)))
                c[1] = str(len(vt) + len(fresh))
            faces.append('f ' + ' '.join('/'.join(c) for c in corners))
            gone.add(k)
    if not faces:
        return 0
    kept = [l for k, l in enumerate(body) if k not in gone]
    kept = [l for i, l in enumerate(kept)
            if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
    while kept and not kept[-1]:
        kept.pop()
    rewood.write_obj(path, kept, rest, len(vt), fresh, {M + 'board': faces})
    return len(faces)


def paint():
    """Varnished plywood, the dials white on black behind glass in brass rims, and the switches' plates."""
    w, h = SIZE
    s = 2                                               # drawn at twice the size, then halved
    scale = w / WIDE * s                                # texels to the metre, as drawn
    at = lambda x, y: ((LEFT - x) * scale, (FOOT + TALL - y) * scale)
    marks = Image.new('L', (w * s, h * s), 0)           # the dials' and plates' white
    faces = Image.new('L', (w * s, h * s), 0)           # where a dial's black face is
    rims = Image.new('L', (w * s, h * s), 0)            # brass
    plates = Image.new('L', (w * s, h * s), 0)          # the plates' ivory, their letters black
    hands = Image.new('L', (w * s, h * s), 0)
    font = lambda metres: ImageFont.truetype(LETTERS, max(8, int(metres * scale)))

    def dial(place, low, high, step, minor, name, unit, value, sweep=270, divide=1, rim=True, every=None):
        (cx, cy), r = at(place[0], place[1]), place[2] * scale
        if rim:
            ImageDraw.Draw(rims).ellipse((cx - 1.13 * r, cy - 1.13 * r, cx + 1.13 * r, cy + 1.13 * r), fill=255)
        ImageDraw.Draw(faces).ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
        d = ImageDraw.Draw(marks)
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
        n = ImageDraw.Draw(hands)
        tip, tail, half = 0.74 * r, 0.2 * r, 0.05 * r
        n.polygon([(cx + tip * math.cos(a), cy - tip * math.sin(a)),
                   (cx + half * math.sin(a), cy + half * math.cos(a)),
                   (cx - tail * math.cos(a), cy + tail * math.sin(a)),
                   (cx - half * math.sin(a), cy - half * math.cos(a))], fill=255)
        n.ellipse((cx - 0.08 * r, cy - 0.08 * r, cx + 0.08 * r, cy + 0.08 * r), fill=255)

    dial(TACHOMETER, 200, 1600, 200, 50, 'REVS PER MIN', 'x 100', 1150, divide=100)
    dial(AIR_SPEED, 20, 140, 10, 5, 'AIR SPEED', 'KNOTS', 85, every=20)
    dial(ALTIMETER, 0, 20, 2, 1, 'HEIGHT', '1000 FT', 3, sweep=360)
    dial(PRESSURE, 0, 5, 1, 0.5, '', 'LBS', 2.5, rim=False)
    d = ImageDraw.Draw(plates)
    ink = ImageDraw.Draw(marks)
    for x, y, first, second in SWITCHES:                # each switch's plate, at the pilot's right of it
        (cx, cy), (half, tall) = at(x - 0.052, y), (0.025 * scale, 0.011 * scale)
        d.rectangle((cx - half, cy - tall, cx + half, cy + tall), fill=255)
        ink.text((cx, cy - 0.42 * tall), first, font=font(0.0085), fill=255, anchor='mm')
        ink.text((cx, cy + 0.42 * tall), second, font=font(0.0085), fill=255, anchor='mm')
    get = lambda im: np.asarray(im.resize((w, h), Image.LANCZOS), dtype=np.float32) / 255
    marks, faces, rims, plates, hands = get(marks), get(faces), get(rims), get(plates), get(hands)

    grain = noise((h, w), (1.2, 60), 1701)              # plywood: its grain across the cockpit
    fine = noise((h, w), (0.7, 12), 1702)
    broad = noise((h, w), (30, 120), 1703)
    figure = np.sin((np.mgrid[0:h, 0:w][0] / h * 26 + 1.2 * grain + 0.7 * broad) * 2 * np.pi)
    tone = 1 + 0.06 * figure + 0.07 * grain + 0.035 * fine + 0.06 * broad
    colour = np.array((112.0, 74.0, 34.0)) * tone[..., None]
    height = 0.18 * figure + 0.18 * grain
    shine = 38 * (1 + 0.06 * grain)
    gloss = np.full((h, w), 130.0)

    def lay(mask, rgb, bright, high, sheen=None):
        nonlocal colour, height, shine, gloss
        m = mask[..., None]
        colour = colour * (1 - m) + np.array(rgb, float) * m
        height = height * (1 - mask) + high * mask
        shine = shine * (1 - mask) + bright * mask
        if sheen:
            gloss = gloss * (1 - mask) + sheen * mask

    plate = np.clip(plates, 0, 1)
    lay(rims, (118.0, 90.0, 42.0), 120, 2.5, 190)       # brass, proud of the board
    lay(faces, (11.0, 11.0, 12.0), 70, 0.5, 220)        # a black face behind glass
    lay(plate, (196.0, 190.0, 170.0), 45, 0.6)          # ivorine
    on_plate = marks * plate
    lay(on_plate, (20.0, 18.0, 16.0), 30, 0.6)          # the plates' letters
    lay(marks * (1 - plate), (222.0, 218.0, 202.0), 70, 0.5, 220)
    lay(hands, (228.0, 226.0, 215.0), 80, 0.5, 220)
    write_material(FOLDER, M, 'board', colour, height, np.dstack((shine,) * 3), gloss, (1.0, 1.5, 2.0))


def tubes():
    """The hand pump at the pilot's right wore the palette's pure red, like a toy, and the sight glass on the board its
    pure blue: the red is an aged, deep one, the blue a dull glass blue. Their swatches alone are repainted, each texel
    keeping its light and dark; a picture with no such texel left is not written."""
    done = 0
    for file in ('pump.jpg', 'sight.jpg', 'sightglass_glass.png'):
        path = os.path.join(FOLDER, file)
        im = Image.open(path)
        a = np.asarray(im.convert('RGBA'), dtype=np.float32).copy()
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        red = (r > 150) & (g < 90) & (b < 90)
        blue = (b > 150) & (r < 140) & (g < 140)
        if red.mean() + blue.mean() < 0.005:                # a repainted swatch's edge keeps a few such texels
            continue
        a[red, :3] = np.array(DEEP_RED) * (r[red] / 235.0)[:, None]
        a[blue, :3] = np.array(GLASS_BLUE) * (b[blue] / 254.0)[:, None]
        out = Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8))
        (out if im.mode == 'RGBA' else out.convert('RGB')).save(path, quality=92)
        done += 1
    return done


def main():
    tubes()
    moved = board(os.path.join(FOLDER, 'sopwith-triplane.obj'))
    paint()
    cfg = os.path.join(FOLDER, 'model.cfg')             # the board is of the cockpit, as the sheet it left is
    text = open(cfg).read()
    if '"face" "board"' not in text:
        open(cfg, 'w').write(text.replace('"face" "cockpit"\n', '"face" "board"\n"face" "cockpit"\n'))
    return moved


if __name__ == '__main__':
    print('%d faces to the board' % main())
