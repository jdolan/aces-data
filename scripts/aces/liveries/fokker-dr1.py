"""The Fokker Dr.I's liveries: see aclivery.py. Every livery repaints the model's own paint, dr1.jpg, which
acsurfaces.py makes and no material now wears: a red upper wing, tail, cowling and wheels, the rest of the
upper surfaces and the forward fuselage olive, the undersides pale blue. The default wears `factory`
(DEFAULT_LIVERY): dr1.mat names its maps. The parts that share texels limit what a livery can paint apart
(LIVERIES.md, section 2): the cowling's front ring is the wheel covers' disc, and the struts are one strip."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

AIRCRAFT = 'fokker-dr1'
# The livery the default wears: dr1.mat names its maps, and it has no .skin of its own.
DEFAULT_LIVERY = 'factory'

# The skin's own paints, as the shipped diffuse has them.
# STRUTS is the undercarriage legs' strip. The interplane and cabane struts' is a green of its own, not
# OLIVE, and the forward fuselage's panels are a darker, streaked olive than the wings': DARK_OLIVE,
# which lies beyond the 25 degrees of hue that a recolour of OLIVE takes.
RED, OLIVE, DARK_OLIVE = (184, 40, 38), (89, 107, 77), (46, 61, 49)
BLUE, STRUTS = (185, 214, 218), (169, 199, 196)
# The factory finish, olive-brown streaked over tan, as the National Warplane Museum's Dr.I wears it:
# FACTORY for the surfaces the default paints olive or red, FACTORY_DARK for the fuselage's dark panels.
# The three liveries that wear the finish (factory, lothar, voss) all take these.
FACTORY, FACTORY_DARK = (146, 116, 68), (100, 76, 42)
# The factory's cowling, metal panels and wheel covers, a solid olive-brown, as the F.I's were.
OLIVE_BROWN = (66, 70, 44)
# The struts and the undercarriage's legs, in the same olive, unstreaked: pale blue ones glared near white.
STRUT_TURQUOISE = (132, 184, 186)
STRUT_OLIVE = (72, 77, 48)
# A livery's.
WHITE, YELLOW, CREAM = (232, 230, 222), (222, 182, 40), (236, 232, 214)
JET = (40, 38, 40)                      # Jacobs's black
WHITE_CROSS = (240, 238, 230)
BLAU = (52, 102, 186)                   # Jasta 26's and Jasta 18's blue
PALE = (212, 221, 218)                  # their pale grey-white
HULL = r'/fuselage/hull$'
GAUGES = r'^(entzundung|benzin|hohe|umlaufe|uhr|kompass|geschwindigkeit|propulsion)/'


TAIL = r'/(hstab|left_elevator|right_elevator)$'


def under(P, N):
    return N['y'] < -0.5


def above(P, N):
    return N['y'] >= -0.5

# The tailplane's and elevators' tops and undersides share their texels: they take one paint, the
# tops'. A step that paints the undersides leaves them out.


def rudder(P, N):
    # The rudder behind the fuselage's end, and above it.
    return (P['x'] < -2.2) | (P['y'] > 0.4)


def aft(P, N):
    # The fuselage aft of the cockpit, where the model's own paint turns from olive to red.
    return P['x'] < -0.05


def sides(P, N):
    return np.abs(N['z']) > 0.7


def cowl(P, N):
    # The cowling's barrel, ahead of the fuselage; not the upper wing's leading edge above it, nor the
    # wheels below, which share its front ring.
    return (P['x'] > 2.3) & (np.abs(P['y']) < 0.75) & (np.abs(P['z']) < 0.9)


def voss_face(P, N):
    """Werner Voss's face on the cowling of F.I 103/17, broadly as the photographs show it: an eye
    and its brow high on either side of the barrel, and a moustache's curl below each. The barrel's
    front ring is the wheel covers' disc, so nothing is drawn there."""
    theta = np.degrees(np.arctan2(P['z'], P['y']))             # 0 at the top, + toward the left
    x = P['x']
    colour = np.zeros(x.shape + (3,), np.float32)
    cover = np.zeros(x.shape, np.float32)
    black, white = (0.04, 0.04, 0.04), (0.96, 0.95, 0.9)
    for side in (-1, 1):
        t = side * theta                                          # this side's angle from the top
        eye = ((t - 34) / 13.0) ** 2 + ((x - 2.62) / 0.065) ** 2 < 1
        pupil = ((t - 34) / 6.0) ** 2 + ((x - 2.625) / 0.032) ** 2 < 1
        ring = np.hypot((t - 34) / 21.0, (x - 2.60) / 0.10)
        brow = (np.abs(ring - 1.0) < 0.13) & (t < 34) & (x > 2.56)
        tache_t = 50 + 45 * np.clip((2.73 - x) / 0.16, 0, 1)      # it curls down and back
        tache = (np.abs(t - tache_t) < 6.0 * (1.0 - 0.6 * np.clip((2.73 - x) / 0.16, 0, 1))) & (x > 2.57) & (x < 2.74)
        for m, c in ((eye, white), (pupil, black), (brow, black), (tache, black)):
            colour[m] = c
            cover[m] = 1
    return colour, cover




