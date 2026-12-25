"""The Gotha G.V: what each of its parts is made of, and how each looks. See acsurfaces.py. An AI
bomber, so less polished than the fighters."""
import os

from common import CLASSES, ridge, COAMING

AIRCRAFT = 'gotha-g5'

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.078 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
ROUGHNESS = 3
SOFT = 0.85

# The skin is aircraft/gotha-g5/repaint.py's, drawn afresh at 4096 from the source's, whose paint is a
# blocky enlargement: build/aircraft/gotha-g5/repaint/texture.png. Run it first. Its fabric is smooth, so
# the linen's detail raises nothing but what little shading the source has: 2, as before.
# ROUGHNESS multiplies this too: 2 at roughness 3 draws as 6 did at 1.
CLASSES = dict(CLASSES, fabric=dict(CLASSES['fabric'], detail=2.0))
REPAINT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'build',
                                        'aircraft', 'gotha-g5', 'repaint', 'texture.png'))

# FGAddon's Gotha-G-V/Models, converted as target/aces/docs/models-gotha-g5.txt says. Its tailplane is
# ailes2, its elevator profondeur and its rudder direction. The instruments' faces take textures of
# their own, flat.
SOURCE = '~/Coding/aces-sources/gotha-g5/dl/x/Gotha-G-V/Models'
FILES = [('GV.ac', 'GV'), ('Interior/interior.ac', 'interior'), ('Interior/Panel/panel.ac', 'panel'),
         ('Interior/Seats/seat.ac', 'seat'), ('Effects/Weapons/3D/guns.ac', 'guns'), ('Engine/mercedes.ac', 'mercedes')]
DROPS = [r'^GV/(propdisc|propblur)[GD]$', r'/HDR[^/]*$']

SKINS = {
    'texture': dict(
        source=REPAINT, texture='texture.png', material='aircraft/gotha-g5/texture', diffuse=REPAINT,
        # struts.py, metals.py, deck.py and edges.py moved faces off the source's texels: the model uses fewer.
        rewooded=True,
        rules=[
            (r'/(ailes[HB2]|aileron[DG][BH]|profondeur|direction)$', 'ribbed'),
            (r'/(fuselage|bosse)$', 'fabric'),
            # The nacelles (supports) are smooth painted shells: as struts they took a wood's grain, coarse
            # and deep, like sacking.
            (r'/(reservoir|trous|trous\.002|bol[DG]|supports)$', 'metal'),
            (r'/(supportbombes|supportcables|axesprof|tiges)$', 'fittings'),
            (r'/roues[DG]$', 'tyre'),
            (r'/helice[DG]$', 'prop'),
            (r'.', 'strut'),
        ],
        ribs=[
            # The D.IV's ridges as the engine draws them, softened a little, as the checklist asks of every
            # aircraft: they were RIDGE at this roughness, half as strong again, and the rudder's read as
            # corrugated iron.
            ridge(ROUGHNESS, SOFT, name='wings', objects=r'/(ailes[HB]|aileron[DG][BH])$', span='z', mirror=True,
                  spacing=0.35, offset=0.0),
            ridge(ROUGHNESS, SOFT, name='tailplane and elevator', objects=r'/(ailes2|profondeur)$', span='z',
                  mirror=True, spacing=0.25, offset=0.0),
            # The rudder has none: it stands upright in the sun, which rakes across any ridge, and even at a
            # fifth of the wings' strength it showed bars beside the plain fin.
        ],
    ),
    'interior': dict(source='Interior/interior.png', material='aircraft/gotha-g5/interior',
                     rules=[(r'.', 'interior')]),
    'panel': dict(source='Interior/Panel/panel.png', material='aircraft/gotha-g5/panel', rules=[(r'.', 'interior')]),
    'seat': dict(source='Interior/Seats/seat.png', material='aircraft/gotha-g5/seat', rules=[(r'.', 'interior')]),
    'guns': dict(source='Effects/Weapons/3D/guns.png', material='aircraft/gotha-g5/guns', rules=[(r'.', 'gunmetal')]),
    'engine': dict(source='Engine/engine.png', material='aircraft/gotha-g5/engine', rules=[(r'.', 'metal')]),
}

# The rudder's and elevator's horns sample a square of the metal palette, which the struts, tank,
# holes, bomb racks and rods share: it is steel, not the surfaces' linen.
REGIONS = [dict(skin='texture', rect=(2184, 3622, 2408, 4026), cls='fittings')]
# The wheels' covers are doped fabric inside the tyre: a disc of 134 texels about (260, 3845), in slabs. Plain
# and smooth, as the Halberstadt CL.IV's and the Fokker D.VII's are in the museums' photographs: classed with the
# painted metal, since a weave's relief on a cone's fan of faces turns about the hub and reads as a radial smear.
REGIONS += [dict(skin='texture', cls='metal', rect=(260 - int((134 ** 2 - (abs(y + 6) + 6) ** 2) ** 0.5), 3845 + y,
                                                     260 + int((134 ** 2 - (abs(y + 6) + 6) ** 2) ** 0.5), 3845 + y + 12))
            for y in range(-132, 132, 12)]

def moved_already(P, N):
    """No face: aircraft/gotha-g5/deck.py moved them."""
    return P['x'] > 1e9


# The fuselage's top and bottom, which aircraft/gotha-g5/deck.py laid flat in the free band along the skin's
# top: no source object's texture coordinates reach there, so the model's faces say that it is fabric. The
# repaint has plain fabric there already: each is "painted" with itself.
SPLITS = [
    dict(name='top deck', skin='texture', objects=r'/fuselage$', wearing=[], test=moved_already,
         rect=(0, 0, 2110, 240), copy=(0, 0, 2110, 240), cls='fabric'),
    dict(name='bottom', skin='texture', objects=r'/fuselage$', wearing=[], test=moved_already,
         rect=(0, 240, 1560, 420), copy=(0, 240, 1560, 420), cls='fabric'),
    # aircraft/gotha-g5/edges.py's: the wings' leading edges, and the nacelles' fronts, backs, tops and bellies,
    # in the top band beside the deck, and where two of the source's swatches were.
    dict(name='leading edges', skin='texture', objects=r'/fuselage$', wearing=[], test=moved_already,
         rect=(2116, 0, 3640, 232), copy=(2116, 0, 3640, 232), cls='fabric'),
    dict(name='nacelle panels', skin='texture', objects=r'/fuselage$', wearing=[], test=moved_already,
         rect=(1032, 3600, 1620, 3832), copy=(1032, 3600, 1620, 3832), cls='metal'),
]

UNIFORM = {k: 0.6 for k in ('airtemp', 'asi', 'bank', 'compass', 'mag-switch', 'man', 'rpm', 'selector', 'yoke')}

# The cockpits' padded rims (interior/inttour and contour), in leather of its own (acleather.py).
RIMS = [dict(name='cockpit', material='interior', skin='interior', objects=r'/(inttour|contour)$')]

MATERIALS = [
    (r'texture', dict(hardness=2.0, specularity=1.5)),
    (r'interior|panel|seat', dict(hardness=2.0, specularity=1.5)),
    (r'guns|engine', dict(hardness=2.5, specularity=2.0)),
    (r'airtemp|asi|bank|compass|mag-switch|man|rpm|selector|yoke', dict(hardness=2.0, specularity=2.0)),
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0)),
    COAMING,
]
