"""The Albatros D.Va: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Mercedes D.IIIa's exhaust stack is on the right; its plywood fuselage varnished, where the paint
leaves the wood. X-Plane's model names no parts: the surfaces recipe's are split by place. The
'parts' and 'wheels' textures' texels are shared by many places, and laid in the texture."""
from shared import COAMING, from_surfaces, places

AIRCRAFT = 'albatros-d5'

globals().update(places(AIRCRAFT, exhausts='right'))
PATCHES = 6
# Less dirt: it lay in brown blots on the varnish and the nose's paint, which the survivors keep clean.
GRIME = 0.2
# Little oil: an inline engine under a cowl throws none, and the layer lay in dark blots over the nose.
OIL = 0.2

SKINS = {
    # Every livery shares the fuselage's shine, and all but the default are painted: its plywood and its metal are
    # classed as painted, whatever the plain machine's varnish and grey-green look like, and the default's own
    # material takes its varnish's sheen (aircraft/albatros-d5/varnish.py).
    # Little wear and few scratches: the survivors' varnish and paint are whole, and smooth about the cockpit.
    'fuselage': dict(classes=from_surfaces(('wood', dict(surf='plywood')), ('paint', dict(surf='metal'))),
                     wear=0.35, scratches=0.2, relief=0.5),
    'wings_left': dict(classes=from_surfaces()),
    'wings_right': dict(classes=from_surfaces()),
    'parts': dict(classes=from_surfaces(('iron', dict(parts=r'^engine$'))), positional=False, oil=0.4,
                  machining=2.0),
    'wheels': dict(classes=from_surfaces(), positional=False),
    'propeller': dict(classes=['lacquer'], positional=False),
    'coaming': COAMING,
}
