"""The Sopwith Snipe: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Bentley rotary throws its castor oil aft under the cowl and along the fuselage. Its conversion gave every texel one place on the
model, and its surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'sopwith-snipe'

globals().update(places(AIRCRAFT, rotary=True))
# A new machine in PC10, lightly weathered: at the fleet's full grime and oil the olive streaked and the grey cowl
# turned muddy. No repair patches, whose square outlines read as faults, and no mud from the wheels, which fell as
# dark specks on the belly.
OIL = 0.25
GRIME = 0.2
WEAR = 0.6
SCRATCHES = 0.4
PATCHES = 0
WHEELS = []


# The nose's sheet metal (acnose.py) takes a finish of its own, `nose`: the Camel's, as Jay set it.
NOSE = dict(roughness=3.15, hardness=4.47, specularity=2.36)


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    'wings': dict(classes=from_surfaces()),
    'fuselage': dict(classes=from_surfaces(metal='paint'), also=dict(nose=NOSE)),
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
