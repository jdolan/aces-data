"""The Albatros D.III: what each of its parts is made of, and how each looks. See acsurfaces.py."""
import os
from common import CLASSES, ridge, COAMING

AIRCRAFT = 'albatros-d3'

# The relief as the engine draws it: the maps' slopes times this, the D.Va's, whose wing it shares.
ROUGHNESS = 2

# FGMEMBERS-NONGPL's Albatros-DIII/Models, converted as target/aces/docs/models-albatros-d3.txt says.
# Its fuselage, fin and tail are fuse.png, its wings wings1.png, and its struts, wheels, propeller and
# cockpit int-wood.png. Its plywood fuselage carries the fin; the tailplane, elevator and rudder are
# linen over steel tube. The undercarriage's spreader (albd2_F.png) and the sight's bead (colorsint.png),
# small textures from the author's other models, are left flat, as are the instruments' faces.
SOURCE = '~/Coding/aces-sources/albatros-d3/dl/Models'
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'albatros-d3', 'up')
FILES = [('albatros_diii.ac', 'albatros_diii')]
DROPS = [r'^albatros_diii/(propfast|line)$']

SKINS = {
    # Its clean skin and relief are the factory livery's, of the same layout, which every livery is painted
    # over and worn as: the red line along the model's own paint (the krefft livery) would stand in the relief
    # and the grime of them all. The default wears factory-2 (the liveries recipe's DEFAULT_LIVERY).
    'fuse': dict(
        source='Liveries/basefuses.png', texture='fuse.png', material='aircraft/albatros-d3/fuse',
        diffuse=UP + '/basefuses.png',
        rules=[
            (r'/(stabilizer|elevator|rudder)$', 'ribbed'),
            (r'/(engine|pipe|spinner)$', 'metal'),
            (r'/tailskid$', 'strut'),
            (r'.', 'plywood'),
        ],
        ribs=[
            ridge(ROUGHNESS, name='tailplane and elevator', objects=r'/(stabilizer|elevator)$', span='z',
                  mirror=True, spacing=0.2, offset=0.0),
            ridge(ROUGHNESS, name='rudder', objects=r'/rudder$', span='y', spacing=0.2, offset=0.0),
        ],
    ),
    'wings1': dict(
        source='wings1.png', material='aircraft/albatros-d3/wings1', diffuse=UP + '/wings1.png',
        rules=[(r'.', 'ribbed')],
        # The paint draws the rib tapes as pale lines, the D.Va's 0.34 m apart: an even comb of that
        # spacing, laid on each large island.
        ribs=[ridge(ROUGHNESS, name='wings', objects=r'/(left|right)(up|low)wing$|/(left|right)aileron$', span='z',
                    stations='comb', spacing=0.34, min_island=100000)],
    ),
    'int-wood': dict(
        source='int-wood.png', material='aircraft/albatros-d3/int-wood', diffuse=UP + '/int-wood.png',
        rules=[
            (r'/(leftwheel|rightwheel)$', 'tyre'),
            (r'/propeller$', 'prop'),
            (r'/(VstrutL|VstrutR|NstrutsL|NstrutsR|LG-struts|wheelaxle)$', 'strut'),
            (r'/(throttlelever|rudderbar|YokeElev)$', 'fittings'),
            (r'.', 'interior'),
        ],
    ),
}

# The cockpit's interior has five faces mapped over most of int-wood.png, and so shares every texel
# with the wheels, whose class it would take: the wheels' texels, as 2048 texels square, are theirs.
REGIONS = [dict(skin='int-wood', rect=(812, 1152, 1394, 1734), cls='tyre')]

# Textures that one class covers: relief from their own source, shine from the class.
TEXTURES = {
    'spandau': dict(source='spandau.png', cls='gunmetal'),
}

UNIFORM = {'instruments': 0.6}

# The cockpit's padded rim (`coming`, in a leather photograph of its own), in leather of its own
# (acleather.py), as the rest of the fleet's: its bounds, in the OBJ's axes, are 0.638 to 1.394 m along,
# 0.558 to 0.835 m up and 0.387 m to each side.
RIMS = [dict(name='cockpit', material='leather', box=((0.62, 0.54, -0.40), (1.41, 0.85, 0.40)))]

MATERIALS = [
    (r'(fuse|wings1)(-[A-Za-z0-9_-]+)?', dict(hardness=2.0, specularity=1.5)),     # and their liveries'
    (r'int-wood(-[A-Za-z0-9_-]+)?', dict(hardness=2.0, specularity=1.5)),          # and its liveries' (the wheels')
    (r'spandau', dict(hardness=3.0, specularity=2.5)),
    (r'instruments', dict(hardness=2.0, specularity=2.0)),
    # the small fittings' textures: the spreader, the sight's ring and bead, the guns' jackets, the
    # wires, and the palette's coloured parts
    (r'ringsight', dict(hardness=1.0, specularity=2.0)),            # black (acringsight.py)
    (r'albd2_f|colorsint|gunbarrelholes|arame_1|palette', dict(hardness=2.5, specularity=2.0)),
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0)),
    COAMING,
]
