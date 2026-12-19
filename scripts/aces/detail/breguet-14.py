"""The Breguet 14: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Renault 12F's exhausts are its own parts, stacks up each side of the cowl."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'breguet-14'

globals().update(places(AIRCRAFT))
PATCHES = 7

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces()),
    'coaming': COAMING,
}
