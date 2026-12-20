"""The Halberstadt D.III: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Argus As.II exhausts to starboard, into a manifold whose pipe runs aft along the fuselage's side to
beside the cockpit, where it opens: its soot streaks aft from there, not from the engine. Its conversion
gave every texel one place on the model, and its surfaces recipe classes them by its atlas's bands."""
from shared import COAMING, from_surfaces, places, _obj

AIRCRAFT = 'halberstadt-d3'

globals().update(places(AIRCRAFT, exhausts=None))
# The exhaust pipe's outlet, in the game's axes 0.977 -0.468 0.541.
EXHAUSTS = [dict(at=_obj((0.977, -0.468, 0.541)), mirror=False, length=1.6, spread=0.05, widen=0.09, drop=0.05,
                 side=0.25, amount=1.4)]
PATCHES = 6

SKINS = {
    'wings': dict(classes=from_surfaces()),
    'fuselage': dict(classes=from_surfaces()),
    'engine': dict(classes=from_surfaces(('exhaust', dict(surf='pipe')), ('brass', dict(surf='brass')),
                                         ('gauge', dict(surf='gauge'))), machining=2.0),
    'propeller': dict(classes=from_surfaces()),
    'wires': dict(classes=['steel'], positional=False, plain=True),
    'coaming': COAMING,
}