def olive_region(X, Y):
    """The fuselage's panels in the skin, with their padding (the left side's, the right's and the top
    deck's): the places the second, greyer match may take, which are clear of the black crosses."""
    def box(x0, y0, x1, y1):
        return (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
    return box(240, 1075, 740, 1245) | box(650, 1330, 1100, 1490) | box(1190, 1660, 1600, 1880)


def panels(to, where=None, **kw):
    """The fuselage's dark streaked olive panels (and its lighter olive), repainted `to`. A second,
    greyer match takes the streaks' darkest, least saturated texels. With no `where` they take the
    padding about the panels too, which the fuselage's faces do not use."""
    sel = dict(parts=HULL, where=where) if where else dict(texels=olive_region, not_parts=GAUGES)
    first = dict(sel, texels=lambda X, Y: (Y >= 1040) & (X >= 125) & ~((X >= 1180) & (Y < 1640))) if not where else sel
    return [dict(op='recolour', **{'from': DARK_OLIVE}, tol=55, to=to, **first, **kw),
            dict(op='recolour', **{'from': (46, 52, 46)}, tol=70, to=to, **sel, **kw)]


# The interplane and cabane struts' strip (x 1228-1270, y 1136-1377 of the 2048 px skin) and the legs'
# (x 1186-1227) are painted flat, with a margin of padding that mipmaps reach: a recolour left the
# struts' green at their edges and corners.
def legs_strip(X, Y):
    return (X >= 1182) & (X <= 1227) & (Y >= 1132) & (Y <= 1381)


def struts_strip(X, Y):
    return (X >= 1228) & (X <= 1272) & (Y >= 1132) & (Y <= 1381)


def struts(to, legs=None):
    """The struts' strip painted `to`, and the legs' `legs` (they keep the default's if None); as one
    fill where they are the same, so that no seam lies between them."""
    if legs == to:
        return [dict(op='fill', to=to, texels=lambda X, Y: legs_strip(X, Y) | struts_strip(X, Y), contrast=0.2)]
    out = [dict(op='fill', to=to, texels=struts_strip, contrast=0.2)]
    if legs:
        out.append(dict(op='fill', to=legs, texels=legs_strip, contrast=0.2))
    return out


def bare_metal(to):
    """The engine cover, wing mount and skid plate, bare aluminium in the default, painted `to`."""
    return [dict(op='fill', to=to, parts=r'/metal/(engine_cover|wing_mount|engine_skitplate)$')]


def jasta26_x(P, N):
    """The black X in the white band of Jasta 26's fuselage, on either side."""
    u, v = P['x'] - 0.70, P['y'] - 0.0
    a = np.abs(u * 0.45 - v * 0.25) / np.hypot(0.45, 0.25)
    b = np.abs(u * 0.45 + v * 0.25) / np.hypot(0.45, 0.25)
    on = ((a < 0.05) | (b < 0.05)) & (np.abs(v) < 0.46) & (np.abs(u) < 0.30) & (np.abs(N['z']) > 0.7)
    colour = np.zeros(on.shape + (3,), np.float32)
    colour[on] = (0.03, 0.03, 0.04)
    return colour, on.astype(np.float32)


def dove_picture():
    """A white bird in flight, nose-left, after the profile of Jasta 18's: the far wing raised forward, the
    near wing swept up and back, a round head with its beak, a body, a fanned tail and a trailing foot.
    Drawn at four times its size and reduced, for smooth edges."""
    k = 4
    im = Image.new('RGBA', (330 * k, 265 * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    white = (244, 243, 238, 255)

    def poly(points, close=True):
        d.polygon([((x - 188) * k, (y - 90) * k) for x, y in points], fill=white)
    poly([(195, 128), (232, 128), (262, 158), (300, 200), (292, 228), (250, 205)])             # far wing
    poly([(292, 205), (330, 168), (385, 128), (450, 108), (512, 96), (488, 124), (470, 150),
          (450, 168), (432, 200), (392, 232), (352, 262)])                                       # near wing
    poly([(250, 232), (285, 214), (332, 218), (385, 250), (410, 290), (395, 312), (350, 290),
          (300, 268), (262, 252)])                                                               # body
    d.ellipse([(238 - 188) * k, (222 - 90) * k, (284 - 188) * k, (262 - 90) * k], fill=white)  # head
    poly([(246, 236), (212, 240), (244, 250)])                                                   # beak
    poly([(385, 255), (440, 240), (498, 222), (492, 236), (500, 252), (486, 266), (500, 282),
          (460, 288), (430, 298), (410, 300)])                                                   # fanned tail
    d.line([((330 - 188) * k, (345 - 90) * k), ((405 - 188) * k, (318 - 90) * k)], fill=white, width=5 * k)
    return im


DOVE = dove_picture()


def stamp(image, x0, x1, y0, y1, P, N):
    """An RGBA picture laid on both sides of the fuselage between x0 (aft) and x1 (nose), y0 (low) and y1
    (high), its left end toward the nose. Returns its colour and coverage."""
    a = np.asarray(image, np.float32) / 255
    h, w = a.shape[:2]
    t = (x1 - P['x']) / (x1 - x0)                 # the nose end first, on either side: a bird faces forward
    col = np.clip((t * (w - 1)).round().astype(int), 0, w - 1)
    row = np.clip(((y1 - P['y']) / (y1 - y0) * (h - 1)).round().astype(int), 0, h - 1)
    inside = (t >= 0) & (t <= 1) & (P['y'] >= y0) & (P['y'] <= y1) & (np.abs(N['z']) > 0.7)
    px = a[row, col]
    return px[..., :3], np.where(inside, px[..., 3], 0.0).astype(np.float32)


def dove(P, N):
    return stamp(DOVE, 0.10, 0.95, -0.22, 0.44, P, N)


def jacobs_cross(P, N):
    """Jacobs's fuselage cross on either side: a crisp white cross (about 0.5 m, its arms 0.15 wide) over a black
    field that covers the old black cross and its white border, with smooth edges."""
    cx, cy, half, arm, field = -0.69, 0.045, 0.255, 0.075, 0.34
    u, v = P['x'] - cx, P['y'] - cy
    soft = 0.004

    def inside(d):
        return np.clip(0.5 + d / soft, 0, 1)
    box = np.minimum(inside(field - np.abs(u)), inside(field - np.abs(v)))
    bars = np.maximum(np.minimum(inside(half - np.abs(u)), inside(arm - np.abs(v))),
                      np.minimum(inside(arm - np.abs(u)), inside(half - np.abs(v))))
    side = (np.abs(N['z']) > 0.7).astype(np.float32)
    cover = np.where(bars > 0.0, 1.0, box) * side
    colour = np.array(JET, np.float32) / 255 * (1 - bars[..., None]) + np.array(WHITE_CROSS, np.float32) / 255 * bars[..., None]
    return colour, cover.astype(np.float32)


# The factory's streaked finish, drawn on the model and not recoloured from the skin's own mottle: olive dope brushed
# by hand over clear-doped linen, in long strokes a brush wide that leave the linen showing between them, pale
# turquoise below. The photographs that settled its colours and the strokes' run are in aces-sources
# photos/fokker-dr1/sources.md.
# By the photographs of the replica 403/17 (carlson-403-streaks-side-struts-wheels.jpg) and Omaka's (c-omaka-foc.jpg):
# close, fine strokes of a dark green olive that hide most of the linen, and a light, even turquoise below.
STREAK, LINEN, TURQUOISE = (56, 68, 40), (140, 128, 84), (166, 214, 208)
RUDDER_WHITE = (226, 224, 214)
WINGS = r'/((t|m|l|g)wing|[lr]aileron)_top$'
UNDERSIDES = r'/((t|m|l|g)wing|[lr]aileron)_bottom$'
_NOISE = np.random.default_rng(1917).random((1024, 1024)).astype(np.float32)


def noise(u, v):
    """Smooth noise, 0 to 1, of a place: one cell a unit of u and of v."""
    return ndimage.map_coordinates(_NOISE, [np.mod(v, 1024.0), np.mod(u, 1024.0)], order=1, mode='grid-wrap')


_LEVELS = {}


def _level(cover):
    # the value that `cover` of the strokes' noise lies above, measured over a patch of its own: a skin's unused
    # texels all lie at one place, and would move it
    if cover not in _LEVELS:
        u, v = np.meshgrid(np.linspace(0.0, 6.0, 500), np.linspace(0.0, 30.0, 300))
        _LEVELS[cover] = None
        _LEVELS[cover] = float(np.quantile(_strokes(u, v)[0], 1.0 - cover))
    return _LEVELS[cover]


def _strokes(across, along):
    a = noise(across / 0.032, along / 0.55)
    b = noise(across / 0.014 + 311.0, along / 0.35 + 97.0)
    bristles = noise(across / 0.006 + 37.0, along / 0.22 + 511.0)
    heavy = noise(across / 0.32 + 701.0, along / 1.7 + 203.0)
    return 0.44 * a + 0.30 * b + 0.14 * bristles + 0.12 * heavy, bristles


def brushed(across, along, cover=0.88):
    """How much olive lies at each place, 0 to 1, and the bristles' fine lines: strokes five centimetres wide and
    most of a metre long, thinner ones among them, and a slow change in how heavily the painter laid them on.
    `across` and `along` are metres across the strokes and along them; `cover` is the share of the linen hidden."""
    d, bristles = _strokes(across, along)
    level = _level(cover)
    t = np.clip((d - level + 0.10) / 0.24, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t), bristles


def streaked(across, along):
    paint, bristles = brushed(across, along)
    olive = np.array(STREAK, np.float32) / 255
    linen = np.array(LINEN, np.float32) / 255
    # where the brush ran dry a thin wash of the olive still lies on the linen
    k = (0.34 + 0.66 * paint * (0.86 + 0.14 * bristles))[..., None]
    colour = (linen * (1 - k) + olive * k) * (0.96 + 0.08 * bristles[..., None])
    return colour.astype(np.float32), np.ones(across.shape, np.float32)


# The wings' two islands of upper surface in the skin, in texels of a sheet 2048 square (x0, x1): the upper wing's,
# and the one that the middle and lower wings share. Each runs the sheet's height, its span down the sheet, at
# SPAN metres a texel.
WING_ISLANDS = ((1255, 1535), (1536, 1745))
SPAN = 7.19 / 1356
# The wings' strokes lie 20 to 30 degrees off the chord, the same way on both sides (the photographs of Carlson's
# 403/17 and Omaka's replicas, photos/fokker-dr1/sources.md).
SLANT = 0.45


def wing_streaks(P, N):
    """Across each wing and the tailplane, a little aslant of the chord. The middle and lower wings' tops share
    their texels, and are of different spans and staggered, so no place on the model gives both the same paint:
    the wings' strokes are laid out on the skin instead, and the tailplane's and the axle wing's on the model."""
    h, w = P['x'].shape
    k = 2048.0 / w
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32) * k
    # (the tailplane's halves share their texels, each texel the place of one half or the other by turns: measured
    # from the middle outward, both halves give a texel the same paint, and the strokes run unbroken)
    across, along = np.abs(P['z']) + SLANT * P['x'], P['x'].copy()
    for n, (x0, x1) in enumerate(WING_ISLANDS):
        box = (X >= x0) & (X < x1) & (Y < 1470)
        m = box & (P['x'] > 0.5) & (N['y'] > 0.5)
        # which way the leading edge lies in the island
        ahead = np.sign(np.sum((X[m] - X[m].mean()) * (P['x'][m] - P['x'][m].mean()))) if m.any() else 1.0
        chord = (X - x0) * SPAN * ahead
        across = np.where(box, Y * SPAN + SLANT * chord + 50.0 * (n + 1), across)
        along = np.where(box, chord, along)
    return streaked(across, along)


def hull_streaks(P, N):
    # down the fuselage's sides, a little aslant, and across its decking
    # the strokes are measured round the fuselage, down a side and on across the decking, so that they meet at the
    # longerons
    # (the decking between the tailplane's halves takes the tailplane's strokes: its own, athwart, made a herringbone
    # against them)
    tail = (P['x'] < -1.05) & (N['y'] > 0.7)
    return streaked(np.where(tail, np.abs(P['z']) + SLANT * P['x'], P['x'] + 0.22 * P['y'] + 40.0),
                    np.where(tail, P['x'], P['y'] - np.abs(P['z'])))


def plain(colour, vary=0.035):
    """One paint, with a broad, faint unevenness and none of the skin's blotches."""
    def draw(P, N):
        n = noise(P['x'] / 0.35 + P['y'] * 9.0, P['z'] / 0.5 + 77.0) - 0.5
        c = np.array(colour, np.float32) / 255 * (1.0 + vary * n[..., None])
        return c.astype(np.float32), np.ones(n.shape, np.float32)
    return draw


def side_islands(X, Y):
    """The fuselage's two sides in the skin, and not its decking and belly, which lie lower in the sheet. The
    texels along a side's upper edge belong by turns to the side and to the decking's faces, so that a test of
    which way a texel faces leaves a comb of the old paint there, a zipper along the fuselage."""
    return Y < 1560 * len(X[0]) / 2048


NOT_HULL = r'/(metal/|rudder|elevator|hstab|under_carriage|wings/)|' + GAUGES


def hull_region(X, Y):
    """The fuselage's islands in the skin, with the texels along their edges that the model uses and the surfaces
    recipe gives to no part: a step that names the hull leaves the old paint in those, a dotted seam on the model."""
    k = len(X[0]) / 2048
    x, y = X / k, Y / k
    sides = (y >= 1040) & (y < 1500) & (x >= 120) & (x < 1185)
    # (from 400: the tailplane's island lies left of the decking's, and took the fuselage's strokes at its root,
    # a herringbone against its own)
    decks = (y >= 1560) & (y < 1900) & (x >= 400)
    dials = ((x >= 1510) & (x < 1840) & (y >= 1400) & (y < 1720)) | ((x >= 340) & (x < 630) & (y >= 1440) & (y < 1720))
    return (sides | decks) & ~dials


def hull_sides(X, Y):
    return hull_region(X, Y) & side_islands(X, Y)


def streaks():
    """The steps of the streaked finish: the upper surfaces and the fuselage's sides and decking streaked, every
    underside turquoise. The tailplane's and elevators' undersides share their tops' texels, and are streaked."""
    return [
        # every used texel of the wings' upper islands first, the ends of ailerons and tips that no part names too
        dict(op='draw', draw=wing_streaks, texels=lambda X, Y: (X >= WING_ISLANDS[0][0] * len(X[0]) / 2048) &
             (X < WING_ISLANDS[1][1] * len(X[0]) / 2048) & (Y < 1470 * len(X[0]) / 2048), not_parts=GAUGES),
        dict(op='draw', draw=wing_streaks, parts=WINGS + '|' + TAIL),
        # the hull's faces that lie apart from its islands, then the islands with their rims
        dict(op='draw', draw=hull_streaks, parts=HULL, where=above),
        dict(op='draw', draw=plain(TURQUOISE), parts=HULL, where=under),
        dict(op='draw', draw=hull_streaks, where=above, texels=hull_region, not_parts=NOT_HULL),
        dict(op='draw', draw=plain(TURQUOISE), parts=UNDERSIDES),
        dict(op='draw', draw=plain(TURQUOISE), where=under, texels=hull_region, not_parts=NOT_HULL),
    ]


# The fuselage's cross and the rudder's, measured on the skin's own (their middles and half their breadth, in
# metres, from the 1st to the 99th percentile of the black), which an upscale left with stepped edges.
CROSSES = {'hull': (-0.684, 0.045, 0.262), 'rudder': (-2.421, 0.436, 0.247)}


def iron_cross(where, field=None, border=0.0, ground=0.36, band=False):
    """A cross pattee drawn on either side of the fuselage or the rudder, its edges smooth: black, with a white
    `border` (metres) about it, on a square `field` of a colour (`ground` of a metre from its middle to its edge)
    or on the paint that is there."""
    cx, cy, half = CROSSES[where]
    waist, end = half * 0.30, half * 0.42
    soft = 0.003

    def shape(u, v, grow):
        def arm(d, w):
            t = np.clip((d - waist) / (half - waist), 0.0, 1.0)
            edge = waist + (end - waist) * t ** 1.6 + grow
            return np.minimum(np.clip(0.5 + (edge - w) / soft, 0, 1), np.clip(0.5 + (half + grow - d) / soft, 0, 1))
        return np.maximum(arm(np.abs(u), np.abs(v)), arm(np.abs(v), np.abs(u)))

    def draw(P, N):
        u, v = P['x'] - cx, P['y'] - cy
        black = shape(u, v, 0.0)
        white = shape(u, v, border) if border else np.zeros_like(black)
        cover = np.maximum(black, white)
        colour = np.empty(u.shape + (3,), np.float32)
        colour[:] = np.array(RUDDER_WHITE, np.float32) / 255
        if field is not None:
            box = np.minimum(np.clip(0.5 + (ground - np.abs(u)) / soft, 0, 1),
                             np.clip(0.5 + (ground - np.abs(v)) / soft, 0, 1))
            if band:        # the field alone, right round the fuselage
                box = np.clip(0.5 + (ground - np.abs(u)) / soft, 0, 1)
                black = white = np.zeros_like(black)
                cover = box
            colour[:] = np.array(field, np.float32) / 255
            cover = np.maximum(cover, box)
        colour = colour * (1 - black[..., None]) + np.array((0.075, 0.075, 0.08), np.float32) * black[..., None]
        return colour, cover.astype(np.float32)
    return draw


def crosses(field=RUDDER_WHITE, border=0.0, tail=True):
    """The fuselage's cross on its field, and the white rudder's."""
    # (the hull's faces that lie apart from its islands too: one showed as a bar of streaks in the field)
    out = [dict(op='draw', draw=iron_cross('hull', field, border), parts=HULL,
                where=lambda P, N: aft(P, N) & (np.abs(N['z']) > 0.7)),
           dict(op='draw', draw=iron_cross('hull', field, border), where=aft, texels=hull_sides, not_parts=NOT_HULL)]
    if field is not None:
        # the field goes on over the decking and under the belly, a band as the replicas of 403/17 wear it: cut off
        # at the longerons, its edge was a comb of the side's texels and the decking's
        out.append(dict(op='draw', draw=iron_cross('hull', field, border, band=True), where=aft,
                        texels=lambda X, Y: hull_region(X, Y) & ~side_islands(X, Y), not_parts=NOT_HULL))
    if tail:
        out += [dict(op='draw', draw=plain(RUDDER_WHITE, 0.02), parts=r'/fuselage/rudder$'),
                dict(op='draw', draw=iron_cross('rudder'), parts=r'/fuselage/rudder$')]
    return out


def band(lo, hi):
    return lambda P, N: (P['x'] >= lo) & (P['x'] < hi)


ABOUT = {
    'factory': "A Dr.I as Fokker delivered it in early 1918: olive-brown streaked over tan on the upper surfaces and "
               "sides, pale blue below, an olive-brown cowling, white cross fields and rudder. The default wears it.",
    'richthofen': "Manfred von Richthofen's 425/17, all red, with a white rudder.",
    'lothar': "Lothar von Richthofen's 454/17, March 1918: factory finish and pale blue, Jasta 11's red cowling, "
              "struts, legs and wheels, his yellow tail, the cross fields olive-brown.",
    'voss': "Werner Voss's F.I 103/17, September 1917: factory finish and pale blue, a yellow cowling with a face "
            "(and yellow wheel covers, which share its front ring).",
    'jacobs': "Josef Jacobs's Dr.I of Jasta 7, 1918: all black, with white crosses on the fuselage and a white rudder.",
    'jasta26': "A Dr.I of Jasta 26, 1918: black fuselage with white bands, a white X and the cross, a blue cowling, "
               "upper surfaces, struts and wheels, a pale tail.",
    'jasta18': "A Dr.I of Jasta 18, 1918: blue to the cockpit with a white dove, pale grey-white aft, blue upper "
               "surfaces, struts and wheels.",
}

# What the three factory finishes share: the default's red and olive become the factory's, its dark
# fuselage panels the darker, the undersides pale blue, the rudder white.
def factory_finish():
    return [
        dict(op='recolour', **{'from': RED}, to=FACTORY),
        dict(op='recolour', **{'from': OLIVE}, to=FACTORY),
        *panels(FACTORY_DARK),
        dict(op='recolour', **{'from': RED}, to=BLUE, parts=r'_bottom$|/fuselage/hull$', where=under),
        dict(op='recolour', **{'from': RED}, to=WHITE, parts=r'/fuselage/rudder$', where=rudder),
    ] + streaks()




def airframe(livery):
    """A livery's steps with the instruments' dials, which no livery changes, left out of any that names
    no part and no texels."""
    return {skin: [dict(st, not_parts=GAUGES) if 'parts' not in st and 'texels' not in st else st for st in steps]
            for skin, steps in livery.items()}


_LIVERIES = {
    'factory': {'dr1': factory_finish() + struts(STRUT_OLIVE, legs=STRUT_OLIVE) + [
        # the interplane struts in the undersides' turquoise, the cabanes and legs olive (Carlson's 403/17)
        dict(op='draw', draw=plain(STRUT_TURQUOISE), parts=r'/wing_strut_(left|right)$'),
        dict(op='field', to=WHITE, parts=HULL, where=lambda P, N: aft(P, N) & sides(P, N)),
        # the cowling, the engine cover, wing mount and skid plate, and the wheel covers (its front ring's disc)
        dict(op='fill', to=OLIVE_BROWN, contrast=0.3,
             parts=r'/metal/(cowling(#\d+)?|engine_cover|engine_skitplate|wing_mount)$|/disk_[lr][io]$'),
        ] + crosses() + [dict(op='bleed', radius=24)]},
    'richthofen': {'dr1': [
        dict(op='recolour', **{'from': OLIVE}, to=RED),
        *panels(RED, contrast=0.5),
        dict(op='recolour', **{'from': BLUE}, to=RED),
        dict(op='recolour', **{'from': RED}, to=WHITE, parts=r'/fuselage/rudder$', where=rudder),
    ] + bare_metal(RED) + struts(RED, legs=RED) + crosses() + [dict(op='bleed', radius=24)]},
    'lothar': {'dr1': factory_finish() + [
        # Jasta 11's red: the cowling, the wheel covers, the struts and the legs.
        dict(op='recolour', **{'from': RED}, to=RED, where=cowl),
        dict(op='recolour', **{'from': RED}, to=RED, parts=r'/disk_[lr][io]$'),
    ] + struts(RED, legs=RED) + [
        # His yellow: the fuselage aft of the cockpit, all round, and the tail.
        dict(op='recolour', **{'from': RED}, to=YELLOW, parts=HULL, where=aft),
        dict(op='recolour', **{'from': RED}, to=YELLOW, parts=r'/(hstab|left_elevator|right_elevator|rudder)$'),
        dict(op='draw', draw=iron_cross('hull', STREAK, 0.03), where=aft, texels=hull_sides, not_parts=NOT_HULL),
        dict(op='draw', draw=iron_cross('rudder', STREAK, 0.03, ground=0.31), parts=r'/fuselage/rudder$'),
    ] + [dict(op='bleed', radius=24)]},
    'voss': {'dr1': factory_finish() + struts(STRUT_OLIVE, legs=STRUT_OLIVE) + [
        dict(op='field', to=WHITE, parts=HULL, where=lambda P, N: aft(P, N) & sides(P, N)),
        dict(op='recolour', **{'from': RED}, to=YELLOW, where=cowl),
        # The cowling's front ring is the wheel covers' disc: yellow, so the wheel covers are too.
        dict(op='recolour', **{'from': RED}, to=YELLOW, parts=r'/disk_[lr][io]$'),
        dict(op='draw', draw=voss_face, where=cowl),
    ] + crosses() + [dict(op='bleed', radius=24)]},
    'jacobs': {'dr1': [
        dict(op='recolour', **{'from': RED}, to=JET),
        dict(op='recolour', **{'from': OLIVE}, to=JET),
        *panels(JET),
        dict(op='recolour', **{'from': BLUE}, to=JET),
        dict(op='recolour', **{'from': RED}, to=WHITE, parts=r'/fuselage/rudder$', where=rudder),
        # White crosses on black: drawn crisp over a black field that covers each old cross and its border.
        dict(op='draw', draw=jacobs_cross, parts=HULL, where=lambda P, N: aft(P, N) & sides(P, N)),
    ] + bare_metal(JET) + struts(JET, legs=JET) + crosses()[1:] + [dict(op='bleed', radius=24)]},
    'jasta26': {'dr1': [
        dict(op='recolour', **{'from': RED}, to=BLAU),
        dict(op='recolour', **{'from': OLIVE}, to=BLAU),
        *panels(JET),
        # The fuselage's bands, from the nose: black, the white X, black, the white cross, black, pale.
        dict(op='recolour', **{'from': RED}, to=JET, parts=HULL, where=band(-1.80, 2.47)),
        *panels(JET, where=band(-1.80, 2.47)),
        dict(op='recolour', **{'from': RED}, to=WHITE, parts=HULL, where=band(0.30, 1.11)),
        *panels(WHITE, where=band(0.30, 1.11)),
        dict(op='recolour', **{'from': RED}, to=WHITE, parts=HULL, where=band(-1.14, -0.40)),
        dict(op='recolour', **{'from': RED}, to=PALE, parts=HULL, where=band(-9.0, -1.80)),
        dict(op='recolour', **{'from': RED}, to=PALE, parts=r'/(hstab|left_elevator|right_elevator)$'),
        dict(op='recolour', **{'from': RED}, to=BLUE, parts=r'_bottom$|/fuselage/hull$', where=under),
        dict(op='recolour', **{'from': RED}, to=WHITE, parts=r'/fuselage/rudder$', where=rudder),
        dict(op='field', to=WHITE, parts=HULL, where=lambda P, N: band(-1.14, -0.40)(P, N) & sides(P, N)),
        dict(op='draw', draw=jasta26_x, parts=HULL, where=sides),
    ] + struts(BLAU, legs=BLAU) + crosses(field=None) + [dict(op='bleed', radius=24)]},
    'jasta18': {'dr1': [
        dict(op='recolour', **{'from': RED}, to=BLAU),
        dict(op='recolour', **{'from': OLIVE}, to=BLAU),
        *panels(BLAU),
        dict(op='recolour', **{'from': RED}, to=PALE, parts=HULL, where=aft),
        dict(op='recolour', **{'from': RED}, to=PALE, parts=r'/(hstab|left_elevator|right_elevator)$'),
        dict(op='recolour', **{'from': RED}, to=BLUE, parts=r'_bottom$|/fuselage/hull$', where=under),
        dict(op='recolour', **{'from': RED}, to=WHITE, parts=r'/fuselage/rudder$', where=rudder),
        dict(op='draw', draw=dove, parts=HULL, where=sides),
    ] + struts(BLAU, legs=BLAU) + crosses(field=None, border=0.03) + [dict(op='bleed', radius=24)]},
}

LIVERIES = {name: airframe(skins) for name, skins in _LIVERIES.items()}
