"""The Fokker D.VII's liveries: see aclivery.py. Its maps are hand-made and it has no surfaces recipe,
so its steps name places, not parts, and each livery keeps the default's specular maps. Every livery,
the default too, is painted from the model's own diffuse maps (SOURCES), its scheme as the model came:
a blue nose, a black and white checked fuselage and tail and lozenge wings, with Mimmi. across the upper
wing. That scheme is the livery `mimmi`; the default (DEFAULT) is a factory D.VII in lozenge all over.

hull.jpg (2048 px) holds the fuselage as four long checked strips (its left and right sides, top and
bottom, from 1.75 m forward of the origin to the tail), the metal nose panels in navy, the fin (checked)
and the two sides of the rudder (white with the cross). wings.jpg holds the upper wing's top (y 1600 to
2010) and underside (y 1190 to 1560) as planforms, 242 texels a metre, the lower wings and ailerons, and
in its corners the tailplane's and elevators' checks. floaters.jpg holds the struts, legs, wheels,
axle wing and propeller, navy but for the wood. A livery repaints the checks and the navy by place, and
draws its markings as functions of each texel's place on the model (x toward the nose, y up, z toward
the left wing, in metres). No part's top shares texels with its underside."""
import math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
import marks, emblems

AIRCRAFT = 'fokker-d7'
# The model's diffuse maps as converted (see the model notes), which every livery repaints.
SOURCES = 'src/aces/models/aircraft/fokker-d7'
SOURCE_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', SOURCES))
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
HAND = '/System/Library/Fonts/Noteworthy.ttc'          # Noteworthy Bold (index 1): a brush hand

WHITE = (236, 235, 230)
BLACK = (30, 30, 32)
NAVY = (17, 51, 88)                     # the hull's and floaters' blue
CHECK_WHITE, CHECK_BLACK = (200, 200, 200), (30, 30, 30)


# ---------------------------------------------------------------------------------------------------
# Places

