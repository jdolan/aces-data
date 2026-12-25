"""The R.A.F. B.E.12: what each of its parts is made of, and how each looks. See acsurfaces.py."""
import os
from common import CLASSES, ridge, COAMING

AIRCRAFT = 'raf-be12'

# The relief as the engine draws it: the maps' slopes times this.
ROUGHNESS = 2
# The ribs' flanks, in degrees as drawn. At the fleet's 30 these smooth ridges, a third of a metre wide, shaded as broad
# dark bands across the wings; the B.E.2e replicas and the R.E.8 in the photographs show a faint line a rib and smooth
# fabric between. (A rib set's strength does not set this: acsurfaces softens every set down to this limit.)
RIB_LIMIT = 12.0

# FGMEMBERS-NONGPL's RAF-BE12/Models, converted as target/aces/docs/models-raf-be12.txt says. Its
# fuselage, tail skid, wheels, undercarriage, engine and propeller are be12_fuse.png, its wings, tail
# surfaces, struts and rigging be12_wings.png, and its cockpit cockpit_1.png (the frame) and
# cockpit_2.png (the seat, the tank and the controls). Its fuselage is linen over a wooden frame, with
# the cowl and the engine's fairings in metal; its wings and tail are linen over ribs.
SOURCE = '~/Coding/aces-sources/raf-be12/dl/Models'
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'raf-be12', 'up')
FILES = [('rafbe12.ac', 'rafbe12')]
# Of the airframe, only the fabric still wears the skins: aircraft/raf-be12/finishes.py moved the struts, the wires,
# the engine and its fairings, the undercarriage, the wheels, the skids and the propeller to materials of their own,
# and the nose's metal panels, which are faces of the fuselage, with them (so `rewooded`: the skins' texels that
# nothing samples any more are no fault).
DROPS = [r'^rafbe12/(propdisk|propeller|prophub|propbol|upelev-cables|lowelev-cables|Rrudd-cable|Lrudd-cable|ruddhorn'
         r'|elevhorns|tailskid|tailstrut|LG-struts|LGspreader|hisso|axle|auxtank-fuelline|aux-tank|rightwheel'
         r'|leftwheel|carbfairing|coverfairings|LewisStand|windshieldframe|rightwingskid|LG-rigg|L-landingrigg'
         r'|R-landingrigg|flightcables|cabanes|WingStrut\d)$']
