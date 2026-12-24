"""The Fokker D.VIII: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Oberursel rotary throws its castor oil aft under the cowl and along the fuselage. Its conversion
gave every texel one place on the model, and its surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'fokker-d8'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 3
# A new aircraft, in service weeks: less oil and grime than the recipes' measure, which left the pale
# underside of its wing near as dark as its top.
OIL = 0.4
GRIME = 0.5


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    # painted plywood, which chips and scratches little, and the pilot sees it close
    'wings': dict(classes=from_surfaces(plywood='paint'), wear=0.25, scratches=0.3),
    # its struts and undercarriage are steel tube, painted
    'fuselage': dict(classes=from_surfaces(strut='paint')),
    'fabric': dict(classes=from_surfaces()),
    'tail': dict(classes=from_surfaces()),
    'propeller': dict(classes=from_surfaces()),
    'iron': plain('iron'),
    'alloy': plain('aluminium'),
    'gun': plain('blued'),
}
