"""The Albatros B.II: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

A two-seater with a Mercedes D.II: its exhaust stack on the right, its plywood fuselage varnished."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'albatros-b2'

globals().update(places(AIRCRAFT, exhausts=None, oil=0.3))      # a clean machine: no soot trail, little oil
WHEELS = []         # no mud thrown up by the wheels: its spatter read as black ticks all over the lower wing's underside
PATCHES = 0         # no repair patches: two showed as grey squares on the upper wing
GRIME = 0.2         # acdetail's blotches of grime, 35 cm across, read as brown clouds on every wing: the Sk 1's linen is clean

SKINS = {
    # the parts that are not wings (aircraft/albatros-b2/finishes.py), at the values of the skin until they are tuned
    'texture': dict(classes=from_surfaces(*FG), wear=0.05,       # fewer chips: they read as rust on fabric and on the crosses
                    
                    also={'texture_' + n: dict(roughness=1 if n == 'tail' else 2, hardness=1, specularity=3.25)
                          for n in ('fuselage', 'tail', 'wood')}),
    'interior': dict(classes=from_surfaces()),
    'coaming': COAMING,
}
