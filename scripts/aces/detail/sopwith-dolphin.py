"""The Sopwith 5F.1 Dolphin: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its V-8 sweats oil from the cowl and sooties the fuselage behind its manifolds. Its conversion gave every texel one place on the
model, and its surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'sopwith-dolphin'

globals().update(places(AIRCRAFT))
# no patches, and a third of the oil: the khaki turned to blotches and brown streaks
PATCHES = 0
OIL = 0.15
# and a third of the grime and dirt: C3988's linen is clean and even, above and below, and the undersides read as
# stained stone (photos/sopwith-dolphin/hendon-underside-lower-wing-left.jpg)
GRIME = 0.3
DIRT = 0.3
# and a sixth of the wheels' mud, which was a speckled square under each lower wing's root
for wheel in WHEELS:
    wheel['amount'] = 0.15 * wheel.get('amount', 1.0)


# The nose's sheet metal (acnose.py) takes a finish of its own, `nose`: the Camel's, as Jay set it.
NOSE = dict(roughness=3.15, hardness=4.47, specularity=2.36)


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    'wings': dict(classes=from_surfaces(), wear=0.1, scratches=0.1),
    'fuselage': dict(classes=from_surfaces(metal='paint'), wear=0.1, scratches=0.1, also=dict(nose=NOSE)),
    'tail': dict(classes=from_surfaces(), wear=0.1, scratches=0.1),
    'fittings': dict(classes=from_surfaces(strut='paint'), wear=0.0, scratches=0.0),
    'propeller': dict(classes=from_surfaces()),
    'dials': dict(classes=['gauge'], positional=False),
    'alloy': plain('aluminium'),
    'gun': dict(classes=from_surfaces()),
    'exhaust': plain('exhaust'),
}
