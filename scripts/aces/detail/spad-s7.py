"""The SPAD VII: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Hispano-Suiza's exhausts are its own parts, stubs each side of the cowl."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'spad-s7'

globals().update(places(AIRCRAFT))
PATCHES = 6

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces()),
    'coaming': COAMING,
}
