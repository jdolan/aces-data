"""The Nieuport 17's liveries: see aclivery.py. Its two skins are plain aluminium dope, with no marking
(aircraft/nieuport-17/clean.py): every marking is a livery's, the default's too. The default wears `french`, a
plain machine of an escadrille: roundels on its wings, the blue, white and red rudder and a serial. The package's
own Italian machine, Francesco Baracca's with his black prancing horse, is `baracca`, and `italian` is its plain
sister."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
import marks

AIRCRAFT = 'nieuport-17'
SERIF = '/System/Library/Fonts/Supplemental/Times New Roman.ttf'
BOLD = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
HERE = os.path.dirname(os.path.abspath(__file__))
SHIPPED = os.path.join(HERE, '..', '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT)

BLUE, WHITE, RED = (35, 50, 120), (232, 230, 224), (198, 40, 40)
GREY = (182, 182, 180)                             # the wings' linen
GREEN = (9, 69, 30)                                # the default rudder's, in its texture


def heart_mask(w, h, S):
    """A heart's mask at S times (w, h): two round lobes and a point, in a unit box (y up)."""
    m = Image.new('L', (w * S, h * S), 0)
    d = ImageDraw.Draw(m)
    r = 0.265
    tip = np.array([0.5, 0.0])
    pts = [tip]
    for sgn in (-1, 1):
        c = np.array([0.5 + sgn * 0.235, 0.69])
        d.ellipse([(c[0] - r) * w * S, (1 - c[1] - r) * h * S, (c[0] + r) * w * S, (1 - c[1] + r) * h * S], fill=255)
        v = c - tip
        D = np.hypot(*v)
        ang = np.arccos(r / D)                       # the tangent point's angle at the circle's centre
        base = np.arctan2(-v[1], -v[0])
        t = c + r * np.array([np.cos(base + sgn * ang), np.sin(base + sgn * ang)])
        pts.append(t)
    pts.insert(2, np.array([0.5, 0.74]))
    d.polygon([(x * w * S, (1 - y) * h * S) for x, y in [pts[0], pts[1], pts[2], pts[3]]], fill=255)
    return m


