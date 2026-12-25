"""The Caudron G.4: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Two rotaries on the wings throw their castor oil aft over the wings and the booms. Their engine's
texture is shared by both, and laid in the texture."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'caudron-g4'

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
