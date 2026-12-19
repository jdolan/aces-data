"""The Caproni Ca.3: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Three Isotta Fraschini: two tractors on the booms, a pusher behind the nacelle. The engines' and
the guns' textures are each shared by all of them, and laid in the texture."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'caproni-ca3'

globals().update(places(AIRCRAFT))
PATCHES = 8

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces(), positional=False),
    'engine': dict(classes=['iron'], positional=False, oil=0.9),
    'gun': dict(classes=['blued'], positional=False, machining=2.0),
}
