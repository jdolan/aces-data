"""The Albatros D.III: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Mercedes D.IIIa's exhaust pipe is on the right, its plywood fuselage varnished where the paint
leaves the wood. Its two Spandaus share their texels, and its cockpit's interior has faces mapped
over most of int-wood.png, which its wheel covers and propeller share: both are laid in the texture. Its engine,
exhaust, struts and tyres have materials of their own (aircraft/albatros-d3/finishes.py)."""
from shared import COAMING, from_surfaces, places

AIRCRAFT = 'albatros-d3'

globals().update(places(AIRCRAFT, exhausts='right'))
PATCHES = 6

SKINS = {
    'fuse': dict(classes=from_surfaces()),
    'wings1': dict(classes=from_surfaces()),
    'int-wood': dict(classes=from_surfaces(), positional=False),
    'spandau': dict(classes=['blued'], positional=False),
    'coaming': COAMING,
}
