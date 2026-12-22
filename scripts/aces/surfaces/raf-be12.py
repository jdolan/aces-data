"""The R.A.F. B.E.12: what each of its parts is made of, and how each looks. See acsurfaces.py."""
import os
from common import CLASSES, ridge, COAMING

AIRCRAFT = 'raf-be12'

# The relief as the engine draws it: the maps' slopes times this.
ROUGHNESS = 2

# FGMEMBERS-NONGPL's RAF-BE12/Models, converted as target/aces/docs/models-raf-be12.txt says. Its
# fuselage, tail skid, wheels, undercarriage, engine and propeller are be12_fuse.png, its wings, tail
# surfaces, struts and rigging be12_wings.png, and its cockpit cockpit_1.png (the frame) and
# cockpit_2.png (the seat, the tank and the controls). Its fuselage is linen over a wooden frame, with
# the cowl and the engine's fairings in metal; its wings and tail are linen over ribs.
SOURCE = '~/Coding/aces-sources/raf-be12/dl/Models'
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'raf-be12', 'up')
FILES = [('rafbe12.ac', 'rafbe12')]
DROPS = [r'^rafbe12/propdisk$']

SKINS = {
    'be12_fuse': dict(
        source='be12_fuse.png', material='aircraft/raf-be12/be12_fuse', diffuse=UP + '/be12_fuse.png',
        rules=[
            (r'/(leftwheel|rightwheel)$', 'tyre'),
            (r'/propeller$', 'prop'),
            (r'/(hisso|prophub|propbol|axle|carbfairing|coverfairings|aux-tank)$', 'metal'),
            (r'/(LG-struts|LGspreader|tailskid|tailstrut|LewisStand|auxtank-fuelline|windshieldframe)$', 'strut'),
            (r'/(upelev-cables|lowelev-cables|Rrudd-cable|Lrudd-cable|ruddhorn|elevhorns)$', 'strut'),
            (r'.', 'fabric'),
        ],
    ),
    'be12_wings': dict(
        source='be12_wings.png', material='aircraft/raf-be12/be12_wings', diffuse=UP + '/be12_wings.png',
        rules=[
            (r'/(WingStrut\d|cabanes|LG-rigg|L-landingrigg|R-landingrigg|flightcables|rightwingskid)$', 'strut'),
            (r'.', 'ribbed'),
        ],
    ),
    'cockpit_1': dict(
        source='cockpit_1.png', material='aircraft/raf-be12/cockpit_1', diffuse=UP + '/cockpit_1.png',
        rules=[(r'.', 'interior')],
    ),
    'cockpit_2': dict(
        source='cockpit_2.png', material='aircraft/raf-be12/cockpit_2', diffuse=UP + '/cockpit_2.png',
        rules=[
            (r'/(rudderbar|joystick|joysticktube|handpump)$', 'fittings'),
            (r'.', 'interior'),
        ],
    ),
}

# Textures that one class covers: relief from their own source, shine from the class.
TEXTURES = {
    'lewis3': dict(source='Lewis3.png', cls='gunmetal'),
}

UNIFORM = {k: 0.6 for k in ('instruments', 'alt', 'asi', 'tach', 'compass', 'compassdisc')}

# The cockpit's padded rim (coaming, in be12_fuse.png), in leather of its own (acleather.py), as the
# rest of the fleet's: its bounds, in the OBJ's axes, are 0.669 to 1.491 m along,
# 0.093 to 0.424 m up and 0.32 m to each side.
RIMS = [dict(name='cockpit', material='be12_fuse', box=((0.65, 0.07, -0.34), (1.51, 0.44, 0.34)))]

MATERIALS = [
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0)),
    (r'(be12_fuse|be12_wings)(-[A-Za-z0-9_-]+)?', dict(hardness=2.0, specularity=1.5)),
    (r'cockpit_1|cockpit_2', dict(hardness=2.0, specularity=1.5)),
    (r'lewis3', dict(hardness=3.0, specularity=2.5)),
    (r'instruments|alt|asi|tach|compass|compassdisc', dict(hardness=2.0, specularity=2.0)),
    # the small fittings' textures: the magneto's, the sight's ring and the palette's parts
    (r'earlyblimp|ringsight|palette', dict(hardness=2.5, specularity=2.0)),
    COAMING,
]
