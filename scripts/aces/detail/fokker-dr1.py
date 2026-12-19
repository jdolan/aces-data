"""The Fokker Dr.I: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Oberursel rotary throws its castor oil aft under the cowl and along the fuselage. Its default
wears the factory livery (the liveries recipe's DEFAULT_LIVERY): dr1.mat names its maps. Its fittings
are FlightGear's tiling textures, one class each, and their tinted copies (brushed_alloy_ccb24c,
dirtmap_0f131d, wood1_ee80ee, ...) take their maps and shine."""
from shared import from_surfaces, places, grey

AIRCRAFT = 'fokker-dr1'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 5


def tiling(cls, **kw):
    return dict(classes=[cls], positional=False, surfaces=False, **kw)


SKINS = {
    'dr1': dict(classes=from_surfaces()),
    'palette': dict(classes=['blued', ('steel', dict(select=grey(0.45, 1.0)))], positional=False, surfaces=False,
                    relief=0.0, scratches=0.0),
    'wood1': tiling('lacquer'),
    'leather': tiling('leather'),
    'brushed_alloy': tiling('aluminium'),
    'cylinder': tiling('iron', oil=1.0),
    'dirtmap': tiling('paint', oil=0.3),
    'benzin': tiling('paint'),
}
