"""The Ansaldo SVA.5: what each of its parts is made of, and how each looks. See acsurfaces.py."""
from common import CLASSES, ridge

AIRCRAFT = 'ansaldo-sva5'

# The skin's paint is plywood.py's, not the package's, whose picture (`source`) still carries 11721's lion, its
# stains and its shading: none of that may stand in the relief or dull the shine, so the classes of the skin take
# no detail and no grime from it. The varnished plywood shines more than the fleet's (volandia-sva9-riva-02).
CLASSES = dict(CLASSES)
for _c in ('ribbed', 'plywood', 'metal'):
    CLASSES[_c] = dict(CLASSES[_c], detail=0.0, grime=0.0)
CLASSES['plywood']['spec'] = 0.5
CLASSES['plywood']['grain'] = 0.0    # the grain's relief broke the deck's highlight into wool; the picture has the grain

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.128 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
ROUGHNESS = 1.5

# FGAddon's Ansaldo-SVA5/Models, converted as target/aces/docs/models-ansaldo-sva5.txt says. Its
# tailplane is ailes2, its elevator profondeur, its fin derive, its rudder direction and its tail skid
# pate. The instruments' faces take textures of their own, flat.
SOURCE = '~/Coding/aces-sources/sva5/dl/x/Ansaldo-SVA5/Models'
FILES = [('sva5.ac', 'sva5'), ('Interior/interior.ac', 'interior'), ('Interior/Panel/panel.ac', 'panel'),
         ('Interior/Seat/seat.ac', 'seat'), ('Interior/Panel/Instruments/yoke/yoke.ac', 'yoke')]
# What finishes.py takes off the skin, onto materials of its own, is dropped here with it.
DROPS = [r'^sva5/(propblur|propdisc)$', r'/HDR[^/]*$',
         r'^sva5/(structure|axe|cable.*|attaches|tourvitres|oil|oil\.001|bol|bord|echappes|roue[DG]|helice|pate)$']
# The plain machine's skin, which aircraft/ansaldo-sva5/plywood.py paints: varnished plywood, clean linen.
PLAIN = '~/Coding/aces-sources/sva5/up/texture_plain.png'

SKINS = {
    'texture': dict(
        source='texture.png', material='aircraft/ansaldo-sva5/texture', diffuse=PLAIN, rewooded=True,
        rules=[
            (r'/(ailes[HB2]|aileron[DG]|derive|direction|profondeur)$', 'ribbed'),
            (r'/fuselage$', 'plywood'),
            (r'/trous$', 'metal'),
            (r'.', 'strut'),
        ],
        ribs=[
            ridge(ROUGHNESS, name='upper wing', objects=r'/(ailesH|aileron[DG])$', span='z', mirror=True, spacing=0.30,
                 offset=0.0),
            ridge(ROUGHNESS, name='lower wing', objects=r'/ailesB$', span='z', mirror=True, spacing=0.30, offset=0.414),
            # An upright surface in the sun shows a rib four times as strongly as a wing does, and the tail's ribs
            # stand close: 0.4 on the tailplane, and nearly none on the fin and rudder, which banded at a third: the
            # survivors' rudders show their ribs as lines, not ridges (vigna-di-valle-targeta-2023).
            ridge(ROUGHNESS, 0.4, name='tailplane and elevator', objects=r'/(ailes2|profondeur)$', span='z', mirror=True,
                 spacing=0.22, offset=0.0),
            ridge(ROUGHNESS, 0.12, name='fin and rudder', objects=r'/(derive|direction)$', span='y', spacing=0.2, offset=0.1),
        ],
    ),
    'interior': dict(source='Interior/interior.png', material='aircraft/ansaldo-sva5/interior',
                     rules=[(r'.', 'interior')]),
    'panel': dict(source='Interior/Panel/panel.png', material='aircraft/ansaldo-sva5/panel',
                  diffuse='~/Coding/aces-sources/sva5/up/panel_plain.png',     # cockpit.py's walnut board
                  rules=[(r'.', 'interior')]),
    'seat': dict(source='Interior/Seat/seat.png', material='aircraft/ansaldo-sva5/seat', rules=[(r'.', 'interior')]),
    'yoke': dict(source='Interior/Panel/Instruments/yoke/yoke.png', material='aircraft/ansaldo-sva5/yoke',
                 rules=[(r'.', 'fittings')]),
}

def horns(P, N):
    """The horns of the ailerons, elevator and rudder: all on the tail skid's patch of wood but the skid,
    under the tail."""
    return P['y'] > -0.15


# The sheet is 4096 a side (plywood.py), and these rectangles are in its texels.
# The control horns sample the tail skid's wood, and their linen class took the skid's texels there:
# give them steel of their own. They leave the patch of wood the skid keeps, whole.
SPLITS = [
    dict(name='horns', skin='texture', objects=r'/(aileron[DG]|profondeur|direction)$',
         wearing=[(1600, 3560, 2560, 4096)], test=horns, rect=(2860, 1740, 3420, 2300), colour=(110, 112, 115),
         cls='fittings'),
]

# The fuselage's object holds the engine's louvred side panels and the radiator's grille at the nose,
# painted as metal.
REGIONS = [dict(skin='texture', rect=r, cls='metal')
           for r in ((510, 256, 1552, 482), (2460, 874, 3502, 1102), (3072, 3066, 3588, 3594))]
# The ailerons' hinge edges sample the cables' strip of the metal palette: that strip is the cables'.
REGIONS += [dict(skin='texture', rect=(3680, 3790, 4068, 3822), cls='strut')]

UNIFORM = {k: 0.6 for k in ('alt', 'oilpress', 'tach')}

MATERIALS = [
    (r'cowl|louvre|leather|exhaust|disc|propeller', {}),         # finishes.py's own, whole
    # the skin's and the interior's are as Jay saved them from the viewer
    (r'texture(-[a-z]+)?', dict(hardness=1.0, specularity=3.25)),   # and its liveries'
    (r'interior', dict(hardness=1.0, specularity=1.25)),
    (r'panel|seat', dict(hardness=2.0, specularity=1.5)),
    (r'yoke', dict(hardness=2.5, specularity=2.0)),
    (r'alt|oilpress|tach', dict(hardness=2.0, specularity=2.0, roughness=0.0)),
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0, roughness=0.0)),
]
