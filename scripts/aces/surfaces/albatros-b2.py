"""The Albatros B.II: what each of its parts is made of, and how each looks. See acsurfaces.py."""
from common import CLASSES, RIDGE, COAMING

AIRCRAFT = 'albatros-b2'

# the parts that finishes.py gave a material of their own, which wear the skin until they have a picture of theirs
ALSO = ('fuselage', 'tail', 'wood')

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.101 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
ROUGHNESS = 2

# FGAddon's Albatros-BII/Models, converted as target/aces/docs/models-albatros-b2.txt says. Its
# tailplane is ailes2, its elevator profondeur, its rudder direction and its tail skid bequille; its
# fuselage is skinned in plywood. The compass was converted from a turned copy; its UVs are the original's. The instruments' faces take
# textures of their own, flat.
SOURCE = '~/Coding/aces-sources/albatros-dl/x/Albatros-BII/Models'
FILES = [('albatrosbII.ac', 'albatrosbII'), ('Interior/interior.ac', 'interior'), ('Interior/Panel/panel.ac', 'panel'),
         ('Interior/Seat/seat.ac', 'seat'), ('Interior/Panel/Instruments/compass/compass.ac', 'compass')]
DROPS = [r'^albatrosbII/(propblur|propdisc)$', r'/HDR[^/]*$']
# The parts that no longer wear the skin (aircraft/albatros-b2/shared.py put them on the shared metals and woods)
# are as good as dropped from it: their texture coordinates are no longer the source's.
DROPS += [r'/(moteur|radiateurs|reservoir|capot|trous|tourvitres|events|structure|bequille|axes|bol|roue[DG]|helice|cables?[A-Za-z]*)$']

# The sheet upscaled to 4096 px (tools/aircraftfu/convert/upscale.py --size 4096, remacri-4x), its crosses redrawn (aircraft/albatros-b2/crosses.py).
UP = '~/Coding/aces-sources/albatros-b2-up'

# Gentler ribs than the common 30 degrees: Malmen's Sk 1 (photos/albatros-b2, "Albatros B.II (Sk-1) 04 (7713136876).jpg")
# has taut wings on which the ribs barely show. A rib's strength past the limit changes nothing: the limit is the control.
RIB_LIMIT = 16

SKINS = {
    'texture': dict(
        source='texture.png', material='aircraft/albatros-b2/texture', diffuse=UP + '/texture4k.png',
        aliases=['aircraft/albatros-b2/texture_' + n for n in ALSO],       # finishes.py's parts that are not wings
        rules=[
            (r'/(ailes[HB2]|aileron[DG]|direction|profondeur)$', 'ribbed'),
            (r'/fuselage$', 'plywood'),
            (r'/(capot|trous|bol|moteur|radiateurs|reservoir|events|tourvitres)$', 'metal'),
            (r'/roue[DG]$', 'tyre'),
            (r'/helice$', 'prop'),
            (r'.', 'strut'),
        ],
        ribs=[
            dict(RIDGE, name='upper wing', objects=r'/(ailesH|aileron[DG])$', span='z', mirror=True, spacing=0.30,
                 offset=0.0),
            dict(RIDGE, name='lower wing', objects=r'/ailesB$', span='z', mirror=True, spacing=0.30, offset=0.48),
            dict(RIDGE, name='tailplane and elevator', objects=r'/(ailes2|profondeur)$', span='z', mirror=True,
                 spacing=0.25, offset=0.0, strength=5.0),       # closer ribs than the wings': gentler (common.py ridge())
            dict(RIDGE, name='rudder', objects=r'/direction$', span='y', spacing=0.22, offset=0.0, strength=1.5),
        ],
    ),
    'interior': dict(source='Interior/interior.png', material='aircraft/albatros-b2/interior',
                     rules=[(r'.', 'interior')]),
    'panel': dict(source='Interior/Panel/panel.png', material='aircraft/albatros-b2/panel', rules=[(r'.', 'interior')]),
    'seat': dict(source='Interior/Seat/seat.png', material='aircraft/albatros-b2/seat', rules=[(r'.', 'interior')]),
    'compass': dict(source='Interior/Panel/Instruments/compass/compass.png', material='aircraft/albatros-b2/compass',
                    rules=[(r'/(face|marques)$', 'gauge'), (r'/tour$', 'fittings'), (r'.', 'interior')]),
}

def horns(P, N):
    """The elevator's horns and the rudder's horn bar: all on the propeller's patch but the propeller
    (at propeller.obj's origin) and the tail skid, below the tail, which are wood."""
    return (abs(P['x']) > 0.1) & (P['y'] > -0.1)


# (Pixels of the 4096 sheet, twice the source's.) The elevator's and rudder's horns sample the propeller's wood, which also gave the propeller linen
# where they overlap: give them steel of their own. They leave the patch of wood the propeller and the
# tail skid keep, whole.
SPLITS = [
    dict(name='horns', skin='texture', objects=r'/(profondeur|direction)$', wearing=[(1600, 3580, 3080, 4096)],
         test=horns, rect=(3320, 1940, 3880, 2500), colour=(110, 112, 115), cls='fittings'),
]

UNIFORM = {k: 0.6 for k in ('alt', 'asi', 'tach', 'turn', 'divers', 'fuelselector', 'pump')}

# The cockpits' padded rims (interior/inttour), in leather of its own (acleather.py).
RIMS = [dict(name='cockpit', material='interior', skin='interior', objects=r'/inttour$')]

MATERIALS = [
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0)),
    # the fabric and the parts that wear its picture, as Jay set them in the aircraft viewer
    # the fin, rudder and tailplane: the same maps at half the relief, which reads woolly on their small, flat faces
    (r'texture_tail', dict(roughness=1.0, hardness=1.0, specularity=3.25)),
    (r'texture(_[a-z]+)?', dict(roughness=2.0, hardness=1.0, specularity=3.25)),
    (r'propeller', dict(roughness=0.75, hardness=1.25, specularity=2.5)),     # aircraft/albatros-b2/propeller.py
    (r'belly', dict(roughness=1.0, hardness=1.0, specularity=3.25)),       # aircraft/albatros-b2/smooth.py
    (r'exhaust', dict(roughness=0.5, hardness=0.35, specularity=1.0)),      # aircraft/albatros-b2/shared.py pipes() rewrites it
    (r'nose', {}),      # written whole by aircraft/albatros-b2/nose.py: left as it is
    (r'alloy', dict(roughness=1.0, hardness=1.0, specularity=2.0)),        # aircraft/albatros-b2/shared.py alloy() rewrites it
    (r'legs', dict(roughness=1.0, hardness=1.0, specularity=1.0)),         # aircraft/albatros-b2/shared.py legs() rewrites it
    (r'cowl', dict(roughness=0.1, hardness=1.5, specularity=2.0)),     # the shared casting's picture, a gentler relief
    (r'interior|panel|seat|compass', dict(hardness=2.0, specularity=1.5)),
    (r'alt|asi|tach|turn|divers|fuelselector|pump', dict(hardness=2.0, specularity=2.0)),
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0)),
    COAMING,
]
