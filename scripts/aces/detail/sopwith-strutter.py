"""The Sopwith 1 1/2 Strutter: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Clerget rotary throws its castor oil aft under the cowl and along the fuselage. Its conversion gave every texel one place on the
model, and its surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'sopwith-strutter'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 6
# the castor oil lightly: at full strength it lies along the fuselage in brown stripes, as wood grain on cloth
OIL = 0.3


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    # little dirt on the wings: it gathers in rings inside the roundels and in bands along the ribs
    'wings': dict(classes=from_surfaces(), wear=0.45, scratches=0.35, dirt=0.3),
    # the cowling's paint hardly chipped: at full wear it is flecked white all over
    'fuselage': dict(classes=from_surfaces(metal='paint'), wear=0.3, scratches=0.3),
    'tail': dict(classes=from_surfaces(), dirt=0.3),
    'fittings': dict(classes=from_surfaces(strut='paint')),
    'propeller': dict(classes=from_surfaces()),
    'dials': dict(classes=['gauge'], positional=False),
    'parabellum': dict(classes=from_surfaces()),
    'iron': plain('iron'),
    'alloy': plain('aluminium'),
    'brass': plain('brass'),
    'gun': dict(classes=from_surfaces()),
}
