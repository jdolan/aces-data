"""The Caudron G.4: what each of its parts is made of, and how each looks. See acsurfaces.py."""
from acmaterials import G4_LOWER, G4_UPPER
from common import CLASSES, COAMING, ridge

AIRCRAFT = 'caudron-g4'

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.099 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
# Doped linen is nearly smooth: a third of the weave and of the paint's own relief, which read as stucco on the
# nacelle's sides and the rudders.
CLASSES = dict(CLASSES, **{c: dict(CLASSES[c], detail=CLASSES[c]['detail'] / (10 if c == 'ribbed' else 4),
                                      weave=CLASSES[c]['weave'] / 3)
                           for c in ('ribbed', 'fabric')})   # the rudders' red read as stucco side-lit: ribbed at a tenth
ROUGHNESS = 2

# The ribs are common.ridge's, which draws them as the D.IV's and eases them where they stand closer than 0.30 m,
# as the tailplane's and the rudders' do, which Jay found too strong. acsurfaces.py holds every set to RIB_LIMIT.

# FGAddon's Caudron-G4/Models, converted as target/aces/docs/models-caudron-g4.txt says (from a copy of
# g4.ac with its fabric made opaque; its UVs are the original's). The engines' turned cylinder blocks
# take the engine's texture as blocpiston.ac does. Its linen is the *tissus and *couvre* objects; the
# ailerons', elevator's, fins' and rudders' own objects (aileronD, profondeur, derive, directionDE ...)
# are their wooden frames, which sample the struts' wood, as the struts do.
SOURCE = '~/Coding/aces-sources/caudron-g4/dl/x/Caudron-G4/Models'
FILES = [('g4.ac', 'g4'), ('Interior/interior.ac', 'interior'), ('Interior/Seat/seat.ac', 'seat'),
         ('Engine/rhone.ac', 'rhone'), ('Engine/blocpiston.ac', 'bloc')]
DROPS = [r'^g4/(freins|aileH|aileB|propblur[DG]|propdisc[DG])$', r'^rhone[^/]*/moteurlow$',
         r'^interior/intvitres$', r'/HDR[^/]*$']

SKINS = {
    'texture': dict(
        source='texture.png', material='aircraft/caudron-g4/texture', 
        # the source's skin taken to 4096 (tools/aircraftfu/convert/upscale.py --size 4096, remacri-4x), for the ribs and the stripes' edges
        diffuse='~/Coding/aces-sources/caudron-g4-up/texture.png',
        # struts.py and finishes.py have moved its struts and cowls onto the shared spruce and an aluminium of their own
        rewooded=True,
        rules=[
            (r'tissus[BH]?$|/(derivecouvre|dir[DG]couvre[EI])$', 'ribbed'),
            (r'/fuselage$', 'fabric'),
            (r'/(caches2?|trous|bol[DG]|tourvitres)$', 'metal'),
            (r'/roue[DG]$', 'tyre'),
            (r'/helice[DG]$', 'prop'),
            (r'.', 'strut'),
        ],
        # The livery paints no ribs: they are drawn from the model, at the stations of the wings' own
        # ribs (acmaterials.py's) and at acmaterials.py's spacings on the tail.
        ribs=[
            ridge(ROUGHNESS, name='upper wing', objects=r'/(ailetissusH|aileron[DG]tissus)$', span='z', mirror=True,
                 stations=G4_UPPER),
            ridge(ROUGHNESS, name='lower wing', objects=r'/ailetissusB$', span='z', mirror=True, stations=G4_LOWER),
            ridge(ROUGHNESS, name='tailplane and elevator', objects=r'/proftissus$', span='z', mirror=True,
                 spacing=0.29, offset=0.268),
            # The fins and rudders are drawn at a third of the wings' strength: the rudders of the RAF Museum's
            # G.3, no. 3066 (Wikimedia Commons, "London RAF Museum Hendon Caudron G.3 01.jpg"), are taut and all but
            # flat, where its wings' ribs show plainly. At the wings' strength they read as dark bands, which Jay
            # found too strong.
            ridge(ROUGHNESS, 0.33, name='fins and rudders', objects=r'/(derivetissus|derivecouvre|dir[DG]couvre[EI])$',
                  span='y', spacing=0.2, offset=0.0),
        ],
    ),
    'interior': dict(source='Interior/interior.png', material='aircraft/caudron-g4/interior',
                     rules=[(r'.', 'interior')]),
    'seat': dict(source='Interior/Seat/seat.png', material='aircraft/caudron-g4/seat', rules=[(r'.', 'interior')]),
    'engine': dict(source='Engine/engine.png', material='aircraft/caudron-g4/engine', rules=[(r'.', 'fittings')]),
}

# The cockpits' padded rims (interior/inttour), in leather of its own (acleather.py).
RIMS = [dict(name='cockpit', material='interior', skin='interior', objects=r'/inttour$')]

MATERIALS = [
    (r'texture', dict(hardness=2.0, specularity=1.5)),
    (r'interior|seat', dict(hardness=2.0, specularity=1.5)),
    (r'engine', dict(hardness=3.0, specularity=2.0)),
    # the glass keeps the values that it has: a rebuild would give it the recipe's roughness
    (r'.*glass.*', {}),
    COAMING,
    # the bulkhead's pine and its dials (bulkhead.py) and the cowls' aluminium (finishes.py), whose .mat
    # files are their own scripts'
    (r'bulkhead|board_.*|cowl|propeller|cover|spoke', {}),
]
