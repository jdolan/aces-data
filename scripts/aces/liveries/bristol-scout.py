"""The Bristol Scout's liveries: see aclivery.py. The default is the model's own paint, the clean skin: A1789 in clear
doped linen, its cowl and forward panels bare aluminium. Its other is FlightGear's, painted whole by its author on the
model's layout, a fuselage (bristol1) and a wing (bristol2) texture, 2048 texels square as it comes, laid over the clean
skin, and acdetail.py wears it as it wears the default."""
import os
import numpy as np

AIRCRAFT = 'bristol-scout'
LIVERIES_DIR = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'bristol-scout', 'dl',
                            'Bristol-Scout', 'Models', 'Liveries')


# The fuselage's with its aluminium panels painted afresh, as the default's are, by aircraft/bristol-scout/panels.py.
WORK = os.path.join(os.environ.get('ACES_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                                                              '..', 'build', 'aircraft')), 'bristol-scout.work')


def whole(fuse, wings):
    """A livery of FlightGear's fuselage and wing textures, by their names in its Liveries."""
    return {'bristol1': [dict(op='image', image=os.path.join(WORK, fuse + '.png'))],
            'bristol2': [dict(op='image', image=os.path.join(LIVERIES_DIR, wings + '.png'))]}


ABOUT, LIVERIES = {}, {}

ABOUT['khaki'] = ("A1789 as the RFC finished its aircraft from 1916, FlightGear's 'late' livery: khaki-green PC10 dope over "
                  "the fuselage's linen and the wings' and tailplane's upper surfaces, clear doped linen beneath.")
LIVERIES['khaki'] = whole('Bristol1_late', 'Bristol2_late')


# 1264, over the clean skin (2048 texels square), whose own markings are A1789's: a roundel and a serial on each side
# of the fuselage, a roundel on each upper wing's top and each lower wing's underside, and the rudder's stripes, blue
# foremost, which 1264 has too. A place below is a texel of the clean skin (column, row).
ARIAL = '/System/Library/Fonts/Supplemental/Arial.ttf'
RED, WHITE, BLUE, BLACK = (200, 44, 36), (240, 237, 228), (38, 52, 120), (26, 24, 24)
SKIN_BLUE = (62, 76, 140)                                           # the clean skin's roundels' ring
SKIN_LINEN, PALE_LINEN = (215, 204, 164), (236, 228, 205)           # the clean skin's linen, and 1264's (scout-b)
LINEN = 0.88                                                        # 1264's linen's brightness, for a marking's shading
# 1264's linen is near white with a faint cream, above and below alike: the clean skin's yellower linen made so,
# with its weave, tapes and stains kept as light and dark. The hue is held close, so that the wood is not taken.
PALE = dict(op='recolour', to=PALE_LINEN, tol=12, **{'from': SKIN_LINEN})

# Each side of the fuselage: the roundel's centre and radius, the serial's box, where clean linen lies beside each
# (texels away), and how many rows the lower longeron climbs over that way, so that the roundel's lower half is
# painted out with linen and not with what lies under the fuselage. The left side's nose is to the left of the
# skin, the right side's to the right.
SIDES = [dict(roundel=(953, 466, 98), clean=190, climb=-17, serial=(1412, 388, 1568, 450), linen=-170, hoist=-1),
         dict(roundel=(1089, 725, 98), clean=-190, climb=-27, serial=(486, 650, 638, 712), linen=170, hoist=1)]
FLAG = (232, 140)                                                   # the Union flag's size, 5 to 3
WING_ROUNDELS = [(443, 199), (1595, 199), (443, 1418), (1595, 1418)]
WING_RADIUS, WING_CENTRE = 186, 50                                  # the whole roundel's, and its red centre's


def stamp(paint):
    """A draw step's function of a marking painted flat on the skin's own layout: `paint` draws on an RGBA image
    of the skin's size (Pillow's), and what it leaves opaque is the marking."""
    def draw(P, N):
        from PIL import Image
        h, w = np.shape(P['x'])
        canvas = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        paint(canvas)
        a = np.asarray(canvas, np.float32) / 255
        return a[..., :3], a[..., 3]
    return draw


def union_flag(cx, cy, hoist):
    """The Union flag about a texel, its hoist toward lesser columns (-1) or greater (1): toward the nose, on each
    side, so that the broad white of St Andrew's cross is uppermost at the hoist."""
    def paint(canvas):
        from PIL import Image, ImageDraw
        k = 4                                                       # drawn large and reduced, for smooth edges
        w, h = FLAG[0] * k, FLAG[1] * k
        flag = Image.new('RGBA', (w, h), BLUE + (255,))
        d = ImageDraw.Draw(flag)
        c = np.array([w / 2, h / 2])
        for corner in ((0, 0), (w, 0), (w, h), (0, h)):
            arm = (np.array(corner) - c) * 1.2
            d.line([tuple(c - arm * 0.01), tuple(c + arm)], fill=WHITE + (255,), width=h // 5)
        for corner in ((0, 0), (w, 0), (w, h), (0, h)):
            arm = (np.array(corner) - c) * 1.2
            n = np.array([arm[1], -arm[0]]) / np.hypot(*arm) * h / 15       # St Patrick's, counterchanged
            d.polygon([tuple(c), tuple(c + arm), tuple(c + arm + n), tuple(c + n)], fill=RED + (255,))
        d.rectangle([0, h / 2 - h / 6, w, h / 2 + h / 6], fill=WHITE + (255,))
        d.rectangle([w / 2 - h / 6, 0, w / 2 + h / 6, h], fill=WHITE + (255,))
        d.rectangle([0, h / 2 - h / 10, w, h / 2 + h / 10], fill=RED + (255,))
        d.rectangle([w / 2 - h / 10, 0, w / 2 + h / 10, h], fill=RED + (255,))
        flag = flag.resize(FLAG, Image.LANCZOS)
        if hoist > 0:
            flag = flag.transpose(Image.FLIP_LEFT_RIGHT)
        canvas.paste(flag, (int(cx - FLAG[0] / 2), int(cy - FLAG[1] / 2)))
    return stamp(paint)


def serial(box, text='1264', cap=30, gap=7):
    """The serial in thin black numerals, spaced apart, in the middle of a box of the skin."""
    def paint(canvas):
        from PIL import ImageDraw, ImageFont
        font = next(f for f in (ImageFont.truetype(ARIAL, s) for s in range(120, 8, -1))
                    if f.getbbox('1')[3] - f.getbbox('1')[1] <= cap)
        d = ImageDraw.Draw(canvas)
        width = sum(font.getlength(ch) for ch in text) + gap * (len(text) - 1)
        x, base = (box[0] + box[2] - width) / 2, (box[1] + box[3] + cap) / 2
        for ch in text:
            d.text((x, base), ch, font=font, fill=BLACK + (255,), anchor='ls')
            x += font.getlength(ch) + gap
    return stamp(paint)


def disc(cx, cy, r, rows=None):
    """The texels of a disc, or of its rows above (-1) or below (1) its centre."""
    return lambda X, Y: (np.hypot(X - cx, Y - cy) <= r) & ((Y - cy) * (rows or 0) >= 0)


def box(x0, y0, x1, y1):
    return lambda X, Y: (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)


def fuselage_1264():
    steps = [PALE]
    for side in SIDES:
        cx, cy, r = side['roundel']
        # A1789's roundel and serial painted out with the clean linen beside them, then 1264's flag and serial.
        steps += [dict(op='patch', texels=disc(cx, cy, r, -1), offset=(side['clean'], 0)),
                  dict(op='patch', texels=disc(cx, cy, r, 1), offset=(side['clean'], side['climb'])),
                  dict(op='patch', texels=box(*side['serial']), offset=(side['linen'], 0)),
                  dict(op='draw', draw=union_flag(cx, cy, side['hoist']), shade=LINEN, contrast=0.6),
                  dict(op='draw', draw=serial(side['serial']))]
    return steps


def wings_1264():
    """The wings' roundels in the RNAS's first form, a red ring about a white centre: the clean skin's blue ring
    made red, which keeps the linen's weave and the rib tapes under it, and its red centre painted out with the
    white about it."""
    steps = [PALE]
    for cx, cy in WING_ROUNDELS:
        steps += [dict(op='recolour', texels=disc(cx, cy, WING_RADIUS), **{'from': SKIN_BLUE}, to=RED, tol=40),
                  dict(op='erase', texels=disc(cx, cy, WING_CENTRE), grain=True)]
    return steps


ABOUT['1264'] = ("Scout C 1264 of No. 2 Wing RNAS, Flight Sub-Lieutenant F. D. H. Bremner's in the Aegean, 1916, as "
                 "his grandsons' flying reproduction (G-FDHB) first wore it: clear doped linen, a Union flag on each "
                 "side, the RNAS's red rings on the wings, the rudder blue foremost.")
# After the photographs 1264-unionflag-2015 (the flag, its place and size, the rudder), 1264-a and 1264-e (the serial,
# its place and hand, the wings' roundels' places) and scout-b, in aces-sources/photos/bristol-scout.
LIVERIES['1264'] = {'bristol1': fuselage_1264(), 'bristol2': wings_1264()}


# The rudder's two halves on the skin (left, right): the box that the serial is written in, across the white and into
# the red aft of it, as the photograph of 1611 has it: the white forward of the dark, the serial large and black
RUDDERS = [(45, 1250, 225, 1400), (440, 1250, 620, 1400)]


def fuselage_hawker():
    """A1789's own finish, its serial painted out with the linen beside it and none written in its place: 1611's is on
    its rudder, not its fuselage, in the photograph; and the serial large and black across the rudder."""
    steps = []
    for side in SIDES:
        steps.append(dict(op='patch', texels=box(*side['serial']), offset=(side['linen'], 0)))
    for r in RUDDERS:
        steps.append(dict(op='draw', draw=serial(r, '1611', cap=60, gap=2)))
    return steps


ABOUT['hawker'] = ("Scout C 1611 of No. 6 Squadron RFC, Major Lanoe Hawker's, in which he won the Victoria Cross on 25 "
                   "July 1915: the standard finish, clear doped linen, a roundel on each side, and 1611 large and black "
                   "across the rudder, where the photograph has it, and not on the fuselage.")
# After the photograph of 1611 in Hawker's squadron's aerodrome (aces-sources/bristol-scout-1611/1611.jpg, public
# domain): the roundel behind the cockpit, no serial on the fuselage, the serial large and black across the rudder, over
# its white and into the dark behind. The cowl and the panels behind it are dark in the photograph; the default's are
# bare aluminium, which is kept.
LIVERIES['hawker'] = {'bristol1': fuselage_hawker()}