def emblem_picture(w=720, h=800):
    """Nungesser's emblem: a black heart with a white border, and in it a coffin between two candles over a
    skull and crossed bones, all white."""
    from PIL import ImageFilter
    white, black = (240, 238, 232), (12, 12, 14)
    S = 4
    big = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    outer = heart_mask(w, h, S)
    inner = Image.fromarray(((ndimage.distance_transform_edt(np.asarray(outer) > 127) > 0.045 * w * S) * 255).astype(np.uint8))
    big.paste(white + (255,), mask=outer)
    big.paste(black + (255,), mask=inner)
    d = ImageDraw.Draw(big)

    shift = [0.0]                                                 # the group being drawn is lowered by this

    def P(pts):
        return [(x * w * S, (1 - y + shift[0]) * h * S) for x, y in pts]

    def poly(pts, fill):
        d.polygon(P(pts), fill=fill + (255,))

    def ellipse(cx, cy, rx, ry, fill):
        d.ellipse([(cx - rx) * w * S, (1 - cy - ry + shift[0]) * h * S, (cx + rx) * w * S, (1 - cy + ry + shift[0]) * h * S], fill=fill + (255,))

    def line(a, b, width, fill):
        (x0, y0), (x1, y1) = P([a, b])
        d.line([x0, y0, x1, y1], fill=fill + (255,), width=int(width * w * S))

    shift[0] = 0.035
    for sgn in (-1, 1):                                          # the candles, each in a flared stick
        cx = 0.5 + sgn * 0.29
        poly([(cx - 0.020, 0.52), (cx + 0.020, 0.52), (cx + 0.018, 0.80), (cx - 0.018, 0.80)], white)
        poly([(cx - 0.038, 0.45), (cx + 0.038, 0.45), (cx + 0.028, 0.49), (cx + 0.020, 0.52), (cx - 0.020, 0.52),
              (cx - 0.028, 0.49)], white)
        poly([(cx - 0.028, 0.49), (cx + 0.028, 0.49), (cx + 0.024, 0.475), (cx - 0.024, 0.475)], black)
        poly([(cx, 0.885), (cx + 0.026, 0.83), (cx + 0.014, 0.805), (cx - 0.014, 0.805), (cx - 0.026, 0.83)], white)
    # The coffin: a hexagonal lid with a black cross, in a thin black line inside its white edge.
    coffin = [(0.31, 0.705), (0.38, 0.79), (0.62, 0.79), (0.69, 0.705), (0.62, 0.62), (0.38, 0.62)]
    shift[0] = 0.05
    poly(coffin, white)
    cy = 0.705
    d.line(P([(0.5 + (x - 0.5) * 0.86, cy + (y - cy) * 0.78) for x, y in coffin + coffin[:1]]), fill=black + (255,),
           width=int(0.007 * w * S), joint='curve')
    poly([(0.491, 0.645), (0.509, 0.645), (0.509, 0.765), (0.491, 0.765)], black)
    poly([(0.45, 0.715), (0.55, 0.715), (0.55, 0.733), (0.45, 0.733)], black)
    shift[0] = 0.085
    # The crossed bones, each with a pair of knobs at its ends, then the skull over them.
    for a, b in (((0.405, 0.43), (0.595, 0.315)), ((0.405, 0.315), (0.595, 0.43))):
        line(a, b, 0.030, white)
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = np.hypot(dx, dy)
        for (ex, ey), away in ((a, -1), (b, 1)):
            for k in (-1, 1):
                ox, oy = -dy / n * 0.020 * k, dx / n * 0.020 * k
                ellipse(ex + ox + away * dx / n * 0.008, ey + oy + away * dy / n * 0.008, 0.021, 0.021, white)
    ellipse(0.5, 0.50, 0.121, 0.111, black)                         # a black edge about the skull
    poly([(0.42, 0.468), (0.58, 0.468), (0.562, 0.378), (0.438, 0.378)], black)
    ellipse(0.5, 0.50, 0.108, 0.098, white)                         # cranium
    poly([(0.43, 0.455), (0.57, 0.455), (0.553, 0.39), (0.447, 0.39)], white)      # jaw
    for ex in (0.458, 0.542):
        ellipse(ex, 0.51, 0.029, 0.032, black)
    poly([(0.5, 0.478), (0.487, 0.447), (0.513, 0.447)], black)
    for k in range(5):                                             # teeth
        x = 0.466 + 0.017 * k
        line((x, 0.39), (x, 0.43), 0.0042, black)
    line((0.44, 0.43), (0.56, 0.43), 0.0042, black)
    return big.resize((w, h), Image.LANCZOS)


EMBLEM = emblem_picture()


def emblem(P, N):
    """On each side of the fuselage, where the horse was, 0.50 m wide."""
    w = 0.50
    h = w * EMBLEM.height / EMBLEM.width
    return marks.side(EMBLEM, 0.16 - w / 2, 0.16 + w / 2, 0.19 - h / 2, 0.19 + h / 2, P, N)


