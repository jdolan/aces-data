"""The Nieuport 17: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Le Rhone 9J throws its castor oil aft under the cowl and along the fuselage. Its cowl is
aluminium where its paint is grey. X-Plane's model names no parts: the surfaces recipe's are split by
place. The engine and the propeller are finishes.py's."""
from shared import COAMING, from_surfaces, places

AIRCRAFT = 'nieuport-17'

globals().update(places(AIRCRAFT, rotary=True))
# A plain machine: no repair patches, and far less of the castor oil and the grime, which read as brown blotches
# on aluminium dope.
PATCHES = 0
OIL = 0.2
GRIME = 0.15
# and the dope's fading in clouds and its scratches, which read as soiled linen: the photographs show an even silver
FADE = 0.3
SCRATCHES = 0.4

SKINS = {
    'ali': dict(classes=from_surfaces()),
    'fuso': dict(classes=from_surfaces()),
    'dentro': dict(classes=from_surfaces(), machining=2.0),
    'coaming': COAMING,
}
