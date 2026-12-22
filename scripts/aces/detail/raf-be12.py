"""The R.A.F. B.E.12: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its RAF 4a is a V-12 behind a front radiator, and its Lewis guns share their texels, as its cockpit's
frame and its seat and controls share theirs: each is laid in the texture."""
from shared import COAMING, FG, from_surfaces, places

AIRCRAFT = 'raf-be12'

globals().update(places(AIRCRAFT, exhausts='both'))
PATCHES = 5

SKINS = {
    'be12_fuse': dict(classes=from_surfaces(*FG)),
    'be12_wings': dict(classes=from_surfaces()),
    'cockpit_1': dict(classes=from_surfaces(), positional=False),
    'cockpit_2': dict(classes=from_surfaces(), positional=False),
    'lewis3': dict(classes=['blued'], positional=False),
    'coaming': COAMING,
}
