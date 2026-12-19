"""The Nieuport 11: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Le Rhone 9C throws its castor oil aft under the cowl and along the fuselage; its cylinders
share their texels, laid in the texture."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'nieuport-11'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 5

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces(), positional=False),
    'rhone9c': dict(classes=['iron'], positional=False, oil=1.0),
}
