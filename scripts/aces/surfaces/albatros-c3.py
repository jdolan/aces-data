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
DROPS = [r'^albatros_ciii/propfast$']

SKINS = {
    'albatros_ciii_f': dict(
        source='albatros_ciii_F.png', material='aircraft/albatros-c3/albatros_ciii_f', diffuse=UP + '/albatros_ciii_F.png',
        rules=[
            (r'/(leftwheel|rightwheel)$', 'tyre'),
            (r'/rad-tank$', 'metal'),
            (r'/(LG-rigging|wingwires|tailskidstruts|axle|WheelStruts|tailskid)$', 'strut'),
            (r'/(parabell-ring)$', 'fittings'),
            (r'/padding$', 'interior'),
            (r'.', 'plywood'),
        ],
    ),
    'albatros_ciii_w': dict(
        source='albatros_ciii_w.png', material='aircraft/albatros-c3/albatros_ciii_w', diffuse=UP + '/albatros_ciii_w.png',
        rules=[(r'.', 'ribbed')],
        # The paint draws the rib tapes as pale lines: an even comb, laid on each large island.
        ribs=[ridge(ROUGHNESS, name='wings', objects=r'/(LLWing|LRWing|ULWing|R-upwing|leftaileron|rightaileron)$', span='z',
                    stations='comb', spacing=0.34, min_island=100000),
              ridge(ROUGHNESS, name='tailplane and elevator', objects=r'/(stabilizer|elevators)$', span='z',
                    mirror=True, spacing=0.2, offset=0.0)],
    ),
    'wood2': dict(
        source='wood2.png', material='aircraft/albatros-c3/wood2', diffuse=UP + '/wood2.png',
        rules=[
            (r'/(leftinterplanes|rightinterplanes)$', 'strut'),
            (r'/(throttle|rudderbar|joystick)$', 'fittings'),
            (r'.', 'interior'),
        ],
    ),
    'mercedes160': dict(
        source='Mercedes160.png', material='aircraft/albatros-c3/mercedes160', diffuse=UP + '/Mercedes160.png',
        rules=[
            (r'/propeller$', 'prop'),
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
    (r'wood2|mercedes160', dict(hardness=2.0, specularity=1.5)),
    (r'spandau|parabellum', dict(hardness=3.0, specularity=2.5)),
    # as Jay set them in the aircraft viewer, ahead of the fittings' rule
    (r'ammochute', dict(roughness=3.17, hardness=2.5, specularity=2.0)),
    (r'avici_1', dict(roughness=2.18, hardness=2.5, specularity=3.07)),
    (r'gunbarrelholes', dict(roughness=1.0, hardness=2.5, specularity=2.0)),
    (r'ringsight', dict(roughness=0.87, hardness=1.0, specularity=2.0)),                # black (acringsight.py)
    # the small fittings' textures: the radiator's, the elevator horns', the throttle's, the cabanes', the sight, the
    # guns' barrel jackets and the wires
    (r'albd2_f|avici_1|aviatic-bii|ammochute|gunbarrelholes|arame_1', dict(hardness=2.5, specularity=2.0)),
    (r'radiator', dict(roughness=1.25, hardness=2.5, specularity=2.0)),             # radiator.py's
    (r'radiator_case', dict(roughness=1.5, hardness=2.5, specularity=2.25)),
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0)),
]
