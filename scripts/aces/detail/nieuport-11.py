"""The Nieuport 11: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Le Rhone 9C throws its castor oil aft under the cowl and along the fuselage."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'nieuport-11'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 5

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces(), positional=False),
}
