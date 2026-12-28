"""The Sopwith Triplane: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Clerget rotary throws its castor oil aft under the cowl and along the fuselage. Its conversion gave every texel
one place on the model, and its surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'sopwith-triplane'

globals().update(places(AIRCRAFT, rotary=True))
# The fleet's oil and grime drew the linen in heavy brown streaks, and its patches in pale squares: as the Pup, the
# same maker's linen, it is clean but for a little oil aft of the cowl.
PATCHES = 0
OIL = 0.3
GRIME = 0.5


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    # the wings' and the tail's grime lay in dark bands beside every rib: a quarter of the fleet's
    'wings': dict(classes=from_surfaces(), wear=0.1, scratches=0.2, grime=0.1, oil=0.0),
    # clean doped linen: the fleet's scratches read as scuffed metal on it
    'fuselage': dict(classes=from_surfaces(metal='paint'), scratches=0.2, wear=0.5),
    'tail': dict(classes=from_surfaces(), wear=0.1, grime=0.1, oil=0.0),
    'fittings': dict(classes=from_surfaces(strut='paint')),
    'propeller': dict(classes=from_surfaces()),
    'dials': dict(classes=['gauge'], positional=False),
    'iron': plain('iron'),
    'alloy': plain('aluminium'),
    'brass': plain('brass'),
    'gun': dict(classes=from_surfaces()),
}
