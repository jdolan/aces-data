"""The Handley Page O/400: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Two Rolls-Royce Eagles in nacelles on the wings: their engines and exhausts are their own parts."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'handley-page-o400'

globals().update(places(AIRCRAFT))
PATCHES = 10

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces()),
    'coaming': COAMING,
}
