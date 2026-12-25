"""The Breguet 14: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Renault 12F's exhausts are its own parts, stacks up each side of the cowl."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'breguet-14'

globals().update(places(AIRCRAFT))
PATCHES = 2
# Le Bourget's machine is clean and even, above and below (bourget-2.jpg, bourget-3.jpg): the dirt and the fading at
# their full strength lay on the pale undersides as blotches, like a second camouflage.
DIRT = 0.12
FADE_AMOUNT = 0.15
OIL = 0.0
WHEELS = []                     # the wheels' mud laid speckle on the lower wing's roots (09), where the survivor is clean

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces()),
    'coaming': COAMING,
}
