"""The RAF S.E.5a: what each of its parts is made of, and how each looks. See acsurfaces.py."""
from common import CLASSES, TAPE, COAMING

# The fuselage's linen read as stucco: its relief was the source's painted mottle, raised. Less of it, on the wings too.
CLASSES = dict(CLASSES, fabric=dict(CLASSES['fabric'], detail=1.5), ribbed=dict(CLASSES['ribbed'], detail=3.0))

AIRCRAFT = 'raf-se5a'

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.143 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
ROUGHNESS = 1.25

# FGAddon's RAF-S-E-5/Models, converted as target/aces/docs/models-raf-se5a.txt says. The
# instruments' faces take textures of their own, flat.
SOURCE = '~/Coding/aces-sources/se5a/dl/x/RAF-S-E-5/Models'
FILES = [('se5.ac', 'se5'), ('Interior/interior.ac', 'interior'), ('Interior/Panel/panel.ac', 'panel'),
         ('Effects/Weapons/3D/gun.ac', 'gun')]
DROPS = [r'^se5/(propblur|propdisc)$', r'/HDR[^/]*$']

SKINS = {
    'texture': dict(
        source='texture.png', material='aircraft/raf-se5a/texture', diffuse=SOURCE + '/texture.png',
        aliases=['aircraft/raf-se5a/texture_cowl'],                     # finishes.py's nose panels, which keep the skin
        rewooded=True,                                                  # parts.py took the struts, wires, wheels and pipes
        rules=[
            (r'/(ailes[HB2]|aileron[DG][BH]|derive|direction|profondeur)$', 'ribbed'),
            (r'/fuselage$', 'fabric'),
            (r'/(capot|trous|bol|bouchon|air|moteur|echapes|tourvitres)$', 'metal'),
            (r'/roue[DG]$', 'tyre'),
            (r'/helice$', 'prop'),
            (r'.', 'strut'),
        ],
        ribs=[
            dict(TAPE, name='upper wing', objects=r'/(ailesH|aileron[DG]H)$', span='z', mirror=True, spacing=0.30,
                 offset=0.0),
            dict(TAPE, name='lower wing', objects=r'/(ailesB|aileron[DG]B)$', span='z', mirror=True, spacing=0.30,
                 offset=0.30),
            dict(TAPE, name='tailplane and elevator', objects=r'/(ailes2|profondeur)$', span='z', mirror=True,
                 spacing=0.22, offset=0.0),
            dict(TAPE, name='fin and rudder', objects=r'/(derive|direction)$', span='y', spacing=0.2, offset=0.0),
        ],
    ),
    'interior': dict(source='Interior/interior.png', material='aircraft/raf-se5a/interior',
                     rules=[(r'.', 'interior')]),
    'panel': dict(source='Interior/Panel/panel.png', material='aircraft/raf-se5a/panel', rules=[(r'.', 'interior')]),
}

# The Vickers on the fuselage is FlightGear's Sopwith Camel's (vickersMG-ver6.ac): its textures are the Camel's,
# which target/aces/docs/models-raf-se5a.txt says were appended, so their sources are that aircraft's.
CAMEL = '../../../../../camel-dl/x/sopwithCamel/Models/Textures/'
# and its classes, as the Camel's recipe has them.
CLASSES = dict(
    CLASSES,
    varnish=dict(detail=5.5, spec=0.45, grime=0.4),
    alloy=dict(detail=6.0, spec=0.8, grime=0.25),
    cast=dict(detail=6.0, spec=0.5, grime=0.4),
)
TEXTURES = {
    'wood1': dict(source=CAMEL + 'wood1.rgb', cls='varnish'),
    'brushed_alloy': dict(source=CAMEL + 'brushed_alloy.rgb', cls='alloy'),
    'brushed_brass2': dict(source=CAMEL + 'brushed_brass2.rgb', cls='alloy'),
    'bolt-m8': dict(source=CAMEL + 'bolt-M8.rgb', cls='cast'),
    'rivet_888888': dict(source=CAMEL + 'rivet.rgb', cls='cast'),
}

# The cockpit's padded rim (interior/inttour), in leather of its own (acleather.py).
RIMS = [dict(name='cockpit', material='interior', skin='interior', objects=r'/inttour$')]

# The fin's lower part, under the fuselage, is painted as wood, apart from the fin's linen.
REGIONS = [dict(skin='texture', rect=(1350, 1620, 1790, 1960), cls='strut')]

UNIFORM = dict({k: 0.6 for k in ('ai', 'alt', 'asi', 'tach', 'vsi')}, palette=0.5)

MATERIALS = [
    # the fabric and the panel as Jay set them in the aircraft viewer
    (r'texture(-[A-Za-z0-9_-]+)?', dict(roughness=2.75, hardness=1.56, specularity=2.18)),     # and its liveries'
    (r'.*glass.*', dict(roughness=0.0, hardness=3.0, specularity=6.0)),
    (r'texture_cowl(-[A-Za-z0-9_-]+)?', dict(roughness=2.0, hardness=1.5, specularity=2.25)),   # the detail recipe's `also`
    (r'interior', dict(hardness=2.0, specularity=1.5)),
    (r'panel', dict(roughness=1.36, hardness=1.58, specularity=1.04)),
    (r'gunsteel', dict(roughness=0.7, hardness=1.5, specularity=2.0)),                # acgunmetal.py's
    (r'radiator', dict(roughness=1.25, hardness=1.5, specularity=2.0)),               # engine_bay.py's
    (r'dope', dict(roughness=1.0, hardness=1.56, specularity=2.18)),                  # parts.py's
    (r'exhaust', dict(roughness=1.0, hardness=1.0, specularity=1.5)),
    (r'propeller', dict(roughness=0.75, hardness=1.25, specularity=3.0)),
    (r'valvecover', dict(roughness=1.0, hardness=1.5, specularity=2.0)),
    (r'noseshell|fillercap', dict(roughness=1.0, hardness=1.5, specularity=2.0)),
    (r'ai|alt|asi|tach|vsi', dict(roughness=0.0, hardness=2.0, specularity=2.0)),
    (r'wood1(_[0-9a-f]{6})?', dict(hardness=2.5, specularity=2.0, normalmap='wood1', specularmap='wood1')),
    (r'brushed_alloy(_[0-9a-f]{6})?', dict(hardness=4.0, specularity=3.0, normalmap='brushed_alloy',
                                           specularmap='brushed_alloy')),
    (r'brushed_brass2(_[0-9a-f]{6})?', dict(hardness=4.0, specularity=3.0, normalmap='brushed_brass2',
                                            specularmap='brushed_brass2')),
    (r'bolt-m8(_[0-9a-f]{6})?', dict(hardness=3.0, specularity=2.0, normalmap='bolt-m8', specularmap='bolt-m8')),
    (r'rivet_888888', dict(hardness=3.0, specularity=2.0)),
    (r'palette', dict(roughness=0.0, hardness=3.0, specularity=2.0)),
    COAMING,
]
