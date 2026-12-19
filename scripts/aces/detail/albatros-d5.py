"""The Albatros D.Va: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Mercedes D.IIIa's exhaust stack is on the right; its plywood fuselage varnished, where the paint
leaves the wood. X-Plane's model names no parts: the surfaces recipe's are split by place. The
'parts' and 'wheels' textures' texels are shared by many places, and laid in the texture."""
from shared import COAMING, from_surfaces, places

AIRCRAFT = 'albatros-d5'

globals().update(places(AIRCRAFT, exhausts='right'))
PATCHES = 6

SKINS = {
    'fuselage': dict(classes=from_surfaces()),
    'wings_left': dict(classes=from_surfaces()),
    'wings_right': dict(classes=from_surfaces()),
    'parts': dict(classes=from_surfaces(('iron', dict(parts=r'^engine$'))), positional=False, oil=0.4,
                  machining=2.0),
    'wheels': dict(classes=from_surfaces(), positional=False),
    'propeller': dict(classes=['lacquer'], positional=False),
    'coaming': COAMING,
}
