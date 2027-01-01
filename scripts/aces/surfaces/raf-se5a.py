"""The RAF S.E.5a: what each of its parts is made of, and how each looks. See acsurfaces.py."""
import os, sys
import numpy as np
from common import CLASSES, TAPE, COAMING
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'liveries'))
import marks

# The fuselage's linen read as stucco: its relief was the source's painted mottle, raised. Less of it, on the wings too.
CLASSES = dict(CLASSES, fabric=dict(CLASSES['fabric'], detail=1.5), ribbed=dict(CLASSES['ribbed'], detail=3.0))

AIRCRAFT = 'raf-se5a'

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.143 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
ROUGHNESS = 1.25

# FGAddon's RAF-S-E-5/Models, converted as target/aces/docs/models-raf-se5a.txt says. The
# instruments' faces take textures of their own, flat.
SOURCE = '~/Coding/aces-sources/se5a/dl/x/RAF-S-E-5/Models'
FILES = [('se5.ac', 'se5'), ('Interior/interior.ac', 'interior'), ('Interior/Panel/panel.ac', 'panel'),
         ('Effects/Weapons/3D/gun.ac', 'gun')]
DROPS = [r'^se5/(propblur|propdisc)$', r'/HDR[^/]*$']

SKINS = {
    'texture': dict(
        source='texture.png', material='aircraft/raf-se5a/texture', diffuse=SOURCE + '/texture.png',
        aliases=['aircraft/raf-se5a/texture_cowl'],                     # finishes.py's nose panels, which keep the skin
        rewooded=True,                                                  # parts.py took the struts, wires, wheels and pipes
        rules=[
            (r'/(ailes[HB2]|aileron[DG][BH]|derive|direction|profondeur)$', 'ribbed'),
            (r'/fuselage$', 'fabric'),
            (r'/(capot|trous|bol|bouchon|air|moteur|echapes|tourvitres)$', 'metal'),
            (r'/roue[DG]$', 'tyre'),
            (r'/helice$', 'prop'),
            (r'.', 'strut'),
        ],
        ribs=[
            dict(TAPE, name='upper wing', objects=r'/(ailesH|aileron[DG]H)$', span='z', mirror=True, spacing=0.30,
                 offset=0.0),
            dict(TAPE, name='lower wing', objects=r'/(ailesB|aileron[DG]B)$', span='z', mirror=True, spacing=0.30,
                 offset=0.30),
            dict(TAPE, name='tailplane and elevator', objects=r'/(ailes2|profondeur)$', span='z', mirror=True,
                 spacing=0.22, offset=0.0),
            # nearly flat on the Shuttleworth machine, F904 (photos/raf-se5a/f904-ground-rear-wing-top.jpg), where the
            # wings' ribs stand as ridges: a third of the wings' strength
            dict(TAPE, name='fin and rudder', objects=r'/(derive|direction)$', span='y', spacing=0.2, offset=0.0,
                 strength=0.8),
        ],
    ),
    # the cockpit's walls wear the shared pine (aircraft/raf-se5a/cockpit.py): the interior's skin is gone
    'panel': dict(source='Interior/Panel/panel.png', material='aircraft/raf-se5a/panel', rules=[(r'.', 'interior')]),
}

# The dope and the roundels, drawn into the source and the remade diffuse (acsurfaces.py's MARKS). The model's khaki is
# a bright mustard, blotched, with a heavy soot stain down each side; the surviving machines' PC10 is far darker: a
# chocolate brown on the Shuttleworth Collection's F904 (photos/raf-se5a/f904-ground-rear-wing-top.jpg,
# f904-fuselage-serial-lacing.jpg), an olive khaki on the RAF Museum's F938 (f938-side-underside.jpg). PC10 here lies
# between them, laid over the model's paint so that some of its mottle stays. The roundels were 89 texels in radius
# with stepped edges: drawn again where they were, with the thin white ring that an upper surface's has.
PC10 = (43, 33, 24)             # a dark chocolate, as F904 wears it (f904-ground-side.jpg); it draws far lighter
PANEL = (36, 35, 33)            # the engine bay's metal panels: a dark grey brown (f904-cowling-panel.jpg)
CREAM = (196, 184, 152)         # clear-doped linen, underneath (f904-flying-underside.jpg)
BLUE, WHITE, RED = (40, 54, 108), (228, 226, 218), (188, 44, 38)
BAY = 1.75                      # the fuselage forward of this is metal, as aircraft/raf-se5a/finishes.py has it


