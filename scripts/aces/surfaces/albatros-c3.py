"""The Albatros C.III: what each of its parts is made of, and how each looks. See acsurfaces.py."""
import os
from common import CLASSES, ridge

AIRCRAFT = 'albatros-c3'

# The relief as the engine draws it: the maps' slopes times this, as the Albatros D.III's.
ROUGHNESS = 2

# FGMEMBERS-NONGPL's Albatros-CIII/Models, converted as target/aces/docs/models-albatros-c3.txt says. Its
# fuselage, wheels and undercarriage are albatros_ciii_F.png, its wings, tail and fins albatros_ciii_w.png, its
# interior, interplane struts, controls and woodwork wood2.png, its engine, exhaust and propeller Mercedes160.png and
# its Parabellum Parabellum.png. Its plywood fuselage is varnished; the wings, tail and fins are doped linen. The
# radiator's, spinner's and elevator horns' textures (avici_1.png and aviatic-bii.png, from the author's Aviatik
# C.I and B.II) and the throttle's (albd2_F.png, from his Albatros D.I), small ones borrowed from other models,
# are left flat, as are the cabanes' (AmmoChute.png) and the wire's.
SOURCE = '~/Coding/aces-sources/albatros-c3/dl/Models'
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'albatros-c3', 'up')
FILES = [('albatros_ciii.ac', 'albatros_ciii')]
# aircraft/albatros-c3/finishes.py takes the wires, the undercarriage, the wheels, the tail skid, the interplane
# struts, the exhaust, the radiator's pipe and the airscrew off the skins, onto materials of their own.
DROPS = [r'^albatros_ciii/propfast$',
         r'/(LG-rigging|wingwires|tailskidstruts|WheelStruts|axle|tailskid|leftwheel|rightwheel)$',
         r'/(leftinterplanes|rightinterplanes|exhaust|radiatorpipe|propeller|propshaft)$']

# The source's painted mottle, raised as relief, read as stucco on the fin and the fuselage and as ripples on the
# wings: the plywood is smooth under its varnish, and the linen taut.
CLASSES = dict(CLASSES, ribbed=dict(CLASSES['ribbed'], detail=1.0), plywood=dict(CLASSES['plywood'], detail=1.0))

SKINS = {
    'albatros_ciii_f': dict(
        source='albatros_ciii_F.png', material='aircraft/albatros-c3/albatros_ciii_f', diffuse=UP + '/albatros_ciii_F-clean.png',
        rewooded=True,
        rules=[
            (r'/rad-tank$', 'metal'),
            (r'/(parabell-ring)$', 'fittings'),
            (r'/padding$', 'interior'),
            (r'.', 'plywood'),
        ],
    ),
    'albatros_ciii_w': dict(
        source='albatros_ciii_w.png', material='aircraft/albatros-c3/albatros_ciii_w', diffuse=UP + '/albatros_ciii_w-clean.png',
        rules=[(r'.', 'ribbed')],
        # The paint draws the rib tapes as pale lines: an even comb, laid on each large island.
        ribs=[ridge(ROUGHNESS, name='wings', objects=r'/(LLWing|LRWing|ULWing|R-upwing|leftaileron|rightaileron)$', span='z',
                    stations='comb', spacing=0.34, min_island=100000),
              ridge(ROUGHNESS, name='tailplane and elevator', objects=r'/(stabilizer|elevators)$', span='z',
                    mirror=True, spacing=0.2, offset=0.0)],
    ),
    'wood2': dict(
        source='wood2.png', material='aircraft/albatros-c3/wood2', diffuse=UP + '/wood2.png', rewooded=True,
        rules=[
            (r'/(throttle|rudderbar|joystick)$', 'fittings'),
            (r'.', 'interior'),
        ],
    ),
    'mercedes160': dict(
        source='Mercedes160.png', material='aircraft/albatros-c3/mercedes160', diffuse=UP + '/Mercedes160-engine.png',    # engine.py's
        rewooded=True,
        rules=[
            (r'.', 'metal'),
        ],
    ),
}

# Textures that one class covers: relief from their own source, shine from the class.
TEXTURES = {
    'spandau': dict(source='spandau.png', cls='gunmetal'),
    'parabellum': dict(source='Parabellum.png', cls='gunmetal'),
}

MATERIALS = [
    (r'(albatros_ciii_f|albatros_ciii_w)(-[A-Za-z0-9_-]+)?', dict(hardness=2.0, specularity=1.5)),     # and the livery's
    (r'wood2', dict(hardness=2.0, specularity=1.5)),
    # the roughness of each as Jay saved it from the aircraft viewer, which a rebuild would set to ROUGHNESS
    (r'mercedes160', dict(roughness=3.0, hardness=2.0, specularity=1.5)),
    (r'spandau', dict(hardness=3.0, specularity=2.5)),
    (r'parabellum', dict(roughness=1.87, hardness=3.0, specularity=2.5)),
    # as Jay set them in the aircraft viewer, ahead of the fittings' rule
    (r'ammochute', dict(roughness=3.17, hardness=2.5, specularity=2.0)),
    (r'gunbarrelholes', dict(roughness=1.0, hardness=2.5, specularity=2.0)),
    (r'ringsight', dict(roughness=0.87, hardness=1.0, specularity=2.0)),                # black (acringsight.py)
    # the small fittings' textures: the radiator's, the elevator horns', the throttle's, the cabanes', the sight, the
    # guns' barrel jackets and the wires
    (r'albd2_f|aviatic-bii|ammochute|gunbarrelholes|arame_1', dict(roughness=0.0, hardness=2.5, specularity=2.0)),
    # finishes.py's own: the grey-green paint, the exhaust's burnt steel, the airscrew
    (r'greygreen', dict(roughness=1.0, hardness=1.5, specularity=3.0)),
    (r'manifold', dict(roughness=1.0, hardness=1.0, specularity=1.5)),
    (r'propeller', dict(roughness=0.75, hardness=1.25, specularity=3.0)),
    (r'radiator', dict(roughness=1.25, hardness=2.5, specularity=2.0)),             # radiator.py's
    (r'radiator_case', dict(roughness=1.5, hardness=2.5, specularity=2.25)),
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0)),
]
