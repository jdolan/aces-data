"""The R.A.F. B.E.12: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its RAF 4a is a V-12 behind a front radiator, and its Lewis guns share their texels, as its cockpit's
frame and its seat and controls share theirs: each is laid in the texture."""
from shared import COAMING, FG, from_surfaces, grey, places

AIRCRAFT = 'raf-be12'

globals().update(places(AIRCRAFT, exhausts='both'))
PATCHES = 5
# The guns' steel: the fleet's charcoal drew the Lewis guns as flat black shapes. A dark steel, neutral so that the
# sky's light does not turn it navy, and three parts in four of it over the guns' own picture, whose drums' ribs,
# jackets' fins and breeches then show.
BLUED = (0.15, 0.15, 0.155)
# Half the fleet's grime: at 0.6 the cream below came out a khaki, and the fabric above in clouds.
DIRT = 0.3

SKINS = {
    'be12_fuse': dict(classes=from_surfaces(*FG)),
    'be12_wings': dict(classes=from_surfaces()),
    'cockpit_1': dict(classes=from_surfaces(), positional=False),
    'cockpit_2': dict(classes=from_surfaces(), positional=False),
    'lewis3': dict(classes=['blued'], positional=False, blacken=0.75),
    # The Vickers, FlightGear's Sopwith Camel's, as the S.E.5a's: its flat colours (FlightGear's palette,
    # the Vickers' alone) blued, its fittings steel.
    'palette': dict(classes=['blued', ('steel', dict(select=grey(0.45, 0.7))), ('steel', dict(select=grey(0.9, 1.0)))],
                    positional=False, surfaces=False, relief=0.0, scratches=0.0),
    'wood1': dict(classes=['lacquer'], positional=False, surfaces=False),
    'brushed_alloy': dict(classes=['aluminium'], positional=False, surfaces=False),
    'brushed_brass2': dict(classes=['brass'], positional=False, surfaces=False),
    'bolt-m8': dict(classes=['steel'], positional=False, surfaces=False),
    'bolt-m8_888888': dict(classes=['steel'], positional=False, surfaces=False),
    'rivet_888888': dict(classes=['steel'], positional=False, surfaces=False),
    'coaming': COAMING,
}