def flat(rgb, cover):
    return marks.colours(rgb, cover.shape), cover.astype(np.float32)


def dope(P, N):
    """PC10 over the fuselage, the panels' paint over the engine bay, and the roundel on each side that every
    S.E.5a wore, where McCudden's livery lays its own (liveries/raf-se5a.py)."""
    x = P['x']
    R = 0.205
    return marks.layers(flat(PC10, np.full(x.shape, 0.82)), flat(PANEL, np.where(x > BAY, 0.9, 0.0)),
                        *[marks.disc(P, N, -1.40, 0.11, r, rgb) for r, rgb in ((R, BLUE), (R * 0.66, WHITE), (R * 0.33, RED))])


def fin(P, N):
    return flat(PC10, np.full(P['x'].shape, 0.97))


def surfaces(P, N):
    """PC10 over what faces up of the wings and the tail; clear-doped cream over what faces down, where the model's
    paint is a mottled grey with a dark line about every edge. The ribs and the two spars show through the cream as
    shadows, as light through the linen shows them (photos/raf-se5a/f904-flying-underside.jpg)."""
    x, y, z = P['x'], P['y'], np.abs(P['z'])
    up = N['y'] > 0
    tail = x < -2.0
    pitch = np.where(tail, 0.22, 0.30)
    rib = marks.cover(0.011 - np.abs((z + pitch / 2) % pitch - pitch / 2), 0.006)
    lead = np.where(y > 0.9, 2.13, 1.64)                        # the wings' leading edges: upper, lower
    spar = np.maximum(marks.cover(0.02 - np.abs(x - (lead - 0.22)), 0.01), marks.cover(0.02 - np.abs(x - (lead - 0.98)), 0.01))
    shadow = np.where(up, 0.0, np.maximum(0.42 * rib, np.where(tail, 0.0, 0.3 * spar)))
    return marks.layers(flat(PC10, np.where(up, 0.82, 0.0)), flat(CREAM, np.where(up, 0.0, 0.9)),
                        flat(tuple(0.6 * c for c in CREAM), shadow))


def rudder(P, N):
    """The rudder's stripes again, in thirds of its chord: blue at the post, white, red at the trailing edge. The
    model's had the fin's bands and rivets through them."""
    x = P['x']
    return marks.layers(*[flat(rgb, 0.9 * marks.cover(np.minimum(x - a, b - x), 0.006))
                          for a, b, rgb in ((-2.88, -2.70, BLUE), (-3.03, -2.88, WHITE), (-3.20, -3.03, RED))])


def rings(P, facing, x, z, radii):
    d = np.minimum(np.hypot(P['x'] - x, P['z'] - z), np.hypot(P['x'] - x, P['z'] + z))
    return marks.layers(*[(marks.colours(rgb, d.shape), np.where(facing, marks.cover(r - d), 0).astype(np.float32))
                          for r, rgb in radii])


def roundels_above(P, N):
    """The upper wing's, 1.09 m across with its white ring."""
    return rings(P, (N['y'] > 0.5) & (P['y'] > 0.9), 1.372, 2.823,
                 ((0.60, PC10), (0.545, WHITE), (0.515, BLUE), (0.335, WHITE), (0.165, RED)))      # PC10 over the old one's edge


def roundels_below(P, N):
    """The lower wing's, under it, with no ring on the clear-doped linen."""
    return rings(P, (N['y'] < -0.5) & (P['y'] < 0.1), 0.884, 2.825,
                 ((0.60, CREAM), (0.545, BLUE), (0.355, WHITE), (0.175, RED)))


MARKS = {'texture': [
    dict(op='draw', draw=dope, parts=r'/fuselage$'),
    dict(op='draw', draw=fin, parts=r'/derive$'),
    dict(op='draw', draw=rudder, parts=r'/direction$'),
    dict(op='draw', draw=surfaces, parts=r'/(ailes[HB2]|aileron[DG][BH]|profondeur)$'),
    dict(op='draw', draw=roundels_above, parts=r'/(ailesH|aileron[DG]H)$'),
    dict(op='draw', draw=roundels_below, parts=r'/(ailesB|aileron[DG]B)$'),
]}

