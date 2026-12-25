"""The Zeppelin-Staaken R.VI: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

A giant night bomber, sooty from its four Mercedes and the fields. Its conversion gave every texel one place on the
model, and its surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'staaken-r6'

globals().update(places(AIRCRAFT))
PATCHES = 3


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    # little wear and few scratches: over 330 square metres they read as rain on the dark underside
    'wings': dict(classes=from_surfaces(), wear=0.2, scratches=0.1),
    'fuselage': dict(classes=from_surfaces(metal='paint')),
    'tail': dict(classes=from_surfaces()),
    'fittings': dict(classes=from_surfaces(strut='paint')),
    'propeller': dict(classes=from_surfaces()),
    'dials': dict(classes=['gauge'], positional=False),
    'parabellum': dict(classes=from_surfaces()),
    'iron': plain('iron'),
    'alloy': plain('aluminium'),
    'brass': plain('brass'),
    'gun': dict(classes=from_surfaces()),
    'exhaust': plain('exhaust'),
}
