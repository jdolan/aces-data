"""The Albatros D.I: what each of its parts is made of, and how each looks. See acsurfaces.py."""
import os
from common import CLASSES, ridge

AIRCRAFT = 'albatros-d1'

# The relief as the engine draws it: the maps' slopes times this, as the Albatros D.III's.
ROUGHNESS = 2
# the ribs' flanks drawn gentler than the common limit: at 30 the upper wing's ribs stood as heavy dark bars
RIB_LIMIT = 16

# FGMEMBERS-NONGPL's Albatros-DI/Models, converted as target/aces/docs/models-albatros-d1.txt says. Its
# fuselage, fin, wheels, propeller, spinner, engine and fittings are albd2_F.png, one sheet, and its wings,
# tailplane and elevator albd2_W.png; its cockpit's walls and frame are albintwalls.png and its seat wood2.png. Its
# plywood fuselage carries the fin; the rudder is linen over steel tube. The windscreen's glass (glass.png) is left
# flat, as are the guns' barrel jackets (GunBarrelHoles.png).
SOURCE = '~/Coding/aces-sources/albatros-d1/dl/Models'
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'albatros-d1', 'up')
FILES = [('albatros_d.i.ac', 'albatros_d.i')]
# aircraft/albatros-d1/finishes.py takes the exhaust, the engine, the wires, the struts and the axle off the skins,
# and the tyres off the wheels (hence `rewooded` on the fuselage's skin: the shipped OBJ's faces are the measure).
DROPS = [r'^albatros_d.i/(propdisc|Pipe|engineVis|wingcables|LG-rigging|cabanes|WheelStruts|axle|wheelaxle|ULSpar|'
         r'URSpar)$']

# The source's painted wood figure and cloth mottle, raised as relief, stood as stucco on the plywood and as ripples
# on the fin and rudder: a varnished plywood skin is smooth (the flying D.II replicas' photographs, photos/albatros-d1).
CLASSES = dict(CLASSES, plywood=dict(CLASSES['plywood'], detail=0.8, grain=0.004),
               ribbed=dict(CLASSES['ribbed'], detail=3.0), metal=dict(CLASSES['metal'], detail=0.8),
               prop=dict(CLASSES['prop'], detail=2.0, grain=0.01))

SKINS = {
    'albd2_f': dict(
        # the bare airframe, without the default's crosses (aircraft/albatros-d1/plywood.py): no livery shows them through
        source=os.path.expanduser(UP + '/albd2_F_bare_source.png'), material='aircraft/albatros-d1/albd2_f',
        texture='albd2_F.png', diffuse=UP + '/albd2_F_bare.png',
        rewooded=True,
        rules=[
            (r'/Rudder$', 'ribbed'),
            (r'/(spinner|radiator|tach-case)$', 'metal'),
            (r'/(leftwheel|rightwheel)$', 'tyre'),
            (r'/propeller$', 'prop'),
            (r'/(throttle|joystick|rudderbar|Windshield)$', 'fittings'),
            (r'.', 'plywood'),
        ],
        ribs=[ridge(ROUGHNESS, name='rudder', objects=r'/Rudder$', span='z', spacing=0.2, offset=0.0)],
    ),
    'albd2_w': dict(
        source='albd2_W.png', material='aircraft/albatros-d1/albd2_w', diffuse=UP + '/albd2_W_clean.png',
        rules=[(r'.', 'ribbed')],
        ribs=[ridge(ROUGHNESS, name='wings', objects=r'/(LLWing|LRWing|ULWing|URWing|LAileron|RAileron)$', span='z',
                    stations='comb', spacing=0.34, min_island=100000),
              ridge(ROUGHNESS, name='tailplane and elevator', objects=r'/(HStab|Elevator)$', span='z',
                    mirror=True, spacing=0.2, offset=0.0)],
    ),
    'albintwalls': dict(
        source='albintwalls.png', material='aircraft/albatros-d1/albintwalls', diffuse=UP + '/albintwalls_clean.png',
        rules=[(r'/(joystickfulcrum|MGmounts|panel-ammochute)$', 'fittings'), (r'.', 'interior')],
    ),
    'wood2': dict(
        source='wood2.png', material='aircraft/albatros-d1/wood2', diffuse=UP + '/wood2.png',
        rules=[(r'.', 'interior')],
    ),
}

# Textures that one class covers: relief from their own source, shine from the class.
TEXTURES = {
    'spandau': dict(source='spandau.png', cls='gunmetal'),
}

MATERIALS = [
    (r'(albd2_f|albd2_w)(-[A-Za-z0-9_-]+)?', dict(hardness=2.0, specularity=1.5)),     # and their liveries'
    (r'albintwalls|wood2', dict(hardness=2.0, specularity=1.5)),
    (r'greygreen|exhaust|cylinder|crankcase', {}),    # finishes.py's and engine.py's own: their .mat files are left alone
    (r'spandau', dict(hardness=3.0, specularity=2.5)),
    (r'gunbarrelholes', dict(hardness=2.5, specularity=2.0, roughness=0.0)),
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0, roughness=0.0)),
]
