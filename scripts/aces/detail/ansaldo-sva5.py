"""The Ansaldo SVA.5: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its SPA 6A's exhausts are its own parts; its interior's texels are shared, and laid in the texture.

The survivors' varnished plywood and clear-doped linen are clean (photos/ansaldo-sva5: the SVA.9 at Volandia), and
the fleet's wear clouded the plywood like suede and blotched the wings' underside khaki: no patches, a third of
the oil and the grime, and little of the wear's scratches, chips and relief, which stood on the varnish as wool."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'ansaldo-sva5'

globals().update(places(AIRCRAFT))
for exhaust in EXHAUSTS:                         # the stubs stand clear of the nose: half the soot on its plywood
    exhaust['amount'] = 0.5 * exhaust.get('amount', 1.0)
for wheel in WHEELS:                             # a little of the wheels' mud under the lower wing, not a crust
    wheel['amount'] = 0.2 * wheel.get('amount', 1.0)
FADE = 0.25                                      # the sun's bleaching stood on the clean linen as clouds
SHADE = 0.3                                      # and each panel's own shade as clouds half a metre across
PATCHES = 0
OIL = 0.15

SKINS = {
    'texture': dict(classes=from_surfaces(*FG), grime=0.12, relief=0.3, scratches=0.0, wear=0.1, grain=0.5),
    'interior': dict(classes=from_surfaces(), positional=False),
}
