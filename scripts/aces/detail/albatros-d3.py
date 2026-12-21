"""The Albatros D.III: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Mercedes D.IIIa's exhaust pipe is on the right, its plywood fuselage varnished where the paint
leaves the wood. Its two Spandaus share their texels, and its cockpit's interior has faces mapped
over most of int-wood.png, which its struts, wheels and propeller share: both are laid in the texture."""
from shared import COAMING, FG, from_surfaces, places

AIRCRAFT = 'albatros-d3'

globals().update(places(AIRCRAFT, exhausts='right'))
PATCHES = 6

SKINS = {
    'fuse': dict(classes=from_surfaces(*FG, ('exhaust', dict(any_parts=r'/pipe$')))),
    'wings1': dict(classes=from_surfaces()),
    'int-wood': dict(classes=from_surfaces(), positional=False),
    'spandau': dict(classes=['blued'], positional=False),
    'coaming': COAMING,
}
