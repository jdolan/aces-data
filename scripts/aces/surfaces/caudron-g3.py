"""The Caudron G.3: what each of its parts is made of, and how each looks. See acsurfaces.py."""
import os
from common import CLASSES, COAMING, ridge
from acmaterials import DIELECTRIC

AIRCRAFT = 'caudron-g3'

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.098 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
# Doped linen is nearly smooth: a third of the weave and of the paint's own relief, which read as stucco on the
# nacelle's sides and the rudders.
CLASSES = dict(CLASSES, **{c: dict(CLASSES[c], detail=CLASSES[c]['detail'] / (10 if c == 'ribbed' else 4),
                                      weave=CLASSES[c]['weave'] / 3)
                           for c in ('ribbed', 'fabric')})   # the rudders' red read as stucco side-lit: ribbed at a tenth
ROUGHNESS = 2.25

# The ribs are common.ridge's, which draws them as the D.IV's and eases them where they stand closer than 0.30 m,
# as the tailplane's and the rudders' do, which Jay found too strong. acsurfaces.py holds every set to RIB_LIMIT.

# FGAddon's Caudron-G3/Models, converted as target/aces/docs/models-caudron-g3.txt says, from the
# prepared copy of g3.ac (its fabric made opaque; its UVs are the original's). The engine's turned
# cylinder blocks take the engine's texture as rhone.ac does; blocpiston.ac stands for them. Its linen
# is the *tissus and *couvre objects; the control surfaces' own objects (aileronD, profondeur, derive,
# directionD ...) are their wooden frames, which sample the struts' wood, as the struts do.
SOURCE = '~/Coding/aces-sources/caudron-g3/dl/x/Caudron-G3/Models'
FILES = [(os.path.expanduser('~/Coding/aces-sources/caudron-g3/work/Models/g3.ac'), 'g3'),
         ('Interior/interior.ac', 'interior'), ('Interior/Panel/panel.ac', 'panel'),
         ('Interior/Seat/seat.ac', 'seat'), ('Engine/rhone.ac', 'rhone'), ('Engine/blocpiston.ac', 'bloc')]
DROPS = [r'^g3/(propblur|propdisc|freins|aileH|aileB)$', r'^rhone/moteurlow$', r'/HDR[^/]*$',
         r'^interior/intvitres$']

SKINS = {
    'texture': dict(
        source='texture.png', material='aircraft/caudron-g3/texture', 
        # the source's skin taken to 4096 (tools/aircraftfu/convert/upscale.py --size 4096, remacri-4x), for the ribs and the stripes' edges
        diffuse='~/Coding/aces-sources/caudron-g3-up/texture.png',
        # struts.py and finishes.py have moved its struts and cowls onto the shared spruce and an aluminium of their own
        rewooded=True,
        rules=[
            (r'tissus[BH]?$|/(derivecouvre|dir[DG]couvre)$', 'ribbed'),
            (r'/fuselage$', 'fabric'),
            (r'/(capot|trous|bol|tourvitres)$', 'metal'),
            (r'/roue[DG]$', 'tyre'),
            (r'/helice$', 'prop'),
            (r'.', 'strut'),
        ],
        # The livery paints no ribs: they are drawn from the model, at acmaterials.py's spacings.
        ribs=[
            ridge(ROUGHNESS, name='upper wing', objects=r'/(ailetissusH|aileron[DG]tissus)$', span='z', mirror=True,
                 spacing=0.3, offset=0.0),
            ridge(ROUGHNESS, name='lower wing', objects=r'/ailetissusB$', span='z', mirror=True, spacing=0.3,
                 offset=0.0),
            ridge(ROUGHNESS, name='tailplane and elevator', objects=r'/proftissus$', span='z', mirror=True,
                 spacing=0.25, offset=0.0),
            ridge(ROUGHNESS, name='fins and rudders', objects=r'/derivetissus$', span='y', spacing=0.2, offset=0.0),
        ],
    ),
    'interior': dict(source='Interior/interior.png', material='aircraft/caudron-g3/interior',
                     rules=[(r'.', 'interior')]),
    'panel': dict(source='Interior/Panel/panel.png', material='aircraft/caudron-g3/panel',
                  rules=[(r'.', 'interior')]),
    'seat': dict(source='Interior/Seat/seat.png', material='aircraft/caudron-g3/seat', rules=[(r'.', 'interior')]),
    'engine': dict(source='Engine/engine.png', material='aircraft/caudron-g3/engine', rules=[(r'.', 'fittings')]),
}

UNIFORM = {'alt': DIELECTRIC, 'asi': DIELECTRIC, 'tach': DIELECTRIC}

# The cockpit's padded rim (interior/inttour), in leather of its own (acleather.py).
RIMS = [dict(name='cockpit', material='interior', skin='interior', objects=r'/inttour$')]

MATERIALS = [
    (r'texture', dict(specularity=1.5)),
    (r'interior|panel|seat', dict(specularity=1.5)),
    (r'engine', dict(specularity=2.0)),
    # the dials and the glass keep the values that they have: a rebuild would give them the recipe's roughness
    (r'alt|asi|tach|.*glass.*', {}),
    COAMING,
    # the bulkhead's pine and its dials (bulkhead.py) and the cowls' aluminium (finishes.py), whose .mat
    # files are their own scripts'
    (r'bulkhead|board_.*|cowl|propeller|cover|spoke', {}),
]
