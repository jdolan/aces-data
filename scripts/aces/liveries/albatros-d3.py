"""The Albatros D.III's liveries: see aclivery.py. Each is one of FlightGear's, painted whole by its author on the
model's own layout, a fuselage (fuse) and a wing (wings1) texture: each is its upscale (scripts/aces/aircraft/
albatros-d3/upscale.sh), laid over the clean skin, and acdetail.py wears it as it wears the default. The clean
fuselage is the factory livery's (surfaces/albatros-d3.py), so that no livery's markings stand in the relief or the
grime that every livery shares. The default wears factory-2, DEFAULT_LIVERY."""
import math, os
import numpy as np
import marks

AIRCRAFT = 'albatros-d3'
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'albatros-d3', 'up')


def whole(fuse, wings):
    """A livery of FlightGear's fuselage and wing textures, by their upscales' names."""
    return {'fuse': [dict(op='image', image=os.path.join(UP, fuse + '.png'))],
            'wings1': [dict(op='image', image=os.path.join(UP, wings + '.png'))]}


ABOUT, LIVERIES = {}, {}

ABOUT['krefft'] = ("An Albatros D.III of Jasta 11, spring 1917, probably Konstantin Krefft's, the Staffel's technical "
                   "officer: a red nose, a red snake line along the sides and top of a varnished fuselage, and a "
                   "red-edged white band. The model's own paint; its D.2958 is the decal sheets' serial for this "
                   "machine, which is disputed, as is its pilot.")
LIVERIES['krefft'] = whole('fuse', 'wings1')

ABOUT['richthofen'] = ("Manfred von Richthofen's red Albatros D.III of Jasta 11, spring 1917, as FlightGear's livery paints "
                       "it: red all over but the wings' pale blue undersides, the crosses kept.")
LIVERIES['richthofen'] = whole('mvrfuses', 'mvrwings')

ABOUT['jasta5'] = ("An Albatros D.III of Jasta 5: a varnished fuselage, the tail green, edged in red, with blue and white "
                   "Bavarian lozenges on the fin and rudder.")
LIVERIES['jasta5'] = whole('Jasta5F', 'Jasta5W')

ABOUT['factory'] = ("The Albatros D.III as it left the factory: a varnished fuselage, and the wings green and mauve above "
                    "and pale blue below.")
LIVERIES['factory'] = whole('basefuses', 'basewings')

ABOUT['factory-2'] = ("The Albatros D.III as it left the factory, with its wings green and brown above and pale blue "
                      "below.")
LIVERIES['factory-2'] = whole('basefuses2', 'basewings2')
DEFAULT_LIVERY = 'factory-2'

ABOUT['voss'] = ("Werner Voss's Albatros D.III of Jasta Boelcke, spring 1917: a varnished fuselage with a red heart, "
                 "and a white swastika, the old good-luck sign, in a green wreath.")
LIVERIES['voss'] = whole('vossfuses', 'vosswings')

SCARLET, WHITE = (192, 30, 38), (236, 234, 226)
STRIPE, LEAN = 0.30, 30.0        # metres across a stripe; degrees from upright, its top forward
# fuse, in texels of its 2048: the crosses' white fields (centre x, y, half), on the fuselage's sides and the fin's,
# and the factory serial and the fin's emblem, painted out
CROSS_FIELDS = [(1377, 451, 92), (1375, 841, 92), (1842, 241, 113), (1840, 631, 113)]
OLD_MARKS = [(1550, 250, 1750, 315), (1560, 635, 1750, 700), (1898, 138, 1970, 188), (1896, 528, 1968, 578)]
WHEEL = (1101.5 / 2044, 1440.5 / 2048, 225 / 2044)   # int-wood: the wheel cover's centre and radius, of the skin's size


def fields(X, Y):
    """The texels of the crosses' square fields."""
    k = X.shape[1] / 2048
    m = np.zeros(X.shape, bool)
    for cx, cy, half in CROSS_FIELDS:
        m |= (np.abs(X - cx * k) < half * k) & (np.abs(Y - cy * k) < half * k)
    return m


def old_marks(X, Y):
    k = X.shape[1] / 2048
    m = np.zeros(X.shape, bool)
    for x0, y0, x1, y1 in OLD_MARKS:
        m |= (X >= x0 * k) & (X < x1 * k) & (Y >= y0 * k) & (Y < y1 * k)
    return m


def candy_stripes(P, N):
    """Red and white stripes, STRIPE wide, slanting LEAN degrees from upright with their tops forward,
    the same on both sides: the planes they lie in cut the fuselage, fin and tailplane alike."""
    a = math.radians(LEAN)
    s = np.mod(P['x'] * math.cos(a) - P['y'] * math.sin(a), 2 * STRIPE)
    sd = np.where(s < STRIPE, np.minimum(s, STRIPE - s), -np.minimum(s - STRIPE, 2 * STRIPE - s))
    red, white = marks.colours(SCARLET, P['x'].shape), marks.colours(WHITE, P['x'].shape)
    c = marks.cover(sd)
    return red * c[..., None] + white * (1 - c[..., None]), np.ones(P['x'].shape, np.float32)


def candy_white(P, N):
    """The stripes' white, for the crosses' fields."""
    return marks.colours(WHITE, P['x'].shape), np.ones(P['x'].shape, np.float32)


def wheel_cover(band=None):
    """The wheel cover's texels (both wheels share them), or those of a band `band` of its diameter wide,
    through the hub from lower left to upper right."""
    def f(X, Y):
        h, w = X.shape
        cx, cy, r = WHEEL[0] * w, WHEEL[1] * h, WHEEL[2] * w
        m = np.hypot(X - cx, Y - cy) < r
        if band:
            m &= np.abs((X - cx) + (Y - cy)) / math.sqrt(2) < band * r
        return m
    return f


ABOUT['candy-cane'] = ("An OAW-built Albatros D.III in red and white diagonal stripes from the spinner to the rudder, the "
                       "crosses on white fields, as on the box of Roden's kit 608, after a period profile. Its unit and "
                       "pilot are uncertain, and its stripes may have been black and white.")
STRIPED = r'/(fuselage|fin|rudder|stabilizer|elevator)$'
LIVERIES['candy-cane'] = {
    'fuse': [
        dict(op='erase', texels=old_marks, soften=9, grain=True),
        dict(op='draw', draw=candy_stripes, parts=STRIPED, texels=lambda X, Y: ~fields(X, Y), shade=0.55,
             contrast=0.6),
        dict(op='draw', draw=candy_white, parts=STRIPED, texels=fields, select=lambda rgb: rgb.max(-1) > 0.25,
             shade=0.55, contrast=0.6),
        dict(op='fill', to=SCARLET, parts=r'/spinner$', contrast=0.6),
    ],
    'int-wood': [
        dict(op='recolour', **{'from': (150, 40, 38)}, to=WHITE, tol=40, contrast=0.5, texels=wheel_cover()),
        dict(op='recolour', **{'from': (150, 40, 38)}, to=SCARLET, tol=40, contrast=0.5, texels=wheel_cover(0.3)),
    ],
}
