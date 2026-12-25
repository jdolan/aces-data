"""The Zeppelin-Staaken R.VI: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

A giant night bomber, sooty from its four Mercedes and the fields. Its conversion gave every texel one place on the
model, and its surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'staaken-r6'

# little oil about the engines, and less grime: on the nacelles' black paint they read as rust
globals().update(places(AIRCRAFT, oil=0.3))
GRIME = 0.6
PATCHES = 3


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    # little wear and few scratches: over 330 square metres they read as rain on the dark underside
    'wings': dict(classes=from_surfaces(), wear=0.2, scratches=0.1),
    # no chips: bare metal through the nacelles' black paint, and through the struts', reads as white flecks
    'fuselage': dict(classes=from_surfaces(metal='paint'), wear=0.0, scratches=0.0),
    'tail': dict(classes=from_surfaces()),
    # the cabin's lining is the back of the fabric, on a few texels a metre: plain cloth, as wood's grain there is swirls
    'fittings': dict(classes=from_surfaces(('linen', dict(surf='interior')), strut='paint'), wear=0.0, scratches=0.0),
    'propeller': dict(classes=from_surfaces()),
    'dials': dict(classes=['gauge'], positional=False),
    'parabellum': dict(classes=from_surfaces()),
    'iron': plain('iron'),
    'alloy': plain('aluminium'),
    'brass': plain('brass'),
    'gun': dict(classes=from_surfaces()),
    'exhaust': plain('exhaust'),
}
