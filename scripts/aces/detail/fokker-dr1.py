"""The Fokker Dr.I: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Oberursel rotary throws its castor oil aft under the cowl and along the fuselage. Its default
wears the factory livery (the liveries recipe's DEFAULT_LIVERY): dr1.mat names its maps. Its fittings
are FlightGear's tiling textures, one class each, and their tinted copies (brushed_alloy_ccb24c,
dirtmap_0f131d, wood1_ee80ee, ...) take their maps and shine."""
from shared import COAMING, from_surfaces, places, grey

AIRCRAFT = 'fokker-dr1'

globals().update(places(AIRCRAFT, rotary=True))
# No sewn patches: they were squares of another paint on the streaks. Less of the rotary's oil, which lay as a
# brown panel behind the cowl, and of the grime, which mottled the pale undersides.
PATCHES = 0
OIL = 0.3
# No mud thrown by the wheels: it speckled the belly and the axle wing, with a hard edge against the clean wings,
# whose undersides share their texels and take none.
WHEELS = []


def tiling(cls, **kw):
    return dict(classes=[cls], positional=False, surfaces=False, **kw)


SKINS = {
    # its wings' undersides share one part of the skin, and the middle and lower wings' tops another: oil, soot and
    # mud placed by position would fall on all of them alike, in wedges
    # (the rectangles hold the wings, and the one strip that all the struts and legs share; no more: a rudder's
    # island beside them lost its cross, its height held level)
    'dr1': dict(classes=from_surfaces(), grime=0.25, regions=[dict(rect=(1255, 0, 2048, 1460), placed=0.0),
                                                             dict(rect=(1215, 1130, 1255, 1380), placed=0.0)]),
    'palette': dict(classes=['blued', ('steel', dict(select=grey(0.45, 1.0)))], positional=False, surfaces=False,
                    relief=0.0, scratches=0.0),
    'coaming': COAMING,
    'wood1': tiling('lacquer'),
    'leather': tiling('leather'),
    'brushed_alloy': tiling('aluminium'),
    'cylinder': tiling('iron', oil=1.0),
    # (no face wears the untinted dirtmap since finishes.py, so it is not weathered here: its tints keep its maps)
    'benzin': tiling('paint'),
}
