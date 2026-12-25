"""The Bristol Scout: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Le Rhone 9C throws its castor oil aft under the cowl and along the fuselage's aluminium panels; its
cylinders share their texels, as its two Lewis guns share theirs, and its cockpit's walls, floor and
controls share BScoutCp.png: each is laid in the texture."""
from shared import COAMING, FG, from_surfaces, places

AIRCRAFT = 'bristol-scout'

# A fifth of the fleet's oil: on clear dope it read as brown combing and pepper under the wings and along the
# belly, where the photographs of 1264 and A1742 show clean linen.
globals().update(places(AIRCRAFT, rotary=True, oil=0.0))
# The rotary's spray and weep, laid by the engine's place, spattered the lower wings' roots with pepper (the last pass,
# 25 Dec: it was not the skin's own `oil`): none thrown aft, and a little weeping about the cowl.
for engine in ENGINES:
    engine['weep'] = 0.25
PATCHES = 5
# The wheels' mud thrown up on the lower wings' roots read as pepper from below (the last pass, 25 Dec).
WHEELS = []

# Its clear dope shows grime that a camouflage hides, over the weathering its paint already draws, and
# the fleet's wear and grime left it too worn (Jay, 2026-12-21).
# Less again (24 Dec): it clouded the linen grey under the wings and the aluminium panels cream.
GRIME = 0.15
WEAR = 0.4
# Its dope's fading and its dirt, halved: with the grime they clouded the upper wing's top unevenly, one side grey.
FADE = 0.25
DIRT = 0.3

SKINS = {
    'bristol1': dict(classes=from_surfaces(*FG), oil=0.1),
    'bristol2': dict(classes=from_surfaces()),
    'bscoutcp': dict(classes=from_surfaces(), positional=False),
    'lerhone-9c': dict(classes=['iron'], positional=False, oil=0.4),
    'coaming': COAMING,
}
