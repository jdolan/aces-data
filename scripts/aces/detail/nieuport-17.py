"""The Nieuport 17: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Le Rhone 9J throws its castor oil aft under the cowl and along the fuselage. Its cowl is
aluminium where its paint is grey. X-Plane's model names no parts: the surfaces recipe's are split by
place. The engine's and the propeller's texels are shared, and laid in the texture."""
from shared import COAMING, from_surfaces, places

AIRCRAFT = 'nieuport-17'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 5

SKINS = {
    'ali': dict(classes=from_surfaces()),
    'fuso': dict(classes=from_surfaces()),
    'dentro': dict(classes=from_surfaces(), machining=2.0),
    'propeller': dict(classes=['lacquer'], positional=False),
    'rhone': dict(classes=['iron'], positional=False, oil=1.0),
    'coaming': COAMING,
}
