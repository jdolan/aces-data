"""The Bristol Scout: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Le Rhone 9C throws its castor oil aft under the cowl and along the fuselage's aluminium panels; its
cylinders share their texels, as its two Lewis guns share theirs, and its cockpit's walls, floor and
controls share BScoutCp.png: each is laid in the texture."""
from shared import COAMING, FG, from_surfaces, places

AIRCRAFT = 'bristol-scout'

# half the fleet's oil: on clear dope it read as brown combing under the wings and along the belly
globals().update(places(AIRCRAFT, rotary=True, oil=0.5))
PATCHES = 5

# Its clear dope shows grime that a camouflage hides, over the weathering its paint already draws, and
# the fleet's wear and grime left it too worn (Jay, 2026-12-21).
GRIME = 0.6
WEAR = 0.7

SKINS = {
    'bristol1': dict(classes=from_surfaces(*FG)),
    'bristol2': dict(classes=from_surfaces()),
    'bscoutcp': dict(classes=from_surfaces(), positional=False),
    'lerhone-9c': dict(classes=['iron'], positional=False, oil=1.0),
    'coaming': COAMING,
}