# The Vickers on the fuselage is FlightGear's Sopwith Camel's (vickersMG-ver6.ac): its textures are the Camel's,
# which target/aces/docs/models-raf-se5a.txt says were appended, so their sources are that aircraft's.
CAMEL = '../../../../../camel-dl/x/sopwithCamel/Models/Textures/'
# and its classes, as the Camel's recipe has them.
CLASSES = dict(
    CLASSES,
    varnish=dict(detail=5.5, spec=0.45, grime=0.4),
    alloy=dict(detail=6.0, spec=0.8, grime=0.25),
    cast=dict(detail=6.0, spec=0.5, grime=0.4),
)
TEXTURES = {
    'wood1': dict(source=CAMEL + 'wood1.rgb', cls='varnish'),
    'brushed_alloy': dict(source=CAMEL + 'brushed_alloy.rgb', cls='alloy'),
    'brushed_brass2': dict(source=CAMEL + 'brushed_brass2.rgb', cls='alloy'),
    'bolt-m8': dict(source=CAMEL + 'bolt-M8.rgb', cls='cast'),
    'rivet_888888': dict(source=CAMEL + 'rivet.rgb', cls='cast'),
}

# The cockpit's padded rim (interior/inttour), in leather of its own (acleather.py).
RIMS = [dict(name='cockpit', material='interior', skin='interior', objects=r'/inttour$')]

# The fin's lower part, under the fuselage, is painted as wood, apart from the fin's linen.
REGIONS = [dict(skin='texture', rect=(1350, 1620, 1790, 1960), cls='strut')]

UNIFORM = dict({k: 0.6 for k in ('ai', 'alt', 'asi', 'tach', 'vsi')}, palette=0.5)

MATERIALS = [
    # the skin's and the cowl's own materials are written last, by aircraft/raf-se5a/relief.py, whose maps are made for
    # roughness 1 and specularity 2.75; these agree with it
    (r'texture(-[A-Za-z0-9_-]+)?', dict(roughness=1.0, hardness=1.56, specularity=2.75)),      # and its liveries'
    (r'.*glass.*', dict(roughness=0.0, hardness=3.0, specularity=6.0)),
    (r'texture_cowl(-[A-Za-z0-9_-]+)?', dict(roughness=1.0, hardness=1.5, specularity=2.75)),
    (r'interior', dict(hardness=2.0, specularity=1.5)),
    (r'panel', dict(roughness=1.36, hardness=1.58, specularity=1.04)),
    (r'gunsteel', dict(roughness=0.7, hardness=1.5, specularity=2.0)),                # acgunmetal.py's
    (r'radiator', dict(roughness=1.25, hardness=1.5, specularity=2.0)),               # engine_bay.py's
    (r'dope', dict(roughness=1.0, hardness=1.56, specularity=2.18)),                  # parts.py's
    (r'exhaust', dict(roughness=1.0, hardness=1.0, specularity=1.5)),
    (r'propeller', dict(roughness=0.75, hardness=1.25, specularity=3.0)),
    (r'valvecover', dict(roughness=1.0, hardness=1.5, specularity=2.0)),
    (r'noseshell|fillercap', dict(roughness=1.0, hardness=1.5, specularity=2.0)),
    (r'ai|alt|asi|tach|vsi', dict(roughness=0.0, hardness=2.0, specularity=2.0)),
    (r'wood1(_[0-9a-f]{6})?', dict(hardness=2.5, specularity=2.0, normalmap='wood1', specularmap='wood1')),
    (r'brushed_alloy(_[0-9a-f]{6})?', dict(hardness=4.0, specularity=3.0, normalmap='brushed_alloy',
                                           specularmap='brushed_alloy')),
    (r'brushed_brass2(_[0-9a-f]{6})?', dict(hardness=4.0, specularity=3.0, normalmap='brushed_brass2',
                                            specularmap='brushed_brass2')),
    (r'bolt-m8(_[0-9a-f]{6})?', dict(hardness=3.0, specularity=2.0, normalmap='bolt-m8', specularmap='bolt-m8')),
    (r'rivet_888888', dict(hardness=3.0, specularity=2.0)),
    (r'palette', dict(roughness=0.0, hardness=3.0, specularity=2.0)),
    COAMING,
]