def rects(*boxes):
    """A test of a texel's column and row: inside any of the boxes (x0, y0, x1, y1)."""
    def test(X, Y):
        m = np.zeros(X.shape, bool)
        for x0, y0, x1, y1 in boxes:
            m |= (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
        return m
    return test


# hull.jpg: the rudder's two sides and the fin's, as their texels lie (with some of their neighbours').
RUDDER = rects((870, 180, 1310, 445), (1535, 1440, 1800, 1880))
FIN_TEXELS = rects((80, 100, 500, 270), (1155, 1625, 1320, 2040))


def not_tail(X, Y):
    return ~RUDDER(X, Y) & ~FIN_TEXELS(X, Y)


def body(P, N):
    """The fuselage's checked strips: its sides, top and bottom from the tail to the nose panels."""
    return (P['x'] > -2.95) & (P['x'] < 1.75)


def fin(P, N):
    """The fixed fin, ahead of the rudder's hinge and above the fuselage."""
    return (P['x'] > -2.87) & (P['x'] < -2.0) & (P['y'] > 0.5) & (P['y'] < 0.98) & (np.abs(N['z']) > 0.7)


def nose_to(x0):
    """The nose from `x0` forward, a straight line across the fuselage."""
    return lambda P, N: P['x'] > x0


def sides(P, N):
    return np.abs(N['z']) > 0.7


# wings.jpg: the tailplane's and elevators' checks, in its corners (2048 px).
def tail_corners(X, Y):
    return ((X < 760) & (Y < 520)) | ((X > 1340) & (Y < 1200)) | ((X < 420) & (Y > 1500) & (Y < 1680))


def tail(P, N):
    return (P['x'] < -1.5) & (P['y'] > 0.3) & (P['y'] < 0.75)


def upper_wing(P, N):
    """The upper wing and its ailerons, top and underside."""
    return P['y'] > 1.0


def upper_wing_top(P, N):
    return (P['y'] > 1.0) & (N['y'] > -0.75)           # its top and its edges, not its underside


def at_hub(P, N):
    """The propeller's and hub's texels, whose OBJs are about their own origin: a livery leaves them."""
    return (np.abs(P['x']) < 0.13) & (np.abs(P['y']) < 1.4) & (np.abs(P['z']) < 0.1)


# floaters.jpg, by place
def interplane(P, N):
    return (np.abs(P['z']) > 1.5) & (P['y'] > -0.45)


def cabane(P, N):
    return (np.abs(P['z']) < 1.0) & (P['y'] > 0.2) & (P['x'] > 0.4) & ~at_hub(P, N)


def legs(P, N):
    return (P['y'] < -0.25) & (P['y'] > -0.98) & (np.abs(P['z']) < 0.75) & (P['x'] > 1.0)


def wheels(P, N):
    return (P['y'] < -0.6) & (np.abs(P['z']) > 0.86)          # the covers and tyres, 0.9 to 1.0 m out


def axle_wing(P, N):
    return (P['y'] < -0.9) & (np.abs(P['z']) <= 0.86)


# ---------------------------------------------------------------------------------------------------
# Steps

def checks(to, where=None, contrast=0.15):
    """The fuselage's checks and the tail's repainted one colour, keeping their light and dark (each check
    against its own paint, so that none shows through). The black checks' grime is a large share of their
    little light, so they keep a third of the contrast, or they show as darker squares. `where` limits the
    fuselage's."""
    w = where or body
    pairs = ((CHECK_WHITE, contrast), (CHECK_BLACK, contrast / 3))
    return {'hull': [dict(op='recolour', **{'from': c}, to=to, contrast=k, where=w, texels=not_tail) for c, k in pairs],
            'wings': [dict(op='recolour', **{'from': c}, to=to, contrast=k, texels=tail_corners) for c, k in pairs]}


def fuselage(colour, nose=None, nose_at=None, fin_colour=None, tail_colour=None, rudder_cross=True):
    """The hull and the tail repainted: the checks and the navy `colour`, the nose `nose` where `nose_at`,
    the fin `fin_colour` (or `colour`) and the tailplane and elevators `tail_colour` (or `colour`), and the
    rudder's cross moved clear of the fin (RUDDER_CROSS) unless `rudder_cross` is False."""
    out = merged({'hull': [dict(op='recolour', **{'from': NAVY}, to=colour, contrast=0.8)]},
                 checks(colour))
    if tail_colour:
        out['wings'] = checks(tail_colour)['wings']
    if nose:
        out['hull'] += [dict(op='recolour', **{'from': c}, to=nose, contrast=k, where=nose_at)
                        for c, k in ((NAVY, 0.8), (CHECK_WHITE, 0.15), (CHECK_BLACK, 0.05))]
    # the fin's checks, serial and navy alike
    out['hull'].append(dict(op='fill', to=fin_colour or colour, contrast=0.1, where=fin, texels=FIN_TEXELS))
    if rudder_cross:
        out['hull'] += RUDDER_CROSS['hull']
    return out


def struts(rest, contrast=0.6, **parts):
    """The floaters' navy `rest`, and each part named (interplane, cabane, legs, wheels, axle_wing) its own."""
    tests = {'interplane': interplane, 'cabane': cabane, 'legs': legs, 'wheels': wheels, 'axle_wing': axle_wing}
    s = [dict(op='recolour', **{'from': NAVY}, to=rest, contrast=contrast, where=lambda P, N: ~at_hub(P, N))]
    for name, colour in parts.items():
        s.append(dict(op='recolour', **{'from': NAVY}, to=colour, contrast=contrast, where=tests[name]))
    return {'floaters': s}


def mimmi(rgb):
    """The texels of the default's Mimmi!, the light letters across the upper wing's top, with a margin."""
    h, w = rgb.shape[:2]
    Y, X = np.mgrid[0:h, 0:w]
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    sat = rgb.max(-1) - rgb.min(-1)
    m = (X > 600) & (X < 1500) & (Y > 1650) & (Y < 1965) & (lum > 0.42) & (sat < 0.14)
    m = ndimage.binary_opening(m)
    lab, n = ndimage.label(m)
    keep = np.bincount(lab.ravel(), minlength=n + 1) > 150
    keep[0] = False
    return ndimage.binary_dilation(keep[lab], iterations=6)


# The lozenge of the upper wing's underside is lighter than its top's by these.
LOZENGE_GAIN = (0.85, 0.905, 0.905)

# Mimmi! painted out with the lozenge of the same span on the upper wing's underside (33 texels along, as the
# underside's planform lies, 445 up), darkened to the top's: the ribs printed in the paint line up.
NO_MIMMI = {'wings': [dict(op='patch', select=mimmi, offset=(33, -445), gain=LOZENGE_GAIN, dark=0.0, feather=2)]}


def lozenge_tail():
    """The tailplane and elevators in lozenge, from the upper wing's underside (its clean rows, y 1195 to 1510), a band
    of 300 rows at a time; their tops darkened to the upper surfaces'."""
    steps = []
    for x0, x1, y0, y1, dy in ((0, 760, 0, 300, 1200), (0, 760, 300, 520, 900), (1340, 2048, 0, 300, 1200),
                               (1340, 2048, 300, 600, 900), (1340, 2048, 600, 900, 600),
                               (1340, 2048, 900, 1200, 300), (0, 420, 1500, 1680, -300)):
        for top in (True, False):
            steps.append(dict(op='patch', texels=rects((x0, y0, x1, y1)), offset=(0, dy), dark=0.0, feather=1,
                              where=(lambda P, N: tail(P, N) & (N['y'] > 0)) if top else
                                    (lambda P, N: tail(P, N) & (N['y'] <= 0)),
                              **({'gain': LOZENGE_GAIN} if top else {})))
    return {'wings': steps}


def old_rudder_cross(rgb):
    """The default's cross on each side of the rudder (hull.jpg), with a margin."""
    h, w = rgb.shape[:2]
    Y, X = np.mgrid[0:h, 0:w]
    box = rects((935, 250, 1096, 378), (1601, 1494, 1730, 1684))(X, Y)
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    return ndimage.binary_dilation(box & (lum < 0.4) & (rgb.max(-1) - rgb.min(-1) < 0.15), iterations=3)


def rudder(P, N):
    """The rudder's sides, from below the tailplane to its horn above the fin (forward to x -2.60)."""
    return (P['x'] < -2.55) & (np.abs(N['z']) > 0.7)


# The default's rudder cross is centred 8 cm aft of the hinge, so that its forward arm runs into the fin's
# trailing edge and is cut there, 0.12 m long against the aft arm's 0.20: the rudder's leading edge (x -2.829)
# lies 3.5 cm inside the fin's trailing edge (x -2.864), and the fin rises to 0.94 m, above the cross's arm. The
# profiles have it whole on the rudder, clear of the fin. Every livery that keeps a cross on the rudder paints it
# out and draws it again aft (fuselage() adds these steps), 0.38 m across with arms a fifth of that, its forward
# arm ending 2 cm aft of the fin's trailing edge and its aft arm 7 cm short of the rudder's, at the old one's
# height. The Dutch disc takes the same place.
RUDDER_AT = (-3.085, 0.83)
RUDDER_CROSS = {'hull': [dict(op='erase', select=old_rudder_cross, texels=RUDDER, grain=True),
                         dict(op='draw', draw=lambda P, N: balkenkreuz(*RUDDER_AT, 0.38, P, N, border=0.0),
                              where=rudder, texels=RUDDER)]}


def bleed(*skins):
    """The padding about each part takes its edge's new paint, for the mipmaps."""
    return {s: [dict(op='bleed', radius=16)] for s in skins}


def merged(*recipes):
    out = {}
    for r in recipes:
        for skin, steps in r.items():
            out.setdefault(skin, []).extend(steps)
    return out


# ---------------------------------------------------------------------------------------------------
# Markings

def balkenkreuz(cx, cy, size, P, N, border=0.03, colour=BLACK, edge=WHITE):
    """The 1918 cross on the fuselage's sides, `size` metres across with arms a fifth of it wide, in a white
    border, centred on (cx, cy)."""
    dx, dy = np.abs(P['x'] - cx), np.abs(P['y'] - cy)
    half, arm = size / 2, size / 10

    def inside(grow):
        a = np.minimum(half + grow - dx, arm + grow - dy)
        b = np.minimum(arm + grow - dx, half + grow - dy)
        return np.maximum(a, b)
    ok = sides(P, N)
    return marks.layers((marks.colours(edge, P['x'].shape), np.where(ok, marks.cover(inside(border)), 0)),
                        (marks.colours(colour, P['x'].shape), np.where(ok, marks.cover(inside(0.0)), 0)))


def hand_lo(h=600):
    """Lo!, as Udet's was brushed: a tall L whose foot runs under a small o, and a tall !; white, our own strokes."""
    c = emblems.Canvas(int(h * 1.3), h)
    W, s = (240, 239, 234), h * 0.14
    c.line([(h * 0.17, h * 0.05), (h * 0.15, h * 0.60), (h * 0.17, h * 0.88)], s, W)      # the L's stem
    c.line([(h * 0.17, h * 0.88), (h * 0.50, h * 0.86), (h * 0.80, h * 0.89)], s, W)       # its foot, under the o
    c.ellipse(h * 0.56, h * 0.55, h * 0.16, h * 0.24, W)                                   # the o, on the foot
    c.ellipse(h * 0.56, h * 0.55, h * 0.16 - s * 0.9, h * 0.24 - s * 0.9, (0, 0, 0))
    c.poly([(h * 0.98, h * 0.05), (h * 1.14, h * 0.05), (h * 1.07, h * 0.66), (h * 1.03, h * 0.66)], W)  # the !
    c.ellipse(h * 1.05, h * 0.84, h * 0.08, h * 0.085, W)
    im = c.done()
    # the o's counter was drawn black: make it clear
    a = np.asarray(im, np.float32)
    dark = a[..., :3].max(-1) < 128
    a[..., 3] = np.where(dark, 0, a[..., 3])
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def hand_text(text, size=300):
    f = ImageFont.truetype(HAND, size, index=1)
    box = f.getbbox(text, anchor='ls')
    im = Image.new('RGBA', (box[2] - box[0] + 16, box[3] - box[1] + 16), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((8 - box[0], 8 - box[1]), text, font=f, fill=(240, 239, 234, 255), anchor='ls')
    return im


def on_tail(image, cx, cz, width, P, N, mask):
    """A picture laid on the tail's top, upright and reading left to right to a man behind it (its top toward the
    nose, its left on the aircraft's left), centred on (x, z) = (cx, cz) and `width` metres across."""
    height = width * image.height / image.width
    t = (cz + width / 2 - P['z']) / width
    s = (P['x'] - (cx - height / 2)) / height
    rgb, a = marks.sample(image, t, 1 - s)
    return rgb, np.where(mask, a, 0).astype(np.float32)


# ---------------------------------------------------------------------------------------------------
# Udet: Eduard's profile of his red D.VII of Jasta 4 (Limited Edition 11137, 'Du doch nicht!!')

UDET_RED = (178, 30, 26)
LO = hand_lo()
DU_DOCH, NICHT = hand_text('Du doch'), hand_text('nicht!!')


def udet_nose(P, N):
    """The black nose, as Eduard's profile has it: to a line slanting from the top, 0.8 m ahead of the cockpit,
    down and forward to the belly ahead of the lower wing."""
    return P['x'] > 1.75 + (0.6 - P['y']) / 0.9 * 0.55


def udet_marks(P, N):
    lo = marks.side(LO, -0.64, 0.24, -0.18, 0.50, P, N)
    cross = balkenkreuz(-1.20, 0.13, 0.58, P, N)
    return marks.layers(lo, cross)


def udet_stripes(P, N, width=0.34, slant=25.0, edge=0.006):
    """Red and white stripes across the upper wing, top and underside, `width` metres each and slanting
    `slant` degrees from the chord (aft toward the left wing), as in Eduard's top and underside views."""
    a = math.radians(slant)
    u = P['z'] * math.cos(a) + P['x'] * math.sin(a)
    u = np.mod(u, 2 * width)
    sd = np.where(u < width, np.minimum(u, width - u), -np.minimum(u - width, 2 * width - u))
    return marks.colours(UDET_RED, P['z'].shape), marks.cover(sd, edge)


def udet_tail(P, N):
    """The tail's top: the white chevron along the tailplane's leading edges (Eduard calls it uncertain), and
    Du doch on the left elevator, nicht!! on the right."""
    top = tail(P, N) & (N['y'] > 0.5)
    le = -1.535 - (np.abs(P['z']) - 0.3) * (0.961 / 0.7)      # the tailplane's leading edge, x at |z|
    d = (P['x'] - (le - 0.16)) * math.cos(math.atan(0.961 / 0.7))
    chevron = (marks.colours(WHITE, P['x'].shape), np.where(top & (np.abs(P['z']) > 0.12), marks.cover(d, 0.006), 0))
    elevator = top & (P['x'] < -2.76)
    du = on_tail(DU_DOCH, -3.0, 0.80, 0.82, P, N, elevator & (P['z'] > 0))
    ni = on_tail(NICHT, -3.0, -0.80, 0.82, P, N, elevator & (P['z'] < 0))
    return marks.layers(chevron, du, ni)


# ---------------------------------------------------------------------------------------------------
# Hantelmann: Wingnut Wings' profile of 382/18 (decals 30006, option C)

def skull_picture(w=800, h=700):
    """A white skull turned three quarters toward the left (the nose, as laid), over crossed bones, shaded grey
    behind; our own drawing after the style of the decal, not traced."""
    c = emblems.Canvas(w, h)
    W, G, D, K = (240, 238, 232), (178, 176, 170), (120, 118, 114), (16, 16, 18)
    for a, b in (((0.12, 0.58), (0.90, 0.90)), ((0.10, 0.90), (0.88, 0.58))):      # the bones, behind
        p0, p1 = (a[0] * w, a[1] * h), (b[0] * w, b[1] * h)
        c.line([p0, p1], h * 0.07, W)
        for (px, py), sgn in ((p0, -1), (p1, 1)):
            ux, uy = (p1[0] - p0[0]), (p1[1] - p0[1])
            l = math.hypot(ux, uy)
            nx, ny = -uy / l, ux / l
            for k in (-1, 1):
                c.ellipse(px + sgn * ux / l * h * 0.01 + k * nx * h * 0.045, py + sgn * uy / l * h * 0.01 + k * ny * h * 0.045,
                          h * 0.055, h * 0.055, W)
    c.ellipse(w * 0.54, h * 0.34, w * 0.27, h * 0.30, G)                                # cranium, its shaded back
    c.ellipse(w * 0.51, h * 0.33, w * 0.25, h * 0.29, W)
    c.smooth([(w * 0.30, h * 0.40), (w * 0.34, h * 0.60), (w * 0.40, h * 0.70), (w * 0.56, h * 0.72),
              (w * 0.64, h * 0.62), (w * 0.62, h * 0.45)], W)                            # the face and cheek
    c.smooth([(w * 0.37, h * 0.66), (w * 0.39, h * 0.78), (w * 0.51, h * 0.80), (w * 0.58, h * 0.73),
              (w * 0.57, h * 0.65)], W)                                                   # the jaw
    c.ellipse(w * 0.36, h * 0.43, w * 0.06, h * 0.075, K)                                # the near eye, nearer the nose
    c.ellipse(w * 0.50, h * 0.43, w * 0.07, h * 0.085, K)
    c.poly([(w * 0.36, h * 0.52), (w * 0.33, h * 0.60), (w * 0.40, h * 0.60)], K)          # the nose
    c.line([(w * 0.39, h * 0.685), (w * 0.56, h * 0.68)], h * 0.012, D)                    # the teeth
    for k in range(6):
        x = w * (0.405 + 0.028 * k)
        c.line([(x, h * 0.645), (x, h * 0.725)], h * 0.008, D)
    c.ellipse(w * 0.66, h * 0.36, w * 0.06, h * 0.12, (222, 220, 214))                   # the temple's hollow
    return c.done()


SKULL = skull_picture()
HANT_RED, HANT_BLUE = (168, 30, 26), (32, 44, 105)


def hantelmann_marks(P, N):
    ghost = balkenkreuz(-1.35, 0.13, 0.55, P, N, colour=(24, 33, 82), edge=(40, 54, 120))
    return marks.layers((ghost[0], ghost[1] * 0.5), marks.emblem(SKULL, -0.12, 0.10, 0.74, P, N, nose='left'))


# ---------------------------------------------------------------------------------------------------
# Jasta 12, Beaulieu-Marconnay, Gabriel

def bolt_picture():
    """A white lightning bolt, tapering, from the top left to the bottom right (nose-left)."""
    W, H = 1000, 300
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    pts = [(40, 30), (560, 150), (330, 160), (950, 270)]
    for (x0, y0), (x1, y1), (w0, w1) in zip(pts, pts[1:], [(14, 30), (30, 24), (24, 6)]):
        n = 40
        for k in range(n + 1):
            t = k / n
            x, y, w = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, w0 + (w1 - w0) * t
            d.ellipse([x - w, y - w, x + w, y + w], fill=(244, 243, 238, 255))
    return im


BOLT = bolt_picture()
J12_BLUE = (30, 68, 156)


def brand_4d(h=600):
    """Beaulieu-Marconnay's 4D., his old regiment's horse brand: a D whose bowl faces the nose, its upright
    shared with a 4 aft of it, and a dot at its foot; our own strokes after the Commons profile."""
    c = emblems.Canvas(int(h * 1.5), h)
    W, s = (240, 239, 234), h * 0.13
    x_up = h * 0.78                                                         # the shared upright
    c.line([(x_up, h * 0.06), (x_up, h * 0.94)], s, W)
    ts = np.linspace(0, math.pi, 48)
    outer = [(x_up - h * 0.46 * math.sin(t), h * 0.50 - h * 0.44 * math.cos(t)) for t in ts]
    inner = [(x_up - (h * 0.46 - s) * math.sin(t), h * 0.50 - (h * 0.44 - s) * math.cos(t)) for t in ts[::-1]]
    c.poly(outer + inner, W)                                                # the bowl
    c.line([(x_up, h * 0.54), (h * 1.28, h * 0.54)], s, W)                 # the 4's bar
    c.line([(h * 1.28, h * 0.54 + s / 2), (h * 1.28, h * 0.06)], s, W)      # and its arm
    c.ellipse(h * 0.18, h * 0.92, h * 0.07, h * 0.07, W)                    # the dot
    return c.done()


BRAND = brand_4d()
JG2_BLUE, JG2_DARK, J19_YELLOW = (45, 80, 150), (30, 52, 106), (226, 182, 40)


def beaulieu_dark(P, N):
    """Berthold's red, which reached to mid-cockpit, overpainted blue after the yellow nose was painted."""
    return (P['x'] > 0.45) & (P['x'] <= 1.3)


GABRIEL_RED, ORANGE, SKY, PALE_BLUE = (196, 32, 28), (232, 96, 40), (128, 186, 214), (150, 176, 190)
STREAK_BASE, STREAK_DARK, STREAK_BROWN = (112, 112, 82), (62, 74, 50), (104, 84, 58)


def streaks(P, N):
    """Fokker's early streaked finish: olive and brown brush strokes along the fuselage over a pale olive, each stroke
    a few centimetres wide and a metre or so long, from a hash of its place."""
    y = P['y'] + 0.06 * P['x']                                    # the strokes run a little down toward the nose
    row = np.floor(y / 0.022)
    rnd = lambda k: np.mod(np.sin(row * 12.9898 + k * 78.233) * 43758.5453, 1.0)
    seg = np.floor((P['x'] + rnd(1) * 3.0) / (0.6 + 0.8 * rnd(2)))
    pick = np.mod(np.sin(row * 7.13 + seg * 3.71) * 9617.31, 1.0)
    frac = np.mod(y / 0.022, 1.0)
    soft = np.clip(1 - np.abs(frac - 0.5) * 2.2, 0, 1) ** 0.5
    base = np.array(STREAK_BASE, np.float32) / 255
    dark = np.array(STREAK_DARK, np.float32) / 255
    brown = np.array(STREAK_BROWN, np.float32) / 255
    col = np.where((pick < 0.55)[..., None], dark, np.where((pick < 0.8)[..., None], brown, base))
    col = base + (col - base) * (0.55 + 0.45 * soft)[..., None]
    return col, np.ones(P['x'].shape, np.float32)


def gabriel_nose(P, N):
    """The red nose: aft to the cockpit at the top, to the lower wing's leading edge below."""
    return P['x'] > 0.95 + (0.6 - P['y']) / 0.9 * 0.75


def gabriel_body(P, N):
    """The streaked sides and top, between the red nose and the orange tail; the underside is pale blue."""
    return body(P, N) & (P['x'] > -1.55) & ~gabriel_nose(P, N) & (N['y'] > -0.5)


def gabriel_belly(P, N):
    return body(P, N) & (P['x'] > -1.55) & ~gabriel_nose(P, N) & (N['y'] <= -0.5)


def gabriel_marks(P, N):
    """The orange stripe along each side, from the nose to the cross, and along the top to the tail; the rear
    fuselage orange with a sky blue band along its sides; the cross."""
    side = sides(P, N)
    x, y = P['x'], P['y']
    rear = x < -1.55
    stripe = side & (x > -1.55) & (np.abs(y - 0.07) < 0.06) & ~gabriel_nose(P, N)
    topline = (N['y'] > 0.7) & (np.abs(P['z']) < 0.05) & (x < 0.35)
    band = side & rear & (np.abs(y - 0.12) < 0.075 - (x < -2.3) * 0.02)
    o = marks.colours(ORANGE, x.shape)
    k = lambda m: m.astype(np.float32)
    return marks.layers((o, k(stripe | topline | (rear & ~band & (P['y'] > -0.4)))),
                        (marks.colours(SKY, x.shape), k(band)),
                        balkenkreuz(-1.05, 0.12, 0.52, P, N))


def gabriel_tail(P, N):
    """Chevrons of orange and sky blue across the tail's top and underside, following the tailplane's leading
    edges, 0.12 m each."""
    m = tail(P, N)
    d = P['x'] + np.abs(P['z']) * (0.961 / 0.7)
    u = np.mod(d * math.cos(math.atan(0.961 / 0.7)), 0.24)
    blue = u < 0.12
    return marks.colours(SKY, P['x'].shape), np.where(m & blue, 1.0, 0.0).astype(np.float32)


# ---------------------------------------------------------------------------------------------------
# The Dutch 251

def number_picture(text, size):
    im = Image.new('RGBA', (size * len(text), int(size * 1.3)), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((im.width / 2, im.height / 2), text, font=ImageFont.truetype(FONT, size),
                            fill=(236, 235, 228, 255), anchor='mm')
    return im


NUMBER = number_picture('251', 220)
GREEN, ORANGE_NL = (40, 58, 44), (226, 120, 30)


def stamp(image, x0, x1, y0, y1, P, N):
    return marks.side(image, x0, x1, y0, y1, P, N)


# ---------------------------------------------------------------------------------------------------
# The default: a factory D.VII in lozenge all over

GREY = (128, 128, 128)
FACTORY_OLIVE = (72, 76, 52)        # the metal panels and wheel covers, an olive drab
STRUT_GREY = (88, 96, 80)          # the struts and legs, a grey-green

# The model's lozenge, four paints (k-means of the upper wing's underside), and the lower surfaces' four: pink,
# light blue, grey and ochre, after the colours of the four-colour lower fabric, darkened as the model's paint is.
LOZENGE_UPPER = [(90, 93, 79), (97, 114, 99), (58, 77, 87), (69, 90, 113)]
LOZENGE_LOWER = [(160, 132, 84), (120, 122, 118), (166, 124, 122), (104, 128, 148)]


def lozenge_tile():
    """The upper wing underside's clean lozenge (rows 1195 to 1510 of wings.jpg, 242 texels a metre) as a picture
    to lay on other parts: its ribs' printed lines and its light and dark across the chord taken out, and darkened to
    the upper surfaces' paint (LOZENGE_GAIN); and the same in the lower surfaces' paints."""
    a = np.asarray(Image.open(os.path.join(SOURCE_DIR, 'wings.jpg')).convert('RGB'), np.float32)[1195:1510, 40:2000] / 255
    for axis, size in ((0, 61), (1, 61)):
        mean = a.mean(axis=axis, keepdims=True)
        a = a - (mean - ndimage.uniform_filter1d(mean, size, axis=1 - axis))
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    src = np.array(LOZENGE_UPPER, np.float32) / 255
    idx = np.linalg.norm(a[..., None, :] - src, axis=-1).argmin(-1)
    votes = np.stack([ndimage.uniform_filter((idx == j).astype(np.float32), 5) for j in range(len(src))], -1)
    idx = votes.argmax(-1)
    shade = np.clip(lum / (src @ np.array([0.2126, 0.7152, 0.0722], np.float32))[idx], 0.6, 1.4)
    lower = np.array(LOZENGE_LOWER, np.float32)[idx] / 255 * shade[..., None]
    return np.clip(a * np.array(LOZENGE_GAIN, np.float32), 0, 1), np.clip(lower, 0, 1)


TILE_UP, TILE_LOW = lozenge_tile()


def lozenge_at(tile, u, v):
    """The tile at metres (u, v), 236 texels a metre, wrapped."""
    h, w = tile.shape[:2]
    col = np.mod(np.round(u * 236).astype(int), w)
    row = np.mod(np.round(v * 236).astype(int), h)
    return tile[row, col]


def fuselage_lozenge(P, N):
    """Lozenge fabric over the fuselage and fin, laid lengthwise: on each side by its length and height, on the top
    and bottom by its length and breadth, each from its own part of the tile."""
    x, y, z = P['x'], P['y'], P['z']
    side = np.abs(N['z']) >= np.abs(N['y'])
    left = N['z'] > 0
    u = np.where(side, np.where(left, 0.0, 3.6) + (x + 3.0), np.where(N['y'] > 0, 1.4, 4.9) + (x + 3.0))
    v = np.where(side, y + 0.34, z + 0.40 + np.where(N['y'] > 0, 0.0, 0.45))
    return lozenge_at(TILE_UP, u, v), np.ones(x.shape, np.float32)


def axle_lozenge(P, N):
    """The axle wing's lozenge, its planform: upper surface fabric on top, lower beneath."""
    u, v = P['z'] + 1.0, P['x'] - 1.5
    top = N['y'] > 0
    c = np.where(top[..., None], lozenge_at(TILE_UP, u, v), lozenge_at(TILE_LOW, u + 2.0, v + 0.6))
    return c, np.ones(P['x'].shape, np.float32)


def underside(P, N):
    return N['y'] < -0.5


def factory_marks(P, N):
    """The fuselage's crosses, white-edged on the lozenge, aft of the cockpit, as the Deutsches Museum's D.VII has
    them."""
    return balkenkreuz(-1.25, 0.15, 0.56, P, N, border=0.04)


DEFAULT = merged(
    fuselage(GREY, nose=FACTORY_OLIVE, nose_at=nose_to(1.75)),
    {'hull': [dict(op='draw', draw=fuselage_lozenge, where=body, texels=not_tail, shade=0.5, contrast=1.0),
              dict(op='draw', draw=fuselage_lozenge, where=fin, texels=FIN_TEXELS, shade=0.5, contrast=1.0),
              dict(op='draw', draw=factory_marks, where=lambda P, N: body(P, N) & sides(P, N), texels=not_tail)],
     # the tail in lozenge, then every underside in the lower surfaces' paints
     'wings': []},
    NO_MIMMI, lozenge_tail(),
    # (the wings' crosses kept out by shape; the tail's checks, under its new lozenge, are black in the source)
    {'wings': [dict(op='palette', where=lambda P, N: underside(P, N) & ~tail(P, N), **{'from': LOZENGE_UPPER},
                    to=LOZENGE_LOWER, tol=0.16, smooth=5, but_black=True, cross_margin=3),
               dict(op='palette', where=lambda P, N: underside(P, N) & tail(P, N), **{'from': LOZENGE_UPPER},
                    to=LOZENGE_LOWER, tol=0.16, smooth=5)]},
    struts(FACTORY_OLIVE, interplane=STRUT_GREY, cabane=STRUT_GREY, legs=STRUT_GREY),
    {'floaters': [dict(op='draw', draw=axle_lozenge, where=axle_wing, shade=0.4, contrast=0.6)]},
    bleed('hull', 'wings', 'floaters'))


# ---------------------------------------------------------------------------------------------------

ABOUT = {
    'mimmi': "A D.VII as the model came: a blue nose, struts and wheels, a black and white checked fuselage and "
             "tail, lozenge wings and Mimmi. across the upper wing.",
    'udet': "Ernst Udet's D.VII of Jasta 4, 1918: a black nose, a red fuselage and tail, a white fin, Lo! in white "
            "on the fuselage, Du doch nicht!! on the elevators and the upper wing striped red and white.",
    'goring': "Hermann Goering's D.VII (F) 5125/18, autumn 1918: white all over, painted over the lozenge, "
              "the crosses kept.",
    'hantelmann': "Georg von Hantelmann's D.VII 382/18 of Jasta 15, June 1918: a red nose, a dark blue fuselage "
                  "and a white skull and crossbones, lozenge wings and tail.",
    'jasta12': "A D.VII of Jasta 12, 1918: Jagdgeschwader II's blue fuselage and Jasta 12's white nose, with a white "
               "lightning bolt on the fuselage, lozenge wings.",
    'dutch251': "A D.VII of the Dutch army's air service after the war (251): dark green all over, a white "
                "number and the orange disc, in place of the crosses.",
    'beaulieu': "Olivier von Beaulieu-Marconnay's D.VII of Jasta 19, September 1918: Jasta 19's yellow nose, a blue "
                "fuselage darker where Berthold's red was overpainted, and his white 4D. brand.",
    'gabriel': "Willi Gabriel's D.VII of Jasta 11, 1918: Fokker's streaked finish, a red nose, an orange stripe, an "
               "orange and sky blue tail.",
}

LIVERIES = {
    # the model's own scheme, its rudder cross moved clear of the fin; its wings and floaters as they came
    'mimmi': merged(RUDDER_CROSS, {'wings': [], 'floaters': []}),
    'udet': merged(
        fuselage(UDET_RED, nose=BLACK, nose_at=udet_nose, fin_colour=WHITE),
        {'hull': [dict(op='draw', draw=udet_marks, where=lambda P, N: body(P, N) & sides(P, N), texels=not_tail)],
         'wings': [dict(op='fill', to=WHITE, contrast=0.08, where=upper_wing, but_black=True, cross_margin=5),
                   dict(op='draw', draw=udet_stripes, where=upper_wing, but_black=True, cross_margin=5),
                   dict(op='fill', to=WHITE, contrast=0.08, where=upper_wing_top, halo=True, cross_margin=5),
                   dict(op='draw', draw=udet_tail, where=tail)]},
        struts(UDET_RED, cabane=BLACK, legs=BLACK),
        bleed('hull', 'wings', 'floaters')),
    'goring': merged(
        # white over everything but the crosses, a little of the lozenge showing through; the checks, which
        # 5125/18 never had, painted out evenly
        {'hull': [dict(op='fill', to=WHITE, contrast=0.08, but_crosses=True)],
         'wings': [dict(op='fill', to=WHITE, contrast=0.08, but_crosses=True)]},
        checks(WHITE),
        {'hull': [dict(op='fill', to=WHITE, contrast=0.1, where=fin, texels=FIN_TEXELS)]},
        RUDDER_CROSS,
        # the struts, axle wing and wheel covers white too; the tyres stay as they are
        struts(WHITE, contrast=0.3),
        bleed('hull', 'wings', 'floaters')),
    'hantelmann': merged(
        fuselage(HANT_BLUE, nose=HANT_RED, nose_at=nose_to(1.3)),
        {'hull': [dict(op='draw', draw=hantelmann_marks, where=lambda P, N: body(P, N) & sides(P, N),
                       texels=not_tail)]},
        lozenge_tail(), NO_MIMMI,
        struts(HANT_BLUE, wheels=HANT_RED),
        bleed('hull', 'wings', 'floaters')),
    'jasta12': merged(
        fuselage(J12_BLUE, nose=WHITE, nose_at=nose_to(1.3)),
        {'hull': [dict(op='draw', draw=lambda P, N: stamp(BOLT, -1.75, 0.15, 0.02, 0.58, P, N), where=body,
                       texels=not_tail)]},
        NO_MIMMI,
        # the struts, wheels and axle wing keep the default's navy
        bleed('hull', 'wings')),
    'dutch251': merged(
        # green over the lozenge first, so that the tail's checks are then painted out evenly
        {'hull': [], 'wings': [dict(op='fill', to=GREEN, contrast=0.15, but_crosses=True)]},
        fuselage(GREEN, rudder_cross=False),
        # the rudder green, its old cross's texels evenly, and the disc where the cross is moved to
        {'hull': [dict(op='fill', to=GREEN, contrast=0.15, where=rudder, texels=RUDDER,
                       select=lambda rgb: ~old_rudder_cross(rgb)),
                  dict(op='fill', to=GREEN, contrast=0.0, where=rudder, texels=RUDDER, select=old_rudder_cross),
                  dict(op='draw', draw=lambda P, N: marks.disc(P, N, *RUDDER_AT, 0.20, ORANGE_NL), where=rudder,
                       texels=RUDDER),
                  dict(op='draw', draw=lambda P, N: stamp(NUMBER, -1.55, -0.45, 0.0, 0.40, P, N), where=body,
                       texels=not_tail)],
         'wings': [dict(op='roundel', colours=[ORANGE_NL], scale=0.42)]},
        struts(GREEN),
        bleed('hull', 'wings', 'floaters')),
    'beaulieu': merged(
        fuselage(JG2_BLUE, nose=J19_YELLOW, nose_at=nose_to(1.3)),
        {'hull': [dict(op='recolour', **{'from': c}, to=JG2_DARK, contrast=k, where=beaulieu_dark, texels=not_tail)
                  for c, k in ((NAVY, 0.8), (CHECK_WHITE, 0.15), (CHECK_BLACK, 0.05))] +
                 [dict(op='draw', draw=lambda P, N: marks.side(BRAND, -0.80, 0.28, -0.22, 0.50, P, N),
                       where=body, texels=not_tail)]},
        NO_MIMMI,
        struts(JG2_BLUE, interplane=J19_YELLOW, cabane=J19_YELLOW, legs=J19_YELLOW, wheels=J19_YELLOW,
               axle_wing=J19_YELLOW),
        bleed('hull', 'wings', 'floaters')),
    'gabriel': merged(
        fuselage(ORANGE, nose=GABRIEL_RED, nose_at=gabriel_nose, fin_colour=ORANGE),
        {'hull': [dict(op='draw', draw=streaks, where=gabriel_body, texels=not_tail),
                  dict(op='fill', to=PALE_BLUE, contrast=0.15, where=gabriel_belly, texels=not_tail),
                  dict(op='draw', draw=gabriel_marks, where=lambda P, N: body(P, N) & ~gabriel_nose(P, N),
                       texels=not_tail)],
         'wings': [dict(op='fill', to=ORANGE, contrast=0.05, where=tail),
                   dict(op='draw', draw=gabriel_tail, where=tail)]},
        NO_MIMMI,
        struts(GABRIEL_RED),
        bleed('hull', 'wings', 'floaters')),
}
