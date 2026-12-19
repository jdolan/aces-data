"""The Pfalz D.III: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Mercedes D.IIIa's exhaust stack is on the right. X-Plane's model names no parts: the surfaces
recipe's are split by place."""
from shared import COAMING, from_surfaces, places

AIRCRAFT = 'pfalz-d3'

globals().update(places(AIRCRAFT, exhausts='right'))
PATCHES = 6

SKINS = {
    'pfalz': dict(classes=from_surfaces(), machining=2.0),
    'propeller': dict(classes=['lacquer'], positional=False),
    'coaming': COAMING,
}
