"""The Sopwith Camel's liveries: see aclivery.py. The default is an RFC one, a dark green fuselage with a
roundel, B | and | letter bars and the serial F6314, a cowling of brushed aluminium, and a tricolour rudder."""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
import marks

AIRCRAFT = 'sopwith-camel'
SANS = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
HERE = os.path.dirname(os.path.abspath(__file__))
SHIPPED = os.path.join(HERE, '..', '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT)
# the clean skin, which a rebuild leaves as it is: the shipped one is weathered, and what is found in it moves
CLEAN = os.path.join(HERE, '..', '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT)

BLACK, WHITE, RED = (22, 22, 24), (236, 234, 228), (196, 34, 36)
INK = (24, 24, 26, 255)

PLATE = marks.lettering('B6313', 400, SANS, colour=INK)
RUDDER_B = marks.lettering('B', 400, SANS, colour=INK)
RUDDER_NUMBER = marks.lettering('6313', 400, SANS, colour=INK)


def heart_picture(w=640, h=560):
    """A red heart pierced by a white arrow, which leans toward the tail (to the right as seen from the left)."""
    S = 4
    im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    t = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    x = 16 * np.sin(t) ** 3
    y = 13 * np.cos(t) - 5 * np.cos(2 * t) - 2 * np.cos(3 * t) - np.cos(4 * t)
    pts = [((px + 17) / 34 * 0.86 * w * S + 0.07 * w * S, (1 - (py + 17.5) / 30.5 * 0.86 - 0.07) * h * S)
           for px, py in zip(x, y)]
    d.polygon(pts, fill=RED + (255,))
    white = WHITE + (255,)
    a, b = (0.88 * w * S, 0.10 * h * S), (0.12 * w * S, 0.90 * h * S)      # fletching, head
    d.line([a, b], fill=white, width=int(0.035 * w * S))
    ux, uy = (b[0] - a[0]), (b[1] - a[1])
    n = np.hypot(ux, uy)
    ux, uy = ux / n, uy / n
    tip = (b[0] + ux * 0.04 * w * S, b[1] + uy * 0.04 * w * S)
    d.polygon([tip, (b[0] - uy * 0.06 * w * S, b[1] + ux * 0.06 * w * S), (b[0] + uy * 0.06 * w * S, b[1] - ux * 0.06 * w * S)],
              fill=white)
    for k in (0, 1):                                                      # the fletching's feathers
        o = k * 0.06 * w * S
        base = (a[0] - ux * o, a[1] - uy * o)
        d.polygon([base, (base[0] - ux * 0.05 * w * S - uy * 0.06 * w * S, base[1] - uy * 0.05 * w * S + ux * 0.06 * w * S),
                   (base[0] - ux * 0.0 - uy * 0.06 * w * S + 0.0, base[1] + ux * 0.06 * w * S)], fill=white)
    return im.resize((w, h), Image.LANCZOS)


HEART = heart_picture()


def fin_heart(P, N):
    w = 0.42
    h = w * HEART.height / HEART.width
    return marks.side(HEART, -2.00 - w / 2, -2.00 + w / 2, 0.50 - h / 2, 0.50 + h / 2, P, N)


def stripes(P, N):
    """Four white and three black stripes all round the fuselage ahead of the tail, 0.07 m each."""
    w, x0 = 0.07, -1.15
    items = [(marks.colours(WHITE if k % 2 == 0 else BLACK, P['x'].shape),
              marks.cover(w / 2 - np.abs(P['x'] - (x0 + (k + 0.5) * w))).astype(np.float32)) for k in range(7)]
    return marks.layers(*items)


def forward(P, N):
    return P['x'] > 0.92


def aft(P, N):
    return P['x'] < -1.68


def plate_text(P, N):
    """B6313 in the serial's plate on each side, 0.085 m to a capital."""
    h = 0.085
    w = h * PLATE.width / PLATE.height * 1.0
    return marks.side(PLATE, -1.425 - w / 2, -1.425 + w / 2, 0.125 - h * 1.18 / 2, 0.125 + h * 1.18 / 2, P, N)


def rudder_text(P, N):
    items = []
    for pic, cy, h in ((RUDDER_B, 0.612, 0.125), (RUDDER_NUMBER, 0.427, 0.125)):
        w = h * pic.width / pic.height
        items.append(marks.side(pic, -2.555 - w / 2, -2.555 + w / 2, cy - h / 2, cy + h / 2, P, N))
    return marks.layers(*items)


ALUMINIUM = (91, 95, 98)             # the nose's metal (aircraft/sopwith-camel/aluminium_nose.py)


def boxes(*rects):
    return lambda X, Y: np.any([(X >= x0) & (X < x1) & (Y >= y0) & (Y < y1) for x0, y0, x1, y1 in rects], axis=0)


def painted(rects, bright=True, margin=5, keep_circles=()):
    """The texels of the default's white lettering (or the plate's dark text) in `rects`, with a margin, from the
    clean texture, leaving what is inside `keep_circles` (cx, cy, r)."""
    def f(X, Y):
        rgb = np.asarray(Image.open(os.path.join(CLEAN, 'camel_side.jpg')).convert('RGB'), np.float32) / 255
        lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        sat = rgb.max(-1) - rgb.min(-1)
        box = boxes(*rects)(X, Y)
        found = box & ((lum > 0.42) & (sat < 0.2) if bright else (lum < 0.5) & (sat < 0.25))
        found = ndimage.binary_dilation(found, iterations=margin)
        for cx, cy, r in keep_circles:
            found &= np.hypot(X - cx, Y - cy) > r
        return found
    return f


LETTERS = [(675, 1385, 868, 1655), (1140, 1385, 1212, 1655), (878, 1550, 950, 1612),
           (675, 545, 868, 808), (1140, 545, 1212, 808)]
# the roundels, which stay: their centres, measured in the clean skin, and how far out the erasing leaves them; RING is
# where their white rings end. A wider circle kept the ends of the white bars beside them.
RING = 97.8
ROUNDELS = [(1002.2, 1495.7, RING + 0.7), (1004.0, 651.8, RING + 0.7)]
PLATES = [(1342, 1452, 1466, 1484), (1342, 599, 1466, 631)]


def roundels(X, Y):
    """The roundels and a little about them: what a letter painted out beside one is not filled from. The port
    side's step, outlined in white, lies against its roundel's ring."""
    return np.any([np.hypot(X - cx, Y - cy) < RING + 4 for cx, cy, _ in ROUNDELS], axis=0)


RUDDER_TEXT = [(1725, 430, 1805, 492), (1685, 484, 1835, 548), (1715, 1280, 1800, 1340), (1685, 1334, 1830, 1398)]

ABOUT = {
    'barker': "William Barker's Sopwith Camel B6313 of 66 Squadron, Italy, 1918: a black cowl and nose, a band of four "
              "white and three black stripes, a black tail with a red heart, B6313 on the fuselage and rudder.",
}

LIVERIES = {
    'barker': {
        'camel_side': [
            # the default's letters, bars and serial painted out
            dict(op='erase', texels=painted(LETTERS, margin=9, keep_circles=ROUNDELS), avoid=roundels, soften=11,
                 grain=True),
            dict(op='erase', texels=painted(PLATES, bright=False, margin=3), soften=5),
            dict(op='erase', texels=painted(RUDDER_TEXT, bright=False, margin=3), soften=5),
            # the cowl and nose, aluminium in the texture at its left edge
            dict(op='recolour', **{'from': ALUMINIUM}, to=BLACK, contrast=0.6, tol=40,
                 texels=boxes((0, 380, 500, 820), (0, 1250, 500, 1650))),
            dict(op='fill', to=BLACK, contrast=0.5, where=forward,
                 parts=r'/(cowl|tank-fuel|fuselage-duct|engine-air-intake|cartridge-chute|fuselage-cover-plate-[PS]|top-deck|fuselage-mid|fuselage-aft)$'),
            dict(op='fill', to=BLACK, contrast=0.5, where=aft, parts=r'/(fuselage-mid|fuselage-aft|tail)$'),
            dict(op='draw', draw=stripes, parts=r'/(fuselage-mid|fuselage-aft)$'),
            dict(op='draw', draw=fin_heart, parts=r'/tail$'),
            dict(op='draw', draw=plate_text, parts=r'/fuselage-aft$'),
            dict(op='draw', draw=rudder_text, parts=r'/rudder-surface$'),
        ],
    },
}


def serial_pictures(serial):
    """The serial's picture for the fuselage's plate, and the rudder's two (its first letter, and its figures)."""
    return (marks.lettering(serial, 400, SANS, colour=INK), marks.lettering(serial[0], 400, SANS, colour=INK),
            marks.lettering(serial[1:], 400, SANS, colour=INK))


def serial_marks(serial):
    plate, letter, figures = serial_pictures(serial)

    def on_plate(P, N):
        h = 0.085
        w = h * plate.width / plate.height
        return marks.side(plate, -1.425 - w / 2, -1.425 + w / 2, 0.125 - h * 1.18 / 2, 0.125 + h * 1.18 / 2, P, N)

    def on_rudder(P, N):
        items = []
        for pic, cy, h in ((letter, 0.612, 0.125), (figures, 0.427, 0.125)):
            w = h * pic.width / pic.height
            items.append(marks.side(pic, -2.555 - w / 2, -2.555 + w / 2, cy - h / 2, cy + h / 2, P, N))
        return marks.layers(*items)
    return on_plate, on_rudder


COWL_PARTS = r'/(cowl|tank-fuel|fuselage-duct|engine-air-intake|cartridge-chute|fuselage-cover-plate-[PS])$'


RUDDERS = [(1688, 395, 1862, 690), (1688, 1235, 1862, 1525)]        # the rudder's two sides on the sheet
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)


def sheet(P):
    """Each texel's column and row, in texels of a 2048 sheet."""
    h, w = P['x'].shape
    Y, X = np.mgrid[0:h, 0:w]
    return X * (2048.0 / w), Y * (2048.0 / h)


def within(X, Y, rects):
    return np.any([(X >= x0) & (X < x1) & (Y >= y0) & (Y < y1) for x0, y0, x1, y1 in rects], axis=0)


def step_at(x, value, low, high):
    """Where `value`, which steps once along x between `low` and `high`, passes halfway."""
    edges = np.arange(low, high + 1e-6, 0.002)
    which = np.digitize(x, edges)
    mids = (edges[:-1] + edges[1:]) / 2
    have = np.array([(which == i).any() for i in range(1, len(edges))])
    profile = np.array([value[which == i].mean() for i in np.nonzero(have)[0] + 1])
    mids = mids[have]
    half = (profile[:6].mean() + profile[-6:].mean()) / 2
    side = profile > half
    i = int(np.nonzero(side != side[0])[0][0])
    t = (half - profile[i - 1]) / (profile[i] - profile[i - 1])
    return float(mids[i - 1] + t * (mids[i] - mids[i - 1]))


def plain_rudder(P, N):
    """The rudder's stripes where its serial was, with no serial: each texel's stripe from its place, between the
    edges the clean skin has them at, and the linen's light and dark from the clean skin, taken where the serial
    was from the same stripe below it. All of the serial's box is laid so, not its ink alone: the letters are
    drawn with a light edge, which is no darker than the paint and would stay. Painting the serial out with what
    lay about it took white into the blue stripe, where the 4 crossed its edge."""
    clean = Image.open(os.path.join(CLEAN, 'camel_side.jpg')).convert('RGB')
    h, w = P['x'].shape
    if clean.size != (w, h):
        clean = clean.resize((w, h), Image.LANCZOS)
    clean = np.asarray(clean, np.float32) / 255
    lum = clean @ LUMA
    X, Y = sheet(P)
    x, y = P['x'], P['y']
    edge = marks.soft(P)
    lettered = within(X, Y, RUDDER_TEXT)
    colour, cover = np.zeros(clean.shape, np.float32), np.zeros(lum.shape, np.float32)
    for rect in RUDDERS:
        on = P['used'] & within(X, Y, [rect]) & (x < -2.335) & (x > -2.89)
        plain = on & ~lettered
        below = plain & (y > 0.05) & (y < 0.29)         # below the serial, where the rudder is its full chord
        a = step_at(x[below], clean[..., 1][below], -2.74, -2.62)           # red aft of it, white forward
        b = step_at(x[below], clean[..., 0][below], -2.56, -2.40)           # white aft of it, blue forward
        which = (x > a).astype(int) + (x > b).astype(int)                   # 0 red, 1 white, 2 blue
        clear = (np.abs(x - a) > 2.5 * edge) & (np.abs(x - b) > 2.5 * edge)
        paint, shade = [], np.ones(lum.shape, np.float32)
        for k in range(3):
            paint.append(np.median(clean[plain & clear & (which == k)], axis=0))
            stripe = on & (which == k)
            shade[stripe] = lum[stripe] / (paint[k] @ LUMA)
        valid = on & clear & ~ndimage.binary_dilation(lettered, iterations=4)
        # the linen's broad light and dark, from as near as there is any
        broad = np.ones(lum.shape, np.float32)
        for sigma in (40, 15, 5):
            weight = ndimage.gaussian_filter(valid.astype(np.float32), sigma)
            total = ndimage.gaussian_filter(np.where(valid, shade, 0), sigma)
            broad = np.where(weight > 0.05, total / np.maximum(weight, 1e-3), broad)
        # the weave where the serial was: that of the same stripe below it, where the rudder is its full chord
        # (or above it, where there is none below), about its own broad light
        weave = np.ones(lum.shape, np.float32)
        within_it = valid & ndimage.binary_erosion(P['used'], iterations=4)        # not the rudder's edge, lit
        for rows in (125, -125):
            by = int(round(rows * h / 2048))
            weave = np.where(np.roll(within_it, by, axis=0), np.roll(shade / np.maximum(broad, 1e-3), by, axis=0),
                             weave)
        shade = np.where(valid, shade, broad * weave)
        ca, cb = marks.cover(x - a, edge)[..., None], marks.cover(x - b, edge)[..., None]
        rgb = (paint[0] * (1 - ca) + paint[1] * ca) * (1 - cb) + paint[2] * cb
        near = ndimage.binary_dilation(lettered & on, iterations=int(round(8 * h / 2048)))
        colour = np.where(on[..., None], np.clip(rgb * shade[..., None], 0, 1), colour)
        cover = np.where(on, ndimage.gaussian_filter(near.astype(np.float32), 2.0 * h / 2048), cover)
    return colour.astype(np.float32), cover.astype(np.float32)


def painted_out():
    """The default's letters, bars, serial plates and rudder serial painted out (as barker does)."""
    return [dict(op='erase', texels=painted(LETTERS, margin=9, keep_circles=ROUNDELS), avoid=roundels, soften=11,
                 grain=True),
            dict(op='erase', texels=painted(PLATES, bright=False, margin=3), soften=5),
            dict(op='draw', draw=plain_rudder, parts=r'/rudder-surface$')]


# The default's letters, bars and serials are one machine's paint, not the airframe: the wear, the dirt and the shine
# that every livery shares are laid on the skin with them painted out, so that no livery shows their ghost.
# the default's serial panels, white and all, and the stencils below them
PANELS = [(1326, 1441, 1483, 1495), (1326, 587, 1483, 642)]
STENCILS = [(1330, 1517, 1388, 1562), (1331, 666, 1387, 713)]


def markings_out():
    """Every marking of the default's but its roundels painted out: its letters and bars, its stencils, its serial
    panels whole and its rudder's serial. The wear is laid from this, so that a livery without a panel shows no
    outline of one in its grime and shine."""
    return [dict(op='erase', texels=painted(LETTERS, margin=9, keep_circles=ROUNDELS), avoid=roundels, soften=11,
                 grain=True),
            dict(op='erase', texels=painted(STENCILS, margin=4), soften=7, grain=True),
            dict(op='erase', texels=boxes(*PANELS), soften=11, grain=True),
            dict(op='draw', draw=plain_rudder, parts=r'/rudder-surface$')]


UNDER = {'camel_side': markings_out()}

# <<brown>>
BROWN_PLATE, BROWN_RUDDER = serial_marks('B7270')
RED_COWL = (176, 34, 30)
ABOUT['brown'] = ("Roy Brown's Sopwith Camel B7270 of 209 Squadron, April 1918: the default's green with a red cowl, B7270 "
                  "on the fuselage's plate and the rudder.")
LIVERIES['brown'] = {
    'camel_side': painted_out() + [
        dict(op='recolour', **{'from': ALUMINIUM}, to=RED_COWL, contrast=0.6, tol=40,
             texels=boxes((0, 380, 500, 820), (0, 1250, 500, 1650))),
        dict(op='fill', to=RED_COWL, contrast=0.5, parts=COWL_PARTS),
        dict(op='draw', draw=BROWN_PLATE, parts=r'/fuselage-aft$'),
        dict(op='draw', draw=BROWN_RUDDER, parts=r'/rudder-surface$'),
    ],
}
# <</brown>>

# <<aero148>>
D_PLATE, D_RUDDER = serial_marks('D9516')
PC10 = (77, 79, 59)                 # drab olive, as aircraft/sopwith-camel/pc10.py paints the linen


def triangle(P, N):
    """The 148th Aero Squadron's white triangle, apex up, aft of the roundel: 0.40 m a side."""
    cx, cy, s = -0.78, -0.02, 0.40
    h = s * 0.866
    x, y = P['x'] - cx, P['y'] - (cy - h / 3)               # the centroid at (cx, cy)
    d1 = y                                                   # the base
    d2 = (h - y) * 0.5 - np.abs(x) * 0.866 + 0.0             # the two sides, as signed distances inside
    d = np.minimum(d1, (h - y) * 0.5 - np.abs(x) * 0.866)
    d = np.minimum(d, (2 * h / 3 - (y - h / 3) * 0 - y) * 0 + d)   # (no further cut)
    ok = np.abs(N['z']) > 0.7
    return marks.colours((236, 234, 228), P['x'].shape), np.where(ok, marks.cover(d), 0).astype(np.float32)


ABOUT['aero148'] = ("A Sopwith Camel of the 148th Aero Squadron, 1918, as photographed at Petit Synthe: the white triangle "
                    "aft of the roundel and the serial D9516, on the default's green with the cowl painted to match.")
LIVERIES['aero148'] = {
    'camel_side': painted_out() + [
        dict(op='recolour', **{'from': ALUMINIUM}, to=PC10, contrast=0.6, tol=40,
             texels=boxes((0, 380, 500, 820), (0, 1250, 500, 1650))),
        dict(op='fill', to=PC10, contrast=0.5, parts=COWL_PARTS),
        dict(op='draw', draw=triangle, parts=r'/fuselage-aft$'),
        dict(op='draw', draw=D_PLATE, parts=r'/fuselage-aft$'),
        dict(op='draw', draw=D_RUDDER, parts=r'/rudder-surface$'),
    ],
}
# <</aero148>>


# <<mcewen>>
# Sopwith Camel D8239 of No. 28 Squadron, Captain C. M. McEwen's, Sarcedo, late 1918, after P-A. Tilley's profile of it
# (looked at, not copied): the whole nose in red and white squares, from the cowl back over the metal panels and the
# plywood to behind the cockpit, and four squares further along the decking; the fin in smaller squares; the fuselage
# a very dark brown, where the wings keep their drab; a large white D between the squares and the roundel; the serial
# small and white, low on the rear fuselage ahead of the tailplane; the rudder's stripes with no serial. The profile
# writes the serial 8239D; a serial's letter leads, and D8239 is what its caption says. Not drawn: the squares on the
# cabane struts (the struts are a wood every aircraft shares) and the wheel covers, quartered red and white (ABOUT).
CHECK, FIN_CHECK = 0.135, 0.115                  # metres: a square's side on the fuselage, and on the fin
CHECK_RED, CHECK_WHITE = (186, 38, 36), (232, 229, 220)
MCEWEN_DARK = (58, 50, 39)                       # the profile's fuselage: a brown near to black
LINEN_SHADE, METAL_SHADE = 0.32, 0.37            # the clean skin's brightness where linen and where aluminium
DARK_SHADE = 0.8 * 0.2                           # and the dark coat's, as it is painted here
NOSE = 2.67                                      # the cowl's front, where the squares begin
FIREWALL = 1.70                                  # where the nose's metal ends and the plywood begins
SQUARES_SIDE, SQUARES_DECK = NOSE - 12 * CHECK, NOSE - 16 * CHECK       # where they end: 1.05 m, and 0.51 m on the decking
COWL_ISLAND = (10, 470, 140, 800)                # the cowl's island on the sheet, in texels of 2048
TRAY_ISLAND = (20, 815, 305, 1075)               # the nose's undertray, drawn in plan
SIDES = [(300, 440, 1700, 790), (640, 1290, 1700, 1640)]       # the fuselage's two sides
SEAM = 672                                       # the sheet's column where the sides ahead of 0.93 m meet those behind
RIM = 0.55                                       # every run of a side's texels that begins above it begins at the
                                                 # crown or at the cockpit's rim
BELLY = (440, 60, 1700, 400)                     # and its belly, in plan, which stays cream (belly.py's)
WAIST = 0.06                                     # the thrust line's height, which the cowl is round about
COWL_RADIUS = ([2.29, 2.56, 2.60, 2.62, 2.64, 2.655, 2.67], [0.529, 0.527, 0.515, 0.50, 0.467, 0.44, 0.40])
SHOULDER = ([-0.3, 0.0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2], [0.38, 0.40, 0.42, 0.44, 0.44, 0.45, 0.43, 0.43])  # the top longeron
METAL = r'/(cowl|tank-fuel|fuselage-duct|engine-air-intake|cartridge-chute|fuselage-cover-plate-[PS]|fuselage)$'
LINEN = r'/(fuselage-mid|fuselage-aft|top-deck)$'
SERIF = '/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf'
D_LETTER = marks.lettering('D', 600, SANS, colour=CHECK_WHITE + (255,))
D8239 = marks.lettering('D8239', 400, SERIF, colour=CHECK_WHITE + (255,))


def down_columns(P, N):
    """The fuselage's surface measured down each column of the sides' texels: whether a texel is of a run of them
    that crosses the waist, its distance over the surface from the spine, the waist's distance from the spine
    at its station, and whether its run begins at the crown or the cockpit's rim, so that its distance from the
    spine is known though it may end above the waist, as the fairing about the cockpit's rear does. The sheet sees
    the fuselage from the side, so a column of texels is one station, and the way from each texel to the next
    below it is the surface's own. A run begins as far from the spine as its first texel lies from the middle."""
    X, Y = sheet(P)
    # the plywood and linen alone: the nose's metal shares its texels with what lies within it, and goes by the
    # table. A texel here and there holds another face's place: the median of five down a column passes it by.
    used = P['used'] & within(X, Y, SIDES) & (X < 900) & (P['x'] < FIREWALL)
    y = ndimage.median_filter(P['y'].astype(np.float64), size=(5, 1), mode='nearest')
    z = ndimage.median_filter(np.abs(P['z']).astype(np.float64), size=(5, 1), mode='nearest')
    above = np.zeros_like(used)
    above[1:] = used[:-1]
    start = used & ~above
    step = np.zeros_like(y)
    step[1:] = np.hypot(y[1:] - y[:-1], z[1:] - z[:-1])
    total = np.cumsum(np.where(used & above, step, 0.0), axis=0)
    run, column = np.cumsum(start, axis=0), np.broadcast_to(np.arange(used.shape[1]), used.shape)
    base, top = np.zeros((int(run.max()) + 1, used.shape[1])), np.zeros((int(run.max()) + 1, used.shape[1]))
    base[run[start], column[start]] = z[start] - total[start]
    top[run[start], column[start]] = y[start]
    spine = total + base[run, column]
    below = np.zeros_like(used)
    below[:-1] = used[1:]
    cross = used & below & (y >= WAIST)
    cross[:-1] &= y[1:] < WAIST
    waist = np.zeros_like(base)
    waist[run[cross], column[cross]] = spine[cross]
    waist = waist[run, column]
    return used & (waist > 0), spine, waist, used & (top[run, column] > RIM)


def girth(P, N):
    """Each texel's place along the fuselage and round it, in metres: x, and the distance over the surface from the
    waist, up positive, so that a square is as tall on the cowl's curve and the decking as on the flat sides, and
    the two sides are each other's mirror; its distance over the surface from the spine; and the waist's distance
    from the spine where the sides' squares end.

    The sheet is the fuselage seen from the side, and the sides' own texels are measured down each column
    (down_columns). The parts that lie elsewhere on the sheet go by a table of the section at each station, read
    from the sides' texels as their half-breadth by height, its length summed from the waist: a texel that faces
    up or down (the nose's top, and its undertray, which is drawn in plan) goes on inward from the section at its
    height by how far it lies within the half-breadth there. The cowl's texels mostly hold the place of the fuel
    tank that shares them (the larger face keeps a texel), so its places are its own projection's, fitted to the
    texels it does keep, and it is taken as round."""
    X, Y = sheet(P)
    x, y, z = P['x'], P['y'], np.abs(P['z'])
    lean = N['y'] / np.maximum(np.hypot(N['y'], N['z']), 1e-6)            # 1 facing up, -1 down, 0 sideways
    x0, dx, y0, dy = 0.2, 0.02, -0.55, 0.01
    stations, heights = int((2.32 - x0) / dx) + 2, int((0.80 - y0) / dy) + 2
    side = within(X, Y, SIDES) & (np.abs(lean) < 0.8) & (x > x0) & (x < 2.32) & (z > 0.05)
    ix = np.clip(np.round((x - x0) / dx).astype(int), 0, stations - 1)
    iy = np.clip(np.round((y - y0) / dy).astype(int), 0, heights - 1)
    total, count = np.zeros((stations, heights)), np.zeros((stations, heights))
    np.add.at(total, (ix[side], iy[side]), z[side])
    np.add.at(count, (ix[side], iy[side]), 1)
    half, low, high = np.zeros((stations, heights)), np.zeros(stations), np.zeros(stations)
    rows = np.arange(heights)
    last = None
    for i in range(stations):
        have = count[i] > 3
        if have.sum() >= 8:
            last = (np.interp(rows, rows[have], total[i][have] / count[i][have]), rows[have].min(), rows[have].max())
        if last is not None:
            half[i], low[i], high[i] = last
    first = int(np.nonzero(high > 0)[0][0])
    half[:first], low[:first], high[:first] = half[first], low[first], high[first]
    half = ndimage.gaussian_filter1d(half, 1.0, axis=0)
    waist = int(round((WAIST - y0) / dy))
    run = np.concatenate([np.zeros((stations, 1)), np.cumsum(np.hypot(dy, np.diff(half, axis=1)), axis=1)], axis=1)
    run = WAIST + run - run[:, waist:waist + 1]
    fx = np.clip((x - x0) / dx, 0, stations - 1)
    nearest = np.round(fx).astype(int)
    fy = np.clip((y - y0) / dy, low[nearest], high[nearest])              # within the section the sides give
    v = ndimage.map_coordinates(run, [fx, fy], order=1, mode='nearest')
    inward = np.maximum(ndimage.map_coordinates(half, [fx, fy], order=1, mode='nearest') - z, 0)
    tray = within(X, Y, [TRAY_ISLAND])
    v = np.where((lean > 0.8) & ~tray, v + inward, np.where((lean < -0.8) | tray, v - inward, v))
    at = np.arange(stations)
    spine = (run[at, high.astype(int)] + half[at, high.astype(int)])[nearest] - v
    u = x.astype(np.float32).copy()
    cowl = within(X, Y, [COWL_ISLAND])
    cx, cy = 2.7306 - 0.003575 * X, 2.3564 - 0.003614 * Y
    radius = np.interp(cx, *COWL_RADIUS)
    u = np.where(cowl, cx, u)
    v = np.where(cowl, WAIST + COWL_RADIUS[1][0] * np.arcsin(np.clip((cy - WAIST) / radius, -1, 1)), v)
    measured, along, waist, topped = down_columns(P, N)
    v, spine = np.where(measured, WAIST + waist - along, v), np.where(measured | topped, along, spine)
    end = measured & (np.abs(x - SQUARES_SIDE) < 0.01)
    return u.astype(np.float32), v.astype(np.float32), spine.astype(np.float32), float(np.median(waist[end]))


def seam_step(P, spine):
    """How much further from the spine the side behind the seam is than the side ahead of it, at one height, and
    the station they meet at. Ahead of the seam the side is flat up to the cockpit's rim, and a texel's distance
    from the spine begins as the rim's from the middle; behind it the decking's shoulder is round, and the way
    over it is 2 cm longer. Counted from the spine, the rows of squares would break by that where the two meet."""
    X, Y = sheet(P)
    used = P['used'] & within(X, Y, SIDES[:1])
    heights = np.linspace(0.15, 0.50, 36)

    def at(columns):
        out = []
        for c in np.nonzero(columns)[0]:
            rows = np.nonzero(used[:, c])[0]
            if len(rows) > 50:
                order = np.argsort(P['y'][rows, c])
                out.append(np.interp(heights, P['y'][rows, c][order], spine[rows, c][order]))
        return np.median(out, axis=0)
    ahead, behind = (X[0] >= SEAM - 8) & (X[0] < SEAM), (X[0] > SEAM) & (X[0] <= SEAM + 8)
    station = float(np.median(P['x'][used & ahead[None, :]]))
    return float(np.median(at(behind) - at(ahead))), station


def chequer(columns, rows):
    """Red and white squares, by how many squares along and up a texel is: each edge a texel's blend, an axis's
    lines softened by how far a texel steps along it, so that where the sheet cannot hold a square it holds the
    mean of two. The square from 0 to 1 each way is white."""
    def axis(q):
        step = np.maximum(np.abs(np.gradient(q, axis=0)), np.abs(np.gradient(q, axis=1)))
        frac = q - np.floor(q)
        return np.floor(q), np.clip(np.minimum(frac, 1 - frac) / np.maximum(0.5 * step, 1e-6), 0, 1)
    iu, wu = axis(columns)
    iv, wv = axis(rows)
    sign = np.where((iu + iv) % 2 == 0, -1.0, 1.0) * wu * wv
    red, white = np.array(CHECK_RED, np.float32) / 255, np.array(CHECK_WHITE, np.float32) / 255
    return ((red + white) / 2 + sign[..., None] * (red - white) / 2).astype(np.float32)


def squares(P, N):
    """The fuselage's squares: columns from the cowl's front, the middle row astride the thrust line.

    On the decking behind the sides' squares the rows are counted from the spine, in whole squares, so that the
    two rows that meet at the spine are one colour and no line between rows lies nearer it than a square. The
    sheet, which sees the fuselage from the side, holds the crown's first 0.1 m each side in three rows of texels,
    2 to 5 cm to a texel, and a line there is ragged. Over the decking's first two squares the rows come round
    from where the sides' rows are to where the spine's are, so that no line breaks where the two meet and none
    leans much; and up to the seam the side ahead of it comes to be as far from the spine as the side behind it
    (seam_step)."""
    u, v, spine, waist = girth(P, N)
    X, Y = sheet(P)
    step, station = seam_step(P, spine)
    spine = spine + np.where(within(X, Y, SIDES[:1]) & (X < SEAM),
                             step * np.clip((SQUARES_SIDE - u) / (SQUARES_SIDE - station), 0, 1), 0)
    columns = (NOSE - u) / CHECK
    sides = waist / CHECK + 0.5                     # the sides' rows, counted as the decking's are, from the spine
    come = np.clip((u - (SQUARES_SIDE - 2 * CHECK)) / (2 * CHECK), 0, 1)
    decking = np.round(sides) + (sides - np.round(sides)) * come - spine / CHECK
    return np.where((u < SQUARES_SIDE)[..., None], chequer(columns, decking),
                    chequer(columns, (v - WAIST) / CHECK + 0.5))


def nose_squares(P, N):
    """The squares over the nose's metal, all of it."""
    return squares(P, N), np.ones(P['x'].shape, np.float32)


def fuselage_squares(P, N):
    """The squares over the plywood and linen: twelve from the cowl's front on the sides, sixteen along the
    decking above the top longeron; not the belly."""
    x, y = P['x'], P['y']
    edge = marks.soft(P)
    sides = marks.cover(x - SQUARES_SIDE, edge)
    decking = np.minimum(marks.cover(x - SQUARES_DECK, edge), marks.cover(y - np.interp(x, *SHOULDER), edge))
    return squares(P, N), (np.maximum(sides, decking) * ~within(*sheet(P), [BELLY])).astype(np.float32)


def fin_squares(P, N):
    """The fin's squares, from the rudder's post forward and from just above the fuselage up."""
    return chequer((-2.32 - P['x']) / FIN_CHECK, (P['y'] - 0.20) / FIN_CHECK), np.ones(P['x'].shape, np.float32)


def dark_coat(P, N):
    """The fuselage's dark brown, on its sides and decking: not the belly, and not the roundels, to the outer
    edge of their white rings."""
    X, Y = sheet(P)
    cover = (~within(X, Y, [BELLY])).astype(np.float32)
    for cx, cy, _ in ROUNDELS:
        cover = np.minimum(cover, np.clip(np.hypot(X - cx, Y - cy) - RING + 0.5, 0, 1))
    return marks.colours(MCEWEN_DARK, P['x'].shape), cover.astype(np.float32)


def mcewen_letter(P, N):
    """The D, 0.58 m tall, between the squares and the roundel, and clear of the seam at 0.93 m, forward of which
    the two sides share their texels."""
    h = 0.58 * D_LETTER.height / (D_LETTER.height - 12)          # the picture's pad of 6 each side
    w = h * D_LETTER.width / D_LETTER.height
    return marks.side(D_LETTER, 0.655 - w / 2, 0.655 + w / 2, 0.12 - h / 2, 0.12 + h / 2, P, N)


def mcewen_serial(P, N):
    """D8239, 0.12 m tall, low on the rear fuselage ahead of the tailplane."""
    h = 0.12 * D8239.height / (D8239.height - 12)
    w = h * D8239.width / D8239.height
    return marks.side(D8239, -1.50 - w / 2, -1.50 + w / 2, -0.03 - h / 2, -0.03 + h / 2, P, N)


ABOUT['mcewen'] = ("Sopwith Camel D8239 of No. 28 Squadron, Captain C. M. McEwen's, Italy, late 1918 (after P-A. Tilley's "
                   "profile): the nose and the fin in red and white squares, a dark brown fuselage, a large white D ahead "
                   "of the roundel, D8239 small and white on the rear fuselage, the rudder's stripes bare. Its quartered "
                   "wheel covers are not drawn: the covers are one tile of linen that the wings' edges share (finishes.py).")
LIVERIES['mcewen'] = {
    'camel_side': markings_out() + [
        dict(op='draw', draw=dark_coat, parts=LINEN, shade=LINEN_SHADE, contrast=0.8),
        dict(op='draw', draw=nose_squares, parts=METAL, shade=METAL_SHADE, contrast=0.6),
        dict(op='draw', draw=fuselage_squares, parts=LINEN, shade=DARK_SHADE, contrast=0.6),
        dict(op='draw', draw=fin_squares, parts=r'/tail$', shade=LINEN_SHADE, contrast=0.6),
        dict(op='draw', draw=mcewen_letter, parts=LINEN, shade=DARK_SHADE, contrast=0.6),
        dict(op='draw', draw=mcewen_serial, parts=r'/fuselage-aft$', shade=DARK_SHADE, contrast=0.6),
        # the padding too: the two sides meet along the spine at their islands' edges, and what lies past an
        # edge is drawn in a line there
        dict(op='bleed', radius=12),
    ],
}
# <</mcewen>>
