"""The Fokker E.III: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Oberursel rotary throws its castor oil aft along the fuselage. Photographs of machines in service, and of the
replicas that fly, show clear-doped linen that is clean but for that oil near the nose: the oil, the grime and the
patches are a fraction of the fleet's, which drew the wings in heavy brown streaks."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'fokker-e3'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 2
OIL = 0.3

SKINS = {
    'texture': dict(classes=from_surfaces(*FG), grime=0.5),       # the cockpit's grime stays as it was
    'interior': dict(classes=from_surfaces(), positional=False),
    'coaming': COAMING,
}
