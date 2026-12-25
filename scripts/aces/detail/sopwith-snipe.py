"""The Sopwith Snipe: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Bentley rotary throws its castor oil aft under the cowl and along the fuselage. Its conversion gave every texel one place on the
model, and its surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'sopwith-snipe'

globals().update(places(AIRCRAFT, rotary=True))
# A peacetime squadron's machine in aluminium dope, kept clean: no oil streaks (they stood brown down a silver belly), hardly
# any grime (at 0.15 it mottled the silver underside),
# and no patches.
OIL = 0.0
GRIME = 0.05
PATCHES = 0


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    'wings': dict(classes=from_surfaces(), wear=0.2, scratches=0.15),
    'fuselage': dict(classes=from_surfaces(metal='paint')),
    'tail': dict(classes=from_surfaces()),
    # painted struts a hand's width across: chips a texel wide speckle them
    'fittings': dict(classes=from_surfaces(strut='paint'), wear=0.0, scratches=0.0),
    'propeller': dict(classes=from_surfaces()),
    'dials': dict(classes=['gauge'], positional=False),
    'iron': plain('iron'),
    'alloy': plain('aluminium'),
    'brass': plain('brass'),
    'gun': dict(classes=from_surfaces()),
}
