"""The Ansaldo SVA.5: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its SPA 6A's exhausts are its own parts; its interior's texels are shared, and laid in the texture.

The survivors' varnished plywood and clear-doped linen are clean (photos/ansaldo-sva5: the SVA.9 at Volandia), and
the fleet's wear clouded the plywood like suede and blotched the wings' underside khaki: no patches, and a third of
the oil and the grime."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'ansaldo-sva5'

globals().update(places(AIRCRAFT))
PATCHES = 0
OIL = 0.3

SKINS = {
    'texture': dict(classes=from_surfaces(*FG), grime=0.35),
    'interior': dict(classes=from_surfaces(), positional=False),
}
