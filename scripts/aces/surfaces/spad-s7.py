"""The SPAD VII: what each of its parts is made of, and how each looks. See acsurfaces.py."""
from common import CLASSES, ridge, COAMING

AIRCRAFT = 'spad-s7'

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.133 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
ROUGHNESS = 1.5

# The finish goes by modern colour photographs of five surviving machines (~/Coding/aces-sources/photos/spad-s7/,
# with its sources.md), looked at only:
# - kbely-11583-1.jpg (Prague): the camouflaged machine nearest the default: a chocolate-brown riveted cowl, pale
#   legs, plain pale wheel covers, a blond-orange laminated propeller, wings whose ribs show as fine regular lines;
# - bourget-s254-cowl-propeller.jpg (Le Bourget, the one in its original finish): the black honeycomb of the
#   radiator in the nose's ring, rows of rivets along every seam, matt black exhausts, a red-brown propeller;
# - bourget-s254-tail.jpg: a rudder with no ribs standing; dayton-overall-1.jpg and sandiego-b9916-museum-featured.jpg:
#   varnished struts with their bands, smooth wings with faint rib lines.
# So the ribs stay at the fleet's limit on the wings and take a third of it on the rudder.

# FGAddon's SPAD-VII/Models, converted as target/aces/docs/models-spad-s7.txt says. The
# instruments' faces take textures of their own, flat.
SOURCE = '~/Coding/aces-sources/fg-src/spad7/Models'

# The livery's mottle is paint, not relief, and the engine drew it as stucco on the nose's panels and the fuselage's
# flat sides: nearly none of it is kept. The weave stays.
RIB_LIMIT = 16                      # the photographs' ribs are fine ridges; at 30 they were broad dark bands
CLASSES = dict(CLASSES, ribbed=dict(CLASSES['ribbed'], detail=1.5), fabric=dict(CLASSES['fabric'], detail=1.5))
FILES = [('spadvii.ac', 'spadvii'), ('Interior/interior.ac', 'interior'), ('Interior/Panel/panel.ac', 'panel'),
         ('Interior/Seat/seat.ac', 'seat')]
# aircraft/spad-s7/finishes.py moved the Vickers (guns), the exhausts (echappes), the wires (cables), the windscreen's
# frame (tourvitres), the wheels and their axle, the propeller (helice), its boss (bol) and the undercarriage's legs (jambes) to materials of their own, and cowl.py
# the engine's panels with their openings (the nose's trous; the tail's and the ailerons' stay):
# no face of the OBJs samples their texels.
DROPS = [r'^spadvii/(propblur|propdisc|guns|echappes|cables|tourvitres|roue[DG]|axes|helice|bol|jambes)$', r'/HDR[^/]*$']

import os
PLAIN = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'build', 'aircraft', 'spad-s7',
                     'texture_plain.png')

SKINS = {
    'texture': dict(
        source='texture.png', material='aircraft/spad-s7/texture',
        # the upscaled skin with the source's own V and bird painted out (aircraft/spad-s7/plain.py)
        diffuse=PLAIN,
        rewooded=True,
        rules=[
            (r'/(ailes[HB]|aileron[DG]|derive|direction|profondeur)$', 'ribbed'),
            (r'/fuselage$', 'fabric'),
            (r'/(trous|divers)$', 'metal'),
            (r'.', 'strut'),
        ],
        # The livery paints no ribs: they are drawn from the model, at acmaterials.py's spacings.
        ribs=[
            ridge(ROUGHNESS, name='upper wing', objects=r'/(ailesH|aileron[DG])$', span='z', mirror=True, spacing=0.29,
                 offset=0.0),
            ridge(ROUGHNESS, name='lower wing', objects=r'/ailesB$', span='z', mirror=True, spacing=0.29, offset=0.40),
            ridge(ROUGHNESS, name='tailplane and elevator', objects=r'/profondeur$', span='z', mirror=True,
                 spacing=0.22, offset=0.0),
            # An upright surface in the sun shows its ribs four times as strongly as a wing, and the rudder of the
            # Le Bourget machine (photos/spad-s7/bourget-s254-tail.jpg) shows none standing: a third of the wings'.
            ridge(ROUGHNESS, 0.33, name='fin and rudder', objects=r'/(derive|direction)$', span='y', spacing=0.2,
                  offset=0.5),
        ],
    ),
    'interior': dict(source='Interior/interior.png', material='aircraft/spad-s7/interior',
                     rules=[(r'.', 'interior')], rewooded=True),
    'seat': dict(source='Interior/Seat/seat.png', material='aircraft/spad-s7/seat', rules=[(r'.', 'interior')]),
}

UNIFORM = {k: 0.6 for k in ('alt', 'divers', 'fuelselector', 'pump', 'turn')}

# The cockpit's padded rim (interior/inttour), in leather of its own (acleather.py).
RIMS = [dict(name='cockpit', material='interior', box=((0.94, 0.55, -0.34), (1.59, 0.67, 0.34)))]

MATERIALS = [
    # the fabric and the cockpit as Jay saved them from the aircraft viewer
    (r'texture(-[A-Za-z0-9_-]+)?', dict(roughness=1.5, hardness=1.0, specularity=3.25)),
    (r'interior', dict(roughness=1.5, hardness=1.0, specularity=2.0)),
    (r'panel|seat', dict(hardness=2.0, specularity=1.5)),
    # written whole by aircraft/spad-s7/finishes.py and cowl.py, with their finishes: left as they are
    (r'cowl|legs|wire|exhaust|linen|propeller|boards', {}),
    # the dials' faces and the glass are flat: a roughness of 0, which a rebuild must not raise
    (r'alt|divers|fuelselector|pump|turn', dict(hardness=2.0, specularity=2.0, roughness=0.0)),
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0, roughness=0.0)),
    COAMING,
]
