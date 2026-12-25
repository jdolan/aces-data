"""The Albatros D.III: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Mercedes D.IIIa's exhaust pipe is on the right, its plywood fuselage varnished where the paint
leaves the wood. Its two Spandaus share their texels, and its cockpit's interior has faces mapped
over most of int-wood.png, which its wheel covers and propeller share: both are laid in the texture. Its engine,
exhaust, struts and tyres have materials of their own (aircraft/albatros-d3/finishes.py)."""
from shared import COAMING, from_surfaces, places

AIRCRAFT = 'albatros-d3'

globals().update(places(AIRCRAFT, exhausts='right'))
# a new machine's nose: the oil that weeps about an engine stood on the grey-green panels as dark blotches
for engine in ENGINES:
    engine['weep'] = 0.25
# and its undersides: the mud that the wheels throw stood on the pale blue as dark dashes and specks
for wheel in WHEELS:
    wheel['amount'] = 0.2
PATCHES = 0        # a new machine: a patch's square stood by the rudder's cross

SKINS = {
    # Every livery shares the fuselage's shine, and all but the default are painted: its plywood and its metal are
    # classed as painted, as the D.Va's, and the default's own material takes its varnish's sheen
    # (aircraft/albatros-d3/varnish.py). A machine new from the factory, as the photographs show it: little grime
    # and wear, which on flat doped fields reads as streaks and planks.
    'fuse': dict(classes=from_surfaces(('wood', dict(surf='plywood')), ('paint', dict(surf='metal'))),
                 grime=0.35, wear=0.4, scratches=0.1),
    # the wings' undersides gather grime as every lower surface does, and it stood on the pale blue as dark dashes
    'wings1': dict(classes=from_surfaces(), grime=0.12, wear=0.3, scratches=0.1),
    'int-wood': dict(classes=from_surfaces(), positional=False, scratches=0.15),     # the wheel cover was scribbled
    'spandau': dict(classes=['blued'], positional=False),
    'coaming': COAMING,
}
