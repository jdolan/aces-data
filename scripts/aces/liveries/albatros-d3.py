"""The Albatros D.III's liveries: see aclivery.py. Each is one of FlightGear's, painted whole by its author on the
model's own layout, a fuselage (fuse) and a wing (wings1) texture: each is its upscale (scripts/aces/aircraft/
albatros-d3/upscale.sh) as paint.py there paints it again, laid over the clean skin, and acdetail.py wears it as it
wears the default. The clean skins are the bare airframe's (surfaces/albatros-d3.py), with no cross, serial or
emblem, so that no livery's markings stand in the relief or the grime that every livery shares. The default wears
factory-2, DEFAULT_LIVERY: a plain machine, with no serial."""
import math, os, sys
import numpy as np
import marks
_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
sys.path.insert(0, os.path.join(_ROOT, 'tools', 'aircraftfu'))
from original import original   # the originals: the public folder, then aces-data-private

AIRCRAFT = 'albatros-d3'
# aircraft/albatros-d3/paint.py's sheets: FlightGear's upscales, painted again
UP = os.environ.get('ACES_CLEAN', os.path.join(os.environ.get('ACES_OUT', os.path.join(_ROOT, 'build', 'aircraft')), 'albatros-d3.clean'))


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

ABOUT['voss'] = ("Werner Voss's Albatros D.III of Jasta Boelcke, spring 1917: a varnished fuselage with a red heart "
                 "and a green wreath. The good-luck sign that he painted in the wreath is left out.")
LIVERIES['voss'] = whole('vossfuses', 'vosswings')

# Richthofen's: solid red paint over the plain machine's sheet, as the Dr.I and the D.Va wear it, the crosses drawn
# crisp from the plain sheet's own (black, with a thin white border), the wings the default's. One line turns the
# wings red: set RICH_WINGS to 'mvrwings' (the package's thin red glaze over its old camouflage), or paint them solid.
RED = (168, 30, 28)
RICH_WINGS = 'basewings2'
BORDER = 6          # texels of 2048: the white border's width about each cross
ABOUT['richthofen'] = ("Manfred von Richthofen's red Albatros D.III of Jasta 11, spring 1917: the fuselage, fin, tail, "
                       "spinner and wheel covers in solid red, the wings in the factory's green and brown above and "
                       "pale blue below, as J. F. Miller's book on his aircraft is quoted as saying; the struts keep "
                       "the grey-green. How the crosses looked under the red isn't settled: they are drawn black with "
                       "a thin white border, as on the D.Va.")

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


def crosses_of_plain(X, Y):
    """The texels of the crosses' black, from the plain machine's sheet, within the crosses' fields; and the texels
    of the white border about them."""
    from PIL import Image
    from scipy import ndimage
    plain = Image.open(os.path.expanduser(os.path.join(UP, 'plain.png'))).convert('L')
    plain = np.asarray(plain.resize((X.shape[1], X.shape[0]), Image.LANCZOS), np.float32)
    k = X.shape[1] / 2048
    black = fields(X, Y) & (plain < 90)
    black = ndimage.binary_opening(black, iterations=2)
    grown = ndimage.binary_dilation(black, iterations=max(1, round(BORDER * k)))
    return black, grown & ~black


def rich_black(X, Y):
    return crosses_of_plain(X, Y)[0]


def rich_border(X, Y):
    return crosses_of_plain(X, Y)[1]


def rich_paint(X, Y):
    black, border = crosses_of_plain(X, Y)
    return ~(black | border)


CLOTH = r'/(elevator|rudder)$'


def skid_fin(P, N):
    return (np.abs(N['z']) > 0.9) & (P['x'] < -1.7) & (P['y'] > -0.40)


LIVERIES['richthofen'] = {
    'fuse': [
        dict(op='image', image=os.path.join(UP, 'plain.png')),
        # all of the sheet but the cloth and the skid, so that no wood is left at the fuselage's join with the tail
        dict(op='fill', to=RED, contrast=0.3, not_parts=CLOTH + '|/tailskid$', texels=rich_paint),
        dict(op='fill', to=RED, contrast=0, parts=CLOTH, texels=rich_paint),
        # the small fin under the tail and the skid's post, which are the skid's object: the sides of its plate, in red;
        # the skid itself, below, stays wood and iron
        dict(op='fill', to=RED, contrast=0.3, parts=r'/tailskid$', where=skid_fin),
        dict(op='fill', to=WHITE, contrast=0, texels=rich_border),
        dict(op='fill', to=(30, 28, 26), contrast=0, texels=rich_black),
    ],
    'wings1': [dict(op='image', image=os.path.join(UP, RICH_WINGS + '.png'))],
    'int-wood': [dict(op='fill', to=RED, contrast=0.3, texels=wheel_cover())],
}
