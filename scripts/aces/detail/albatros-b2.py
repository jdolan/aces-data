"""The Albatros B.II: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

A two-seater with a Mercedes D.II: its exhaust stack on the right, its plywood fuselage varnished."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'albatros-b2'

globals().update(places(AIRCRAFT, exhausts='right'))
PATCHES = 6

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces()),
    'coaming': COAMING,
}
