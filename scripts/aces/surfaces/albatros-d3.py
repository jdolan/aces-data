"""The Albatros D.III: what each of its parts is made of, and how each looks. See acsurfaces.py."""
import os
import sys as _sys
_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
_sys.path.insert(0, os.path.join(_ROOT, 'tools', 'aircraftfu'))
from original import original   # the originals: the public folder, then aces-data-private
_CLEAN = os.environ.get('ACES_CLEAN', os.path.join(os.environ.get('ACES_OUT', os.path.join(_ROOT, 'build', 'aircraft')), 'albatros-d3.clean'))   # paint.py's output
from common import CLASSES, ridge, COAMING

AIRCRAFT = 'albatros-d3'

# The relief as the engine draws it: the maps' slopes times this, the D.Va's, whose wing it shares.
ROUGHNESS = 2
# the upper wing's ribs read as broad dark bands at the default limit; the photographs show them faint
RIB_LIMIT = 16.0

# FGMEMBERS-NONGPL's Albatros-DIII/Models, converted as target/aces/docs/models-albatros-d3.txt says.
# Its fuselage, fin and tail are fuse.png, its wings wings1.png, and its propeller, wheel covers and
# cockpit int-wood.png. Its plywood fuselage carries the fin and the tailplane, which is plywood too (the
# replica's is varnished: photos/albatros-d3, "MarkusTatscher Albatros DIII craftlab"); the elevator and
# rudder are linen over steel tube. The engine, the exhaust, the struts, the tyres, the wires and the small
# fittings have materials of their own or the shared ones (aircraft/albatros-d3/finishes.py), and are
# dropped here. The instruments' faces are left flat.
SOURCE = original('albatros-d3', 'Models')
# aircraft/albatros-d3/paint.py's sheets, painted again over the upscales
CLEAN = _CLEAN
FILES = [('albatros_diii.ac', 'albatros_diii')]
DROPS = [r'^albatros_diii/(propfast|line)$',
         r'^albatros_diii/(engine|pipe|VstrutL|VstrutR|NstrutsL|NstrutsR|LG-struts|wheelaxle)$']

# The author's plywood is blotched light and dark, and the upscale's blotches rise as dimples: its relief is the
# panels' seams and nail rows, and little else. The doped surfaces are painted flat, so their relief is their ribs.
# The tail's linen and the nose's metal take little of it too: the upscale's scuffs stood embossed on the rudder,
# and its dents on the nose. The rudder's weave is all but taken away: it read as sacking beside the wings' fields.
CLASSES = dict(CLASSES, plywood=dict(CLASSES['plywood'], detail=0.6, grain=0.006),
               ribbed=dict(CLASSES['ribbed'], detail=3.0), fabric=dict(CLASSES['fabric'], detail=1.0, weave=0.004, tint_weave=0.004),
               metal=dict(CLASSES['metal'], detail=0.15))

SKINS = {
    # Its clean skin and relief are the bare airframe's (bare.png: the factory's sheet with no cross, serial or
    # emblem), which every livery is painted over and worn as, so that none shows another's markings through its
    # paint. The default wears factory-2 (the liveries recipe's DEFAULT_LIVERY).
    'fuse': dict(
        source='Liveries/basefuses.png', texture='fuse.png', material='aircraft/albatros-d3/fuse',
        diffuse=CLEAN + '/bare.png',
        rules=[
            (r'/(elevator|rudder)$', 'fabric'),
            (r'/spinner$', 'metal'),
            (r'/tailskid$', 'strut'),
            (r'.', 'plywood'),
        ],
        # No ribs are drawn on the elevator and rudder, as on the D.Va: the factory's photograph shows them all but
        # flat, and ridges at their spacing stood as broad bands across the rudder's cross.
    ),
    'wings1': dict(
        source='wings1.png', material='aircraft/albatros-d3/wings1', diffuse=CLEAN + '/barewings.png',
        rules=[(r'.', 'ribbed')],
        # The D.Va's ribs, 0.34 m apart: an even comb of that spacing, laid on each large island.
        ribs=[ridge(ROUGHNESS, name='wings', objects=r'/(left|right)(up|low)wing$|/(left|right)aileron$', span='z',
                    stations='comb', spacing=0.34, min_island=100000, scale=0.8)],
    ),
    # the tyres have left it for the shared rubber, so the OBJ's faces are fewer than the source's
    'int-wood': dict(
        source='int-wood.png', material='aircraft/albatros-d3/int-wood', diffuse=CLEAN + '/int-wood.png',
        rewooded=True,
        rules=[
            (r'/(leftwheel|rightwheel)$', 'metal'),
            (r'/propeller$', 'prop'),
            (r'/(throttlelever|rudderbar|YokeElev)$', 'fittings'),
            (r'.', 'interior'),
        ],
    ),
}

# The cockpit's interior has five faces mapped over most of int-wood.png, and so shares every texel
# with the wheels, whose class it would take: the wheel covers' texels, as 2048 texels square, are theirs.
REGIONS = [dict(skin='int-wood', rect=(812, 1152, 1394, 1734), cls='metal')]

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
    (r'instruments', dict(hardness=2.0, specularity=2.0, roughness=0.0)),
    (r'ringsight', dict(hardness=1.0, specularity=2.0)),            # black (acringsight.py)
    (r'gunbarrelholes', dict(hardness=2.5, specularity=2.0)),
    (r'engine|greygreen', {}),                                      # finishes.py's own, with their maps
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0, roughness=0.0)),
    COAMING,
]