def horse(P, N):
    """Baracca's black horse on each side, as the package's own skin paints it: its texels, soft at their edges."""
    source = os.path.expanduser(os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'nieuport-n17',
                                             'x', 'Nieuport XVII_12_0_4', 'objects', 'FUSO.png'))
    h, w = P['x'].shape
    lum = np.asarray(Image.open(source).convert('L'), np.float32) / 255
    k = lum.shape[0] / 2048
    dark = np.zeros(lum.shape, np.float32)
    for x0, y0, x1, y1 in ((940, 80, 1250, 460), (940, 680, 1250, 1060)):
        box = (slice(int(y0 * k), int(y1 * k)), slice(int(x0 * k), int(x1 * k)))
        dark[box] = np.clip((0.5 - lum[box]) / 0.25, 0, 1)
    cover = np.asarray(Image.fromarray((dark * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), np.float32) / 255
    return marks.colours((14, 14, 15), cover.shape), cover


BLACK = (40, 40, 44, 255)
POST, WIDTH = -1.98, 1.07                           # the rudder's post, and its chord


def rudder(post, aft):
    """The rudder in three stripes of equal width: `post` at its post, the dope's white between, `aft` behind."""
    def draw(P, N):
        back = (POST - P['x']) / WIDTH
        return marks.layers((marks.colours(post, back.shape), marks.cover((1 / 3 - back) * WIDTH)),
                            (marks.colours(aft, back.shape), marks.cover((back - 2 / 3) * WIDTH)))
    return draw


def serial(text, font=SERIF, width=0.29, up=0.875):
    """A serial on each side of the rudder's white stripe."""
    picture = marks.lettering(text, 400, font, colour=BLACK)
    middle = POST - WIDTH / 2
    h = width * picture.height / picture.width

    def draw(P, N):
        return marks.side(picture, middle - width / 2, middle + width / 2, up - h / 2, up + h / 2, P, N)
    return draw


def tips(P, N):
    """The Italian green and red under the upper wing's tips, outboard of 1.92 m: green to port."""
    out = np.abs(P['z']) - 1.92
    cover = np.where(N['y'] < -0.3, marks.cover(out), 0).astype(np.float32)
    colour = np.where((P['z'] > 0)[..., None], marks.colours(GREEN, out.shape), marks.colours((168, 42, 32), out.shape))
    return colour, cover


# a roundel's rings, from the outer one
FRENCH, BRITISH, ITALIAN = (RED, WHITE, BLUE), (BLUE, WHITE, RED), (RED, WHITE, (20, 110, 52))


def roundel(P, N, centres, radius, top, rings=FRENCH):
    d = np.full(P['x'].shape, 9.0, np.float32)
    for cx, cz in centres:
        d = np.minimum(d, np.hypot(P['x'] - cx, P['z'] - cz))
    facing = (N['y'] > 0.7) if top else (N['y'] < -0.7)
    items = [(marks.colours(rgb, d.shape), np.where(facing, marks.cover(radius * k - d), 0).astype(np.float32))
             for k, rgb in zip((1.0, 0.66, 0.33), rings)]
    return marks.layers(*items)


def upper_roundels(P, N):
    return roundel(P, N, [(1.69, 2.35), (1.69, -2.35)], 0.45, True)


def lower_roundels(P, N):
    return roundel(P, N, [(1.26, 2.2), (1.26, -2.2)], 0.32, False)


def rfc_upper_roundels(P, N):
    return roundel(P, N, [(1.69, 2.35), (1.69, -2.35)], 0.45, True, BRITISH)


def rfc_lower_roundels(P, N):
    return roundel(P, N, [(1.26, 2.2), (1.26, -2.2)], 0.32, False, BRITISH)


def roundel_picture(size=512):
    S = 4
    big = Image.new('RGBA', (size * S, size * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(big)
    for k, rgb in zip((1.0, 0.66, 0.33), BRITISH):
        r = size * S * k / 2
        d.ellipse([size * S / 2 - r, size * S / 2 - r, size * S / 2 + r, size * S / 2 + r], fill=rgb + (255,))
    return big.resize((size, size), Image.LANCZOS)


ROUNDEL = roundel_picture()


def fuselage_roundels(P, N):
    """On each side of the fuselage, behind the cockpit, 0.50 m across."""
    return marks.side(ROUNDEL, 0.0 - 0.25, 0.0 + 0.25, 0.19 - 0.25, 0.19 + 0.25, P, N)


def italian_upper_roundels(P, N):
    return roundel(P, N, [(1.69, 2.35), (1.69, -2.35)], 0.45, True, ITALIAN)


ABOUT = {
    'french': "A Nieuport 17 of a French escadrille de chasse, 1916: aluminium dope, roundels on the wings, the blue, "
              "white and red rudder and its serial.",
    'baracca': "Francesco Baracca's Nieuport 17 N2614 of the Italian 91a Squadriglia, 1917: the silver machine with "
               "his black prancing horse on each side, and the green, white and red rudder.",
    'italian': "A Nieuport 17 of an Italian squadriglia, 1917: aluminium dope, cockades on the upper wing, green and "
               "red under its tips, and the green, white and red rudder.",
    'nungesser': "Charles Nungesser's Nieuport 17 N1895 of the French escadrille N65, 1916: the silver machine with "
                 "the black heart, skull, coffin and candles on each side, and the French roundels and rudder.",
    'rfc': "A Nieuport 17 of No. 60 Squadron, Royal Flying Corps, A213, September 1916: the French silver dope, "
           "British roundels on the wings and fuselage, and the striped rudder with its serial.",
    'rfc2': "A Nieuport 17 of No. 60 Squadron, Royal Flying Corps, A6718, early 1917: the French silver dope, "
            "British roundels on the wings and fuselage, and the striped rudder with its serial.",
}

DEFAULT_LIVERY = 'french'

FRENCH_WINGS = [dict(op='draw', draw=upper_roundels, parts=r'^upper wing$'),
                dict(op='draw', draw=lower_roundels, parts=r'^lower wing$')]
BRITISH_WINGS = [dict(op='draw', draw=rfc_upper_roundels, parts=r'^upper wing$'),
                 dict(op='draw', draw=rfc_lower_roundels, parts=r'^lower wing$')]
ITALIAN_GREEN = (20, 110, 52)


def british(number):
    return {
        'fuso': [
            dict(op='draw', draw=rudder(BLUE, RED), parts=r'^rudder$'),
            dict(op='draw', draw=serial(number, BOLD, up=0.93), parts=r'^rudder$'),
            dict(op='draw', draw=fuselage_roundels, parts=r'^fuselage$'),
        ],
        'ali': BRITISH_WINGS,
    }


LIVERIES = {
    'french': {
        'fuso': [
            dict(op='draw', draw=rudder(BLUE, RED), parts=r'^rudder$'),
            dict(op='draw', draw=serial('N 1831'), parts=r'^rudder$'),
        ],
        'ali': FRENCH_WINGS,
    },
    'baracca': {
        'fuso': [
            dict(op='draw', draw=horse, parts=r'^fuselage$'),
            dict(op='draw', draw=rudder(ITALIAN_GREEN, RED), parts=r'^rudder$'),
            dict(op='draw', draw=serial('N 2614'), parts=r'^rudder$'),
        ],
        'ali': [dict(op='draw', draw=tips, parts=r'^upper wing$')],
    },
    'italian': {
        'fuso': [
            dict(op='draw', draw=rudder(ITALIAN_GREEN, RED), parts=r'^rudder$'),
            dict(op='draw', draw=serial('N 3127'), parts=r'^rudder$'),
        ],
        'ali': [dict(op='draw', draw=tips, parts=r'^upper wing$'),
                dict(op='draw', draw=italian_upper_roundels, parts=r'^upper wing$')],
    },
    'nungesser': {
        'fuso': [
            dict(op='draw', draw=emblem, parts=r'^fuselage$'),
            dict(op='draw', draw=rudder(BLUE, RED), parts=r'^rudder$'),
            dict(op='draw', draw=serial('N 1895'), parts=r'^rudder$'),
        ],
        'ali': FRENCH_WINGS,
    },
    'rfc': british('A213'),
    'rfc2': british('A6718'),
}

# Each skin's padding takes its neighbours' paint, so that the rudder's rim and a part's edge show no ring of dope.
for _livery in LIVERIES.values():
    for _skin in _livery:
        _livery[_skin] = _livery[_skin] + [dict(op='bleed', radius=16)]
