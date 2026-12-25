"""The Breguet 14: what each of its parts is made of, and how each looks. See acsurfaces.py."""
from common import CLASSES, ridge, COAMING

AIRCRAFT = 'breguet-14'

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.142 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
ROUGHNESS = 1.25

# The ribs go by modern colour photographs of the survivor at Le Bourget, no. 2016 (~/Coding/aces-sources/photos/
# breguet-14: bourget-5.jpg from above, bourget-3.jpg from below): on the upper surfaces they hardly show, and on
# the lower they are soft, even lines with the tapes barely raised. So they are drawn well under the fleet's limit.
RIB_LIMIT = 16.0

# FGAddon's Breguet-14/Models, converted as target/aces/docs/models-breguet-14.txt says. The
# instruments' scaled copies are left out: their faces take textures of their own, flat.
SOURCE = '~/Coding/aces-sources/dl-Breguet-14/x/Breguet-14/Models'
FILES = [('breguet14.ac', 'breguet14'), ('Interior/interior.ac', 'interior'),
         ('Interior/Panel/panel.ac', 'panel'), ('Interior/Seat/seat.ac', 'seat'),
         ('Interior/Panel/Instruments/pedals-yoke/pedals-yoke.ac', 'pedals-yoke')]
# Of the airframe, only the fabric still wears the skin: aircraft/breguet-14/parts.py moved the struts (structure),
# the undercarriage (axes, entreroues), the wires (cables*), the exhaust (echappe), the radiator's bars (grille), the
# filler cap (bouchon), the propeller and its boss (helice, bol), the wheels (roue*), the tail skid (pate) and the
# windows' frames to materials of their own, and the fuselage's nose with them (so `rewooded`, below).
DROPS = [r'^breguet14/(propblur|propdisc|cachesfenetres)$', r'^interior/(intparbrise\.001|intcachefentres)$',
         r'^breguet14/(structure|axes|entreroues|cable.*|echappe|grille|bouchon|helice|bol|roue[DG]|pate|tourparbrise|tourvitres)$',
         r'/HDR[^/]*$']

SKINS = {
    'texture': dict(
        # The shipped texture.png is the French army's livery, not the default (the Latecoere airline's).
        source='Liveries/2048x2048/army.png', texture='texture.png', material='aircraft/breguet-14/texture',
        # the same paint at 4096, its roundels drawn again and the black rectangle about the pilot's cockpit painted
        # over (aircraft/breguet-14/skin.py)
        diffuse='~/Coding/aces-sources/breguet-14-up/army4k.png',
        rules=[
            (r'/(ailesH|ailesB|ailes2|aileron[DG]|direction|profondeur)$', 'ribbed'),
            (r'/fuselage$', 'fabric'),
            (r'/trous$', 'metal'),
            (r'.', 'strut'),
        ],
        rewooded=True,
        # The paint's ribs are faint lines about 0.345 m apart: an even comb, laid on each island.
        ribs=[ridge(ROUGHNESS, name='wings and tail', objects=r'/(ailesH|ailesB|ailes2|aileron[DG]|direction|profondeur)$',
                   span='z', stations='comb', spacing=0.345, min_island=20000)],
    ),
    # the cockpit's wood, which the source paints as bright orange planks, in plywood brown and dark walnut
    # (aircraft/breguet-14/skin.py)
    'interior': dict(source='Interior/interior.png', material='aircraft/breguet-14/interior',
                     diffuse='~/Coding/aces-sources/breguet-14-up/interior.png', rules=[(r'.', 'interior')]),
    'panel': dict(source='Interior/Panel/panel.png', material='aircraft/breguet-14/panel',
                  diffuse='~/Coding/aces-sources/breguet-14-up/panel.png', rules=[(r'.', 'interior')]),
    'seat': dict(source='Interior/Seat/seat.png', material='aircraft/breguet-14/seat', rules=[(r'.', 'interior')]),
    'pedals-yoke': dict(source='Interior/Panel/Instruments/pedals-yoke/pedals-yoke.png',
                        material='aircraft/breguet-14/pedals-yoke', rules=[(r'.', 'fittings')]),
}

# The control horns of the ailerons, elevator and rudder sample a square of the metal palette, which
# the cables, axles, spinner and exhausts share: it is steel, not the surfaces' linen.
# (in the texels of the 4096 diffuse: a recipe's rectangles are not scaled with it)
REGIONS = [dict(skin='texture', rect=(3692, 3704, 3960, 3972), cls='fittings')]

# The instruments' faces: flat, with a glint for their glass.
UNIFORM = {k: 0.6 for k in ('alt', 'compass', 'controleur', 'fuel', 'oilpress', 'oiltemp', 'press', 'tach',
                            'temp')}

# The padded roll about the cockpits (breguet14/boudin), in leather of its own (acleather.py).
RIMS = [dict(name='cockpit', material='texture', skin='texture', objects=r'/boudin$')]

MATERIALS = [
    # the values that Jay saved from the viewer, for the skin, the cockpit's lining and its leather rim
    (r'texture', dict(hardness=1.0, specularity=3.25)),
    (r'interior', dict(hardness=1.0, specularity=1.25)),
    (r'coaming', dict(hardness=1.0, specularity=1.25, roughness=1.0)),
    # written whole by aircraft/breguet-14/parts.py, with their finishes: left as they are
    (r'cowl|strut|exhaust|cover|propeller|ring|belly|deck', {}),
    (r'panel|seat', dict(hardness=2.0, specularity=1.5)),
    (r'pedals-yoke', dict(hardness=3.0, specularity=2.0)),
    (r'alt|compass|controleur|fuel|oilpress|oiltemp|press|tach|temp', dict(hardness=2.0, specularity=2.0, roughness=0.0)),
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0, roughness=0.0)),
    COAMING,
]
