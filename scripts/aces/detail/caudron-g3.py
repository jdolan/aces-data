"""The Caudron G.3: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

A rotary at the nose of its nacelle throws its castor oil aft over the nacelle and the booms. Its
engine's texture is shared by its cylinders, and laid in the texture."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'caudron-g3'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 6

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces(), positional=False),
    'engine': dict(classes=['iron'], positional=False, oil=1.0),
    'coaming': COAMING,
}
