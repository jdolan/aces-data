"""The Sopwith Camel: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Clerget rotary throws its castor oil aft under the cowl and along the fuselage. Its fittings are
FlightGear's tiling textures, one class each, and their tinted copies (brushed_alloy_171414, ...)
take their maps and shine. The centre section's cutout walls take camel_plan's linen at their own
UVs (2026-12-19). The Vickers' flat colours are blued, its fittings steel."""
from shared import FG, from_surfaces, places, grey

AIRCRAFT = 'sopwith-camel'

globals().update(places(AIRCRAFT, rotary=True))
# No repair patches: each is a thin square outline, and one fell inside the fuselage's roundel, which showed
# through it: it read as a fault, not a repair.
PATCHES = 0
# No mud from the wheels: it fell as dark specks on the fuselage's belly and the wings behind them.
WHEELS = []


def tiling(cls, **kw):
    return dict(classes=[cls], positional=False, surfaces=False, **kw)


# every grey texel of the nose's art is bare metal, whatever part of the source it is on
NOSE_METAL = ('aluminium', dict(rect=(0, 380, 500, 1500), select=grey(0.28, 0.50, 0.12)))

SKINS = {
    'camel_plan': dict(classes=from_surfaces()),
    # the nose's aluminium, wiped down as the fabric is not: half the Clerget's oil and dirt
    'camel_side': dict(classes=from_surfaces(*FG, NOSE_METAL), regions=[dict(rect=(0, 380, 500, 1100), placed=0.5, grime=0.35),
                                # the belly (belly.py's BELLY), as soft as the wings' undersides: a third of
                                # the rotary's oil, a quarter of the grime
                                dict(rect=(440, 60, 1700, 400), placed=0.3, grime=0.25)],
                       # the nose's metal faces (aircraft/sopwith-camel/nose.py), with a finish of their own
                       also=dict(camel_nose=dict(roughness=3.15, hardness=4.47, specularity=2.36))),
    'palette': dict(classes=['blued', ('steel', dict(select=grey(0.45, 1.0)))], positional=False, surfaces=False,
                    relief=0.0, scratches=0.0),
    # no 'wood1': finishes.py moved its untinted faces to the shared spruce, and a sheet no face wears cannot be built
    'leather': tiling('leather'),
    'horsehair_5f4026': tiling('leather'),
    'wicker-small_a97617': tiling('wood'),
    'brushed_alloy': tiling('aluminium'),
    'brushed_brass2': tiling('brass'),
    'brushed_brass_ffebad': tiling('brass'),
    'cast': tiling('steel'),
    'bolt-m8': tiling('steel'),
    'rivet_888888': tiling('steel'),
    'slot_screw': tiling('steel'),
    'screw-brass-csk': tiling('brass'),
}
