"""The Gotha G.V: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Two Mercedes D.IVa pushers on the wings: their oil goes aft onto the wings' trailing edges and
the tail. The engines' and guns' textures are each shared, and laid in the texture."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'gotha-g5'

globals().update(places(AIRCRAFT))
PATCHES = 9

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces(), positional=False),
    'panel': dict(classes=from_surfaces(), positional=False),
    'engine': dict(classes=['iron'], positional=False, oil=0.9),
    'guns': dict(classes=['blued'], positional=False, machining=2.0),
    'coaming': COAMING,
}