# The wings' skin with the fin in the wings' khaki, and the cockpit's with browner wood (aircraft/raf-be12/paint.py).
PAINT = os.path.join(os.environ.get('ACES_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                                                             '..', 'build', 'aircraft')), 'raf-be12.paint')

# The source's own relief on the linen is its painted mottle and its painted rib lines, which the engine drew as
# stucco on the fuselage's sides and as corduroy on the wings: nearly none of it is kept. The weave stays.
CLASSES = dict(CLASSES, fabric=dict(CLASSES['fabric'], detail=1.5), ribbed=dict(CLASSES['ribbed'], detail=1.5))

SKINS = {
    'be12_fuse': dict(
        source='be12_fuse.png', material='aircraft/raf-be12/be12_fuse', diffuse=PAINT + '/be12_fuse.png',
        rewooded=True,
        rules=[(r'.', 'fabric')],
    ),
    'be12_wings': dict(
        source='be12_wings.png', material='aircraft/raf-be12/be12_wings', diffuse=PAINT + '/be12_wings.png',
        rewooded=True,
        rules=[(r'.', 'ribbed')],
        # The ribs: smooth ridges, one a rib, a third of a metre apart as the source paints them, from the panels'
        # roots at 0.32 m. The photographs (~/Coding/aces-sources/photos/raf-be12: the B.E.2e replicas A2943 and
        # A2767 in flight, the Norwegian B.E.2e, the R.E.8 F3556 from below) show single faint rib lines and smooth
        # fabric between, above and below: RIB_LIMIT, above, is why they are drawn at 12 degrees. The fin and rudder take none: an
        # upright surface shows a ridge four times as strongly, and the photographs' fins are smooth.
        ribs=[
            ridge(ROUGHNESS, name='wings', objects=r'/([LR]-(up|low)(wing|aileron)|Upcenterwing)$', span='z',
                  mirror=True, spacing=0.33, offset=0.32),
            ridge(ROUGHNESS, name='tailplane and elevators', objects=r'/(left|right)(stab|elevator)$', span='z',
                  mirror=True, spacing=0.33, offset=0.0),
        ],
    ),
    'cockpit_1': dict(
        source='cockpit_1.png', material='aircraft/raf-be12/cockpit_1', diffuse=PAINT + '/cockpit_1.png',
        rules=[(r'.', 'interior')],
    ),
    'cockpit_2': dict(
        source='cockpit_2.png', material='aircraft/raf-be12/cockpit_2', diffuse=PAINT + '/cockpit_2.png',
        rules=[
            (r'/(rudderbar|joystick|joysticktube|handpump)$', 'fittings'),
            (r'.', 'interior'),
        ],
    ),
}

# The Vickers on the cowl's port side is FlightGear's Sopwith Camel's (vickersMG-ver6.ac, convert.sh):
# its textures are the Camel's, and their classes and materials the S.E.5a's, whose Vickers it is too.
# The untextured parts' palette is the Vickers' alone.
CAMEL = '../../../camel-dl/x/sopwithCamel/Models/Textures/'
CLASSES = dict(
    CLASSES,
    varnish=dict(detail=5.5, spec=0.45, grime=0.4),
    alloy=dict(detail=6.0, spec=0.8, grime=0.25),
    cast=dict(detail=6.0, spec=0.5, grime=0.4),
)

# Textures that one class covers: relief from their own source, shine from the class.
TEXTURES = {
    'lewis3': dict(source='Lewis3.png', cls='gunmetal'),
    'wood1': dict(source=CAMEL + 'wood1.rgb', cls='varnish'),
    'brushed_alloy': dict(source=CAMEL + 'brushed_alloy.rgb', cls='alloy'),
    'brushed_brass2': dict(source=CAMEL + 'brushed_brass2.rgb', cls='alloy'),
    'bolt-m8': dict(source=CAMEL + 'bolt-M8.rgb', cls='cast'),
    'rivet_888888': dict(source=CAMEL + 'rivet.rgb', cls='cast'),
}

UNIFORM = dict({k: 0.6 for k in ('instruments', 'alt', 'asi', 'tach', 'compass', 'compassdisc')}, palette=0.5)

# The cockpit's padded rim (coaming, in be12_fuse.png), in leather of its own (acleather.py), as the
# rest of the fleet's: its bounds, in the OBJ's axes, are 0.669 to 1.491 m along,
# 0.093 to 0.424 m up and 0.32 m to each side.
RIMS = [dict(name='cockpit', material='be12_fuse', box=((0.65, 0.07, -0.34), (1.51, 0.44, 0.34)))]

# The glasses, the dials, the sight and the Vickers' palette are flat, as they ship: roughness 0, which a rebuild
# would else raise to the skins'.
MATERIALS = [
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0, roughness=0.0)),
    (r'(be12_fuse|be12_wings)(-[A-Za-z0-9_-]+)?', dict(hardness=2.0, specularity=1.5)),
    (r'cockpit_1|cockpit_2', dict(hardness=2.0, specularity=1.5)),
    (r'lewis3', dict(hardness=3.0, specularity=2.5)),
    (r'instruments|alt|asi|tach|compass|compassdisc', dict(hardness=2.0, specularity=2.0, roughness=0.0)),
    # the small fittings' textures: the magneto's and the sight's ring
    (r'ringsight', dict(hardness=1.0, specularity=2.0, roughness=0.0)),            # black (acringsight.py)
    (r'earlyblimp', dict(hardness=2.5, specularity=2.0, roughness=0.0)),
    # the Vickers', as the S.E.5a's are
    (r'wood1(_[0-9a-f]{6})?', dict(hardness=2.5, specularity=2.0, normalmap='wood1', specularmap='wood1')),
    (r'brushed_alloy(_[0-9a-f]{6})?', dict(hardness=4.0, specularity=3.0, normalmap='brushed_alloy',
                                           specularmap='brushed_alloy')),
    (r'brushed_brass2(_[0-9a-f]{6})?', dict(hardness=4.0, specularity=3.0, normalmap='brushed_brass2',
                                            specularmap='brushed_brass2')),
    (r'bolt-m8(_[0-9a-f]{6})?', dict(hardness=3.0, specularity=2.0, normalmap='bolt-m8', specularmap='bolt-m8')),
    (r'rivet_888888', dict(hardness=3.0, specularity=2.0)),
    (r'palette', dict(hardness=3.0, specularity=2.0, roughness=0.0)),
    COAMING,
    # aircraft/raf-be12/finishes.py's own, which it writes whole: left as they are
    (r'cowl|panels|exhaust|cover|propeller', {}),
]
