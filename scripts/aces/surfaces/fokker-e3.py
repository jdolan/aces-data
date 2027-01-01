"""The Fokker E.III: what each of its parts is made of, and how each looks. See acsurfaces.py."""
from common import CLASSES, RIDGE, COAMING
from acmaterials import DIELECTRIC

AIRCRAFT = 'fokker-e3'

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.096 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
ROUGHNESS = 2.25

# The ribs, the linen's colour and the finish go by modern colour photographs (Wikimedia Commons), looked at only:
# - "Fokker E111 Eindecker (reproduction) 246 16 (51761127337).jpg", a replica in clear-doped linen: the wing's ribs
#   show as fine lines and hardly stand, the fuselage's sides are flat and smooth, and the rudder and elevator, on
#   frames of steel tube, show no ribs at all;
# - "Replica Fokker E.III Eindecker '105 15' (49766249941).jpg", the same from the side, out of doors: a smooth
#   rudder, grey tubes, plain fabric wheel covers;
# - "Fokker E.III 'Eindecker' replica display front close-up.jpg": the cowling's dragged aluminium, the laminated
#   propeller, the dark gun.
# So the wing's ridges are drawn under the fleet's limit, and the rudder takes none. At 15 they hardly showed in the
# viewer, where both replicas show every rib as a fine line with the fabric sagging a little between.
RIB_LIMIT = 24.0

# The source's own relief on the linen is its painted mottle, which the engine drew as stucco on the fuselage's flat
# sides and as ripples on the rudder: nearly none of it is kept. The weave stays.
# The generated weave, four texels to a thread, is two centimetres on this skin and read as sacking, cloudy in the
# colour and cross-hatched in the shade: a fifth of its relief and of its tint is kept, as fine as the skin can draw.
# No relief from the old skin's own speckles on cloth (detail): they showed as pits with lit edges.
FINE = dict(detail=0.0, weave=0.005, tint_weave=0.004, weave_period=2.0)
CLASSES = dict(CLASSES, fabric=dict(CLASSES['fabric'], **FINE), ribbed=dict(CLASSES['ribbed'], **FINE))

# FGAddon's Fokker-Eindecker-EIII/Models, converted as target/aces/docs/models-fokker-e3.txt says.
# The turned copy of the compass keeps the original's UVs. The wing is ailes and the warping panels ailesD1 to 3
# and ailesG1 to 3. The instruments' faces take textures of their own, flat.
SOURCE = '~/Coding/aces-sources/fokker-e3/dl/x/Fokker-Eindecker-EIII/Models'
FILES = [('eiii.ac', 'eiii'), ('Interior/interior.ac', 'interior'), ('Interior/Panel/panel.ac', 'panel'),
         ('Interior/Panel/Instruments/compass/compass.ac', 'compass')]
# Of the airframe, only the fabric still wears the skin. acborrow.py set the Albatros D.III's Spandau in the place of
# eiii/gun, and aircraft/fokker-e3/finishes.py moved the cowling (capot, trous), the tubes (structure, axeD, axeG,
# poignees), the wires (cables), the tail skid (patte), the wheels and the propeller to materials of their own, and
# the engine with them: no face of the OBJs samples their texels.
DROPS = [r'^eiii/(propblur|propdisc|gun|capot|trous|structure|axe[DG]|poignees|cables|patte|roue[DG]|helice)$',
         r'^interior/(interieur|planchet)$',    # the cockpit's lining and floor, which finishes.py moved to their own
         r'/HDR[^/]*$']

SKINS = {
    'texture': dict(
        source='texture.png', material='aircraft/fokker-e3/texture', diffuse=SOURCE + '/texture.png',
        rules=[
            (r'/(ailes|ailes[DG][123]|profondeur)$', 'ribbed'),
            (r'/(fuselage|direction)$', 'fabric'),
        ],
        ribs=[
            dict(RIDGE, name='wing', objects=r'/(ailes|ailes[DG][123])$', span='z', mirror=True, spacing=0.30,
                 offset=0.37),
            dict(RIDGE, name='elevator', objects=r'/profondeur$', span='z', mirror=True, spacing=0.22, offset=0.0),
        ],
    ),
    'interior': dict(source='Interior/interior.png', material='aircraft/fokker-e3/interior',
                     rules=[(r'.', 'interior')]),
    'panel': dict(source='Interior/Panel/panel.png', material='aircraft/fokker-e3/panel', rules=[(r'.', 'interior')]),
    'compass': dict(source='Interior/Panel/Instruments/compass/compass.png', material='aircraft/fokker-e3/compass',
                    rules=[(r'/(face|marques)$', 'gauge'), (r'/tour$', 'fittings'), (r'.', 'interior')]),
}

UNIFORM = {k: DIELECTRIC for k in ('alt', 'asi', 'tach', 'turn')}

# The cockpit's padded front (eiii/protection), in leather of its own (acleather.py).
RIMS = [dict(name='cockpit', material='texture', skin='texture', objects=r'/protection$')]

MATERIALS = [
    # the skin's maps and its .mat are aircraft/fokker-e3/relief.py's in the end (roughness 1, specularity 4), written
    # over these; so are the cowl's, the propeller's, the tube's, the linen's and the floor's specular maps
    (r'texture', dict(specularity=1.5)),
    (r'interior|panel|compass', dict(specularity=1.5)),
    # written whole by aircraft/fokker-e3/finishes.py, with their finishes: left as they are
    (r'cowl|band|linen|lining|floor|propeller|gunsteel|tube', {}),
    # the dials' faces and the glass are flat: a roughness of 0, which a rebuild must not raise
    (r'alt|asi|tach|turn', dict(specularity=2.0, roughness=0.0)),
    (r'.*glass.*', dict(specularity=6.0, roughness=0.0)),
    COAMING,
]
