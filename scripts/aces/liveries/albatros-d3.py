"""The Albatros D.III's liveries: see aclivery.py. Each is one of FlightGear's, painted whole by its author on the
model's own layout, a fuselage (fuse) and a wing (wings1) texture: each is its upscale (scripts/aces/aircraft/
albatros-d3/upscale.sh) as paint.py there paints it again, laid over the clean skin, and acdetail.py wears it as it
wears the default. The clean skins are the bare airframe's (surfaces/albatros-d3.py), with no cross, serial or
emblem, so that no livery's markings stand in the relief or the grime that every livery shares. The default wears
factory-2, DEFAULT_LIVERY: a plain machine, with no serial."""
import math, os
import numpy as np
import marks

AIRCRAFT = 'albatros-d3'
# aircraft/albatros-d3/paint.py's sheets: FlightGear's upscales, painted again
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'albatros-d3', 'clean')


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
LIVERIES['factory-2'] = whole('plain', 'basewings2')
DEFAULT_LIVERY = 'factory-2'

ABOUT['voss'] = ("Werner Voss's Albatros D.III of Jasta Boelcke, spring 1917: a varnished fuselage with a red heart, "
                 "and a white swastika, the old good-luck sign, in a green wreath.")
LIVERIES['voss'] = whole('vossfuses', 'vosswings')

SCARLET, WHITE = (192, 30, 38), (236, 234, 226)
STRIPE, LEAN = 0.30, 30.0        # metres across a stripe; degrees from upright, its top forward
# fuse, in texels of its 2048: the crosses' white fields (centre x, y, half), on the fuselage's sides and the
# rudder's (paint.py prints where it draws the rudder's cross)
CROSS_FIELDS = [(1377, 451, 92), (1375, 841, 92), (1929, 267, 80), (1929, 657, 80)]
WHEEL = (1101.5 / 2044, 1440.5 / 2048, 225 / 2044)   # int-wood: the wheel cover's centre and radius, of the skin's size


def fields(X, Y):
    """The texels of the crosses' square fields."""
    k = X.shape[1] / 2048
    m = np.zeros(X.shape, bool)
    for cx, cy, half in CROSS_FIELDS:
        m |= (np.abs(X - cx * k) < half * k) & (np.abs(Y - cy * k) < half * k)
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


def white_fields(X, Y):
    """The crosses' fields but the crosses themselves, as the plain machine's sheet paints them: a step's `select`
    sees the clean skin, which has no cross."""
    from PIL import Image
    plain = Image.open(os.path.expanduser(os.path.join(UP, 'plain.png'))).convert('L')
    plain = np.asarray(plain.resize((X.shape[1], X.shape[0]), Image.LANCZOS), np.float32) / 255
    return fields(X, Y) & (plain > 0.25)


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
SHADE = 0.40        # the varnished plywood's brightness, which the stripes' light and dark are taken against
LIVERIES['candy-cane'] = {
    'fuse': [
        # the plain machine, for its crosses, then the stripes about their fields, and the fields in white
        dict(op='image', image=os.path.join(UP, 'plain.png')),
        dict(op='draw', draw=candy_stripes, parts=STRIPED, texels=lambda X, Y: ~fields(X, Y), shade=SHADE,
             contrast=0.6),
        dict(op='draw', draw=candy_white, parts=STRIPED, texels=white_fields),
        dict(op='fill', to=SCARLET, parts=r'/spinner$', contrast=0.6),
    ],
    'int-wood': [
        dict(op='fill', to=WHITE, contrast=0.5, texels=wheel_cover()),
        dict(op='fill', to=SCARLET, contrast=0.5, texels=wheel_cover(0.3)),
    ],
}
