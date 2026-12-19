"""The Fokker E.III: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Oberursel rotary throws its castor oil aft along the fuselage; its gun is blued."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'fokker-e3'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 5

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces(), positional=False),
    'coaming': COAMING,
}
