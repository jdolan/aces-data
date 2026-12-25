"""The Airco D.H.2: what each of its parts is made of, and how each looks. See acsurfaces.py."""
from common import CLASSES, ridge, COAMING

AIRCRAFT = 'airco-dh2'

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.141 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
ROUGHNESS = 1.25

# FGAddon's Airco-DH2/Models, converted as target/aces/docs/models-airco-dh2.txt says. Its tailplane
# is derive, its elevator profondeur and its rudder, with no fin, direction; elevators are fittings at
# the nose, anneaux the arches behind the seat and patte the tail skid. The engine's
# turned cylinder blocks take its texture as blocpiston.ac does. The instruments' faces take textures
# of their own, flat.
SOURCE = '~/Coding/aces-sources/dh2/dl/x/Airco-DH2/Models'
# the skin drawn afresh at 4096 by aircraft/airco-dh2/skin.py: tapes for the inked rib lines, the roundels sharp;
# the cockpit's boards toned down by cockpit.py
UP = '~/Coding/aces-sources/dh2/up'
FILES = [('dh2.ac', 'dh2'), ('Interior/interior.ac', 'interior'), ('Interior/Panel/panel.ac', 'panel'),
         ('Interior/Seat/seat.ac', 'seat'), ('Engine/gnome.ac', 'gnome'), ('Engine/blocpiston.ac', 'blocpiston')]
# Of the airframe, only the fabric and the stitches along the nacelle (coutures) still wear the skin.
# aircraft/airco-dh2/finishes.py moved the struts, booms and undercarriage (structure), the wires, the Lewis and its
# drums (gun, portemunitions), the fittings (trous, anneaux, elevators) and the control horns, the tail skid (patte),
# the wheels and the propeller to materials of their own: no face of the OBJs samples their texels.
DROPS = [r'^dh2/(propdisc|propblur|freins|structure|cables|cable\w+|\w+cables\d|liaison[DG]|gun|portemunitions|trous'
         r'|anneaux|elevators|patte|roue[DG]|helice)$', r'^gnome/lowpoly$']

SKINS = {
    'texture': dict(
        source='texture.png', material='aircraft/airco-dh2/texture', diffuse=UP + '/skin.png',
        rewooded=True,
        rules=[
            (r'/(ailes[HB]|aileron[DG][BH]|derive|direction|profondeur)$', 'ribbed'),
            (r'/fuselage$', 'fabric'),
            (r'.', 'fittings'),             # the stitches
        ],
        ribs=[
            # the source's inked rib lines lay 0.2575 m apart from 0.155 m off the centre line (skin.py draws them as tapes)
            ridge(ROUGHNESS, name='wings', objects=r'/(ailes[HB]|aileron[DG][BH])$', span='z', mirror=True,
                 spacing=0.2575, offset=0.155, min_island=20000),
            ridge(ROUGHNESS, name='tailplane and elevator', objects=r'/(derive|profondeur)$', span='z', mirror=True,
                 spacing=0.22, offset=0.0),
            # an upright surface in the sun shows the same relief several times as strongly as a wing: a third of it
            ridge(ROUGHNESS, 0.33, name='rudder', objects=r'/direction$', span='y', spacing=0.2, offset=-0.15),
        ],
    ),
    'interior': dict(source='Interior/interior.png', material='aircraft/airco-dh2/interior', diffuse=UP + '/interior.png',
                     rules=[(r'.', 'interior')]),
    # aircraft/airco-dh2/board.py dropped the panel's slabs for the bulkhead: only the shelf under the gun is left
    'panel': dict(source='Interior/Panel/panel.png', material='aircraft/airco-dh2/panel', diffuse=UP + '/panel.png',
                  rewooded=True, rules=[(r'.', 'interior')]),
    'seat': dict(source='Interior/Seat/seat.png', material='aircraft/airco-dh2/seat', diffuse=UP + '/seat.png', rules=[(r'.', 'interior')]),
    'gnome': dict(source='Engine/gnome.png', material='aircraft/airco-dh2/gnome', rules=[(r'.', 'fittings')]),
}



UNIFORM = {k: 0.6 for k in ('alt', 'asi', 'rpm')}

# The nacelle's padded rim (interior/rebort), in leather of its own (acleather.py).
RIMS = [dict(name='cockpit', material='interior', skin='interior', objects=r'/rebort$')]

MATERIALS = [
    (r'texture', dict(hardness=2.0, specularity=1.5)),
    # a livery's skin, which acdetail.py writes with the default's finish: left as it is
    (r'texture-.*', {}),
    (r'interior|panel|seat', dict(hardness=2.0, specularity=1.5)),
    (r'gnome', dict(hardness=3.0, specularity=2.0)),
    # written whole by aircraft/airco-dh2/finishes.py, with their finishes: left as they are
    (r'paint|cover|propeller|skid', {}),
    # the wall behind the board and its dials, written whole by aircraft/caudron-g3/bulkhead.py
    (r'bulkhead|board_.*', {}),
    # the dials' faces and the glass are flat: a roughness of 0, which a rebuild must not raise
    (r'alt|asi|rpm', dict(hardness=2.0, specularity=2.0, roughness=0.0)),
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0, roughness=0.0)),
    COAMING,
]
