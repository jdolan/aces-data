"""The Fokker E.III: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Oberursel rotary throws its castor oil aft along the fuselage. Photographs of machines in service, and of the
replicas that fly, show clear-doped linen that is clean but for that oil near the nose: the oil, the grime and the
patches are a fraction of the fleet's, which drew the wings in heavy brown streaks."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'fokker-e3'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 0                 # a doped patch read as a stray box on the tailplane
FADE_AMOUNT = 0.15          # the dope's bleaching, which came out in clouds on the wings' tops
WEAR = 0.5
DIRT = 0.25                 # the grime's colour: at the fleet's, the undersides' streaks read as planks
OIL = 0.05
WHEELS = []                 # no mud: it and the oil's streaks read as stained concrete under the wings

# The skin is cloth alone: scratches and pits pressed into it read as plaster, so the wear has no relief there and
# no scratches, only soft stains.
SKINS = {
    'texture': dict(classes=from_surfaces(*FG), grime=0.15, scratches=0.0, relief=0.0),
    'interior': dict(classes=from_surfaces(), positional=False),
    'coaming': COAMING,
}
