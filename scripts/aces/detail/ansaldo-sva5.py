"""The Ansaldo SVA.5: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its SPA 6A's exhausts are its own parts; its interior's texels are shared, and laid in the texture."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'ansaldo-sva5'

globals().update(places(AIRCRAFT))
PATCHES = 6

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces(), positional=False),
}
