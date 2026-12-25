"""The Halberstadt D.III: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Argus As.II exhausts to starboard, into a manifold whose pipe runs aft along the fuselage's side to
beside the cockpit, where it opens: its soot streaks aft from there, not from the engine. Its conversion
gave every texel one place on the model, and its surfaces recipe classes them by its atlas's bands."""
from shared import COAMING, from_surfaces, places, _obj

AIRCRAFT = 'halberstadt-d3'

globals().update(places(AIRCRAFT, exhausts=None))
# The exhaust pipe's outlet, in the game's axes 0.977 -0.468 0.541.
EXHAUSTS = [dict(at=_obj((0.977, -0.468, 0.541)), mirror=False, length=1.6, spread=0.05, widen=0.09, drop=0.05,
                 side=0.25, amount=0.6)]
# A fighter a few weeks at the front: its cloth is clean but for the exhaust's soot, with a fraction of the
# fleet's grime and oil, which drew the linen in brown streaks like a wood's grain.
PATCHES = 0
OIL = 0.15
GRIME = 0.12
FADE = 0.3
# no mud thrown up by the wheels: under the pale wings it read as lichen on stone
WHEELS = []
SCRATCHES = 0.15

SKINS = {
    'wings': dict(classes=from_surfaces()),
    'lower': dict(classes=from_surfaces()),
    'fuselage': dict(classes=from_surfaces()),
    'cockpit': dict(classes=from_surfaces(('gauge', dict(surf='gauge'))), positional=False),
    'propeller': dict(classes=from_surfaces()),
    'coaming': COAMING,
}
