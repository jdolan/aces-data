"""The Caudron G.3: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

A rotary at the nose of its nacelle throws its castor oil aft over the nacelle and the booms. Its
engine's texture is shared by its cylinders, and laid in the texture. The oil is laid at half strength: the
nacelle's sides are few texels long for their length, and a full coat of streaks reads there as brown bands."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'caudron-g3'

# Half the dirt: at full strength the upper wing's underside is blotched brown, and runs stripe the leading edges.
GRIME = 0.5

globals().update(places(AIRCRAFT, rotary=True, oil=0.5))
# No repair patches: one fell on a rudder's white stripe, where its pale edge read as a hatch.
PATCHES = 0

SKINS = {
    'texture': dict(classes=from_surfaces(*FG)),
    'interior': dict(classes=from_surfaces(), positional=False),
    'engine': dict(classes=['iron'], positional=False, oil=1.0),
    'coaming': COAMING,
}
