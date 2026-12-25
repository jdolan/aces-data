"""The AEG G.IV: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

A night bomber, sooty from its two Mercedes and the fields. Its conversion gave every texel one place on the
model, and its surfaces recipe classes them by its atlas's bands."""
from shared import COAMING, from_surfaces, places

AIRCRAFT = 'aeg-g4'

globals().update(places(AIRCRAFT))
# no patches: one lay across the round of the nose, a pale shape with a hard edge
PATCHES = 0


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    'wings': dict(classes=from_surfaces(), wear=0.45, scratches=0.35),
    # less wear: it follows each chart's border, which on the round nose cap lies across smooth plywood
    'fuselage': dict(classes=from_surfaces(metal='paint'), wear=0.45),
    'tail': dict(classes=from_surfaces()),
    # steel tube in black paint, a hand's width across: chips and scratches a texel wide speckle it white
    'fittings': dict(classes=from_surfaces(strut='paint'), wear=0.0, scratches=0.0),
    'propeller': dict(classes=from_surfaces()),
    'coaming': COAMING,
    'dials': dict(classes=['gauge'], positional=False),
    'parabellum': dict(classes=from_surfaces()),
    'iron': plain('iron'),
    'alloy': plain('aluminium'),
    'exhaust': plain('exhaust'),
}
