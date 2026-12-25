"""The Nieuport 11: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Le Rhone 9C throws its castor oil aft under the cowl and along the fuselage."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'nieuport-11'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 5
# The weathering's oil and grime lay long dark streaks down the chord and along the fuselage, which read as bark on
# the camouflage: a third of the oil, and less than half of the grime on the airframe's skin.
OIL = 0.3

SKINS = {
    'texture': dict(classes=from_surfaces(*FG), grime=0.4, wear=0.6),
    'interior': dict(classes=from_surfaces(), positional=False),
}
