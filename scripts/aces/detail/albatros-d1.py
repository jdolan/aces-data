"""The Albatros D.I: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Mercedes D.III's exhaust pipe is on the right, its plywood fuselage varnished where the paint leaves the wood.
Its two Spandaus share their texels."""
from shared import FG, from_surfaces, places

AIRCRAFT = 'albatros-d1'

globals().update(places(AIRCRAFT, exhausts='right'))
PATCHES = 6

SKINS = {
    'albd2_f': dict(classes=from_surfaces(*FG, ('exhaust', dict(any_parts=r'/Pipe$')))),
    'albd2_w': dict(classes=from_surfaces()),
    'albintwalls': dict(classes=from_surfaces(), positional=False),
    'wood2': dict(classes=from_surfaces(), positional=False),
    'spandau': dict(classes=['blued'], positional=False),
}
