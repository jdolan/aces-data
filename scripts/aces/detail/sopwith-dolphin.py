"""The Sopwith 5F.1 Dolphin: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its V-8 sweats oil from the cowl and sooties the fuselage behind its manifolds. Its conversion gave every texel one place on the
model, and its surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'sopwith-dolphin'

globals().update(places(AIRCRAFT))
# no patches, and a third of the oil: the khaki turned to blotches and brown streaks
PATCHES = 0
OIL = 0.3


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    'wings': dict(classes=from_surfaces(), wear=0.2, scratches=0.15, grime=0.5),
    'fuselage': dict(classes=from_surfaces(metal='paint'), wear=0.2, scratches=0.15, grime=0.5),
    'tail': dict(classes=from_surfaces(), wear=0.2, scratches=0.15, grime=0.5),
    'fittings': dict(classes=from_surfaces(strut='paint'), wear=0.0, scratches=0.0),
    'propeller': dict(classes=from_surfaces()),
    'dials': dict(classes=['gauge'], positional=False),
    'alloy': plain('aluminium'),
    'gun': dict(classes=from_surfaces()),
    'exhaust': plain('exhaust'),
}
