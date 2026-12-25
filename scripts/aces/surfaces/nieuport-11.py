"""The Nieuport 11: what each of its parts is made of, and how each looks. See acsurfaces.py."""
from common import CLASSES, RIDGE

AIRCRAFT = 'nieuport-11'

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.146 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
ROUGHNESS = 1.25

# FGAddon's Nieuport-11/Models, converted as target/aces/docs/models-nieuport-11.txt says. The engine
# (Engine/rhone9C.ac and its nine turned blocpiston.ac) wears shared metals, by aircraft/nieuport-11/finishes.py.
# The instruments' faces take textures of their own, flat.
SOURCE = '~/Coding/aces-sources/nieuport11/dl/x/Nieuport-11/Models'
FILES = [('nieuport11.ac', 'nieuport11'), ('Interior/interior.ac', 'interior'),
         ('Interior/Panel/panel.ac', 'panel')]
# Of the airframe, the fabric, the cover plates behind the cowling (caches), the wheels' covers and the fuselage's
# edge strips (baguette) still wear the skin. rewood.py moved the interplane struts to spruce, and
# aircraft/nieuport-11/finishes.py the cowling (capot, trous), the tubes (montants, pieds, axe, tourvitres), the wires
# (cables), the tail skid (structure), the tyres, the Lewis (gun) and the propeller (helice) to materials of their own.
DROPS = [r'^nieuport11/(propblur|propdisc|freins|capot|trous|montants|pieds|axe|tourvitres|cables|structure|gun|helice)$',
         r'/HDR[^/]*$']

# The source's own relief on the linen is its painted streaks, which the engine drew as stucco on the fuselage's flat
# sides and as bark on the wings: nearly none of it is kept. The weave stays.
# The relief of the ribs drew broad dark bands under the viewer's light at the common 30 degrees: 16, as the AEG's and
# the Albatroses'.
RIB_LIMIT = 16.0
CLASSES = dict(CLASSES, fabric=dict(CLASSES['fabric'], detail=1.5), ribbed=dict(CLASSES['ribbed'], detail=1.5))

# The ribs and the finish go by colour photographs of the Musee de l'Air's original (c/n 976, shown as N 556), looked
# at only: ~/Coding/aces-sources/photos/nieuport-11/sources.md. bourget-touzeau-2020-b.jpg and bourget-aerofossile-2.jpg
# (the wings from above): the ribs are soft, slightly raised bands, so the wings keep the fleet's limit.
# bourget-2022.jpg (the side): the rudder, on a frame of steel tube, shows no ribs at all, so it takes none; the
# tailplane shows two or three as shadows.
SKINS = {
    'texture': dict(
        source='texture.png', material='aircraft/nieuport-11/texture', diffuse=SOURCE + '/texture.png',
        rewooded=True,
        rules=[
            (r'/(ailes[HB2]|aileron[DG]|profondeur)$', 'ribbed'),
            (r'/(fuselage|direction)$', 'fabric'),
            (r'/caches$', 'metal'),
            (r'.', 'strut'),
        ],
        ribs=[
            dict(RIDGE, name='upper wing', objects=r'/(ailesH|aileron[DG])$', span='z', mirror=True, spacing=0.30,
                 offset=0.0),
            dict(RIDGE, name='lower wing', objects=r'/ailesB$', span='z', mirror=True, spacing=0.30, offset=0.42),
            dict(RIDGE, name='tailplane and elevator', objects=r'/(ailes2|profondeur)$', span='z', mirror=True,
                 spacing=0.20, offset=0.0),
        ],
    ),
    'interior': dict(source='Interior/interior.png', material='aircraft/nieuport-11/interior',
                     rules=[(r'.', 'interior')]),
    'panel': dict(source='Interior/Panel/panel.png', material='aircraft/nieuport-11/panel',
                  rules=[(r'.', 'interior')]),
}

UNIFORM = {k: 0.6 for k in ('alt', 'asi', 'fuel', 'turn')}

MATERIALS = [
    (r'cowl|propeller|tube', {}),                    # aircraft/nieuport-11/finishes.py's own, with their finishes
    (r'texture(-[A-Za-z0-9_-]+)?', dict(hardness=2.0, specularity=1.5)),
    (r'interior|panel', dict(hardness=2.0, specularity=1.5)),
    (r'alt|asi|fuel|turn', dict(hardness=2.0, specularity=2.0, roughness=0.0)),
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0, roughness=0.0)),
]
