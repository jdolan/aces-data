"""The Sopwith 5F.1 Dolphin: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its V-8 sweats oil from the cowl and sooties the fuselage behind its manifolds. Its conversion gave every texel one place on the
model, and its surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'sopwith-dolphin'

globals().update(places(AIRCRAFT))
PATCHES = 6


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    'wings': dict(classes=from_surfaces(), wear=0.45, scratches=0.35),
    'fuselage': dict(classes=from_surfaces(metal='paint')),
    'tail': dict(classes=from_surfaces()),
    'fittings': dict(classes=from_surfaces(strut='paint')),
    'propeller': dict(classes=from_surfaces()),
    'dials': dict(classes=['gauge'], positional=False),
    'alloy': plain('aluminium'),
    'gun': dict(classes=from_surfaces()),
    'exhaust': plain('exhaust'),
}
