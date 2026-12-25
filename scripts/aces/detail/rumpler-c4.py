"""The Rumpler C.IV: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

A two-seater of the flying sections, worn and grimy from the field. Its Mercedes D.IVa's exhaust rises
over the upper wing from the right. Its conversion gave every texel one place on the model, and its
surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'rumpler-c4'

globals().update(places(AIRCRAFT, exhausts='right'))
PATCHES = 5
# Its stack throws its smoke up over the upper wing, so no soot runs along a side; and its fabric is the cleaner for
# its paint being soft-edged, which grime's streaks would only blur further.
EXHAUSTS = []
GRIME = 0.5


def plain(cls):
    return dict(classes=[cls], positional=False, plain=True)


SKINS = {
    'wings': dict(classes=from_surfaces(), wear=0.0, scratches=0.0),      # clean, dull fabric, as the museum's: wear and scratches read as pale streaks on lozenge
    'fuselage': dict(classes=from_surfaces(metal='paint')),
    'tail': dict(classes=from_surfaces(), wear=0.0, scratches=0.0),
    'fittings': dict(classes=from_surfaces(strut='paint'), wear=0.0, scratches=0.0),    # the museum's struts are clean paint
    'propeller': dict(classes=from_surfaces()),
    'dials': dict(classes=['gauge'], positional=False),
    'parabellum': dict(classes=from_surfaces()),
    'iron': plain('iron'),
    'alloy': plain('aluminium'),
    'brass': plain('brass'),
    'exhaust': plain('exhaust'),
}
